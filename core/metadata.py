
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import re

from PIL import Image, ExifTags
from pypdf import PdfReader
from docx import Document

from core.hashing import calculate_sha256
from core.slides import read_presentation
from core.validation import decode_text, validate_file

MAX_VALUE_LENGTH = 300

# Text chunks that image generators write into PNG files.
GENERATOR_CHUNKS = {
    "parameters": "Stable Diffusion WebUI",
    "prompt": "ComfyUI",
    "workflow": "ComfyUI",
    "invokeai_metadata": "InvokeAI",
    "sd-metadata": "InvokeAI",
}


def shorten(value):
    text = " ".join(str(value).replace("\x00", "").split())
    if len(text) > MAX_VALUE_LENGTH:
        return text[:MAX_VALUE_LENGTH] + "..."
    return text


def read_ai_declaration(data, image):
    """Find the IPTC source type inside XMP, without parsing XML."""
    xmp = image.info.get("xmp") or image.info.get("XML:com.adobe.xmp") or b""
    if isinstance(xmp, str):
        xmp = xmp.encode("utf-8", "ignore")
    match = re.search(
        rb"digitalsourcetype/(\w*[tT]rainedAlgorithmicMedia)", xmp)
    return match.group(1).decode() if match else None


def read_office_application(data):
    """Name of the program that saved a Word or PowerPoint file."""
    try:
        with ZipFile(BytesIO(data)) as archive:
            with archive.open("docProps/app.xml") as entry:
                content = entry.read(64 * 1024)
        match = re.search(rb"<Application>([^<]{1,200})</Application>",
                          content)
        return match.group(1).decode("utf-8", "ignore") if match else ""
    except KeyError:
        return ""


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

                exif = image.getexif()
                tags = {**exif, **exif.get_ifd(ExifTags.IFD.Exif)}

                # Only report that a location exists, never where.
                if exif.get_ifd(ExifTags.IFD.GPSInfo):
                    result["metadata"]["gps_location"] = "Present"
                    result["warnings"].append(
                        "This photo contains the location where it was "
                        "taken. Remove it before sharing publicly."
                    )

                for key, value in tags.items():

                    tag = ExifTags.TAGS.get(key, str(key))

                    if tag in {
                        "Make", "Model", "Software",
                        "DateTime", "DateTimeOriginal",
                        "Artist", "Copyright"
                    }:
                        result["metadata"][tag] = shorten(value)

                for key in (
                    "Software", "Author",
                    "Creation Time", "Description", "Comment"
                ):
                    if key in image.info:
                        result["metadata"][key] = shorten(
                            image.info[key]
                        )

                for key, tool in GENERATOR_CHUNKS.items():
                    if key in image.info:
                        result["metadata"]["ai_generator"] = tool
                        result["metadata"]["generation_settings"] = (
                            shorten(image.info[key])
                        )
                        break

                declared = read_ai_declaration(data, image)
                if declared:
                    result["metadata"]["declared_source"] = declared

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
                "comments": shorten(properties.comments or ""),
                "keywords": shorten(properties.keywords or ""),
                "application": read_office_application(data),
                "paragraph_count": len(document.paragraphs),
                "table_count": len(document.tables),
                "extracted_character_count":
                    len(result["extracted_text"])
            }

        # PPTX METADATA AND TEXT
        elif extension == ".pptx":

            deck = read_presentation(data)

            result["extracted_text"] = deck["text"]

            result["metadata"] = {
                **{
                    key: shorten(value)
                    for key, value in deck["properties"].items()
                },
                "application": read_office_application(data),
                "slide_count": deck["slide_count"],
                "slides_with_readable_text": deck["slides_with_text"],
                "slides_with_notes": deck["slides_with_notes"],
                "extracted_character_count":
                    len(result["extracted_text"])
            }

            if deck["slides_with_text"] < deck["slide_count"]:
                result["warnings"].append(
                    "Some slides have no readable text. "
                    "Text inside pictures is not checked."
                )

        # TXT METADATA AND TEXT
        elif extension == ".txt":

            text, encoding = decode_text(data)

            result["metadata"] = {
                "encoding": encoding,
                "character_count": len(text),
                "word_count": len(text.split()),
                "line_count": len(text.splitlines())
            }

            result["extracted_text"] = text

        # EXTRACTION WARNINGS
        if extension in {".pdf", ".docx", ".pptx", ".txt"}:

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
