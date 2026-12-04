"""naming claims audit, script 3: screen of every decimal number in the RESULTS sections of the two documents against the committed result files.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_03_number_screen.py

A document number x (a decimal such as 53.5, sign ignored) is FOUND when a committed .md result file holds the same token.  JSON files are NOT used in this
screen on purpose: a value v or 100 v of a large JSON rounded to one decimal covers nearly every one-decimal number (a first version that did this found
1764 of 1767 numbers and was discarded as vacuous).  A hit does not prove the right context; a miss is a lead (numbers that live only in JSON, or derived
numbers).  JSON-only numbers are traced by hand in naming_01, naming_02, naming_04 and in the audit table.  Output: found / missing per document section and
the list of misses (line, number, context).

Files searched: results/name3d/**/*.md and results/cropname/*.md.
Writes results/par_claims/naming_recompute/03_number_screen.json.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

NUM = re.compile(r"(?<![\w.])[-+]?\d+\.\d+(?![\w.])")


def leaves(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from leaves(v)
    elif isinstance(x, list):
        for v in x:
            yield from leaves(v)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield float(x)


def build_index(files):
    idx = {}  # decimals -> set of strings
    for f in files:
        t = f.read_text(errors="ignore") if f.suffix == ".md" else None
        if t is not None:
            for m in NUM.findall(t):
                s = m.lstrip("+-")
                idx.setdefault(len(s.split(".")[1]), set()).add(s)
            for m in re.findall(r"(?<![\w.])\d+(?![\w.])", t):
                idx.setdefault(0, set()).add(m)
        else:
            try:
                data = json.loads(f.read_text())
            except Exception:
                continue
            for v in leaves(data):
                for k in (v, 100 * v):
                    for d in (1, 2, 3):
                        idx.setdefault(d, set()).add(f"{abs(k):.{d}f}")
    return idx


FILES = sorted(p for p in (K.RES / "name3d").rglob("*") if p.suffix == ".md") + sorted(p for p in (K.RES / "cropname").glob("*") if p.suffix == ".md")
IDX = build_index(FILES)

SECTIONS = {
    "CROP_NAMING.md": [("tables+reading (36-111)", 36, 111), ("cost, N5, recommended, caveats (113-128)", 113, 128)],
    "NAME_3D.md": [("A1 amendment (118-128)", 118, 128), ("D1-D2 (173-207)", 173, 207), ("D3-D4 (209-224)", 209, 224), ("D5-D8 (226-236)", 226, 236),
                   ("TEST (238-251)", 238, 251), ("real (253-265)", 253, 265), ("nightgen (267-270)", 267, 270), ("arm E (272-274)", 272, 274),
                   ("Madima (276-278)", 276, 278), ("summary (280-284)", 280, 284)],
}
res = {}
for doc, secs in SECTIONS.items():
    lines = (K.DOCS / doc).read_text().splitlines()
    for name, lo, hi in secs:
        found = 0
        miss = []
        tot = 0
        for i in range(lo - 1, min(hi, len(lines))):
            ln = lines[i]
            if ln.startswith("|---"):
                continue
            for m in NUM.finditer(ln):
                s = m.group(0).lstrip("+-")
                d = len(s.split(".")[1])
                tot += 1
                if s in IDX.get(d, set()):
                    found += 1
                else:
                    a = max(0, m.start() - 40)
                    miss.append({"line": i + 1, "number": m.group(0), "ctx": ln[a:m.end() + 25].replace("\n", " ")})
        res[f"{doc} {name}"] = {"numbers": tot, "found": found, "missing": len(miss), "misses": miss}
tot_n = sum(v["numbers"] for v in res.values())
tot_f = sum(v["found"] for v in res.values())
print(f"files searched {len(FILES)}; numbers {tot_n}, found {tot_f}, missing {tot_n - tot_f}")
for k, v in res.items():
    print(f"  {k}: {v['numbers']} numbers, {v['missing']} missing")
for k, v in res.items():
    for m in v["misses"]:
        print(f"   MISS {k.split(' ')[0]} L{m['line']}: {m['number']}  ...{m['ctx']}...")
K.dump(res, "03_number_screen.json")
