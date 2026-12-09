from pathlib import Path
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from docx import Document
from reportlab.pdfgen import canvas


folder = Path(__file__).resolve().parent

# TXT sample
(folder / "sample.txt").write_text(
    "TRUSTCHAIN Information Security Project",
    encoding="utf-8"
)

# PNG sample
image = Image.new("RGB", (640, 480), "navy")

metadata = PngInfo()
metadata.add_text("Software", "TRUSTCHAIN Test Generator")
metadata.add_text("Author", "TRUSTCHAIN Team")

image.save(folder / "sample.png", pnginfo=metadata)

# JPEG sample
image.save(folder / "sample.jpg", quality=95)

# PDF sample
pdf = canvas.Canvas(str(folder / "sample.pdf"))
pdf.setTitle("TRUSTCHAIN Security Audit Sample")
pdf.setAuthor("TRUSTCHAIN Team")
pdf.drawString(50, 750, "Information Security Project")
pdf.drawString(50, 720, "File Integrity and Provenance Testing")
pdf.save()

# DOCX sample
document = Document()
document.core_properties.author = "TRUSTCHAIN Team"
document.core_properties.title = "Security Audit Sample"
document.add_heading("TRUSTCHAIN", 0)
document.add_paragraph(
    "This document is used for file integrity testing."
)
document.save(folder / "sample.docx")

print("All five sample files generated successfully.")

for file in sorted(folder.glob("sample.*")):
    print(f"{file.name}: {file.stat().st_size} bytes")