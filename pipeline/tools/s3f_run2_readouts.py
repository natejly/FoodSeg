"""s3f_run2_readouts: the truth-free read-outs of RUN 2 against RUN 1 of the DEV fits (docs/S3D_FIT.md A4 item 7 and A4.1 item 1), from the cell files alone.

    PYTHONPATH=pipeline:. python3 -m tools.s3f_run2_readouts --run2 $W/fits_run2 --run1 $W/fits --root /home/nate/data/foodseg_main/mirror
        [--gates results/s3dfit/stage2/fit_gates_run2.json] [--split results/voldial/easy_split_v2.tsv] [--pass-csv results/s3dfit/stage2/shape_input_dev_pass.csv]
        [--manifest2 results/s3dfit/stage2/run2_cells_manifest.csv] [--manifest1 results/s3dfit/stage2/run1_cells_manifest.csv]
        [--out results/s3dfit/stage2/run2_readouts.json] [--cells-csv results/s3dfit/stage2/run2_vs_run1_cells.csv] [--category-csv results/s3dfit/stage2/run2_inflation_by_category.csv]

NOTHING IS SCORED here and no truth file is opened: every volume is a FITTED volume (a composition of a fit, or the volume of the cached solid under the fit's placement), never compared with a true one.  The categories come from
the DEV rows of the split file (labels only, as in `eval.s3f_gates2b.category_map`).

What it writes (all numbers quartile method: numpy percentile, linear):
  * R7 and R8, run 2 over run 1 per cell: for every composition and the placed solid, the ratio of the median over the views that BOTH runs fitted (the definition of `eval.s3f_gates2b.run2_readouts`), n, min, q1, median, q3, max,
    p5, p95, the median's percentage lower, the share of cells lower, and whether the median lies in the planner's 2 to 6 % (A4 item 7: HELD or FAILED, mechanically).
  * the do-no-harm flag: the rate per fit and run (A4 item 7: below half in run 2), per sensor, the flag recomputed from the recorded diagnostics with the library's own thresholds (stored against recomputed), the share of
    views on which each condition fires (median residual, volume outside C, S_sil, failure), the distribution of the three diagnostics, and the paired change on the views both runs fitted.
  * A4.1 item 1: E0i's volume (placed solid and compositions) in run 2 over run 1 per cell, and E0i's extent scale over E0's per view and per cell, in both runs (run 1's E0i is on the raw mesh).
  * inflation: a view of R7 / R8 INFLATES when the placed solid (the cached solid's volume times |det A| of the fit's placement, the volume of the gate's `placed_solid`) is above 3 times the placed solid of E0 on the same view,
    i.e. |det A_fit| > 3 |det A_E0| (the same solid under both placements); counted per category, in run 1 and run 2, on the views both runs fitted; the thresholds 2 and 5 are counted too.
  * checks: every cell file against its manifest (sha256), E0 of run 2 against run 1 (same code on the raw mesh: expected identical), the construction of every view against the local validity pass (shape_input_dev_pass.csv),
    the convention of the placed solid for E0 against E0's own volume, and (with --gates) every number that the gate record also holds, reproduced here by this independent code (exit code 1 if any differs).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

COMPS = ("V_close", "V_tight", "V_mesh", "V_sil", "V_close_unclipped")
FITS = ("R7", "R8")
EXPECT_LOWER_PCT = (2.0, 6.0)          # A4 item 7: the fitted volumes of R7 and R8 in run 2 are lower than in run 1 by 2 to 6 % in the median over cells
EXPECT_DNH_BELOW = 0.5                 # A4 item 7: the do-no-harm flag fires on fewer than half of the SAM views in run 2
INFLATE = (3.0, 2.0, 5.0)              # the first is the definition, the others are counted for robustness
DNH = {"res_mm": 3.0, "frac_out": 0.15, "s_sil": 0.95}   # replaced by the library's own constants in `library_thresholds()` when it can be imported


def library_thresholds() -> dict:
    try:
        from eval import s3dfit_fit as FIT
        return {"res_mm": float(FIT.DNH_MAX_RES_MM), "frac_out": float(FIT.DNH_MAX_OUT), "s_sil": float(FIT.DNH_MIN_S_SIL), "source": "eval.s3dfit_fit"}
    except Exception as e:                                # pragma: no cover - the constants above are the frozen values
        return {**DNH, "source": f"module defaults (library not importable: {type(e).__name__})"}


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_cells(folder) -> dict:
    """{(celltag, scene): the cell file's dict} of a run's folder."""
    out = {}
    for p in sorted(Path(folder, "cells").glob("*/*.json")):
        d = json.loads(p.read_text())
        out[(d["celltag"], d["scene"])] = d
    return out


def good(r) -> bool:
    return isinstance(r, dict) and "A" in r


def det_abs(r) -> float:
    return abs(float(np.linalg.det(np.asarray(r["A"], float))))


def finite(x) -> bool:
    return x is not None and np.isfinite(x)


def dist(x) -> dict:
    a = np.asarray([float(v) for v in x if finite(v)], float)
    if not len(a):
        return {"n": 0, "min": None, "q1": None, "median": None, "q3": None, "max": None, "p5": None, "p95": None}
    q = np.percentile(a, [0, 5, 25, 50, 75, 95, 100])
    return {"n": int(len(a)), "min": float(q[0]), "q1": float(q[2]), "median": float(q[3]), "q3": float(q[4]), "max": float(q[6]), "p5": float(q[1]), "p95": float(q[5])}


def solid_volumes(recs_list, root) -> dict:
    """{mesh key: the cached solid's volume in local units^3} from the solid caches of the mirror (no mesh is opened)."""
    d = Path(root) / "s3dfit" / "solidcache"
    vol: dict = {}
    for recs in recs_list:
        for rec in recs.values():
            for v in rec["views"].values():
                k = v.get("mesh_key") if isinstance(v, dict) else None
                if k is not None and k not in vol and (d / f"{k}.npz").exists():
                    vol[k] = float(np.load(d / f"{k}.npz")["vol"])
    return vol


def placed_solid(v: dict, name: str, vol: dict):
    vl = vol.get(v.get("mesh_key"))
    return None if vl is None else vl * det_abs(v[name]) * 1e6


def common_views(r2: dict, r1: dict, fit: str, exclude_failed: bool = False) -> list:
    """Frame ids on which both runs have a fit record of `fit` (a record with a placement; with exclude_failed also not marked failed in either run)."""
    out = []
    for f, v in r2["views"].items():
        w = r1["views"].get(f)
        if not (isinstance(v, dict) and isinstance(w, dict) and good(v.get(fit)) and good(w.get(fit))):
            continue
        if exclude_failed and (v[fit].get("failed") or w[fit].get("failed")):
            continue
        out.append(f)
    return out


def median_ratio(a, b):
    a = [x for x in a if finite(x)]
    b = [x for x in b if finite(x)]
    return float(np.median(a) / np.median(b)) if a and b and np.median(b) != 0 else None


def per_cell_ratio(recs2: dict, recs1: dict, fit: str, value, exclude_failed: bool = False) -> dict:
    """{cell: median over the common views of value(run 2) / median of value(run 1)}; `value(view, fit)` is a number or None."""
    out = {}
    for key, r2 in recs2.items():
        r1 = recs1.get(key)
        if r1 is None:
            continue
        cv = common_views(r2, r1, fit, exclude_failed)
        q = median_ratio([value(r2["views"][f], fit) for f in cv], [value(r1["views"][f], fit) for f in cv])
        if q is not None:
            out[key] = q
    return out


def summarize_ratios(per_cell: dict) -> dict:
    qs = list(per_cell.values())
    d = dist(qs)
    low = None if d["median"] is None else 100.0 * (1.0 - d["median"])
    return {**d, "lower_by_pct_median": low, "share_cells_lower": (sum(1 for q in qs if q < 1.0) / len(qs)) if qs else None,
            "median_lower_in_planner_band": None if low is None else bool(EXPECT_LOWER_PCT[0] <= low <= EXPECT_LOWER_PCT[1])}


def comp_value(c):
    return lambda v, fit: (v[fit].get("comps") or {}).get(c)


def dnh_conditions(r: dict, thr: dict) -> dict:
    """The conditions of the frozen rule (`eval.s3dfit_fit.do_no_harm` or failed) from a fit record's own diagnostics."""
    res, out, sil = r.get("res_med_mm"), r.get("frac_out"), r.get("s_sil")
    c = {"failed_or_nonfinite": bool(r.get("failed") or not finite(res) or not finite(out)),
         "res_med_above": bool(finite(res) and res > thr["res_mm"]), "frac_out_above": bool(finite(out) and out > thr["frac_out"]),
         "s_sil_below": bool(finite(sil) and sil < thr["s_sil"])}
    c["flag"] = bool(c["failed_or_nonfinite"] or c["res_med_above"] or c["frac_out_above"] or c["s_sil_below"])
    return c


def dnh_block(recs: dict, fit: str, thr: dict, rule: bool = True) -> dict:
    n = flagged = mism = only_sil = 0
    cond = {k: 0 for k in ("failed_or_nonfinite", "res_med_above", "frac_out_above", "s_sil_below")}
    diag = {"res_med_mm": [], "frac_out": [], "s_sil": []}
    by_sensor: dict = {}
    for rec in recs.values():
        for v in rec["views"].values():
            r = v.get(fit) if isinstance(v, dict) else None
            if not good(r):
                continue
            n += 1
            flagged += int(bool(r["dnh"]))
            s = by_sensor.setdefault(rec["sensor"], {"n": 0, "flagged": 0})
            s["n"] += 1
            s["flagged"] += int(bool(r["dnh"]))
            if rule:
                c = dnh_conditions(r, thr)
                mism += int(c["flag"] != bool(r["dnh"]))
                for k in cond:
                    cond[k] += int(c[k])
                only_sil += int(c["s_sil_below"] and not (c["failed_or_nonfinite"] or c["res_med_above"] or c["frac_out_above"]))
            for k in diag:
                diag[k].append(r.get(k))
    out = {"n": n, "flagged": flagged, "rate": flagged / n if n else None, "by_sensor": {k: {**s, "rate": s["flagged"] / s["n"]} for k, s in sorted(by_sensor.items())}}
    if rule:
        out.update({"recomputed_flag_mismatches": mism, "views_where_condition_fires": cond, "share_where_condition_fires": {k: v / n for k, v in cond.items()} if n else None,
                    "flagged_only_by_s_sil": only_sil, "diagnostics": {k: dist(v) for k, v in diag.items()}})
    return out


def dnh_pairs(recs2: dict, recs1: dict, fit: str) -> dict:
    c = {"flagged_both": 0, "flagged_run1_only": 0, "flagged_run2_only": 0, "flagged_neither": 0}
    for key, r2 in recs2.items():
        r1 = recs1.get(key)
        if r1 is None:
            continue
        for f in common_views(r2, r1, fit):
            a, b = bool(r1["views"][f][fit]["dnh"]), bool(r2["views"][f][fit]["dnh"])
            c["flagged_both" if a and b else "flagged_run1_only" if a else "flagged_run2_only" if b else "flagged_neither"] += 1
    return c


def inflation_factors(recs: dict, fit: str) -> list:
    """(cell, frame, factor, flagged) of every view with a placement of E0 and of `fit`: factor = |det A_fit| / |det A_E0| = placed solid of the fit over the placed solid of E0 (the same cached solid)."""
    out = []
    for key, rec in recs.items():
        for f, v in rec["views"].items():
            if isinstance(v, dict) and good(v.get("E0")) and good(v.get(fit)):
                d0 = det_abs(v["E0"])
                if d0 > 0:
                    out.append((key, f, det_abs(v[fit]) / d0, bool(v[fit].get("dnh"))))
    return out


def inflation_tables(recs2: dict, recs1: dict, cats: dict) -> dict:
    """Counts of inflating views per fit and category on the views both runs fitted (and over all views of each run), the paired change, the factor distribution."""
    out: dict = {}
    for fit in FITS:
        f2 = {(k, f): (x, d) for k, f, x, d in inflation_factors(recs2, fit)}
        f1 = {(k, f): (x, d) for k, f, x, d in inflation_factors(recs1, fit)}
        common = sorted(set(f2) & set(f1))
        res: dict = {"views_run1": len(f1), "views_run2": len(f2), "views_common": len(common), "factor_run1": dist([x for x, _ in f1.values()]), "factor_run2": dist([x for x, _ in f2.values()])}
        for thr in INFLATE:
            a1 = sum(1 for x, _ in f1.values() if x > thr)
            a2 = sum(1 for x, _ in f2.values() if x > thr)
            both = sum(1 for k in common if f1[k][0] > thr and f2[k][0] > thr)
            o1 = sum(1 for k in common if f1[k][0] > thr and not f2[k][0] > thr)
            o2 = sum(1 for k in common if f2[k][0] > thr and not f1[k][0] > thr)
            c1, c2 = sum(1 for k in common if f1[k][0] > thr), sum(1 for k in common if f2[k][0] > thr)
            fl2 = sum(1 for k in common if f2[k][0] > thr and f2[k][1])
            res[f"inflating_above_{thr:g}"] = {"all_views_run1": a1, "all_views_run2": a2, "common_run1": c1, "common_run2": c2, "common_both": both, "common_run1_only": o1, "common_run2_only": o2,
                                               "common_neither": len(common) - both - o1 - o2, "run2_of_them_flagged_dnh": fl2}
        cells1, cells2 = {k[0] for k in common if f1[k][0] > INFLATE[0]}, {k[0] for k in common if f2[k][0] > INFLATE[0]}
        res["cells_with_an_inflating_view_common"] = {"run1": len(cells1), "run2": len(cells2), "cells": len({k[0] for k in common})}
        out[fit] = res
    by_cat: dict = {}
    for fit in FITS:
        f2 = {(k, f): x for k, f, x, _ in inflation_factors(recs2, fit)}
        f1 = {(k, f): x for k, f, x, _ in inflation_factors(recs1, fit)}
        for k in sorted(set(f2) & set(f1)):
            cat = cats.get(k[0][1], "?")
            row = by_cat.setdefault(cat, {"category": cat, "scenes": set(), "common_views_R7": 0, "common_views_R8": 0, "R7_run1": 0, "R7_run2": 0, "R8_run1": 0, "R8_run2": 0})
            row["scenes"].add(k[0][1])
            row[f"common_views_{fit}"] += 1
            row[f"{fit}_run1"] += int(f1[k] > INFLATE[0])
            row[f"{fit}_run2"] += int(f2[k] > INFLATE[0])
    out["by_category"] = [{**{k: v for k, v in r.items() if k != "scenes"}, "n_scenes": len(r["scenes"])} for _, r in sorted(by_cat.items())]
    return out


def extent_blocks(recs2: dict, recs1: dict) -> dict:
    """E0i's extent scale over E0's (info.s_ext of E0i / of E0, per view) and its distribution per view and per cell, in both runs."""
    out: dict = {}
    for tag, recs in (("run2", recs2), ("run1", recs1)):
        ratios, per_cell, worst = [], {}, (0.0, None)
        for key, rec in recs.items():
            rs = []
            for f, v in rec["views"].items():
                if not (isinstance(v, dict) and good(v.get("E0i")) and "E0" in v):
                    continue
                a, b = (v["E0i"].get("info") or {}).get("s_ext"), (v["E0"].get("info") or {}).get("s_ext")
                if finite(a) and finite(b) and b:
                    q = float(a) / float(b)
                    rs.append(q)
                    ratios.append(q)
                    if abs(q - 1.0) > worst[0]:
                        worst = (abs(q - 1.0), (key[0], key[1], f, q))
            if rs:
                per_cell[key] = float(np.median(rs))
        out[tag] = {"ratio_per_view": dist(ratios), "abs_relative_difference_per_view": dist([abs(q - 1.0) for q in ratios]), "ratio_median_per_cell": dist(list(per_cell.values())),
                    "views_identical_to_E0": int(sum(1 for q in ratios if q == 1.0)), "views": len(ratios), "largest_difference_view": None if worst[1] is None else
                    {"celltag": worst[1][0], "scene": worst[1][1], "frame": worst[1][2], "ratio": worst[1][3]}}
        out[tag]["_per_cell"] = per_cell
    return out


def e0_identity(recs2: dict, recs1: dict) -> dict:
    """E0 of run 2 against run 1 on the views both have (the same frozen code on the raw mesh; expected identical)."""
    n = differing = 0
    worst = 0.0
    for key, r2 in recs2.items():
        r1 = recs1.get(key)
        if r1 is None:
            continue
        for f, v in r2["views"].items():
            w = r1["views"].get(f)
            if not (isinstance(v, dict) and isinstance(w, dict) and "E0" in v and "E0" in w):
                continue
            n += 1
            d = 0.0
            for k in ("A", "t"):
                d = max(d, float(np.max(np.abs(np.asarray(v["E0"][k], float) - np.asarray(w["E0"][k], float)))))
            for k, x in (v["E0"].get("info") or {}).items():
                y = (w["E0"].get("info") or {}).get(k)
                if finite(x) and finite(y):
                    d = max(d, abs(float(x) - float(y)))
            d = max(d, abs(float(v["E0"]["s_sil"]) - float(w["E0"]["s_sil"])) if finite(v["E0"].get("s_sil")) and finite(w["E0"].get("s_sil")) else 0.0)
            differing += int(d > 0.0)
            worst = max(worst, d)
    return {"views_compared": n, "views_with_any_difference": differing, "largest_absolute_difference": worst}


def pass_check(recs2: dict, pass_csv) -> dict:
    """The construction of every view in the cell files (cluster, python 3.12) against the local validity pass over the same meshes (shape_input_dev_pass.csv, python 3.10)."""
    rows = {r["key"]: r for r in csv.DictReader(open(pass_csv))}
    n = missing = valid_diff = branch_diff = 0
    dr = dres = dlev = 0.0
    for rec in recs2.values():
        for v in rec["views"].values():
            si = v.get("shape_input") if isinstance(v, dict) else None
            if not isinstance(si, dict):
                continue
            n += 1
            r = rows.get(v.get("mesh_key"))
            if r is None:
                missing += 1
                continue
            valid_diff += int(bool(si["valid"]) != (r["valid"] == "True"))
            branch_diff += int(si.get("branch") != r["branch"])
            dr = max(dr, abs(float(si["ratio"]) - float(r["ratio"])))
            if finite(si.get("rescale")) and r["rescale"] not in ("", "nan"):
                dres = max(dres, abs(float(si["rescale"]) - float(r["rescale"])))
            if finite(si.get("level")) and r["level"] not in ("", "nan"):
                dlev = max(dlev, abs(float(si["level"]) - float(r["level"])))
    return {"views": n, "mesh_key_not_in_the_pass": missing, "valid_flag_differs": valid_diff, "branch_differs": branch_diff, "largest_ratio_difference": dr, "largest_rescale_difference": dres, "largest_level_difference": dlev}


def e0_convention(recs: dict, vol: dict) -> dict:
    """The placed solid of E0 (cached solid volume times |det A| times 1e6) against E0's own volume info.v_ext_ml: the convention of the placed solid used above."""
    rel = []
    for rec in recs.values():
        for v in rec["views"].values():
            if isinstance(v, dict) and good(v.get("E0")):
                p, e = placed_solid(v, "E0", vol), (v["E0"].get("info") or {}).get("v_ext_ml")
                if finite(p) and finite(e) and e:
                    rel.append(abs(p - e) / abs(e))
    return {"views": len(rel), "relative_difference": dist(rel)}


def manifest_check(folder, manifest) -> dict:
    rows = list(csv.DictReader(open(manifest, newline="")))
    bad = missing = 0
    for r in rows:
        p = Path(folder, "cells", r["celltag"], f"{r['scene']}.json")
        if not p.is_file():
            missing += 1
        elif p.stat().st_size != int(r["bytes"]) or sha256_of(p) != r["sha256"]:
            bad += 1
    files = len(list(Path(folder, "cells").glob("*/*.json")))
    return {"manifest": str(manifest), "manifest_sha256": sha256_of(manifest), "rows": len(rows), "files_in_folder": files, "missing": missing, "size_or_sha256_differs": bad, "ok": bool(not bad and not missing and files == len(rows))}


def category_map(split) -> dict:
    import pandas as pd
    d = pd.read_csv(split, sep="\t")
    d = d[d["split"] == "DEV"]
    return dict(zip(d["scene_id"], d["category"]))


def compare_with_gates(res: dict, gates_path) -> dict:
    """Every number of the gate record's `readouts` that this code also computes, reproduced here (absolute differences; the gate module is not imported)."""
    g = json.loads(Path(gates_path).read_text())["run2"]["readouts"]
    worst, n, bad = 0.0, 0, []

    def cmp(a, b, what):
        nonlocal worst, n
        if a is None and b is None:
            return
        n += 1
        d = float("inf") if (a is None or b is None) else abs(float(a) - float(b))
        worst = max(worst, d if np.isfinite(d) else 1e9)
        if not d <= 1e-12:
            bad.append(f"{what}: {a} against {b}")

    for fit in FITS:
        for c in (*COMPS, "placed_solid"):
            mine, theirs = res["run2_over_run1_per_cell"][fit][c], g["run2_over_run1_per_cell"][fit][c]
            for k in ("n", "median", "p5", "p95", "lower_by_pct_median", "share_cells_lower"):
                cmp(mine[k], theirs[k], f"{fit}.{c}.{k}")
        cmp(int(res["run2_over_run1_per_cell"][fit]["placed_solid"]["median_lower_in_planner_band"]), int(g["run2_over_run1_per_cell"][fit]["within_expected_lower_pct"]), f"{fit}.within_expected_lower_pct")
        for key, theirs in ((fit, g["do_no_harm_rate"][fit]),):
            for tag in ("run2", "run1"):
                cmp(res["do_no_harm"][tag][fit]["n"], theirs[tag]["n"], f"dnh {fit} {tag} n")
                cmp(res["do_no_harm"][tag][fit]["flagged"], theirs[tag]["flagged"], f"dnh {fit} {tag} flagged")
        for s in ("ip", "v3b"):
            for tag in ("run2", "run1"):
                cmp(res["do_no_harm"][tag][fit]["by_sensor"][s]["flagged"], g["do_no_harm_rate"][f"{fit}|{s}"][tag]["flagged"], f"dnh {fit}|{s} {tag} flagged")
    mine = res["e0i_extent_scale_over_e0"]["run2"]["abs_relative_difference_per_view"]
    theirs = g["e0i_extent_step_on_the_corrected_shape_against_e0"]["relative_difference_of_s_ext"]
    for k in ("n", "median", "p5", "p95", "max"):
        cmp(mine[k], theirs[k], f"e0i extent {k}")
    return {"gate_record": str(gates_path), "gate_record_sha256": sha256_of(gates_path), "numbers_compared": n, "largest_absolute_difference": worst, "mismatches": bad[:20], "ok": bool(not bad)}


def readouts(recs2: dict, recs1: dict, vol: dict, cats: dict, thr: dict) -> dict:
    res: dict = {"expectation_A4_item7": {"lower_by_pct_in_the_median_over_cells": list(EXPECT_LOWER_PCT), "do_no_harm_below": EXPECT_DNH_BELOW}, "thresholds_do_no_harm": thr}
    cells_tbl: dict = {}
    res["run2_over_run1_per_cell"] = {}
    for fit in FITS:
        res["run2_over_run1_per_cell"][fit] = {}
        for c in (*COMPS, "placed_solid"):
            value = (lambda v, ft: placed_solid(v, ft, vol)) if c == "placed_solid" else comp_value(c)
            pc = per_cell_ratio(recs2, recs1, fit, value)
            res["run2_over_run1_per_cell"][fit][c] = summarize_ratios(pc)
            for k, q in pc.items():
                cells_tbl.setdefault(k, {})[f"{fit}_{c}"] = q
    res["do_no_harm"] = {"run2": {}, "run1": {}}
    for tag, recs in (("run2", recs2), ("run1", recs1)):
        for fit in FITS:
            res["do_no_harm"][tag][fit] = dnh_block(recs, fit, thr)
        res["do_no_harm"][tag]["E0i"] = dnh_block(recs, "E0i", thr, rule=False)
    res["do_no_harm"]["paired_common_views"] = {fit: dnh_pairs(recs2, recs1, fit) for fit in (*FITS, "E0i")}
    for fit in FITS:
        r2 = res["do_no_harm"]["run2"][fit]["rate"]
        res["do_no_harm"][f"{fit}_run2_below_half"] = None if r2 is None else bool(r2 < EXPECT_DNH_BELOW)
    res["e0i_over_run1_per_cell"] = {"all_common_views": {}, "views_where_neither_run_failed": {}}
    for label, ex in (("all_common_views", False), ("views_where_neither_run_failed", True)):
        for c in ("placed_solid", *COMPS[:4]):
            value = (lambda v, ft: placed_solid(v, ft, vol)) if c == "placed_solid" else comp_value(c)
            pc = per_cell_ratio(recs2, recs1, "E0i", value, exclude_failed=ex)
            res["e0i_over_run1_per_cell"][label][c] = {k: v for k, v in summarize_ratios(pc).items() if k != "median_lower_in_planner_band"}
            if not ex:
                for k, q in pc.items():
                    cells_tbl.setdefault(k, {})[f"E0i_{c}"] = q
    ext = extent_blocks(recs2, recs1)
    for tag in ("run2", "run1"):
        for k, q in ext[tag].pop("_per_cell").items():
            cells_tbl.setdefault(k, {})[f"E0i_extent_over_E0_{tag}"] = q
    res["e0i_extent_scale_over_e0"] = ext
    res["inflation"] = inflation_tables(recs2, recs1, cats)
    res["_cells_table"] = cells_tbl
    return res


def write_cells_csv(path, cells_tbl: dict, cats: dict) -> None:
    cols = sorted({c for row in cells_tbl.values() for c in row})
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["celltag", "scene", "category", *cols])
        for k in sorted(cells_tbl):
            w.writerow([k[0], k[1], cats.get(k[1], ""), *[("" if cells_tbl[k].get(c) is None else repr(float(cells_tbl[k][c]))) for c in cols]])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run2", type=Path, required=True)
    ap.add_argument("--run1", type=Path, required=True)
    ap.add_argument("--root", type=Path, required=True, help="the mirror (solid caches under s3dfit/solidcache)")
    ap.add_argument("--gates", type=Path, default=None)
    ap.add_argument("--split", type=Path, default=Path("results/voldial/easy_split_v2.tsv"))
    ap.add_argument("--pass-csv", type=Path, default=Path("results/s3dfit/stage2/shape_input_dev_pass.csv"))
    ap.add_argument("--manifest2", type=Path, default=None)
    ap.add_argument("--manifest1", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cells-csv", type=Path, default=None)
    ap.add_argument("--category-csv", type=Path, default=None)
    a = ap.parse_args(argv)
    recs2, recs1 = load_cells(a.run2), load_cells(a.run1)
    vol = solid_volumes([recs2, recs1], a.root)
    cats = category_map(a.split)
    thr = library_thresholds()
    res = readouts(recs2, recs1, vol, cats, thr)
    tbl = res.pop("_cells_table")
    res["checks"] = {"cells": {"run2": len(recs2), "run1": len(recs1)}, "views": {"run2_with_E0": sum(1 for r in recs2.values() for v in r["views"].values() if isinstance(v, dict) and "E0" in v),
                                                                                     "run1_with_E0": sum(1 for r in recs1.values() for v in r["views"].values() if isinstance(v, dict) and "E0" in v)},
                     "solid_volumes_found": len(vol), "e0_run2_against_run1": e0_identity(recs2, recs1), "placed_solid_convention_E0_run2": e0_convention(recs2, vol), "placed_solid_convention_E0_run1": e0_convention(recs1, vol)}
    if a.pass_csv.is_file():
        res["checks"]["construction_against_local_pass"] = {**pass_check(recs2, a.pass_csv), "pass_csv_sha256": sha256_of(a.pass_csv)}
    for tag, folder, man in (("run2", a.run2, a.manifest2), ("run1", a.run1, a.manifest1)):
        if man is not None:
            res["checks"][f"manifest_{tag}"] = manifest_check(folder, man)
    ok = True
    if a.gates is not None:
        res["checks"]["reproduces_gate_record"] = compare_with_gates(res, a.gates)
        ok = bool(res["checks"]["reproduces_gate_record"]["ok"])
    res["inputs"] = {"run2": str(a.run2), "run1": str(a.run1), "split": str(a.split), "split_rows_used": "DEV rows, scene -> category only", "module": str(Path(__file__).name), "module_sha256": sha256_of(__file__),
                     "quartiles": "numpy percentile, linear interpolation", "nothing_scored": True}
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    if a.cells_csv:
        write_cells_csv(a.cells_csv, tbl, cats)
    if a.category_csv:
        rows = res["inflation"]["by_category"]
        with open(a.category_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"read-outs written to {a.out}; reproduces the gate record: {res['checks'].get('reproduces_gate_record', {}).get('ok')}; manifests ok: "
          f"{[res['checks'][k]['ok'] for k in ('manifest_run2', 'manifest_run1') if k in res['checks']]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
