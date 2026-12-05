#!/usr/bin/env python3
"""Independent check of stage K3 (standard library only; run: run_py.sh scripti results/par_kcal/scripts/k3_indep.py > results/par_kcal/k3/indep_check.txt).

Recomputed from the files of the stage, without any code of the pipeline or numpy:
  1. every n, median, mean, 90th percentile (linear rule) and signed median of dev_cells.csv from dev_items.csv (the bootstrap intervals are not recomputed here);
  2. every paired line of dev_paired.csv (the two medians of APE, the difference of the medians, the median of the per-item differences, n) from dev_items.csv;
  3. every half-width of halfwidths.json (also at 50 and 90 %, and the extra mode d) from resid_true_volume.csv, and the covered counts of coverage.csv;
  4. the residuals of resid_true_volume.csv from the densities, volumes and truths of the same file;
  5. the weight w and the shrunk density of every row of the candidate table (frozen_candidate/table.json) and of K1's all-data table from their own fields, the
     sha256 of the candidate table file, and the agreement of the two tables; and the whole table rebuilt from the K0a rows (primary objects: n, geometric mean of the
     true densities, S density, m, the one-way random-effects t2 and s2, w and the shrunk density of every category);
  6. the ranges of dev_ranges.csv: the combined half-width of each (sensor, quantity) from dev_volume_logerr.csv and resid_true_volume.csv, the bounds and the covered flags,
     and the counts of tables.json;
  7. relations inside dev_items.csv (mass = density x volume for a row, kcal = mass x kcal per 100 g / 100, the same truths in every mode).
Tolerance 1e-9 (relative to max(1, |value|)).  Exits 1 on any mismatch.
"""
import csv
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
K3, K1, CAND = WT / "results/par_kcal/k3", WT / "results/par_kcal/k1", WT / "results/par_kcal/frozen_candidate"
TOL = 1e-9
PATHS = ("blend", "plane", "stock")
stats = {"checks": 0, "mismatches": 0, "worst": 0.0, "groups": {}}
first_bad = []


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def fl(x):
    if x is None or x == "":
        return None
    v = float(x)
    return None if math.isnan(v) else v


