"""Checks that every number of results/par_kcal/k0b/README.md stands in a file produced by the run (standard library only).

Two checks.  (1) Every cell string of the form "m [lo, hi]" (optionally followed by "(signed s)") must occur verbatim in tables.md.
(2) Every other number token must either occur as a token of tables.md, or equal (formatted to the same number of decimals, or in
scientific notation to the same mantissa) some number of gates.json, cells.csv, paired.csv or indep_check.txt.  A short list of
constants that are not data (the seed, the resample count, tolerances, the envelope ratio, the blend weights) is allowed.
Numbers inside code spans, fenced blocks, dates and hexadecimal hashes are not tokens.

    python3 -I results/par_kcal/scripts/k0b_readme_check.py        exit status 0 only if nothing is unmatched
"""
import csv
import json
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "k0b"
ALLOWED = {"10000", "20261205", "1e-9", "1e-13", "1.28", "0.75", "0.25", "95"}
TOKEN = re.compile(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?(?![\w])")
CELL = re.compile(r"-?\d+\.\d \[-?\d+\.\d, -?\d+\.\d\](?: \(signed -?\d+\.\d\))?")

readme = (D / "README.md").read_text(encoding="utf-8")
md = (D / "tables.md").read_text(encoding="utf-8")

text = re.sub(r"```.*?```", " ", readme, flags=re.S)
text = re.sub(r"`[^`]*`", " ", text)
text = re.sub(r"\d{4}-\d{2}-\d{2}", " ", text)
text = re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.M)
text = re.sub(r"^#+ .*$", " ", text, flags=re.M)                 # section headings carry section numbers

unmatched = []
cells = CELL.findall(text)
for c in cells:
    if c not in md:
        unmatched.append(f"cell string not in tables.md: {c}")
text_wo_cells = CELL.sub(" ", text)

md_tokens = set(TOKEN.findall(md))
values = []
for name in ("cells.csv", "paired.csv"):
    with open(D / name, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for v in row.values():
                try:
                    values.append(float(v))
                except ValueError:
                    pass
js = json.loads((D / "gates.json").read_text(encoding="utf-8"))


def walk(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield float(o)


values += list(walk(js))
for name in ("indep_check.txt", "pytest_output.txt"):
    values += [float(t) for t in TOKEN.findall((D / name).read_text(encoding="utf-8"))]
fixed = [set() for _ in range(5)]
for v in values:
    for d in range(5):
        fixed[d].add(f"{v:.{d}f}")
sci = {f"{v:.2e}" for v in values if v != 0} | {f"{v:.1e}" for v in values if v != 0}


def known(tok: str) -> bool:
    if tok in ALLOWED or tok in md_tokens or tok.lstrip("+") in md_tokens:
        return True
    t = tok.lstrip("+")
    if "e" in t:
        mant = t.split("e")[0]
        dec = len(mant.split(".")[1]) if "." in mant else 0
        return any(float(s) == float(t) for s in sci) if dec <= 2 else False
    dec = len(t.split(".")[1]) if "." in t else 0
    return dec < 5 and t in fixed[dec]


n_tok = 0
for tok in TOKEN.findall(text_wo_cells):
    n_tok += 1
    if not known(tok):
        i = text_wo_cells.find(tok)
        unmatched.append(f"number {tok!r} not found: ...{text_wo_cells[max(0, i - 50): i + 30].strip()}...")
print(f"README numbers checked: {len(cells)} cell strings (verbatim in tables.md), {n_tok} other number tokens; unmatched {len(unmatched)}")
for u in unmatched:
    print(u)
sys.exit(1 if unmatched else 0)
