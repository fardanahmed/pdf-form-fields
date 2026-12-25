"""How many answers are still what was typed when the spreadsheet is open? Needs LibreOffice: python measure_table.py"""
import csv
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas
from openpyxl import Workbook
from pypdf import PdfWriter

import to_table

OFFICE = shutil.which('soffice') or os.environ.get('SOFFICE', 'C:/Program Files/LibreOffice/program/soffice.com')
CSV = 'Text - txt - csv (StarCalc):44,34,76,1,'
US, UK = ('en-US', 1033), ('en-GB', 2057)
PLACE = '''<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Setup/L10N"><prop oor:name="ooSetupSystemLocale"><value>%s</value></prop></item>
</oor:items>'''

# pdf-lib can't write a password, so the locked copy is made here.
locked = PdfWriter(clone_from='folder/form-3.pdf')
locked.encrypt('club')
locked.write('folder/form-9-locked.pdf')

rows, problems = to_table.read('folder')
names = list(rows[0][1])
typed = [[row[name] for name in names] for _, row in rows]
work = Path(tempfile.mkdtemp())


def shown(file, options='', place=US):
    """What stands in the cells when LibreOffice, set to that place, has opened the file."""
    profile = work / f'profile-{file.stem}'
    (profile / 'user').mkdir(parents=True)
    (profile / 'user' / 'registrymodifications.xcu').write_text(PLACE % place[0], 'utf-8')
    out = work / f'{file.stem}-shown'
    subprocess.run([OFFICE, f'-env:UserInstallation={profile.as_uri()}', '--headless',
                    '--convert-to', f'csv:{CSV},0,false,true,false', *([f'--infilter={options}'] if options else []),
                    '--outdir', str(out), str(file)], check=True, capture_output=True, timeout=90)
    with open(out / f'{file.stem}.csv', encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))[1:]


def plain_csv(name):
    file = work / f'{name}.csv'
    with open(file, 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([names, *typed])
    return file


def through_pandas():
    file = work / 'pandas.xlsx'
    pandas.read_csv(plain_csv('for-pandas')).to_excel(file, index=False)
    return file


def frame():
    file = work / 'frame.xlsx'
    pandas.DataFrame(typed, columns=names).to_excel(file, index=False)
    return file


def appended():
    file, book = work / 'append.xlsx', Workbook()
    for line in [names, *typed]:
        book.active.append(line)
    book.save(file)
    return file


def ours():
    file = work / 'ours.xlsx'
    to_table.write([('', dict(zip(names, line))) for line in typed], [], file)
    return file


WAYS = {
    'CSV, opened': lambda: shown(plain_csv('csv'), f'{CSV},{US[1]},false,false'),
    'CSV, opened, dates on, English (USA)': lambda: shown(plain_csv('csv-us'), f'{CSV},{US[1]},false,true'),
    'CSV, opened, dates on, English (UK)': lambda: shown(plain_csv('csv-uk'), f'{CSV},{UK[1]},false,true', UK),
    'CSV, every column set to Text': lambda: shown(plain_csv('csv-text'), CSV + '/'.join(f'{i}/2' for i in range(1, len(names) + 1)) + f',{US[1]},false,false'),
    'pandas read_csv, then to_excel': lambda: shown(through_pandas()),
    'pandas DataFrame, to_excel': lambda: shown(frame()),
    'openpyxl append': lambda: shown(appended()),
    'to_table.py': lambda: [line[1:] for line in shown(ours())],
}
with ThreadPoolExecutor(3) as pool:
    results = dict(zip(WAYS, pool.map(lambda way: way(), WAYS.values())))

report = {'answers': sum(bool(v) for line in typed for v in line), 'not read': problems, 'ways': {}}
for way, got in results.items():
    assert len(got) == len(typed), way
    changed = [[n, a, b] for want, line in zip(typed, got) for n, a, b in zip(names, want, line) if a != b]
    report['ways'][way] = {'changed': len(changed), 'what': changed}
    print(f'{len(changed):3} of {report["answers"]} changed: {way}')
assert report['ways']['to_table.py']['changed'] == 0
Path('table.json').write_text(json.dumps(report, indent=1, ensure_ascii=False), 'utf-8')
print('not read:', *(f'{file} ({why})' for file, why in problems))
