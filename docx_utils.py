from io import BytesIO

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph


def extract_paragraphs(file):
    """Return all body and table paragraphs in document order."""
    doc = Document(file)
    return [Paragraph(p, doc).text.replace("\n", " ")
            for p in doc.element.body.iter(qn("w:p"))]


def build_docx(paragraphs):
    doc = Document()
    for text in paragraphs:
        doc.add_paragraph(text)
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
