"""Fills two empty forms in the ways people advise and looks if a person can see the answers: python fill.py"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pdfrw
import pikepdf
import pymupdf
import pypdf
import pypdfium2
from fillpdf import fillpdfs
from PIL import Image
from pikepdf.form import ExtendedAppearanceStreamGenerator, Form
from PyPDFForm import PdfWrapper
from reportlab.pdfgen.canvas import Canvas

data = json.loads(Path('fill.json').read_text('utf-8'))
data['values']['name'] = sys.argv[1] if len(sys.argv) > 1 else data['values']['name']  # python fill.py "Łukasz Żółć"
VALUES, OPTIONS, BOXES = data['values'], data['options'], data['boxes']
OUT = Path('filled')
number = OPTIONS['delivery'].index(VALUES['delivery'])


def empty_form(path):
    pdf = Canvas(path, pagesize=(595, 842), invariant=1)
    pdf.setFont('Helvetica', 10)
    for name, (x, y, width, height) in BOXES.items():
        pdf.drawString(50, y + 5, name)
        if name == 'insured':
            pdf.acroForm.checkbox(name=name, x=x, y=y, size=width)
        elif name == 'delivery':
            for i, option in enumerate(OPTIONS[name]):
                pdf.acroForm.radio(name=name, value=option, x=x + i * 100, y=y, size=width)
        elif name == 'country':
            pdf.acroForm.choice(name=name, options=OPTIONS[name], value=OPTIONS[name][0], x=x, y=y, width=width, height=height)
        else:
            pdf.acroForm.textfield(name=name, x=x, y=y, width=width, height=height, fieldFlags='multiline' if name == 'notes' else '')
    pdf.save()


def with_pdfrw(form, path, ask=False):
    pdf = pdfrw.PdfReader(form)
    for box in pdf.pages[0].Annots:
        field = box if box.T else box.Parent
        value = VALUES[field.T.to_unicode()]
        if field.FT != '/Btn':
            field.V = pdfrw.PdfString.from_unicode(value)
            continue
        on = next(state for state in box.AP.N.keys() if state != '/Off')
        if value is True or on in (f'/{value}', f'/{number}'):
            field.V = box.AS = pdfrw.PdfName(on[1:])
    if ask:
        pdf.Root.AcroForm.NeedAppearances = pdfrw.PdfObject('true')
    pdfrw.PdfWriter().write(path, pdf)


def with_fillpdf(form, path):
    states = pypdf.PdfReader(form).get_fields()['delivery']['/_States_']
    delivery = VALUES['delivery'] if f"/{VALUES['delivery']}" in states else str(number)
    fillpdfs.write_fillable_pdf(form, path, {**VALUES, 'insured': 'Yes', 'delivery': delivery})


def with_pypdf(form, path):
    pdf = pypdf.PdfWriter(clone_from=form)
    states = pypdf.PdfReader(form).get_fields()['delivery']['/_States_']
    delivery = f"/{VALUES['delivery']}" if f"/{VALUES['delivery']}" in states else f'/{number}'
    pdf.update_page_form_field_values(pdf.pages[0], {**VALUES, 'insured': '/Yes', 'delivery': delivery})
    pdf.write(path)


def with_pymupdf(form, path):
    pdf = pymupdf.open(form)
    for box in pdf[0].widgets():
        value = VALUES[box.field_name]
        if box.field_name == 'delivery':
            value = str(box.on_state()) in (value, str(number))
            if not value:
                continue
        box.field_value = value
        box.update()
    pdf.save(path)


def with_pypdfform(form, path, ask=False):
    pdf = PdfWrapper(form, need_appearances=ask)
    insured = True if 'boolean' in pdf.schema['properties']['insured']['type'] else 0  # It takes the tick box of pdf-lib for a choice.
    pdf.fill({**VALUES, 'delivery': number, 'insured': insured}).write(path)


def with_pikepdf(form, path):
    with pikepdf.open(form) as pdf:
        fields = Form(pdf, ExtendedAppearanceStreamGenerator)
        for name, value in VALUES.items():
            if name == 'delivery':
                fields[name].selected = fields[name].options[number]
            elif name == 'insured':
                fields[name].checked = True
            else:
                fields[name].value = value
        pdf.save(path)


def with_pdf_lib(form, path):
    done = subprocess.run(['node', 'fill.mjs', form, path, VALUES['name']], capture_output=True, text=True, encoding='utf-8')
    if done.returncode:
        raise ValueError(re.search('Error: .*', done.stderr)[0])


def chrome(file):  # PDFium is the PDF reader of Chrome.
    pdf = pypdfium2.PdfDocument(file)
    pdf.init_forms()
    return pdf[0].render(scale=2).to_pil()


def mupdf(file):
    picture = pymupdf.open(file)[0].get_pixmap(dpi=144)
    return Image.frombytes('RGB', (picture.width, picture.height), picture.samples)


def pdfjs(file):
    subprocess.run(['node', 'draw.mjs', str(file)], check=True)
    return Image.open(re.sub('pdf$', 'pdfjs.png', str(file)))


WAYS = {
    'pdfrw': with_pdfrw,
    'pdfrw, NeedAppearances': lambda form, path: with_pdfrw(form, path, ask=True),
    'fillpdf': with_fillpdf,
    'pypdf': with_pypdf,
    'PyMuPDF': with_pymupdf,
    'PyPDFForm': with_pypdfform,
    'PyPDFForm, need_appearances': lambda form, path: with_pypdfform(form, path, ask=True),
    'pikepdf': with_pikepdf,
    'pdf-lib': with_pdf_lib,
}


def part(picture, name):
    x, y, width, height = BOXES[name]
    width = 220 if name == 'delivery' else width
    return picture.convert('L').crop((2 * x + 4, 2 * (842 - y - height) + 4, 2 * (x + width) - 4, 2 * (842 - y) - 4))


def differs(a, b):
    return sum(abs(p - q) > 90 for p, q in zip(a.getdata(), b.getdata())) > 12


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    empty_form('files/empty/reportlab.pdf')
    result = {}
    for maker in ('reportlab', 'pdf-lib'):
        form = f'files/empty/{maker}.pdf'
        empty = {viewer.__name__: viewer(form) for viewer in (chrome, mupdf, pdfjs)}
        for way, fill in WAYS.items():
            path = OUT / f"{maker}-{way.replace(', ', '-')}.pdf"
            for old in OUT.glob(f'{path.stem}.*'):
                old.unlink()
            row = result.setdefault(maker, {})[way] = {}
            try:
                fill(form, str(path))
            except Exception as error:
                row['error'] = f'{type(error).__name__}: {error}'[:110]
                print(maker, '|', way, '|', row['error'])
                continue
            fields = pypdf.PdfReader(path).get_fields()
            row['saved'] = [n for n in VALUES if fields.get(n, {}).get('/V') not in (None, '', '/Off', OPTIONS['country'][0])]
            for viewer in (chrome, mupdf, pdfjs):
                picture = viewer(path)
                picture.save(path.with_suffix(f'.{viewer.__name__}.png'))
                row[viewer.__name__] = [n for n in VALUES if differs(part(picture, n), part(empty[viewer.__name__], n))]
            print(maker, '|', way, *(f'| {what} {len(names)}' + (f' without {", ".join(set(VALUES) - set(names))}' if 4 < len(names) < 8 else '') for what, names in row.items()))
    if len(sys.argv) == 1:
        Path('filled.json').write_text(json.dumps(result, indent=1), 'utf-8')
