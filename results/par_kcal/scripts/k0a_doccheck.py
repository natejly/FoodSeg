#!/usr/bin/env python3
"""Document check for section 1 of docs/KCAL_STAGE.md (standard library only; run: run_py.sh scripti results/par_kcal/scripts/k0a_doccheck.py).

1. Every number of section 1 (text between the heading '## 1. Stage K0a' and the next '## ' heading) must stand as a number token in one of
   tables.md, tables.json, per_family.csv, gates.json (the files of the stage) or indep_check.txt / pytest_k0a.txt (printouts of its checks).
   Not scanned: headings, inline code in backticks (commit hashes, paths, the seed), dates, and references of the form 'section 0.4'.
2. Every table row of section 1 (a line starting with '|') must be a line of tables.md, character for character.
3. Section 0 and amendment A1 of the document are byte-identical to the planner's files.
4. TEST scan: none of the raw TEST category names of results/par_kcal/inputs/test_raw_categories.json occurs as a whole word in section 1 or in the
   result files of the stage (case-sensitive).
Prints a report and exits 1 on any failure.
"""
import csv
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs/KCAL_STAGE.md"
K = WT / "results/par_kcal/k0a"
COORD = Path("/home/nate/data/foodseg_par/coord")
CORPUS = ["tables.md", "tables.json", "per_family.csv", "gates.json", "indep_check.txt", "pytest_k0a.txt"]
SCAN_FILES = ["tables.md", "tables.json", "per_family.csv", "gates.json", "rows.csv", "indep_check.txt", "pytest_k0a.txt"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")

doc = DOC.read_text()
start = doc.index("## 1. Stage K0a")
end = doc.index("\n## ", start + 5)
sec = doc[start:end]

fails = 0
# 3. byte identity of the surrounding parts
decl, a1 = (COORD / "kcal_decl_0.md").read_text(), (COORD / "kcal_A1.md").read_text()
ident = doc.startswith(decl) and doc.endswith(a1)
print("section 0 and amendment A1 byte-identical to the planner's files:", ident)
fails += 0 if ident else 1

# 2. table rows verbatim
tm_lines = set((K / "tables.md").read_text().split("\n"))
rows = [l for l in sec.split("\n") if l.startswith("|")]
bad_rows = [l for l in rows if l not in tm_lines]
print(f"table rows in section 1: {len(rows)}, not verbatim in tables.md: {len(bad_rows)}")
fails += len(bad_rows)
for l in bad_rows[:5]:
    print("  ROW", l[:120])

# 1. numbers
corpus_tokens = set()
for n in CORPUS:
    corpus_tokens |= set(NUM.findall((K / n).read_text()))
txt = "\n".join(l for l in sec.split("\n") if not l.startswith("#"))
txt = re.sub(r"`[^`]*`", " ", txt)
txt = re.sub(r"\d{4}-\d{2}-\d{2}", " ", txt)
txt = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", txt)
txt = re.sub(r"\b0\.1\b", " ", txt)      # 'the interface question of 0.1' (a section reference without the word section)
toks = NUM.findall(txt)
missing = sorted({t for t in toks if t not in corpus_tokens})
print(f"numbers in section 1: {len(toks)} tokens, {len(set(toks))} distinct, not found in the stage files: {len(missing)}")
for t in missing:
    ctx = [m.start() for m in re.finditer(re.escape(t), txt)][:1]
    print("  MISSING", t, "|", txt[max(0, ctx[0] - 50):ctx[0] + 30].replace("\n", " ") if ctx else "")
fails += len(missing)

# 4. TEST scan
guard = json.loads((WT / "results/par_kcal/inputs/test_raw_categories.json").read_text())
hits = 0
CAT_COLS = ("category", "categories", "name", "family")      # csv files: only the columns that hold object names (FNDDS descriptions may contain a word like 'Egg')


def scan_text(fn):
    p = K / fn
    if not fn.endswith(".csv"):
        return [p.read_text()]
    with open(p, newline="") as fh:
        return [str(r[c]) for r in csv.DictReader(fh) for c in CAT_COLS if c in r]


texts ={fn: scan_text(fn) for fn in SCAN_FILES}
for name in guard["test_raw"]:
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    if pat.search(sec):
        hits += 1
    for fn in SCAN_FILES:
        hits += sum(1 for t in texts[fn] if pat.search(t))
print(f"TEST scan: {len(guard['test_raw'])} raw TEST category names looked for in section 1 and {len(SCAN_FILES)} result files "
      f"(csv files: columns {', '.join(CAT_COLS)}): {hits} occurrences")
fails += hits
print("RESULT:", "OK" if fails == 0 else f"{fails} problem(s)")
sys.exit(0 if fails == 0 else 1)
