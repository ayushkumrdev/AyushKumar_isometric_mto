from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from fastapi.responses import Response

from ..config import get_settings
from ..pipeline import get_provider
from ..services import csv_export, xlsx_export
from ..services.jobs import store
from ..services.processing import run_job
from ..models import JobResponse

router = APIRouter(prefix="/api", tags=["mto"])

ALLOWED_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "application/pdf": ".pdf",
}
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf"}


def _error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


@router.post("/upload", status_code=202)
async def upload_drawing(file: UploadFile, background: BackgroundTasks) -> dict:
    filename = file.filename or "drawing"
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if file.content_type not in ALLOWED_TYPES and extension not in ALLOWED_EXTENSIONS:
        raise _error(415, "unsupported_type", "Only PNG, JPG or PDF drawings are accepted.")

    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise _error(413, "file_too_large", f"File exceeds the {settings.max_upload_mb} MB limit.")
    if not data:
        raise _error(400, "empty_file", "The uploaded file is empty.")

    content_type = file.content_type if file.content_type in ALLOWED_TYPES else (
        "application/pdf" if extension == ".pdf" else "image/png"
    )
    job = store.create(filename)
    background.add_task(run_job, job.job_id, data, content_type)
    return {"job_id": job.job_id, "status": job.status}


@router.get("/mto/{job_id}")
def get_mto(job_id: str) -> JobResponse:
    job = store.get(job_id)
    if job is None:
        raise _error(404, "job_not_found", "Unknown job id.")
    return JobResponse(
        job_id=job.job_id,
        status=job.status,
        filename=job.filename,
        stage=job.stage,
        result=job.result,
        error=job.error,
    )


@router.get("/mto/{job_id}/csv")
def download_csv(job_id: str) -> Response:
    job = store.get(job_id)
    if job is None:
        raise _error(404, "job_not_found", "Unknown job id.")
    if job.status != "done" or job.result is None:
        raise _error(409, "job_not_ready", f"Job status is '{job.status}', CSV is only available once done.")
    return Response(
        content=csv_export.to_csv(job.result),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="mto_{job_id}.csv"'},
    )


@router.get("/mto/{job_id}/image")
def get_processed_image(job_id: str) -> Response:
    if store.get(job_id) is None:
        raise _error(404, "job_not_found", "Unknown job id.")
    image = store.get_image(job_id)
    if image is None:
        raise _error(409, "image_not_ready", "The drawing has not been processed yet.")
    return Response(content=image, media_type="image/png")


@router.get("/mto/{job_id}/xlsx")
def download_xlsx(job_id: str) -> Response:
    job = store.get(job_id)
    if job is None:
        raise _error(404, "job_not_found", "Unknown job id.")
    if job.status != "done" or job.result is None:
        raise _error(409, "job_not_ready", f"Job status is '{job.status}', Excel is only available once done.")
    return Response(
        content=xlsx_export.to_xlsx(job.result),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="mto_{job_id}.xlsx"'},
    )


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "provider": get_provider().name}
