#!/usr/bin/env python3
"""r1_indep: independent check of stage 1 of track PAR/recon (docs/RECON_EXTENT.md).  Standard library only: nothing of pipeline/eval/par_recon_extent.py is imported or reused.

Run isolated:  run_py.sh scripti results/par_recon/scripts/r1_indep.py [<inputs dir>]     (writes results/par_recon/r1/indep.txt)

What it recomputes, from the item-level files of the module and from the committed input rows (checked against inputs.json):
 (A) every cell of cells.csv: the per-sensor median absolute percentage error, signed median, 90th percentile (linear interpolation), the item counts and the score
     (the worse sensor's median), from items_long.csv, with the subset rules of the cell (set without6, population ge20);
 (B) the identity of E0 with the true shape and MAIN's O_ext on every T0 cell of extent_rows.csv, and E0|raw of the module against ref:O_ext;
 (C) the leave-one-category-out constants of three estimators from scratch (E0 calibration constant, Eh_c constant offset, Eh Theil-Sen line, each with its calibration constant)
     and the volumes 'est|raw' / 'est|cal' of the true shape through them, against qb_constants.csv and items_long.csv;
 (D) the scan-side repair of the SAM 3D arms: factor, S_ext_new / S_fuse_new volumes and the 0.75 log-blends with plane closing for Eh_c and Eh, against qc_factors.csv and items_long.csv;
 (E) QA: the medians, the Theil-Sen line and the leave-one-category-out residual medians of the three descriptions, for every context, sensor and extent, against qa_lines.csv;
 (F) QD: median, p10, p90 and the share above 1 of S_fuse / S_ext per context and sensor, against qd_cells.csv;
 (G) QC2: the mesh-level and item-level medians of the oracle scale over the extent-step scale and the derived quantities, against qc2_cells.csv.
Not recomputed here: the bootstrap intervals (they are reproduced against MAIN's committed intervals by gate 3 of the module) and the Spearman correlations.
"""
import csv
import hashlib
import itertools
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
R1 = HERE.parent / "r1"
INP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/nate/data/foodseg_par/recon/r1/in")
OUT = R1 / "indep.txt"
SENSORS = ("ip", "v3b")
TOL = 1e-9
LINES = []


class Check:
    def __init__(self, name):
        self.name, self.n, self.bad, self.worst, self.first_bad = name, 0, 0, 0.0, []

    def cmp(self, mine, theirs, what="", tol=TOL, rel=False):
        self.n += 1
        d = abs(mine - theirs)
        if rel:
            d /= max(abs(theirs), 1e-300)
        self.worst = max(self.worst, d)
        if not d <= tol:
            self.bad += 1
            if len(self.first_bad) < 5:
                self.first_bad.append(f"{what}: mine {mine!r} theirs {theirs!r}")

    def true_(self, cond, what=""):
        self.n += 1
        if not cond:
            self.bad += 1
            if len(self.first_bad) < 5:
                self.first_bad.append(what)

    def report(self):
        LINES.append(f"CHECK {self.name}: {self.n} comparisons, {self.bad} mismatches, worst {'rel ' if self.worst else ''}{self.worst:.3e}")
        LINES.extend("   MISMATCH " + s for s in self.first_bad)
        return self.n, self.bad


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))


