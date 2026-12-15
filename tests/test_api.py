from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient
from pypdf import PdfReader

from api import app

FIXTURES = Path(__file__).resolve().parent / "fixtures"
client = TestClient(app)


def scan(name="tampered_photo.jpg", **fields):
    data = (FIXTURES / name).read_bytes()
    return client.post("/api/audit", files={"file": (name, data)}, data=fields)


def test_scan_and_pdf_show_the_same_result():
    result = scan().json()
    assert result["verdict"] == "Suspicious"
    reply = client.get("/api/report.pdf", params={"id": result["file_id"]})
    assert reply.headers["content-type"] == "application/pdf"
    text = "".join(
        page.extract_text() for page in PdfReader(BytesIO(reply.content)).pages)
    assert result["verdict"] in text
    assert str(result["score"]) in text
    assert result["sha256"] in text.replace("\n", "")


def test_pdf_for_several_files():
    ids = [scan().json()["file_id"], scan("signed_photo.jpg").json()["file_id"]]
    reply = client.get("/api/report.pdf", params={"id": ids})
    assert len(PdfReader(BytesIO(reply.content)).pages) >= 3


def test_pdf_needs_a_result_made_by_this_server():
    reply = client.get("/api/report.pdf", params={"id": "made-up"})
    assert reply.status_code == 404


def test_markup_in_a_filename_is_harmless():
    result = client.post("/api/audit", files={
        "file": ("<b>x</b> & <script>.txt", b"hello there")}).json()
    reply = client.get("/api/report.pdf", params={"id": result["file_id"]})
    assert reply.status_code == 200


def test_zip_blocks_path_traversal():
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("../../evil.txt", "bad")
        archive.writestr("good.txt", "fine")
    batch = client.post("/api/audit/zip", files={
        "file": ("a.zip", buffer.getvalue())}).json()
    assert [item["filename"] for item in batch["results"]] == ["good.txt"]
    assert batch["rejected"][0]["reason"] == "Unsafe archive path."


def test_bad_settings_are_refused():
    assert scan(preferences='{"sensitivity": "x"}').status_code == 400


def test_other_host_names_are_refused():
    reply = client.get("/api/health", headers={"host": "evil.example"})
    assert reply.status_code == 400


def test_website_cannot_read_project_files():
    for path in ("/../api.py", "/%2e%2e/%2e%2e/api.py", "/..%5c..%5capi.py"):
        assert "FastAPI(" not in client.get(path).text


def test_file_text_never_leaves_the_server():
    reply = client.post("/api/audit", files={
        "file": ("note.txt", b"my secret sentence")})
    assert "my secret sentence" not in reply.text
