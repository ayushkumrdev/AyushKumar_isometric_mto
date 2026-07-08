import io
import os

import pytest
from PIL import Image

os.environ["GEMINI_API_KEY"] = ""

from app.config import get_settings

get_settings.cache_clear()

from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (640, 480), "white").save(buffer, format="PNG")
    return buffer.getvalue()
