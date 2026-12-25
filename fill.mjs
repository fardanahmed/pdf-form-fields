// Fills a form with pdf-lib: node fill.mjs empty.pdf filled.pdf
import { readFileSync, writeFileSync } from 'node:fs';
import { PDFDocument } from 'pdf-lib';

const { values, options } = JSON.parse(readFileSync('fill.json', 'utf8'));
const [empty, filled, name = values.name] = process.argv.slice(2);
values.name = name;
const pdf = await PDFDocument.load(readFileSync(empty));
const form = pdf.getForm();
for (const [name, value] of Object.entries(values)) {
  if (name === 'insured') form.getCheckBox(name).check();
  else if (name === 'country') form.getDropdown(name).select(value);
  else if (name === 'delivery') form.getRadioGroup(name).select(form.getRadioGroup(name).getOptions()[options.delivery.indexOf(value)]);
  else form.getTextField(name).setText(value);
}
writeFileSync(filled, await pdf.save());
