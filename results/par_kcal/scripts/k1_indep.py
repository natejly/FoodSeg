#!/usr/bin/env python3
"""Independent check of stage K1 (standard library only; run isolated: run_py.sh scripti results/par_kcal/scripts/k1_indep.py).

Reads ONLY results/par_kcal/k0a/rows.csv and results/par_kcal/k1/{pred.csv, tables.json, selection.json, table_alldata.json} (never the pool, the split, or any code of the
pipeline) and recomputes, from the raw columns of the K0a rows (true weight and volume, family, category, kind, matched nutrition row, sheet grams, shipped density):
  * C0 (composition density) for every object, and with the object's own sheet composition (C0o);
  * every prediction of pred.csv (all estimators, both protocols) by refitting every fold from scratch: S K Mk Mg C0 C1a C1k C1g Bsc Gsc Sk Sg W Bsm F D(X) Dsh(X) and the
    four own-composition diagnostics (one-way random-effects variances by the two-pass formulas); the density of W is the one stored in pred.csv's own W line
    (the frozen table call is not repeated here), checked to be the shipped density or a density that depends on the name only;
  * the mass, APE and signed error of every pred.csv row from the density, the volume and the true weight;
  * every cell of tables.json: n, families, suspect count, median APE, mean APE, 90th percentile, median signed error (the bootstrap interval ends are not recomputed,
    they are checked to be ordered);
  * every paired entry: n, difference of the medians, median of per-object differences (points) and the word from the stored interval;
  * the selection (BETTER set, X, the freeze decision of A2 item 3) from tables.json, and the rows of table_alldata.json from all primary objects.
Expected: 0 mismatches at 1e-9 (relative to max(1, |value|)).
"""
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
D = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "k1"
K0 = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "k0a"
TOL = 1e-9
RHO = dict(water=0.99574, protein=1.31953, fat=0.91724, carb=1.59289, ash=2.41819)
CAND = ["K", "Mk", "Mg", "C0", "C1a", "C1k", "C1g", "Bsc", "Gsc", "Sk", "Sg", "W", "Bsm"]

checks = defaultdict(lambda: [0, 0])
bad = []


def chk(name, got, want, tol=TOL):
    checks[name][0] += 1
    if got is None or want is None:
        ok = got is None and want is None
    elif isinstance(got, str) or isinstance(want, str):
        ok = got == want
    else:
        ok = abs(got - want) <= tol * max(1.0, abs(want))
    if not ok:
        checks[name][1] += 1
        if len(bad) < 30:
            bad.append(f"{name}: got {got!r} want {want!r}")


def fl(x):
    return None if x in ("", None) else float(x)


def pct(xs, q):
    xs = sorted(xs)
    pos = q / 100.0 * (len(xs) - 1)
    lo = int(math.floor(pos))
    return xs[lo] + (pos - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo])


def comp_density(p, f, c):
    if p is None or f is None or c is None:
        return None
    tot = p + f + c
    if tot > 100.0:
        s = 100.0 / tot
        p, f, c, ash, water = p * s, f * s, c * s, 0.0, 0.0
    else:
        ash = 1.0 if tot <= 99.0 else 100.0 - tot
        water = max(0.0, 100.0 - tot - ash)
    return 100.0 / (water / RHO["water"] + p / RHO["protein"] + f / RHO["fat"] + c / RHO["carb"] + ash / RHO["ash"])


# ------------------------------------------------------------------------------------------------------------------------ data
with open(K0 / "rows.csv", newline="") as fh:
    R = sorted(csv.DictReader(fh), key=lambda r: r["id"])
with open(D / "pred.csv", newline="") as fh:
    P = list(csv.DictReader(fh))
TJ = json.loads((D / "tables.json").read_text())
SEL = json.loads((D / "selection.json").read_text())
ALL = json.loads((D / "table_alldata.json").read_text())
X = SEL["X"]

