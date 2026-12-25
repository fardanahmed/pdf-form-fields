"""Asks the same checks about real files and compares them with labels.
python scanned_real.py                 # counts from real.json
python scanned_real.py folder          # asks again, the folder holds the three repositories named in real.json"""
import json
import sys
from pathlib import Path

real = json.loads(Path('real.json').read_text('utf-8'))
files = real['files']
if len(sys.argv) > 1:
    from scanned import ask
    for name, row in files.items():
        row['answers'] = ask(str(Path(sys.argv[1]) / name))
    Path('real.json').write_text(json.dumps(real, indent=1, ensure_ascii=False), 'utf-8')

scans = [row['answers'] for row in files.values() if row['label'] == 'ocr']
texts = [row['answers'] for row in files.values() if row['label'] == 'text']
print(f'{len(files)} files: {len(scans)} need OCR, {len(texts)} have their text, {len(files) - len(scans) - len(texts)} without words or half and half')
for check in scans[0]:
    print(f'{check:44} scans it did not notice {sum(row[check] is not True for row in scans):2} | text it took for a scan {sum(row[check] is not False for row in texts):2}')