def chk(group, label, a, b, tol=TOL):
    stats["checks"] += 1
    stats["groups"][group] = stats["groups"].get(group, 0) + 1
    if a is None or b is None:
        ok = a is None and b is None
        d = 0.0
    elif isinstance(a, (int, bool, str)) or isinstance(b, (int, bool, str)):
        ok, d = (a == b), 0.0
    elif math.isinf(a) or math.isinf(b):
        ok, d = (a == b), 0.0
    else:
        d = abs(a - b)
        ok = d <= tol * max(1.0, abs(b))
    stats["worst"] = max(stats["worst"], d)
    if not ok:
        stats["mismatches"] += 1
        if len(first_bad) < 25:
            first_bad.append(f"{group}: {label}: {a!r} vs {b!r}")


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def pct(xs, q):
    s = sorted(xs)
    pos = q * (len(s) - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def kidx(n, level):
    return math.ceil((n + 1) * Fraction(str(level)))


def hhalf(vals, level):
    s = sorted(abs(v) for v in vals)
    k = kidx(len(s), level)
    return (s[k - 1] if k <= len(s) else math.inf), len(s), k


def truthy(x):
    return str(x).strip().lower() == "true"


# ======================================================================================== 1. cells
items = rd(K3 / "dev_items.csv")
cells = rd(K3 / "dev_cells.csv")
FLAG = {"mass_prim": "in_mass_prim", "mass_incl_suspect": "in_mass_incl_suspect"}
for c in cells:
    sel = [r for r in items if r["mode"] == c["mode"] and truthy(r[FLAG[c["population"]]]) and r["masks"] == c["masks"] and r["capture"] == c["capture"]
           and r["sensor"] == c["sensor"] and (c["kind_group"] == "all" or (r["kind"] == "single") == (c["kind_group"] == "single"))]
    ok = []
    for r in sel:
        p, t = fl(r[c["pred_col"]]), fl(r[c["truth_col"]])
        if p is not None and t is not None and t > 0:
            ok.append((p, t, r["family"]))
    ape = [100.0 * abs(p - t) / t for p, t, _ in ok]
    sg = [100.0 * (p - t) / t for p, t, _ in ok]
    lab = f"{c['population']}/{c['masks']}/{c['capture']}/{c['sensor']}/{c['path']}/{c['kind_group']}/{c['line']}"
    chk("cells", lab + " n_items", len(ok), int(c["n_items"]))
    chk("cells", lab + " n_families", len({f for _, _, f in ok}), int(c["n_families"]))
    chk("cells", lab + " median_ape", median(ape), float(c["median_ape"]))
    chk("cells", lab + " mean_ape", sum(ape) / len(ape), float(c["mean_ape"]))
    chk("cells", lab + " p90_ape", pct(ape, 0.9), float(c["p90_ape"]))
    chk("cells", lab + " median_signed", median(sg), float(c["median_signed"]))

# ======================================================================================== 2. paired lines
idx = {}
for r in items:
    idx.setdefault((r["masks"], r["capture"], r["sensor"], r["object"]), {})[r["mode"]] = r


def spec(s):
    """'mass_dsh@blend' -> (mode, long column); 'mass_ship_gate' -> ('dsh', 'mass_ship_gate')."""
    if "@" not in s:
        return "dsh", s
    left, path = s.split("@")
    for q in ("kcal_e0", "kcal_e1", "mass"):
        if left.startswith(q + "_"):
            return left[len(q) + 1:], f"{q}_{path}"
    raise ValueError(s)


for pr in rd(K3 / "dev_paired.csv"):
    ma, ca = spec(pr["A_col"])
    mb, cb = spec(pr["B_col"])
    a_l, b_l, d_l = [], [], []
    for (masks, cap, sens, obj), modes in sorted(idx.items()):
        r0 = modes["dsh"]
        if not (masks == pr["masks"] and cap == pr["capture"] and sens == pr["sensor"] and truthy(r0["in_mass_prim"])):
            continue
        pa, pb, t = fl(modes[ma][ca]), fl(modes[mb][cb]), fl(r0[pr["truth_col"]])
        if pa is None or pb is None or t is None or t <= 0:
            continue
        ea, eb = 100.0 * abs(pa - t) / t, 100.0 * abs(pb - t) / t
        a_l.append(ea)
        b_l.append(eb)
        d_l.append(ea - eb)
    lab = f"{pr['pair']}/{pr['capture']}/{pr['sensor']}"
    chk("paired", lab + " n", len(a_l), int(pr["n_items"]))
    chk("paired", lab + " median A", median(a_l), float(pr["median_ape_A"]))
    chk("paired", lab + " median B", median(b_l), float(pr["median_ape_B"]))
    chk("paired", lab + " diff of medians", median(a_l) - median(b_l), float(pr["diff_of_medians"]))
    chk("paired", lab + " median of diffs", median(d_l), float(pr["median_of_diffs"]))

# ======================================================================================== 3. half-widths and coverage
resid = rd(K3 / "resid_true_volume.csv")
hw = json.loads((K3 / "halfwidths.json").read_text())
for section in ("half_widths", "extra_mode_d"):
    for key, e in hw[section].items():
        vals = [float(r[e["residual_column"]]) for r in resid if r[e["residual_column"]] != ""]
        h, n, k = hhalf(vals, e["level"])
        chk("halfwidths", key + " n", n, e["n"])
        chk("halfwidths", key + " k", k, e["quantile_index_k"])
        chk("halfwidths", key + " h", h, e["h"])
        chk("halfwidths", key + " factor_up", math.exp(h), e["factor_up"])
        chk("halfwidths", key + " median |r|", median([abs(v) for v in vals]), e["median_abs_r"])
for key, lv in hw["other_levels"].items():
    col = hw["half_widths"][key]["residual_column"]
    vals = [float(r[col]) for r in resid if r[col] != ""]
    for level, info in lv.items():
        h, n, k = hhalf(vals, float(level))
        chk("halfwidths", f"{key} level {level} h", h, info["h"])
        chk("halfwidths", f"{key} level {level} k", k, info["k"])
for c in rd(K3 / "coverage.csv"):
    col = hw["half_widths"][f"{c['quantity']}|{c['source']}"]["residual_column"]
    rows = [(r["family"], abs(float(r[col]))) for r in resid if r[col] != ""]
    level = float(c["nominal"])
    n_cov = 0
    for fam in {f for f, _ in rows}:
        h, _, _ = hhalf([v for f, v in rows if f != fam], level)
        n_cov += sum(1 for f, v in rows if f == fam and v <= h)
    lab = f"{c['quantity']}|{c['source']}|{level}"
    chk("coverage", lab + " n_covered", n_cov, int(c["n_covered"]))
    chk("coverage", lab + " share", n_cov / len(rows), float(c["covered_share"]))
    chk("coverage", lab + " n", len(rows), int(c["n_objects"]))
    chk("coverage", lab + " h_all", hhalf([v for _, v in rows], level)[0], float(c["h_all"]))

# ======================================================================================== 4. residuals from the densities of the same file
for r in resid:
    V, m, kt = float(r["volume_ml"]), float(r["mass_true_g"]), fl(r["kcal_true"])
    for tag, dcol in (("seen_dsh", "dens_seen_dsh"), ("seen_d", "dens_seen_d"), ("new", "dens_new")):
        mass = float(r[dcol]) * V
        chk("residuals", f"{r['id']} {tag} mass", math.log(mass / m), float(r[f"r_mass_{tag}"]))
        for q, kc in (("kcal_e0", "kcal100_e0"), ("kcal_e1", "kcal100_e1")):
            if kt is None:
                chk("residuals", f"{r['id']} {tag} {q} blank", r[f"r_{q}_{tag}"], "")
            else:
                chk("residuals", f"{r['id']} {tag} {q}", math.log(mass * float(r[kc]) / 100.0 / kt), float(r[f"r_{q}_{tag}"]))

# ======================================================================================== 5. the tables
tab = json.loads((CAND / "table.json").read_text())
chk("table", "sha256 of table.json", hashlib.sha256((CAND / "table.json").read_bytes()).hexdigest(), (CAND / "table.sha256.txt").read_text().split()[0])
t2, s2 = tab["t2"], tab["s2"]
k1 = json.loads((K1 / "table_alldata.json").read_text())["dsh"]["S"]
chk("table", "t2 equals K1", t2, k1["t2"])
chk("table", "s2 equals K1", s2, k1["s2"])
for key, r in tab["rows"].items():
    w = r["n"] * t2 / (r["n"] * t2 + s2)
    chk("table", key + " w", w, r["w"])
    chk("table", key + " d_shrunk", r["d_s"] * math.exp(w * r["m"]), r["d_shrunk"])
    chk("table", key + " m", math.log(r["d_row"] / r["d_s"]), r["m"])
k1r = {x["category"]: x for x in k1["rows"]}
for key, r in tab["rows"].items():
    x = k1r[r["category"]]
    w = x["n"] * k1["t2"] / (x["n"] * k1["t2"] + k1["s2"])
    chk("table", key + " K1 w", w, x["w"])
    chk("table", key + " K1 shrunk", x["X_density"] * math.exp(w * x["m_ln_true_over_X"]), x["shrunk_density"])
    chk("table", key + " candidate = K1 d_shrunk", r["d_shrunk"], x["shrunk_density"])
chk("table", "number of rows", len(tab["rows"]), len(k1["rows"]))

# ======================================================================================== 5b. the candidate table rebuilt from the K0a rows (primary development objects)
k0a = [r for r in rd(WT / "results/par_kcal/k0a/rows.csv") if int(float(r["mass_suspect"])) == 0]
groups, cats = {}, {}
for r in sorted(k0a, key=lambda r: r["id"]):
    cats.setdefault(r["category"], []).append(r)
    groups.setdefault(r["family"], []).append(math.log(float(r["d_true"]) / float(r["d_eff"])))
chk("rebuild", "every category lies in one family", sum(len({r["family"] for r in lst}) == 1 for lst in cats.values()), len(cats))
chk("rebuild", "families equal categories", len(groups), len(cats))
G, nn = len(groups), [len(v) for v in groups.values()]
SS, QQ = [sum(v) for v in groups.values()], [sum(x * x for x in v) for v in groups.values()]
NT, TT = sum(nn), sum(SS)
ssw = sum(q - s * s / n for q, s, n in zip(QQ, SS, nn))
ssb = sum(s * s / n for s, n in zip(SS, nn)) - TT * TT / NT
n0 = (NT - sum(n * n for n in nn) / NT) / (G - 1)
t2_re, s2_re = max(0.0, (ssb / (G - 1) - ssw / (NT - G)) / n0), ssw / (NT - G)
chk("rebuild", "t2 from the K0a rows", t2_re, tab["t2"])
chk("rebuild", "s2 from the K0a rows", s2_re, tab["s2"])
chk("rebuild", "number of objects", NT, tab["n_objects"])
for key, r in tab["rows"].items():
    lst = cats[r["category"]]
    ys = [math.log(float(o["d_true"]) / float(o["d_eff"])) for o in lst]
    n = len(lst)
    w = n * t2_re / (n * t2_re + s2_re)
    d_s = float(lst[0]["d_eff"])
    chk("rebuild", key + " n", n, r["n"])
    chk("rebuild", key + " d_row", math.exp(sum(math.log(float(o["d_true"])) for o in lst) / n), r["d_row"])
    chk("rebuild", key + " d_s", d_s, r["d_s"])
    chk("rebuild", key + " m", sum(ys) / n, r["m"])
    chk("rebuild", key + " w", w, r["w"])
    chk("rebuild", key + " d_shrunk", d_s * math.exp(w * sum(ys) / n), r["d_shrunk"])

# ======================================================================================== 6. ranges on the DEV rows
vol = rd(K3 / "dev_volume_logerr.csv")
rr = rd(K3 / "dev_ranges.csv")
RCOL = {("mass", "row"): "r_mass_seen_dsh", ("mass", "shipped rule"): "r_mass_new", ("kcal", "row"): "r_kcal_e0_seen_dsh", ("kcal", "shipped rule"): "r_kcal_e0_new"}
hconv = {}
for key in sorted({(r["sensor"], r["quantity"], r["source"]) for r in rr}):
    L = [math.log(float(v["vol_reported"]) / float(v["true_vol_ml"])) for v in vol if v["sensor"] == key[0]]
    Rv = [float(r[RCOL[(key[1], key[2])]]) for r in resid if r[RCOL[(key[1], key[2])]] != ""]
    pairs = [abs(l + r) for l in L for r in Rv]
    h, n, k = hhalf(pairs, 0.8)
    hconv[key] = h
    for r in rr:
        if (r["sensor"], r["quantity"], r["source"]) == key:
            chk("ranges", f"{key} {r['object']} h_conv", h, float(r["h_conv"]))
for v in vol:
    chk("ranges", f"{v['sensor']} {v['object']} ln_ratio", math.log(float(v["vol_reported"]) / float(v["true_vol_ml"])), float(v["ln_ratio"]))
for r in rr:
    h = hconv[(r["sensor"], r["quantity"], r["source"])]
    lo, hi = float(r["value"]) * math.exp(-h), float(r["value"]) * math.exp(h)
    chk("ranges", f"{r['sensor']} {r['quantity']} {r['object']} lo", lo, float(r["lo"]))
    chk("ranges", f"{r['sensor']} {r['quantity']} {r['object']} hi", hi, float(r["hi"]))
    chk("ranges", f"{r['sensor']} {r['quantity']} {r['object']} covered", int(lo <= float(r["truth"]) <= hi), int(r["covered"]))
for t in json.loads((K3 / "tables.json").read_text())["ranges"]:
    g = [r for r in rr if r["sensor"] == t["sensor"] and r["quantity"] == t["quantity"]]
    chk("ranges", f"tables.json {t['sensor']} {t['quantity']} n", len(g), t["n_items"])
    chk("ranges", f"tables.json {t['sensor']} {t['quantity']} covered", sum(int(r["covered"]) for r in g), t["n_covered"])
    chk("ranges", f"tables.json {t['sensor']} {t['quantity']} h", hconv[(t["sensor"], t["quantity"], g[0]["source"])], t["h_conv"])

# ======================================================================================== 7. relations inside dev_items.csv
for r in items:
    lab = f"{r['mode']} {r['masks']} {r['capture']} {r['sensor']} {r['object']}"
    dens, src = fl(r["density_g_ml_blend"]), r["density_source"]
    for p in PATHS:
        V, m = fl(r[f"vol_{p}"]), fl(r[f"mass_{p}"])
        if src == "row":
            chk("items", f"{lab} {p} mass = density x volume", dens * V, m)
        for q, kc in (("kcal_e0", "kcal100_e0"), ("kcal_e1", "kcal100_e1")):
            chk("items", f"{lab} {p} {q}", m * fl(r[kc]) / 100.0, fl(r[f"{q}_{p}"]))
    base = idx[(r["masks"], r["capture"], r["sensor"], r["object"])]["dsh"]
    for col in ("true_vol_ml", "mass_true_g", "kcal_true", "mass_ship_gate", "kcal_ship_gate", "vol_blend", "vol_plane", "vol_stock"):
        chk("items", f"{lab} {col} same in every mode", fl(r[col]), fl(base[col]))

print("K3 independent check (standard library only)")
for g, n in stats["groups"].items():
    print(f"  {g}: {n} checks")
print(f"checks {stats['checks']}, mismatches {stats['mismatches']}, largest absolute difference {stats['worst']:.3g}")
for s in first_bad:
    print("  MISMATCH", s)
print("RESULT:", "OK" if stats["mismatches"] == 0 else "FAIL")
sys.exit(0 if stats["mismatches"] == 0 else 1)
