#!/usr/bin/env python3
"""Independent check of stage K0a (standard library only; run isolated: run_py.sh scripti results/par_kcal/scripts/k0a_indep.py).

Reads ONLY results/par_kcal/k0a/rows.csv, tables.json and per_family.csv (never the pool, the split, or any code of the pipeline) and recomputes, from the raw
columns of rows.csv (weights, volumes, kcal, shipped mass, shipped kcal per 100 g, density used):
  * every cell of tables.json: n, number of families, number of suspect objects, median APE, mean APE, 90th percentile of APE, median signed error
    (the bootstrap intervals are not recomputed);
  * the two reference lines F (mean density of the other clean objects of the category) and K (median over the other families of the family geometric-mean
    density) per object, and the mass columns derived from them;
  * the between / within split (one-way random-effects, two-pass formulas) of the log mass error and of ln(true density), at family and category level;
  * the per-object columns that are functions of other columns (true density, own kcal per 100 g, effective density = density used, kcal at true volume,
    kcal at true mass) and the per-family file.
Expected: 0 mismatches at 1e-9 (relative to max(1, |value|)).
"""
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "k0a"
TOL = 1e-9
MEAS = {"mass_S": ("mass_ship", "mass_g"), "mass_S_onF": ("mass_ship", "mass_g"), "mass_F": ("F_mass", "mass_g"), "mass_K": ("K_mass", "mass_g"),
        "kcal100_S": ("nutr_kcal100", "kcal100_own"), "kcal_S": ("kcal_ship", "kcal"), "kcal_truemass": ("kcal_truemass", "kcal")}

checks = defaultdict(lambda: [0, 0])      # name -> [n checked, n mismatched]
bad_msgs = []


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
        if len(bad_msgs) < 25:
            bad_msgs.append(f"{name}: got {got!r} want {want!r}")


def fl(x):
    return None if x in ("", None) else float(x)


def pct(xs, q):
    xs = sorted(xs)
    pos = q / 100.0 * (len(xs) - 1)
    lo = int(math.floor(pos))
    return xs[lo] + (pos - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo])


with open(D / "rows.csv", newline="") as fh:
    R = list(csv.DictReader(fh))
T = json.loads((D / "tables.json").read_text())
for o in R:
    o["susp"] = int(o["mass_suspect"])
    for c in ("mass_g", "volume_ml", "kcal", "nutr_kcal100", "mass_ship", "kcal_ship", "density_used", "d_true", "kcal100_own", "d_eff", "F_density", "K_density",
              "F_mass", "K_mass", "kcal_truemass", "mass_lnratio", "ln_d_true", "mass_ape", "mass_signed", "kcal100_ape", "kcal_ape", "kcal_truemass_ape"):
        o[c] = fl(o.get(c))

# ---- per-object columns that are functions of other columns
for o in R:
    m, V = o["mass_g"], o["volume_ml"]
    o["d_true_i"] = m / V
    chk("object: d_true = mass_g / volume_ml", o["d_true"], o["d_true_i"])
    o["kcal100_own_i"] = 100.0 * o["kcal"] / m if o["kcal"] is not None else None
    chk("object: kcal100_own = 100 kcal / mass_g", o["kcal100_own"], o["kcal100_own_i"])
    chk("object: d_eff = mass_ship / volume", o["d_eff"], o["mass_ship"] / V)
    if o["kind"] != "topping":
        chk("object: mass_ship = volume x density used (no thin layer, no topping)", o["mass_ship"], V * o["density_used"], 1e-12)
    chk("object: mass_ape", o["mass_ape"], 100 * abs(o["mass_ship"] / m - 1))
    chk("object: mass_signed", o["mass_signed"], 100 * (o["mass_ship"] / m - 1))
    chk("object: mass_lnratio", o["mass_lnratio"], math.log(o["mass_ship"] / m))
    chk("object: ln_d_true", o["ln_d_true"], math.log(m / V))
    o["kcal_truemass_i"] = m * o["nutr_kcal100"] / 100.0 if o["nutr_kcal100"] is not None else None
    chk("object: kcal_truemass = mass_g x kcal100 / 100", o["kcal_truemass"], o["kcal_truemass_i"])
    chk("object: kcal_ship = mass_ship x kcal100 / 100", o["kcal_ship"], o["mass_ship"] * o["nutr_kcal100"] / 100.0 if o["nutr_kcal100"] is not None else None)
    if o["kcal100_ape"] is not None and o["kcal_truemass_ape"] is not None:
        chk("object: kcal at true mass has the same APE as kcal per 100 g (lookup alone)", o["kcal_truemass_ape"], o["kcal100_ape"], 1e-9)

