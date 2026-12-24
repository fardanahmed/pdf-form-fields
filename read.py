"""The ways people advise to read the fields of a PDF form, in Python.

The first one is the most upvoted answer to https://stackoverflow.com/questions/3984003. It was written for Python 2;
its bytes are turned into text here, so that only what it finds counts.
"""

import pdfplumber
import pymupdf
import pypdf
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import resolve1
from pdfminer.utils import decode_text

pymupdf.TOOLS.mupdf_display_errors(False)


def plain(v):
    if isinstance(v, bytes):
        return decode_text(v)
    if isinstance(v, list):
        return [plain(x) for x in v]
    return v if v is None else str(getattr(v, "name", v))


def top_answer(path):
    with open(path, "rb") as fp:
        parser = PDFParser(fp)
        doc = PDFDocument(parser)
        fields = resolve1(doc.catalog["AcroForm"])["Fields"]
        return {plain(f.get("T")): plain(f.get("V")) for f in map(resolve1, fields)}


def pypdf_text_fields(path):
    return pypdf.PdfReader(path).get_form_text_fields(full_qualified_name=True)


def pypdf_fields(path):
    fields = pypdf.PdfReader(path).get_fields() or {}
    return {name: f.value for name, f in fields.items() if f.field_type}


def pymupdf_widgets(path):
    out = {}
    for page in pymupdf.open(path):
        for w in page.widgets():
            # A radio button is one widget for each choice, and all but one say "Off".
            if out.get(w.field_name) in (None, "", "Off"):
                out[w.field_name] = w.field_value
    return out


def page_text(path):
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() for page in pdf.pages)


WAYS = {
    "pdfminer, the top answer": top_answer,
    "pypdf get_form_text_fields": pypdf_text_fields,
    "pypdf get_fields": pypdf_fields,
    "PyMuPDF widgets": pymupdf_widgets,
}
