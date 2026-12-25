// Draws the first page of each file as pdf.js does: node draw.mjs one.pdf two.pdf ... writes one.pdfjs.png
import { readFileSync, writeFileSync } from 'node:fs';
import { createCanvas } from '@napi-rs/canvas';
import { getDocument } from 'pdfjs-dist/legacy/build/pdf.mjs';

for (const file of process.argv.slice(2)) {
  const page = await (await getDocument({ data: new Uint8Array(readFileSync(file)), verbosity: 0, standardFontDataUrl: 'node_modules/pdfjs-dist/standard_fonts/' }).promise).getPage(1);
  const viewport = page.getViewport({ scale: 2 });
  const canvas = createCanvas(viewport.width, viewport.height);
  await page.render({ canvas, viewport }).promise;
  writeFileSync(file.replace(/pdf$/, 'pdfjs.png'), canvas.toBuffer('image/png'));
}