for o in R:
    o["susp"] = int(o["mass_suspect"])
    o["dt"] = float(o["mass_g"]) / float(o["volume_ml"])
    o["deff"] = float(o["mass_ship"]) / float(o["volume_ml"])
    o["vol"], o["mass"], o["mship"] = float(o["volume_ml"]), float(o["mass_g"]), float(o["mass_ship"])
    g = o["nutr_group"]
    o["grp"] = g if g != "NA" else (o["fndds_name_code"][:1] or None)
    o["c0"] = comp_density(fl(o["nutr_protein100"]), fl(o["nutr_fat100"]), fl(o["nutr_carb100"]))
    own = [fl(o[k]) for k in ("protein_g", "fat_g", "carb_g")]
    o["c0o"] = None if any(v is None for v in own) else comp_density(*[100.0 * v / o["mass"] for v in own])
byid = {o["id"]: o for o in R}
prim = [o for o in R if not o["susp"]]
fam_names = defaultdict(set)
for o in R:
    fam_names[o["family"]].add(o["name"])
assert all(len(v) == 1 for v in fam_names.values()), "one name per family is assumed"

# the density of W: from the pred.csv W line (name-side, protocol free); the rule around it is recomputed
Wd = {}
for r in P:
    if r["estimator"] == "W" and r["protocol"] == "NEW":
        Wd[r["id"]] = fl(r["pred_density"])


# ------------------------------------------------------------------------------------------------------------------------ fits, from scratch
def anova(groups):
    ys = [x for v in groups.values() for x in v]
    N, k = len(ys), len(groups)
    if k < 2 or N - k <= 0:
        return None
    yb = sum(ys) / N
    ssb = sum(len(v) * (sum(v) / len(v) - yb) ** 2 for v in groups.values())
    ssw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in groups.values())
    n0 = (N - sum(len(v) ** 2 for v in groups.values()) / N) / (k - 1)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    return max(0.0, (msb - msw) / n0), msw


def fit_all(train):
    fam = defaultdict(list)
    for p in train:
        fam[p["family"]].append(p)
    F = {}
    F["train"], F["fam"] = train, fam
    F["gm"] = {f: math.exp(sum(math.log(p["dt"]) for p in v) / len(v)) for f, v in fam.items()}
    F["kind"] = {f: v[0]["kind"] for f, v in fam.items()}
    F["grp"] = {f: v[0]["grp"] for f, v in fam.items()}
    F["rat"] = {"S": {f: F["gm"][f] / v[0]["deff"] for f, v in fam.items()}, "C0": {f: F["gm"][f] / v[0]["c0"] for f, v in fam.items()}}
    ro = {}
    for f, v in fam.items():
        lr = [math.log(p["dt"] / p["c0o"]) for p in v if p["c0o"] is not None]
        if lr:
            ro[f] = math.exp(sum(lr) / len(lr))
    F["rat"]["C0o"] = ro
    F["K"] = statistics.median(F["gm"].values())
    return F


def cmed(F, vals, by, label, back):
    if label is None:
        return back
    xs = [v for f, v in vals.items() if F[by][f] == label]
    return statistics.median(xs) if len(xs) >= 5 else back


