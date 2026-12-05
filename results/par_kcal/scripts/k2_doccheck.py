#!/usr/bin/env python3
"""Document check for results/par_kcal/k2/README.md (standard library only; run: run_py.sh scripti results/par_kcal/scripts/k2_doccheck.py).

1. Every number of the README must stand as a number token in one of the stage's own files (tables.md, tables.json, gates.json, selection.json, names.csv,
   per_family.csv, classes.csv, between_tables.csv, atwater.csv, indep_check.txt, pytest_k2.txt). Not scanned: headings, inline code in backticks (commit hashes,
   paths, the seed), dates, and references of the form 'section 0.7'.
2. Every table row of the README (a line starting with '|') must be a line of tables.md, character for character.
3. The selection sentence of selection.json must stand verbatim in the README; the A2 commit hash of gates.json must stand in the README.
4. TEST scan: none of the raw TEST category names of results/par_kcal/inputs/test_raw_categories.json occurs as a whole word (case-sensitive) in the README or in the
   text of tables.md, tables.json, gates.json, selection.json, indep_check.txt, pytest_k2.txt, nor in the columns category, name, family of the csv files; no value of
   those columns equals a friendly TEST name.
Prints a report and exits 1 on any failure.
"""
import csv
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
K = WT / "results/par_kcal/k2"
README = K / "README.md"
CORPUS = ["tables.md", "tables.json", "gates.json", "selection.json", "names.csv", "per_family.csv", "classes.csv", "between_tables.csv", "atwater.csv",
          "indep_check.txt", "pytest_k2.txt"]
SCAN_TEXT = ["tables.md", "tables.json", "gates.json", "selection.json", "indep_check.txt", "pytest_k2.txt"]
SCAN_CSV = ["pred.csv", "names.csv", "per_family.csv", "classes.csv", "between_tables.csv", "atwater.csv"]
CAT_COLS = ("category", "categories", "name", "family")
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")

doc = README.read_text()
fails = 0

# 2. table rows verbatim
tm_lines = set((K / "tables.md").read_text().split("\n"))
rows = [l for l in doc.split("\n") if l.startswith("|")]
bad_rows = [l for l in rows if l not in tm_lines]
print(f"table rows in the README: {len(rows)}, not verbatim in tables.md: {len(bad_rows)}")
fails += len(bad_rows)
for l in bad_rows[:6]:
    print("  ROW", l[:140])

# 1. numbers
corpus_tokens = set()
for n in CORPUS:
    corpus_tokens |= set(NUM.findall((K / n).read_text()))
txt = "\n".join(l for l in doc.split("\n") if not l.startswith("#") and not l.startswith("|"))
txt = re.sub(r"`[^`]*`", " ", txt)
txt = re.sub(r"\d{4}-\d{2}-\d{2}", " ", txt)
txt = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", txt)
toks = NUM.findall(txt)
missing = sorted({t for t in toks if t not in corpus_tokens})
print(f"numbers in the README text (table rows are checked as rows): {len(toks)} tokens, {len(set(toks))} distinct, not found in the stage files: {len(missing)}")
for t in missing:
    ctx = [m.start() for m in re.finditer(re.escape(t), txt)][:1]
    print("  MISSING", t, "|", txt[max(0, ctx[0] - 60):ctx[0] + 30].replace("\n", " ") if ctx else "")
fails += len(missing)

# 3. selection sentence and A2 hash
sel = json.loads((K / "selection.json").read_text())
gates = json.loads((K / "gates.json").read_text())
ok_sel = sel["sentence"] in doc
ok_hash = gates["a2"]["commit_seen_before_scoring"] in doc
print("selection sentence of selection.json stands verbatim in the README:", ok_sel)
print("A2 commit hash of gates.json stands in the README:", ok_hash)
fails += (0 if ok_sel else 1) + (0 if ok_hash else 1)

# 4. TEST scan
guard = json.loads((WT / "results/par_kcal/inputs/test_raw_categories.json").read_text())
hits = 0
texts = {"README.md": [doc]}
for fn in SCAN_TEXT:
    texts[fn] = [(K / fn).read_text()]
friendly = {x.lower() for x in guard["test_friendly"]}
eq_hits = 0
for fn in SCAN_CSV:
    with open(K / fn, newline="") as fh:
        vals = [str(r[c]) for r in csv.DictReader(fh) for c in CAT_COLS if c in r]
    texts[fn] = vals
    eq_hits += sum(1 for v in vals if v.lower().replace("_", " ") in friendly)
for name in guard["test_raw"]:
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    for fn, ts in texts.items():
        hits += sum(1 for t in ts if pat.search(t))
print(f"TEST scan: {len(guard['test_raw'])} raw TEST category names looked for in the README, {len(SCAN_TEXT)} text files and the name columns of {len(SCAN_CSV)} csv files "
      f"(columns {', '.join(CAT_COLS)}): {hits} occurrences; values equal to a friendly TEST name: {eq_hits}")
fails += hits + eq_hits
print("RESULT:", "OK" if fails == 0 else f"{fails} problem(s)")
sys.exit(0 if fails == 0 else 1)
