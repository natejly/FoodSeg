#!/usr/bin/env python3
"""Document check for section 3 of docs/KCAL_STAGE.md (standard library only; run: run_py.sh scripti results/par_kcal/scripts/k3_doccheck.py > results/par_kcal/k3/doccheck.txt).

1. Everything of the document outside section 3 is byte-identical to the document as committed before section 3 was inserted (sha256 of the text with section 3
   cut out), and section 0 and amendments A1, A2 are byte-identical to the planner's files.  Section 3 sits after section 2 and before '## Amendments'.
2. Every number of section 3 must stand as a number token in one of the stage files (tables.md, ranges_tables.md, tables.json, halfwidths.json, gates.json,
   gates_ranges.json, coverage.csv, indep_check.txt, pytest_k3.txt, the candidate table.json, K1's table_alldata.json).  A number written with a minus sign must stand
   with the minus sign; one written without it may stand with either sign.  Not scanned: headings, inline code in backticks (paths, hashes, the seed), dates, and
   references of the form 'section 0.4' or 'amendment A2 item 3'.
3. Every table row of section 3 (a line starting with '|') must be a line of tables.md or ranges_tables.md, character for character.
4. The counts of words quoted in the text agree with dev_paired.csv (sentences generated here from the file must occur in the text as written).
5. TEST scan: none of the raw TEST category names of results/par_kcal/inputs/test_raw_categories.json occurs as a whole word in section 3 or in the result files of the
   stage (case-sensitive; csv files: the columns that hold names and ids).
Prints a report and exits 1 on any failure.
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs/KCAL_STAGE.md"
K = WT / "results/par_kcal/k3"
CAND = WT / "results/par_kcal/frozen_candidate"
K1 = WT / "results/par_kcal/k1"
COORD = Path("/home/nate/data/foodseg_par/coord")
PRE_SHA256 = "fb24e6ef68adfa157477fed2f3b909910e18c77556ac204fb71f2e418cf4918a"          # sha256 of docs/KCAL_STAGE.md as committed in b24dac2a, before section 3
CORPUS = [K / n for n in ("tables.md", "ranges_tables.md", "tables.json", "halfwidths.json", "gates.json", "gates_ranges.json", "coverage.csv", "indep_check.txt", "pytest_k3.txt")]
CORPUS += [CAND / "table.json", K1 / "table_alldata.json"]
SCAN_FILES = ["tables.md", "ranges_tables.md", "tables.json", "halfwidths.json", "gates.json", "gates_ranges.json", "coverage.csv", "dev_items.csv", "dev_cells.csv",
              "dev_paired.csv", "dev_ranges.csv", "dev_volume_logerr.csv", "resid_true_volume.csv", "indep_check.txt", "pytest_k3.txt"]
NAME_COLS = ("id", "category", "family", "name", "name_chain", "name_priced", "object", "celltag")
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
WORDS = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")

doc = DOC.read_text()
start = doc.index("## 3. Stage K3")
end = doc.index("## Amendments\n", start + 5)
sec = doc[start:end]
fails = 0

# 1. byte identity of the rest
rest = doc[:start] + doc[end:]
same = hashlib.sha256(rest.encode()).hexdigest() == PRE_SHA256
print("the document without section 3 is byte-identical to the committed document before section 3:", same)
fails += 0 if same else 1
decl, a1, a2 = (COORD / "kcal_decl_0.md").read_text(), (COORD / "kcal_A1.md").read_text(), (COORD / "kcal_A2.md").read_text()
ident = doc.startswith(decl) and doc.endswith(a1 + a2)
print("section 0 and amendments A1, A2 byte-identical to the planner's files:", ident)
fails += 0 if ident else 1
order_ok = doc.index("## 2. Stage K1") < start < doc.index("\n## Amendments\n") and doc.count("## 3. Stage K3") == 1
print("section 3 sits between section 2 and '## Amendments' (once):", order_ok)
fails += 0 if order_ok else 1

# 3. table rows verbatim
lines = set()
for n in ("tables.md", "ranges_tables.md"):
    lines |= set((K / n).read_text().split("\n"))
rows = [l for l in sec.split("\n") if l.startswith("|")]
bad_rows = [l for l in rows if l not in lines]
print(f"table rows in section 3: {len(rows)}, not verbatim in tables.md or ranges_tables.md: {len(bad_rows)}")
fails += len(bad_rows)
for l in bad_rows[:5]:
    print("  ROW", l[:140])

# 2. numbers
tokens = set()
for p in CORPUS:
    tokens |= set(NUM.findall(p.read_text()))
absn = {t.lstrip("-") for t in tokens}
with open(K / "dev_paired.csv", newline="") as f:
    pr = list(csv.DictReader(f))


def counts(sel):
    c = {w: sum(1 for r in sel if r["word"] == w) for w in WORDS}
    return f"BETTER {c['BETTER']}, WORSE {c['WORSE']}, DISAGREE {c['DISAGREE']}, NO RESOLVABLE DIFFERENCE {c['NO RESOLVABLE DIFFERENCE']}"


prim = [r for r in pr if r["capture"] == "T0"]
second = [r for r in pr if r["capture"] != "T0"]
claims = [f"All {len(pr)} paired lines: {counts(pr)}.", f"Primary block (capture T0, {len(prim)} lines): {counts(prim)}.",
          f"Second block (captures T2 and T6, {len(second)} lines): {counts(second)}."]
for pid in sorted({r["pair"] for r in pr}):
    claims.append(f"Comparison {pid} over the 6 lines (3 captures, 2 sensors): {counts([r for r in pr if r['pair'] == pid])}.")
txt = "\n".join(l for l in sec.split("\n") if not l.startswith("#") and not l.startswith("|"))
for c in claims:                      # these sentences are generated from dev_paired.csv and must occur as written (step 4): their numbers are not looked for in the corpus
    txt = txt.replace(c, " ")
txt = re.sub(r"`[^`]*`", " ", txt)
txt = re.sub(r"\d{4}-\d{2}-\d{2}", " ", txt)
txt = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", txt)
txt = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", txt)
txt = re.sub(r"\bitem\s+\d\b", " ", txt)
toks = NUM.findall(txt)
missing = sorted({t for t in toks if (t not in tokens if t.startswith("-") else t not in absn)})
print(f"numbers in section 3 (outside table rows, which are verbatim lines of the table files): {len(toks)} tokens, {len(set(toks))} distinct, not found in the stage files: {len(missing)}")
for t in missing:
    ctx = [m.start() for m in re.finditer(re.escape(t), txt)][:1]
    print("  MISSING", t, "|", txt[max(0, ctx[0] - 70):ctx[0] + 30].replace("\n", " ") if ctx else "")
fails += len(missing)

# 4. word counts of the paired lines (sentences generated above from dev_paired.csv)
bad_claims = [c for c in claims if c not in sec]
print(f"word counts quoted in the text: {len(claims)} sentences generated from dev_paired.csv, not found in the text as written: {len(bad_claims)}")
for c in bad_claims:
    print("  CLAIM", c)
fails += len(bad_claims)

# 5. TEST scan
guard = json.loads((WT / "results/par_kcal/inputs/test_raw_categories.json").read_text())


def scan_text(fn):
    p = K / fn
    if not fn.endswith(".csv"):
        return [p.read_text()]
    with open(p, newline="") as fh:
        return [str(r[c]) for r in csv.DictReader(fh) for c in NAME_COLS if c in r]


texts = {fn: scan_text(fn) for fn in SCAN_FILES}
hits = 0
for name in guard["test_raw"]:
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    if pat.search(sec):
        hits += 1
    for fn in SCAN_FILES:
        hits += sum(1 for t in texts[fn] if pat.search(t))
print(f"TEST scan: {len(guard['test_raw'])} raw TEST category names looked for in section 3 and {len(SCAN_FILES)} result files (csv: columns {', '.join(NAME_COLS)}): {hits} occurrences")
fails += hits
print("RESULT:", "OK" if fails == 0 else f"{fails} problem(s)")
sys.exit(0 if fails == 0 else 1)