def base_pred(est, F, o):
    if est == "S":
        return o["deff"]
    if est == "K":
        return F["K"]
    if est == "Mk":
        return cmed(F, F["gm"], "kind", o["kind"], F["K"])
    if est == "Mg":
        return cmed(F, F["gm"], "grp", o["grp"], F["K"])
    if est == "C0":
        return o["c0"]
    if est == "C0o":
        return o["c0o"]
    if est in ("C1a", "C1k", "C1g", "C1ao", "C1ko", "C1go"):
        b = "C0o" if est.endswith("o") else "C0"
        x = o["c0o"] if b == "C0o" else o["c0"]
        if x is None:
            return None
        fa = statistics.median(F["rat"][b].values())
        how = est[2]
        fac = fa if how == "a" else cmed(F, F["rat"][b], "kind" if how == "k" else "grp", o["kind"] if how == "k" else o["grp"], fa)
        return x * fac
    if est == "Bsc":
        return math.sqrt(o["deff"] * base_pred("C1g", F, o))
    if est == "Gsc":
        return o["deff"] if o["match_method"] in ("exact", "synonym") else base_pred("C1g", F, o)
    if est in ("Sk", "Sg"):
        fa = statistics.median(F["rat"]["S"].values())
        return o["deff"] * cmed(F, F["rat"]["S"], "kind" if est == "Sk" else "grp", o["kind"] if est == "Sk" else o["grp"], fa)
    if est == "W":
        return Wd[o["id"]] if o["grp"] in ("6", "7") else o["deff"]
    if est == "Bsm":
        return math.sqrt(o["deff"] * base_pred("Mg", F, o))
    if est == "F":
        mates = [p["dt"] for p in F["train"] if p["category"] == o["category"]]
        return sum(mates) / len(mates) if mates else None
    raise KeyError(est)


def t2s2(F, Xe):
    groups = defaultdict(list)
    for p in F["train"]:
        groups[p["family"]].append(math.log(p["dt"] / base_pred(Xe, F, p)))
    return anova(groups)


def measured(est, F, o):
    shrink = est.startswith("Dsh(")
    Xe = est[4:-1] if shrink else est[2:-1]
    base = base_pred(Xe, F, o)
    mates = [p for p in F["train"] if p["category"] == o["category"]]
    if not mates:
        return base
    if not shrink:
        return math.exp(sum(math.log(p["dt"]) for p in mates) / len(mates))
    n = len(mates)
    m = sum(math.log(p["dt"] / base_pred(Xe, F, p)) for p in mates) / n
    v = t2s2(F, Xe)
    w = 0.0 if v is None else (n * v[0] / (n * v[0] + v[1]) if n * v[0] + v[1] > 0 else 0.0)
    return base * math.exp(w * m)


def predict(est, F, o):
    return measured(est, F, o) if est.startswith("D") else base_pred(est, F, o)


ESTS = {"NEW": sorted({r["estimator"] for r in P if r["protocol"] == "NEW"}), "SEEN": sorted({r["estimator"] for r in P if r["protocol"] == "SEEN"})}
rec = {}                                                                     # (protocol, estimator) -> {id: density or None}
for proto in ("NEW", "SEEN"):
    for e in ESTS[proto]:
        rec[(proto, e)] = {}
    cache = {}
    for o in R:
        key = o["family"] if proto == "NEW" else o["id"]
        if key not in cache:
            train = [p for p in prim if (p["family"] != o["family"] if proto == "NEW" else p["id"] != o["id"])]
            assert all(not p["susp"] for p in train)
            assert all(p["id"] != o["id"] for p in train) and (proto == "SEEN" or all(p["family"] != o["family"] for p in train))
            cache[key] = fit_all(train)
        F = cache[key]
        for e in ESTS[proto]:
            rec[(proto, e)][o["id"]] = predict(e, F, o)

# ------------------------------------------------------------------------------------------------------------------------ pred.csv row by row
predrows = defaultdict(dict)
for r in P:
    predrows[(r["protocol"], r["estimator"])][r["id"]] = r
for (proto, e), rows in predrows.items():
    chk(f"pred.csv {proto}: every object of the K0a rows has a row for {e}", len(rows), len(R))
    for i, r in rows.items():
        o = byid[i]
        want = rec[(proto, e)][i]
        got = fl(r["pred_density"])
        chk("pred.csv density recomputed from scratch (refit of every fold)", got, want)
        if got is not None:
            mass = o["mship"] if got == o["deff"] else got * o["vol"]
            chk("pred.csv mass = density x volume (shipped mass for the shipped density)", fl(r["pred_mass"]), mass, 1e-12)
            chk("pred.csv APE", fl(r["ape"]), 100 * abs(mass / o["mass"] - 1))
            chk("pred.csv signed error", fl(r["signed"]), 100 * (mass / o["mass"] - 1))
        chk("pred.csv mass_suspect column", int(r["mass_suspect"]), o["susp"])
