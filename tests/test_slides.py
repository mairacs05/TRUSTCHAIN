"""PowerPoint files: text, notes, details and unsafe input."""
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from core.metadata import extract_metadata
from core.pipeline import audit_file
from core.slides import read_presentation
from core.validation import validate_file
from scripts.make_c2pa_fixtures import make_signer, sign

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"')
AI_POINTS = [
    "Artificial intelligence enables organizations to streamline processes",
    "Data-driven insights support better strategic decision making",
    "Ethical considerations play a crucial role in responsible adoption",
    "Robust governance frameworks ensure transparency and accountability",
    "Continuous learning empowers teams to adapt to evolving challenges",
    "Collaboration between humans and machines unlocks new opportunities",
    "Scalable solutions drive sustainable growth across industries",
    "A proactive strategy builds long-term trust and resilience",
]


def shape(*lines, kind="body"):
    text = "".join(f"<a:p><a:r><a:t>{x}</a:t></a:r></a:p>" for x in lines)
    return (f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="{kind}"/></p:nvPr>'
            f"</p:nvSpPr><p:txBody>{text}</p:txBody></p:sp>")


def slide(*shapes):
    return f"<p:sld {NS}>{''.join(shapes)}</p:sld>"


def pptx(slides, author="", **extra):
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
            'content-types"><Default Extension="xml" '
            'ContentType="application/xml"/></Types>'))
        archive.writestr("ppt/presentation.xml", f"<p:presentation {NS}/>")
        archive.writestr("docProps/core.xml", (
            '<c:coreProperties xmlns:c="c" xmlns:dc="d">'
            f"<dc:creator>{author}</dc:creator></c:coreProperties>"))
        for number, content in enumerate(slides, 1):
            archive.writestr(f"ppt/slides/slide{number}.xml", content)
        for name, content in extra.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def test_slides_are_read_in_order_without_footers():
    data = pptx([slide(shape(f"point {i}"), shape("7", kind="sldNum"),
                       shape("footer", kind="ftr")) for i in range(1, 12)])
    result = extract_metadata("a.pptx", data)
    assert result["status"] == "success"
    assert result["metadata"]["slide_count"] == 11
    assert result["extracted_text"].split("\n") == [
        f"point {i}" for i in range(1, 12)]


def test_notes_and_smartart_are_read_and_old_copies_are_not():
    copy = f"<mc:Fallback>{shape('old copy')}</mc:Fallback>"
    rels = ('<r xmlns="x"><i Target="../notesSlides/notesSlide1.xml"/>'
            '<i Target="../diagrams/data1.xml"/></r>')
    deck = read_presentation(pptx([slide(shape("title"), copy)], **{
        "ppt/slides/_rels/slide1.xml.rels": rels,
        "ppt/notesSlides/notesSlide1.xml": slide(shape("speaker note")),
        "ppt/diagrams/data1.xml": slide(shape("diagram word")),
    }))
    assert deck["text"] == "title\ndiagram word\nspeaker note"
    assert deck["slides_with_notes"] == 1


def test_slide_without_text_gives_a_notice():
    result = extract_metadata("a.pptx", pptx([slide(shape("hi")), slide()]))
    assert any("Some slides" in text for text in result["warnings"])


def test_ai_slides_with_tool_name_are_suspicious():
    result = audit_file(
        "a.pptx", pptx([slide(shape(*AI_POINTS))], author="ChatGPT"))
    assert result["ai_result"]["label"] == "likely_ai"
    assert "bullet points" in result["ai_result"]["reason"]
    assert result["verdict"] == "Suspicious"


def test_wrong_files_named_pptx_are_rejected():
    assert not validate_file("a.pptx", b"PK\x03\x04 broken")["valid"]
    assert not validate_file("a.docx", pptx([slide()]))["valid"]


def test_xml_entities_are_not_expanded():
    evil = ('<!DOCTYPE x [<!ENTITY a "SECRET">]>'
            f"<p:sld {NS}><a:p><a:r><a:t>&a;</a:t></a:r></a:p></p:sld>")
    assert "SECRET" not in read_presentation(pptx([evil]))["text"]


def test_signed_presentation_and_later_change():
    signer, _ = make_signer("Slides Test")
    signed = sign(pptx([slide(shape("original"))]), "pptx", "humanEdits",
                  "a.pptx", "Test", signer)
    assert audit_file("a.pptx", signed)["c2pa_result"]["status"] == "valid"

    changed = BytesIO()
    with ZipFile(BytesIO(signed)) as old, ZipFile(changed, "w") as new:
        for item in old.infolist():
            new.writestr(item, old.read(item).replace(b"original", b"changed!"))
    result = audit_file("a.pptx", changed.getvalue())
    assert result["c2pa_result"]["status"] == "invalid"
    assert result["verdict"] == "Suspicious"
