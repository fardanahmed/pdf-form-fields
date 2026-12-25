import pypdfium2
from pypdf import PdfReader

pdf = pypdfium2.PdfDocument('filled.pdf')
pdf.init_forms()
for page in pdf:
    page.flatten()
pdf.save('flat.pdf')

print(PdfReader('flat.pdf').get_fields())  # None: no field is left
