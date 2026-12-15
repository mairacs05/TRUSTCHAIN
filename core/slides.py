"""Read the text and details of a PowerPoint (.pptx) file.

A .pptx file is a ZIP of XML parts. Only the parts that hold text are
opened, so pictures and videos are never unpacked.
"""
from io import BytesIO
from zipfile import ZipFile
import re

from lxml import etree


MAX_PART_SIZE = 20 * 1024 * 1024

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
# Old copy of a shape that PowerPoint keeps for older versions.
FALLBACK = ("{http://schemas.openxmlformats.org/markup-compatibility/2006}"
            "Fallback")

# Slide number, date and footers are not written content.
SKIPPED_PLACEHOLDERS = {"sldNum", "dt", "ftr", "hdr"}

# Name in docProps/core.xml -> our name
PROPERTIES = {
    "title": "title",
    "creator": "author",
    "lastModifiedBy": "last_modified_by",
    "created": "created",
    "modified": "modified",
    "revision": "revision",
    "description": "comments",
    "keywords": "keywords",
}


def read_part(archive, name):
    """Parse one XML part without entities or network access."""
    if archive.getinfo(name).file_size > MAX_PART_SIZE:
        raise ValueError("Presentation part is too large.")
    parser = etree.XMLParser(
        resolve_entities=False, no_network=True, load_dtd=False)
    return etree.fromstring(archive.read(name), parser)


def is_skipped(paragraph):
    for parent in paragraph.iterancestors():
        if parent.tag == FALLBACK:
            return True
        if parent.tag == P + "sp":
            placeholder = parent.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
            if placeholder is not None \
                    and placeholder.get("type") in SKIPPED_PLACEHOLDERS:
                return True
    return False


def read_text(root):
    lines = []
    for paragraph in root.iter(A + "p"):
        if is_skipped(paragraph):
            continue
        line = "".join(
            " " if node.tag == A + "br" else node.text or ""
            for node in paragraph.iter(A + "t", A + "br")).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def linked_parts(archive, names, slide, folder):
    """Parts of one kind (notes, diagrams) that a slide points to."""
    rels = slide.replace("slides/", "slides/_rels/") + ".rels"
    if rels not in names:
        return []
    targets = (
        str(item.get("Target", "")).rsplit("/", 1)
        for item in read_part(archive, rels))
    found = [
        f"ppt/{folder}/{target[1]}" for target in targets
        if len(target) == 2 and target[0].endswith(folder)]
    return [name for name in found if name in names]


def read_properties(archive, names):
    values = dict.fromkeys(PROPERTIES.values(), "")
    if "docProps/core.xml" in names:
        for item in read_part(archive, "docProps/core.xml"):
            if isinstance(item.tag, str):
                key = PROPERTIES.get(etree.QName(item).localname)
                if key:
                    values[key] = item.text or ""
    return values


def read_presentation(data):
    parts, with_text, with_notes = [], 0, 0
    with ZipFile(BytesIO(data)) as archive:
        names = set(archive.namelist())
        slides = sorted(
            (name for name in names
             if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)),
            key=lambda name: int(re.search(r"(\d+)\.xml$", name).group(1)))

        for slide in slides:
            text = [read_text(read_part(archive, slide))]
            # SmartArt keeps its words in a separate diagram part.
            text += [
                read_text(read_part(archive, name))
                for name in linked_parts(archive, names, slide, "diagrams")
                if "/data" in name]
            notes = [
                read_text(read_part(archive, name))
                for name in linked_parts(
                    archive, names, slide, "notesSlides")]
            with_text += any(text)
            with_notes += any(notes)
            parts += [part for part in text + notes if part]

        return {
            "text": "\n".join(parts),
            "slide_count": len(slides),
            "slides_with_text": with_text,
            "slides_with_notes": with_notes,
            "properties": read_properties(archive, names),
        }
