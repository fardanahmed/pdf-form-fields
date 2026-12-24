// The pdf-lib part of join.py: node join.mjs make <folder>, or node join.mjs join <folder>
import { readFileSync, writeFileSync } from 'node:fs';
import { PDFDocument } from 'pdf-lib';

const [what, folder] = process.argv.slice(2);
const forms = [1, 2, 3].map((n) => `${folder}/form-${n}.pdf`);

if (what === 'make') {
  const people = JSON.parse(readFileSync('joined-forms.json', 'utf8'));
  for (const [i, { applicant, amount, first_time }] of people.entries()) {
    const pdf = await PDFDocument.create();
    const page = pdf.addPage([420, 300]);
    const form = pdf.getForm();
    for (const [name, text, y] of [['applicant', applicant, 220], ['amount', amount, 160]]) {
      const field = form.createTextField(name);
      field.setText(text);
      field.addToPage(page, { x: 40, y, width: 300, height: 24 });
    }
    const box = form.createCheckBox('first_time');
    box.addToPage(page, { x: 40, y: 110, width: 16, height: 16 });
    if (first_time) box.check();
    writeFileSync(forms[i], await pdf.save());
  }
} else {
  const all = await PDFDocument.create();
  for (const form of forms) {
    const one = await PDFDocument.load(readFileSync(form));
    for (const page of await all.copyPages(one, one.getPageIndices())) all.addPage(page);
  }
  writeFileSync(`${folder}/pdf-lib copyPages.pdf`, await all.save());
}
