from pypdf import PdfReader, PdfWriter

print(list(PdfReader('empty.pdf').get_fields()))  # the names of the fields

pdf = PdfWriter(clone_from='empty.pdf')
pdf.update_page_form_field_values(None, {'name': 'Zoë Tomás', 'total': '1,050.00', 'insured': '/Yes'})
pdf.write('filled.pdf')

print(PdfReader('empty.pdf').get_fields()['delivery']['/_States_'])
