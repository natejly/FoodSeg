#!/usr/bin/env python3
"""Document check for section 6 of docs/KCAL_STAGE.md (standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k6_doccheck.py > results/par_kcal/k6/doccheck.txt

1. Everything of the document outside section 6 is byte-identical to the document after part 0 of stage K6 (amendment A3 appended verbatim at the end, nothing else changed):
   sha256 of the text with section 6 cut out against PRE_SHA256; the document ends with the text of /home/nate/data/foodseg_par/coord/kcal_A3.md (when that file exists); section 6 sits
   once, after section 5 and before '## Amendments'.
2. Table blocks: every block of the section that starts with '#### Table' equals, line for line, the block of the same title in a_tables.md, b_tables.md or c_tables.md (title lowered
   by two levels); the section holds no table row outside these blocks.
3. Numbers: every number of the prose stands as a number token in the corpus (the three tables files, gates.json, indep_check.txt, indep_tamper_test.txt, the tables of the scoring,
   endpoints.json, the tables of stage K3, dev_paired.csv of stage K3).  A number written with a minus sign must stand with the minus sign.  Numbers that stand only in the earlier
   text of the document (amendment A3, sections 0 to 5) are listed, not failed.  Not scanned: headings, fenced and inline code, dates, clock times, section and amendment references.
4. Generated claims: every number string of section6_claims.txt occurs in the section; a set of sentences is recomputed here from the csv files by independent code and found as written.
5. 'after the look': every table title and the first paragraph of every subsection and of the section carry the words.
6. Gates: gates.json says all parts pass; the independent check printed 0 mismatches and the tamper test found some; SHA256SUMS.txt matches the files; the 46 ids of a_flags.csv are the ids of
   G1 and G2; no row of an object outside the two allowed sets carries a truth column; the scene range s996000 to s997999 occurs nowhere in the section or in the new result files.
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
K6 = WT / "results/par_kcal/k6"
HELD = WT / "results/par_kcal/heldout"
A3 = Path("/home/nate/data/foodseg_par/coord/kcal_A3.md")
PRE_SHA256 = "f015ed8a2894f776dcbf3b322517e7b8ba1ad866f533b91220159bcc946a2bf0"      # docs/KCAL_STAGE.md after part 0 (commit 09d75d95), before section 6
START = "## 6. After the look: the density flag, the restored DEV scenes, and the pipeline as it runs"
END = "## Amendments\n"
CORPUS = [K6 / n for n in ("a_tables.md", "b_tables.md", "c_tables.md", "gates.json", "indep_check.txt", "indep_tamper_test.txt")]
CORPUS += [HELD / "tables.md", HELD / "endpoints.json", WT / "results/par_kcal/k3/tables.md", WT / "results/par_kcal/k3/dev_paired.csv"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
WORDS = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")
CHAIN_ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
fails = 0


def report(ok, msg):
    global fails
    print(("ok   " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


doc = DOC.read_text()
# ---- 1. byte identity of the rest
assert doc.count(START) == 1 and doc.count(END) == 1, "section 6 or '## Amendments' not found exactly once"
a = doc.index(START)
b = doc.index(END, a)
sec = doc[a:b]
rest = doc[:a] + doc[b:]
report(hashlib.sha256(rest.encode()).hexdigest() == PRE_SHA256, f"the document without section 6 is byte-identical to the document after part 0 (sha256 {PRE_SHA256[:16]}...)")
if A3.exists():
    report(rest.endswith(A3.read_text()), "the document (without section 6) ends with the text of amendment A3, verbatim")
else:
    print("note the coordination file of A3 is not at", A3, "(verbatim end not re-checked)")
report(doc.index("## 5. The held-out scoring (run once, after the freeze)") < a < doc.index(END), "section 6 sits after section 5 and before '## Amendments' (once)")
print(f"section 6: {len(sec.splitlines())} lines")
# ---- 2. table blocks
src = {}
for n in ("a_tables.md", "b_tables.md", "c_tables.md"):
    L = (K6 / n).read_text().split("\n")
    idx = [i for i, l in enumerate(L) if l.startswith("## ")]
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(L)
        blk = L[i:j]
        while blk and blk[-1] == "":
            blk.pop()
        src[blk[0][3:]] = blk
SL = sec.split("\n")
starts = [i for i, l in enumerate(SL) if l.startswith("#### Table")]
n_ok, n_bad, rows_in_blocks = 0, 0, 0
for i in starts:
    j = next((k for k in range(i + 1, len(SL)) if SL[k].startswith("#")), len(SL))
    blk = SL[i:j]
    while blk and blk[-1] == "":
        blk.pop()
    title = blk[0][5:]
    ref = src.get(title)
    if ref is not None and ref[1:] == blk[1:]:
        n_ok += 1
        rows_in_blocks += sum(1 for l in blk if l.startswith("|"))
    else:
        n_bad += 1
        print("  block differs or is unknown:", title[:100])
rows_sec = sum(1 for l in SL if l.startswith("|"))
report(n_bad == 0 and n_ok == len(starts) and rows_sec == rows_in_blocks,
       f"{n_ok} table blocks equal their blocks of the tables files line for line; the section has {rows_sec} table rows, all inside these blocks")
# ---- 3. numbers
tokens = set()
for p in CORPUS:
    tokens |= set(NUM.findall(p.read_text()))
rest_tokens = set(NUM.findall(rest))
absn = {t.lstrip("-") for t in tokens}
prose = "\n".join(l for l in SL if not l.startswith("#") and not l.startswith("|"))
# the lines of the copied blocks that are not table rows or headings (the descriptions under a table title) are verbatim copies and are covered by 2.
blk_lines = set()
for i in starts:
    j = next((k for k in range(i + 1, len(SL)) if SL[k].startswith("#")), len(SL))
    blk_lines |= set(SL[i:j])
prose = "\n".join(l for l in prose.split("\n") if l not in blk_lines)
prose = re.sub(r"```.*?```", " ", prose, flags=re.S)
prose = re.sub(r"`[^`]*`", " ", prose)
prose = re.sub(r"\d{4}-\d{2}-\d{2}", " ", prose)
prose = re.sub(r"\d{2}:\d{2}:\d{2}", " ", prose)
prose = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", prose)
prose = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", prose)
prose = re.sub(r"\bTables?\s+[A-C]\d(?:\.\d)?(?:\s*(?:,|and)\s*[A-C]\d(?:\.\d)?)*", " ", prose)
prose = re.sub(r"\b(?:P|M|X)\d\b", " ", prose)
prose = re.sub(r"\b(?:E|G|C|R|S|K|H|A|B)\d\b", " ", prose)
toks = NUM.findall(prose)
missing = sorted({t for t in toks if (t not in tokens if t.startswith("-") else t not in absn)})
only_rest = [t for t in missing if t.lstrip("-") in {x.lstrip("-") for x in rest_tokens}]
really = [t for t in missing if t not in only_rest]
report(not really, f"numbers in the prose of section 6: {len(toks)} tokens, {len(set(toks))} distinct; not in the corpus files: {len(missing)} ({len(only_rest)} of them stand in the earlier text of the document)")
for t in really:
    pos = prose.find(t)
    print("  MISSING", t, "|", prose[max(0, pos - 80):pos + 40].replace("\n", " "))
if only_rest:
    print("  standing only in earlier text of the document (cited, not failed):", ", ".join(only_rest))
# ---- 4. generated claims
claims = [c for c in (K6 / "section6_claims.txt").read_text().split("\n") if c]
miss_c = [c for c in claims if c not in sec]
report(not miss_c, f"{len(claims)} generated number strings of section6_claims.txt all occur in the section" + ("" if not miss_c else f"; missing: {miss_c[:5]}"))


def f1(x):
    s = f"{float(x):.1f}"
    return "0.0" if s == "-0.0" else s


def ci(r, k="median_ape"):
    return f"{f1(r[k])} [{f1(r[k + '_lo'])}, {f1(r[k + '_hi'])}]"


A_ = rd(K6 / "a_cells.csv")
h1c = rd(HELD / "h1_cells.csv")
h4 = rd(HELD / "h4_coverage.csv")
C = rd(K6 / "c_cells.csv")
CP = rd(K6 / "c_paired.csv")
BP = rd(K6 / "b_paired.csv")
G = json.loads((K6 / "gates.json").read_text())


def pick(rows, **kw):
    r = [x for x in rows if all(x[k] == v for k, v in kw.items())]
    assert len(r) == 1, kw
    return r[0]


def wtxt(rows):
    c = {w: sum(1 for r in rows if r["word"] == w) for w in WORDS}
    parts = [f"{c[w]} {w}" for w in WORDS if c[w]]
    return (", ".join(parts[:-1]) + " and " + parts[-1]) if len(parts) > 1 else parts[0]


exp = []
p1 = pick(h1c, group="G1+G2", line="primary", kind="all", measure="mass")                # P1 of section 5, from the scoring's own file
exp.append(f"on the declared primary line {ci(p1)} ({p1['n']} objects in {p1['n_fam']} families), which is endpoint P1 of section 5")
for pop, label in (("all_weighed", "on all weighed objects"), ("no_cat_density", "with only the cat_density objects left out")):
    r = pick(A_, part="H1", population=pop, group="G1+G2", kind="all", masks="", sensor="")
    exp.append(f"{label} {ci(r)} ({int(float(r['n']))} objects in {int(float(r['n_fam']))} families)")
cov = pick(h4, group="G1+G2", line="primary", basis="true volume", quantity="mass")
exp.append(f"the declared primary line {float(cov['share']) * 100:.1f} % [{float(cov['ci_lo']) * 100:.1f}, {float(cov['ci_hi']) * 100:.1f}] ({cov['n_covered']} of {cov['n']}) (endpoint P3)")
cva = pick(h4, group="G1+G2", line="with_suspect", basis="true volume", quantity="mass")
exp.append(f"all weighed objects {float(cva['share']) * 100:.1f} % [{float(cva['ci_lo']) * 100:.1f}, {float(cva['ci_hi']) * 100:.1f}] ({cva['n_covered']} of {cva['n']})")
cn = G["c"]["counts"]
for arm in CHAIN_ARMS:
    exp.append(f"{arm} {cn[arm]['exact']} of {cn[arm]['found']} ({cn[arm]['exact'] / cn[arm]['found'] * 100:.1f} %)")
    exp.append(f"{arm} {cn[arm]['price']} ({cn[arm]['price'] / cn[arm]['found'] * 100:.1f} %)")
for line, label in (("all_weighed", "all weighed objects"), ("primary", "declared primary")):
    rows = [pick(CP, group="W46", line=line, arm=a, subset="all", pair=p) for a in CHAIN_ARMS for p in ("P1", "P2")]
    exp.append(wtxt(rows))
for sub in ("not_exact", "price_wrong"):
    for q in ("X1", "X2"):
        rows = [pick(CP, group="W46", line=l, arm=a, subset=sub, pair=q) for l in ("all_weighed", "primary") for a in CHAIN_ARMS]
        exp.append(wtxt(rows))
for sensor in ("ip", "v3b"):
    for pair in ("M1", "M2"):
        r = pick(BP, line="primary", masks="gt", sensor=sensor, pair=pair)
        exp.append(f"{f1(r['diff_of_medians'])} [{f1(r['diff_of_medians_lo'])}, {f1(r['diff_of_medians_hi'])}]")
miss_e = [e for e in exp if e not in sec]
report(not miss_e, f"{len(exp)} sentence fragments recomputed here from the csv files all occur in the section as written" + ("" if not miss_e else f"; missing: {miss_e[:4]}"))
# ---- 5. 'after the look'
heads = [l for l in SL if l.startswith("#### Table")]
report(all("after the look" in h for h in heads), f"all {len(heads)} table titles carry the words 'after the look'")
subs = [i for i, l in enumerate(SL) if l.startswith("### ")]
first_ok = []
for i in subs:
    para = []
    for l in SL[i + 1:]:
        if l.strip() == "" and para:
            break
        if l.strip() != "":
            para.append(l)
    first_ok.append("after the look" in " ".join(para))
sec_first = " ".join(l for l in SL[2:] if l.strip())[:1800]
report(all(first_ok) and "after the look" in sec_first.lower(), f"the section and its {len(subs)} subsections open with the words 'after the look' ({sum(first_ok)} of {len(subs)})")
n_look = len(re.findall(r"after the look", sec))
print(f"the words 'after the look' occur {n_look} times in the section")
# ---- 6. gates, files, scans
report(G.get("all_parts_pass") is True, "gates.json: all parts pass (a, b, c, inputs, frozen files unchanged)")
ind = (K6 / "indep_check.txt").read_text()
tam = (K6 / "indep_tamper_test.txt").read_text()
m1, m2 = re.search(r"(\d+) checks, (\d+) mismatches", ind), re.search(r"(\d+) checks, (\d+) mismatches", tam)
report(m1 and m1.group(2) == "0" and m2 and int(m2.group(2)) > 0, f"independent check: {m1.group(1)} checks, {m1.group(2)} mismatches; the tampered copy gives {m2.group(2)} mismatches")
sums = [l.split() for l in (K6 / "SHA256SUMS.txt").read_text().splitlines() if l.strip()]
bad = [n for h, n in sums if hashlib.sha256((K6 / n).read_bytes()).hexdigest() != h]
report(not bad, f"SHA256SUMS.txt matches {len(sums)} files of the result folder" + ("" if not bad else f"; differ: {bad}"))
ids = json.loads((WT / "results/par_kcal/frozen/heldout_ids.json").read_text())
allowed = {e["id"] for g in ("G1", "G2") for e in ids[g]}
flag_ids = {r["id"] for r in rd(K6 / "a_flags.csv")}
report(flag_ids == allowed and len(flag_ids) == 46, f"the {len(flag_ids)} ids of a_flags.csv are exactly the ids of G1 and G2")
ci_rows = rd(K6 / "c_items.csv")
g2_ok = {r["object"] for r in ci_rows if r["group"] == "G2"} <= {e["id"] for e in ids["G2"]}
ol_bad = [r for r in ci_rows if r["group"] not in ("DEV27", "G2") and (r["mass_true"] != "" or r["kcal_true"] != "")]
report(g2_ok and not ol_bad and {r["group"] for r in ci_rows} == {"DEV27", "G2", "OL"}, f"c_items.csv: G2 objects are G2 ids; {len(ol_bad)} rows of an object outside the two allowed sets carry a truth column")
scan = re.compile(r"\bs99(?:6\d{3}|7[0-9]{3})\b")
hit = [n for n in ("a_cells.csv", "a_flags.csv", "a_tables.md", "b_items.csv", "b_cells.csv", "b_paired.csv", "b_tables.md", "c_items.csv", "c_cells.csv", "c_paired.csv", "c_tables.md", "gates.json")
       if scan.search((K6 / n).read_text())]
report(not scan.search(sec) and not hit, f"no scene id of the sealed range s996000 to s997999 in section 6 or in the new result files ({hit})")
print("RESULT", "OK" if fails == 0 else f"{fails} FAILURE(S)")
sys.exit(1 if fails else 0)
