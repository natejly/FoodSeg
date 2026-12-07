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

NONFIT = ("E0", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml")
COMPS = ("V_close", "V_tight", "V_mesh", "V_sil", "V_close_unclipped")
LIBK = ("v_close_ml", "v_tight_ml", "v_mesh_ml", "v_shape_ml", "v_sil_ml", "v_close_unclipped_ml")
POSITIVE = {"V_close", "V_mesh", "v_mesh_ml", "v_shape_ml"}
SIGNED = {"v_close_ml", "v_close_unclipped_ml"}          # the library's OWN V_close = v_base - X (X up to clip x the library's survivors volume): negative whenever X exceeds v_base; diagnostics only (no candidate reads lib.*): finite required, negatives counted
FROZEN_DNH = (3.0, 0.15, 0.95)
STOP_RATIO = (0.85, 1.05)
STOP_CEN_GAP_MM = 3.0
SENSOR_NAMES = {"ip": "iphone_v2", "v3b": "lidar_v3b"}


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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cells", type=Path, default=Path("results/s3dfit/stage2/cells_dev_fit.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--item-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--rows-out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--gate-summary", type=Path, default=Path("results/s3dfit/stage2/gate_summary_2b.json"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--gates-name", default="fit_gates.json", help="file name of the record inside --rows-out (a run that must not overwrite another: e.g. fit_gates_run1.json)")
    ap.add_argument("--label", default=None, help="free text stored under `label` of the record (e.g. 'RUN 1: SAM 3D meshes as handed to the library, double-wall input')")
    a = ap.parse_args(argv)
    import pandas as pd
    root = K.mirror_root(a.root)
    cells = RUN.t0_cells(K.read_cells(a.cells, root))
    for c in cells:
        K.check_dev(c)
    specs = json.loads((a.out / "fit_specs_used.json").read_text())
    s3e = pd.read_csv(a.item_rows, low_memory=False)
    a.rows_out.mkdir(parents=True, exist_ok=True)
    g = RW.gates(a.out, cells, s3e)
    g["stage2b_extra"] = extra_gates(a.out, cells, root, specs, workers=a.workers, gate_summary=a.gate_summary)
    g["ok_base"] = g["ok"]
    g["ok_all"] = bool(g["ok"] and g["stage2b_extra"]["ok"] and not g["stage2b_extra"]["stop_double_wall"])
    g["double_wall_gate"] = "TRIPPED" if g["stage2b_extra"]["stop_double_wall"] else "passed"
    g["label"] = a.label
    (a.rows_out / a.gates_name).write_text(json.dumps(g, indent=1, default=float))
    x = g["stage2b_extra"]
    print({"ok_base": g["ok_base"], "ok_extra": x["ok"], "ok_all": g["ok_all"], "stop_double_wall": x["stop_double_wall"], "completeness_ok": x["completeness"]["ok"], "flags_ok": x["flags"]["ok"], "volumes_ok": x["volumes"]["ok"],
           "double_wall_ok": x["double_wall"]["ok"], "double_wall_stop_reasons": x["double_wall"]["stop"]["reasons"]})
    if x["stop_double_wall"]:
        print("DOUBLE WALL STOP: tell the planner before anything is committed", file=sys.stderr)
        return 6
    return 0 if g["ok_all"] else 1


if __name__ == "__main__":
    sys.exit(main())
