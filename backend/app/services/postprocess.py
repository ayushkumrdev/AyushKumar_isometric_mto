from collections import defaultdict
from typing import Literal

from ..models import Box, Category, ExtractedItem, Extraction, MtoItem, MtoResult, MtoSummary

GASKET_DESCRIPTION = "Gasket, Spiral Wound, SS316/Graphite, ASME B16.20"
BOLT_DESCRIPTION = "Stud Bolts c/w 2 Nuts, ASTM A193 B7 / A194 2H"


def build_result(
    extraction: Extraction,
    source: Literal["gemini", "mock"],
    input_warnings: list[str] | None = None,
    dimension_sum_m: float | None = None,
) -> MtoResult:
    warnings: list[str] = list(input_warnings or [])
    items = [item.model_copy(deep=True) for item in extraction.items]

    for item in items:
        _normalize_item(item, warnings)

    items.extend(_derive_joint_consumables(items))
    items.sort(key=lambda i: _CATEGORY_ORDER.index(i.category))

    numbered = [MtoItem(item_no=index, **item.model_dump()) for index, item in enumerate(items, start=1)]
    summary = _summarize(numbered, extraction.field_welds)
    _check_pipe_length(summary.total_pipe_length_m, dimension_sum_m, warnings)

    if source == "mock":
        warnings.append("MOCK DATA: no GEMINI_API_KEY configured, this is the bundled sample MTO.")
    if extraction.notes:
        warnings.append(extraction.notes)
    if not numbered:
        warnings.append("No material items could be extracted from this drawing.")
    warnings = list(dict.fromkeys(warnings))

    return MtoResult(
        drawing_meta=extraction.drawing_meta,
        items=numbered,
        summary=summary,
        detections=_clean_detections(extraction.detections),
        source=source,
        warnings=warnings,
    )


def _check_pipe_length(extracted_m: float, ocr_sum_m: float | None, warnings: list[str]) -> None:
    """Deterministic cross-check: extracted pipe length vs the sum of pure-number
    dimension callouts found by OCR. Only warns - the extraction stays authoritative."""
    if not ocr_sum_m:
        return
    if not extracted_m:
        warnings.append(
            f"Pipe length check: extraction reported 0 m but OCR found dimension callouts summing to {ocr_sum_m} m."
        )
        return
    if abs(extracted_m - ocr_sum_m) / ocr_sum_m > 0.15:
        warnings.append(
            f"Pipe length check: extracted {extracted_m} m vs {ocr_sum_m} m summed from OCR dimension callouts - verify."
        )


def _clean_detections(detections: list[Box]) -> list[Box]:
    cleaned: list[Box] = []
    for det in detections:
        if len(det.box_2d) != 4:
            continue
        y0, x0, y1, x1 = (max(0, min(1000, v)) for v in det.box_2d)
        if y1 <= y0 or x1 <= x0:
            continue
        cleaned.append(Box(label=det.label, category=det.category, box_2d=[y0, x0, y1, x1]))
    return cleaned


_CATEGORY_ORDER = [
    Category.PIPE,
    Category.FITTING,
    Category.FLANGE,
    Category.VALVE,
    Category.GASKET,
    Category.BOLT,
    Category.SUPPORT,
    Category.INSTRUMENT,
    Category.OTHER,
]

_END_TYPES = {"BW", "SW", "THD", "FLGD"}


def _normalize_item(item: ExtractedItem, warnings: list[str]) -> None:
    item.size_nps = _normalize_nps(item.size_nps)
    if item.end_type:
        item.end_type = item.end_type.upper()
        if item.end_type not in _END_TYPES:
            item.end_type = None
    if item.category == Category.PIPE:
        item.unit = "M"
        if item.length_m is None:
            item.length_m = 0
            warnings.append(f"Pipe item '{item.description}' ({item.size_nps}) had no length; recorded as 0 m.")
        item.length_m = round(item.length_m, 2)
    elif item.category == Category.BOLT:
        item.unit = "SET"
        item.length_m = None
    else:
        item.unit = "EA"
        item.length_m = None
    item.quantity = round(item.quantity, 2)


def _normalize_nps(raw: str) -> str:
    value = raw.strip().replace("inch", '"').replace("in.", '"').replace(" ", "")
    if not value:
        return ""
    parts = [p if p.endswith('"') else f'{p}"' for p in value.split("x") if p]
    return "x".join(parts)


def _derive_joint_consumables(items: list[ExtractedItem]) -> list[ExtractedItem]:
    """One gasket + one stud-bolt set per flanged joint; a flange is assumed to mate
    with a valve or equipment face, so joints per size = flange count of that size."""
    has_gaskets = any(i.category == Category.GASKET for i in items)
    has_bolts = any(i.category == Category.BOLT for i in items)
    if has_gaskets and has_bolts:
        return []

    joints_by_size: dict[tuple[str, str], float] = defaultdict(float)
    for item in items:
        if item.category == Category.FLANGE:
            rating = item.schedule_rating or ""
            joints_by_size[(item.size_nps, rating)] += item.quantity

    derived: list[ExtractedItem] = []
    for (size, rating), joints in sorted(joints_by_size.items()):
        quantity = int(joints)
        if quantity == 0:
            continue
        if not has_gaskets:
            derived.append(
                ExtractedItem(
                    category=Category.GASKET,
                    description=GASKET_DESCRIPTION,
                    size_nps=size,
                    schedule_rating=rating or None,
                    quantity=quantity,
                    unit="EA",
                    confidence=0.7,
                    remarks="Derived: 1 per flanged joint",
                )
            )
        if not has_bolts:
            derived.append(
                ExtractedItem(
                    category=Category.BOLT,
                    description=BOLT_DESCRIPTION,
                    size_nps=size,
                    schedule_rating=rating or None,
                    quantity=quantity,
                    unit="SET",
                    confidence=0.7,
                    remarks="Derived: 1 set per flanged joint",
                )
            )
    return derived


def _summarize(items: list[MtoItem], field_welds: int) -> MtoSummary:
    totals: dict[Category, float] = defaultdict(float)
    pipe_length = 0.0
    for item in items:
        totals[item.category] += item.quantity
        if item.category == Category.PIPE and item.length_m:
            pipe_length += item.length_m
    return MtoSummary(
        total_pipe_length_m=round(pipe_length, 2),
        fittings=int(totals[Category.FITTING]),
        flanges=int(totals[Category.FLANGE]),
        valves=int(totals[Category.VALVE]),
        gaskets=int(totals[Category.GASKET]),
        bolt_sets=int(totals[Category.BOLT]),
        supports=int(totals[Category.SUPPORT]),
        field_welds=field_welds,
    )
