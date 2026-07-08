"""OCR (RapidOCR) + classical CV (OpenCV) evidence channels for the hybrid pipeline.

OCR runs twice (raw image and a binarized copy, merged) for low-contrast scans.
CV finds circular callout marks, isometric-axis route segments, and table regions
(BOM / title block grids); OCR text inside those regions is reported separately.
Each channel degrades gracefully: any failure produces a note instead of an exception.
"""
import logging
import math
import re
import threading
from typing import Optional

from pydantic import BaseModel

logger = logging.getLogger(__name__)

MAX_OCR_LINES = 300
MIN_OCR_SCORE = 0.55
MIN_ASCII_RATIO = 0.6
MAX_PLAUSIBLE_BALLOONS = 400
DIMENSION_TOKEN_RE = re.compile(r"^\d{3,5}$")
DIMENSION_MIN_MM = 100
DIMENSION_MAX_MM = 30000

SIZE_RE = re.compile(r'\b(\d{1,2}(?:\.\d)?|\d/\d)\s*"(?:\s*[xX]\s*(\d{1,2}(?:\.\d)?|\d/\d)\s*")?')
RATING_RE = re.compile(r"\b(?:CL\s?\d{3,4}|SCH\s?\d{1,3}|STD|XS|XXS)\b|\b\d{3,4}#", re.IGNORECASE)
MATERIAL_RE = re.compile(r"\b(?:S?A[- ]?\d{3}(?:\s?Gr\.?\s?[A-Z0-9]{1,3})?|WPB|WCB|TP3\d{2}L?|F3\d{2}L?)\b")
LINE_NUMBER_RE = re.compile(r'\d{1,2}"?-[A-Z]{1,3}-\d{3,5}-[A-Z0-9]{2,4}(?:-[A-Z0-9]{1,3})?')


class Evidence(BaseModel):
    ocr_available: bool = False
    cv_available: bool = False
    ocr_lines: list[str] = []
    table_lines: list[str] = []
    dimension_tokens: list[int] = []
    dimension_sum_m: float = 0
    size_tokens: list[str] = []
    rating_tokens: list[str] = []
    material_tokens: list[str] = []
    line_number_candidates: list[str] = []
    balloon_count: Optional[int] = None
    iso_axis_segments: Optional[int] = None
    table_regions: list[list[int]] = []
    notes: list[str] = []


def gather(png_bytes: bytes) -> Evidence:
    evidence = Evidence()
    raw_lines: list[tuple[float, float, str]] = []
    try:
        raw_lines = _ocr_lines(png_bytes)
        evidence.ocr_available = bool(raw_lines)
        if not raw_lines:
            evidence.notes.append("OCR found no text")
    except Exception as exc:
        logger.warning("OCR channel unavailable: %s", exc)
        evidence.notes.append(f"OCR channel skipped ({type(exc).__name__})")

    try:
        _cv_scan(png_bytes, evidence)
    except Exception as exc:
        logger.warning("CV channel unavailable: %s", exc)
        evidence.notes.append(f"CV channel skipped ({type(exc).__name__})")

    if raw_lines:
        _compose_text_evidence(raw_lines, evidence)
    return evidence


def extract_dimension_tokens(texts: list[str]) -> list[int]:
    """Pure-digit tokens in the plausible mm range for pipe-run dimensions.
    Excludes short tokens (piece marks, schedules) and long ones (elevations)."""
    tokens: list[int] = []
    for text in texts:
        candidate = text.strip().replace(" ", "")
        if DIMENSION_TOKEN_RE.match(candidate):
            value = int(candidate)
            if DIMENSION_MIN_MM <= value <= DIMENSION_MAX_MM:
                tokens.append(value)
    return tokens


