from io import BytesIO
from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import mm
from xml.sax.saxutils import escape
import re

def _plain_lines(text):
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            yield "H1", line[2:]
        elif line.startswith("## "):
            yield "H2", line[3:]
        elif line.startswith("### "):
            yield "H3", line[4:]
        elif line.startswith(("- ", "* ")):
            yield "BULLET", line[2:]
        else:
            yield "BODY", re.sub(r"\*\*(.*?)\*\*", r"\1", line)

def make_docx(title, content):
    doc = Document()
    doc.add_heading(title or "Job Description", 0)
    for kind, line in _plain_lines(content):
        if kind == "H1":
            doc.add_heading(line, level=1)
        elif kind == "H2":
            doc.add_heading(line, level=2)
        elif kind == "H3":
            doc.add_heading(line, level=3)
        elif kind == "BULLET":
            doc.add_paragraph(line, style="List Bullet")
        else:
            doc.add_paragraph(line)
    for style in doc.styles:
        if getattr(style, "font", None):
            style.font.name = "Arial"
            style.font.size = Pt(10)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()

def make_pdf(title, content):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
        topMargin=18*mm, bottomMargin=18*mm
    )
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(title or "Job Description"), styles["Title"]), Spacer(1, 8)]
    for kind, line in _plain_lines(content):
        safe = escape(line)
        if kind == "H1":
            story.append(Paragraph(safe, styles["Heading1"]))
        elif kind == "H2":
            story.append(Paragraph(safe, styles["Heading2"]))
        elif kind == "H3":
            story.append(Paragraph(safe, styles["Heading3"]))
        elif kind == "BULLET":
            story.append(Paragraph("• " + safe, styles["BodyText"]))
        else:
            story.append(Paragraph(safe, styles["BodyText"]))
        story.append(Spacer(1, 4))
    doc.build(story)
    return buffer.getvalue()