for o in R:                                                                  # C0 explicitly, for every object, from the matched nutrition row of the K0a rows
    for proto in ("NEW", "SEEN"):
        chk("C0 per object from the K0a matched nutrition row (pred.csv, both protocols)", fl(predrows[(proto, "C0")][o["id"]]["pred_density"]), o["c0"])
        chk("C0o per object from the sheet grams and weight (pred.csv, both protocols)", fl(predrows[(proto, "C0o")][o["id"]]["pred_density"]), o["c0o"])
for e in ("S", "C0", "W"):
    for o in R:
        chk(f"{e} identical under both protocols", fl(predrows[("NEW", e)][o["id"]]["pred_density"]), fl(predrows[("SEEN", e)][o["id"]]["pred_density"]), 0.0)
for o in R:
    chk("D(S) and Dsh(S) equal S under NEW FOOD", fl(predrows[("NEW", "D(S)")][o["id"]]["pred_density"]), o["deff"], 0.0)
    chk("D(S) and Dsh(S) equal S under NEW FOOD", fl(predrows[("NEW", "Dsh(S)")][o["id"]]["pred_density"]), o["deff"], 0.0)
    if o["grp"] not in ("6", "7"):
        chk("W equals S outside food groups 6 and 7", fl(predrows[("NEW", "W")][o["id"]]["pred_density"]), o["deff"], 0.0)
    elif o["row_material"] not in ("", None):          # the matched density row's own material column, stored by K0a: a path independent of the frozen call made by K1
        chk("W in food groups 6 and 7 = material density of the matched density row (K0a row_material)", Wd[o["id"]], float(o["row_material"]), 1e-12)
    else:
        chk("W in food groups 6 and 7 without a material column in the row: a positive density", 1.0 if Wd[o["id"]] and Wd[o["id"]] > 0 else 0.0, 1.0)

# ------------------------------------------------------------------------------------------------------------------------ cells of tables.json
def arrays(proto, est, line, flt, objs_ids=None):
    out = []
    for i, r in predrows[(proto, est)].items():
        o = byid[i]
        if line == "primary" and o["susp"]:
            continue
        if flt is not None and str(o[flt["col"]]) not in flt["vals"]:
            continue
        if r["pred_density"] == "":
            continue
        if objs_ids is not None and i not in objs_ids:
            continue
        m = fl(r["pred_mass"])
        out.append((o, 100 * abs(m / o["mass"] - 1), 100 * (m / o["mass"] - 1)))
    return sorted(out, key=lambda t: t[0]["id"])


n_cells = 0
for c in TJ["cells"]:
    n_cells += 1
    flt = c["filter"]
    if flt is not None and flt["col"] == "g_easy":
        pass
    sel = arrays(c["protocol"], c["estimator"], c["line"], flt)
    ape = [a for _, a, _ in sel]
    sg = [s for _, _, s in sel]
    tag = f"cell[{c['protocol']}|{c['table']}|{c['line']}]"
    chk(tag + " n", c["n"], len(sel))
    chk(tag + " n families", c["n_fam"], len({o["family"] for o, _, _ in sel}))
    chk(tag + " n suspect", c["n_suspect_in_cell"], sum(o["susp"] for o, _, _ in sel))
    chk(tag + " median APE", c["point"]["median_ape"], statistics.median(ape))
    chk(tag + " mean APE", c["point"]["mean_ape"], sum(ape) / len(ape))
    chk(tag + " p90 APE", c["point"]["p90_ape"], pct(ape, 90))
    chk(tag + " median signed", c["point"]["median_signed"], statistics.median(sg))
    s_sel = arrays(c["protocol"], "S", c["line"], flt, {o["id"] for o, _, _ in sel})
    chk(tag + " median APE minus S (same objects)", c["median_ape_minus_S_point"], statistics.median(ape) - statistics.median([a for _, a, _ in s_sel]))
    for nm in ("median_ape", "mean_ape", "p90_ape", "median_signed"):
        lo, hi = c["ci"][nm]
        chk(tag + " interval ordered", 1.0 if lo <= hi else 0.0, 1.0)

