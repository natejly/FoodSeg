#!/usr/bin/env python3
"""Independent check of stage K2 (standard library only; run isolated: run_py.sh scripti results/par_kcal/scripts/k2_indep.py).

Reads ONLY files of results/par_kcal/k2/ (pred.csv, names.csv, per_family.csv, classes.csv, between_tables.csv, atwater.csv, tables.json, selection.json,
gates.json), the committed K0a rows.csv (for the E0 identity) and the two nutrition tables as plain csv (data/fndds/fndds_2019_2020_per100g.csv and
data/nutrition_local.csv, to check that the value attached to every matched code or local name is the table's own value); never the pool, the split, the
matcher or any code of the pipeline. From the raw
columns of pred.csv (kcal per 100 g of each lookup, the object's own value, flags) it recomputes:
  * the per-object APE and signed columns, the family medians of the reference line O;
  * every cell of tables.json: n, number of families, number of suspect objects, and for each lookup the median APE, mean APE, 90th percentile of APE and
    median signed error; for each pair (X minus E0) the difference of the medians, the median of the per-object differences, the number of objects with the same
    value, and the word (re-derived from the stored interval and the recomputed points); the bootstrap intervals themselves are NOT recomputed;
  * the per-family table (own value = family median), the set of (lookup, family) pairs more than 10 % off, and the class counts of tables.json from classes.csv;
  * names.csv against pred.csv; the between-table values and their median, median absolute value, standard deviation and mean; the Atwater column and its statistics;
  * the selection (E0 stays unless E1 or E2 is BETTER on all primary objects); the E0 identity with the K0a column nutr_kcal100 object by object; counts of gates.json.
Expected: 0 mismatches at 1e-9 (relative to max(1, |value|)).
"""
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "k2"
K0A = D.parent / "k0a" / "rows.csv"
TOL = 1e-9
checks = defaultdict(lambda: [0, 0])
bad_msgs = []


def chk(name, got, want, tol=TOL):
    checks[name][0] += 1
    if got is None or want is None:
        ok = got is None and want is None
    elif isinstance(got, (str, bool, list, dict, tuple)) or isinstance(want, (str, bool, list, dict, tuple)):
        ok = got == want
    else:
        ok = abs(got - want) <= tol * max(1.0, abs(want))
    if not ok:
        checks[name][1] += 1
        if len(bad_msgs) < 25:
            bad_msgs.append(f"{name}: got {got!r} want {want!r}")


def fl(x):
    return None if x in ("", None) else float(x)


def pct(xs, q):
    xs = sorted(xs)
    pos = q / 100.0 * (len(xs) - 1)
    lo = int(math.floor(pos))
    return xs[lo] + (pos - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo])


def ape(p, t):
    return None if (p is None or t is None or not t > 0) else 100.0 * abs(p / t - 1.0)


def sgn(p, t):
    return None if (p is None or t is None or not t > 0) else 100.0 * (p / t - 1.0)


