"""Flattens filled forms in the ways people advise and looks what is left: python flatten.py"""
import json
import re
import subprocess
from pathlib import Path

import pikepdf
import pymupdf
import pypdf
import pypdfium2
from fillpdf import fillpdfs

from fill import BOXES, VALUES, WAYS, chrome, differs, mupdf, number, part, pdfjs

OUT = Path('flat')


def with_fillpdf(filled, path):
    fillpdfs.flatten_pdf(filled, path)


def with_pypdf(filled, path):
    pdf = pypdf.PdfWriter(clone_from=filled)
    answers = {name: field['/V'] for name, field in pdf.get_fields().items() if field.get('/V')}
    pdf.update_page_form_field_values(None, answers, auto_regenerate=False, flatten=True)
    pdf.remove_annotations(subtypes='/Widget')
    pdf.write(path)


def with_pymupdf(filled, path):
    pdf = pymupdf.open(filled)
    pdf.bake()
    pdf.save(path)


def with_pikepdf(filled, path, draw=False, switch=True):
    with pikepdf.open(filled) as pdf:
        if not switch:  # With the switch on, qpdf leaves the form as it is and only warns.
            pdf.Root.AcroForm.NeedAppearances = False
        if draw:
            pdf.generate_appearance_streams()
        pdf.flatten_annotations()
        pdf.save(path)


def with_pypdfium2(filled, path):
    pdf = pypdfium2.PdfDocument(filled)
    pdf.init_forms()
    for page in pdf:
        page.flatten()
    pdf.save(path)


def with_pdf_lib(filled, path):
    done = subprocess.run(['node', 'flatten.mjs', filled, path], capture_output=True, text=True, encoding='utf-8')
    if done.returncode:
        raise ValueError(re.search('Error: .*', done.stderr)[0])


FLAT = {
    'fillpdf': with_fillpdf,
    'pypdf': with_pypdf,
    'PyMuPDF': with_pymupdf,
    'pikepdf': with_pikepdf,
    'pikepdf, draw first': lambda filled, path: with_pikepdf(filled, path, draw=True),
    'pikepdf, switch off': lambda filled, path: with_pikepdf(filled, path, switch=False),
    'pypdfium2': with_pypdfium2,
    'pdf-lib': with_pdf_lib,
}


def ink(picture, x, y, size):
    """Dark points in the middle of a tick box or a circle, without its border."""
    edge = size // 2
    inside = picture.convert('L').crop((2 * x + edge, 2 * (842 - y - size) + edge, 2 * (x + size) - edge, 2 * (842 - y) - edge))
    return sum(point < 110 for point in inside.getdata())


def on_page(name, picture, empty, text):
    """Boxes that vanish change the picture too, so a different picture is not enough."""
    x, y, size, _ = BOXES[name]
    if name == 'insured':
        return ink(picture, x, y, size) > 20
    if name == 'delivery':
        circles = [ink(picture, x + i * 100, y, size) for i in range(3)]
        return circles.pop(number) > max(circles) + 20
    return differs(part(picture, name), part(empty, name)) and all(line in text for line in VALUES[name].split('\n'))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    result = {}
    for maker in ('reportlab', 'pdf-lib'):
        form = f'files/empty/{maker}.pdf'
        empty = {viewer: viewer(form) for viewer in (chrome, mupdf, pdfjs)}
        for filler in ('pypdf', 'pdf-lib', 'pdfrw', 'pdfrw, NeedAppearances'):
            filled = str(OUT / f"{maker}-{filler.replace(', ', '-')}.pdf")
            WAYS[filler](form, filled)
            for way, flatten in FLAT.items():
                path = Path(filled.replace('.pdf', f"-by-{way.replace(', ', '-').replace(' ', '-')}.pdf"))
                row = result.setdefault(maker, {}).setdefault(filler, {})[way] = {}
                try:
                    flatten(filled, str(path))
                except Exception as error:
                    row['error'] = f'{type(error).__name__}: {error}'[:110]
                    print(maker, '|', filler, '|', way, '|', row['error'])
                    continue
                with pikepdf.open(path) as pdf:
                    row['boxes'] = sum(note is not None and note.get('/Subtype') == '/Widget' for note in pdf.pages[0].get('/Annots', []))
                if not row['boxes']:
                    text = pypdfium2.PdfDocument(path)[0].get_textpage().get_text_bounded()
                    for viewer in (chrome, mupdf, pdfjs):
                        picture = viewer(path)
                        picture.save(path.with_suffix(f'.{viewer.__name__}.png'))
                        row[viewer.__name__] = [n for n in VALUES if on_page(n, picture, empty[viewer], text)]
                print(maker, '|', filler, '|', way, '| boxes', row['boxes'], *(f'| {k} {len(v)}' + (f' without {", ".join(n for n in VALUES if n not in v)}' if 3 < len(v) < 8 else '') for k, v in row.items() if k != 'boxes'))
    Path('flat.json').write_text(json.dumps(result, indent=1), 'utf-8')
