from pathlib import Path
from io import BytesIO
from PIL import Image, ExifTags
from pypdf import PdfReader
from docx import Document

from core.hashing import calculate_sha256
from core.validation import validate_file


MAX_TEXT_LENGTH = 100_000
MAX_PDF_PAGES = 100


def extract_metadata(filename: str, data: bytes) -> dict:

    validation = validate_file(filename, data)

    result = {
        "filename": filename,
        "extension": Path(filename).suffix.lower(),
        "size_bytes": len(data),
        "sha256": calculate_sha256(data),
        "status": "not_assessed",
        "metadata": {},
        "extracted_text": "",
        "warnings": []
    }

    if not validation["valid"]:
        result["status"] = "rejected"
        result["warnings"].append(validation["message"])
        return result

    extension = result["extension"]

    try:
        if extension in {".png", ".jpg", ".jpeg"}:

            with Image.open(BytesIO(data)) as image:

                result["metadata"] = {
                    "format": image.format,
                    "width": image.width,
                    "height": image.height,
                    "color_mode": image.mode
                }

                for key, value in image.getexif().items():
                    tag = ExifTags.TAGS.get(key, str(key))

                    if tag in {
                        "Make", "Model", "Software",
                        "DateTime", "DateTimeOriginal",
                        "Artist", "Copyright"
                    }:
                        result["metadata"][tag] = str(value)[:1000]

                for key in (
                    "Software", "Author", "Creation Time",
                    "Description"
                ):
                    if key in image.info:
                        result["metadata"][key] = str(
                            image.info[key]
                        )[:1000]

        elif extension == ".pdf":

            reader = PdfReader(BytesIO(data))

            if reader.is_encrypted:
                result["warnings"].append("Encrypted PDF.")
                return result

            metadata = reader.metadata or {}

            result["metadata"] = {
                "page_count": len(reader.pages),
                "title": str(metadata.get("/Title", "")),
                "author": str(metadata.get("/Author", "")),
                "creator": str(metadata.get("/Creator", "")),
                "producer": str(metadata.get("/Producer", "")),
                "creation_date": str(
                    metadata.get("/CreationDate", "")
                ),
                "modification_date": str(
                    metadata.get("/ModDate", "")
                )
            }

            parts = []
            remaining = MAX_TEXT_LENGTH

            for page in reader.pages[:MAX_PDF_PAGES]:
                text = page.extract_text() or ""
                parts.append(text[:remaining])
                remaining -= len(parts[-1])

                if remaining <= 0:
                    break

            result["extracted_text"] = "\n".join(parts)

            if len(reader.pages) > MAX_PDF_PAGES or remaining <= 0:
                result["warnings"].append(
                    "Text extraction limited by scan settings."
                )

        elif extension == ".docx":

            document = Document(BytesIO(data))
            properties = document.core_properties

            result["metadata"] = {
                "title": properties.title,
                "author": properties.author,
                "last_modified_by": properties.last_modified_by,
                "created": str(properties.created or ""),
                "modified": str(properties.modified or ""),
                "revision": properties.revision,
                "paragraph_count": len(document.paragraphs)
            }

            result["extracted_text"] = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )[:MAX_TEXT_LENGTH]

        elif extension == ".txt":

            text = data.decode("utf-8-sig")

            result["metadata"] = {
                "encoding": "UTF-8",
                "character_count": len(text),
                "word_count": len(text.split()),
                "line_count": len(text.splitlines())
            }

            result["extracted_text"] = text[:MAX_TEXT_LENGTH]

        if extension in {".pdf", ".docx", ".txt"}:
            if not result["extracted_text"].strip():
                result["warnings"].append(
                    "No readable text extracted."
                )

        result["status"] = "success"

    except Exception as error:
        result["status"] = "error"
        result["warnings"].append(
            f"Extraction failed: {type(error).__name__}"
        )

    return result