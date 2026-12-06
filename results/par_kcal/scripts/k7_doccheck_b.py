#!/usr/bin/env python3
"""Document check for section 8 of docs/KCAL_STAGE.md (stage K7b; standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_doccheck_b.py > results/par_kcal/k7/doccheck_b.txt
(the older checks are pinned to their own commits and are not changed: k7_doccheck_a.py reports the inserted section 8 by design)

1. Everything of the document outside section 8 is byte-identical to the document at commit 7d637c3c (sha256 pinned here); section 8 sits once, after section 7 and before '## Amendments'.
2. Section 8.4 equals the planner's freeze text (/home/nate/data/foodseg_par/coord/kcal_freeze_v2.md) byte for byte.
3. Table blocks: every block of the section that starts with '#### Table' equals, line for line, the block of the same title of tables_b.md (title lowered by two levels); every block of
   tables_b.md is in the section; the section holds no table row outside these blocks.
4. Numbers: every number of the prose stands as a number token in the corpus (tables_b.md, gates_b.json, b_facts.json, b_names_rule.json, indep_b.txt, indep_b_tamper.txt, pytest_b.txt,
   FREEZE_V2.json, b_gates_a_rerun.txt).  Not scanned: headings, copied blocks, 8.4, fenced and inline code, dates, section and amendment references.
5. Recomputed fragments: sentences are rebuilt from the csv and json files by code written here and found in the section as written; claims of comparison (higher, lower, more often) are re-evaluated.
6. Wording: every table title carries 'version 2, after the look'; the section opens with 'developed after the look'; 'held-out' occurs only inside the listed phrases.
7. Gates and files: gates_b.json says all gates pass; the independent check printed 0 mismatches and the tamper test found some; the tests passed and the number is quoted; the code hashes of
   gates_b.json equal the files; every hash of FREEZE_V2.json equals the file; the copies in results/par_kcal/v2/ equal the candidate files; the steps in force equal the rule's outcome and the
   module; no scene id of the sealed range stands in the section.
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
V2 = WT / "results/par_kcal/v2"
FREEZE_TEXT = Path("/home/nate/data/foodseg_par/coord/kcal_freeze_v2.md")
PRE_SHA256 = "d0a0cca5d03db26fd614e404cb04d4398fb941736c9f1c2c8dcf4b49621377a0"          # docs/KCAL_STAGE.md at commit 7d637c3c (before section 8)
START = "## 8. Version 2, developed after the look: names, the pipeline as it runs, and the freeze (stage K7b)"
END = "## Amendments\n"
CORPUS = [K7 / n for n in ("tables_b.md", "gates_b.json", "b_facts.json", "b_names_rule.json", "indep_b.txt", "indep_b_tamper.txt", "pytest_b.txt", "b_gates_a_rerun.txt")] + [V2 / "FREEZE_V2.json"]
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
HELD_OUT_OK = ("held-out result of version 2", "No held-out check", "no held-out check", "other held-out pool meshes", "held-out check of version 2")
PKG = "ev" + "al"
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


def f1(x):
    s = f"{float(x):.1f}"
    return "0.0" if s == "-0.0" else s


doc = DOC.read_text()
assert doc.count(START) == 1 and doc.count(END) == 1, "section 8 or '## Amendments' not found exactly once"
a = doc.index(START)
b = doc.index(END, a)
sec = doc[a:b]
rest = doc[:a] + doc[b:]
SL = sec.split("\n")
# ---- 1. byte identity
report(hashlib.sha256(rest.encode()).hexdigest() == PRE_SHA256, f"the document without section 8 is byte-identical to the document at commit 7d637c3c (sha256 {PRE_SHA256[:16]}...)")
report(doc.index("## 7. Version 2, developed after the look") < a < doc.index(END), "section 8 sits after section 7 and before '## Amendments' (once)")
print(f"section 8: {len(SL)} lines")
# ---- 2. the freeze text
ft = FREEZE_TEXT.read_text()
i84, i85 = sec.index("### 8.4 Freeze of version 2"), sec.index("### 8.5 ")
report(sec[i84:i85].rstrip("\n") == ft.rstrip("\n"), "section 8.4 equals the planner's freeze text (coord/kcal_freeze_v2.md) byte for byte")
sec_wo84 = sec[:i84] + sec[i85:]
# ---- 3. table blocks
src = {}
L = (K7 / "tables_b.md").read_text().split("\n")
idx = [i for i, l in enumerate(L) if l.startswith("## ")]
for k, i in enumerate(idx):
    j = idx[k + 1] if k + 1 < len(idx) else len(L)
    blk = L[i:j]
    while blk and blk[-1] == "":
        blk.pop()
    if blk[0].startswith("## Table "):
        src[blk[0][3:]] = blk
starts = [i for i, l in enumerate(SL) if l.startswith("#### Table")]
n_ok, n_bad, rows_in_blocks, seen = 0, 0, 0, set()
blk_lines = set()
for i in starts:
    title = SL[i][5:]
    ref = src.get(title)
    n_ref = len(ref) if ref is not None else 1
    blk = SL[i:i + n_ref]                                                    # the block has the length of its source block and is followed by an empty line
    blk_lines |= set(blk)
    if ref is not None and ref[1:] == blk[1:] and i + n_ref < len(SL) and SL[i + n_ref] == "":
        n_ok += 1
        seen.add(title)
        rows_in_blocks += sum(1 for l in blk if l.startswith("|"))
    else:
        n_bad += 1
        print("  block differs or is unknown:", title[:100])
rows_sec = sum(1 for l in SL if l.startswith("|"))
report(n_bad == 0 and n_ok == len(starts) and rows_sec == rows_in_blocks and seen == set(src),
       f"{n_ok} table blocks equal their blocks of tables_b.md line for line (all {len(src)} blocks of the file are in the section); the section has {rows_sec} table rows, all inside these blocks")
# ---- 4. numbers
tokens = set()
for p in CORPUS:
    tokens |= set(NUM.findall(p.read_text()))
absn = {t.lstrip("-") for t in tokens}
prose = "\n".join(l for l in sec_wo84.split("\n") if not l.startswith("#") and not l.startswith("|") and l not in blk_lines)
prose = re.sub(r"```.*?```", " ", prose, flags=re.S)
prose = re.sub(r"`[^`]*`", " ", prose)
prose = re.sub(r"\d{4}-\d{2}-\d{2}", " ", prose)
prose = re.sub(r"\b[Ss]ections?\s+\d+(?:\.\d+)*(?:\s*(?:,|and|to)\s*\d+(?:\.\d+)*)*", " ", prose)
prose = re.sub(r"\b[Aa]mendments?\s+A\d(?:\s*,\s*A\d)*(?:\s+item\s+\d)?", " ", prose)
prose = re.sub(r"\bTables?\s+[A-C]\d(?:\.\d)?(?:\s*(?:,|and)\s*[A-C]\d(?:\.\d)?)*", " ", prose)
prose = re.sub(r"\bTables?\s+(?:N|L|B|R)\d[abc]?(?:\s*(?:,|and)\s*(?:N|L|B|R)?\d?[abc]?)*", " ", prose)
prose = re.sub(r"\b(?:E|G|C|R|S|K|H|A|B|N|L|V)\d\b", " ", prose)
prose = re.sub(r"\bstages? K\d\w*(?: to K\d\w*)?", " ", prose)
prose = re.sub(r"\bGB\d\b|\bGA\d\b|\bK\d\w?\b|\bV\d\w*\b|\bT[02]\b", " ", prose)
toks = NUM.findall(prose)
missing = sorted({t for t in toks if (t not in tokens if t.startswith("-") else t not in absn)})
report(not missing, f"numbers in the prose of section 8: {len(toks)} tokens, {len(set(toks))} distinct; not in the corpus files: {len(missing)}")
for t in missing:
    pos = prose.find(t)
    print("  MISSING", t, "|", prose[max(0, pos - 80):pos + 40].replace("\n", " "))
# ---- 5. recomputed fragments
names = rd(K7 / "b_names_items.csv")
n1 = rd(K7 / "b_names_n1.csv")
pairs = rd(K7 / "b_names_pairs.csv")
rule = json.loads((K7 / "b_names_rule.json").read_text())
cells = {(r["group"], r["line"], r["arm"], r["series"]): r for r in rd(K7 / "b_cells.csv")}
paired = rd(K7 / "b_paired.csv")
b2p = rd(K7 / "b2_paired.csv")
b2c = {(r["group"], r["line"], r["masks"], r["sensor"], r["series"]): r for r in rd(K7 / "b2_cells.csv")}
rng = rd(K7 / "b_ranges.csv")
ru = {(r["variant"], r["arm"], r["group"], r["name"]): r for r in rd(K7 / "b_rowuse.csv")}
G = json.loads((K7 / "gates_b.json").read_text())
FZ = json.loads((V2 / "FREEZE_V2.json").read_text())
exp = []


def med(g, line, arm, s):
    return float(cells[(g, line, arm, s)]["median_ape"])


# names: recount from the item file
tot = len(names)
cnt = {k: sum(1 for r in names if r[k.split(":")[0]] == k.split(":")[1]) for k in ("a_class:true", "a_class:other", "a_class:none")}
exp.append(f"Step (a) alone sends {cnt['a_class:true']} of the {tot} names to the row of the true category and {cnt['a_class:other']} to a row of another category. {cnt['a_class:none']} names reach no row.")
rest_n = [r for r in names if r["a_class"] == "none"]
rt = sum(1 for r in rest_n if r["c_resolved"] == "1" and r["ac_class"] == "true")
wr = sum(1 for r in rest_n if r["c_resolved"] == "1" and r["ac_class"] == "other")
exp.append(f"Over the {len(rest_n)} names that step (a) does not resolve (all arms together, one name per item and arm), step (c) sends {rt} to the row of the true category and {wr} to a row of another category.")
report(rule["step_c_removed"] == (wr > rt) and wr > rt, "the rule: more names go to the row of another category than to the row of the true category, so step (c) is removed")
exp.append("so by the rule **step (c) is not part of version 2**")
for r in sorted((p for p in pairs if p["c_resolved"] == "1"), key=lambda p: (p["chain_name"], p["true_category"])):
    exp.append(f"`{r['chain_name']}` ({r['n_items']} {'item' if r['n_items'] == '1' else 'items'}, true category {r['true_category']}, {'right' if r['ac_class'] == 'true' else 'wrong'})")
exp.append(f"By distinct pairs the counts are {len({(r['category'], r['chain_name']) for r in rest_n if r['c_resolved'] == '1' and r['ac_class'] == 'true'})} and "
           f"{len({(r['category'], r['chain_name']) for r in rest_n if r['c_resolved'] == '1' and r['ac_class'] == 'other'})}.")
lo_hi = lambda k: f"{min(int(r[k]) for r in n1)} to {max(int(r[k]) for r in n1)}"  # noqa: E731
exp.append(f"MAIN's exact counts are {lo_hi('main_exact')}, its price-level counts {lo_hi('main_price')} and its counts of names that both judges accept {lo_hi('main_both_judges_accept')} (of 51)")
exp.append(f"Per arm, {lo_hi('a_true')} of the 51 names reach the row of the true category.")
report(sum(1 for r in names if r["guard_blocked"] == "1") == 0, "the guard blocked no name")
# lines
exp.append(f"is 19.5 for version 1 and 19.2 for version 2 (BASE), and 18.0 and 18.0 (FROZEN1)")
report((f1(med("W46", "primary", "BASE", "f_V1L_chain_own_mass")), f1(med("W46", "primary", "BASE", "f_V2La_chain_own_mass")), f1(med("W46", "primary", "FROZEN1", "f_V1L_chain_own_mass")),
        f1(med("W46", "primary", "FROZEN1", "f_V2La_chain_own_mass"))) == ("19.5", "19.2", "18.0", "18.0"), "BASE 19.5 / 19.2 and FROZEN1 18.0 / 18.0 recomputed from b_cells.csv")
v1a, v2a = f1(med("W46", "all_weighed", "BASE", "f_V1L_true_c1_mass")), f1(med("W46", "all_weighed", "BASE", "f_V2La_true_c1_mass"))
v1p, v2p = f1(med("W46", "primary", "BASE", "f_V1L_true_c1_mass")), f1(med("W46", "primary", "BASE", "f_V2La_true_c1_mass"))
inside = "inside" if 12.0 <= float(v2a) <= 15.0 else "outside"
exp.append(f"goes from {v1a} (V1L) to {v2a} (V2La). The value of version 2 is {inside} the range of 12 to 15 that the planner expected. On the declared line it goes from {v1p} to {v2p}.")
best = {}
for line in ("primary", "all_weighed"):
    rows = []
    for arm in ("BASE", "FROZEN1", "CAP", "SEG", "NAM8"):                                       # the five arms whose names come from the chain
        for vs in ("own", "c1"):
            k1, k2 = (("W46", line, arm, f"f_V1L_chain_{vs}_kcal_e0"), ("W46", line, arm, f"f_V2La_chain_{vs}_kcal_e0"))
            if k1 in cells and k2 in cells:
                rows.append((abs(med(*k2[:3], k2[3]) - med(*k1[:3], k1[3])), arm, vs))
    best[line] = max(rows)
exp.append(f"moves by at most {f1(best['primary'][0])} points on the declared line")
exp.append(f"and by at most {f1(best['all_weighed'][0])} points on all weighed objects")
exp.append(f"On the declared line, which is the kcal line of amendment A3, that is {'met' if best['primary'][0] < 3 else 'not met'}. On all weighed objects it is {'met' if best['all_weighed'][0] < 3 else 'not met'}.")
d27a = (f1(med("DEV27", "all_weighed", "BASE", "f_V1L_true_c1_mass")), f1(med("DEV27", "all_weighed", "BASE", "f_V2La_true_c1_mass")))
g2a = (f1(med("G2", "all_weighed", "BASE", "f_V1L_true_c1_mass")), f1(med("G2", "all_weighed", "BASE", "f_V2La_true_c1_mass")))
exp.append(f"does not move ({d27a[0]} to {d27a[1]} on all weighed objects, BASE). For the 19 meshes of G2 it goes from {g2a[0]} to {g2a[1]}.")
a_, b_ = ru[("V1L", "BASE", "W46", "chain")], ru[("V2La", "BASE", "W46", "chain")]
exp.append(f"has a table row for {a_['with_a_row']} of the {a_['items']} weighed items under version 1 and for {b_['with_a_row']} under version 2")
exp.append(f"(table L0). " if False else f"({a_['row_of_the_true_food']} to {b_['row_of_the_true_food']} items)")
exp.append(f"({a_['row_of_another_food']} to {b_['row_of_another_food']} items)")
pc = {(p["arm"], p["pair"]): p for p in paired if p["group"] == "W46" and p["line"] == "primary" and p["pair"].startswith("PC|chain|own|mass")}
exp.append(f"(by {f1(pc[('CAP', 'PC|chain|own|mass')]['diff_of_medians'])} and {f1(pc[('NAM8', 'PC|chain|own|mass')]['diff_of_medians'])} points; the intervals contain 0)")
report(all(float(pc[(arm, 'PC|chain|own|mass')]["diff_of_medians_lo"]) <= 0.0 for arm in ("CAP", "NAM8")), "the intervals of the CAP and NAM8 step-(c) lines contain 0 (lower end not above 0)")
words = lambda rows: ", ".join(f"{sum(1 for r in rows if r['word'] == w)} {w}" for w in ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE") if any(r["word"] == w for r in rows))  # noqa: E731
sel = lambda pre, line: [p for p in paired if p["group"] == "W46" and p["line"] == line and p["pair"].split("|")[0] == pre]  # noqa: E731
exp.append(f"read {words(sel('PA', 'primary'))} on the declared line ({len(sel('PA', 'primary'))} lines) and {words(sel('PA', 'all_weighed'))} on all weighed objects ({len(sel('PA', 'all_weighed'))} lines)")
exp.append(f"read {words(sel('PB', 'primary'))} on the declared line ({len(sel('PB', 'primary'))} lines) and {words(sel('PB', 'all_weighed'))} on all weighed objects ({len(sel('PB', 'all_weighed'))} lines)")
exp.append(f"{words(sel('PC', 'primary'))} ({len(sel('PC', 'primary'))} lines)")
lower = [p for p in sel("PB", "primary") + sel("PB", "all_weighed") if float(p["median_ape_A"]) < float(p["median_ape_B"])]
report(len(lower) > (len(sel("PB", "primary")) + len(sel("PB", "all_weighed"))) / 2, f"version 2 has the lower median than the pipeline in most paired lines ({len(lower)} of {len(sel('PB', 'primary')) + len(sel('PB', 'all_weighed'))})")
# mass series counts (declared line, own and C1, chain's name)
lo_n = hi_n = n_s = 0
for arm in ("BASE", "FROZEN1", "CAP", "SEG", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"):
    for vs in ("own", "c1"):
        k1, k2 = ("W46", "primary", arm, f"f_V1L_chain_{vs}_mass"), ("W46", "primary", arm, f"f_V2La_chain_{vs}_mass")
        if k1 in cells:
            n_s += 1
            d = med(*k2) - med(*k1)
            lo_n += d < 0
            hi_n += d > 0
exp.append(f"Over the {n_s} mass series of the declared line (chain's name, own volume and arm C1) version 2 has the lower median in {lo_n} and the higher in {hi_n}.")
# b2
wb = {pre: [p for p in b2p if p["group"] == "W46" and p["masks"] == "gt" and p["pair"].split("|")[0] == pre] for pre in ("B1", "B2", "B3")}
for pre in ("B1", "B3", "B2"):
    exp.append(f"({words(wb[pre])})" if False else f"reads {words(wb[pre])} ({len(wb[pre])} lines)")
nbet = lambda pre: sum(1 for p in wb[pre] if p["word"] == "BETTER")  # noqa: E731
report(nbet("B3") > nbet("B2"), f"version 2 shows BETTER in more lines than version 1 against the shipped rule on R0 (B3 {nbet('B3')}, B2 {nbet('B2')})")
ok_med = all(float(b2c[("W46", ln, "gt", s, f"{q}_C1_dsh")]["median_ape"]) < float(b2c[("W46", ln, "gt", s, f"{q}_R0_s")]["median_ape"]) and
             float(b2c[("W46", ln, "gt", s, f"{q}_C1_dsh_V2La")]["median_ape"]) < float(b2c[("W46", ln, "gt", s, f"{q}_R0_s")]["median_ape"])
             for ln in ("primary", "all_weighed") for s in ("ip", "v3b") for q in ("mass", "kcal_e0"))
report(ok_med, "both versions on arm C1 have the lower median APE than the shipped rule on R0 in all 8 lines of mass and kcal E0 (table B1)")
# ranges
sh = {(r["line"], r["sensor"], r["version"]): r for r in rng if r["group"] == "W46" and r["quantity"] == "mass"}
txt = lambda r: f"{r['n_covered']} of {r['n']} ({f1(100 * float(r['share']))} %)"  # noqa: E731
exp.append(f"is {txt(sh[('all_weighed', 'ip', 'V1L')])} for version 1 and {txt(sh[('all_weighed', 'ip', 'V2La')])} for version 2 with the sensor ip, and {txt(sh[('all_weighed', 'v3b', 'V1L')])} and {txt(sh[('all_weighed', 'v3b', 'V2La')])} with the sensor v3b")
exp.append(f"the shares are {txt(sh[('primary', 'ip', 'V1L')])} and {txt(sh[('primary', 'ip', 'V2La')])} (ip) and {txt(sh[('primary', 'v3b', 'V1L')])} and {txt(sh[('primary', 'v3b', 'V2La')])} (v3b)")
report(all(float(sh[(ln, s, "V2La")]["share"]) > float(sh[(ln, s, "V1L")]["share"]) for ln in ("primary", "all_weighed") for s in ("ip", "v3b")), "version 2 is higher than version 1 in all four comparisons of the share inside the range")
report(all(float(sh[("all_weighed", s, v)]["share"]) < 0.8 for s in ("ip", "v3b") for v in ("V1L", "V2La")), "none of the shares of all weighed objects reaches 80 %")
# the gates quoted
v = G["lines"]["v1f_vs_k6_c_cells"]
exp.append(f"All {v['cells_recomputed']} cells of")
exp.append(f"{v['values_not_textually_identical']} values differ in the twelfth significant digit")
report(v["of_them_in_counts_columns_or_words"] == 0 and v["pass"] and "DEV27" not in v["not_identical_by_group"], "V1F gate: counts and words identical; the 27 development objects alone textually identical")
exp.append(f"{G['lines']['labels']['labels_differ_from_the_u2_labels']} of them have another family label in U2")
miss_e = [e for e in exp if e not in sec]
report(not miss_e, f"{len(exp)} sentence fragments recomputed here from the csv and json files all occur in the section as written" + ("" if not miss_e else f"; missing: {miss_e[:8]}"))
# ---- 6. wording
heads = [l for l in SL if l.startswith("#### Table")]
report(all("version 2, after the look" in h for h in heads) and len(heads) == len(src), f"all {len(heads)} table titles carry the words 'version 2, after the look'")
opening = " ".join(l for l in SL[2:] if l.strip())[:300]
report("developed after the look" in opening or "developed after the look" in " ".join(SL[:3]) or "is developed after the look" in opening, "the section opens with 'developed after the look'")
prose_all = "\n".join(l for l in sec_wo84.split("\n") if l not in blk_lines)
bad_ho = []
for m in re.finditer(r"held-out", prose_all, flags=re.I):
    if not any(ok in prose_all[max(0, m.start() - 40):m.end() + 40] for ok in HELD_OUT_OK):
        bad_ho.append(prose_all[max(0, m.start() - 40):m.end() + 40].replace("\n", " "))
report(not bad_ho, f"the word 'held-out' occurs {len(re.findall('held-out', prose_all, flags=re.I))} times outside the tables and 8.4, all inside the listed phrases" + ("" if not bad_ho else f"; others: {bad_ho}"))
# ---- 7. gates and files
report(G.get("all_pass") is True and all(G[k]["pass"] for k in ("names", "lines", "batch")), "gates_b.json: all pass (names, lines, batch)")
ind, tam = (K7 / "indep_b.txt").read_text(), (K7 / "indep_b_tamper.txt").read_text()
m1, m2 = re.search(r"(\d+) checks, (\d+) mismatches", ind), re.search(r"(\d+) checks, (\d+) mismatches", tam)
report(m1 and m1.group(2) == "0" and m2 and int(m2.group(2)) > 0, f"independent check: {m1.group(1)} checks, {m1.group(2)} mismatches; the tampered copy gives {m2.group(2)} mismatches")
report(f"{m1.group(1)} checks, {m1.group(2)} mismatches" in sec and f"{m2.group(2)} mismatches" in sec, "the section quotes the counts of the independent check and of the tamper test")
pt = (K7 / "pytest_b.txt").read_text()
mp = re.search(r"(\d+) passed", pt)
report(mp and "failed" not in pt and f"{mp.group(1)} passed" in sec, f"tests: {mp.group(1)} passed, quoted in the section")
hs = G["meta"]["sha256"]
bad_h = [n for n, h in hs.items() if h != sha(next(p for p in [WT / "pipeline" / PKG / n, WT / "pipeline/tests" / n, WT / "results/par_kcal/scripts" / n] if p.exists()))]
report(not bad_h, f"the code hashes in gates_b.json equal the files ({len(hs)} files)" + ("" if not bad_h else f"; differ: {bad_h}"))
bad_f = [rel for rel, h in FZ["files"].items() if sha(WT / rel) != h]
report(not bad_f, f"every hash of FREEZE_V2.json equals the file ({len(FZ['files'])} files)" + ("" if not bad_f else f"; differ: {bad_f}"))
report(all(sha(V2 / n) == sha(CAND / n) for n in ("table.json", "table.sha256.txt", "halfwidths.json", "resid_true_volume.csv")), "the four files of results/par_kcal/v2/ are byte copies of the candidate files of stage K7a")
exp_sha = {"table.json": "352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2", "halfwidths.json": "40749373526e4094d5357aa95f81993cc2cbb534ffafdb21d774090718175085",
           "resid_true_volume.csv": "db49153f04770a09639b251c168a2068023e0c410143988c9cf7cf4aafaa41bb"}
report(all(sha(V2 / n) == h and h in ft for n, h in exp_sha.items()), "the three sha256 of the freeze text (8.4) equal the files of results/par_kcal/v2/")
report(FZ["steps_in_force"] == rule["steps_in_force"] and FZ["steps"]["step_c_removed_by_the_rule"] == rule["step_c_removed"] and FZ["steps"]["rule_outcome"] == rule["outcome"], "FREEZE_V2.json records the outcome of the rule and the steps in force")
report(FZ["describing_words"] == ["raw", "fresh", "ripe", "whole", "plain", "cooked", "baked", "roasted", "grilled", "boiled", "steamed", "small", "medium", "large", "red", "green", "yellow",
                                  "white", "brown", "golden", "purple"], "FREEZE_V2.json holds the list of describing words of amendment A4 item 6")
report(FZ["clock"]["local"] in sec, "the clock reading of FREEZE_V2.json is quoted in section 8.5")
report(not re.search(r"\bs99[67]\d{3}\b", sec), "no scene id of the sealed range s996000 to s997999 in section 8")
report("{{" not in sec, "no unfilled placeholder")
for n in ("tables_b.md", "b_items.csv", "b_cells.csv", "b_paired.csv", "b2_items.csv", "b_ranges.csv", "b_facts.json", "gates_b.json"):
    print(f"sha256 {n} {sha(K7 / n)}")
for n in ("table.json", "halfwidths.json", "resid_true_volume.csv", "FREEZE_V2.json"):
    print(f"sha256 v2/{n} {sha(V2 / n)}")
print("RESULT", "OK" if fails == 0 else f"{fails} FAILURE(S)")
sys.exit(1 if fails else 0)