def rd(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


NUMCOLS = ("kcal100_own", "own_fndds_kcal100", "e0_kcal100", "e1_kcal100", "e2_kcal100", "o_kcal100", "oall_kcal100", "e0_ape", "e0_signed", "e1_ape", "e1_signed",
           "e2_ape", "e2_signed", "o_ape", "o_signed", "oall_ape", "oall_signed")
P = rd(D / "pred.csv")
for o in P:
    o["susp"] = int(o["mass_suspect"])
    for c in NUMCOLS:
        o[c] = fl(o[c])
TJ = json.loads((D / "tables.json").read_text())
SEL = json.loads((D / "selection.json").read_text())
G = json.loads((D / "gates.json").read_text())

# ---- per-object columns and the reference line O
fam_prim, fam_all = defaultdict(list), defaultdict(list)
for o in P:
    t = o["kcal100_own"]
    if t is not None and t > 0:
        fam_all[o["family"]].append(t)
        if not o["susp"]:
            fam_prim[o["family"]].append(t)
for o in P:
    t = o["kcal100_own"]
    chk("object: o_kcal100 = family median of the own values (primary objects)", o["o_kcal100"], statistics.median(fam_prim[o["family"]]) if fam_prim.get(o["family"]) else None)
    chk("object: oall_kcal100 = family median of the own values (all objects)", o["oall_kcal100"], statistics.median(fam_all[o["family"]]) if fam_all.get(o["family"]) else None)
    for L, c in (("e0", "e0_kcal100"), ("e1", "e1_kcal100"), ("e2", "e2_kcal100"), ("o", "o_kcal100"), ("oall", "oall_kcal100")):
        chk(f"object: {L}_ape", o[f"{L}_ape"], ape(o[c], t))
        chk(f"object: {L}_signed", o[f"{L}_signed"], sgn(o[c], t))
    # a lookup is a function of the name alone
by_name = defaultdict(set)
for o in P:
    by_name[o["name"]].add((o["e0_kcal100"], o["e1_kcal100"], o["e2_kcal100"], o["e0_table"]))
for nm, s in by_name.items():
    chk("a lookup value is a function of the name only", len(s), 1)

# ---- E0 identity with K0a
K = {r["id"]: r for r in rd(K0A)}
chk("E0 identity: same ids as the K0a rows", sorted(K) == sorted(o["id"] for o in P), True)
for o in P:
    k = K[o["id"]]
    chk("E0 identity: e0_kcal100 = K0a nutr_kcal100 (exact)", o["e0_kcal100"], fl(k["nutr_kcal100"]), 0.0)
    chk("E0 identity: kcal100_own = K0a kcal100_own", o["kcal100_own"], fl(k["kcal100_own"]), 0.0)
    chk("E0 identity: e0_table = K0a nutr_table", o["e0_table"], k["nutr_table"])
    chk("object: K0a kcal100_ape = e0_ape", fl(k["kcal100_ape"]), o["e0_ape"])

# ---- every cell
EXPECT_COL = {"E0": "e0_kcal100", "E1": "e1_kcal100", "E2": "e2_kcal100"}


def word(dm, ci, md):
    if dm * md < 0:
        return "DISAGREE"
    if ci[1] < 0 and md < 0:
        return "BETTER"
    if ci[0] > 0 and md > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


n_cells = 0
for c in TJ["cells"]:
    n_cells += 1
    flt, line = c["filter"], c["line"]
    sel = []
    for o in P:
        t = o["kcal100_own"]
        if t is None or not t > 0:
            continue
        if line == "primary" and o["susp"]:
            continue
        if flt is not None and str(o[flt["col"]]) not in flt["vals"]:
            continue
        sel.append(o)
    chk("cell: n", c["n"], len(sel))
    chk("cell: n families", c["n_fam"], len({o["family"] for o in sel}))
    chk("cell: n suspect", c["n_suspect_in_cell"], sum(o["susp"] for o in sel))
    truth = [o["kcal100_own"] for o in sel]
    apes, preds = {}, {}
    for L, spec in c["lookups"].items():
        col = EXPECT_COL.get(L) or ("o_kcal100" if line == "primary" else "oall_kcal100")
        chk("cell: column mapping of the lookup", spec["columns"][0], col)
        p = [o[col] for o in sel]
        a = [ape(x, t) for x, t in zip(p, truth)]
        s = [sgn(x, t) for x, t in zip(p, truth)]
        apes[L], preds[L] = a, p
        pt = spec["point"]
        chk("cell: median APE", pt["median_ape"], statistics.median(a))
        chk("cell: mean APE", pt["mean_ape"], sum(a) / len(a))
        chk("cell: 90th percentile of APE", pt["p90_ape"], pct(a, 90))
        chk("cell: median signed error", pt["median_signed"], statistics.median(s))
        for k, (lo, hi) in spec["ci"].items():
            chk("cell: interval ordered and contains its point estimate or is degenerate (not recomputed)", lo <= pt[k] + 1e-9 and pt[k] - 1e-9 <= hi or hi - lo < 1e-12, True)
    for key, v in c["paired"].items():
        X = key.split("_minus_")[0]
        d = [x - y for x, y in zip(apes[X], apes["E0"])]
        chk("paired: difference of the medians", v["diff_of_medians"]["point"], statistics.median(apes[X]) - statistics.median(apes["E0"]))
        chk("paired: median of the per-object differences", v["median_of_differences"]["point"], statistics.median(d))
        chk("paired: n same value", v["n_same_value"], sum(1 for a, b in zip(preds[X], preds["E0"]) if a == b))
        rw = word(v["diff_of_medians"]["point"], v["diff_of_medians"]["ci"], v["median_of_differences"]["point"])
        chk("paired: rule word re-derived from the stored interval", v["rule_word"], rw)
        chk("paired: printed word (none below 5 families)", v["word"], rw if c["n_fam"] >= 5 else "NOT ASSESSED (fewer than 5 families)")

# ---- per family, flagged pairs, class counts
fam_rows = {r["family"]: r for r in rd(D / "per_family.csv")}
flagged = set()
fam_n = {}
for f, r in fam_rows.items():
    prim = [o for o in P if o["family"] == f and not o["susp"] and o["kcal100_own"] is not None and o["kcal100_own"] > 0]
    fam_n[f] = len(prim)
    chk("family: n primary", int(r["n_primary"]), len(prim))
    if not prim:
        continue
    own = statistics.median(o["kcal100_own"] for o in prim)
    chk("family: own value = median of the primary objects' own values", fl(r["own_median"]), own)
    for L, col in (("E0", "e0_kcal100"), ("E1", "e1_kcal100"), ("E2", "e2_kcal100")):
        v = prim[0][col]
        chk(f"family: lookup value {L}", fl(r[L]), v)
        chk(f"family: APE {L}", fl(r[f"ape_{L}"]), ape(v, own))
        chk(f"family: signed {L}", fl(r[f"signed_{L}"]), sgn(v, own))
        if ape(v, own) > 10.0:
            flagged.add((L, f))
cls = rd(D / "classes.csv")
got_pairs = {(r["lookup"], r["family"]) for r in cls}
chk("classes: flagged pairs = (lookup, family) pairs more than 10 % from the family's own value", sorted(got_pairs) == sorted(flagged), True)
chk("classes: one row per flagged pair", len(cls), len(flagged))
for r in cls:
    chk("classes: ape_pct", fl(r["ape_pct"]), fl(fam_rows[r["family"]][f"ape_{r['lookup']}"]))
    chk("classes: n_obj", int(r["n_obj"]), fam_n[r["family"]])
    chk("classes: every pair has a class", r["class"] in ("a", "b", "c", "d", "e", "f"), True)
cc = TJ["class_counts"]
chk("class counts: primary families", cc["n_families_primary"], sum(1 for n in fam_n.values() if n))
chk("class counts: primary objects", cc["n_objects_primary"], sum(fam_n.values()))
for L in ("E0", "E1", "E2"):
    fl_ = [r for r in cls if r["lookup"] == L]
    b = cc["by_lookup"][L]
    chk(f"class counts: {L} families over 10 %", b["families_over_10pct"], len(fl_))
    chk(f"class counts: {L} objects over 10 %", b["objects_over_10pct"], sum(int(r["n_obj"]) for r in fl_))
    for k, v in b["classes"].items():
        chk(f"class counts: {L} class {k} families", v["families"], sum(1 for r in fl_ if r["class"] == k))
        chk(f"class counts: {L} class {k} objects", v["objects"], sum(int(r["n_obj"]) for r in fl_ if r["class"] == k))
    chk(f"class counts: {L} classes cover all flagged pairs", sum(v["families"] for v in b["classes"].values()), len(fl_))

# ---- families with a local row: E1 against E0; pairs exactly on the 10 % line
loc_f = [f for f, r in fam_rows.items() if int(r["n_primary"]) and r["e0_table"] == "local"]
a0 = [fl(fam_rows[f]["ape_E0"]) for f in loc_f]
a1 = [fl(fam_rows[f]["ape_E1"]) for f in loc_f]
ls = TJ["between_tables"]["local_summary"]
chk("local summary: families", sorted(ls["families"]), sorted(loc_f))
chk("local summary: n names", ls["n_names"], len(loc_f))
chk("local summary: E0 more than 10 % off", ls["e0_over_10"], sum(a > 10.0 for a in a0))
chk("local summary: E1 more than 10 % off", ls["e1_over_10"], sum(a > 10.0 for a in a1))
chk("local summary: E1 equals the family's own value", ls["e1_exact"], sum(a < 1e-9 for a in a1))
chk("local summary: E1 closer than E0", ls["e1_closer_than_e0"], sum(y < x - 1e-9 for x, y in zip(a0, a1)))
chk("local summary: E1 same as E0", ls["e1_same_as_e0"], sum(abs(y - x) <= 1e-9 for x, y in zip(a0, a1)))
chk("local summary: E1 further than E0", ls["e1_further_than_e0"], sum(y > x + 1e-9 for x, y in zip(a0, a1)))
chk("pairs exactly on the 10 % line", sorted((x["lookup"], x["family"]) for x in cc["on_the_10pct_line"]),
    sorted((L, f) for f, r in fam_rows.items() if int(r["n_primary"]) for L in ("E0", "E1", "E2") if abs(fl(r[f"ape_{L}"]) - 10.0) < 1e-6))

# ---- names.csv
for r in rd(D / "names.csv"):
    objs = [o for o in P if o["name"] == r["name"]]
    col = {"E0": "e0_kcal100", "E1": "e1_kcal100", "E2": "e2_kcal100"}[r["lookup"]]
    chk("names: kcal100 = the lookup column of pred.csv", fl(r["kcal100"]), objs[0][col])
    prim = [o for o in objs if not o["susp"] and o["kcal100_own"] is not None and o["kcal100_own"] > 0]
    chk("names: n_primary", int(r["n_primary"]), len(prim))
    if prim:
        own = statistics.median(o["kcal100_own"] for o in prim)
        chk("names: own median", fl(r["own_kcal100_median"]), own)
        chk("names: APE against the family median", fl(r["ape_vs_family_median"]), ape(objs[0][col], own))

# ---- between tables
BT = rd(D / "between_tables.csv")
local_names = sorted({o["name"] for o in P if o["e0_table"] == "local"})
chk("between tables: the names with a local row", sorted(r["name"] for r in BT), local_names)
lnA, lnB, lnC = [], [], []
for r in BT:
    prim = [o for o in P if o["name"] == r["name"] and not o["susp"] and o["kcal100_own"] is not None and o["kcal100_own"] > 0]
    codes = [o["own_fndds_kcal100"] for o in prim if o["own_fndds_kcal100"] is not None]
    chk("between tables: own code value = median over the family's primary objects", fl(r["own_code_kcal100_median"]), statistics.median(codes))
    chk("between tables: local value = e0 column", fl(r["local_kcal100"]), prim[0]["e0_kcal100"])
    chk("between tables: FNDDS top value = e1 column", fl(r["fndds_top_kcal100"]), prim[0]["e1_kcal100"])
    a = math.log(fl(r["local_kcal100"]) / fl(r["fndds_top_kcal100"]))
    b = math.log(fl(r["local_kcal100"]) / fl(r["own_code_kcal100_median"]))
    chk("between tables: ln(local / FNDDS top)", fl(r["ln_local_over_fndds_top"]), a)
    chk("between tables: ln(local / own code)", fl(r["ln_local_over_own_code"]), b)
    lnA.append(a)
    lnB.append(b)
    if not int(r["fndds_top_is_other_food"]):
        lnC.append(a)
for key, v in (("ln_local_over_fndds_top", lnA), ("ln_local_over_own_code", lnB), ("ln_local_over_fndds_top_same_food", lnC)):
    s = TJ["between_tables"][key]
    chk(f"between tables: {key} n", s["n"], len(v))
    chk(f"between tables: {key} median", s["median"], statistics.median(v))
    chk(f"between tables: {key} median absolute value", s["median_abs"], statistics.median(abs(x) for x in v))
    chk(f"between tables: {key} standard deviation", s["sd"], statistics.stdev(v))
    chk(f"between tables: {key} mean", s["mean"], sum(v) / len(v))
    chk(f"between tables: {key} number of values below 0", s["n_below_zero"], sum(1 for x in v if x < 0))

# ---- Atwater
AT = rd(D / "atwater.csv")
tabs = defaultdict(list)
for r in AT:
    k, p, c_, f_ = float(r["kcal"]), float(r["protein"]), float(r["carb"]), float(r["fat"])
    atw = 4 * p + 4 * c_ + 9 * f_
    chk("atwater: 4P + 4C + 9F", float(r["atwater"]), atw)
    chk("atwater: relative difference (percent)", float(r["rel_diff_pct"]), 100 * (atw / k - 1))
    tabs[r["table"]].append((100 * (atw / k - 1), r["key"], r["desc"]))
for t, v in tabs.items():
    s = TJ["atwater"][t]
    chk(f"atwater: {t} n rows", s["n_rows"], len(v))
    chk(f"atwater: {t} median absolute difference", s["median_abs_pct"], statistics.median(abs(x[0]) for x in v))
    chk(f"atwater: {t} largest absolute difference", s["max_abs_pct"], max(abs(x[0]) for x in v))
    chk(f"atwater: {t} median signed difference", s["median_signed_pct"], statistics.median(x[0] for x in v))
    chk(f"atwater: {t} rows with the sum above kcal", s["n_sum_above_kcal"], sum(1 for x in v if x[0] > 0))
chk("atwater: the tables of tables.json are the tables of atwater.csv", sorted(TJ["atwater"]) == sorted(tabs), True)

# ---- selection
call = next(c for c in TJ["cells"] if c["table"] == "all" and c["line"] == "primary")
better = [X for X in ("E1", "E2") if call["paired"][f"{X}_minus_E0"]["word"] == "BETTER"]
want = min(better, key=lambda X: (call["lookups"][X]["point"]["median_ape"], X)) if better else "E0"
chk("selection: mechanical rule on the all-primary cell", SEL["selected"], want)
chk("selection: tables.json agrees", TJ["selection"], want)
chk("selection: the sentence names the selected lookup", (("E0 stays" in SEL["sentence"]) if want == "E0" else SEL["sentence"].startswith(want)), True)
chk("selection: the sentence says the truth uses the same table", "not accuracy" in SEL["sentence"], True)

# ---- the values behind the matched rows, against the two nutrition tables read as plain csv (no matcher code)
WT = Path(__file__).resolve().parents[3]
FN, LOC = {}, {}
with open(WT / "data/fndds/fndds_2019_2020_per100g.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        FN[r["food_code"]] = r
with open(WT / "data/nutrition_local.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        LOC[r["name"]] = r
for r in rd(D / "names.csv"):
    if r["lookup"] in ("E0", "E1") and r["food_code"]:
        t = FN[r["food_code"]]
        chk("table: matched FNDDS description = the table's", r["matched"], t["description"])
        for a, b in (("kcal100", "kcal"), ("protein100", "protein_g"), ("carb100", "carb_g"), ("fat100", "fat_g")):
            chk(f"table: matched FNDDS row {b} per 100 g = the table's value", fl(r[a]), float(t[b]), 0.0)
    elif r["lookup"] == "E0" and r["table"] == "local":
        t = LOC[r["matched"]]
        for a, b in (("kcal100", "kcal"), ("protein100", "protein_g"), ("carb100", "carb_g"), ("fat100", "fat_g")):
            chk(f"table: matched local row {b} per 100 g = the table's value", fl(r[a]), float(t[b]), 0.0)
    elif r["lookup"] == "E2":
        cs = r["food_code"].split(";")
        chk("table: E2 = median of the kcal values of its rows in the table", fl(r["kcal100"]), statistics.median(float(FN[c]["kcal"]) for c in cs))
        chk("table: E2 protein = median of its rows", fl(r["protein100"]), statistics.median(float(FN[c]["protein_g"]) for c in cs))
        chk("table: E2 number of rows", int(r["n_rows"]), len(cs))
for o in P:
    code = o["fndds_code"]
    t = FN.get(code) if code else None
    chk("table: own code value = the table's kcal for the object's own code", o["own_fndds_kcal100"], float(t["kcal"]) if t else None, 0.0)
for r in AT:
    t = LOC[r["key"]] if r["table"] == "local" else FN[r["key"]]
    for a, b in (("kcal", "kcal"), ("protein", "protein_g"), ("carb", "carb_g"), ("fat", "fat_g")):
        chk(f"table: Atwater row {b} = the table's value", float(r[a]), float(t[b]), 0.0)

# ---- the cell and word counts of tables.json and of the summary line of tables.md
chk("tables.json: n_cells", TJ["n_cells"], len(TJ["cells"]))
chk("tables.json: n_paired_lines", TJ["n_paired_lines"], sum(len(c["paired"]) for c in TJ["cells"]))
import re
md = (D / "tables.md").read_text()
m = re.search(r"Paired lines in T1 to T4 of this file: (\d+) in (\d+) cells: (\d+) NO RESOLVABLE DIFFERENCE, (\d+) BETTER, (\d+) WORSE, (\d+) DISAGREE, (\d+) NOT ASSESSED\.", md)
shown = [c for c in TJ["cells"] if c["line"] == "primary" or c["table"] in ("all", "src")]
ws = [v["word"].split(" (")[0] for c in shown for v in c["paired"].values()]
want_counts = [len(ws), len(shown)] + [ws.count(w) for w in ("NO RESOLVABLE DIFFERENCE", "BETTER", "WORSE", "DISAGREE", "NOT ASSESSED")]
chk("tables.md: the summary line of paired words is present", m is not None, True)
if m:
    chk("tables.md: paired lines, cells and word counts of the summary line", [int(x) for x in m.groups()], want_counts)

# ---- counts of gates.json
cn = G["counts"]
prim = [o for o in P if not o["susp"]]
chk("gates: objects", cn["objects"], len(P))
chk("gates: primary", cn["primary"], len(prim))
chk("gates: suspect", cn["suspect"], len(P) - len(prim))
chk("gates: names", cn["names"], len({o["name"] for o in P}))
chk("gates: primary families", cn["families_primary"], len({o["family"] for o in prim}))
chk("gates: primary objects without a kcal value", cn["no_kcal_primary"], sum(o["kcal100_own"] is None for o in prim))
chk("gates: suspect objects without a kcal value", cn["no_kcal_suspect"], sum(o["kcal100_own"] is None for o in P if o["susp"]))
chk("gates: E0 source counts", cn["e0_source_objects"], {k: sum(1 for o in P if o["e0_table"] == k) for k in {o["e0_table"] for o in P}})
chk("gates: K0a identity passed", G["K0a_identity"]["pass"], True)
chk("gates: all gates passed", G["pass"], True)

print(f"independent check of stage K2: {n_cells} cells of tables.json, {len(P)} objects, {len(cls)} class rows, {len(BT)} between-table rows, {len(AT)} Atwater rows")
tot = tot_bad = 0
for k in sorted(checks):
    n, b = checks[k]
    tot += n
    tot_bad += b
    print(f"  {k}: {n} checks, {b} mismatches")
print(f"TOTAL: {tot} checks, {tot_bad} mismatches (tolerance {TOL:g} relative to max(1, |value|); bootstrap intervals not recomputed)")
for m in bad_msgs:
    print("  MISMATCH", m)
sys.exit(0 if tot_bad == 0 else 1)