def pct(xs, q):
    x = sorted(xs)
    k = (len(x) - 1) * q / 100.0
    f = math.floor(k)
    c = min(f + 1, len(x) - 1)
    return x[f] + (x[c] - x[f]) * (k - f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def theil_sen(x, y):
    sl = [(y[j] - y[i]) / (x[j] - x[i]) for i, j in itertools.combinations(range(len(x)), 2) if x[j] != x[i]]
    b = statistics.median(sl)
    return statistics.median([yy - b * xx for xx, yy in zip(x, y)]), b


def main():
    totals = []
    # ---- inputs are the pinned files
    ck = Check("inputs: sha256 of every input file against inputs.json")
    rec = json.loads((R1 / "inputs.json").read_text())
    for name, info in rec["files"].items():
        ck.true_(sha256(INP / name) == info["sha256"], name)
    totals.append(ck.report())
    ext_rows = rd(INP / "extent_rows.csv")
    item_rows = rd(INP / "s3deasy_item_rows.csv")
    long_rows = rd(R1 / "items_long.csv")
    cells = rd(R1 / "cells.csv")
    cons = rd(R1 / "qb_constants.csv")
    facs = rd(R1 / "qc_factors.csv")

    # ---- (A) cells from the item-level file
    grp = defaultdict(list)
    for r in long_rows:
        grp[(r["capture"], r["masks"], r["rung"], r["config"])].append((r["sensor"], float(r["true_vol_ml"]), r["flagged"] == "True", float(r["volume_ml"])))
    ck = Check("A cells: median APE, signed median, p90, n, score recomputed from items_long.csv")
    for c in cells:
        rows = grp[(c["capture"], c["masks"], c["rung"], c["config"])]
        if c["set"] == "without6":
            rows = [r for r in rows if not r[2]]
        if c["pop"] == "ge20":
            rows = [r for r in rows if r[1] >= 20.0]
        meds = []
        for s in SENSORS:
            sel = [r for r in rows if r[0] == s]
            ape = [100.0 * abs(v - t) / t for _, t, _, v in sel]
            sg = [100.0 * (v - t) / t for _, t, _, v in sel]
            key = f"{c['capture']} {c['masks']} {c['rung']} {c['set']} {c['pop']} {c['config']} {s}"
            ck.cmp(len(sel), float(c[f"n_{s}"]), key + " n")
            ck.cmp(statistics.median(ape), float(c[f"median_{s}"]), key + " median")
            ck.cmp(statistics.median(sg), float(c[f"signed_{s}"]), key + " signed")
            ck.cmp(pct(ape, 90), float(c[f"p90_{s}"]), key + " p90")
            meds.append(statistics.median(ape))
        ck.cmp(max(meds), float(c["score"]), f"{c['capture']} {c['masks']} {c['rung']} {c['set']} {c['pop']} {c['config']} score")
    LINES.append(f"   cells checked: {len(cells)}")
    totals.append(ck.report())

    # ---- (B) E0 with the true shape = O_ext
    o_ext = {(r["scene"], r["sensor"], r["masks"], r["rung"]): float(r["volume_ml"]) for r in item_rows if r["arm"] == "O_ext"}
    ck = Check("B E0 with the true shape reproduces O_ext on every T0 cell (relative, tolerance 1e-6)")
    for r in ext_rows:
        if r["capture"] != "T0":
            continue
        s = math.sqrt((float(r["hP"]) / float(r["hM"])) * (float(r["LP"]) / float(r["LM"])))
        ck.cmp(float(r["true_vol_ml"]) * s ** 3, o_ext[(r["scene"], r["sensor"], r["masks"], r["rung"])], r["scene"] + r["sensor"] + r["masks"] + r["rung"], tol=1e-6, rel=True)
    totals.append(ck.report())
    lv = {(r["capture"], r["masks"], r["rung"], r["sensor"], r["scene"], r["config"]): float(r["volume_ml"]) for r in long_rows}
    ck = Check("B2 module's E0|raw equals ref:O_ext (relative, tolerance 1e-6: the committed O_ext has about 10 digits)")
    for (cap, masks, rung, sensor, scene, config), v in lv.items():
        if config == "E0|raw" and cap == "T0":
            ck.cmp(v, lv[(cap, masks, rung, sensor, scene, "ref:O_ext")], f"{masks} {rung} {sensor} {scene}", tol=1e-6, rel=True)
    totals.append(ck.report())

    # ---- (C) LOCO constants from scratch
    byctx = defaultdict(list)
    for r in ext_rows:
        byctx[(r["capture"], r["masks"], r["rung"], r["sensor"])].append(dict(scene=r["scene"], cat=r["category"], true=float(r["true_vol_ml"]), hP=1000 * float(r["hP"]), hM=1000 * float(r["hM"]),
                                                                              LP=1000 * float(r["LP"]), LM=1000 * float(r["LM"])))
    cdict = {(r["capture"], r["masks"], r["rung"], r["sensor"], r["scene"], r["est"]): r for r in cons}
    scratch = {}                                            # (ctx..., scene, est) -> (a, b, m, s3)
    ck = Check("C LOCO constants (a, b, calibration m, s^3) of E0, Eh_c, Eh from scratch against qb_constants.csv and the volumes of items_long.csv")
    for key, rows in byctx.items():
        cats = sorted({r["cat"] for r in rows})
        for est in ("E0", "Eh_c", "Eh"):
            for c in cats:
                tr = [r for r in rows if r["cat"] != c]
                te = [r for r in rows if r["cat"] == c]
                if est == "Eh":
                    a, b = theil_sen([r["hM"] for r in tr], [r["hP"] for r in tr])
                elif est == "Eh_c":
                    a, b = statistics.median([r["hP"] - r["hM"] for r in tr]), 1.0
                else:
                    a, b = float("nan"), float("nan")

                def s3(r):
                    hp = r["hP"] if est == "E0" else (r["hP"] - a) / b
                    return ((hp / r["hM"]) * (r["LP"] / r["LM"])) ** 1.5
                m = statistics.median([s3(r) for r in tr])
                for r in te:
                    sc = s3(r)
                    scratch[key + (r["scene"], est)] = (a, b, m, sc)
                    mod = cdict[key + (r["scene"], est)]
                    tag = f"{key} {r['scene']} {est}"
                    ck.cmp(m, float(mod["m_cal"]), tag + " m", tol=TOL, rel=True)
                    ck.cmp(sc, float(mod["s_cubed"]), tag + " s3", tol=TOL, rel=True)
                    if est != "E0":
                        ck.cmp(a, float(mod["a_mm"]), tag + " a", tol=TOL, rel=True)
                        ck.cmp(b, float(mod["b"]), tag + " b", tol=TOL, rel=True)
                    ck.cmp(r["true"] * sc, lv[key + (r["scene"], f"{est}|raw")], tag + " raw volume", tol=TOL, rel=True)
                    ck.cmp(r["true"] * sc / m, lv[key + (r["scene"], f"{est}|cal")], tag + " cal volume", tol=TOL, rel=True)
    totals.append(ck.report())

    # ---- (D) the scan-side repair of the SAM 3D arms
    fdict = {(r["capture"], r["masks"], r["rung"], r["sensor"], r["scene"], r["rep"]): r for r in facs}
    hP = {(r["capture"], r["masks"], r["rung"], r["sensor"], r["scene"]): 1000 * float(r["hP"]) for r in ext_rows}
    ck = Check("D S_ext_new / S_fuse_new = S arm x factor, factor from scratch (Eh_c, Eh; raw and cal), and the 0.75 log-blends with plane closing")
    for (cap, masks, rung, sensor, scene, est), (a, b, m, sc) in scratch.items():
        if cap != "T0" or est == "E0":
            continue
        fr = ((hP[(cap, masks, rung, sensor, scene)] - a) / b / hP[(cap, masks, rung, sensor, scene)]) ** 1.5
        tag = f"{masks} {rung} {sensor} {scene} {est}"
        mod = fdict[(cap, masks, rung, sensor, scene, est)]
        ck.cmp(fr, float(mod["factor_raw"]), tag + " factor_raw", rel=True)
        ck.cmp(fr / m, float(mod["factor_cal"]), tag + " factor_cal", rel=True)
        plane = lv[(cap, masks, rung, sensor, scene, "ref:plane|stock")]
        for arm in ("S_ext", "S_fuse"):
            base = lv[(cap, masks, rung, sensor, scene, "ref:" + arm)]
            for var, f in (("raw", fr), ("cal", fr / m)):
                new = base * f
                ck.cmp(new, lv[(cap, masks, rung, sensor, scene, f"{arm}[{est}|{var}]")], tag + f" {arm} {var}", rel=True)
                bl = math.exp(0.75 * math.log(max(plane, 1.0)) + 0.25 * math.log(max(new, 1.0)))
                ck.cmp(bl, lv[(cap, masks, rung, sensor, scene, f"{arm}[{est}|{var}]/w0.75")], tag + f" {arm} {var} blend", rel=True)
    totals.append(ck.report())

    # ---- (E) QA: lines, deficits and the leave-one-category-out spread of the three descriptions, from scratch
    ck = Check("E QA: median M, deficit, ratio, Theil-Sen line (a, b) and the LOCO median residuals of constant / ratio / line from scratch against qa_lines.csv")
    for r in rd(R1 / "qa_lines.csv"):
        rows = sorted(byctx[(r["capture"], r["masks"], r["rung"], r["sensor"])], key=lambda x: x["scene"])
        q = r["extent"]
        Mq = [1000 * float(e[q + "M"]) for e in sorted([e for e in ext_rows if (e["capture"], e["masks"], e["rung"], e["sensor"]) == (r["capture"], r["masks"], r["rung"], r["sensor"])], key=lambda e: e["scene"])]
        sub = sorted([e for e in ext_rows if (e["capture"], e["masks"], e["rung"], e["sensor"]) == (r["capture"], r["masks"], r["rung"], r["sensor"])], key=lambda e: e["scene"])
        Pq = [1000 * float(e[q + "P"]) for e in sub]
        cat = [e["category"] for e in sub]
        tag = f"{r['capture']} {r['masks']} {r['rung']} {r['sensor']} {q}"
        ck.cmp(statistics.median(Mq), float(r["med_M_mm"]), tag + " med M", rel=True)
        ck.cmp(statistics.median([m - p for m, p in zip(Mq, Pq)]), float(r["med_deficit_mm"]), tag + " med deficit", rel=True)
        ck.cmp(statistics.median([p / m for m, p in zip(Mq, Pq)]), float(r["med_ratio"]), tag + " med ratio", rel=True)
        a, b = theil_sen(Mq, Pq)
        ck.cmp(a, float(r["a_mm"]), tag + " a", rel=True)
        ck.cmp(b, float(r["b"]), tag + " b", rel=True)
        for kind in ("const", "ratio", "line"):
            res = []
            for c in sorted(set(cat)):
                tr = [k for k in range(len(cat)) if cat[k] != c]
                if kind == "const":
                    aa, bb = statistics.median([Pq[k] - Mq[k] for k in tr]), 1.0
                elif kind == "ratio":
                    aa, bb = 0.0, statistics.median([Pq[k] / Mq[k] for k in tr])
                else:
                    aa, bb = theil_sen([Mq[k] for k in tr], [Pq[k] for k in tr])
                res += [(abs(Pq[k] - (aa + bb * Mq[k])), 100 * abs(Pq[k] - (aa + bb * Mq[k])) / Mq[k]) for k in range(len(cat)) if cat[k] == c]
            ck.cmp(statistics.median([x for x, _ in res]), float(r[f"loco_abs_mm_{kind}"]), tag + f" loco abs {kind}", rel=True)
            ck.cmp(statistics.median([y for _, y in res]), float(r[f"loco_rel_pct_{kind}"]), tag + f" loco rel {kind}", rel=True)
    totals.append(ck.report())

    # ---- (F) QD: S_fuse / S_ext per item, from MAIN's rows
    iv = {(r["scene"], r["sensor"], r["masks"], r["rung"], r["arm"]): float(r["volume_ml"]) for r in item_rows if r["arm"] in ("S_ext", "S_fuse")}
    ck = Check("F QD: median, p10, p90 and the share above 1 of S_fuse / S_ext per context and sensor (group all) against qd_cells.csv")
    for r in rd(R1 / "qd_cells.csv"):
        if r["group"] != "all":
            continue
        scenes = sorted({k[0] for k in iv})
        ratio = [iv[(s, r["sensor"], r["masks"], r["rung"], "S_fuse")] / iv[(s, r["sensor"], r["masks"], r["rung"], "S_ext")] for s in scenes]
        tag = f"{r['masks']} {r['rung']} {r['sensor']}"
        ck.cmp(statistics.median(ratio), float(r["median"]), tag + " median", rel=True)
        ck.cmp(pct(ratio, 10), float(r["p10"]), tag + " p10", rel=True)
        ck.cmp(pct(ratio, 90), float(r["p90"]), tag + " p90", rel=True)
        ck.cmp(sum(1 for x in ratio if x > 1) / len(ratio), float(r["share_above_1"]), tag + " share", rel=True)
    totals.append(ck.report())

    # ---- (G) QC2: oracle scale over extent-step scale, per mesh and per item, from the placement rows
    s_true = {(r["scene"], r["sensor"], r["masks"]): float(r["s_ext"]) for r in ext_rows if r["capture"] == "T0" and r["rung"] == "B"}
    plc = [r for r in rd(INP / "placement_rows.csv") if r["placement"] == "e0"]
    ck = Check("G QC2: mesh and item medians of s_o / s_m, q = (s_o / s_m) s_ext_true, mu = ext_scale_rel / s_ext_true from scratch against qc2_cells.csv")
    for r in rd(R1 / "qc2_cells.csv"):
        sel = [p for p in plc if p["masks"] == r["masks"] and p["sensor"] == r["sensor"]]
        by = defaultdict(list)
        for p in sel:
            by[p["scene"]].append((float(p["scale_ratio"]), float(p["scale_ratio_pose"]) / float(p["scale_ratio"])))
        sc = sorted(by)
        it_ratio = [statistics.median([a for a, _ in by[s]]) for s in sc]
        it_esr = [statistics.median([e for _, e in by[s]]) for s in sc]
        st = [s_true[(s, r["sensor"], r["masks"])] for s in sc]
        tag = f"{r['masks']} {r['sensor']}"
        ck.cmp(len(sel), float(r["n_meshes"]), tag + " n meshes")
        ck.cmp(pct([float(p["scale_ratio"]) for p in sel], 50), float(r["mesh_p50"]), tag + " mesh p50", rel=True)
        ck.cmp(statistics.median(it_ratio), float(r["oracle_over_extent_median"]), tag + " item median ratio", rel=True)
        ck.cmp(statistics.median([a * t for a, t in zip(it_ratio, st)]), float(r["q_mesh_side_median"]), tag + " q median", rel=True)
        ck.cmp(pct([a * t for a, t in zip(it_ratio, st)], 25), float(r["q_mesh_side_p25"]), tag + " q p25", rel=True)
        ck.cmp(pct([a * t for a, t in zip(it_ratio, st)], 75), float(r["q_mesh_side_p75"]), tag + " q p75", rel=True)
        ck.cmp(statistics.median([e / t for e, t in zip(it_esr, st)]), float(r["mu_ext_over_true_median"]), tag + " mu median", rel=True)
        ck.cmp(statistics.median([1.0 / t for t in st]), float(r["inv_s_ext_true_median"]), tag + " 1/s median", rel=True)
    totals.append(ck.report())

    n = sum(t[0] for t in totals)
    bad = sum(t[1] for t in totals)
    LINES.append(f"RESULT: {n} comparisons in {len(totals)} checks, {bad} mismatches")
    OUT.write_text("\n".join(LINES) + "\n")
    print(LINES[-1])
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
