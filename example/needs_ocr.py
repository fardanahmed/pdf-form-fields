import sys
from pathlib import Path

import pypdfium2
import pypdfium2.raw as raw


def no_text(page):
    return not page.get_textpage().get_text_bounded().strip()


def little_text(page):
    letters = len(page.get_textpage().get_text_bounded().strip())
    picture = any(thing.type == raw.FPDF_PAGEOBJ_IMAGE for thing in page.get_objects())
    return letters == 0 or letters < 100 and picture


if __name__ == '__main__':
    for path in sorted(Path(sys.argv[1]).glob('*.pdf')):
        try:
            for number, page in enumerate(pypdfium2.PdfDocument(path), 1):
                print(path.name, number, 'needs OCR' if no_text(page) else 'has text')
        except pypdfium2.PdfiumError as error:
            print(path.name, error)
