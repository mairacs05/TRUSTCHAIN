from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

from core.ingestion import ingest_zip


def make_zip(entries):
    buffer = BytesIO()

    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name, content in entries:
            archive.writestr(name, content)

    return buffer.getvalue()


def test_valid_zip():
    data = make_zip([
        ("notes.txt", b"TRUSTCHAIN security test")
    ])

    result = ingest_zip(data)

    assert result["status"] == "success"
    assert len(result["accepted"]) == 1


def test_path_traversal():
    data = make_zip([
        ("../unsafe.txt", b"Test")
    ])

    result = ingest_zip(data)

    assert len(result["accepted"]) == 0
    assert result["rejected"][0]["reason"] == "Unsafe archive path."


def test_unsupported_file():
    data = make_zip([
        ("sample.exe", b"Test")
    ])

    result = ingest_zip(data)

    assert len(result["accepted"]) == 0


def test_compression_bomb():
    data = make_zip([
        ("large.txt", b"A" * 2_000_000)
    ])

    result = ingest_zip(data)

    assert len(result["accepted"]) == 0
    assert result["rejected"][0]["reason"] == "Unsafe compression ratio."


def test_corrupted_zip():
    result = ingest_zip(b"Invalid ZIP content")

    assert result["status"] == "rejected"


def test_mixed_archive():
    data = make_zip([
        ("valid.txt", b"Valid security document"),
        ("invalid.exe", b"Unsupported")
    ])

    result = ingest_zip(data)

    assert result["status"] == "partial"
    assert len(result["accepted"]) == 1
    assert len(result["rejected"]) == 1