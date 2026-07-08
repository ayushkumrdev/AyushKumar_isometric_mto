from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Category(str, Enum):
    PIPE = "PIPE"
    FITTING = "FITTING"
    FLANGE = "FLANGE"
    VALVE = "VALVE"
    GASKET = "GASKET"
    BOLT = "BOLT"
    SUPPORT = "SUPPORT"
    INSTRUMENT = "INSTRUMENT"
    OTHER = "OTHER"


class DrawingMeta(BaseModel):
    drawing_no: Optional[str] = None
    revision: Optional[str] = None
    line_number: Optional[str] = None
    nps: Optional[str] = None
    material_class: Optional[str] = None
    service: Optional[str] = None


class ExtractedItem(BaseModel):
    category: Category
    description: str
    size_nps: str = ""
    schedule_rating: Optional[str] = None
    material_spec: Optional[str] = None
    end_type: Optional[str] = None
    quantity: float = 1
    unit: str = "EA"
    length_m: Optional[float] = None
    confidence: float = Field(default=0.5, ge=0, le=1)
    remarks: str = ""


class Box(BaseModel):
    """One detected symbol instance. box_2d is [y_min, x_min, y_max, x_max]
    normalized to 0-1000 over the processed image (Gemini convention)."""

    label: str
    category: Category
    box_2d: list[int]


class Extraction(BaseModel):
    """Raw output contract for the vision model (also the Gemini response schema)."""

    drawing_meta: DrawingMeta
    items: list[ExtractedItem]
    detections: list[Box] = []
    field_welds: int = 0
    notes: str = ""


class MtoItem(ExtractedItem):
    item_no: int


class MtoSummary(BaseModel):
    total_pipe_length_m: float = 0
    fittings: int = 0
    flanges: int = 0
    valves: int = 0
    gaskets: int = 0
    bolt_sets: int = 0
    supports: int = 0
    field_welds: int = 0


class MtoResult(BaseModel):
    drawing_meta: DrawingMeta
    items: list[MtoItem]
    summary: MtoSummary
    detections: list[Box] = []
    source: Literal["gemini", "mock"]
    warnings: list[str] = []


JobStatus = Literal["queued", "processing", "done", "error"]


JobStage = Literal["preprocess", "evidence", "extract", "validate"]


class JobState(BaseModel):
    job_id: str
    status: JobStatus
    filename: str
    created_at: datetime
    stage: Optional[JobStage] = None
    result: Optional[MtoResult] = None
    error: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    filename: str
    stage: Optional[JobStage] = None
    result: Optional[MtoResult] = None
    error: Optional[str] = None
