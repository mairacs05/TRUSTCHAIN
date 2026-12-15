from pathlib import Path

import pytest

from core.c2pa_verifier import verify_c2pa

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def check(filename):
    return verify_c2pa(filename, (FIXTURES / filename).read_bytes())


def test_trusted_signature():
    result = check("signed_photo.jpg")
    assert result["status"] == "valid"
    assert result["signer_trusted"] is True
    assert result["signer"] == "TRUSTCHAIN Demo Signer"


def test_unknown_signer_is_valid_but_not_trusted():
    result = check("unknown_signer.jpg")
    assert result["status"] == "valid"
    assert result["signer_trusted"] is False


def test_changed_file_is_invalid():
    result = check("tampered_photo.jpg")
    assert result["status"] == "invalid"
    assert "changed after it was signed" in result["reason"]


def test_missing_signature_is_absent_not_invalid():
    assert check("unsigned_photo.jpg")["status"] == "absent"


def test_ai_declaration_is_read():
    result = check("signed_ai_image.png")
    assert result["declares_ai"] is True


def test_text_file_is_unsupported():
    assert verify_c2pa("notes.txt", b"hello")["status"] == "unsupported"


@pytest.mark.parametrize("position", [0.3, 0.5, 0.9])
def test_any_changed_byte_is_found(position):
    data = bytearray((FIXTURES / "signed_photo.jpg").read_bytes())
    data[int(len(data) * position)] ^= 0x01
    result = verify_c2pa("signed_photo.jpg", bytes(data))
    assert result["status"] in ("invalid", "error")
