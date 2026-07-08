import io

import pypdfium2 as pdfium
from PIL import Image

MAX_SIDE_PX = 2400


class PreprocessError(Exception):
    pass


def normalize(data: bytes, content_type: str) -> tuple[bytes, str, list[str]]:
    """Convert any accepted upload into a single RGB PNG sized for the vision model.

    Returns (png_bytes, mime_type, warnings).
    """
    warnings: list[str] = []
    if content_type == "application/pdf":
        image = _render_pdf_first_page(data, warnings)
    else:
        try:
            image = Image.open(io.BytesIO(data))
            image.load()
        except Exception as exc:
            raise PreprocessError(f"File could not be decoded as an image: {exc}") from exc

    image = image.convert("RGB")
    if max(image.size) > MAX_SIDE_PX:
        image.thumbnail((MAX_SIDE_PX, MAX_SIDE_PX), Image.LANCZOS)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue(), "image/png", warnings


def downscale(png_bytes: bytes, max_side: int) -> bytes:
    image = Image.open(io.BytesIO(png_bytes))
    image.thumbnail((max_side, max_side), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _render_pdf_first_page(data: bytes, warnings: list[str]) -> Image.Image:
    try:
        pdf = pdfium.PdfDocument(data)
    except Exception as exc:
        raise PreprocessError(f"File could not be opened as a PDF: {exc}") from exc
    page_count = len(pdf)
    if page_count == 0:
        raise PreprocessError("PDF contains no pages")
    if page_count > 1:
        warnings.append(
            f"PDF has {page_count} sheets; only sheet 1 was processed. "
            "Upload the remaining sheets individually."
        )
    page = pdf[0]
    scale = min(3.0, MAX_SIDE_PX / max(page.get_size()))
    return page.render(scale=scale).to_pil()
