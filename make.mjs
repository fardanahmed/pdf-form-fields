// Makes one order form, fills it in, and saves it the ways a form comes back: node make.mjs
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { PDFDocument, PDFHexString, PDFName, StandardFonts } from 'pdf-lib';

const values = JSON.parse(readFileSync('form.json', 'utf8'));
mkdirSync('files', { recursive: true });

async function filled() {
  const pdf = await PDFDocument.create();
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const one = pdf.addPage([595, 842]);
  const two = pdf.addPage([595, 842]);
  const form = pdf.getForm();
  one.drawText('Order form (made up)', { x: 50, y: 780, size: 20, font });
  let y = 740;
  const box = (name, page = one, height = 20) => {
    page.drawText(name, { x: 50, y, size: 10, font });
    const at = { x: 200, y: y - height + 14, width: 300, height, font, borderWidth: 1 };
    y -= height + 14;
    return at;
  };
  for (const name of ['customer.name', 'customer.email', 'customer.address.street', 'order.number', 'order.date', 'order.total', 'vat', 'reference']) {
    const field = form.createTextField(name);
    if (name === 'order.number') field.setMaxLength(5), field.enableCombing();
    field.setText(values[name] || undefined);
    field.addToPage(one, box(name));
    if (name === 'reference') field.addToPage(two, { x: 200, y: 780, width: 300, height: 20, font }); // One field, shown twice.
  }
  y -= 10;
  const notes = form.createTextField('notes');
  notes.enableMultiline();
  notes.setText(values.notes);
  notes.addToPage(one, box('notes', one, 50));
  notes.setFontSize(12);
  const delivery = form.createRadioGroup('delivery');
  ['Standard', 'Express', 'Pick up'].forEach((o, i) => {
    one.drawText(o, { x: 220 + i * 100, y, size: 10, font });
    delivery.addOptionToPage(o, one, { x: 200 + i * 100, y: y - 3, width: 14, height: 14 });
  });
  box('delivery');
  delivery.select(values.delivery);
  for (const name of ['insured', 'newsletter']) {
    const tick = form.createCheckBox(name);
    tick.addToPage(one, { ...box(name), width: 14, height: 14 });
    if (values[name]) tick.check();
  }
  const country = form.createDropdown('country');
  country.addOptions(['Pakistan', 'Portugal', 'Poland']);
  country.select(values.country);
  country.addToPage(one, box('country'));
  const extras = form.createOptionList('extras');
  extras.addOptions(['Gift wrap', 'Printed bill', 'Extra label']);
  extras.enableMultiselect();
  extras.select(values.extras);
  extras.addToPage(one, box('extras', one, 60));
  return { pdf, form };
}
const save = async (name, pdf, options) => writeFileSync(`files/${name}.pdf`, await pdf.save(options));

// 1. Filled in and saved, every value is drawn.
let { pdf, form } = await filled();
await save('filled', pdf);

// 2. A program wrote another total and did not draw it again. The page still shows the old one.
({ pdf, form } = await filled());
form.updateFieldAppearances();
form.getTextField('order.total').acroField.dict.set(PDFName.of('V'), PDFHexString.fromText('1,500.00'));
await save('changed', pdf, { updateFieldAppearances: false });

// 3. Flattened: the letters are on the page, the fields are gone.
({ pdf, form } = await filled());
form.flatten();
await save('flattened', pdf);
