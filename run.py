"""Reads every file in every way and counts the fields that came out right: python run.py [another-form.pdf]"""

import json
import subprocess
import sys
from pathlib import Path

import pymupdf

from check import differences, kind
from read import WAYS, page_text

TRUTH = json.loads(Path("form.json").read_text(encoding="utf8"))


def same(got, truth):
    if truth is True:
        return got in (True, "Yes", "/Yes")
    if truth is False:
        return got in (False, None, "", "Off", "/Off")
    if truth == "":
        return got in (None, "")
    return got == truth or got == [truth]


def scan():
    """A scan is a picture of the page and nothing else."""
    pdf = pymupdf.open()
    for page in pymupdf.open("files/filled.pdf"):
        pdf.new_page(width=page.rect.width, height=page.rect.height).insert_image(page.rect, pixmap=page.get_pixmap(dpi=200))
    pdf.save("files/scanned.pdf", garbage=4, deflate=True, no_new_id=True)


def read_all(files):
    js = json.loads(subprocess.run(["node", "read.mjs", *files], capture_output=True, encoding="utf8", check=True).stdout)
    out = {}
    for file in files:
        found = out[file] = {}
        for way, how in WAYS.items():
            try:
                found[way] = how(file)
            except KeyError as error:
                found[way] = {"!": f"KeyError: {error}"}
        found.update(js[file])
    return out


if __name__ == "__main__":
    if sys.argv[1:]:  # another form: how many fields does each way see?
        for way, fields in read_all(sys.argv[1:2])[sys.argv[1]].items():
            print(f"{len(fields):4}  {way}: {list(fields)[:2]}")
        sys.exit()
    scan()
    files = [f"files/{n}.pdf" for n in ("filled", "changed", "flattened", "scanned")]
    results = {"filled": {}, "files": {}}
    everything = read_all(files)
    for way, got in everything["files/filled.pdf"].items():
        wrong = {k: got.get(k, "not there") for k, v in TRUTH.items() if k not in got or not same(got[k], v)}
        results["filled"][way] = {"right": len(TRUTH) - len(wrong), "of": len(TRUTH), "wrong": wrong}
    for file in files:
        text = page_text(file)
        results["files"][Path(file).stem] = {
            "kind": kind(file),
            "total, by field": {way: got.get("order.total", "not there") for way, got in everything[file].items()},
            "total is in the text of the page": "1,050.00" in text,
            "differences": differences(file),
        }
    Path("results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for way, r in results["filled"].items():
        print(f"{r['right']:2} of {r['of']}  {way}  {r['wrong'] or ''}")
    for name, r in results["files"].items():
        print(name, r)
