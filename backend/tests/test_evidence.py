from pathlib import Path

from app.models import Category, DrawingMeta, ExtractedItem, Extraction
from app.services import evidence
from app.services.postprocess import build_result

SAMPLES = Path(__file__).resolve().parents[2] / "samples"


def test_dimension_token_extraction_filters_noise():
    texts = ["3200", "2100", "45", "CL150", "EL. +104500", "104500", "6\"", "1800 ", "PT", "2"]
    assert evidence.extract_dimension_tokens(texts) == [3200, 2100, 1800]


def test_gather_runs_both_channels_on_sample():
    data = (SAMPLES / "sample_iso_clean.png").read_bytes()
    result = evidence.gather(data)
    assert result.ocr_available and result.cv_available
    assert set(result.dimension_tokens) == {3200, 2100, 2450, 1800, 2300}
    assert result.dimension_sum_m == 11.85
    assert result.balloon_count > 0
    assert result.iso_axis_segments > 0

    assert len(result.table_regions) >= 1
    assert any("PIPE" in line.upper() for line in result.table_lines)
    assert '6"' in result.size_tokens
    assert any("A106" in m for m in result.material_tokens)
    assert any("SCH" in r for r in result.rating_tokens)
    assert any("1501" in c for c in result.line_number_candidates)

    prompt_block = evidence.format_for_prompt(result)
    assert "MACHINE EVIDENCE" in prompt_block
    assert "3200" in prompt_block
    assert "table regions" in prompt_block or "table region" in prompt_block
    assert "material grades" in prompt_block


def test_classified_token_extraction():
    tokens = evidence.extract_classified_tokens([
        'PIPE, SMLS 6" SCH 40 A106 Gr.B',
        'REDUCER 6"x4" A234 WPB',
        'FLANGE CL300 A105',
        '6"-P-1501-A1A-IH',
        'SOCKOLET 3000#',
    ])
    assert '6"' in tokens["sizes"] and '6"x4"' in tokens["sizes"]
    assert "SCH 40" in tokens["ratings"] and "CL300" in tokens["ratings"] and "3000#" in tokens["ratings"]
    assert any("A106" in m for m in tokens["materials"])
    assert any("WPB" in m for m in tokens["materials"])
    assert tokens["line_numbers"] == ['6"-P-1501-A1A-IH']


def test_gather_degrades_gracefully_on_garbage():
    result = evidence.gather(b"not an image at all")
    assert not result.ocr_available and not result.cv_available
    assert len(result.notes) == 2


def _pipe_extraction(length_m):
    return Extraction(
        drawing_meta=DrawingMeta(),
        items=[ExtractedItem(category=Category.PIPE, description="Pipe", size_nps='6"',
                             quantity=1, unit="M", length_m=length_m)],
    )


def test_pipe_length_check_warns_on_mismatch():
    result = build_result(_pipe_extraction(5.0), source="gemini", dimension_sum_m=11.85)
    assert any("Pipe length check" in w for w in result.warnings)


def test_pipe_length_check_silent_on_agreement():
    result = build_result(_pipe_extraction(11.8), source="gemini", dimension_sum_m=11.85)
    assert not any("Pipe length check" in w for w in result.warnings)


def test_pipe_length_check_warns_when_extraction_missed_length():
    result = build_result(_pipe_extraction(0), source="gemini", dimension_sum_m=11.85)
    assert any("OCR found dimension callouts" in w for w in result.warnings)
