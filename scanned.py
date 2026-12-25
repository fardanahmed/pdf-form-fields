"""Makes eleven kinds of pages and asks seven checks if a page needs OCR: python scanned.py"""
import io
import json
import random
from pathlib import Path

import pdfplumber
import pikepdf
import pymupdf
import pypdf
import pypdfium2
import pypdfium2.raw as raw
import reportlab
from pdfminer.pdfpage import PDFPage
from PIL import Image, ImageFilter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

OUT = Path('files/scanned')
LINES = ['Delivery note 00417', 'To: Zoe Tomas, 12 Harbour Street', 'Six boxes of paper, two of them open.', 'Total 1,050.00', 'Leave it with the porter.'] * 4


def letter(pdf, mode=0):
    for i, line in enumerate(LINES):
        text = pdf.beginText(70, 760 - i * 30)
        text.setFont('Helvetica', 14)
        text.setTextRenderMode(mode)  # 3 is invisible, that is how OCR programs add their text.
        text.textLine(line)
        pdf.drawText(text)


def photo_of_letter():
    """The letter as a scanner sees it: a little turned, a little grey."""
    page = io.BytesIO()
    pdf = Canvas(page, pagesize=(595, 842), invariant=1)
    letter(pdf)
    pdf.save()
    picture = pypdfium2.PdfDocument(page.getvalue())[0].render(scale=2).to_pil().convert('L')
    return picture.rotate(0.6, fillcolor=250).filter(ImageFilter.GaussianBlur(0.8))


def jpeg(picture):
    file = io.BytesIO()
    picture.save(file, 'JPEG', quality=60)
    return ImageReader(file)


def strips(pdf, picture, count=8):
    height = picture.height // count
    for i in range(count):
        part = picture.crop((0, i * height, picture.width, (i + 1) * height))
        pdf.drawImage(jpeg(part), 0, 842 - (i + 1) * 842 / count, 595, 842 / count)


def outlines(pdf):
    """Text turned into shapes, as many drawing programs save it. Every letter is some boxes here."""
    random.seed(1)
    for i, line in enumerate(LINES):
        for j, sign in enumerate(line):
            if sign != ' ':
                pdf.rect(70 + j * 8, 760 - i * 30, 2, random.choice((7, 10)), stroke=0, fill=1)
                pdf.rect(72 + j * 8, 760 - i * 30 + random.choice((0, 4, 8)), 4, 2, stroke=0, fill=1)


def make():
    OUT.mkdir(parents=True, exist_ok=True)
    scan = photo_of_letter()
    paper = Image.effect_noise((595, 842), 12).convert('L').point(lambda v: 225 + v // 10)

    def page(name, *steps):
        pdf = Canvas(str(OUT / f'{name}.pdf'), pagesize=(595, 842), invariant=1)
        for step in steps:
            step(pdf)
        pdf.showPage()
        pdf.save()

    full = lambda pdf: pdf.drawImage(jpeg(scan), 0, 0, 595, 842)
    stamp = lambda pdf: (pdf.setFont('Helvetica', 9), pdf.drawString(420, 815, 'Received 3 April 2027, page 1 of 1'))
    page('letter', letter)
    page('letter-on-picture', lambda pdf: pdf.drawImage(jpeg(paper), 0, 0, 595, 842), letter)
    page('one-line', lambda pdf: pdf.drawString(250, 420, 'Appendix B'))
    page('scan', full)
    page('scan-in-strips', lambda pdf: strips(pdf, scan))
    page('scan-with-stamp', full, stamp)
    page('scan-with-unused-font', lambda pdf: pdf.setFont('Times-Roman', 9), full)
    page('scan-after-ocr', full, lambda pdf: letter(pdf, mode=3))
    page('text-as-shapes', outlines)
    page('blank')
    for name in ('scan', 'scan-in-strips', 'text-as-shapes', 'blank'):  # reportlab names a font on every page, a scanner doesn't.
        with pikepdf.open(OUT / f'{name}.pdf', allow_overwriting_input=True) as pdf:
            del pdf.pages[0].Resources.Font
            pdf.save(deterministic_id=True)
    letter_without_key(OUT / 'letter-without-key.pdf')


def letter_without_key(path):
    """The page looks right, but the table that says which letter a shape stands for is gone."""
    pdf = pymupdf.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_font(fontname='V', fontfile=Path(reportlab.__file__).parent / 'fonts/Vera.ttf')
    for i, line in enumerate(LINES):
        page.insert_text((70, 82 + i * 30), line, fontname='V', fontsize=14)
    pdf.subset_fonts()
    with pikepdf.open(io.BytesIO(pdf.tobytes())) as pdf:
        for font in pdf.pages[0].Resources.Font.values():
            if '/ToUnicode' in font:
                del font.ToUnicode
        pdf.save(path, deterministic_id=True)


NEEDS_OCR = {
    'letter': False, 'letter-on-picture': False, 'one-line': False, 'scan-after-ocr': False, 'blank': False,
    'scan': True, 'scan-in-strips': True, 'scan-with-stamp': True, 'scan-with-unused-font': True, 'text-as-shapes': True,
    'letter-without-key': True,
}


def any_text(path):
    return not pymupdf.open(path)[0].get_text().strip()


def plumber_none(path):
    with pdfplumber.open(path) as pdf:
        return pdf.pages[0].extract_text() is None


def plumber_empty(path):
    with pdfplumber.open(path) as pdf:
        return not pdf.pages[0].extract_text().strip()


def font(path):
    with open(path, 'rb') as file:
        return 'Font' not in next(PDFPage.get_pages(file)).resources


def pypdf_font(path):
    return '/Font' not in pypdf.PdfReader(path).pages[0]['/Resources']


def text_area(path):
    page = pymupdf.open(path)[0]
    return sum(abs(pymupdf.Rect(block[:4])) for block in page.get_text('blocks')) / abs(page.rect) < 0.01


def little_text(path):
    page = pypdfium2.PdfDocument(path)[0]
    letters = len(page.get_textpage().get_text_bounded().strip())
    picture = any(thing.type == raw.FPDF_PAGEOBJ_IMAGE for thing in page.get_objects())
    return letters == 0 or letters < 100 and picture


CHECKS = {'any text (PyMuPDF)': any_text, 'extract_text() is None (pdfplumber)': plumber_none, 'extract_text() is empty (pdfplumber)': plumber_empty, 'font in the page (pdfminer)': font, 'font in the page (pypdf)': pypdf_font, 'text covers 1 % (PyMuPDF)': text_area, 'under 100 letters and a picture (pypdfium2)': little_text}

def ask(path):
    answers = {}
    for name, check in CHECKS.items():
        try:
            answers[name] = bool(check(path))
        except Exception as error:
            answers[name] = type(error).__name__
    return answers


if __name__ == '__main__':
    make()
    result = {name: {'needs OCR': needs, **ask(OUT / f'{name}.pdf')} for name, needs in NEEDS_OCR.items()}
    for name, answers in result.items():
        print(f'{name:22}', *('ok   ' if answers[check] == NEEDS_OCR[name] else 'WRONG' for check in CHECKS))
    Path('scanned.json').write_text(json.dumps(result, indent=1), 'utf-8')
