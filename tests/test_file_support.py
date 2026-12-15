"""Real-world files: phone photos, text encodings and AI traces."""
from io import BytesIO

from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pypdf import PdfWriter

from core.metadata import extract_metadata
from core.pipeline import audit_file
from core.shadow_ai import analyze_shadow_ai
from core.validation import validate_file


def png(**chunks):
    info = PngInfo()
    for key, value in chunks.items():
        info.add_text(key, value)
    buffer = BytesIO()
    Image.new("RGB", (64, 64), "navy").save(buffer, "PNG", pnginfo=info)
    return buffer.getvalue()


def rules(filename, data):
    return {flag["rule_id"] for flag in audit_file(
        filename, data)["rule_flags"]}


def test_phone_photo_with_preview_is_accepted():
    buffer = BytesIO()
    Image.new("RGB", (400, 300)).save(
        buffer, "MPO", save_all=True,
        append_images=[Image.new("RGB", (200, 150))])
    assert validate_file("IMG_1.jpg", buffer.getvalue())["valid"]


def test_48_megapixel_photo_is_accepted():
    buffer = BytesIO()
    Image.new("RGB", (8000, 6000)).save(buffer, "JPEG")
    assert validate_file("IMG_2.jpg", buffer.getvalue())["valid"]


def test_png_renamed_to_jpg_is_rejected():
    assert not validate_file("photo.jpg", png())["valid"]


def test_text_encodings():
    for encoding in ("utf-8", "utf-16", "cp1252"):
        assert validate_file("a.txt", "café".encode(encoding))["valid"]


def test_binary_data_named_txt_is_rejected():
    assert not validate_file("a.txt", bytes(range(256)))["valid"]


def test_photo_date_and_location_notice():
    exif = Image.Exif()
    exif[0x8769] = {0x9003: "2026:12:01 10:00:00"}
    exif[0x8825] = {1: "N", 2: (32.0, 4.0, 0.0)}
    buffer = BytesIO()
    Image.new("RGB", (300, 300)).save(buffer, "JPEG", exif=exif)
    result = extract_metadata("a.jpg", buffer.getvalue())
    assert result["metadata"]["DateTimeOriginal"] == "2026:12:01 10:00:00"
    assert result["metadata"]["gps_location"] == "Present"
    assert "32" not in str(result["metadata"]["gps_location"])


def test_stable_diffusion_settings():
    assert "SA-004" in rules(
        "photo.png", png(parameters="a cat, Steps: 20, Sampler: Euler a"))


def test_xmp_ai_declaration():
    xmp = ('DigitalSourceType="http://cv.iptc.org/newscodes/'
           'digitalsourcetype/trainedAlgorithmicMedia"')
    assert "SA-005" in rules("photo.png", png(**{"XML:com.adobe.xmp": xmp}))


def test_chatbot_phrase():
    assert "SA-006" in rules(
        "essay.txt", b"As an AI language model, I cannot answer that.")


def test_person_named_claude_is_not_flagged():
    result = analyze_shadow_ai("a.docx", {"author": "Claude Dupont"})
    assert result["flags"] == []


def test_chatgpt_as_author_is_flagged():
    result = analyze_shadow_ai("a.docx", {"author": "ChatGPT"})
    assert result["flags"]


def pdf(password=None):
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    if password:
        writer.encrypt(password, algorithm="RC4-128")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_damaged_pdf_is_rejected():
    assert validate_file("a.pdf", pdf())["valid"]
    assert not validate_file("a.pdf", b"%PDF-1.4 broken")["valid"]
    assert not validate_file("a.pdf", pdf()[:120])["valid"]


def test_password_protected_pdf_is_accepted():
    assert validate_file("a.pdf", pdf("secret"))["valid"]
