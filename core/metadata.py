
from pathlib import Path
from io import BytesIO

from PIL import Image, ExifTags
from pypdf import PdfReader
from docx import Document

from core.hashing import calculate_sha256
from core.validation import validate_file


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
    incomplete = False

    try:

        # IMAGE METADATA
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
                        result["metadata"][tag] = str(value)

                for key in (
                    "Software", "Author",
                    "Creation Time", "Description"
                ):
                    if key in image.info:
                        result["metadata"][key] = str(
                            image.info[key]
                        )

        # PDF METADATA AND TEXT
        elif extension == ".pdf":

            reader = PdfReader(BytesIO(data))

            if reader.is_encrypted:
                result["warnings"].append(
                    "Encrypted PDF. Content could not be assessed."
                )
                return result

            metadata = reader.metadata or {}

            result["metadata"] = {
                "page_count": len(reader.pages),
                "title": str(metadata.get("/Title") or ""),
                "author": str(metadata.get("/Author") or ""),
                "creator": str(metadata.get("/Creator") or ""),
                "producer": str(metadata.get("/Producer") or ""),
                "creation_date": str(
                    metadata.get("/CreationDate") or ""
                ),
                "modification_date": str(
                    metadata.get("/ModDate") or ""
                )
            }

            parts = []
            pages_processed = 0
            pages_with_text = 0
            failed_pages = []

            # Process every page without a fixed page limit.
            for page_number, page in enumerate(
                reader.pages, start=1
            ):
                try:
                    text = page.extract_text() or ""
                    parts.append(text)

                    pages_processed += 1

                    if text.strip():
                        pages_with_text += 1

                except Exception:
                    failed_pages.append(page_number)

            result["extracted_text"] = "\n".join(parts)

            result["metadata"].update({
                "pages_processed": pages_processed,
                "pages_with_readable_text": pages_with_text,
                "pages_without_readable_text":
                    pages_processed - pages_with_text,
                "pages_failed": len(failed_pages),
                "extracted_character_count":
                    len(result["extracted_text"])
            })

            if failed_pages:
                incomplete = True

                result["warnings"].append(
                    "Text extraction failed on pages: "
                    + ", ".join(map(str, failed_pages))
                )

            if pages_with_text < pages_processed:
                result["warnings"].append(
                    "Some pages contain no extractable text. "
                    "Scanned images may require OCR."
                )

        # DOCX METADATA AND TEXT
        elif extension == ".docx":

            document = Document(BytesIO(data))
            properties = document.core_properties

            parts = [
                paragraph.text
                for paragraph in document.paragraphs
            ]

            for table in document.tables:
                for row in table.rows:
                    seen_cells = set()

                    for cell in row.cells:
                        if cell._tc in seen_cells:
                            continue

                        seen_cells.add(cell._tc)
                        parts.append(cell.text)

            result["extracted_text"] = "\n".join(parts)

            result["metadata"] = {
                "title": properties.title or "",
                "author": properties.author or "",
                "last_modified_by":
                    properties.last_modified_by or "",
                "created": str(properties.created or ""),
                "modified": str(properties.modified or ""),
                "revision": properties.revision,
                "paragraph_count": len(document.paragraphs),
                "table_count": len(document.tables),
                "extracted_character_count":
                    len(result["extracted_text"])
            }

        # TXT METADATA AND TEXT
        elif extension == ".txt":

            text = data.decode("utf-8-sig")

            result["metadata"] = {
                "encoding": "UTF-8",
                "character_count": len(text),
                "word_count": len(text.split()),
                "line_count": len(text.splitlines())
            }

            result["extracted_text"] = text

        # EXTRACTION WARNINGS
        if extension in {".pdf", ".docx", ".txt"}:

            if not result["extracted_text"].strip():
                result["warnings"].append(
                    "No readable text extracted."
                )

        result["status"] = (
            "partial" if incomplete else "success"
        )

    except Exception as error:

        result["status"] = "error"

        result["warnings"].append(
            f"Extraction failed: {type(error).__name__}"
        )

    return result
