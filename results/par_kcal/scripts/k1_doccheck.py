#!/usr/bin/env python3
"""Document check for section 2 of docs/KCAL_STAGE.md (standard library only; run: run_py.sh scripti results/par_kcal/scripts/k1_doccheck.py).

1. Every number of section 2 (text between the heading '## 2. Stage K1' and the next '## ' heading) must stand as a number token in one of
   tables.md, tables.json, selection.json, table_alldata.json, gates.json (the files of the stage) or indep_check.txt / pytest_k1.txt (printouts of its checks).
   A number written with a minus sign must stand with the minus sign; one written without it may stand with either sign (the text speaks of "5.1 points below").
   Not scanned: headings, inline code in backticks (commit hashes, paths, the seed), dates, and references of the form 'section 0.4'.
2. Every table row of section 2 (a line starting with '|') must be a line of tables.md, character for character.
3. Section 0, amendments A1 and A2 and section 1 of the document are byte-identical to the planner's files / to the committed section 1 (sha256).
4. The word counts quoted in the text (WORSE, DISAGREE, no resolvable difference) agree with the word lists of selection.json.
5. TEST scan: none of the raw TEST category names of results/par_kcal/inputs/test_raw_categories.json occurs as a whole word in section 2 or in the
   result files of the stage (case-sensitive; csv files: the columns that hold object names).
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
K = WT / "results/par_kcal/k1"
COORD = Path("/home/nate/data/foodseg_par/coord")
SEC1_SHA256 = "29ddaa9fb11dd3d45678362f7a76900ccc6603924043d785b64655c2912d894e"       # sha256 of the text of section 1 as committed in 1f813385 (checked by hand: unchanged since)
CORPUS = ["tables.md", "tables.json", "selection.json", "table_alldata.json", "gates.json", "indep_check.txt", "pytest_k1.txt"]
SCAN_FILES = ["tables.md", "tables.json", "selection.json", "table_alldata.json", "gates.json", "pred.csv", "indep_check.txt", "pytest_k1.txt"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")

doc = DOC.read_text()
start = doc.index("## 2. Stage K1")
end = doc.index("\n## ", start + 5)
sec = doc[start:end]
fails = 0

# 3. byte identity of the surrounding parts
decl, a1, a2 = (COORD / "kcal_decl_0.md").read_text(), (COORD / "kcal_A1.md").read_text(), (COORD / "kcal_A2.md").read_text()
ident = doc.startswith(decl) and doc.endswith(a1 + a2)
print("section 0 and amendments A1, A2 byte-identical to the planner's files:", ident)
fails += 0 if ident else 1
s1 = doc.index("## 1. Stage K0a")
sec1 = doc[s1:doc.index("\n## ", s1 + 5)]
sha1 = hashlib.sha256(sec1.encode()).hexdigest()
print("section 1 unchanged (sha256 of its text equals the committed one):", sha1 == SEC1_SHA256)
fails += 0 if sha1 == SEC1_SHA256 else 1
order_ok = doc.index("## 1. Stage K0a") < start < doc.index("\n## Amendments\n")
print("section 2 sits between section 1 and '## Amendments':", order_ok)
fails += 0 if order_ok else 1

# 2. table rows verbatim
tm_lines = set((K / "tables.md").read_text().split("\n"))
rows = [l for l in sec.split("\n") if l.startswith("|")]
bad_rows = [l for l in rows if l not in tm_lines]
print(f"table rows in section 2: {len(rows)}, not verbatim in tables.md: {len(bad_rows)}")
fails += len(bad_rows)
for l in bad_rows[:5]:
    print("  ROW", l[:120])

# 1. numbers
corpus_tokens = set()
for n in CORPUS:
    corpus_tokens |= set(NUM.findall((K / n).read_text()))
corpus_abs = {t.lstrip("-") for t in corpus_tokens}
txt = "\n".join(l for l in sec.split("\n") if not l.startswith("#") and not l.startswith("|"))
txt = re.sub(r"`[^`]*`", " ", txt)
txt = re.sub(r"\d{4}-\d{2}-\d{2}", " ", txt)
txt = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", txt)
txt = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", txt)
txt = re.sub(r"\bitem\s+\d\b", " ", txt)
toks = NUM.findall(txt)
missing = sorted({t for t in toks if (t not in corpus_tokens if t.startswith("-") else t not in corpus_abs)})
print(f"numbers in section 2 (outside table rows, which are verbatim lines of tables.md): {len(toks)} tokens, {len(set(toks))} distinct, not found in the stage files: {len(missing)}")
for t in missing:
    ctx = [m.start() for m in re.finditer(re.escape(t), txt)][:1]
    print("  MISSING", t, "|", txt[max(0, ctx[0] - 60):ctx[0] + 30].replace("\n", " ") if ctx else "")
fails += len(missing)

# 4. word counts of the text against selection.json
sel = json.loads((K / "selection.json").read_text())
wn, ws = sel["words_new_food"], sel["words_seen_food"]
claims = [f"Of the {sel['n_candidates_compared']} compared, {len(wn['WORSE'])} are WORSE than S",
          f"({len(wn['WORSE']) and ', '.join(wn['WORSE'])})", f"{len(wn['DISAGREE'])} is flagged DISAGREE", f"{len(wn['NO RESOLVABLE DIFFERENCE'])} show no resolvable difference",
          f"under SEEN FOOD {len(ws['WORSE'])} of the {sel['n_candidates_compared']} are WORSE than S, {len(ws['DISAGREE'])} is flagged DISAGREE and {len(ws['NO RESOLVABLE DIFFERENCE'])} show no resolvable difference",
          f"{sel['n_candidates_compared']} estimators are compared with S by the rule ({', '.join(['K', 'Mk', 'Mg', 'C0', 'C1a', 'C1k', 'C1g', 'Bsc', 'Gsc', 'Sk', 'Sg', 'W', 'Bsm'])})",
          f"The rule returned X = {sel['X']}", f"`dsh.freeze_criterion_met` {'true' if sel['dsh']['freeze_criterion_met'] else 'false'}"]
bad_claims = [c for c in claims if c not in sec]
print(f"word counts and decisions quoted in the text: {len(claims)} claims, not found in the text as written from selection.json: {len(bad_claims)}")
for c in bad_claims:
    print("  CLAIM", c)
fails += len(bad_claims)

# 5. TEST scan
guard = json.loads((WT / "results/par_kcal/inputs/test_raw_categories.json").read_text())
hits = 0
CAT_COLS = ("category", "family")


def scan_text(fn):
    p = K / fn
    if not fn.endswith(".csv"):
        return [p.read_text()]
    with open(p, newline="") as fh:
        return [str(r[c]) for r in csv.DictReader(fh) for c in CAT_COLS if c in r]


texts = {fn: scan_text(fn) for fn in SCAN_FILES}
for name in guard["test_raw"]:
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    if pat.search(sec):
        hits += 1
    for fn in SCAN_FILES:
        hits += sum(1 for t in texts[fn] if pat.search(t))
print(f"TEST scan: {len(guard['test_raw'])} raw TEST category names looked for in section 2 and {len(SCAN_FILES)} result files (csv: columns {', '.join(CAT_COLS)}): {hits} occurrences")
fails += hits
print("RESULT:", "OK" if fails == 0 else f"{fails} problem(s)")
sys.exit(0 if fails == 0 else 1)
