from app.models import Category, DrawingMeta, ExtractedItem, Extraction
from app.services.postprocess import build_result


def _extraction(items, field_welds=0):
    return Extraction(drawing_meta=DrawingMeta(), items=items, field_welds=field_welds)


def test_derives_gasket_and_bolt_set_per_flanged_joint():
    extraction = _extraction([
        ExtractedItem(category=Category.FLANGE, description="WN Flange", size_nps='4"',
                      schedule_rating="CL300", quantity=4, unit="EA", confidence=0.9),
    ])
    result = build_result(extraction, source="gemini")

    gaskets = [i for i in result.items if i.category == Category.GASKET]
    bolts = [i for i in result.items if i.category == Category.BOLT]
    assert len(gaskets) == len(bolts) == 1
    assert gaskets[0].quantity == bolts[0].quantity == 4
    assert bolts[0].unit == "SET"
    assert result.summary.gaskets == result.summary.bolt_sets == 4


def test_does_not_duplicate_consumables_reported_by_model():
    extraction = _extraction([
        ExtractedItem(category=Category.FLANGE, description="WN Flange", size_nps='6"', quantity=2, unit="EA"),
        ExtractedItem(category=Category.GASKET, description="Gasket", size_nps='6"', quantity=2, unit="EA"),
        ExtractedItem(category=Category.BOLT, description="Stud Bolts", size_nps='6"', quantity=2, unit="SET"),
    ])
    result = build_result(extraction, source="gemini")
    assert sum(1 for i in result.items if i.category == Category.GASKET) == 1
    assert sum(1 for i in result.items if i.category == Category.BOLT) == 1


def test_pipe_measured_in_metres_and_summed():
    extraction = _extraction([
        ExtractedItem(category=Category.PIPE, description="Pipe", size_nps="6",
                      quantity=1, unit="EA", length_m=7.257),
        ExtractedItem(category=Category.PIPE, description="Pipe", size_nps='2"',
                      quantity=1, unit="M", length_m=3.1),
    ], field_welds=3)
    result = build_result(extraction, source="gemini")

    assert all(i.unit == "M" for i in result.items if i.category == Category.PIPE)
    assert result.items[0].size_nps == '6"'
    assert result.summary.total_pipe_length_m == 10.36
    assert result.summary.field_welds == 3


def test_nps_normalization_for_reducing_items():
    extraction = _extraction([
        ExtractedItem(category=Category.FITTING, description="Reducer", size_nps="6x4",
                      quantity=1, unit="EA"),
    ])
    result = build_result(extraction, source="gemini")
    assert result.items[0].size_nps == '6"x4"'


def test_mock_source_is_flagged():
    result = build_result(_extraction([]), source="mock")
    assert result.source == "mock"
    assert any("MOCK DATA" in w for w in result.warnings)
