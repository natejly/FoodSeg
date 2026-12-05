"""Independent check of the K0b tables (standard library only).

Recomputes every median, mean, 90th percentile and median signed error of results/par_kcal/k0b/cells.csv, and every paired difference
of paired.csv, from results/par_kcal/k0b/items.csv alone (predictions and truth columns named in the table rows), and re-derives a few
item identities from the primitives.  The family-bootstrap intervals are not recomputed here (they need numpy's generator); they are
checked in pipeline/tests/test_par_kcal_rows.py against a brute-force resampling loop.

    python3 -I results/par_kcal/scripts/k0b_indep.py [DIR]        (DIR defaults to results/par_kcal/k0b)

Exit status 0 only if there are 0 mismatches at 1e-9.
"""
import csv
import math
import sys
from pathlib import Path

TOL = 1e-9
D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "k0b"
POP_FLAG = {"all_scored": "in_all", "mass_prim": "in_mass_prim", "mass_incl_suspect": "in_mass_incl_suspect"}


def read(name):
    with open(D / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(s):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return math.nan
    return v


def median(x):
    s = sorted(x)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def percentile(x, q):
    s = sorted(x)
    pos = (len(s) - 1) * q / 100.0
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def close(a, b):
    if math.isnan(a) and math.isnan(b):
        return True
    return abs(a - b) <= TOL * max(1.0, abs(b))


items = read("items.csv")
for r in items:
    for k in ("in_all", "in_mass_prim", "in_mass_incl_suspect"):
        r[k] = r[k] == "True"
by_cell = {}
for r in items:
    by_cell.setdefault((r["masks"], r["capture"], r["sensor"]), []).append(r)


def select(pop, masks, cap, sens, kg):
    out = [r for r in by_cell.get((masks, cap, sens), []) if r[POP_FLAG[pop]]]
    if kg != "all":
        out = [r for r in out if (("single" if r["kind"] == "single" else "other") == kg)]
    return out


def valid_pairs(rows, pred_col, truth_col):
    out = []
    for r in rows:
        p, t = fnum(r[pred_col]), fnum(r[truth_col])
        if math.isfinite(p) and math.isfinite(t) and t > 0:
            out.append((p, t, r["family"]))
    return out


n_checked = n_bad = 0
worst = 0.0
msgs = []


def cmp(label, mine, theirs):
    global n_checked, n_bad, worst
    n_checked += 1
    d = 0.0 if (math.isnan(mine) and math.isnan(theirs)) else abs(mine - theirs)
    worst = max(worst, d if d == d else 0.0)
    if not close(mine, theirs):
        n_bad += 1
        if len(msgs) < 20:
            msgs.append(f"MISMATCH {label}: recomputed {mine!r} table {theirs!r}")


cells = read("cells.csv")
exp_rows = {}
for row in cells:
    sel = select(row["population"], row["masks"], row["capture"], row["sensor"], row["kind_group"])
    vp = valid_pairs(sel, row["pred_col"], row["truth_col"])
    lab = f"{row['population']}/{row['masks']}/{row['capture']}/{row['sensor']}/{row['kind_group']}/{row['line']}"
    cmp(lab + " n_items", float(len(vp)), float(row["n_items"]))
    cmp(lab + " n_families", float(len({f for _, _, f in vp})), float(row["n_families"]))
    ape = [100.0 * abs(p - t) / t for p, t, _ in vp]
    sg = [100.0 * (p - t) / t for p, t, _ in vp]
    cmp(lab + " median_ape", median(ape), float(row["median_ape"]))
    cmp(lab + " mean_ape", sum(ape) / len(ape), float(row["mean_ape"]))
    cmp(lab + " p90_ape", percentile(ape, 90), float(row["p90_ape"]))
    cmp(lab + " median_signed", median(sg), float(row["median_signed"]))
    cmp(lab + " lo<=point<=hi (median_ape)", 1.0, 1.0 if float(row["median_ape_lo"]) - 1e-9 <= float(row["median_ape"]) <= float(row["median_ape_hi"]) + 1e-9 else 0.0)
    exp_rows.setdefault(row["population"], set()).add((row["pred_col"], row["truth_col"]))
n_cells_rows = len(cells)

# every (set, line) with at least one valid item has a row in cells.csv: count the expected rows
expected = 0
for pop, lines in exp_rows.items():
    kgs = ("all", "single", "other") if pop == "mass_prim" else ("all",)
    for masks in ("gt", "sam"):
        for cap in ("T0", "T2", "T6"):
            for sens in ("ip", "v3b"):
                for kg in kgs:
                    sel = select(pop, masks, cap, sens, kg)
                    for pc, tc in lines:
                        if valid_pairs(sel, pc, tc):
                            expected += 1
cmp("number of rows of cells.csv", float(n_cells_rows), float(expected))

paired = read("paired.csv")
n_flag = 0
for row in paired:
    sel = select(row["population"], row["masks"], row["capture"], row["sensor"], row["kind_group"])
    ok = []
    for r in sel:
        a, b, t = fnum(r[row["refed_col"]]), fnum(r[row["ship_col"]]), fnum(r[row["truth_col"]])
        if all(math.isfinite(x) for x in (a, b, t)) and t > 0:
            ok.append((100.0 * abs(a - t) / t, 100.0 * abs(b - t) / t, r["family"]))
    lab = f"paired {row['population']}/{row['masks']}/{row['capture']}/{row['sensor']}/{row['kind_group']}/{row['quantity']}/{row['pair']}"
    cmp(lab + " n_items", float(len(ok)), float(row["n_items"]))
    cmp(lab + " n_families", float(len({f for _, _, f in ok})), float(row["n_families"]))
    mr, ms = median([x for x, _, _ in ok]), median([y for _, y, _ in ok])
    cmp(lab + " median_ape_refed", mr, float(row["median_ape_refed"]))
    cmp(lab + " median_ape_ship", ms, float(row["median_ape_ship"]))
    dm, md = mr - ms, median([x - y for x, y, _ in ok])
    cmp(lab + " diff_of_medians", dm, float(row["diff_of_medians"]))
    cmp(lab + " median_of_diffs", md, float(row["median_of_diffs"]))
    cmp(lab + " flag", 1.0, 1.0 if (("DISAGREE" if dm * md < 0 else "") == row["flag"]) else 0.0)
    n_flag += row["flag"] == "DISAGREE"

# item identities re-derived from the primitives
n_id = 0
for r in items:
    vp, vc, vs, vt = fnum(r["vol_plane"]), fnum(r["vol_carve"]), fnum(r["vol_stock"]), fnum(r["true_vol_ml"])
    cmp("vol_blend " + r["celltag"], math.exp(0.75 * math.log(max(vp, 1.0)) + 0.25 * math.log(max(vc, 1.0))), fnum(r["vol_blend"]))
    if r["pool_split"] == "test":                                    # held-out pool meshes: no truth, no mass, no kcal line
        n_id += 1
        for k in ("mass_true_g", "kcal_true", "density_true_g_ml", "mass_ship_gate", "mass_refed_stock", "mass_dens_alone", "kcal_lookup"):
            cmp(f"heldout blank {k}", 0.0 if r[k] == "" else 1.0, 0.0)
    if not r["in_mass_incl_suspect"]:
        continue
    mt, da = fnum(r["mass_true_g"]), fnum(r["mass_dens_alone"])
    cmp("density_true", mt / vt, fnum(r["density_true_g_ml"]))
    for p, v in (("stock", vs), ("carve", vc), ("plane", vp), ("blend", fnum(r["vol_blend"]))):
        cmp(f"refed = dens-alone x volume ratio ({p})", da * v / vt, fnum(r[f"mass_refed_{p}"]))
        cmp(f"volume alone = volume x true density ({p})", v * mt / vt, fnum(r[f"mass_vol_alone_{p}"]))
    cmp("refed carve = shipped carve", fnum(r["mass_ship_carve"]), fnum(r["mass_refed_carve"]))
    path = r["gate_path"]
    cmp("shipped gate = shipped path of the gate", fnum(r["mass_ship_carve"] if path == "carve" else r["mass_ship_plane"]), fnum(r["mass_ship_gate"]))
    if r["kcal_true"] != "":
        cmp("kcal_lookup", fnum(r["kcal_per100_shipped"]) * mt / 100.0, fnum(r["kcal_lookup"]))
    for q in ("ship_gate", "ship_carve", "ship_plane", "refed_stock", "refed_carve", "refed_plane", "refed_blend", "dens_alone"):
        cmp("kcal = mass x kcal per 100 g " + q, fnum(r["mass_" + q]) * fnum(r["kcal_per100_shipped"]) / 100.0, fnum(r["kcal_" + q]))
    if r["mass_suspect"] == "True" or r["pool_split"] not in ("train", "val"):
        cmp("primary flag", 0.0, 1.0 if r["in_mass_prim"] else 0.0) if r["mass_suspect"] == "True" else None

print(f"items.csv rows {len(items)}; cells.csv rows {n_cells_rows} (expected {expected}); paired.csv rows {len(paired)} ({n_flag} flagged DISAGREE); "
      f"held-out rows checked blank {n_id}")
print(f"checks {n_checked}, mismatches {n_bad}, largest absolute difference {worst:.3g} (tolerance {TOL:g} relative)")
for m in msgs:
    print(m)
sys.exit(1 if n_bad else 0)
