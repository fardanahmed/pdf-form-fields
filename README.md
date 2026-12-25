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

## A folder of filled forms into one spreadsheet

`folder/` holds nine files, as they arrive by mail: six filled forms with 53 answers, one that was printed to PDF, one damaged, one with a password.

```
$ python to_table.py folder answers.xlsx
6 forms in answers.xlsx
not read: form-7-printed.pdf has no fields, only a page
not read: form-8-damaged.pdf Stream has ended unexpectedly
not read: form-9-locked.pdf needs a password
```

Reading them is half of the work. A spreadsheet changes what it thinks is a number or a date. `measure_table.py` writes the same 53 answers in several ways, opens each file in LibreOffice 26.2 and compares what stands in the cells with what was typed:

| Way | Changed |
|---|---|
| CSV, opened | 19 of 53 |
| CSV, opened with "Detect special numbers", English (USA) | 21 of 53 |
| the same, English (UK) | 27 of 53 |
| CSV, every column set to Text while importing | 0 |
| pandas `read_csv`, then `to_excel` | 12 of 53 |
| pandas `DataFrame`, then `to_excel` | 1 of 53 |
| openpyxl `append` | 1 of 53 |
| `to_table.py` | 0 |

`00417` becomes 417, room `2E5` becomes 200000, a card number loses its last digits, and with English (UK) children aged `3-5` become the 3rd of May. Two of the 19, three of the 21 and five of the 27 are harmless: the same amount or date written differently, as in 1,050.00 and 1050. The one that goes wrong with openpyxl is the answer `=see letter`, which turns into a formula. All changes are in `table.json`.

`to_table.py` also gives back all 14 answers of the order form above, "Express" included, because it looks up the words of a choice.

A script that stops at the damaged file, or leaves it out without a word, is worse than the retyping it replaces.

## An empty form filled by a program

The other direction: seven libraries fill an empty form with eight answers, and three PDF readers show what a person gets to see. The form exists twice, made with reportlab and with pdf-lib. PDFium is the reader in Chrome, pdf.js the one in Firefox. A cell says how many of the eight answers are on the page.

| Way | Saved | Form made with reportlab: PDFium, MuPDF, pdf.js | Form made with pdf-lib: PDFium, MuPDF, pdf.js |
|---|---|---|---|
| pdfrw, only the value | 8 | 2, 2, 2 | 2, 2, 2 |
| pdfrw, with `NeedAppearances` | 8 | 8, 8, 8 | 8, 8, 8 |
| fillpdf | 8, and 0 in the pdf-lib form, without an error | 8, 3, 8 | nothing saved |
| pypdf | 8 | 8, 8, 8 | 8, 8, 8 |
| PyMuPDF | 8 | 8, 8, 8 | 8, 8, 8 |
| PyPDFForm | 8 | 8, 8, 3 | 8, 8, 3 |
| PyPDFForm, `need_appearances=True` | 8 | 8, 8, 8 | 8, 8, 8 |
| pikepdf, `ExtendedAppearanceStreamGenerator` | 8 | 8, 8, 8, but "Zo? Tom?s" for Zoë Tomás | stops at the notes, without the notes at the tick box |
| pdf-lib | 8 | 8, 8, 8 | 8, 8, 8 |

PyPDFForm takes the tick box of pdf-lib for a choice with one option, so there it wants `0` and not `True`. With its `DefaultAppearanceStreamGenerator` pikepdf writes both lines of the notes into one.

With pdfrw and only the value, the list still shows Pakistan. Saved is Portugal.

`python fill.py "Łukasz Żółć"` tries another name. pypdf and PyMuPDF show it right in all three readers. pdf-lib stops, because its standard font has no Ł. With `NeedAppearances` pdf.js draws wrong letters.

The short way with pypdf is in [example](example): `fill_one.py` fills one form, `fill_list.py` one for each row of `people.csv`. `flatten_one.py` makes the filled form flat with pypdfium2, `flatten_pymupdf.py` does it with PyMuPDF. `needs_ocr.py` says for each page in a folder of PDFs if it needs OCR.

## A filled form made flat

Flat means the answers are part of the page and nobody can type into a box any more. Each form is filled in four ways and made flat in eight. The numbers say how many of the eight answers are left on the page. They were the same in PDFium, MuPDF and pdf.js, and for the form made with reportlab and the one made with pdf-lib.

