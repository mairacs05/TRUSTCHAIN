from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from PIL import Image


ALLOWED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".txt", ".docx"
}

MAX_FILE_SIZE = 100 * 1024 * 1024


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

        elif extension in {".png", ".jpg", ".jpeg"}:
            with Image.open(BytesIO(data)) as image:
                expected = (
                    "PNG" if extension == ".png" else "JPEG"
                )

                if image.format != expected:
                    return result(False, "Image format mismatch.")

                if image.width * image.height > 25_000_000:
                    return result(False, "Image dimensions exceed limit.")

                image.verify()

        elif extension == ".docx":
            with ZipFile(BytesIO(data)) as archive:
                members = archive.infolist()

                if len(members) > 1000:
                    return result(False, "Too many archive entries.")

                if sum(m.file_size for m in members) > 50 * 1024 * 1024:
                    return result(False, "Unsafe decompressed size.")

                required = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required.issubset(archive.namelist()):
                    return result(False, "Invalid DOCX structure.")

        elif extension == ".txt":
            text = data.decode("utf-8-sig")

            if any(
                ord(char) < 32 and char not in "\n\r\t"
                for char in text
            ):
                return result(False, "Invalid text content.")

    except Exception:
        return result(False, "Invalid or corrupted file.")

    return result(True, "File validation passed.")
