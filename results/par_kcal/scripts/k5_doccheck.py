#!/usr/bin/env python3
"""Document check for section 5 of docs/KCAL_STAGE.md (standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k5_doccheck.py > results/par_kcal/k5/doccheck.txt

1. Everything of the document outside section 5 (sections 0 to 4 and the amendments) is byte-identical to the document of the freeze commit
   56eeedee718c75472399f06c924d99bd8ba6fe8d (sha256 of the text with section 5 cut out, against the sha256 of `git show <freeze>:docs/KCAL_STAGE.md`);
   section 5 sits once, between section 4 and '## Amendments'.
2. Table rows: the rows of section 5, in order, are exactly the table rows of results/par_kcal/heldout/tables.md followed by the rows of
   results/par_kcal/k5/h2_per_object.md; no row is edited, added or dropped.
3. Numbers: every number of the prose of section 5 stands as a number token in one of the files named in CORPUS (the runner's tables.md, endpoints.json,
   h2_summary.json, run.json, the K5 counts, the per-object H2 table, the input check, the rerun comparison, the event log, and the earlier stage files K1 and K3 that
   the text cites).  A number written with a minus sign must stand with the minus sign; one written without may stand with either sign.  Not scanned: headings,
   fenced and inline code (commands, paths, hashes), dates and clock times.
4. Claims generated from the files must occur in the text as written: the three primary endpoints, the coverage lines, the H2 counts, the word counts of the
   paired lines, the independent-check verdict, the input hashes, the object counts per group.
5. The sha256 list results/par_kcal/heldout/SHA256SUMS.txt equals the sha256 of the files; every file except run.json is byte-identical in the rerun comparison.
6. Scans: none of the sealed scene range s996000 to s997999 occurs in section 5 or in the new result files.  (The TEST category names are the scored held-out
   categories of this section: the guard of the earlier stages' text scan is lifted by the freeze and does not apply here.)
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
HELD = WT / "results/par_kcal/heldout"
K5 = WT / "results/par_kcal/k5"
FREEZE_COMMIT = "56eeedee718c75472399f06c924d99bd8ba6fe8d"
PRE_SHA256 = "a926954a815892ceffc584e8bd6e1e7a2c00ba8913fcf8d4a6724a3f6aa2e101"     # sha256 of docs/KCAL_STAGE.md at the freeze commit (git show, exported to scratch)
START = "## 5. The held-out scoring (run once, after the freeze)"
END = "## Amendments\n"
CORPUS = [HELD / n for n in ("tables.md", "endpoints.json", "h2_summary.json", "run.json")]
CORPUS += [K5 / n for n in ("counts.txt", "h2_per_object.md", "inputs_check.txt", "rerun_compare.txt", "event_log.txt")]
CORPUS += [WT / "results/par_kcal/k1/tables.md", WT / "results/par_kcal/k3/tables.md", WT / "results/par_kcal/k3/ranges_tables.md"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
WORDS = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")

doc = DOC.read_text()
fails = 0


def report(ok, msg):
    global fails
    print(("ok   " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


# ---- 1. byte identity of the rest
assert doc.count(START) == 1 and doc.count(END) == 1, "section 5 or '## Amendments' not found exactly once"
a = doc.index(START)
b = doc.index(END, a)
sec = doc[a:b]
rest = doc[:a] + doc[b:]
report(hashlib.sha256(rest.encode()).hexdigest() == PRE_SHA256,
       f"the document without section 5 is byte-identical to the document of the freeze commit (sha256 {PRE_SHA256[:16]}...)")
report(doc.index("## 4. Freeze, and the plan of the one held-out scoring") < a < doc.index(END), "section 5 sits after section 4 and before '## Amendments' (once)")
print(f"section 5: {len(sec.splitlines())} lines")

# ---- 2. table rows
tables = (HELD / "tables.md").read_text().split("\n")
h2per = [l for l in (K5 / "h2_per_object.md").read_text().split("\n") if l]
rows_sec = [l for l in sec.split("\n") if l.startswith("|")]
rows_tables = [l for l in tables if l.startswith("|")]
i0 = rows_sec.index(h2per[0])
h2_contiguous = rows_sec[i0:i0 + len(h2per)] == h2per
rows_rest = rows_sec[:i0] + rows_sec[i0 + len(h2per):]
report(h2_contiguous and rows_rest == rows_tables,
       f"the {len(rows_sec)} table rows of section 5 are the {len(rows_tables)} table rows of tables.md, in order and unchanged, and the {len(h2per)} rows of h2_per_object.md as one block")
if rows_rest != rows_tables:
    for i, (x, y) in enumerate(zip(rows_rest, rows_tables)):
        if x != y:
            print("  first difference at row", i, "|", x[:120], "|", y[:120])
            break

# ---- 3. numbers
tokens = set()
for p in CORPUS:
    tokens |= set(NUM.findall(p.read_text()))
absn = {t.lstrip("-") for t in tokens}
prose = "\n".join(l for l in sec.split("\n") if not l.startswith("#") and not l.startswith("|"))
prose = re.sub(r"```.*?```", " ", prose, flags=re.S)
prose = re.sub(r"`[^`]*`", " ", prose)
prose = re.sub(r"\d{4}-\d{2}-\d{2}", " ", prose)
prose = re.sub(r"\d{2}:\d{2}:\d{2}", " ", prose)
prose = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", prose)
prose = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", prose)
toks = NUM.findall(prose)
missing = sorted({t for t in toks if (t not in tokens if t.startswith("-") else t not in absn)})
report(not missing, f"numbers in the prose of section 5: {len(toks)} tokens, {len(set(toks))} distinct, not found in the corpus files: {len(missing)}")
for t in missing:
    pos = prose.find(t)
    print("  MISSING", t, "|", prose[max(0, pos - 80):pos + 40].replace("\n", " "))

# ---- 4. claims generated from the files
ep = json.loads((HELD / "endpoints.json").read_text())
run = json.loads((HELD / "run.json").read_text())
h2 = json.loads((HELD / "h2_summary.json").read_text())
counts = (K5 / "counts.txt").read_text().split("\n")


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def ival(c):
    return f"{c['median_ape']:.1f} [{c['median_ape_lo']:.1f}, {c['median_ape_hi']:.1f}]"


p1, p2, p3 = ep["P1"]["cell"], ep["P2"]["cells"], ep["P3"]["cell"]
claims = [f"median APE of the mass at true volume, G1 and G2 together: {ival(p1)} ({p1['n']} objects in {p1['n_fam']} families)",
          f"{ival(p2['ip'])} at ip and {ival(p2['v3b'])} at v3b ({p2['ip']['n']} objects in {p2['ip']['n_fam']} families)",
          f"{p3['share'] * 100:.1f} % [{p3['ci_lo'] * 100:.1f}, {p3['ci_hi'] * 100:.1f}] ({p3['n_covered']} of {p3['n']} objects in {p3['n_fam']} families; half-width {p3['h']:.3f})"]
cov = rd(HELD / "h4_coverage.csv")


def covtext(group, line, basis, quantity):
    r = next(r for r in cov if r["group"] == group and r["line"] == line and r["basis"] == basis and r["quantity"] == quantity)
    return f"{float(r['share']) * 100:.1f} % [{float(r['ci_lo']) * 100:.1f}, {float(r['ci_hi']) * 100:.1f}] ({r['n_covered']} of {r['n']}"


claims += [f"G1 alone has {covtext('G1', 'primary', 'true volume', 'mass')})", f"G2 alone {covtext('G2', 'primary', 'true volume', 'mass')})",
           "the coverage is " + covtext("G1+G2", "with_suspect", "true volume", "mass") + ")"]
for line, name in (("primary", "primary"),):
    for qty in ("mass", "kcal_e0", "kcal_e1"):
        r = next(r for r in cov if r["group"] == "G1+G2" and r["line"] == line and r["basis"] == "true volume" and r["quantity"] == qty)
        claims.append(f"{r['n_covered']} of {r['n']}")
claims += [covtext("G1+G2", "primary", "C1 T0 gt ip", "mass") + ") at ip", covtext("G1+G2", "primary", "C1 T0 gt v3b", "mass") + ") at v3b"]
pr = h2["lines"]["primary"]
claims += [f"{pr['n_improve_dsh']} objects improve, {pr['n_equal_dsh']} are equal and {pr['n_worse_dsh']} are worse",
           f"The median error is {pr['median_ape']['dsh']:.1f} with the shrunk row (dsh), {pr['median_ape']['d']:.1f} with the unshrunk row (d) and {pr['median_ape']['s']:.1f} with the shipped rule (S)",
           f"{pr['median_of_diffs_dsh_minus_s']:.1f} (dsh minus S) and {pr['median_of_diffs_d_minus_s']:.1f} (d minus S)"]
paired = [r for r in rd(HELD / "h3_paired.csv") if r["line"] == "primary"]
wc = {w: sum(1 for r in paired if r["word"] == w) for w in WORDS}
assert wc["BETTER"] == 0 and wc["WORSE"] == 0
claims += [f"none of the {len(paired)} primary lines", f"{wc['DISAGREE']} read DISAGREE and {wc['NO RESOLVABLE DIFFERENCE']} NO RESOLVABLE DIFFERENCE",
           f"difference of the medians is below 0 (C1 lower) in {sum(1 for r in paired if float(r['diff_of_medians']) < 0)} of the {len(paired)} lines and the median of the per-object differences in all {sum(1 for r in paired if float(r['median_of_diffs']) < 0)}"]
log = (K5 / "event_log.txt").read_text()
m = re.search(r"(\d+) checks, (\d+) mismatches", log)
claims.append(f"{m.group(1)} checks, {m.group(2)} mismatches")
for k, v in run["inputs_sha256"].items():
    if k in ("test_arm_volumes", "dev_arm_volumes"):
        claims.append(v)
claims += [run["freeze_json_sha256"], run["freeze_commit_given"]]
for g in ("G1: ", "G2: ", "G1 and G2 together: ", "G3: "):
    line = next(l for l in counts if l.startswith(g))
    claims.append("- " + line.strip())
claims.append(f"{run['counts']['rows_total']} rows together")
claims.append(f"{run['counts']['rows_total'] - run['counts']['rows_other_rung_capture_masks_sensor'] - run['counts']['rows_ignored_other_objects']} of them")
claims.append(f"{run['counts']['rows_ignored_other_objects']} rows belong to other objects")
claims.append(f"{run['counts']['rows_other_rung_capture_masks_sensor']} rows are of other rungs")
claims.append(f"in {run['seconds']} seconds")
# ---- 4b. the sentences of the reading, generated from the cell files (each number tied to its cell, not only found somewhere)
h1c, h3c, cats, h2o = rd(HELD / "h1_cells.csv"), rd(HELD / "h3_cells.csv"), rd(HELD / "h1_categories.csv"), rd(HELD / "h2_objects.csv")


def f1(v):
    return f"{float(v):.1f}"


def fm(r, k):
    return f"{f1(r[k])} [{f1(r[k + '_lo'])}, {f1(r[k + '_hi'])}]"


def fs(r, k):                                   # signed point, interval without signs added
    return f"{float(r[k]):+.1f} [{f1(r[k + '_lo'])}, {f1(r[k + '_hi'])}]"


def h1cell(group, line, kind, measure):
    r = [x for x in h1c if x["group"] == group and x["line"] == line and x["kind"] == kind and x["measure"] == measure]
    assert len(r) == 1, (group, line, kind, measure)
    return r[0]


def h3cell(group, masks, sensor, arm, qty, line="primary"):
    r = [x for x in h3c if x["group"] == group and x["line"] == line and x["masks"] == masks and x["sensor"] == sensor and x["arm"] == arm and x["quantity"] == qty]
    assert len(r) == 1, (group, masks, sensor, arm, qty)
    return r[0]


def prow(masks, sensor, q, group="G1+G2"):
    r = [x for x in paired if x["group"] == group and x["masks"] == masks and x["sensor"] == sensor and x["quantity"] == q]
    assert len(r) == 1
    return r[0]


def obj(n):
    return "1 object" if int(n) == 1 else f"{n} objects"


def join_and(xs):
    return ", ".join(xs[:-1]) + " and " + xs[-1]


a = h1cell("G1+G2", "primary", "all", "mass")
w = h1cell("G1+G2", "with_suspect", "all", "mass")
g1, g2, g3 = (h1cell(g, "primary", "all", "mass") for g in ("G1", "G2", "G3"))
ks = {k: h1cell("G1+G2", "primary", k, "mass") for k in ("single", "solid", "pieces", "pile")}
# the K1 reference line (T1 NEW FOOD, estimator S) and the K3 development lines, read from the stage tables
k1 = (WT / "results/par_kcal/k1/tables.md").read_text()
k1row = next(l for l in k1.split("\n") if l.startswith("| S | 166 | 36 |")).split("|")
k1mean, k1p90, k1sgn = (c.strip() for c in (k1row[5], k1row[6], k1row[7]))
k3 = (WT / "results/par_kcal/k3/tables.md").read_text().split("\n")


def k3first(label):
    hits = [l.split("|")[4].strip() for l in k3 if l.startswith(f"| {label} | 19 | 9 |")]
    return hits[0], hits[1]                      # the first two blocks of the file: T0 ip and T0 v3b (ground-truth masks, path blend, primary population)


s_ip, s_v3 = k3first("kcal E0, function s")
d_ip, d_v3 = k3first("kcal E0, function dsh")
c_ip, c_v3 = k3first("kcal, shipped chain (gate path)")
claims += [
    f"the same line of stage K1 has the mean {k1mean}, the 90th percentile {k1p90} and the median signed error {k1sgn}, against {fm(a, 'mean_ape')}, {fm(a, 'p90_ape')} and {fm(a, 'median_signed')} here",
    f"the median is {fm(w, 'median_ape')}, the mean {fm(w, 'mean_ape')} and the 90th percentile {fm(w, 'p90_ape')}",
    f"the function with every name priced by the shipped rule (mode s, the case of the held-out foods) {s_ip} at ip and {s_v3} at v3b; the function with measured rows (mode dsh) {d_ip} and {d_v3}; the shipped chain on its gate path {c_ip} and {c_v3}",
    f"On G1 and G2 together the median mass error is {fm(a, 'median_ape')}, the mean {fm(a, 'mean_ape')}, the 90th percentile {fm(a, 'p90_ape')}, and the median signed error {fm(a, 'median_signed')}",
    f"G1 {fm(g1, 'median_ape')} ({g1['n']} objects in {g1['n_fam']} families) and G2 {fm(g2, 'median_ape')} ({g2['n']} objects in {g2['n_fam']} families)",
    f"The extra group G3 ({g3['n']} primary objects in {g3['n_fam']} families, not assessed) has {fm(g3, 'median_ape')} with a median signed error of {fm(g3, 'median_signed')}",
    f"single {fm(ks['single'], 'median_ape')} ({ks['single']['n']} objects, {ks['single']['n_fam']} families), solid {fm(ks['solid'], 'median_ape')} ({ks['solid']['n']} objects, {ks['solid']['n_fam']} families, not assessed), "
    f"pieces {fm(ks['pieces'], 'median_ape')} ({ks['pieces']['n']} objects, {ks['pieces']['n_fam']} families, not assessed), and one pile, {f1(ks['pile']['median_ape'])}",
    f"median {fm(w, 'median_ape')}, mean {fm(w, 'mean_ape')}, 90th percentile {fm(w, 'p90_ape')}, median signed error {fm(w, 'median_signed')}",
]
# kcal per 100 g and kcal at the true volume
e0, e1 = h1cell("G1+G2", "primary", "all", "kcal100_e0"), h1cell("G1+G2", "primary", "all", "kcal100_e1")
t0, t1 = h1cell("G1+G2", "primary", "all", "kcal_e0"), h1cell("G1+G2", "primary", "all", "kcal_e1")
claims += [
    f"median {fm(e0, 'median_ape')}, mean {fm(e0, 'mean_ape')}, 90th percentile {fm(e0, 'p90_ape')}; with the FNDDS-only lookup E1: {fm(e1, 'median_ape')}, {fm(e1, 'mean_ape')}, {fm(e1, 'p90_ape')}",
    f"median {fm(t0, 'median_ape')}, mean {fm(t0, 'mean_ape')}, 90th percentile {fm(t0, 'p90_ape')}; with E1: {fm(t1, 'median_ape')}, {fm(t1, 'mean_ape')}, {fm(t1, 'p90_ape')}",
    f"the medians are {fm(h3cell('G1+G2', 'gt', 'ip', 'C1', 'kcal_e0'), 'median_ape')} (E0) against {fm(h3cell('G1+G2', 'gt', 'ip', 'C1', 'kcal_e1'), 'median_ape')} (E1) at ip, "
    f"and {fm(h3cell('G1+G2', 'gt', 'v3b', 'C1', 'kcal_e0'), 'median_ape')} against {fm(h3cell('G1+G2', 'gt', 'v3b', 'C1', 'kcal_e1'), 'median_ape')} at v3b",
]
# categories
cat = {(r["group"], r["category"]): r for r in cats}


def cb(g, c):
    return float(cat[(g, c)]["mass_bias_pct"])


def cn(g, c):
    return cat[(g, c)]["n"]


over = [("G2", "Chicken_breast"), ("G1", "Bagel"), ("G2", "Peach")]
under = [("G2", "Green_Bean"), ("G2", "Asparagus"), ("G1", "Shrimp")]
below = [("G2", "Edamame"), ("G1", "Chicken_wings"), ("G2", "Pork_Chop")]
claims += [
    "three largest over-estimates of the density are " + join_and([f"{c} {cb(g, c):+.1f} % ({obj(cn(g, c))}, {g})" for g, c in over]),
    "the three largest under-estimates are " + join_and([f"{c} {cb(g, c):+.1f} % ({obj(cn(g, c))}, {g})" for g, c in under]),
    "below them come " + join_and([f"{c} {cb(g, c):+.1f} % ({obj(cn(g, c))})" for g, c in below]),
    f"The {cn('G3', 'Bagel')} bagels of G3 give {cb('G3', 'Bagel'):+.1f} %",
    "The whole items (kind single) stay close to the truth: " + ", ".join(
        (f"{c} {cb(g, c):+.1f} % (median APE {f1(cat[(g, c)]['mass_median_ape'])})" if i == 0 else f"{c} {cb(g, c):+.1f} % ({f1(cat[(g, c)]['mass_median_ape'])})")
        for i, (g, c) in enumerate([("G1", "Avocado"), ("G1", "Baked_Potato"), ("G1", "Egg"), ("G2", "Peach"), ("G1", "Tomato")])),
]
sB, sT = float(cat[("G2", "Chicken_breast")]["d_s_gmean"]), float(cat[("G2", "Chicken_thighs")]["d_s_gmean"])
assert sB == sT
claims.append(f"one density for breast and thighs ({sB:.3f}): it misses the breast (true {float(cat[('G2', 'Chicken_breast')]['d_true_gmean']):.3f}) and not the thighs (true {float(cat[('G2', 'Chicken_thighs')]['d_true_gmean']):.3f})")
kb = lambda g, c, k: float(cat[(g, c)][k])
claims += [
    "The energy density misses the sheet in a few categories (E0): " + ", ".join(
        f"{c} {kb(g, c, 'kcal100_e0_bias_pct'):+.1f} %" for g, c in [("G2", "Asparagus"), ("G1", "Shrimp"), ("G2", "Green_Bean"), ("G2", "Chicken_breast"), ("G2", "Chicken_thighs"), ("G1", "Tomato"), ("G1", "Egg")]),
    f"Egg and Tomato (E0 off by {kb('G1', 'Egg', 'kcal100_e0_bias_pct'):+.1f} and {kb('G1', 'Tomato', 'kcal100_e0_bias_pct'):+.1f} % where E1 is exact) and Chicken_breast (E0 {kb('G2', 'Chicken_breast', 'kcal100_e0_bias_pct'):+.1f}, E1 {kb('G2', 'Chicken_breast', 'kcal100_e1_bias_pct'):+.1f})",
    f"Asparagus ({cb('G2', 'Asparagus'):.1f} and {kb('G2', 'Asparagus', 'kcal100_e0_bias_pct'):.1f} %) and Shrimp ({cb('G1', 'Shrimp'):.1f} and {kb('G1', 'Shrimp', 'kcal100_e0_bias_pct'):.1f} %) and partly cancel for Green_Bean ({cb('G2', 'Green_Bean'):.1f} and {kb('G2', 'Green_Bean', 'kcal100_e0_bias_pct'):+.1f} %)",
]
assert kb("G1", "Egg", "kcal100_e1_bias_pct") == 0 and kb("G1", "Tomato", "kcal100_e1_bias_pct") == 0           # "where E1 is exact"
# H3: the owner's arm against the shipped gate
V = {(s, ar): h3cell("G1+G2", "gt", s, ar, "volume") for s in ("ip", "v3b") for ar in ("C1", "R0")}
M = {(s, ar): h3cell("G1+G2", "gt", s, ar, "mass") for s in ("ip", "v3b") for ar in ("C1", "R0")}
K = {(s, ar): h3cell("G1+G2", "gt", s, ar, "kcal_e0") for s in ("ip", "v3b") for ar in ("C1", "R0")}
pa, pb = prow("gt", "ip", "mass"), prow("sam", "ip", "mass")
pv, pk = prow("gt", "v3b", "mass"), prow("gt", "v3b", "kcal_e0")
claims += [
    f"Arm C1 has a median volume error of {fm(V['ip', 'C1'], 'median_ape')} at ip and {fm(V['v3b', 'C1'], 'median_ape')} at v3b, with median signed errors of {fm(V['ip', 'C1'], 'median_signed')} and {fm(V['v3b', 'C1'], 'median_signed')}",
    f"(R0) has {fm(V['ip', 'R0'], 'median_ape')} and {fm(V['v3b', 'R0'], 'median_ape')}, with median signed errors of {fm(V['ip', 'R0'], 'median_signed')} and {fm(V['v3b', 'R0'], 'median_signed')}",
    f"the mass has a median error of {fm(M['ip', 'C1'], 'median_ape')} (ip) and {fm(M['v3b', 'C1'], 'median_ape')} (v3b) with C1, and {fm(M['ip', 'R0'], 'median_ape')} and {fm(M['v3b', 'R0'], 'median_ape')} with R0",
    f"kcal E0 has {fm(K['ip', 'C1'], 'median_ape')} and {fm(K['v3b', 'C1'], 'median_ape')} with C1, and {fm(K['ip', 'R0'], 'median_ape')} and {fm(K['v3b', 'R0'], 'median_ape')} with R0",
    f"with ground-truth masks {fs(pa, 'diff_of_medians')} against {fs(pa, 'median_of_diffs')} (median error {f1(pa['median_ape_A'])} with C1, {f1(pa['median_ape_B'])} with R0), "
    f"with SAM masks {fs(pb, 'diff_of_medians')} against {fs(pb, 'median_of_diffs')} ({f1(pb['median_ape_A'])} and {f1(pb['median_ape_B'])})",
    f"the differences of the medians are {fs(pv, 'diff_of_medians')} for the mass and {fs(pk, 'diff_of_medians')} for kcal E0 with ground-truth masks",
    f"At the true volume the mass error is {fm(a, 'median_ape')}",
]
# H2, per object
ho = {r["id"]: r for r in h2o}
bag = ho["metafood3d_Bagel_bagel_5"]
tom = [ho[f"metafood3d_Tomato_new_tomato_{i}"] for i in (1, 2, 3)]
pot = [ho[f"metafood3d_Baked_Potato_potato_{i}"] for i in (1, 4, 6)]
rows2 = {r["key"]: r for r in h2["rows"]}
claims += [
    f"the bagel improves (APE {f1(bag['ape_s'])} with S, {f1(bag['ape_dsh'])} with dsh)",
    f"the three tomatoes improve (S {f1(tom[0]['ape_s'])}, {f1(tom[1]['ape_s'])} and {f1(tom[2]['ape_s'])}, dsh {f1(tom[0]['ape_dsh'])}, {f1(tom[1]['ape_dsh'])} and {f1(tom[2]['ape_dsh'])})",
    f"of the three baked potatoes one improves ({f1(pot[0]['ape_s'])} to {f1(pot[0]['ape_dsh'])}) and two get worse ({f1(pot[1]['ape_s'])} to {f1(pot[1]['ape_dsh'])} and {f1(pot[2]['ape_s'])} to {f1(pot[2]['ape_dsh'])})",
    f"(density {rows2['baked potato']['d_row']:.4f}, shrunk {rows2['baked potato']['d_shrunk']:.4f}) lies below S ({rows2['baked potato']['d_s']:.4f}), and the G1 potatoes' own geometric-mean density is {float(cat[('G1', 'Baked_Potato')]['d_true_gmean']):.3f}",
]
assert [pot[0]["improves_dsh"], pot[1]["improves_dsh"], pot[2]["improves_dsh"], bag["improves_dsh"]] == ["1", "0", "0", "1"] and all(t["improves_dsh"] == "1" for t in tom)
# H4
cv = {(r["group"], r["line"], r["basis"], r["quantity"]): r for r in cov}


def cvs(g, line, basis, q, interval=True):
    r = cv[(g, line, basis, q)]
    s = f"{float(r['share']) * 100:.1f} %"
    return (s + f" [{float(r['ci_lo']) * 100:.1f}, {float(r['ci_hi']) * 100:.1f}]" if interval else s) + f" ({r['n_covered']} of {r['n']})"


def cvn(g, line, basis, q):
    r = cv[(g, line, basis, q)]
    return f"{r['n_covered']} of {r['n']}"


tv = "true volume"
claims += [
    f"the kcal ranges covered {cvn('G1+G2', 'primary', tv, 'kcal_e0')} ({cvs('G1+G2', 'primary', tv, 'kcal_e0').split(' (')[0]} for E0, half-width {float(cv[('G1+G2', 'primary', tv, 'kcal_e0')]['h']):.3f}, and the same for E1, half-width {float(cv[('G1+G2', 'primary', tv, 'kcal_e1')]['h']):.3f})",
    f"the mass range covers {cvn('G1+G2', 'with_suspect', tv, 'mass')}, {cvs('G1+G2', 'with_suspect', tv, 'mass').split(' (')[0]}, and kcal E0 {cvn('G1+G2', 'with_suspect', tv, 'kcal_e0')}, {cvs('G1+G2', 'with_suspect', tv, 'kcal_e0').split(' (')[0]}",
    f"convolved half-widths {float(cv[('G1+G2', 'primary', 'C1 T0 gt ip', 'mass')]['h']):.3f} at ip and {float(cv[('G1+G2', 'primary', 'C1 T0 gt v3b', 'mass')]['h']):.3f} at v3b for the mass",
    f"G1 and G2 together have {cvs('G1+G2', 'primary', 'C1 T0 gt ip', 'mass')} at ip and {cvs('G1+G2', 'primary', 'C1 T0 gt v3b', 'mass')} at v3b for the mass, and {cvs('G1+G2', 'primary', 'C1 T0 gt ip', 'kcal_e0')} and {cvs('G1+G2', 'primary', 'C1 T0 gt v3b', 'kcal_e0')} for kcal E0",
    f"G1 has {cvs('G1', 'primary', 'C1 T0 gt ip', 'mass', False)} at ip and {cvs('G1', 'primary', 'C1 T0 gt v3b', 'mass', False)} at v3b for the mass, G2 has {cvs('G2', 'primary', 'C1 T0 gt ip', 'mass')} and {cvs('G2', 'primary', 'C1 T0 gt v3b', 'mass')}",
]
assert float(cv[("G1+G2", "primary", tv, "kcal_e0")]["share"]) == float(cv[("G1+G2", "primary", tv, "kcal_e1")]["share"]) and cv[("G1+G2", "primary", tv, "kcal_e0")]["n_covered"] == cv[("G1+G2", "primary", tv, "kcal_e1")]["n_covered"]
# "every interval of the two groups together contains the nominal 80 %" (all G1+G2 lines of h4_coverage.csv, primary and with suspect)
g12 = [r for r in cov if r["group"] == "G1+G2"]
all_contain = all(float(r["ci_lo"]) <= 0.8 <= float(r["ci_hi"]) for r in g12)
report(all_contain, f"every one of the {len(g12)} intervals of G1+G2 in h4_coverage.csv contains 80 %")
# the per-category table: 1 to 3 primary objects per category in G1 and G2
nn = sorted({int(r["n"]) for r in cats if r["group"] in ("G1", "G2") and int(r["n"]) > 0})
report(nn == [1, 2, 3], f"primary objects per category in G1 and G2: {nn}")
# the DEV coverage reference of stage K3
k3r = (WT / "results/par_kcal/k3/ranges_tables.md").read_text().split("\n")
k3cov = next(l for l in k3r if l.startswith("| mass | shipped rule | 80 % | 166 | 36 |")).split("|")[-2].strip()
claims.append(f"{k3cov}.")
bad = [c for c in claims if c not in sec]
report(not bad, f"claims generated from the files: {len(claims)} strings, not found in section 5 as written: {len(bad)}")
for c in bad:
    print("  CLAIM", c[:200])

# ---- 5. the sha256 list and the rerun
sums = {}
for l in (HELD / "SHA256SUMS.txt").read_text().split("\n"):
    if l.strip():
        h, n = l.split()
        sums[n] = h
disk = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in HELD.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt"}
report(sums == disk, f"SHA256SUMS.txt lists {len(sums)} files and equals the sha256 of the {len(disk)} files of results/par_kcal/heldout/")
cmp_txt = (K5 / "rerun_compare.txt").read_text()
report("RESULT: all files except run.json are byte-identical" in cmp_txt, "rerun_compare.txt: all files except run.json byte-identical in the second run")
same_sums = all(f"{n}: byte-identical, sha256 {h}" in cmp_txt for n, h in disk.items() if n != "run.json")
report(same_sums, "the sha256 of every file but run.json in rerun_compare.txt equals the sha256 on disk")

# ---- 6. scans
sealed = re.compile(r"s99[67]\d{3}")
new_files = [p for d in (HELD, K5) for p in sorted(d.iterdir()) if p.is_file() and p.name != "doccheck.txt"]       # doccheck.txt prints the range it scans for
hits = sum(len(sealed.findall(p.read_text(errors="replace"))) for p in new_files) + len(sealed.findall(sec))
report(hits == 0, f"scan for scene ids of the sealed range s996000 to s997999 in section 5 and {len(new_files)} new result files: {hits} occurrences")
print("RESULT:", "OK" if fails == 0 else f"{fails} problem(s)")
sys.exit(0 if fails == 0 else 1)