| Way | Filled with pypdf | Filled with pdf-lib | pdfrw, only the value | pdfrw, with `NeedAppearances` |
|---|---|---|---|---|
| PyMuPDF, `bake()` | 8 | 8 | 2 | 2 |
| pypdfium2, `page.flatten()` | 8 | 8 | 2 | 8 |
| pikepdf, `flatten_annotations()` | not flat | 8 | 2 | not flat |
| pikepdf, `NeedAppearances` switched off first | 8 | 8 | 2 | 2 |
| pikepdf, `generate_appearance_streams()` first | loses the choice, on one form also the name | 8 | 2 | loses the name on one form |
| pdf-lib, `form.flatten()` | loses the choice, on one form also the tick | 8 | 2 | 2 |
| pypdf, `flatten=True` and `remove_annotations` | loses the choice | loses the choice | loses the choice | loses the choice |
| fillpdf, `flatten_pdf` | not flat | not flat | not flat | not flat |

"Loses the choice" means that all three circles are empty. pypdf gives the pictures of the three circles the same name, so the page gets the first one three times. pypdf also saves the value of a tick as text and not as a name, and pdf-lib and pikepdf do not find the picture that belongs to it. fillpdf marks the boxes as read-only and leaves them in the file. Its `as_images=True` turns the pages into pictures. That needs Poppler and is not tested here.

## Does a page need OCR?

Before a program can read a PDF it has to know if the words are in the file at all. `scanned.py` makes eleven kinds of pages and asks seven checks that people advise. `scanned_real.py` counts the same checks on page 1 of 145 real files, the public test files of [py-pdf/sample-files](https://github.com/py-pdf/sample-files), [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) and [pdfplumber](https://github.com/jsvine/pdfplumber). 31 of them need OCR, 96 have their text, and 18 have no words or are half and half.

| Check: the page needs OCR if | Scans not noticed, of 31 | Text taken for a scan, of 96 |
|---|---|---|
| there is no text at all (PyMuPDF, pdfplumber) | 7 | 0 |
| `extract_text()` is `None` (pdfplumber) | 31 | 0 |
| no font is named in the page (pdfminer, pypdf) | 7 | 2 |
| text covers less than 1 % of the page (PyMuPDF) | 3 | 21 |
| there are under 100 letters and a picture (pypdfium2) | 3 | 8 |

The check with `None` was right when people wrote it down. Since version 0.6.0 pdfplumber gives an empty string for a page without text.

The labels in `real.json` come from a language model that looked at each page and did not see the answers of the checks. The files are not copied here, `real.json` names them. I tuned the last check on the first two sources, so its numbers there flatter it.

## Run it

```
npm ci
pip install -r requirements.txt
node make.mjs      # makes the forms
python run.py      # reads them, writes results.json
python run.py another-form.pdf
python check.py another-form.pdf
python join.py     # joins three forms in eight ways, writes joined.json
node make-folder.mjs        # makes the folder of forms
python to_table.py folder answers.xlsx
python measure_table.py     # needs LibreOffice, writes table.json
node empty.mjs              # makes the empty form
python fill.py              # fills it in nine ways, writes filled.json and pictures
python flatten.py           # makes filled forms flat in eight ways, writes flat.json and pictures
python scanned.py           # makes eleven pages, asks seven checks if they need OCR, writes scanned.json
python scanned_real.py      # counts the same checks on real files, from real.json
```

## Limits

- One made-up form and one real one. Forms from other programs can hold surprises that are not here.
- No forms that live only in XFA (made with Adobe LiveCycle, shown as "Please wait" in many programs), no signatures, no passwords.
- Joined forms: three small ones with the same fields. Not tested: Acrobat, pdftk, qpdf on its own, and forms with different fields.
- Filled forms: Acrobat and Preview on a Mac are not tested. A cell counts an answer as shown when its box looks different from before. If it is the right text, I looked at the pictures.
- The spreadsheets were opened in LibreOffice, not in Excel. How many answers change depends on what people type: these were picked because spreadsheets are known to change them.
- `check.py` compares text fields and drop-down lists, not ticks and choices.

AI tools helped me write the code and this text. The code is under the MIT License.
