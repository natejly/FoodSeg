#!/usr/bin/env python3
"""Document check for section 7 of docs/KCAL_STAGE.md (stage K7a; standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_doccheck_a.py > results/par_kcal/k7/doccheck_a.txt
(the checks of stages K5 and K6 are pinned to their own commits and are not changed)

1. Everything of the document outside section 7 is byte-identical to the document at commit 6915c694 plus amendment A4: the text without section 7 ends with the coordination file of A4
   byte for byte (when that file exists) and the text before it has the sha256 of the document at commit 6915c694; section 7 sits once, after section 6 and before '## Amendments'.
2. Table blocks: every block of the section that starts with '#### Table' equals, line for line, the block of the same title of tables_a.md (title lowered by two levels); every block of
   tables_a.md is in the section; the section holds no table row outside these blocks.
3. Numbers: every number of the prose stands as a number token in the corpus (tables_a.md, gates_a.json, a_selection.json, halfwidths.json, indep_a.txt, indep_a_tamper.txt, pytest_a.txt).  A
   number written with a minus sign must stand with the minus sign.  Not scanned: headings, copied blocks, fenced and inline code, dates, section and amendment references.
4. Recomputed fragments: sentence fragments are rebuilt from the csv and json files by independent code and found in the section as written.
5. Wording: every table title carries 'version 2, after the look'; the section opens with 'developed after the look'; the word 'held-out' occurs only inside the phrases that are listed here.
6. Gates and files: gates_a.json says all gates pass (GA1 to GA4, the extras); the independent check printed 0 mismatches and the tamper test found some; the code hashes of gates_a.json equal
   the files; the object file holds exactly the ids of the allow-list; no scene id of the sealed range stands in the section.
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
K7 = WT / "results/par_kcal/k7"
CAND = WT / "results/par_kcal/v2_candidate"
FROZEN = WT / "results/par_kcal/frozen"
A4 = Path("/home/nate/data/foodseg_par/coord/kcal_A4.md")
PRE_SHA256 = "e408e0020b9236b070f39fd353b06c7972decb5563eb26958c7cf7905ed98962"          # docs/KCAL_STAGE.md at commit 6915c694 (before amendment A4)
START = "## 7. Version 2, developed after the look: density and ranges on the larger universe (stage K7a)"
END = "## Amendments\n"
CORPUS = [K7 / n for n in ("tables_a.md", "gates_a.json", "a_selection.json", "indep_a.txt", "indep_a_tamper.txt", "pytest_a.txt")] + [CAND / "halfwidths.json"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
HELD_OUT_OK = ("other held-out", "held-out pool meshes", "not a held-out figure", "held-out figure of version 1", "No held-out check", "no held-out check")
fails = 0


def report(ok, msg):
    global fails
    print(("ok   " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


doc = DOC.read_text()
assert doc.count(START) == 1 and doc.count(END) == 1, "section 7 or '## Amendments' not found exactly once"
a = doc.index(START)
b = doc.index(END, a)
sec = doc[a:b]
rest = doc[:a] + doc[b:]
SL = sec.split("\n")
# ---- 1. byte identity
if A4.exists():
    a4 = A4.read_text()
    report(rest.endswith(a4), "the document without section 7 ends with the text of amendment A4, byte for byte")
    report(hashlib.sha256(rest[:-len(a4)].encode()).hexdigest() == PRE_SHA256, f"the text before A4 is byte-identical to the document at commit 6915c694 (sha256 {PRE_SHA256[:16]}...)")
else:
    print("note the coordination file of A4 is not at", A4, "(verbatim end not re-checked)")
report(doc.index("## 6. After the look") < a < doc.index(END), "section 7 sits after section 6 and before '## Amendments' (once)")
print(f"section 7: {len(SL)} lines")
# ---- 2. table blocks
src = {}
L = (K7 / "tables_a.md").read_text().split("\n")
idx = [i for i, l in enumerate(L) if l.startswith("## ")]
for k, i in enumerate(idx):
    j = idx[k + 1] if k + 1 < len(idx) else len(L)
    blk = L[i:j]
    while blk and blk[-1] == "":
        blk.pop()
    src[blk[0][3:]] = blk
starts = [i for i, l in enumerate(SL) if l.startswith("#### Table")]
n_ok, n_bad, rows_in_blocks, seen_titles = 0, 0, 0, set()
blk_lines = set()
for i in starts:
    j = next((k for k in range(i + 1, len(SL)) if SL[k].startswith("#")), len(SL))
    blk = SL[i:j]
    while blk and blk[-1] == "":
        blk.pop()
    title = blk[0][5:]
    ref = src.get(title)
    blk_lines |= set(blk)
    if ref is not None and ref[1:] == blk[1:]:
        n_ok += 1
        seen_titles.add(title)
        rows_in_blocks += sum(1 for l in blk if l.startswith("|"))
    else:
        n_bad += 1
        print("  block differs or is unknown:", title[:100])
rows_sec = sum(1 for l in SL if l.startswith("|"))
report(n_bad == 0 and n_ok == len(starts) and rows_sec == rows_in_blocks and seen_titles == set(src),
       f"{n_ok} table blocks equal their blocks of tables_a.md line for line (all {len(src)} blocks of the file are in the section); the section has {rows_sec} table rows, all inside these blocks")
# ---- 3. numbers
tokens = set()
for p in CORPUS:
    tokens |= set(NUM.findall(p.read_text()))
absn = {t.lstrip("-") for t in tokens}
prose = "\n".join(l for l in SL if not l.startswith("#") and not l.startswith("|") and l not in blk_lines)
prose = re.sub(r"```.*?```", " ", prose, flags=re.S)
prose = re.sub(r"`[^`]*`", " ", prose)
prose = re.sub(r"\d{4}-\d{2}-\d{2}", " ", prose)
prose = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", prose)
prose = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", prose)
prose = re.sub(r"\bTables?\s+[A-C]\d(?:\.\d)?(?:\s*(?:,|and)\s*[A-C]\d(?:\.\d)?)*", " ", prose)
prose = re.sub(r"\b(?:E|G|C|R|S|K|H|A|B)\d\b", " ", prose)
toks = NUM.findall(prose)
missing = sorted({t for t in toks if (t not in tokens if t.startswith("-") else t not in absn)})
report(not missing, f"numbers in the prose of section 7: {len(toks)} tokens, {len(set(toks))} distinct; not in the corpus files: {len(missing)}")
for t in missing:
    pos = prose.find(t)
    print("  MISSING", t, "|", prose[max(0, pos - 80):pos + 40].replace("\n", " "))
# ---- 4. recomputed fragments
cells, pairs, cov, cmpr = rd(K7 / "a_cells.csv"), rd(K7 / "a_paired.csv"), rd(K7 / "a_coverage.csv"), rd(K7 / "a_rows_compare.csv")
objs = rd(K7 / "a_objects.csv")
selj = json.loads((K7 / "a_selection.json").read_text())
hw2, hw1 = json.loads((CAND / "halfwidths.json").read_text()), json.loads((FROZEN / "halfwidths.json").read_text())
G = json.loads((K7 / "gates_a.json").read_text())
tab = json.loads((CAND / "table.json").read_text())


def f1(x):
    s = f"{float(x):.1f}"
    return "0.0" if s == "-0.0" else s


def ci(c, k="median_ape"):
    return f"{f1(c[k])} [{f1(c[k + '_lo'])}, {f1(c[k + '_hi'])}]"


def pick(rows, **kw):
    r = [x for x in rows if all(x[k] == v for k, v in kw.items())]
    assert len(r) == 1, kw
    return r[0]


def cell(proto, e, pop, st="all", sub="all objects"):
    return pick(cells, protocol=proto, estimator=e, population=pop, subset_type=st, subset=sub)


def pair(e, ref, pop, st="all", sub="all objects", proto="SEEN"):
    return pick(pairs, protocol=proto, estimator=e, against=ref, population=pop, subset_type=st, subset=sub)


def dm(p):
    return f"{f1(p['diff_median'])} [{f1(p['diff_median_lo'])}, {f1(p['diff_median_hi'])}]"


exp = []
c = cell("NEW", "S", "mass_ok")
exp.append(f"S has a median APE of {ci(c)} on the {c['n']} mass-ok objects in {c['n_fam']} families")
exp.append(f"On all weighed objects it is {ci(cell('NEW', 'S', 'all_weighed'))}, and on the objects without `mass_suspect` {ci(cell('NEW', 'S', 'no_mass_suspect'))}")
k1r = selj["k1_reference"]
exp.append(f"On the old universe the line was {f1(k1r['NEW|S|primary']['median_ape'])} [{f1(k1r['NEW|S|primary']['ci'][0])}, {f1(k1r['NEW|S|primary']['ci'][1])}]")
exp.append(f"The line of version 1 was {f1(k1r['SEEN|Dsh(S)|primary']['median_ape'])} [{f1(k1r['SEEN|Dsh(S)|primary']['ci'][0])}, {f1(k1r['SEEN|Dsh(S)|primary']['ci'][1])}]")
pd_ = pair("Dsh(S)", "S", "mass_ok")
exp.append(f"Dsh(S) has {ci(cell('SEEN', 'Dsh(S)', 'mass_ok'))} against {ci(cell('SEEN', 'S', 'mass_ok'))} for S on the mass-ok objects")
exp.append(f"The word is {pd_['word']}, and the difference of the medians is {dm(pd_)}")
exp.append(f"D(S) has {ci(cell('SEEN', 'D(S)', 'mass_ok'))} and F has {ci(cell('SEEN', 'F', 'mass_ok'))}")
pdd = pair("Dsh(S)", "D(S)", "mass_ok")
exp.append(f"Dsh(S) minus D(S) is {dm(pdd)}, word {pdd['word']}")
for kind, label in (("pieces", "pieces"), ("solid", "solid foods")):
    s_, d_ = cell("SEEN", "S", "mass_ok", "kind", kind), cell("SEEN", "Dsh(S)", "mass_ok", "kind", kind)
    exp.append(f"the {label} (S {f1(s_['median_ape'])}, Dsh {f1(d_['median_ape'])}, {pair('Dsh(S)', 'S', 'mass_ok', 'kind', kind)['word']})")
words_kind = {k: pair("Dsh(S)", "S", "mass_ok", "kind", k)["word"] for k in ("single", "pile")}
report(all(w == "NO RESOLVABLE DIFFERENCE" for w in words_kind.values()), f"single items and piles show no resolvable difference ({words_kind})")
report(int(cell("SEEN", "S", "mass_ok", "kind", "puree")["n_fam"]) == 1, "puree is one family")
dev_s, dev_d = cell("SEEN", "S", "mass_ok", "origin", "development"), cell("SEEN", "Dsh(S)", "mass_ok", "origin", "development")
g2_s, g2_d = cell("SEEN", "S", "mass_ok", "origin", "G2"), cell("SEEN", "Dsh(S)", "mass_ok", "origin", "G2")
g1_s, g1_d = cell("SEEN", "S", "mass_ok", "origin", "G1"), cell("SEEN", "Dsh(S)", "mass_ok", "origin", "G1")
exp.append(f"the development objects ({f1(dev_s['median_ape'])} to {f1(dev_d['median_ape'])}) and G2 ({f1(g2_s['median_ape'])} to {f1(g2_d['median_ape'])}) are {pair('Dsh(S)', 'S', 'mass_ok', 'origin', 'development')['word']}")
report(pair("Dsh(S)", "S", "mass_ok", "origin", "development")["word"] == pair("Dsh(S)", "S", "mass_ok", "origin", "G2")["word"] == "BETTER", "development and G2 are both BETTER")
exp.append(f"G1 reads {pair('Dsh(S)', 'S', 'mass_ok', 'origin', 'G1')['word']} (S {f1(g1_s['median_ape'])}, Dsh {f1(g1_d['median_ape'])})")
exp.append(f"with {g1_s['n']} objects in {g1_s['n_fam']} families")
g3 = cell("SEEN", "S", "mass_ok", "origin", "G3")
exp.append(f"G3 has {g3['n_fam']} families")
exp.append(f"G1 has {g1_s['n']} objects in {g1_s['n_fam']} families, G2 {g2_s['n']} in {g2_s['n_fam']}, G3 {g3['n']} in {g3['n_fam']}")
wd = selj["words_new_food_mass_ok"]
exp.append(f"On the mass-ok objects {len(wd['WORSE'])} are WORSE, Sk is DISAGREE and {len(wd['NO RESOLVABLE DIFFERENCE'])} show no resolvable difference")
report(wd["DISAGREE"] == ["Sk"] and wd["BETTER"] == [] and selj["X2"] == "S" and selj["n_estimators_compared"] == 13, "X2 = S, 13 compared, none BETTER, Sk the one DISAGREE")
rs = selj["row_summary"]
nr = tab["n_categories"]
exp.append(f"The table has {nr} rows against {rs['rows_shared_with_version_1']} in version 1")
exp.append(f"{rs['new_rows']} rows are new")
exp.append(f"change by a median of {f1(rs['shared_rows_change_vs_v1_pct_median'])} % and at most {f1(rs['shared_rows_change_vs_v1_pct_max'])} %")
exp.append(f"by a median of {f1(rs['new_rows_vs_S_pct_median'])} % and at most {f1(rs['new_rows_vs_S_pct_max'])} %")
new_names = ", ".join(n.replace("_", " ").lower() for n in selj["new_rows"])
exp.append("They are " + new_names[:new_names.rindex(", ")] + " and " + new_names[new_names.rindex(", ") + 2:] + ".")
byname = {r["category"]: r for r in cmpr}
for cat, word in (("Asparagus", "asparagus"), ("Green_Bean", "green bean"), ("Cauliflower", "cauliflower"), ("Bell Pepper", "bell pepper"), ("Corn_Stick", "corn stick"), ("Chicken_breast", "chicken breast"), ("Bagel", "bagel")):
    r = byname[cat]
    exp.append(f"{word} from {float(r['s_density']):.3f} to {float(r['v2_row_density']):.3f}")
ones = sorted(c_ for c_ in {o["category"] for o in objs} if sum(1 for o in objs if o["category"] == c_ and o["mass_ok"] == "1") == 1)
report(ones == ["Cucumber", "Edamame", "Lasagna", "Peach"], f"four categories rest on one mass-ok object ({ones})")
report(all(abs(byname[c_]["v2_w"] and float(byname[c_]["v2_w"]) - 0.641) < 5e-4 for c_ in ones), "their weight is w = 0.641")
report(hw2["counts"]["seen_food_objects_priced_by_the_shipped_rule_because_no_other_object_of_the_category"] == 4, "four SEEN FOOD objects fell back to the shipped rule")
labels = (("mass for a name with a row", "mass|row"), ("mass for the shipped rule", "mass|shipped rule"), ("kcal E0 with a row", "kcal_e0|row"), ("kcal E0 for the shipped rule", "kcal_e0|shipped rule"),
          ("kcal E1 with a row", "kcal_e1|row"), ("kcal E1 for the shipped rule", "kcal_e1|shipped rule"))
for lab, key in labels:
    exp.append(f"{lab} {hw1['half_widths'][key]['h']:.3f} to {hw2['half_widths'][key]['h']:.3f}")
decl = [r for r in cov if r["basis"] == "declared population"]
allw = [r for r in cov if r["basis"] == "all weighed objects"]
inside = lambda rows: sum(float(r["ci_lo"]) <= float(r["nominal"]) <= float(r["ci_hi"]) for r in rows)
report(len(decl) == len(allw) == 18 and inside(decl) == 18 and inside(allw) == 18, f"every nominal level inside its interval: declared population {inside(decl)} of {len(decl)}, all weighed {inside(allw)} of {len(allw)}")
s80d = [100 * float(r["covered_share"]) for r in decl if float(r["nominal"]) == 0.8]
s80a = [100 * float(r["covered_share"]) for r in allw if float(r["nominal"]) == 0.8]
exp.append(f"run from {min(s80d):.1f} to {max(s80d):.1f} %")
exp.append(f"are lower, {min(s80a):.1f} to {max(s80a):.1f} %")
report(max(s80a) < min(s80d), "all shares at 80 % nominal on all weighed objects are below those on the declared population")
exp.append(f"11.3, 6.4 and {nr} rows")
vcx = selj["variance_by_category_extra"]
exp.append(f"t2 is {vcx['t2']:.4f}, s2 is {vcx['s2']:.4f} and w would run from {vcx['w_min']:.3f} to {vcx['w_max']:.3f}")
miss_e = [e for e in exp if e not in sec]
report(not miss_e, f"{len(exp)} sentence fragments recomputed here from the csv and json files all occur in the section as written" + ("" if not miss_e else f"; missing: {miss_e[:6]}"))
# ---- 5. wording
heads = [l for l in SL if l.startswith("#### Table")]
report(all("version 2, after the look" in h for h in heads) and len(heads) == len(src), f"all {len(heads)} table titles carry the words 'version 2, after the look'")
opening = " ".join(l for l in SL[2:] if l.strip())[:700]
report("developed after the look" in opening, "the section opens with 'developed after the look'")
prose_all = "\n".join(l for l in SL if l not in blk_lines)
bad_ho = []
for m in re.finditer(r"held-out", prose_all, flags=re.I):
    ctx = prose_all[max(0, m.start() - 30):m.end() + 30]
    if not any(ok in prose_all[max(0, m.start() - 20):m.end() + 30] for ok in HELD_OUT_OK):
        bad_ho.append(ctx.replace("\n", " "))
report(not bad_ho, f"the word 'held-out' occurs {len(re.findall('held-out', prose_all, flags=re.I))} times outside the tables, all inside the listed phrases" + ("" if not bad_ho else f"; others: {bad_ho}"))
# ---- 6. gates and files
report(G.get("all_pass") is True and all(G[k]["pass"] for k in ("GA1", "GA2", "GA3", "GA4", "extras")), "gates_a.json: all pass (GA1, GA2, GA3, GA4, the extras)")
ind, tam = (K7 / "indep_a.txt").read_text(), (K7 / "indep_a_tamper.txt").read_text()
m1, m2 = re.search(r"(\d+) checks, (\d+) mismatches", ind), re.search(r"(\d+) checks, (\d+) mismatches", tam)
report(m1 and m1.group(2) == "0" and m2 and int(m2.group(2)) > 0, f"independent check: {m1.group(1)} checks, {m1.group(2)} mismatches; the tampered copy gives {m2.group(2)} mismatches")
exp_ck = f"{m1.group(1)} checks, 0 mismatches"
report(exp_ck in sec and f"{m2.group(2)} mismatches" in sec, f"the section quotes '{exp_ck}' and the tamper count")
pt = (K7 / "pytest_a.txt").read_text()
report("16 passed" in pt and "16 passed" in sec, "tests: 16 passed, quoted in the section")
report(G["hashes"]["par_kcal_v2.py"] == sha(WT / "pipeline" / "eval" / "par_kcal_v2.py") and G["hashes"]["k7_run_a.py"] == sha(WT / "results/par_kcal/scripts/k7_run_a.py"), "the code hashes in gates_a.json equal the files")
heldout = json.loads((FROZEN / "heldout_ids.json").read_text())
allow = {o["id"] for o in objs}
g59 = {e["id"] for g in ("G1", "G2", "G3") for e in heldout[g]}
report(len(allow) == 243 and g59 <= allow and hashlib.sha256(("\n".join(sorted(allow)) + "\n").encode()).hexdigest() == G["GA3"]["allowed_sha256"], "the object file holds exactly the 243 ids of the allow-list (the 59 of heldout_ids.json among them)")
report(not re.search(r"\bs99[67]\d{3}\b", sec), "no scene id of the sealed range s996000 to s997999 in section 7")
report("{{" not in sec, "no unfilled placeholder")
for n in ("tables_a.md", "a_objects.csv", "a_pred.csv", "a_cells.csv", "a_paired.csv", "a_selection.json", "gates_a.json"):
    print(f"sha256 {n} {sha(K7 / n)}")
for n in ("table.json", "halfwidths.json", "resid_true_volume.csv"):
    print(f"sha256 v2_candidate/{n} {sha(CAND / n)}")
print("RESULT", "OK" if fails == 0 else f"{fails} FAILURE(S)")
sys.exit(1 if fails else 0)
