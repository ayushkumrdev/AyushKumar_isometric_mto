import threading
import uuid
from datetime import datetime, timezone
from typing import Optional

from ..models import JobStage, JobState, JobStatus, MtoResult


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._images: dict[str, bytes] = {}
        self._lock = threading.Lock()

    def create(self, filename: str) -> JobState:
        job = JobState(
            job_id=uuid.uuid4().hex,
            status="queued",
            filename=filename,
            created_at=datetime.now(timezone.utc),
        )
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get(self, job_id: str) -> Optional[JobState]:
        with self._lock:
            return self._jobs.get(job_id)

    def set_status(self, job_id: str, status: JobStatus) -> None:
        with self._lock:
            self._jobs[job_id].status = status

    def set_stage(self, job_id: str, stage: JobStage) -> None:
        with self._lock:
            self._jobs[job_id].stage = stage

    def set_result(self, job_id: str, result: MtoResult) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.result = result
            job.status = "done"

    def set_image(self, job_id: str, data: bytes) -> None:
        with self._lock:
            self._images[job_id] = data

    def get_image(self, job_id: str) -> Optional[bytes]:
        with self._lock:
            return self._images.get(job_id)

    def set_error(self, job_id: str, message: str) -> None:
        with self._lock:
            job = self._jobs[job_id]
            job.error = message
            job.status = "error"


store = JobStore()
