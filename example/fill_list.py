import csv
from pypdf import PdfWriter

with open('people.csv', encoding='utf-8-sig', newline='') as file:
    for number, row in enumerate(csv.DictReader(file), 1):
        pdf = PdfWriter(clone_from='empty.pdf')
        pdf.update_page_form_field_values(None, row)
        pdf.write(f'filled-{number}.pdf')
