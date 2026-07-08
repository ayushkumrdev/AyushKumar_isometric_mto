def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "provider": "mock"}


def test_upload_and_fetch_mto_happy_path(client, png_bytes):
    response = client.post("/api/upload", files={"file": ("iso.png", png_bytes, "image/png")})
    assert response.status_code == 202
    job_id = response.json()["job_id"]

    response = client.get(f"/api/mto/{job_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["stage"] == "validate"

    result = body["result"]
    assert result["source"] == "mock"
    assert any("MOCK DATA" in w for w in result["warnings"])
    assert result["drawing_meta"]["line_number"] == '6"-P-1501-A1A-IH'

    categories = {item["category"] for item in result["items"]}
    assert {"PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT"} <= categories

    summary = result["summary"]
    assert summary["total_pipe_length_m"] == 11.85
    assert summary["gaskets"] == summary["bolt_sets"] == 2

    item_numbers = [item["item_no"] for item in result["items"]]
    assert item_numbers == list(range(1, len(item_numbers) + 1))

    assert len(result["detections"]) > 0
    for det in result["detections"]:
        y0, x0, y1, x1 = det["box_2d"]
        assert 0 <= y0 < y1 <= 1000 and 0 <= x0 < x1 <= 1000

    image = client.get(f"/api/mto/{job_id}/image")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"


def test_csv_export(client, png_bytes):
    job_id = client.post("/api/upload", files={"file": ("iso.png", png_bytes, "image/png")}).json()["job_id"]
    response = client.get(f"/api/mto/{job_id}/csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("item_no,category,description")
    assert len(lines) > 1


def test_xlsx_export(client, png_bytes):
    job_id = client.post("/api/upload", files={"file": ("iso.png", png_bytes, "image/png")}).json()["job_id"]
    response = client.get(f"/api/mto/{job_id}/xlsx")
    assert response.status_code == 200
    assert response.content[:2] == b"PK"
    assert "spreadsheetml" in response.headers["content-type"]

    not_ready = client.get("/api/mto/unknown/xlsx")
    assert not_ready.status_code == 404


def test_multipage_pdf_warning(client):
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument.new()
    for _ in range(2):
        pdf.new_page(595, 842)
    import io as _io

    buffer = _io.BytesIO()
    pdf.save(buffer)
    job_id = client.post(
        "/api/upload", files={"file": ("iso.pdf", buffer.getvalue(), "application/pdf")}
    ).json()["job_id"]
    body = client.get(f"/api/mto/{job_id}").json()
    assert body["status"] == "done"
    assert any("only sheet 1" in w for w in body["result"]["warnings"])


def test_rejects_unsupported_type(client):
    response = client.post("/api/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "unsupported_type"


def test_rejects_empty_file(client):
    response = client.post("/api/upload", files={"file": ("iso.png", b"", "image/png")})
    assert response.status_code == 400


def test_rejects_oversized_file(client):
    blob = b"0" * (20 * 1024 * 1024 + 1)
    response = client.post("/api/upload", files={"file": ("iso.png", blob, "image/png")})
    assert response.status_code == 413


def test_unreadable_image_yields_job_error(client):
    job_id = client.post("/api/upload", files={"file": ("iso.png", b"not-an-image", "image/png")}).json()["job_id"]
    body = client.get(f"/api/mto/{job_id}").json()
    assert body["status"] == "error"
    assert "decoded" in body["error"]


def test_unknown_job_returns_404(client):
    assert client.get("/api/mto/does-not-exist").status_code == 404
    assert client.get("/api/mto/does-not-exist/csv").status_code == 404
