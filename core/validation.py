from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from PIL import Image
from pypdf import PdfReader


ALLOWED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".txt", ".docx", ".pptx"
}

MAX_FILE_SIZE = 100 * 1024 * 1024
MAX_PIXELS = 80_000_000

# Main part, most entries and largest unpacked size of an Office file.
# Presentations are full of pictures, so they may be larger.
OFFICE_LIMITS = {
    ".docx": ("word/document.xml", 1000, 50 * 1024 * 1024),
    ".pptx": ("ppt/presentation.xml", 5000, 300 * 1024 * 1024),
}

# Many phones save photos as MPO: a JPEG with an extra preview inside.
IMAGE_FORMATS = {
    ".png": {"PNG"},
    ".jpg": {"JPEG", "MPO"},
    ".jpeg": {"JPEG", "MPO"},
}


def decode_text(data: bytes) -> tuple[str, str]:
    """Return (text, encoding) for UTF-8, UTF-16 and Windows ANSI files."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "UTF-16"
    try:
        return data.decode("utf-8-sig"), "UTF-8"
    except UnicodeDecodeError:
        return data.decode("cp1252"), "Windows-1252"


def validate_file(filename: str, data: bytes) -> dict:
    extension = Path(filename).suffix.lower()

    def result(valid, message):
        return {
            "valid": valid,
            "filename": filename,
            "extension": extension,
            "size_bytes": len(data),
            "message": message
        }

    if extension not in ALLOWED_EXTENSIONS:
        return result(False, "Unsupported file format.")

    if not data:
        return result(False, "Empty file rejected.")

    if len(data) > MAX_FILE_SIZE:
        return result(False, "File exceeds 100 MB limit.")

    try:
        if extension == ".pdf":
            if not data.startswith(b"%PDF-"):
                return result(False, "Invalid PDF signature.")

            # A damaged PDF has no readable page list. Password-protected
            # files are fine: their pages are locked, not broken.
            reader = PdfReader(BytesIO(data))
            if not reader.is_encrypted and len(reader.pages) == 0:
                return result(False, "The PDF has no pages.")

        elif extension in {".png", ".jpg", ".jpeg"}:
            with Image.open(BytesIO(data)) as image:
                if image.format not in IMAGE_FORMATS[extension]:
                    return result(False, "Image format mismatch.")

                if image.width * image.height > MAX_PIXELS:
                    return result(False, "Image dimensions exceed limit.")

                image.verify()

        elif extension in OFFICE_LIMITS:
            main_part, max_entries, max_size = OFFICE_LIMITS[extension]

            with ZipFile(BytesIO(data)) as archive:
                members = archive.infolist()

                if len(members) > max_entries:
                    return result(False, "Too many archive entries.")

                if sum(m.file_size for m in members) > max_size:
                    return result(False, "Unsafe decompressed size.")

                required = {
                    "[Content_Types].xml",
                    main_part
                }

                if not required.issubset(archive.namelist()):
                    return result(False, f"Invalid {extension[1:].upper()} structure.")

        elif extension == ".txt":
            text, _ = decode_text(data)

            if any(
                ord(char) < 32 and char not in "\n\r\t\f"
                for char in text
            ):
                return result(False, "Invalid text content.")

    except Exception:
        return result(False, "Invalid or corrupted file.")

    return result(True, "File validation passed.")
