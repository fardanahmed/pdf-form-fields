// The empty form as pdf-lib makes it: node empty.mjs. fill.py makes the other one with reportlab.
import { readFileSync, writeFileSync } from 'node:fs';
import { PDFDocument, StandardFonts } from 'pdf-lib';

const { boxes, options } = JSON.parse(readFileSync('fill.json', 'utf8'));
const pdf = await PDFDocument.create();
const font = await pdf.embedFont(StandardFonts.Helvetica);
const page = pdf.addPage([595, 842]);
const form = pdf.getForm();
for (const [name, [x, y, width, height]] of Object.entries(boxes)) {
  const at = { x, y, width, height, font, borderWidth: 1 };
  page.drawText(name, { x: 50, y: y + 5, size: 10, font });
  if (name === 'insured') form.createCheckBox(name).addToPage(page, at);
  else if (name === 'country') {
    const list = form.createDropdown(name);
    list.addOptions(options.country);
    list.select(options.country[0]);
    list.addToPage(page, at);
  } else if (name === 'delivery') {
    const radio = form.createRadioGroup(name);
    options.delivery.forEach((option, i) => radio.addOptionToPage(option, page, { ...at, x: x + i * 100 }));
  } else {
    const field = form.createTextField(name);
    if (name === 'notes') field.enableMultiline();
    field.addToPage(page, at);
    field.setFontSize(11);
  }
}
writeFileSync('files/empty/pdf-lib.pdf', await pdf.save());
