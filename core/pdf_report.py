"""Create the PDF audit report from finished audit results."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
    TableStyle)

INK = colors.HexColor("#19171B")
MUTED = colors.HexColor("#62585C")
LINE = colors.HexColor("#DAB8BD")
BLUE = colors.HexColor("#75020F")
PALE = colors.HexColor("#FAF3F4")
GREEN = colors.HexColor("#11794a")
AMBER = colors.HexColor("#95600a")
RED = colors.HexColor("#c0261f")

VERDICT_COLOURS = {
    "Verified": GREEN, "Needs review": AMBER, "Suspicious": RED}
AI_LABELS = {
    "declared_ai": "AI use declared in the file",
    "ai_traces": "AI tool traces in the file",
    "likely_ai": "Likely AI",
    "unclear": "Unclear",
    "likely_not_ai": "Likely not AI",
    "not_assessed": "Not checked",
}
C2PA_LABELS = {
    "valid": "Valid", "invalid": "Broken", "absent": "None found",
    "unsupported": "Not possible for this file type",
    "error": "Could not be read", "not_assessed": "Not checked",
}
HASH_LABELS = {
    "match": "Matches the trusted hash",
    "mismatch": "Does not match the trusted hash",
    "invalid_reference": "The given hash was not valid",
    "not_assessed": "No trusted hash was given",
}


def style(name, size=9.5, colour=INK, bold=False, **extra):
    return ParagraphStyle(
        name, fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size, leading=size * 1.42, textColor=colour, **extra)


BODY = style("body")
SMALL = style("small", 8, MUTED)
BOLD = style("bold", bold=True)
HEAD = style(
    "head", 12, bold=True, spaceBefore=10, spaceAfter=3, keepWithNext=1)
TITLE = style("title", 19, bold=True, wordWrap="CJK")
CELL = style("cell", wordWrap="CJK")


def text(value, kind=BODY):
    # Built-in PDF fonts only hold Latin characters.
    safe = str(value).encode("cp1252", "replace").decode("cp1252")
    return Paragraph(escape(safe), kind)


def table(rows, widths, extra=()):
    item = Table(rows, colWidths=widths, hAlign="LEFT")
    item.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        *extra]))
    return item


def score_text(result):
    return "No score" if result["score"] is None else f"{result['score']}"


def verdict_panel(result):
    colour = VERDICT_COLOURS.get(result["verdict"], MUTED)
    score = text(score_text(result), style(
        "score", 30 if result["score"] is not None else 15,
        colour, True, alignment=TA_RIGHT))
    caption = text(
        "trust score out of 100" if result["score"] is not None
        else "too little evidence",
        style("caption", 8, MUTED, alignment=TA_RIGHT))
    reasons = [text(reason) for reason in result["explanations"]]
    left = [text(result["verdict"], style("verdict", 17, colour, True)),
            Spacer(1, 3), *reasons]
    panel = Table([[left, [score, Spacer(1, 2), caption]]],
                  colWidths=[120 * mm, 46 * mm])
    panel.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]))
    return panel


def check_rows(result):
    c2pa, ai = result["c2pa_result"], result["ai_result"]
    signature = c2pa["reason"] or ""
    if c2pa.get("signer"):
        signature += f" Signed by: {c2pa['signer']}."
    likelihood = ai.get("ai_likelihood")
    ai_value = AI_LABELS.get(ai.get("label") or "not_assessed")
    if likelihood is not None:
        # A model is never fully certain, so never print 0% or 100%.
        ai_value += f" ({min(max(likelihood, 0.01), 0.99):.0%})"
    if result["ai_origin"] == "declared_ai":
        ai_value = f"{AI_LABELS['declared_ai']}. Model: {ai_value}"
    flags = result["rule_flags"]
    if result["rule_status"] != "success":
        traces, detail = "Not checked", "The policy could not be read."
    elif flags:
        traces = f"{len(flags)} found"
        detail = " ".join(
            f"{flag['rule_id']}: {flag['reason']} "
            f"({', '.join(map(str, flag['matched_indicators']))})."
            for flag in flags)
    else:
        traces, detail = "None found", "No known AI tool names or settings."
    return [
        ("Digital signature", C2PA_LABELS.get(c2pa["status"]), signature),
        ("Trusted hash",
         HASH_LABELS.get(result["integrity_result"]["status"]), ""),
        ("AI content", ai_value, ai.get("reason") or ""),
        ("AI tool traces", traces, detail),
    ]


def file_section(result):
    story = [text(result["filename"], TITLE), Spacer(1, 2),
             text(f"{result['size_bytes']:,} bytes, scanned "
                  f"{result['scan_timestamp'][:19].replace('T', ' ')} UTC",
                  SMALL), Spacer(1, 9), verdict_panel(result)]

    if result["scan_status"] == "rejected":
        return story + [Spacer(1, 8), *[
            text(warning) for warning in result["warnings"]]]

    if result["recommendations"]:
        story += [text("What to do", HEAD), *[
            text(item) for item in result["recommendations"]]]

    story += [text("What was checked", HEAD), table([
        [text(name, BOLD), text(value, BOLD), text(detail)]
        for name, value, detail in check_rows(result)
    ], [34 * mm, 46 * mm, 86 * mm])]

    story.append(KeepTogether([
        text("How the score was made", HEAD),
        table([[text("Part", SMALL), text("Weight", SMALL),
                text("Result", SMALL)], *[
            [text(item["name"]), text(f"{item['weight']:.0%}"),
             text("No evidence, left out" if item["value"] is None
                  else f"{item['value']} / 100")]
            for item in result["score_breakdown"]]],
              [80 * mm, 35 * mm, 51 * mm]),
        Spacer(1, 4),
        text("The score is the weighted average of the parts that have "
             "evidence. A broken signature or hash limits it to 20, and a "
             "file without proof of origin cannot pass 70.",
             SMALL)]))

    story += [text("File fingerprint (SHA-256)", HEAD),
              text(result["sha256"], ParagraphStyle(
                  "mono", fontName="Courier", fontSize=9, leading=13,
                  textColor=INK, wordWrap="CJK"))]

    cells = []
    for key, value in result["metadata"].items():
        if value not in ("", None):
            cells += [text(key.replace("_", " ").capitalize(), SMALL),
                      text(value, CELL)]
    if cells:
        # Two details on each row keep the report short.
        cells += [""] * (-len(cells) % 4)
        story += [text("Details stored in the file", HEAD),
                  table([cells[i:i + 4] for i in range(0, len(cells), 4)],
                        [28 * mm, 55 * mm, 28 * mm, 55 * mm])]

    if result["warnings"]:
        story += [text("Notes", HEAD), *[
            text(item) for item in dict.fromkeys(result["warnings"])]]
    return story


def logo(canvas, left, bottom, size):
    """The three file layers, same shape as on the website."""
    unit = size / 32
    lines = [
        (INK, [(16, 27), (27, 21.5), (16, 16), (5, 21.5), (16, 27)]),
        (BLUE, [(5, 16), (16, 10.5), (27, 16)]),
        (BLUE, [(5, 10.5), (16, 5), (27, 10.5)]),
    ]
    canvas.setLineWidth(0.9)
    canvas.setLineJoin(1)
    for colour, points in lines:
        canvas.setStrokeColor(colour)
        path = canvas.beginPath()
        path.moveTo(left + points[0][0] * unit, bottom + points[0][1] * unit)
        for x, y in points[1:]:
            path.lineTo(left + x * unit, bottom + y * unit)
        canvas.drawPath(path)


def footer(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        20 * mm, 12 * mm,
        "TRUSTCHAIN audit. AI results are estimates, not proof.")
    canvas.drawRightString(190 * mm, 12 * mm, f"Page {document.page}")
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(27.5 * mm, 284 * mm, "TRUST")
    canvas.setFillColor(BLUE)
    canvas.drawString(
        27.5 * mm + canvas.stringWidth("TRUST", "Helvetica-Bold", 10),
        284 * mm, "CHAIN")
    logo(canvas, 20 * mm, 282.4 * mm, 6 * mm)
    canvas.setStrokeColor(BLUE)
    canvas.setLineWidth(1.4)
    canvas.line(20 * mm, 280.5 * mm, 190 * mm, 280.5 * mm)
    canvas.restoreState()


def summary_section(results):
    rows = [[text(name, SMALL) for name in (
        "File", "Verdict", "AI content", "Score")]]
    for result in results:
        colour = VERDICT_COLOURS.get(result["verdict"], MUTED)
        rows.append([
            text(result["filename"], CELL),
            text(result["verdict"], style("v", 9.5, colour, True)),
            text(AI_LABELS.get(result["ai_origin"], "Not checked")),
            text("-" if result["score"] is None else result["score"], BOLD)])
    return [
        text("Audit report", TITLE), Spacer(1, 2),
        text(f"{len(results)} files, created "
             f"{datetime.now():%d %B %Y, %H:%M}", SMALL),
        Spacer(1, 10), table(rows, [70 * mm, 34 * mm, 48 * mm, 14 * mm])]


def generate_pdf_report(results) -> bytes:
    """Accept one audit result or a list of them."""
    if isinstance(results, dict):
        results = [results]
    story = []
    if len(results) > 1:
        story = [*summary_section(results), PageBreak()]
    for index, result in enumerate(results):
        if index:
            story.append(PageBreak())
        story += file_section(result)

    buffer = BytesIO()
    SimpleDocTemplate(
        buffer, pagesize=A4, title="TRUSTCHAIN audit report",
        author="TRUSTCHAIN", leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=24 * mm, bottomMargin=20 * mm,
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
