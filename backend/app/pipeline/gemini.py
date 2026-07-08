import logging
import time

from google import genai
from google.genai import types
from google.genai.errors import APIError

from ..models import Extraction
from .base import ProviderError
from .prompt import EXTRACTION_PROMPT

logger = logging.getLogger(__name__)

TRANSIENT_CODES = {429, 500, 502, 503, 504}
BACKOFF_SECONDS = (3, 8)
REDUCED_SIDE_PX = 1400


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, fallback_model: str = "") -> None:
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=100_000))
        self._models = [m for m in (model, fallback_model) if m]

    def extract(self, image_bytes: bytes, mime_type: str, evidence_text: str = "") -> Extraction:
        response, reduced = self._generate(image_bytes, mime_type, evidence_text)
        if not response.text:
            raise ProviderError("Gemini returned an empty response")
        try:
            extraction = Extraction.model_validate_json(response.text)
        except ValueError as exc:
            raise ProviderError(f"Gemini returned JSON that failed schema validation: {exc}") from exc
        if reduced:
            extraction.notes = (
                "Extracted from a reduced-resolution image because the provider was under load; "
                "small text may be less reliable. " + extraction.notes
            ).strip()
        return extraction

    def _generate(self, image_bytes: bytes, mime_type: str, evidence_text: str = ""):
        """Attempt ladder: for each configured model, try the full-resolution image, then a
        reduced-resolution copy (fewer vision tokens -> faster generation, which avoids the
        free-tier gateway timeout on dense drawings)."""
        from ..services.preprocess import downscale

        prompt = EXTRACTION_PROMPT if not evidence_text else f"{EXTRACTION_PROMPT}\n\n{evidence_text}"
        attempts = [
            (self._models[0], image_bytes, False),
            (self._models[0], downscale(image_bytes, REDUCED_SIDE_PX), True),
        ]
        for extra_model in self._models[1:]:
            attempts.append((extra_model, image_bytes, False))
            attempts.append((extra_model, downscale(image_bytes, REDUCED_SIDE_PX), True))

        last_error: ProviderError | None = None
        rate_limited: set[str] = set()
        for index, (model, payload, reduced) in enumerate(attempts):
            if model in rate_limited:
                continue
            try:
                return (
                    self._client.models.generate_content(
                        model=model,
                        contents=[
                            types.Part.from_bytes(data=payload, mime_type=mime_type),
                            prompt,
                        ],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=Extraction,
                            temperature=0.1,
                        ),
                    ),
                    reduced,
                )
            except APIError as exc:
                last_error = ProviderError(f"Gemini API error on {model} ({exc.code}): {_summary(exc.message)}")
                if index == 0 and exc.code not in TRANSIENT_CODES:
                    raise last_error from exc
                logger.warning("Gemini error on %s (%s), attempt %d of %d", model, exc.code, index + 1, len(attempts))
                if exc.code == 429:
                    rate_limited.add(model)
                elif exc.code in TRANSIENT_CODES:
                    time.sleep(BACKOFF_SECONDS[min(index, len(BACKOFF_SECONDS) - 1)])
            except Exception as exc:
                raise ProviderError(f"Gemini request failed: {_summary(str(exc))}") from exc
        raise last_error or ProviderError("Gemini request failed")


def _summary(message: str | None) -> str:
    if not message:
        return "no details provided"
    first_line = message.strip().splitlines()[0]
    return first_line[:300]
