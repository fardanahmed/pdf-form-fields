"""One spreadsheet from a folder of filled PDF forms: python to_table.py folder answers.xlsx"""
import sys
from pathlib import Path

from openpyxl import Workbook
from pypdf import PdfReader
from pypdf.generic import NameObject


def answers(file):
    reader = PdfReader(file)
    if reader.is_encrypted and not reader.decrypt(''):
        raise ValueError('needs a password')
    fields = reader.get_fields()
    if not fields:
        raise ValueError('has no fields, only a page')
    return {name: text(field) for name, field in fields.items() if '/FT' in field}


def text(field):
    value = field.get('/V')
    if value is None or value == '/Off':
        return ''
    if isinstance(value, list):
        return ', '.join(map(str, value))
    if not isinstance(value, NameObject):
        return str(value)
    # A tick or a choice is a name, and names begin with a slash. Some forms number their choices and keep the words apart.
    name, words = value[1:], field.get('/Opt', [])
    return str(words[int(name)]) if name.isdigit() and int(name) < len(words) else name


def read(folder):
    rows, problems = [], []
    for file in sorted(Path(folder).glob('*.pdf')):
        # One bad file must not stop the others, and it must not disappear either.
        try:
            rows.append((file.name, answers(file)))
        except Exception as error:
            problems.append((file.name, str(error)))
    return rows, problems


def write(rows, problems, target):
    book = Workbook()
    sheet = book.active
    sheet.title = 'Answers'
    # Every name that any of the forms has, in the order in which they turn up.
    columns = list(dict.fromkeys(name for _, row in rows for name in row))
    lines = [['File', *columns]] + [[file, *(row.get(name, '') for name in columns)] for file, row in rows]
    for page, content in [(sheet, lines), (book.create_sheet('Not read'), [['File', 'Why'], *problems])]:
        for r, line in enumerate(content, 1):
            for c, value in enumerate(line, 1):
                cell = page.cell(r, c)
                # As text, whatever it looks like. Without the second line an answer that begins with = becomes a formula.
                cell.value, cell.number_format = value, '@'
                cell.data_type = 's'
    book.save(target)


if __name__ == '__main__':
    rows, problems = read(sys.argv[1])
    write(rows, problems, sys.argv[2])
    print(f'{len(rows)} forms in {sys.argv[2]}')
    for file, why in problems:
        print(f'not read: {file} {why}')