# ------------------------------------------------------------------------------------------------------------------------ paired entries
def word(dm, ci, md):
    if dm * md < 0:
        return "DISAGREE"
    if ci[1] < 0 and md < 0:
        return "BETTER"
    if ci[0] > 0 and md > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


n_pairs = 0
pair_by = {}
for p in TJ["paired"]:
    n_pairs += 1
    a = {o["id"]: ap for o, ap, _ in arrays(p["protocol"], p["estimator"], p["line"], None)}
    b = {o["id"]: ap for o, ap, _ in arrays(p["protocol"], p["against"], p["line"], None)}
    ids = sorted(set(a) & set(b))
    tag = f"paired[{p['protocol']}|{p['line']}]"
    chk(tag + " n", p["n"], len(ids))
    chk(tag + " n families", p["n_fam"], len({byid[i]["family"] for i in ids}))
    dmp = statistics.median([a[i] for i in ids]) - statistics.median([b[i] for i in ids])
    mdp = statistics.median([a[i] - b[i] for i in ids])
    chk(tag + " difference of the medians (point)", p["diff_median"]["point"], dmp)
    chk(tag + " median of per-object differences (point)", p["median_of_diffs"]["point"], mdp)
    chk(tag + " word from the stored interval and the recomputed points", p["word"], word(dmp, p["diff_median"]["ci"], mdp))
    for k in ("diff_median", "median_of_diffs"):
        chk(tag + " interval ordered", 1.0 if p[k]["ci"][0] <= p[k]["ci"][1] else 0.0, 1.0)
    pair_by[(p["protocol"], p["estimator"], p["against"], p["line"])] = p

# ------------------------------------------------------------------------------------------------------------------------ selection
cell_by = {(c["protocol"], c["estimator"], c["line"], c["table"], c["label"]): c for c in TJ["cells"]}
better = [e for e in CAND if pair_by[("NEW", e, "S", "primary")]["word"] == "BETTER"]
nconst = ALL["fitted_constants"]
score = {e: cell_by[("NEW", e, "primary", "all", "all objects")]["point"]["median_ape"] for e in CAND}
Xi = "S" if not better else min(better, key=lambda e: (score[e], nconst[e], e))
chk("selection: X", SEL["X"], Xi)
chk("selection: X in tables.json", TJ["X"], Xi)
chk("selection: BETTER list (ordered by median APE)", ",".join(SEL["better"]), ",".join(sorted(better, key=lambda e: score[e])))
chk("selection: number of candidates compared", SEL["n_candidates_compared"], len(CAND))
dsh = pair_by[("SEEN", f"Dsh({Xi})", Xi, "primary")]
chk("selection: Dsh(X) against X word (SEEN, primary)", SEL["dsh"]["word"], dsh["word"])
chk("selection: Dsh(X) freeze-criterion flag", 1.0 if SEL["dsh"]["freeze_criterion_met"] else 0.0, 1.0 if dsh["word"] == "BETTER" else 0.0)

# ------------------------------------------------------------------------------------------------------------------------ table_alldata.json: rows Dsh(X) from all primary objects
FA = fit_all(prim)
chk("alldata: number of primary objects in the statement", int(ALL["built_from"].split()[1]), len(prim))
chk("alldata: K", ALL["class_factors"]["K"], FA["K"])
for est, by, key in (("Mk", "kind", "gm"), ("Mg", "grp", "gm"), ("C1k", "kind", "C0"), ("C1g", "grp", "C0"), ("Sk", "kind", "S"), ("Sg", "grp", "S")):
    vals = FA["gm"] if key == "gm" else FA["rat"][key]
    for cls, d in ALL["class_factors"][est]["classes"].items():
        xs = [v for f, v in vals.items() if FA[by][f] == cls]
        chk(f"alldata: {est} class family count", d["n_families"], len(xs))
        chk(f"alldata: {est} class median", d["median"], statistics.median(xs))
        chk(f"alldata: {est} class used flag", 1.0 if d["used"] else 0.0, 1.0 if len(xs) >= 5 else 0.0)