# ---- reference lines F and K, recomputed from d_true = mass_g / volume_ml, category, family and the suspect flag only
byc, byf = defaultdict(list), defaultdict(list)
for i, o in enumerate(R):
    if not o["susp"]:
        byc[o["category"]].append((i, o["d_true_i"]))
        byf[o["family"]].append(math.log(o["d_true_i"]))
gm = {f: math.exp(sum(v) / len(v)) for f, v in byf.items()}
for i, o in enumerate(R):
    oth = [d for j, d in byc[o["category"]] if j != i]
    F = sum(oth) / len(oth) if oth else None
    ofam = [g for f, g in gm.items() if f != o["family"]]
    K = statistics.median(ofam) if ofam else None
    chk("line F per object", o["F_density"], F)
    chk("line K per object", o["K_density"], K)
    chk("line F mass = F x volume", o["F_mass"], F * o["volume_ml"] if F is not None else None)
    chk("line K mass = K x volume", o["K_mass"], K * o["volume_ml"] if K is not None else None)
    o["F_mass_i"], o["K_mass_i"] = (F * o["volume_ml"] if F is not None else None), (K * o["volume_ml"] if K is not None else None)

# ---- every cell of tables.json
chk_map = {k: tuple(v[:2]) for k, v in T["measures"].items()}
for k in MEAS:
    chk("tables.json measure mapping", "|".join(chk_map[k]), "|".join(MEAS[k]) if k != "mass_F" and k != "mass_K" else "|".join(MEAS[k]))
n_cells = 0
for c in T["cells"]:
    n_cells += 1
    pc, tc = MEAS[c["measure"]]
    flt = c["filter"]
    sel = []
    for o in R:
        if c["line"] == "primary" and o["susp"]:
            continue
        if flt.get("col") is not None and o[flt["col"]] not in flt["vals"]:
            continue
        if any(o.get({"F_mass": "F_mass_i", "K_mass": "K_mass_i"}.get(r_, r_)) in (None, "") for r_ in flt.get("require", [])):
            continue
        sel.append(o)
    own = {"mass_g": "mass_g", "kcal": "kcal", "kcal100_own": "kcal100_own_i"}
    prd = {"mass_ship": "mass_ship", "F_mass": "F_mass_i", "K_mass": "K_mass_i", "nutr_kcal100": "nutr_kcal100", "kcal_ship": "kcal_ship", "kcal_truemass": "kcal_truemass_i"}
    pairs = [(o, o[prd[pc]], o[own[tc]]) for o in sel if o[prd[pc]] is not None and o[own[tc]] is not None and o[own[tc]] > 0]
    ape = [100 * abs(p / t - 1) for _, p, t in pairs]
    sg = [100 * (p / t - 1) for _, p, t in pairs]
    tag = f"cell[{c['table']}|{c['measure']}|{c['line']}]"
    chk(tag + " n", c["n"], len(pairs))
    chk(tag + " n families", c["n_fam"], len({o["family"] for o, _, _ in pairs}))
    chk(tag + " n suspect", c["n_suspect_in_cell"], sum(o["susp"] for o, _, _ in pairs))
    chk(tag + " median APE", c["point"]["median_ape"], statistics.median(ape))
    chk(tag + " mean APE", c["point"]["mean_ape"], sum(ape) / len(ape))
    chk(tag + " p90 APE", c["point"]["p90_ape"], pct(ape, 90))
    chk(tag + " median signed", c["point"]["median_signed"], statistics.median(sg))
    for nm in ("median_ape", "mean_ape", "p90_ape", "median_signed"):      # the interval is a percentile interval of resampled statistics: it must be ordered
        lo, hi = c["ci"][nm]
        chk(tag + " interval ordered", 1.0 if lo <= hi else 0.0, 1.0)


