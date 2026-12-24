"""Two questions to ask before trusting a PDF form: python check.py <file>"""

import sys

import pymupdf

pymupdf.TOOLS.mupdf_display_errors(False)


def kind(path):
    pdf = pymupdf.open(path)
    if pdf.is_form_pdf:
        return "fields"
    return "text" if any(page.get_text().strip() for page in pdf) else "picture"


def differences(path):
    """Text fields whose value is not what the page shows."""
    pdf = pymupdf.open(path)
    fields = [
        (page.number, w.field_name, w.field_value, w.rect)
        for page in pdf
        for w in page.widgets()
        if w.field_type_string in ("Text", "ComboBox")
    ]
    pdf.bake()  # draws every field onto the page, as a reader sees it
    out = []
    for number, name, value, rect in fields:
        shown = pdf[number].get_text(clip=rect)
        if "".join(shown.split()) != "".join((value or "").split()):
            out.append({"field": name, "value": value, "page": shown.strip()})
    return out


if __name__ == "__main__":
    print(kind(sys.argv[1]))
    for d in differences(sys.argv[1]):
        print(f"{d['field']}: the field says {d['value']!r}, the page shows {d['page']!r}")
