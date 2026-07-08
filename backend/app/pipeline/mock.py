from ..models import Box, Category, DrawingMeta, ExtractedItem, Extraction


class MockProvider:
    """Deterministic sample MTO used when no GEMINI_API_KEY is configured.

    Mirrors the bundled sample drawing samples/sample_iso_clean.png so the
    end-to-end flow can be evaluated without credentials.
    """

    name = "mock"

    def extract(self, image_bytes: bytes, mime_type: str, evidence_text: str = "") -> Extraction:
        return Extraction(
            drawing_meta=DrawingMeta(
                drawing_no="ISO-1501-01",
                revision="2",
                line_number='6"-P-1501-A1A-IH',
                nps='6"',
                material_class="A1A",
                service="Process",
            ),
            items=[
                ExtractedItem(
                    category=Category.PIPE,
                    description="Pipe, Seamless, BE, ASME B36.10",
                    size_nps='6"',
                    schedule_rating="SCH 40",
                    material_spec="ASTM A106 Gr.B",
                    end_type="BW",
                    quantity=1,
                    unit="M",
                    length_m=11.85,
                    confidence=0.95,
                ),
                ExtractedItem(
                    category=Category.FITTING,
                    description="Elbow 90 Deg LR, BW, ASME B16.9",
                    size_nps='6"',
                    schedule_rating="SCH 40",
                    material_spec="ASTM A234 WPB",
                    end_type="BW",
                    quantity=3,
                    unit="EA",
                    confidence=0.93,
                ),
                ExtractedItem(
                    category=Category.FITTING,
                    description="Tee Equal, BW, ASME B16.9",
                    size_nps='6"',
                    schedule_rating="SCH 40",
                    material_spec="ASTM A234 WPB",
                    end_type="BW",
                    quantity=1,
                    unit="EA",
                    confidence=0.9,
                ),
                ExtractedItem(
                    category=Category.FITTING,
                    description="Reducer Concentric, BW, ASME B16.9",
                    size_nps='6"x4"',
                    schedule_rating="SCH 40",
                    material_spec="ASTM A234 WPB",
                    end_type="BW",
                    quantity=1,
                    unit="EA",
                    confidence=0.88,
                ),
                ExtractedItem(
                    category=Category.FLANGE,
                    description="Weld Neck Flange, RF, CL150, ASME B16.5",
                    size_nps='6"',
                    schedule_rating="CL150",
                    material_spec="ASTM A105",
                    end_type="BW",
                    quantity=2,
                    unit="EA",
                    confidence=0.92,
                ),
                ExtractedItem(
                    category=Category.VALVE,
                    description="Gate Valve, Flanged, RF, CL150",
                    size_nps='6"',
                    schedule_rating="CL150",
                    material_spec="ASTM A216 WCB",
                    end_type="FLGD",
                    quantity=1,
                    unit="EA",
                    confidence=0.9,
                ),
            ],
            detections=[
                Box(label="WN flange", category=Category.FLANGE, box_2d=[710, 150, 774, 190]),
                Box(label="Gate valve", category=Category.VALVE, box_2d=[686, 166, 750, 226]),
                Box(label="WN flange", category=Category.FLANGE, box_2d=[662, 202, 726, 242]),
                Box(label="Field weld", category=Category.OTHER, box_2d=[658, 220, 706, 250]),
                Box(label="Elbow 90", category=Category.FITTING, box_2d=[533, 341, 597, 381]),
                Box(label="Elbow 90", category=Category.FITTING, box_2d=[391, 341, 455, 381]),
                Box(label="Elbow 90", category=Category.FITTING, box_2d=[308, 251, 372, 291]),
                Box(label="Tee equal", category=Category.FITTING, box_2d=[246, 317, 310, 357]),
                Box(label="Field weld", category=Category.OTHER, box_2d=[200, 381, 248, 410]),
                Box(label="Reducer 6x4", category=Category.FITTING, box_2d=[168, 401, 232, 441]),
            ],
            field_welds=2,
            notes="Mock pipeline output - configure GEMINI_API_KEY for live extraction.",
        )
