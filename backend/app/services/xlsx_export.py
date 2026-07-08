import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..models import MtoResult
from .csv_export import COLUMNS

HEADER_FILL = PatternFill("solid", fgColor="1D4E6B")
HEADER_FONT = Font(bold=True, color="FFFFFF")

COLUMN_WIDTHS = {
    "item_no": 8,
    "category": 12,
    "description": 44,
    "size_nps": 10,
    "schedule_rating": 14,
    "material_spec": 22,
    "end_type": 9,
    "quantity": 9,
    "unit": 7,
    "length_m": 11,
    "confidence": 11,
    "remarks": 34,
}


def to_xlsx(result: MtoResult) -> bytes:
    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "MTO"
    sheet.append([c.replace("_", " ").upper() for c in COLUMNS])
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
    for item in result.items:
        row = item.model_dump()
        sheet.append([row.get(c) for c in COLUMNS])
    for index, column in enumerate(COLUMNS, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = COLUMN_WIDTHS[column]
    sheet.freeze_panes = "A2"

    info = workbook.create_sheet("Drawing & Summary")
    meta = result.drawing_meta
    rows: list[tuple[str, object]] = [
        ("Drawing no", meta.drawing_no),
        ("Revision", meta.revision),
        ("Line number", meta.line_number),
        ("NPS", meta.nps),
        ("Material class", meta.material_class),
        ("Service", meta.service),
        ("", ""),
        ("Total pipe length (m)", result.summary.total_pipe_length_m),
        ("Fittings", result.summary.fittings),
        ("Flanges", result.summary.flanges),
        ("Valves", result.summary.valves),
        ("Gaskets", result.summary.gaskets),
        ("Bolt sets", result.summary.bolt_sets),
        ("Supports", result.summary.supports),
        ("Field welds", result.summary.field_welds),
        ("", ""),
        ("Source", result.source),
    ]
    for label, value in rows:
        info.append([label, value])
    for row in info.iter_rows(min_col=1, max_col=1):
        row[0].font = Font(bold=True)
    info.column_dimensions["A"].width = 24
    info.column_dimensions["B"].width = 30

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
