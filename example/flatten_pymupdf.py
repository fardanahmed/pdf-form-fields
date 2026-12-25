import pymupdf

pdf = pymupdf.open('filled.pdf')
pdf.bake()
pdf.save('flat.pdf')
