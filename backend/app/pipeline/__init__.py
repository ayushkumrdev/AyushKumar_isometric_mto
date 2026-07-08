from ..config import get_settings
from .base import ExtractionProvider
from .gemini import GeminiProvider
from .mock import MockProvider


def get_provider() -> ExtractionProvider:
    settings = get_settings()
    if settings.gemini_api_key:
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.gemini_fallback_model)
    return MockProvider()