def extract_classified_tokens(texts: list[str]) -> dict[str, list[str]]:
    """Sizes, schedule/class ratings, ASTM-style material tokens and line-number
    candidates found anywhere in the OCR text, deduplicated in reading order."""
    sizes: list[str] = []
    ratings: list[str] = []
    materials: list[str] = []
    line_numbers: list[str] = []
    for text in texts:
        for match in SIZE_RE.finditer(text):
            token = f'{match.group(1)}"' + (f'x{match.group(2)}"' if match.group(2) else "")
            sizes.append(token)
        ratings.extend(m.group(0).upper().replace("  ", " ") for m in RATING_RE.finditer(text))
        materials.extend(m.group(0) for m in MATERIAL_RE.finditer(text))
        line_numbers.extend(m.group(0) for m in LINE_NUMBER_RE.finditer(text))
    return {
        "sizes": list(dict.fromkeys(sizes))[:20],
        "ratings": list(dict.fromkeys(ratings))[:20],
        "materials": list(dict.fromkeys(materials))[:20],
        "line_numbers": list(dict.fromkeys(line_numbers))[:5],
    }


def format_for_prompt(evidence: Evidence) -> str:
    if not evidence.ocr_available and not evidence.cv_available:
        return ""
    sections = ["MACHINE EVIDENCE (pre-extracted by OCR/CV; reconcile with your own reading, it may contain noise)"]
    if evidence.table_lines:
        sections.append(
            "Text found inside detected table regions (likely the BOM and title block), top to bottom:\n"
            + "\n".join(evidence.table_lines)
        )
    if evidence.ocr_available:
        sections.append(
            "Full OCR transcript, one line per detected text with normalized (x,y) in 0-1000:\n"
            + "\n".join(evidence.ocr_lines)
        )
        if evidence.dimension_tokens:
            sections.append(
                "Candidate dimension callouts in mm (pure-number OCR tokens): "
                + ", ".join(str(t) for t in evidence.dimension_tokens)
                + f" (sum = {evidence.dimension_sum_m} m). Use these to cross-check pipe length arithmetic."
            )
        classified = []
        if evidence.size_tokens:
            classified.append("sizes: " + ", ".join(evidence.size_tokens))
        if evidence.rating_tokens:
            classified.append("schedules/ratings: " + ", ".join(evidence.rating_tokens))
        if evidence.material_tokens:
            classified.append("material grades: " + ", ".join(evidence.material_tokens))
        if evidence.line_number_candidates:
            classified.append("line number candidates: " + ", ".join(evidence.line_number_candidates))
        if classified:
            sections.append("Classified OCR tokens:\n" + "\n".join(classified))
        elif not evidence.material_tokens:
            sections.append(
                "No material-grade tokens were found by OCR. If the image confirms there is no BOM "
                "and no material callout, leave material_spec null - do not invent grades."
            )
    if evidence.cv_available:
        parts = []
        if evidence.balloon_count is not None:
            parts.append(f"{evidence.balloon_count} circular balloons/callout marks")
        parts.append(f"{evidence.iso_axis_segments} straight segments on isometric axes (vertical / 30 deg)")
        parts.append(f"{len(evidence.table_regions)} table region(s) detected")
        sections.append("CV symbol scan: " + ", ".join(parts) + ".")
    sections.append(
        "Evidence rules: prefer the table-region text for BOM rows and title-block fields when it is "
        "consistent with the image; never copy OCR noise; quantities still come from the BOM/graphics."
    )
    return "\n\n".join(sections)


_ocr_engine = None
_ocr_lock = threading.Lock()


def _get_ocr_engine():
    global _ocr_engine
    with _ocr_lock:
        if _ocr_engine is None:
            from rapidocr_onnxruntime import RapidOCR

            _ocr_engine = RapidOCR()
        return _ocr_engine


def _decode(png_bytes: bytes, flags: int):
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), flags)
    if image is None:
        raise ValueError("image decode failed")
    return image


def _ocr_lines(png_bytes: bytes) -> list[tuple[float, float, str]]:
    """Two OCR passes (raw and binarized) merged and deduplicated by position+text."""
    import cv2

    engine = _get_ocr_engine()
    color = _decode(png_bytes, cv2.IMREAD_COLOR)
    height, width = color.shape[:2]

    gray = cv2.cvtColor(color, cv2.COLOR_BGR2GRAY)
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 31, 15)
    binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)

    seen: set[tuple[int, int, str]] = set()
    lines: list[tuple[float, float, str]] = []
    for image in (color, binary_bgr):
        result, _ = engine(image)
        for box, text, score in result or []:
            text = text.strip()
            if float(score) < MIN_OCR_SCORE or not text:
                continue
            ascii_ratio = sum(1 for c in text if 32 <= ord(c) < 127) / len(text)
            if ascii_ratio < MIN_ASCII_RATIO:
                continue
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            cx = round(sum(xs) / len(xs) / width * 1000)
            cy = round(sum(ys) / len(ys) / height * 1000)
            key = (round(cy / 8), round(cx / 8), text.lower())
            if key in seen:
                continue
            seen.add(key)
            lines.append((cy, cx, text))
    lines.sort()
    return lines


