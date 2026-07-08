from typing import Protocol

from ..models import Extraction


class ProviderError(Exception):
    pass


class ExtractionProvider(Protocol):
    name: str

    def extract(self, image_bytes: bytes, mime_type: str, evidence_text: str = "") -> Extraction: ...