# ---- variance split
def anova(y, g):
    grp = defaultdict(list)
    for yi, gi in zip(y, g):
        grp[gi].append(yi)
    N, k = len(y), len(grp)
    yb = sum(y) / N
    ssb = sum(len(v) * (sum(v) / len(v) - yb) ** 2 for v in grp.values())
    ssw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in grp.values())
    n0 = (N - sum(len(v) ** 2 for v in grp.values()) / N) / (k - 1)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    s2b = max(0.0, (msb - msw) / n0)
    return {"mean": yb, "s2_between": s2b, "s2_within": msw, "icc": s2b / (s2b + msw), "naive_between_share": ssb / (ssb + ssw), "n": N, "groups": k}


for key, v in T["variance_split"].items():
    sel = [o for o in R if v["line"] == "with_suspect" or not o["susp"]]
    y = [math.log(o["mass_ship"] / o["mass_g"]) if v["variable"] == "mass_lnratio" else math.log(o["mass_g"] / o["volume_ml"]) for o in sel]
    a = anova(y, [o[v["level"]] for o in sel])
    for nm, want in a.items():
        chk(f"variance split {key} {nm}", v["point"][nm], want)
    chk(f"variance split {key} families", v["point"]["families"], len({o["family"] for o in sel}))

# ---- per-family file
with open(D / "per_family.csv", newline="") as fh:
    PF = list(csv.DictReader(fh))
for p in PF:
    allr = [o for o in R if o["family"] == p["family"]]
    rs = [o for o in allr if not o["susp"]]
    chk("per_family n", int(p["n"]), len(rs))
    chk("per_family n_suspect", int(p["n_suspect"]), len(allr) - len(rs))
    if rs:
        lnd = [math.log(o["d_true_i"]) for o in rs]
        chk("per_family d_true_gmean", p["d_true_gmean"], f"{math.exp(sum(lnd) / len(lnd)):.3f}")
        chk("per_family bias_pct", p["bias_pct"], f"{100 * (math.exp(sum(math.log(o['mass_ship'] / o['mass_g']) for o in rs) / len(rs)) - 1):.1f}")
        chk("per_family d_eff_gmean", p["d_eff_gmean"], f"{math.exp(sum(math.log(o['mass_ship'] / o['volume_ml']) for o in rs) / len(rs)):.3f}")
        if len(rs) > 1:
            m_ = sum(lnd) / len(lnd)
            chk("per_family within sd of ln d", p["within_sd_ln_d"], f"{math.sqrt(sum((x - m_) ** 2 for x in lnd) / (len(lnd) - 1)):.3f}")
        chk("per_family mass median APE", p["mass_median_ape"], f"{statistics.median([100 * abs(o['mass_ship'] / o['mass_g'] - 1) for o in rs]):.1f}")
chk("per_family families", len(PF), len({o["family"] for o in R}))

# ---- report
tot = sum(v[0] for v in checks.values())
mis = sum(v[1] for v in checks.values())
print(f"K0a independent check: {len(R)} objects, {n_cells} cells of tables.json, {len(PF)} families")
for k in sorted(checks):
    if checks[k][1] or not (k.startswith("cell[") or k.startswith("variance split")):
        print(f"  {k}: {checks[k][0]} checked, {checks[k][1]} mismatched")
cell_checks = sum(v[0] for k, v in checks.items() if k.startswith("cell["))
cell_mis = sum(v[1] for k, v in checks.items() if k.startswith("cell["))
var_checks = sum(v[0] for k, v in checks.items() if k.startswith("variance split"))
var_mis = sum(v[1] for k, v in checks.items() if k.startswith("variance split"))
print(f"  cells of tables.json (n, families, suspect, median APE, mean APE, p90 APE, median signed, interval order): {cell_checks} checked, {cell_mis} mismatched")
print(f"  variance split (point estimates, 8 splits): {var_checks} checked, {var_mis} mismatched")
print(f"TOTAL: {tot} checks, {mis} mismatches at tolerance {TOL}")
for m_ in bad_msgs:
    print("  MISMATCH", m_)
sys.exit(0 if mis == 0 else 1)
