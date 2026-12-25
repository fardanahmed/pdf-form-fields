// Makes a folder as it arrives by mail: six filled forms, and three files that no script can read: node make-folder.mjs
import { mkdirSync, writeFileSync } from 'node:fs';
import { PDFDocument, StandardFonts } from 'pdf-lib';

export const names = ['Name', 'Member number', 'Start date', 'Fee', 'Children aged', 'Room', 'Phone', 'Card', 'Notes'];
// Answers as people type them. Everything is made up; the phone numbers are from the range kept free for films.
const people = [
  ['Zoë Tomás', '00417', '03/04/2027', '1,050.00', '3-5', '2E5', '020 7946 0018', '6340120098765432109', 'Rings twice.'],
  ['Amir Shah', '00098', '24/03/2027', '950.00', '10-12', '1E10', '+442079460091', '6340120011112222333', 'Allergic to nuts,\nand to cats'],
  ['Lucía Núñez', '10250', '1 May 2027', '1.234', '6', '14', '02079460455', '6340120000000000017', '=see letter'],
  ['Noor Ahmed', '00500', '12/04/27', '800', '2-4', '3B', '020 7946 0112', '6340120055556666778', '50% paid'],
  ['Omar Bilal', '07311', '05/06/2027', '£65.50', '1/2', '4E2', '+44 20 7946 0733', '6340120099990000001', '-'],
  ['May Lee', '00001', 'after Easter', '', '5-6', '11', '020 7946 0964', '6340120012345678901', 'TRUE'],
];

async function filled(values) {
  const pdf = await PDFDocument.create();
  for (const set of ['setCreationDate', 'setModificationDate']) pdf[set](new Date('2026-12-25T00:00:00Z')); // The same file every time.
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const page = pdf.addPage([420, 560]);
  const form = pdf.getForm();
  page.drawText('Summer club (made up)', { x: 40, y: 515, size: 18, font });
  names.forEach((name, i) => {
    const y = 470 - i * 50;
    page.drawText(name, { x: 40, y: y + 24, size: 10, font });
    const field = form.createTextField(name);
    if (name === 'Notes') field.enableMultiline();
    field.setText(values[i] || undefined);
    field.addToPage(page, { x: 40, y: y - 8, width: 340, height: name === 'Notes' ? 30 : 22, font, borderWidth: 1 });
    field.setFontSize(11);
  });
  return pdf;
}

mkdirSync('folder', { recursive: true });
for (const [i, values] of people.entries()) writeFileSync(`folder/form-${i + 1}.pdf`, await (await filled(values)).save());

// "Print to PDF": the answers are on the page, the fields are gone.
const printed = await filled(people[0]);
printed.getForm().flatten();
writeFileSync('folder/form-7-printed.pdf', await printed.save());
// A download that stopped halfway.
const whole = await (await filled(people[1])).save();
writeFileSync('folder/form-8-damaged.pdf', whole.slice(0, whole.length / 3));
