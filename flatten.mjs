// Flattens a filled form with pdf-lib: node flatten.mjs filled.pdf flat.pdf
import { readFileSync, writeFileSync } from 'node:fs';
import { PDFDocument } from 'pdf-lib';

const [filled, flat] = process.argv.slice(2);
const pdf = await PDFDocument.load(readFileSync(filled));
pdf.getForm().flatten();
writeFileSync(flat, await pdf.save());
