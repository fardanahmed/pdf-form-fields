"""Is the answer saved, and does a person see it? python shown.py, after fill.py and fill.mjs"""
import json
import subprocess
from pathlib import Path

import pymupdf
import pypdf
import pypdfium2
from PIL import Image

NAMES = [name for name, value in json.loads(Path('form.json').read_text('utf-8')).items() if value]
WAYS = ['pdfrw', 'pdfrw-asks', 'fillpdf', 'pypdf', 'pypdf-draws-only', 'pymupdf', 'pypdfform', 'pikepdf', 'pdf-lib']


def pdfium(file):
    pdf = pypdfium2.PdfDocument(file)
    pdf.init_forms()  # As Chrome does it.
    return pdf[0].render(scale=2).to_pil()


def mupdf(file):
    picture = pymupdf.open(file)[0].get_pixmap(dpi=144)
    return Image.frombytes('RGB', (picture.width, picture.height), picture.samples)


def pdfjs(file):
    subprocess.run(['node', 'draw.mjs', str(file)], check=True)
    return Image.open(Path(file).with_suffix('.pdfjs.png'))


def ink(picture, box):
    x0, y0, x1, y1 = [round(v * 2) for v in box]
    return sum(v < 110 for v in picture.convert('L').crop((x0 + 4, y0 + 4, x1 - 4, y1 - 4)).getdata())


if __name__ == '__main__':
    places = {}
    for box in pymupdf.open('files/blank.pdf')[0].widgets():
        places.setdefault(box.field_name, []).append(tuple(box.rect))
    result = {}
    for viewer in (pdfium, mupdf, pdfjs):
        empty = viewer('files/blank.pdf')
        before = {name: sum(ink(empty, box) for box in boxes) for name, boxes in places.items()}
        for way in WAYS:
            picture = viewer(f'filled/{way}.pdf')
            picture.save(f'filled/{way}.{viewer.__name__}.png')
            after = {name: sum(ink(picture, box) for box in places[name]) for name in NAMES}
            result.setdefault(way, {})[viewer.__name__] = [name for name in NAMES if abs(after[name] - before[name]) < 12]
    for way in WAYS:
        fields = pypdf.PdfReader(f'filled/{way}.pdf').get_fields()
        result[way]['not saved'] = [name for name in NAMES if fields.get(name, {}).get('/V') in (None, '', '/Off')]
        print(way, *(f'| {what}: {len(missing)} {missing if len(missing) < 5 else ""}' for what, missing in result[way].items()))
    Path('shown.json').write_text(json.dumps(result, indent=1), 'utf-8')