chk("alldata: C1a factor", ALL["class_factors"]["C1a"], statistics.median(FA["rat"]["C0"].values()))
for Xe, blk in ALL["dsh"].items():
    v = t2s2(FA, Xe)
    chk(f"alldata Dsh({Xe}): t2", blk["t2"], v[0])
    chk(f"alldata Dsh({Xe}): s2", blk["s2"], v[1])
    cats = defaultdict(list)
    for p in prim:
        cats[p["category"]].append(p)
    chk(f"alldata Dsh({Xe}): number of categories", len(blk["rows"]), len(cats))
    chk(f"alldata Dsh({Xe}): n_categories field", blk["n_categories"], len(cats))
    chk(f"alldata Dsh({Xe}): sd between", blk["sd_between"], math.sqrt(v[0]))
    chk(f"alldata Dsh({Xe}): sd within", blk["sd_within"], math.sqrt(v[1]))
    wlist = []
    for row in blk["rows"]:
        lst = cats[row["category"]]
        n = len(lst)
        xd = base_pred(Xe, FA, lst[0])
        m = sum(math.log(p["dt"] / base_pred(Xe, FA, p)) for p in lst) / n
        w = n * v[0] / (n * v[0] + v[1])
        chk(f"alldata Dsh({Xe}): n", row["n"], n)
        chk(f"alldata Dsh({Xe}): geometric mean true density", row["gm_true_density"], math.exp(sum(math.log(p["dt"]) for p in lst) / n))
        chk(f"alldata Dsh({Xe}): X density", row["X_density"], xd)
        chk(f"alldata Dsh({Xe}): w", row["w"], w)
        chk(f"alldata Dsh({Xe}): shrunk density", row["shrunk_density"], xd * math.exp(w * m))
        wlist.append(w)
    chk(f"alldata Dsh({Xe}): w minimum", blk["w_min"], min(wlist))
    chk(f"alldata Dsh({Xe}): w median", blk["w_median"], statistics.median(wlist))
    chk(f"alldata Dsh({Xe}): w maximum", blk["w_max"], max(wlist))

# ------------------------------------------------------------------------------------------------------------------------ word lists of selection.json
for proto, key in (("NEW", "words_new_food"), ("SEEN", "words_seen_food")):
    for wd in ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE"):
        want = [e for e in CAND if pair_by[(proto, e, "S", "primary")]["word"] == wd]
        chk(f"selection: {key} list {wd}", ",".join(SEL[key][wd]), ",".join(want))
for e, wd in SEL["words_seen_food_measured_and_reference"].items():
    chk("selection: word of the reference and measured-row estimators under SEEN FOOD", wd, pair_by[("SEEN", e, "S", "primary")]["word"])

# ------------------------------------------------------------------------------------------------------------------------ report
tot = sum(v[0] for v in checks.values())
mis = sum(v[1] for v in checks.values())
print(f"K1 independent check: {len(R)} objects ({len(prim)} primary), {len(P)} rows of pred.csv, {n_cells} cells and {n_pairs} paired entries of tables.json, X = {X}")
groups = defaultdict(lambda: [0, 0])
for k, v in checks.items():
    g = "cells of tables.json" if k.startswith("cell[") else ("paired entries" if k.startswith("paired[") else ("pred.csv rows" if k.startswith("pred.csv") else k))
    groups[g][0] += v[0]
    groups[g][1] += v[1]
for k in sorted(groups):
    print(f"  {k}: {groups[k][0]} checked, {groups[k][1]} mismatched")
print(f"TOTAL: {tot} checks, {mis} mismatches at tolerance {TOL}")
for m_ in bad:
    print("  MISMATCH", m_)
sys.exit(0 if mis == 0 else 1)