def _compose_text_evidence(raw_lines: list[tuple[float, float, str]], evidence: Evidence) -> None:
    evidence.ocr_lines = [f"{text} @({cx},{cy})" for cy, cx, text in raw_lines[:MAX_OCR_LINES]]
    texts = [text for _, _, text in raw_lines]
    evidence.dimension_tokens = extract_dimension_tokens(texts)
    evidence.dimension_sum_m = round(sum(evidence.dimension_tokens) / 1000, 2)
    classified = extract_classified_tokens(texts)
    evidence.size_tokens = classified["sizes"]
    evidence.rating_tokens = classified["ratings"]
    evidence.material_tokens = classified["materials"]
    evidence.line_number_candidates = classified["line_numbers"]
    if evidence.table_regions:
        table: list[str] = []
        for cy, cx, text in raw_lines:
            for y0, x0, y1, x1 in evidence.table_regions:
                if y0 <= cy <= y1 and x0 <= cx <= x1:
                    table.append(text)
                    break
        evidence.table_lines = table[:120]


def _cv_scan(png_bytes: bytes, evidence: Evidence) -> None:
    import cv2
    import numpy as np

    gray = _decode(png_bytes, cv2.IMREAD_GRAYSCALE)
    scale = 1600 / max(gray.shape)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    height, width = gray.shape[:2]

    blurred = cv2.medianBlur(gray, 3)
    circles = cv2.HoughCircles(
        blurred, cv2.HOUGH_GRADIENT, dp=1.2, minDist=18,
        param1=120, param2=36, minRadius=7, maxRadius=36,
    )
    count = 0 if circles is None else int(np.asarray(circles).reshape(-1, 3).shape[0])
    if count > MAX_PLAUSIBLE_BALLOONS:
        evidence.balloon_count = None
        evidence.notes.append("circle scan unreliable (grid-paper interference)")
    else:
        evidence.balloon_count = count

    edges = cv2.Canny(blurred, 60, 160)
    segments = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=80, minLineLength=55, maxLineGap=4)
    iso_count = 0
    if segments is not None:
        for x1, y1, x2, y2 in np.asarray(segments).reshape(-1, 4):
            angle = abs(math.degrees(math.atan2(float(y2 - y1), float(x2 - x1)))) % 180
            if abs(angle - 90) <= 8 or abs(angle - 30) <= 8 or abs(angle - 150) <= 8:
                iso_count += 1
    evidence.iso_axis_segments = iso_count

    evidence.table_regions = _find_table_regions(gray, width, height)
    evidence.cv_available = True


def _find_table_regions(gray, width: int, height: int) -> list[list[int]]:
    """Locate grid-like regions (BOM table, title block) via morphological line masks."""
    import cv2
    import numpy as np

    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, width // 30), 1))
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(25, height // 40)))
    h_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, h_kernel)
    v_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, v_kernel)
    grid = cv2.dilate(cv2.bitwise_or(h_lines, v_lines), np.ones((5, 5), np.uint8))

    contours, _ = cv2.findContours(grid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    regions: list[tuple[int, list[int]]] = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w < width * 0.12 or h < height * 0.05:
            continue
        roi_h = h_lines[y:y + h, x:x + w]
        roi_v = v_lines[y:y + h, x:x + w]
        if roi_h.sum() == 0 or roi_v.sum() == 0:
            continue
        box = [
            round(y / height * 1000), round(x / width * 1000),
            round((y + h) / height * 1000), round((x + w) / width * 1000),
        ]
        regions.append((w * h, box))
    regions.sort(reverse=True)
    return [box for _, box in regions[:2]]
