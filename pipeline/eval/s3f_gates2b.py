"""s3f_gates2b: the TRUTH-FREE gates of the DEV fits of stage 2b of track MAIN/s3dfit (docs/S3D_FIT.md 0.13 (i); the planner's extra gate for the double wall of SAM 3D's meshes, 2026-12-06), built from the cell JSONs
of `eval.s3f_fitrun`.  They read counts, flags, finiteness, run times and ratios of two volumes of the SAME placed shape; no truth volume is joined, no error of a fitted volume is computed, no arm is compared with
another, no plot is made.

    PYTHONPATH=pipeline:. python3 -m eval.s3f_gates2b --out DIR [--cells results/s3dfit/stage2/cells_dev_fit.tsv] [--root MIRROR] [--item-rows results/s3deasy/item_rows.csv]
                                                       [--rows-out results/s3dfit/stage2] [--gate-summary results/s3dfit/stage2/gate_summary_2b.json] [--workers 16] [--gates-name fit_gates.json] [--label TEXT]

The base gates are `eval.s3f_rows.gates` (unchanged: every cell present, no error file, one specification hash, same frame, clean receipts, identities I1 to I4, usable meshes, library against native volumes).  This
module adds, under the key `stage2b_extra` of the same `fit_gates.json`:
  completeness   per cell the views and, per usable view, E0 / E0i / R7 / R8 present without an error record; TRUE x FIT: three seeds, each with E0i / R7 / R8 (counts; expected totals)
  flags          the do-no-harm flag of every fit recomputed from the row's OWN diagnostics (res_med_mm, frac_out, s_sil, failed) with the frozen rule (3.0 mm, 0.15, S_sil < 0.95); mismatches must be 0; the counts of
                 failed fits and of flags per fit kind, sensor, rung and mask source (SAM x FIT and TRUE x FIT), and which condition fired (overlapping)
  volumes        every volume of every fit finite (positive where the quantity must be: V_close, V_mesh and the library's v_mesh_ml, v_shape_ml; non-negative for the others; the library's own v_close_ml and
                 v_close_unclipped_ml are signed by construction, v_base - X: finite required, negatives counted under negative_signed, not a failure), counts per key
  run_times      the cell's seconds and the library's time_s per fit kind (SAM x FIT and TRUE x FIT): CPU seconds
  double_wall    SAM x FIT per fit kind and sensor: the ratio "the library's own volume of the placed shape / the fill-based solid's volume of the same placement" (full volume: `lib.v_shape_ml` over the cached
                 solid's volume times |det A|; and above the item plane: `lib.v_mesh_ml` over the native V_mesh of the record) and the centroid gap `centroid_gap_mm`: median, 5th and 95th percentile; the share of SAM
                 meshes that trimesh reports as not watertight (merged as the library's Shape sees them, and unmerged); the same ratio above the plane for TRUE x FIT (single-wall reference); the STOP rule: the
                 median of the full ratio over the SAM shapes below 0.85 or above 1.05, or the median centroid gap above 3 mm, closes the gate (exit code 6 before anything is committed).  Both definitions of the
                 median are recorded (pooled over the fits; per distinct mesh, with a split by sensor), each with the share of values below 0.5 (the low mode), and the record is marked `double_wall_gate`
                 TRIPPED / passed (a tripped gate also makes `ok_all` false; the file is written before the exit code 6).
  survivors      a record, no gate: the library's own survivors volume (lib.v_surv_ml) against the native one (comps.surv_ml) per cell, SAM x FIT (added 2026-12-06 19:07 CST on the planner's note).
`--gates-name` / `--label` name the record and label the run (run 1 and run 2 must not overwrite each other).

RUN 2 (`--run2`, docs/S3D_FIT.md amendment A4 items 4, 5 and 7; stage 2d): the fits of E0i, R7 and R8 on the corrected single-wall shape of SAM 3D's meshes, SAM x FIT only, own folders.  The record gets a block `run2`:
  gate (a)       per-mesh ratio of the library's volume of the corrected shape to the solid's (the construction ratio each view records, and, for every fit, the library's own volume of the placed shape over the placed
                 solid's volume, which must equal it): median within [0.99, 1.01] and at least 98 % of the views within [0.97, 1.03], both over the distinct meshes and pooled over the views of the cells; the rule of
                 item 4 for the rest
  gate (b)       the share of views below 0.5 is at most 0.5 % (a view whose construction failed counts as below)
  item 4         the validity rule recomputed from the recorded ratio with the bounds of the committed `shape_input.json` equals the stored flag; at most 1 % of the views are not valid; every cell keeps at least 3
                 valid views; the invalid views are listed with scene and category
  gate (c)       identity I1 (E0 against S_ext) with the RELATIVE tolerance 1e-6 over every view with an E0 record (`eval.s3f_rows.gates(run2=True)`; run 1's record keeps its absolute tolerance)
  gate (d)       every cell file carries the shape-input tag, the sha256 of the committed `shape_input.json` and of `eval/s3f_shapein.py`, every fit record its shape, and every cell file was written after the
                 submission (`written_epoch` of the cell against `--submitted`); no cell file of another run in the folder
  gate (e)       the environment gate of A3.1 (a) as before (`--gate-summary`, the summary of the gate array of run 2)
  read-outs      (A4 item 7, no gate, no truth) run 2 over run 1 per cell for R7 and R8 (median over the common views of every composition, and of the placed solid's volume), the do-no-harm rate per fit kind and
                 sensor against run 1's, and E0i's own extent step on the corrected shape against E0's
The stop rule: any of (a), (b), item 4, (c), (d), (e) failing closes the run (exit code 6, nothing committed, the planner decides).
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from eval import s3dfit_data as D
from eval import s3dfit_fit as FIT
from eval import s3dfit_ceil_run as RUN
from eval import s3f_core as K
from eval import s3f_rows as RW

NONFIT = RW.NONFIT_VIEW                                      # the keys of a view that are not fits: E0, the mesh, and (run 2) the shape input of the view
COMPS = ("V_close", "V_tight", "V_mesh", "V_sil", "V_close_unclipped")
LIBK = ("v_close_ml", "v_tight_ml", "v_mesh_ml", "v_shape_ml", "v_sil_ml", "v_close_unclipped_ml")
POSITIVE = {"V_close", "V_mesh", "v_mesh_ml", "v_shape_ml"}
SIGNED = {"v_close_ml", "v_close_unclipped_ml"}          # the library's OWN V_close = v_base - X (X up to clip x the library's survivors volume): negative whenever X exceeds v_base; diagnostics only (no candidate reads lib.*): finite required, negatives counted
FROZEN_DNH = (3.0, 0.15, 0.95)
STOP_RATIO = (0.85, 1.05)
STOP_CEN_GAP_MM = 3.0
SENSOR_NAMES = {"ip": "iphone_v2", "v3b": "lidar_v3b"}
# run 2: the declared numbers of docs/S3D_FIT.md A4 item 5 (a), (b), item 4 and item 7
RUN2_MEDIAN_RATIO = (0.99, 1.01)
RUN2_BAND = (0.97, 1.03)
RUN2_MIN_SHARE_IN_BAND = 0.98
RUN2_MAX_SHARE_BELOW_HALF = 0.005
RUN2_MAX_INVALID_SHARE = 0.01
RUN2_FIT_RATIO_TOL = 1e-9                       # relative: the library's volume over the solid's at a fitted placement equals the construction's ratio (the ratio does not depend on the placement)
RUN2_EXPECT_LOWER_PCT = (2.0, 6.0)              # A4 item 7: R7 / R8 fitted volumes lower than run 1's by 2 to 6 % in the median over cells (read-out, not a gate)
RUN2_EXPECT_DNH_BELOW = 0.5                     # A4 item 7: the do-no-harm flag fires on fewer than half of the SAM views (run 1: 97 % and 96 %)
FIT_KINDS_CORRECTED = ("E0i", "R7", "R8")


# ------------------------------------------------------------------------------------------------------------------------------ helpers
def dist(x) -> dict:
    """n, median, 5th and 95th percentile of the finite values of x."""
    a = np.asarray([float(v) for v in x if v is not None and np.isfinite(v)], float)
    if not len(a):
        return {"n": 0, "median": None, "p5": None, "p95": None}
    return {"n": int(len(a)), "median": float(np.median(a)), "p5": float(np.percentile(a, 5)), "p95": float(np.percentile(a, 95))}


def share_below(x, thr: float = 0.5) -> dict:
    """n, count and share of the finite values of x that are below thr."""
    a = np.asarray([float(v) for v in x if v is not None and np.isfinite(v)], float)
    n = int(len(a))
    b = int((a < thr).sum()) if n else 0
    return {"n": n, "below": b, "share": (b / n) if n else None, "threshold": thr}


def sam_fits(rec: dict):
    """(frame id, view dict, fit name, fit record) of every fit of every usable view of a cell."""
    for fid, v in rec["views"].items():
        if not isinstance(v, dict) or "E0" not in v:
            continue
        for name, r in v.items():
            if name not in NONFIT and isinstance(r, dict):
                yield fid, v, name, r


def true_fits(rec: dict):
    """(seed, fit name, fit record) of every fit of TRUE x FIT of a cell."""
    for seed, sd in ((rec.get("truefit") or {}).get("seeds") or {}).items():
        for name, r in sd["fits"].items():
            if name != "E0":
                yield seed, name, r


def good(r: dict) -> bool:
    return isinstance(r, dict) and "A" in r


def key4(rec: dict, fit: str) -> str:
    return f"{fit}|{rec['sensor']}|{rec['rung']}|{rec['masks']}"


def load_records(out, cells: list[dict]) -> list[dict]:
    out = Path(out)
    recs = []
    for c in cells:
        p = out / "cells" / c["celltag"] / f"{c['scene']}.json"
        if p.exists():
            recs.append(json.loads(p.read_text()))
    return recs


# ------------------------------------------------------------------------------------------------------------------------------ completeness
def completeness(recs: list[dict], fit_names: tuple, n_expected_cells: int) -> dict:
    exp_seeds = {"0", "1", "2"}
    g = {"cells_present": len(recs), "cells_expected": n_expected_cells, "views": 0, "views_with_error": 0, "usable_views": 0, "sam_fits_expected": 0, "sam_fits_ok": 0, "sam_fits_error": 0, "sam_fits_missing": 0,
         "true_fits_expected": 0, "true_fits_ok": 0, "true_fits_error": 0, "true_fits_missing": 0, "cells_without_true_fit": [], "cells_with_wrong_seeds": [], "cells_with_view_errors": [], "cells_with_fit_errors": [],
         "usable_per_cell": {}, "n_unusable_views_by_cell": {}, "fit_names": list(fit_names)}
    for rec in recs:
        tag = f"{rec['celltag']}/{rec['scene']}"
        views = rec["views"]
        nv = len(views)
        usable = [v for v in views.values() if isinstance(v, dict) and "E0" in v]
        g["views"] += nv
        g["views_with_error"] += nv - len(usable)
        g["usable_views"] += len(usable)
        g["usable_per_cell"][str(len(usable))] = g["usable_per_cell"].get(str(len(usable)), 0) + 1
        if nv - len(usable):
            g["cells_with_view_errors"].append(f"{tag}: {nv - len(usable)} of {nv} views without a mesh or with an error")
            g["n_unusable_views_by_cell"][tag] = nv - len(usable)
        bad_here = False
        for v in usable:
            for fit in fit_names:
                g["sam_fits_expected"] += 1
                r = v.get(fit)
                if r is None:
                    g["sam_fits_missing"] += 1
                    bad_here = True
                elif good(r):
                    g["sam_fits_ok"] += 1
                else:
                    g["sam_fits_error"] += 1
                    bad_here = True
        tf = rec.get("truefit")
        if not tf:
            g["cells_without_true_fit"].append(tag)
            continue
        if set(tf["seeds"]) != exp_seeds:
            g["cells_with_wrong_seeds"].append(f"{tag}: {sorted(tf['seeds'])}")
        for seed in sorted(exp_seeds):
            fits = (tf["seeds"].get(seed) or {}).get("fits", {})
            for fit in fit_names:
                g["true_fits_expected"] += 1
                r = fits.get(fit)
                if r is None:
                    g["true_fits_missing"] += 1
                    bad_here = True
                elif good(r):
                    g["true_fits_ok"] += 1
                else:
                    g["true_fits_error"] += 1
                    bad_here = True
        if bad_here:
            g["cells_with_fit_errors"].append(tag)
    g["ok"] = bool(g["cells_present"] == g["cells_expected"] and not g["sam_fits_error"] and not g["sam_fits_missing"] and not g["true_fits_error"] and not g["true_fits_missing"]
                   and not g["cells_without_true_fit"] and not g["cells_with_wrong_seeds"] and g["sam_fits_ok"] == g["sam_fits_expected"] and g["true_fits_ok"] == g["true_fits_expected"])
    return g


# ------------------------------------------------------------------------------------------------------------------------------ flags
def _conditions(r: dict) -> dict:
    res, out, sil = r.get("res_med_mm"), r.get("frac_out"), r.get("s_sil")
    fin = lambda x: x is not None and np.isfinite(x)                                                              # noqa: E731
    return {"failed": bool(r.get("failed")), "res": (not fin(res)) or res > FIT.DNH_MAX_RES_MM, "out": (not fin(out)) or out > FIT.DNH_MAX_OUT, "s_sil": bool(fin(sil) and sil < FIT.DNH_MIN_S_SIL)}


def flags(recs: list[dict], rule_fits: tuple) -> dict:
    """The recomputed flag against the stored one, and the counts by fit kind, sensor, rung and mask source."""
    g: dict = {"thresholds": {"DNH_MAX_RES_MM": FIT.DNH_MAX_RES_MM, "DNH_MAX_OUT": FIT.DNH_MAX_OUT, "DNH_MIN_S_SIL": FIT.DNH_MIN_S_SIL}, "rule": "failed or res_med_mm > 3.0 mm or frac_out > 0.15 or S_sil < 0.95 (nan S_sil does not fire); E0i: failed only",
               "thresholds_are_the_frozen_ones": bool((FIT.DNH_MAX_RES_MM, FIT.DNH_MAX_OUT, FIT.DNH_MIN_S_SIL) == FROZEN_DNH), "mismatches": 0, "mismatch_examples": [], "sam": {}, "true": {}}

    def add(src: str, rec: dict, fit: str, r: dict, where: str) -> None:
        if not good(r):
            return
        want = bool(r["failed"] or (FIT.do_no_harm(r["res_med_mm"], r["frac_out"], s_sil=r["s_sil"]) if fit in rule_fits else False))
        if want != bool(r["dnh"]):
            g["mismatches"] += 1
            if len(g["mismatch_examples"]) < 5:
                g["mismatch_examples"].append(f"{src} {rec['celltag']}/{rec['scene']} {where} {fit}: stored {r['dnh']} recomputed {want}")
        cond = _conditions(r)
        for k in (key4(rec, fit), f"{fit}|{rec['sensor']}|{rec['rung']}", f"{fit}|{rec['sensor']}", f"{fit}"):
            d = g[src].setdefault(k, {"n": 0, "failed": 0, "flagged": 0, "res": 0, "out": 0, "s_sil": 0, "s_sil_nan": 0})
            d["n"] += 1
            d["failed"] += int(bool(r["failed"]))
            d["flagged"] += int(bool(r["dnh"]))
            if fit in rule_fits:
                d["res"] += int(bool(cond["res"]))
                d["out"] += int(bool(cond["out"]))
                d["s_sil"] += int(bool(cond["s_sil"]))
            d["s_sil_nan"] += int(r.get("s_sil") is None or not np.isfinite(r["s_sil"]))
    for rec in recs:
        for fid, _v, fit, r in sam_fits(rec):
            add("sam", rec, fit, r, fid)
        for seed, fit, r in true_fits(rec):
            add("true", rec, fit, r, f"seed {seed}")
    for src in ("sam", "true"):
        for d in g[src].values():
            d["rate"] = d["flagged"] / d["n"] if d["n"] else None
            d["failed_rate"] = d["failed"] / d["n"] if d["n"] else None
    g["ok"] = bool(g["mismatches"] == 0 and g["thresholds_are_the_frozen_ones"])
    return g


# ------------------------------------------------------------------------------------------------------------------------------ volumes
def volumes(recs: list[dict], rule_fits: tuple = ("R7", "R8")) -> dict:
    keys = [f"comps.{k}" for k in COMPS] + [f"lib.{k}" for k in LIBK]
    g: dict = {"rule": "finite for every fit that did not fail; strictly positive for V_close, V_mesh, lib.v_mesh_ml, lib.v_shape_ml; non-negative for the others; V_sil may be absent (None) only where a cell has no F; "
                       "lib.v_close_ml and lib.v_close_unclipped_ml are SIGNED by construction (v_base - X): finite required, negatives counted under negative_signed and not a failure (changed 2026-12-06 after the first look at the partial "
                       "fetch of 18:20 CST: the first version required lib.v_close_ml > 0, which fails on about 95 % of real fits)",
               "signed_keys": sorted(f"lib.{k}" for k in SIGNED), "sam": {}, "true": {}, "nonfinite_placements": 0, "nonfinite_diagnostics": 0, "failed_fits_not_checked": 0}

    def one(src: str, fit: str, r: dict) -> None:
        if not good(r):
            return
        if r["failed"]:
            g["failed_fits_not_checked"] += 1
            return
        if not (np.all(np.isfinite(np.asarray(r["A"], float))) and np.all(np.isfinite(np.asarray(r["t"], float)))):
            g["nonfinite_placements"] += 1
        if fit in rule_fits and not all(r.get(k) is not None and np.isfinite(r[k]) for k in ("res_med_mm", "frac_out", "objective")):        # E0i has no residual of its own (nan by design)
            g["nonfinite_diagnostics"] += 1
        d = g[src].setdefault(fit, {k: {"n": 0, "none": 0, "nonfinite": 0, "nonpositive": 0, "zero_or_less_where_positive_required": 0, "negative_signed": 0} for k in keys})
        for k in keys:
            grp, name = k.split(".")
            x = r[grp].get(name)
            e = d[k]
            e["n"] += 1
            if x is None:
                e["none"] += 1
            elif not np.isfinite(x):
                e["nonfinite"] += 1
            elif grp == "lib" and name in SIGNED:
                e["negative_signed"] += int(x < 0)
            elif x < 0 or (name in POSITIVE and x <= 0):
                e["nonpositive"] += 1
                e["zero_or_less_where_positive_required"] += int(name in POSITIVE)
    for rec in recs:
        for _fid, _v, fit, r in sam_fits(rec):
            one("sam", fit, r)
        for _seed, fit, r in true_fits(rec):
            one("true", fit, r)
    bad = 0
    g["offenders"] = {}
    for src in ("sam", "true"):
        for fit, d in g[src].items():
            for k, e in d.items():
                n = e["nonfinite"] + e["nonpositive"] + (0 if k in ("comps.V_sil", "lib.v_sil_ml") else e["none"])
                bad += n
                if n:
                    g["offenders"][f"{src}|{fit}|{k}"] = {q: e[q] for q in ("n", "none", "nonfinite", "nonpositive")}
    g["n_bad"] = int(bad + g["nonfinite_placements"] + g["nonfinite_diagnostics"])
    g["ok"] = bool(g["n_bad"] == 0)
    return g


# ------------------------------------------------------------------------------------------------------------------------------ run times
def run_times(recs: list[dict]) -> dict:
    cell_s = [float(r["seconds"]) for r in recs if r.get("seconds") is not None]
    g: dict = {"cell_seconds": {**dist(cell_s), "total": float(np.sum(cell_s)) if cell_s else None, "max": float(np.max(cell_s)) if cell_s else None}, "sam": {}, "true": {}, "unit": "seconds of one core"}
    per: dict = {}
    for rec in recs:
        for _fid, _v, fit, r in sam_fits(rec):
            if good(r):
                per.setdefault(("sam", fit), []).append(float(r["time_s"]))
        for _seed, fit, r in true_fits(rec):
            if good(r):
                per.setdefault(("true", fit), []).append(float(r["time_s"]))
    for (src, fit), v in per.items():
        g[src][fit] = {**dist(v), "total": float(np.sum(v)), "mean": float(np.mean(v)), "max": float(np.max(v))}
    g["fit_cpu_seconds_total"] = float(sum(d["total"] for src in ("sam", "true") for d in g[src].values()))
    return g


# ------------------------------------------------------------------------------------------------------------------------------ the double wall
def _mesh_one(args: tuple) -> dict:
    """One SAM mesh: its content key, the cached solid's volume, trimesh's watertight flags and the signed volume over the filled one."""
    path, cache_dirs = args
    import trimesh
    z = np.load(path)
    V = z["verts"].astype(np.float32).astype(float)
    Fc = z["faces"]
    key = D.SolidCache.key(V, Fc)
    out: dict = {"key": key, "file": Path(path).name, "cache": False}
    for cd in cache_dirs:
        p = Path(cd) / f"{key}.npz"
        if p.exists():
            zc = np.load(p)
            out.update(cache=True, vol_local=float(zc["vol"]), centroid=[float(x) for x in zc["centroid"]])
            break
    m = trimesh.Trimesh(V, Fc, process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    out["watertight_merged"] = bool(m.is_watertight)
    out["watertight_unmerged"] = bool(trimesh.Trimesh(V, Fc, process=False).is_watertight)
    out["signed_volume"] = float(m.volume)
    if out["cache"] and out["vol_local"] > 0:
        out["signed_over_fill"] = out["signed_volume"] / out["vol_local"]
    return out


def mesh_files(recs: list[dict], root) -> dict:
    """{mesh key stored in the record: path of its SAM 3D npz} for every usable view of every cell."""
    sam = Path(root) / "s3deasy" / "sam3d_out"
    out: dict = {}
    for rec in recs:
        for fid, v in rec["views"].items():
            if isinstance(v, dict) and "mesh_key" in v:
                out.setdefault(v["mesh_key"], sam / f"{rec['masks']}__{rec['scene']}__i{rec['iid']}__f{fid}__pm.npz")
    return out


def load_mesh_info(recs: list[dict], root, out_dir=None, workers: int = 8) -> dict:
    files = mesh_files(recs, root)
    cache_dirs = [str(Path(root) / "s3dfit" / "solidcache")] + ([str(Path(out_dir) / "solidcache_local")] if out_dir else [])
    jobs = [(str(p), cache_dirs) for p in files.values()]
    if workers > 1 and len(jobs) > 4:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            res = list(ex.map(_mesh_one, jobs, chunksize=4))
    else:
        res = [_mesh_one(j) for j in jobs]
    info: dict = {}
    for stored_key, r in zip(files, res):
        r["stored_key"] = stored_key
        r["key_matches"] = bool(r["key"] == stored_key)
        info[stored_key] = r
    return info


def double_wall(recs: list[dict], mesh_info: dict, rule_fits: tuple) -> dict:
    """The ratios of the library's own volume to the fill-based solid's volume of the same placement, the centroid gap, the watertight shares and the STOP rule."""
    g: dict = {"definitions": {
        "ratio_full": "SAM x FIT: lib.v_shape_ml (the library's volume of the placed shape: |det A_c| x vol_c) over the cached fill-based solid's volume of the same placement (vol_local x |det A|); the ratio does not depend on the placement",
        "ratio_mesh": "lib.v_mesh_ml over comps.V_mesh of the same record: both are the volume above the item plane at the same placement (the library's lattice, the native soft field)",
        "centroid_gap_mm": "the runner's centroid_gap_mm: the placed distance between the library's mesh centre of mass (signed tetrahedra) and the cached solid's centroid",
        "fits_used": "fits that did not fail, with a finite placement",
        "pooled": "one value of ratio_full per good SAM x FIT fit (E0i, R7 and R8 of every usable view of every cell): a mesh used by several fits or cells counts once per fit; `pooled` and every by_fit / by_fit_sensor entry",
        "per_mesh": "one value per DISTINCT SAM mesh (its content key): the median of ratio_full over all the fits that used it (the ratio is a property of the mesh, so this removes the repetition over fits and cells); `per_mesh_ratio_full`, `per_mesh_by_sensor`",
        "share_below_0_5": "the share of the values (pooled fits, distinct meshes, or the group) whose ratio_full is below 0.5, i.e. the library sees less than half of the filled volume (the low mode of the distribution)"},
        "sam": {"by_fit_sensor": {}, "by_fit": {}}, "true": {"by_fit_sensor": {}, "by_fit": {}}}
    acc: dict = {}
    per_mesh: dict = {}
    per_mesh_s: dict = {}
    for rec in recs:
        for fid, v, fit, r in sam_fits(rec):
            if not good(r) or r["failed"]:
                continue
            A = np.asarray(r["A"], float)
            mi = mesh_info.get(v.get("mesh_key"))
            full = None
            if mi is not None and mi.get("cache") and np.isfinite(A).all():
                nat = mi["vol_local"] * abs(float(np.linalg.det(A))) * 1e6
                full = r["lib"]["v_shape_ml"] / nat if nat > 0 else None
            vm_nat = r["comps"].get("V_mesh")
            mesh = r["lib"]["v_mesh_ml"] / vm_nat if (vm_nat is not None and vm_nat > 0) else None
            gap = r.get("centroid_gap_mm")
            for k in (f"{fit}|{rec['sensor']}", f"{fit}|{rec['sensor']}|{rec['rung']}", f"{fit}", "ALL"):
                a = acc.setdefault(("sam", k), {"ratio_full": [], "ratio_mesh": [], "centroid_gap_mm": []})
                a["ratio_full"].append(full)
                a["ratio_mesh"].append(mesh)
                a["centroid_gap_mm"].append(gap)
            if full is not None and v.get("mesh_key") is not None:
                per_mesh.setdefault(v["mesh_key"], []).append(full)
                per_mesh_s.setdefault(rec["sensor"], {}).setdefault(v["mesh_key"], []).append(full)
        for _seed, fit, r in true_fits(rec):
            if not good(r) or r["failed"]:
                continue
            vm_nat = r["comps"].get("V_mesh")
            mesh = r["lib"]["v_mesh_ml"] / vm_nat if (vm_nat is not None and vm_nat > 0) else None
            for k in (f"{fit}|{rec['sensor']}", f"{fit}|{rec['sensor']}|{rec['rung']}", f"{fit}", "ALL"):
                a = acc.setdefault(("true", k), {"ratio_mesh": []})
                a["ratio_mesh"].append(mesh)
    for (src, k), a in acc.items():
        g[src]["by_fit_sensor" if k.count("|") >= 1 else "by_fit"][k] = {q: dist(x) for q, x in a.items()}
        if src == "sam":
            g[src]["by_fit_sensor" if k.count("|") >= 1 else "by_fit"][k]["share_ratio_full_below_0_5"] = share_below(a["ratio_full"])
    g["sam"]["pooled"] = g["sam"]["by_fit"].pop("ALL")
    g["true"]["pooled"] = g["true"]["by_fit"].pop("ALL")
    pm_all = [float(np.median(v)) for v in per_mesh.values()]
    g["sam"]["per_mesh_ratio_full"] = dist(pm_all)
    g["sam"]["per_mesh_share_below_0_5"] = share_below(pm_all)
    g["sam"]["per_mesh_by_sensor"] = {s: {"ratio_full": dist([float(np.median(v)) for v in m.values()]), "share_below_0_5": share_below([float(np.median(v)) for v in m.values()])} for s, m in sorted(per_mesh_s.items())}
    infos = list(mesh_info.values())
    nw_m, nw_u = sum(1 for m in infos if not m["watertight_merged"]), sum(1 for m in infos if not m["watertight_unmerged"])
    g["meshes"] = {"n_distinct": len(infos), "not_watertight_merged": nw_m, "share_not_watertight_merged": (nw_m / len(infos)) if infos else None, "not_watertight_unmerged": nw_u,
                   "share_not_watertight_unmerged": (nw_u / len(infos)) if infos else None, "signed_volume_over_filled_volume": dist([m.get("signed_over_fill") for m in infos]),
                   "cached_solid_missing": sum(1 for m in infos if not m["cache"]), "key_mismatch": sum(1 for m in infos if not m["key_matches"]),
                   "note": "merged = trimesh with process=True, merge_vertices, remove_unreferenced_vertices (the mesh the library's Shape is built from); unmerged = the raw faces"}
    pooled, per_mesh_d, gap_d = g["sam"]["pooled"]["ratio_full"], g["sam"]["per_mesh_ratio_full"], g["sam"]["pooled"]["centroid_gap_mm"]
    reasons = []
    for name, d in (("pooled over SAM fits", pooled), ("per distinct SAM mesh", per_mesh_d)):
        if d["median"] is None:
            reasons.append(f"{name}: no ratio could be computed")
        elif d["median"] < STOP_RATIO[0] or d["median"] > STOP_RATIO[1]:
            reasons.append(f"median ratio_full {name} = {d['median']:.4f} outside [{STOP_RATIO[0]}, {STOP_RATIO[1]}]")
    if gap_d["median"] is None:
        reasons.append("no centroid gap recorded")
    elif gap_d["median"] > STOP_CEN_GAP_MM:
        reasons.append(f"median centroid gap {gap_d['median']:.3f} mm above {STOP_CEN_GAP_MM} mm")
    groups = []
    for k, d in g["sam"]["by_fit_sensor"].items():
        if k.count("|") == 1:
            rf, cg = d["ratio_full"]["median"], d["centroid_gap_mm"]["median"]
            if (rf is not None and (rf < STOP_RATIO[0] or rf > STOP_RATIO[1])) or (cg is not None and cg > STOP_CEN_GAP_MM):
                groups.append(f"{k}: median ratio_full {rf}, median centroid gap {cg}")
    g["stop"] = {"rule": f"STOP if the median of the full ratio over the SAM shapes is below {STOP_RATIO[0]} or above {STOP_RATIO[1]}, or the median centroid gap exceeds {STOP_CEN_GAP_MM} mm (either definition of the median, pooled over fits or per distinct mesh, closes the gate)",
                 "triggered": bool(reasons), "reasons": reasons, "groups_outside_the_limits_for_information": groups,
                 "medians": {"pooled_ratio_full": pooled["median"], "per_mesh_ratio_full": per_mesh_d["median"], "centroid_gap_mm": gap_d["median"],
                             "by_fit_sensor_ratio_full": {k: d["ratio_full"]["median"] for k, d in g["sam"]["by_fit_sensor"].items() if k.count("|") == 1}}}
    g["ok"] = bool(g["meshes"]["cached_solid_missing"] == 0 and g["meshes"]["key_mismatch"] == 0 and pooled["n"] > 0)
    return g


# ------------------------------------------------------------------------------------------------------------------------------ the library's survivors volume against the native one (a record, no gate)
def survivors(recs: list[dict]) -> dict:
    """The library's own survivors volume (`lib.v_surv_ml`, the survivors of the library's Scan) against the native one (`comps.surv_ml`) of the same cell, SAM x FIT: both are constants of the cell (the scan), so one
    value per cell (the median over the cell's good fits), then the distribution over cells (all, per sensor, per rung).  Added on the planner's note of 2026-12-06 19:07 CST (74.5 against 5.4 mL on one scene); not a gate."""
    rows = []
    for rec in recs:
        lib, nat = [], []
        for _fid, _v, _fit, r in sam_fits(rec):
            if not good(r) or r["failed"]:
                continue
            a, b = r["lib"].get("v_surv_ml"), r["comps"].get("surv_ml")
            if a is not None and b is not None and np.isfinite(a) and np.isfinite(b) and b > 0:
                lib.append(float(a))
                nat.append(float(b))
        if lib:
            rows.append({"sensor": rec["sensor"], "rung": rec["rung"], "masks": rec["masks"], "lib": float(np.median(lib)), "nat": float(np.median(nat)), "ratio": float(np.median(np.asarray(lib) / np.asarray(nat)))})
    g: dict = {"definition": "per cell: median over its good SAM x FIT fits of lib.v_surv_ml, of comps.surv_ml and of their ratio (all three are constants of the cell's scan); then the distribution over cells", "n_cells": len(rows), "groups": {}}
    for name, sel in (("ALL", lambda c: True), *[(f"sensor={s}", (lambda c, s=s: c["sensor"] == s)) for s in sorted({r["sensor"] for r in rows})], *[(f"rung={u}", (lambda c, u=u: c["rung"] == u)) for u in sorted({r["rung"] for r in rows})]):
        sub = [c for c in rows if sel(c)]
        g["groups"][name] = {"n_cells": len(sub), "ratio_lib_over_native": dist([c["ratio"] for c in sub]), "lib_ml": dist([c["lib"] for c in sub]), "native_ml": dist([c["nat"] for c in sub]),
                             "share_lib_above_native": (sum(1 for c in sub if c["ratio"] > 1.0) / len(sub)) if sub else None}
    return g


# ------------------------------------------------------------------------------------------------------------------------------ the environment gate (read from the aggregate of the gate array)
def environment_gate(path) -> dict | None:
    if not path or not Path(path).exists():
        return None
    s = json.loads(Path(path).read_text())
    eg = s.get("env_gate") or {}
    return {"source": str(path), "ok": bool(s.get("ok")), "expected_cells": s.get("expected"), "missing": len(s.get("missing") or []), "errors": len(s.get("errors") or []), "env_gate_ok": eg.get("ok"), "mode": eg.get("mode"),
            "limit_rel": eg.get("limit_rel"), "rel_max_all": eg.get("rel_max_all"), "n_cells_e0": eg.get("n_cells_e0"), "n_cells_e0i": eg.get("n_cells_e0i"), "icp_flag_mismatches": eg.get("icp_flag_mismatches"),
            "versions": eg.get("versions")}


def extra_gates(out, cells: list[dict], root, specs: dict, *, mesh_info: dict | None = None, workers: int = 8, gate_summary=None) -> dict:
    recs = load_records(out, cells)
    fit_names = ("E0i", *specs["fits"])
    rule_fits = tuple(specs["fits"])
    mi = mesh_info if mesh_info is not None else load_mesh_info(recs, root, out, workers)
    x = {"sensor_names": SENSOR_NAMES, "fits": list(fit_names), "completeness": completeness(recs, fit_names, len(cells)), "flags": flags(recs, rule_fits), "volumes": volumes(recs, rule_fits), "run_times": run_times(recs),
         "double_wall": double_wall(recs, mi, rule_fits), "survivors": survivors(recs), "environment_gate": environment_gate(gate_summary)}
    eg = x["environment_gate"]
    x["ok"] = bool(x["completeness"]["ok"] and x["flags"]["ok"] and x["volumes"]["ok"] and x["double_wall"]["ok"] and (eg is None or (eg["ok"] and eg["env_gate_ok"])))
    x["stop_double_wall"] = bool(x["double_wall"]["stop"]["triggered"])
    return x


# ------------------------------------------------------------------------------------------------------------------------------ run 2 (docs/S3D_FIT.md A4)
def category_map(split) -> dict:
    """scene -> food category of the DEV scenes from the split file (category, object, scene_id, split: labels only, no volume)."""
    import pandas as pd
    d = pd.read_csv(split, sep="\t")
    d = d[d["split"] == "DEV"]
    return dict(zip(d["scene_id"], d["category"]))


def solid_volumes(recs: list[dict], root, out=None) -> dict:
    """{mesh key: the cached solid's volume in local units^3} for every mesh the cells name, read from the solid caches (no mesh is opened)."""
    dirs = [Path(root) / "s3dfit" / "solidcache"] + ([Path(out) / "solidcache_local"] if out else [])
    vol: dict = {}
    for rec in recs:
        for v in rec["views"].values():
            k = v.get("mesh_key") if isinstance(v, dict) else None
            if k is None or k in vol:
                continue
            for d in dirs:
                p = d / f"{k}.npz"
                if p.exists():
                    vol[k] = float(np.load(p)["vol"])
                    break
    return vol


def view_rows(recs: list[dict], shape_input: dict, cats: dict) -> list[dict]:
    """One row per view with an E0 record (every view with a mesh): the construction's ratio and flag as stored, the flag recomputed from the ratio with the bounds of the committed shape input."""
    lo, hi = shape_input["validity"]["lo"], shape_input["validity"]["hi"]
    rows = []
    for rec in recs:
        for fid, v in rec["views"].items():
            if not (isinstance(v, dict) and "E0" in v):
                continue
            si = v.get("shape_input") or {}
            ratio = si.get("ratio")
            fin = ratio is not None and np.isfinite(ratio)
            rows.append({"celltag": rec["celltag"], "scene": rec["scene"], "category": cats.get(rec["scene"]), "frame": fid, "key": v.get("mesh_key"), "ratio": float(ratio) if fin else None, "valid_stored": si.get("valid"),
                         "valid_rule": bool(fin and lo <= ratio <= hi), "has_fits": any(k in v for k in FIT_KINDS_CORRECTED), "reason": si.get("reason"), "branch": si.get("branch")})
    return rows


def _share(values, pred) -> dict:
    n = len(values)
    k = int(sum(1 for x in values if pred(x)))
    return {"n": n, "count": k, "share": (k / n) if n else None}


def run2_ratio_gates(rows: list[dict]) -> dict:
    """Gates (a) and (b) and item 4 of A4 from the per-view rows (the distinct meshes and the views pooled over the cells are both judged; either one failing closes the gate)."""
    by_key: dict = {}
    for r in rows:
        by_key.setdefault(r["key"], []).append(r["ratio"])
    inconsistent = sorted(str(k) for k, v in by_key.items() if len({None if x is None else round(x, 12) for x in v}) > 1)
    per_mesh = [None if None in v else float(v[0]) for v in by_key.values()]
    pooled = [r["ratio"] for r in rows]
    out: dict = {"definitions": {"per_mesh": "one ratio per DISTINCT mesh (its content key); a view whose construction failed has none (counted as outside the band and below 0.5)",
                                 "pooled": "one ratio per view of every cell (a mesh used by several cells counts once per cell)"}, "ratio_inconsistent_keys": inconsistent}
    lo_m, hi_m = RUN2_MEDIAN_RATIO
    for name, vals in (("per_mesh", per_mesh), ("pooled", pooled)):
        finite = [x for x in vals if x is not None]
        d = dist(finite)
        band = _share(vals, lambda x: x is not None and RUN2_BAND[0] <= x <= RUN2_BAND[1])
        below = _share(vals, lambda x: x is None or x < 0.5)
        med_ok = bool(d["median"] is not None and lo_m <= d["median"] <= hi_m)
        band_ok = bool(band["share"] is not None and band["share"] >= RUN2_MIN_SHARE_IN_BAND)
        below_ok = bool(below["share"] is not None and below["share"] <= RUN2_MAX_SHARE_BELOW_HALF)
        out[name] = {"ratio": d, "n_without_ratio": int(len(vals) - len(finite)), "median_limits": list(RUN2_MEDIAN_RATIO), "median_ok": med_ok, "in_band": {**band, "band": list(RUN2_BAND), "min_share": RUN2_MIN_SHARE_IN_BAND},
                     "in_band_ok": band_ok, "below_half": {**below, "max_share": RUN2_MAX_SHARE_BELOW_HALF}, "below_half_ok": below_ok}
    out["gate_a_ok"] = bool(not inconsistent and all(out[n]["median_ok"] and out[n]["in_band_ok"] for n in ("per_mesh", "pooled")))
    out["gate_b_ok"] = bool(all(out[n]["below_half_ok"] for n in ("per_mesh", "pooled")))
    return out


def run2_validity(recs: list[dict], rows: list[dict], fit_names: tuple) -> dict:
    """Item 4 of A4: the stored flag equals the rule recomputed from the recorded ratio; at most 1 % of the views are not valid; every cell keeps at least 3 valid views; the invalid views are listed with scene and category."""
    mism = [f"{r['celltag']}/{r['scene']}/{r['frame']}: stored {r['valid_stored']!r} rule {r['valid_rule']}" for r in rows if r["valid_stored"] is not r["valid_rule"]]
    inv = [r for r in rows if r["valid_stored"] is not True]
    fitted_invalid = [f"{r['celltag']}/{r['scene']}/{r['frame']}" for r in inv if r["has_fits"]]
    below3 = []
    for rec in recs:
        n_valid = sum(1 for r in rows if r["celltag"] == rec["celltag"] and r["scene"] == rec["scene"] and r["valid_stored"] is True)
        if n_valid < K.MIN_VIEWS:
            below3.append(f"{rec['celltag']}/{rec['scene']}: {n_valid} valid views")
    share = (len(inv) / len(rows)) if rows else None
    keys = sorted({str(r["key"]) for r in inv})
    return {"n_views": len(rows), "n_invalid": len(inv), "share_invalid": share, "max_share": RUN2_MAX_INVALID_SHARE, "n_invalid_distinct_meshes": len(keys),
            "invalid_views": [{k: r[k] for k in ("celltag", "scene", "category", "frame", "key", "ratio", "reason", "branch")} for r in inv], "invalid_scenes": sorted({r["scene"] for r in inv}),
            "invalid_categories": sorted({str(r["category"]) for r in inv}), "cells_below_3_valid": below3, "flag_mismatches": mism[:20], "n_flag_mismatches": len(mism), "invalid_views_with_fit_records": fitted_invalid,
            "min_valid_views": K.MIN_VIEWS, "ok": bool(rows and not mism and not below3 and not fitted_invalid and share <= RUN2_MAX_INVALID_SHARE)}


def run2_fit_ratio(recs: list[dict], vol: dict, tags: dict | None = None) -> dict:
    """For every fit of a valid view: the library's own volume of the placed shape over the cached solid's volume of the same placement equals the ratio the view recorded when the shape was built (to 1e-9 relative: the
    ratio does not depend on the placement), so the fits were given the corrected shape and not the raw mesh (the raw mesh gives about 0.89); and every fit record names its shape (E0: raw, E0i / R7 / R8: candidate)."""
    want_tag = {"E0": "raw", **{k: "candidate" for k in FIT_KINDS_CORRECTED}} if tags is None else tags
    n, bad, worst, tag_bad, missing_vol = 0, [], 0.0, [], []
    per_fit: dict = {}
    for rec in recs:
        for fid, v in rec["views"].items():
            if not (isinstance(v, dict) and "E0" in v):
                continue
            si = v.get("shape_input") or {}
            for name in ("E0", *FIT_KINDS_CORRECTED):
                r = v.get(name)
                if r is None:
                    continue
                if isinstance(r, dict) and r.get("shape_input") != want_tag[name]:
                    tag_bad.append(f"{rec['celltag']}/{rec['scene']}/{fid}/{name}: {r.get('shape_input')!r}")
            for name in FIT_KINDS_CORRECTED:
                r = v.get(name)
                if not (good(r) and not r["failed"]):
                    continue
                vl = vol.get(v.get("mesh_key"))
                if vl is None:
                    missing_vol.append(f"{rec['celltag']}/{rec['scene']}/{fid}")
                    continue
                den = vl * abs(float(np.linalg.det(np.asarray(r["A"], float)))) * 1e6
                ratio = r["lib"]["v_shape_ml"] / den if den > 0 else float("nan")
                rec_ratio = si.get("ratio")
                n += 1
                rel = abs(ratio - rec_ratio) / abs(rec_ratio) if (rec_ratio and np.isfinite(ratio)) else float("inf")
                worst = max(worst, rel)
                per_fit.setdefault(name, []).append(ratio)
                if not rel <= RUN2_FIT_RATIO_TOL and len(bad) < 10:
                    bad.append(f"{rec['celltag']}/{rec['scene']}/{fid}/{name}: fit ratio {ratio:.6f} against the construction's {rec_ratio}")
    return {"n_fits": n, "max_rel_diff": worst, "tolerance": RUN2_FIT_RATIO_TOL, "mismatch_examples": bad, "fit_tag_mismatches": tag_bad[:10], "n_fit_tag_mismatches": len(tag_bad), "mesh_volume_missing": missing_vol[:10],
            "ratio_by_fit": {k: dist(x) for k, x in sorted(per_fit.items())}, "ok": bool(n > 0 and not bad and not tag_bad and not missing_vol and worst <= RUN2_FIT_RATIO_TOL)}


def run2_completeness(recs: list[dict], fit_names: tuple, n_expected_cells: int) -> dict:
    """Run 2 is SAM x FIT only: every VALID view has E0i, R7 and R8 as good fits, an invalid view has E0 and no fit, no cell has a TRUE x FIT, the counts of the cell file (n_usable, n_valid, n_invalid) equal the views."""
    g = {"cells_present": len(recs), "cells_expected": n_expected_cells, "views": 0, "views_with_error": 0, "views_with_e0": 0, "views_valid": 0, "views_invalid": 0, "fits_expected": 0, "fits_ok": 0, "fits_error": 0, "fits_missing": 0,
         "cells_with_truefit": [], "cells_with_view_errors": [], "cells_with_fit_errors": [], "count_mismatch": [], "fit_names": list(fit_names)}
    for rec in recs:
        tag = f"{rec['celltag']}/{rec['scene']}"
        views = rec["views"]
        e0v = [v for v in views.values() if isinstance(v, dict) and "E0" in v]
        valid = [v for v in e0v if (v.get("shape_input") or {}).get("valid") is True]
        g["views"] += len(views)
        g["views_with_error"] += len(views) - len(e0v)
        g["views_with_e0"] += len(e0v)
        g["views_valid"] += len(valid)
        g["views_invalid"] += len(e0v) - len(valid)
        if len(views) - len(e0v):
            g["cells_with_view_errors"].append(f"{tag}: {len(views) - len(e0v)} of {len(views)} views without a mesh or with an error")
        if rec.get("truefit") is not None:
            g["cells_with_truefit"].append(tag)
        if (rec.get("n_usable"), rec.get("n_valid"), rec.get("n_invalid")) != (len(e0v), len(valid), len(e0v) - len(valid)):
            g["count_mismatch"].append(f"{tag}: file {(rec.get('n_usable'), rec.get('n_valid'), rec.get('n_invalid'))} views {(len(e0v), len(valid), len(e0v) - len(valid))}")
        bad = False
        for v in valid:
            for fit in fit_names:
                g["fits_expected"] += 1
                r = v.get(fit)
                if r is None:
                    g["fits_missing"] += 1
                    bad = True
                elif good(r):
                    g["fits_ok"] += 1
                else:
                    g["fits_error"] += 1
                    bad = True
        if bad:
            g["cells_with_fit_errors"].append(tag)
    g["ok"] = bool(g["cells_present"] == g["cells_expected"] and not g["fits_error"] and not g["fits_missing"] and g["fits_ok"] == g["fits_expected"] and g["fits_expected"] > 0 and not g["cells_with_truefit"]
                   and not g["count_mismatch"])
    return g


def run2_freshness(recs: list[dict], shape_input: dict, submitted_epoch: float | None) -> dict:
    """Gate (d): every cell file carries the tag and the sha256 of the committed shape input and the module's sha256, and was written after the submission (`written_epoch` of the cell, the clock of the machine that
    wrote it, against `submitted_epoch`, the clock of the machine that submitted: one cluster).  The caller adds the check that the folder holds no cell file of another run."""
    want = {"tag": shape_input["tag"], "sha256": shape_input["sha256"], "module_sha256": shape_input["candidate"]["module_sha256"]}
    n_tag = n_new = 0
    wrong, old, margins = [], [], []
    for rec in recs:
        si = rec.get("shape_input") or {}
        tag = f"{rec['celltag']}/{rec['scene']}"
        if all(si.get(k) == v for k, v in want.items()):
            n_tag += 1
        else:
            wrong.append(f"{tag}: tag {si.get('tag')!r}")
        w = rec.get("written_epoch")
        if submitted_epoch is not None and w is not None and w > submitted_epoch:
            n_new += 1
            margins.append(float(w) - float(submitted_epoch))
        else:
            old.append(f"{tag}: written_epoch {w!r}")
    ok = bool(recs and not wrong and not old and submitted_epoch is not None and n_tag == len(recs) and n_new == len(recs))
    return {"expected": want, "n_cells": len(recs), "n_tagged": n_tag, "wrong_tag": wrong[:10], "submitted_epoch": submitted_epoch, "n_written_after_submission": n_new, "not_newer": old[:10],
            "oldest_margin_s": min(margins) if margins else None, "ok": ok}


def environment_gate_run2(path) -> dict:
    """Gate (e): the environment gate of A3.1 (a) as before, from the summary of the gate array of run 2; without a summary the gate is not passed."""
    eg = environment_gate(path)
    if eg is None:
        return {"ok": False, "reason": "no gate summary given or found", "source": str(path) if path else None}
    return {**eg, "ok": bool(eg["ok"] and eg["env_gate_ok"])}


def _median_ratio(a: list, b: list) -> float | None:
    a = [x for x in a if x is not None and np.isfinite(x)]
    b = [x for x in b if x is not None and np.isfinite(x)]
    return float(np.median(a) / np.median(b)) if a and b and np.median(b) != 0 else None


def run2_readouts(recs2: list[dict], recs1: list[dict] | None, vol: dict, fits: tuple = ("R7", "R8")) -> dict:
    """The read-outs of A4 item 7, truth-free: (1) run 2 over run 1 per cell for R7 and R8: the median over the views that both runs fitted of every composition (and of the placed solid's volume) in run 2 divided by
    run 1's, then the distribution over cells; (2) the do-no-harm rate per fit kind and sensor in both runs; (3) E0i's own extent step on the corrected shape against E0's (relative, per view).  No volume is compared with
    a truth."""
    out: dict = {"expectation": {"lower_by_pct_in_the_median_over_cells": list(RUN2_EXPECT_LOWER_PCT), "do_no_harm_below": RUN2_EXPECT_DNH_BELOW, "source": "A4 item 7, written before run 2 existed; read-outs, not gates"}}
    by1 = {(r["celltag"], r["scene"]): r for r in (recs1 or [])}
    comps = (*COMPS, "placed_solid")
    for fit in fits:
        per_cell: dict = {c: [] for c in comps}
        for rec in recs2:
            r1 = by1.get((rec["celltag"], rec["scene"]))
            if r1 is None:
                continue
            common = [f for f, v in rec["views"].items() if isinstance(v, dict) and good(v.get(fit)) and f in r1["views"] and isinstance(r1["views"][f], dict) and good(r1["views"][f].get(fit))]
            if not common:
                continue
            for c in comps:
                def val(r, f):
                    x = r["views"][f][fit]
                    if c == "placed_solid":
                        vl = vol.get(r["views"][f].get("mesh_key"))
                        return None if vl is None else vl * abs(float(np.linalg.det(np.asarray(x["A"], float)))) * 1e6
                    return x["comps"].get(c)
                q = _median_ratio([val(rec, f) for f in common], [val(r1, f) for f in common])
                if q is not None:
                    per_cell[c].append(q)
        res: dict = {}
        for c, qs in per_cell.items():
            d = dist(qs)
            res[c] = {**d, "lower_by_pct_median": None if d["median"] is None else 100.0 * (1.0 - d["median"]), "share_cells_lower": (sum(1 for q in qs if q < 1.0) / len(qs)) if qs else None}
        pm = res["placed_solid"]["lower_by_pct_median"]
        res["within_expected_lower_pct"] = None if pm is None else bool(RUN2_EXPECT_LOWER_PCT[0] <= pm <= RUN2_EXPECT_LOWER_PCT[1])
        out.setdefault("run2_over_run1_per_cell", {})[fit] = res
    dnh: dict = {}
    for tag, rs in (("run2", recs2), ("run1", recs1 or [])):
        for rec in rs:
            for _fid, _v, fit, r in sam_fits(rec):
                if fit in fits and good(r):
                    for k in (f"{fit}", f"{fit}|{rec['sensor']}"):
                        d = dnh.setdefault(k, {}).setdefault(tag, {"n": 0, "flagged": 0})
                        d["n"] += 1
                        d["flagged"] += int(bool(r["dnh"]))
    for k, d in dnh.items():
        for tag, e in d.items():
            e["rate"] = e["flagged"] / e["n"] if e["n"] else None
        d["run2_below_half"] = None if not d.get("run2", {}).get("n") else bool(d["run2"]["rate"] < RUN2_EXPECT_DNH_BELOW)
    out["do_no_harm_rate"] = dnh
    rel = []
    for rec in recs2:
        for _fid, v, fit, r in sam_fits(rec):
            if fit == "E0i" and good(r) and "E0" in v:
                a, b = r["info"].get("s_ext"), v["E0"]["info"].get("s_ext")
                if a is not None and b:
                    rel.append(abs(a - b) / abs(b))
    out["e0i_extent_step_on_the_corrected_shape_against_e0"] = {"relative_difference_of_s_ext": {**dist(rel), "max": float(max(rel)) if rel else None}, "note": "E0 (the record, the start of R7 and R8) is computed on the raw mesh; E0i runs the library's fit_e0i on the corrected shape, whose extent step uses the corrected surface's samples"}
    return out


def run2_gates(out, cells: list[dict], root, specs: dict, shape_input_path, base: dict, *, submitted=None, run1_dir=None, split=None, gate_summary=None) -> dict:
    """The block `run2` of the record (see the module docstring); `base` is the dict of `eval.s3f_rows.gates(run2=True)` (gate (c) is read from it)."""
    from eval import s3f_fitrun as FR
    si = FR.load_shape_input(shape_input_path)
    recs = load_records(out, cells)
    cats = category_map(split) if split else {}
    fit_names = ("E0i", *specs["fits"])
    vol = solid_volumes(recs, root, out)
    rows = view_rows(recs, si, cats)
    files = sorted((Path(out) / "cells").glob("*/*.json")) if (Path(out) / "cells").is_dir() else []
    expected = {str(Path(out) / "cells" / c["celltag"] / f"{c['scene']}.json") for c in cells}
    foreign = [str(p) for p in files if str(p) not in expected]
    sub = None
    if submitted is not None:
        sub = float(json.loads(Path(submitted).read_text())["submitted_epoch"]) if Path(str(submitted)).is_file() else float(submitted)
    recs1 = load_records(Path(run1_dir), cells) if run1_dir else None
    vol1 = solid_volumes(recs1, root) if recs1 else {}
    x: dict = {"label": None, "shape_input": {"file": str(shape_input_path), "tag": si["tag"], "sha256": si["sha256"], "module_sha256": si["candidate"]["module_sha256"]}, "cells": {"expected": len(cells), "present": len(recs), "foreign_files": foreign[:10]},
               "ratio": run2_ratio_gates(rows), "validity": run2_validity(recs, rows, fit_names), "fit_ratio": run2_fit_ratio(recs, vol), "completeness": run2_completeness(recs, fit_names, len(cells)),
               "gate_c": {"quantity": "identity I1: |median over the views with an E0 record of E0's volume - S_ext| / S_ext, relative", "tolerance_rel": RW.TOL_E0_REL, "i1_e0_max_rel": base["i1_e0_max_rel"], "i1_worst_rel": base["i1_worst_rel"],
                          "i1_e0_max_abs_ml": base["i1_e0_max_abs_ml"], "mode": base["i1_mode"], "ok": bool(base["i1_e0_max_rel"] <= RW.TOL_E0_REL),
                          "note": "run 1 failed the absolute 1e-6 mL in 214 of 276 cells by at most 4.84e-07 relative (float32 pose); its record keeps the failed flag"},
               "freshness": run2_freshness(recs, si, sub), "environment_gate": environment_gate_run2(gate_summary), "flags": flags(recs, tuple(specs["fits"])), "volumes": volumes(recs, tuple(specs["fits"])),
               "run_times": run_times(recs), "survivors": survivors(recs), "readouts": run2_readouts(recs, recs1, {**vol1, **vol})}
    x["freshness"]["foreign_files"] = foreign[:10]
    x["freshness"]["ok"] = bool(x["freshness"]["ok"] and not foreign)
    return x


def run2_stop(g: dict) -> dict:
    """The stop rule of A4 (a), (b), item 4, (c), (d), (e): the reasons that close run 2."""
    x = g["run2"]
    reasons = []
    r = x["ratio"]
    if not r["gate_a_ok"]:
        reasons.append("gate (a): " + "; ".join(f"{n}: median {r[n]['ratio']['median']} (limits {r[n]['median_limits']}, ok {r[n]['median_ok']}), share in {RUN2_BAND} {r[n]['in_band']['share']} (min {RUN2_MIN_SHARE_IN_BAND})" for n in ("per_mesh", "pooled")) + (f"; ratio inconsistent for keys {r['ratio_inconsistent_keys'][:3]}" if r["ratio_inconsistent_keys"] else ""))
    if not r["gate_b_ok"]:
        reasons.append("gate (b): share of views below 0.5: " + "; ".join(f"{n} {r[n]['below_half']['share']} (max {RUN2_MAX_SHARE_BELOW_HALF})" for n in ("per_mesh", "pooled")))
    v = x["validity"]
    if not v["ok"]:
        reasons.append(f"item 4: {v['n_invalid']} of {v['n_views']} views not valid (max share {RUN2_MAX_INVALID_SHARE}), cells below 3 valid views {v['cells_below_3_valid'][:3]}, flag mismatches {v['n_flag_mismatches']}, invalid views with fit records {v['invalid_views_with_fit_records'][:3]}")
    if not x["fit_ratio"]["ok"]:
        reasons.append(f"fits not on the corrected shape: max relative difference of the library's ratio to the construction's {x['fit_ratio']['max_rel_diff']}, tag mismatches {x['fit_ratio']['n_fit_tag_mismatches']}")
    if not x["completeness"]["ok"]:
        reasons.append("completeness: cells present / expected, a fit missing or an error record, a TRUE x FIT record or a count mismatch")
    if not x["gate_c"]["ok"]:
        reasons.append(f"gate (c): identity I1 relative {x['gate_c']['i1_e0_max_rel']} (limit {RW.TOL_E0_REL}) at {x['gate_c']['i1_worst_rel']}")
    if not x["freshness"]["ok"]:
        reasons.append(f"gate (d): {x['freshness']['n_tagged']} of {x['freshness']['n_cells']} cells tagged, {x['freshness']['n_written_after_submission']} written after the submission (submitted {x['freshness']['submitted_epoch']}), foreign files {len(x['cells']['foreign_files'])}")
    if not x["environment_gate"]["ok"]:
        reasons.append("gate (e): the environment gate of A3.1 (a) is not passed or no summary was given")
    return {"rule": "STOP if any of A4 item 5 (a), (b), (c), (d), (e), item 4 (validity), the identity of the fits' library ratio with the construction's, or completeness fails; the planner decides", "triggered": bool(reasons), "reasons": reasons}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cells", type=Path, default=Path("results/s3dfit/stage2/cells_dev_fit.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--item-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--rows-out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--gate-summary", type=Path, default=None, help="summary of the environment-gate array (run 1: results/s3dfit/stage2/gate_summary_2b.json, the default without --run2; run 2: the summary of ITS gate array, required)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--gates-name", default=None, help="file name of the record inside --rows-out (a run that must not overwrite another: default fit_gates.json, with --run2 fit_gates_run2.json)")
    ap.add_argument("--label", default=None, help="free text stored under `label` of the record (e.g. 'RUN 1: SAM 3D meshes as handed to the library, double-wall input')")
    ap.add_argument("--run2", action="store_true", help="the gates of RUN 2 (docs/S3D_FIT.md A4 items 4, 5, 7): SAM x FIT only on the corrected shape input; run 1's record and tolerances are not touched")
    ap.add_argument("--shape-input", type=Path, default=Path("results/s3dfit/stage2/shape_input.json"), help="--run2: the committed shape input the cells must carry")
    ap.add_argument("--submitted", default=None, help="--run2: the submission time of the fit array: a number (seconds since the epoch) or a JSON file with `submitted_epoch` (written by the submit script); every cell file must be newer")
    ap.add_argument("--run1", type=Path, default=None, help="--run2: run 1's fetched fits folder (read-only), for the read-outs of A4 item 7")
    ap.add_argument("--split", type=Path, default=Path("results/voldial/easy_split_v2.tsv"), help="--run2: scene -> category (DEV rows only) for the list of invalid views")
    a = ap.parse_args(argv)
    import pandas as pd
    root = K.mirror_root(a.root)
    cells = RUN.t0_cells(K.read_cells(a.cells, root))
    for c in cells:
        K.check_dev(c)
    specs = json.loads((a.out / "fit_specs_used.json").read_text())
    s3e = pd.read_csv(a.item_rows, low_memory=False)
    a.rows_out.mkdir(parents=True, exist_ok=True)
    if a.run2:
        g = RW.gates(a.out, cells, s3e, run2=True)
        g["run2"] = run2_gates(a.out, cells, root, specs, a.shape_input, g, submitted=a.submitted, run1_dir=a.run1, split=a.split, gate_summary=a.gate_summary)
        g["run2"]["label"] = a.label
        g["run2"]["stop"] = run2_stop(g)
        g["ok_base"] = g["ok"]
        g["ok_all"] = bool(g["ok"] and not g["run2"]["stop"]["triggered"])
        g["label"] = a.label
        (a.rows_out / (a.gates_name or "fit_gates_run2.json")).write_text(json.dumps(g, indent=1, default=float))
        x = g["run2"]
        print({"ok_base": g["ok_base"], "ok_all": g["ok_all"], "stop_run2": x["stop"]["triggered"], "gate_a": x["ratio"]["gate_a_ok"], "gate_b": x["ratio"]["gate_b_ok"], "item4_validity": x["validity"]["ok"], "gate_c": x["gate_c"]["ok"],
               "gate_d": x["freshness"]["ok"], "gate_e": x["environment_gate"]["ok"], "fits_on_corrected_shape": x["fit_ratio"]["ok"], "completeness": x["completeness"]["ok"], "n_invalid_views": x["validity"]["n_invalid"], "stop_reasons": x["stop"]["reasons"]})
        if x["stop"]["triggered"]:
            print("RUN 2 STOP: tell the planner before anything is committed", file=sys.stderr)
            return 6
        return 0 if g["ok_all"] else 1
    g = RW.gates(a.out, cells, s3e)
    g["stage2b_extra"] = extra_gates(a.out, cells, root, specs, workers=a.workers, gate_summary=a.gate_summary or Path("results/s3dfit/stage2/gate_summary_2b.json"))
    g["ok_base"] = g["ok"]
    g["ok_all"] = bool(g["ok"] and g["stage2b_extra"]["ok"] and not g["stage2b_extra"]["stop_double_wall"])
    g["double_wall_gate"] = "TRIPPED" if g["stage2b_extra"]["stop_double_wall"] else "passed"
    g["label"] = a.label
    (a.rows_out / (a.gates_name or "fit_gates.json")).write_text(json.dumps(g, indent=1, default=float))
    x = g["stage2b_extra"]
    print({"ok_base": g["ok_base"], "ok_extra": x["ok"], "ok_all": g["ok_all"], "stop_double_wall": x["stop_double_wall"], "completeness_ok": x["completeness"]["ok"], "flags_ok": x["flags"]["ok"], "volumes_ok": x["volumes"]["ok"],
           "double_wall_ok": x["double_wall"]["ok"], "double_wall_stop_reasons": x["double_wall"]["stop"]["reasons"]})
    if x["stop_double_wall"]:
        print("DOUBLE WALL STOP: tell the planner before anything is committed", file=sys.stderr)
        return 6
    return 0 if g["ok_all"] else 1


if __name__ == "__main__":
    sys.exit(main())
