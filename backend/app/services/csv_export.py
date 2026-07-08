import csv
import io

from ..models import MtoResult

COLUMNS = [
    "item_no",
    "category",
    "description",
    "size_nps",
    "schedule_rating",
    "material_spec",
    "end_type",
    "quantity",
    "unit",
    "length_m",
    "confidence",
    "remarks",
]


def to_csv(result: MtoResult) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, extrasaction="ignore")
    writer.writeheader()
    for item in result.items:
        row = item.model_dump()
        row = {k: ("" if row.get(k) is None else row.get(k)) for k in COLUMNS}
        writer.writerow(row)
    return buffer.getvalue()
