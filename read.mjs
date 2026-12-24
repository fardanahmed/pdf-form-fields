// The same in JavaScript: node read.mjs <files>
import { readFileSync } from 'node:fs';
import { PDFCheckBox, PDFDocument, PDFTextField } from 'pdf-lib';
import { getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs';

const ways = {
  'pdf-lib getFields': async (data) => {
    const out = {};
    for (const f of (await PDFDocument.load(data)).getForm().getFields())
      out[f.getName()] = f instanceof PDFTextField ? (f.getText() ?? null) : f instanceof PDFCheckBox ? f.isChecked() : (f.getSelected?.() ?? null);
    return out;
  },
  'pdf.js getFieldObjects': async (data) => {
    const all = (await (await getDocument({ data: new Uint8Array(data), verbosity: 0 }).promise).getFieldObjects()) ?? new Map();
    // The first entry of a list can be a nameless parent. A field that is shown twice is there twice.
    return Object.fromEntries([...all].map(([name, list]) => [name, list.filter((f) => f.type)]).filter(([, list]) => list.length).map(([name, list]) => [name, list[0].value]));
  },
  'pdf.js getAnnotations': async (data) => {
    const pdf = await getDocument({ data: new Uint8Array(data), verbosity: 0 }).promise;
    const out = {};
    for (let n = 1; n <= pdf.numPages; n++) for (const a of await (await pdf.getPage(n)).getAnnotations()) if (a.fieldName) out[a.fieldName] = a.fieldValue;
    return out;
  },
};
const out = {};
for (const file of process.argv.slice(2))
  for (const [way, how] of Object.entries(ways)) {
    const name = file;
    (out[name] ??= {})[way] = await how(readFileSync(file)).catch((e) => ({ '!': String(e) }));
  }
console.log(JSON.stringify(out, null, 1));
