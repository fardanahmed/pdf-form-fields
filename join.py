"""Joins three filled forms into one PDF in eight ways and counts which answers are left: python join.py"""

import json
import subprocess
import tempfile
import warnings
from pathlib import Path

import pikepdf
import pymupdf
import pypdf
import pypdfium2
from reportlab.pdfgen import canvas

PEOPLE = json.loads(Path("joined-forms.json").read_text(encoding="utf8"))
ANSWERS = [p[name] for p in PEOPLE for name in ("applicant", "amount")]


# Three programs that make forms. The first two keep the field and its box on the page apart, the third makes one object.
def by_pdf_lib(folder):
    subprocess.run(["node", "join.mjs", "make", folder], check=True)


def by_pymupdf(folder):
    text, tick = pymupdf.PDF_WIDGET_TYPE_TEXT, pymupdf.PDF_WIDGET_TYPE_CHECKBOX
    for n, person in enumerate(PEOPLE, 1):
        pdf = pymupdf.open()
        page = pdf.new_page(width=420, height=300)
        for name, kind, box in (("applicant", text, (40, 56, 340, 80)), ("amount", text, (40, 116, 340, 140)), ("first_time", tick, (40, 174, 56, 190))):
            field = pymupdf.Widget()
            field.field_name, field.field_type, field.rect, field.field_value = name, kind, pymupdf.Rect(box), person[name]
            page.add_widget(field)
        pdf.save(f"{folder}/form-{n}.pdf")


def by_reportlab(folder):
    for n, person in enumerate(PEOPLE, 1):
        pdf = canvas.Canvas(f"{folder}/form-{n}.pdf", pagesize=(420, 300))
        pdf.drawString(40, 270, "Small grant application (made up)")
        pdf.acroForm.textfield(name="applicant", value=person["applicant"], x=40, y=220, width=300, height=24)
        pdf.acroForm.textfield(name="amount", value=person["amount"], x=40, y=160, width=300, height=24)
        pdf.acroForm.checkbox(name="first_time", checked=person["first_time"], x=40, y=110, size=16)
        pdf.showPage()
        pdf.save()


# Eight ways to join them.
def pypdf_append(forms, out):
    pdf = pypdf.PdfWriter()
    for form in forms:
        pdf.append(form)
    pdf.write(out)


def pypdf_add_page(forms, out):
    pdf = pypdf.PdfWriter()
    for form in forms:
        for page in pypdf.PdfReader(form).pages:
            pdf.add_page(page)
    pdf.write(out)


def pypdf_add_form_topname(forms, out):
    pdf = pypdf.PdfWriter()
    for n, form in enumerate(forms, 1):
        reader = pypdf.PdfReader(form)
        reader.add_form_topname(f"form{n}")
        pdf.append(reader)
    pdf.write(out)


def pymupdf_insert_pdf(forms, out):
    pdf = pymupdf.open()
    for form in forms:
        pdf.insert_pdf(pymupdf.open(form))
    pdf.save(out)


def pikepdf_pages_extend(forms, out):
    pdf = pikepdf.new()
    for form in forms:
        pdf.pages.extend(pikepdf.open(form).pages)
    pdf.save(out)


def pikepdf_add_pages_from(forms, out):
    pdf = pikepdf.new()
    for form in forms:
        pdf.add_pages_from(pikepdf.open(form))
    pdf.save(out)


def pdfium_import_pages(forms, out):
    pdf = pypdfium2.PdfDocument.new()
    for form in forms:
        pdf.import_pages(pypdfium2.PdfDocument(form))
    pdf.save(out)


def pdf_lib_copy_pages(forms, out):
    subprocess.run(["node", "join.mjs", "join", str(Path(forms[0]).parent)], check=True)


WAYS = {
    "pypdf append": pypdf_append,
    "pypdf add_page": pypdf_add_page,
    "pypdf add_form_topname, append": pypdf_add_form_topname,
    "PyMuPDF insert_pdf": pymupdf_insert_pdf,
    "pikepdf pages.extend": pikepdf_pages_extend,
    "pikepdf add_pages_from": pikepdf_add_pages_from,
    "PDFium import_pages": pdfium_import_pages,
    "pdf-lib copyPages": pdf_lib_copy_pages,
}


def left(file):
    """How many of the six written answers are in the list of the form, in the boxes on the pages, and to be seen."""
    listed = [field.get("/V") for field in (pypdf.PdfReader(file).get_fields() or {}).values()]
    with pymupdf.open(file) as pdf:
        boxes = [box.field_value for page in pdf for box in page.widgets()]
        seen = " ".join(page.get_text() for page in pdf)
    return {
        "in the list": sum(answer in listed for answer in ANSWERS),
        "in the boxes": sum(answer in boxes for answer in ANSWERS),
        "to be seen": sum(answer in seen for answer in ANSWERS),
        "names": [name for name in pypdf.PdfReader(file).get_fields() or {} if "applicant" in name],
    }


if __name__ == "__main__":
    warnings.simplefilter("ignore")  # pikepdf warns about pages.extend, the README says so
    results = {}
    for make in (by_pdf_lib, by_pymupdf, by_reportlab):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            make(folder)
            forms = [f"{folder}/form-{n}.pdf" for n in (1, 2, 3)]
            for way, join in WAYS.items():
                file = f"{folder}/{way}.pdf"
                join(forms, file)
                results.setdefault(way, {})[make.__name__[3:]] = left(file)
    Path("joined.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for way, by in results.items():
        print(f"{way:32}", *(f"{m}: {r['in the list']} listed, {r['in the boxes']} in boxes, {r['to be seen']} seen |" for m, r in by.items()))
