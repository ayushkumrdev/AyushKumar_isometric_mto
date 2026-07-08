import logging

from ..pipeline import get_provider
from ..pipeline.base import ProviderError
from . import evidence as evidence_service
from . import postprocess, preprocess
from .jobs import store

logger = logging.getLogger(__name__)


def run_job(job_id: str, data: bytes, content_type: str) -> None:
    store.set_status(job_id, "processing")
    try:
        store.set_stage(job_id, "preprocess")
        image_bytes, mime_type, input_warnings = preprocess.normalize(data, content_type)
        store.set_image(job_id, image_bytes)

        store.set_stage(job_id, "evidence")
        evidence = evidence_service.gather(image_bytes)
        evidence_text = evidence_service.format_for_prompt(evidence)

        store.set_stage(job_id, "extract")
        provider = get_provider()
        extraction = provider.extract(image_bytes, mime_type, evidence_text)

        store.set_stage(job_id, "validate")
        result = postprocess.build_result(
            extraction,
            source=provider.name,
            input_warnings=input_warnings,
            dimension_sum_m=evidence.dimension_sum_m if evidence.ocr_available else None,
        )
        store.set_result(job_id, result)
    except (preprocess.PreprocessError, ProviderError) as exc:
        store.set_error(job_id, str(exc))
    except Exception:
        logger.exception("Unexpected failure while processing job %s", job_id)
        store.set_error(job_id, "Unexpected error while processing the drawing.")
