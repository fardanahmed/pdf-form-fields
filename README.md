# PDF form fields, read seven ways

Somebody sends you a filled-in PDF form. If it still has its fields, you don't need text recognition: the answers are in the file. This repository compares the ways people advise to get them out.

One made-up order form with 14 fields: names with dots, a number that starts with zeros, a date, two tick boxes, a choice of three, a list where two are chosen, one field shown on two pages, one left empty.

| Way | Right | What went wrong |
|---|---|---|
| pdfminer, [the top answer on Stack Overflow](https://stackoverflow.com/questions/3984003) | 7 of 14 | does not look inside groups, so everything with a dot in its name is missing |
| pypdf `get_form_text_fields` | 9 of 14 | only text fields, as its name says |
| pypdf `get_fields` | 13 of 14 | gives `/1` for "Express" |
| PyMuPDF `widgets()` | 12 of 14 | gives `1` for "Express", and nothing for the list with two choices |
| pdf-lib `getFields` | 14 of 14 | |
| pdf.js `getFieldObjects` | 13 of 14 | only the first of two choices |
| pdf.js `getAnnotations` | 14 of 14 | |

The form was made with pdf-lib, so pdf-lib plays at home.

On a real form, the [W-9 of the US tax office](https://www.irs.gov/pub/irs-pdf/fw9.pdf) (version of March 2024), the top answer finds 1 entry without a value. `get_form_text_fields` finds the 15 text fields, and the other five ways find all 23.

## A form comes back in four ways

| File | Fields | Text of the page (pdfplumber) |
|---|---|---|
| `filled.pdf`, saved in a PDF program | yes | the questions, without the answers |
| `changed.pdf`, a program wrote a new total and did not draw it | yes, the new total | the questions, without the answers |
| `flattened.pdf`, the answers became part of the page | none | questions and answers |
| `scanned.pdf`, a picture | none | nothing |

In `changed.pdf` the field says 1,500.00 and the page shows 1,050.00. None of the seven ways says a word about it. `check.py` compares the two:

```
$ python check.py files/changed.pdf
fields
order.total: the field says '1,500.00', the page shows '1,050.00'
```

It also reports text that does not fit into its box, because the page does not show all of it.

## Three filled forms joined into one PDF

Six written answers go in, two from each form. How many are left depends on the way you join them. The forms were made with three programs (pdf-lib, PyMuPDF, ReportLab), and each file was read with pypdf `get_fields`.

| Way | Answers that `get_fields` finds | On the pages |
|---|---|---|
| pypdf `add_form_topname`, then `append` | 6 of 6, as `form1.applicant` | right |
| PyMuPDF `insert_pdf` | 6 of 6, as `applicant [26]` | right |
| pikepdf `add_pages_from` | 6 of 6, as `applicant+1` | right |
| pypdf `append` | 2 of 6, those of the last form | right |
| pikepdf `pages.extend` | none, and it warns | right |
| pdf-lib `copyPages` | none | right |
| pypdf `add_page` | none | empty with forms from pdf-lib and PyMuPDF, right with ReportLab |
| PDFium `import_pages` | none | the same as `add_page` |

Six of the eight files look right in Chromium whatever program made the forms. In three of those six, a program that reads the fields by name finds two answers or none. Where the pages are right the answers are still in the boxes, so PyMuPDF `widgets()` gets all six back, page by page.

After `append` the file has a list with all nine fields, but each name is in it three times. In a PDF the same name means the same field, and `get_fields` gives one value for a name: the last one. `add_form_topname` puts a different name in front of each form first. After the four ways that find nothing, the file has no list of fields at all.

## Run it

```
npm ci
pip install -r requirements.txt
node make.mjs      # makes the forms
python run.py      # reads them, writes results.json
python run.py another-form.pdf
python check.py another-form.pdf
python join.py     # joins three forms in eight ways, writes joined.json
```

## Limits

- One made-up form and one real one. Forms from other programs can hold surprises that are not here.
- No forms that live only in XFA (made with Adobe LiveCycle, shown as "Please wait" in many programs), no signatures, no passwords.
- Joined forms: three small ones with the same fields. Not tested: Acrobat, pdftk, qpdf on its own, and forms with different fields.
- `check.py` compares text fields and drop-down lists, not ticks and choices.

AI tools helped me write the code and this text. The code is under the MIT License.
