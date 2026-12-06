"""s3f_smoke: the input loading of the DEV fits on the mirror and the ENVIRONMENT GATE of amendment A3 item 7, WITHOUT running any fit (docs/S3D_FIT.md 0.13 (a), A3).  For every cell of a cells file: the cell is loaded as
the fit runner loads it, the scan the library would be handed is built (the regular grid of C, the silhouette, the item points, the plane, sigma), F is recomputed, the capture grid is checked against the capture (the volume of the
survivors), the views and meshes of the group are listed.  The environment gate: E0 (the midterm's extent step, `baseline_row`: the existing code already run and committed in section 1) is recomputed for EVERY cell and E0i
(`s3dfit_data.midterm_placement`: E0 + `s3d_icp.icp`) for every eighth cell of the sorted cell list, and compared with the committed values of stage 1a; the voxel fill of one mesh per group is recomputed WITHOUT the solid cache
and compared with the cached solid.  Runs inside `eval.s3deasy_leak.LeakGuard(masks)` and `s3f_core.NoTruth` (no truth is opened); one JSON per cell and a summary.

    PYTHONPATH=pipeline:. python3 -u -m tools.s3f_smoke --cells results/s3dfit/stage2/cells_dev_fit.tsv --root ROOT --out DIR [--workers 4] [--limit N] [--shard i/n] [--scenes a,b] [--only TAGS] [--gate-rel R]

Committed values compared: `S_ext`, `S_raw` per cell (`results/s3deasy/item_rows.csv`, the median over the views of the extent-matched and the raw mesh volume), `hP`, `LP` per cell (`results/s3dfit/ceil/extent_rows.csv`: the observed
points' height and long extent, m), the per-mesh extent scale `ext_scale_rel` and the E0i residual `e0i_resid_mm` (the saved alignments `<root>/s3dfit/ceil/align/<masks>/<scene>.json`, `placements[sensor]`), and the recomputed
F against the `f` row.  The largest absolute and relative difference per quantity is reported with the versions of python and the libraries as loaded.

The environment gate after the planner's note A3.1 (docs/S3D_FIT.md): WITHOUT `--gate-rel` the recomputation is a READ-OUT of how much two environments differ and stops nothing (this machine against the cluster's committed
values, A3.1 (b)); WITH `--gate-rel R` (the cluster job: R = 1e-9, A3.1 (a), the environment that computed the committed values) the gate is closed, and the exit code 3, as soon as ANY compared quantity of E0 or E0i (S_ext, S_raw,
hP, LP, ext_scale_rel, the E0i residual, the freshly filled voxel volume) differs from the committed value by more than R relative on any cell, or an ICP success flag of E0i differs; a task of the gate array that exits with 3
stops the batch (the fit array is submitted with `--dependency=afterok`).  `--shard i/n` takes the groups i, i + n, ... (one shard per task); the summary of a shard covers its cells only.  Exit 0 iff every cell loads, the
checks hold and the gate is open.  The per-mesh values (ext_scale_rel, the E0i residual and its ICP flag) exist in the saved alignments of stage 1a for the RUNG-B cell of each sensor only and are compared for B cells;
the cells at NP are compared through S_ext, S_raw, hP and LP (the first gate array on the cluster compared them with the B placements and closed on a difference of 1.4 % that was no difference of environments).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import platform
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from eval import s3deasy_fit as F
from eval import s3dfit_ceil as C
from eval import s3dfit_ceil_run as RUN
from eval import s3dfit_data as D
from eval import s3f_core as K
from eval.splat_c_fit import survivor_cells
from eval.splat_s3d import s3d_common as SC
from eval.splat_s3d.s3d_baseline import baseline_row

VOLUME_QUANTITIES = ("S_ext_ml", "S_raw_ml", "local_volume_m3_fresh_fill")      # reported as `volume_rel_max`; the stop rule (A3.1 (a)) covers every quantity of E0 and E0i
LOCAL_ALIGN = Path("/home/nate/data/foodseg_main/s3dfit/ceil/align")


def versions() -> dict:
    import scipy
    import trimesh
    return {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__, "trimesh": trimesh.__version__, "platform": platform.platform()}


def fresh_fill_check(s, cache) -> dict:
    """The voxel fill of a mesh recomputed WITHOUT the solid cache (the environment's trimesh / scipy) against the cached solid (computed on the cluster in stage 1a): the volume in m^3 (local frame)."""
    import trimesh
    m = trimesh.Trimesh(np.asarray(s.verts, float), s.faces, process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    new = D.solid_from_fill(*SC.fill_voxels(m))
    old = cache.load_key(cache.key(s.verts.astype(float), s.faces))
    return {"fresh": float(new.vol_local_m3), "cached": float(old.vol_local_m3)}


def smoke_cell(FIT, c: dict, root: Path, iid: int, vfiles: list, cache, fill: bool) -> dict:
    t0 = time.time()
    rec: dict = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "iid": int(iid), "versions": versions()}
    with K.NoTruth(), K.scope(c["masks"], f"smoke {c['celltag']} {c['scene']}") as g1:
        cell = D.load_cell(K.stock_root(c, root), c["celltag"], c["scene"], iid)
        rec["same_frame"] = K.same_frame(cell)
        carve = cell.carve
        rec["carve"] = {"has_capture": carve is not None and carve["cap"] is not None, "v_carve": None if carve is None else carve["v_carve"], "hidden_ml": None if carve is None else carve["hidden_ml"], "dir": None if carve is None else carve["dir"]}
        scan, sdiag = K.build_scan(FIT, cell, c["masks"], c["scan_dir"])
        scan.dist_to_C(np.zeros((1, 3)))                                                          # the EDT of the grid (the cost of one cell's first call)
        rec["scan"] = sdiag
        cap = carve["cap"]
        X, S = survivor_cells(cap)
        cand = int(np.asarray(cap["cand"]).sum())
        surv = int(S.sum())
        Cg = scan.C
        rec["grid"] = {"n_candidates": cand, "n_survivors": surv, "n_true_in_candidates": int(Cg.sum()) - (int(Cg.size) - 8 * cand), "eight_times_survivors": 8 * surv, "ok": bool(int(Cg.sum()) - (int(Cg.size) - 8 * cand) == 8 * surv),
                       "survivor_ml": surv * float(cap["vox"]) ** 3 * 1e6, "grid_mb": round(Cg.nbytes / 1e6, 2), "vox_m": scan.vox}
        fg, fdiag = K.f_occupancy(cell.run1, cell.item, c["masks"], c["scan_dir"], iid)
        rec["f"] = fdiag
        rec["n_P"], rec["n_Pall"] = int(len(cell.item.P)), int(len(carve["Pall"]))
        surv_obj = C.Survivors(cap, carve["Pall"])
        rec["survivors"] = {"surv_ml": surv_obj.surv_ml, "far_ml": surv_obj.far_ml}
        sam_dir = Path(root) / "s3deasy" / "sam3d_out"
        frames = F.make_frames(vfiles, sam_dir, cell.run1)
        meshes_present = sum(1 for vf in vfiles if (sam_dir / f"{vf.stem}__pm.npz").exists())
        e0: dict = {"views": {}}
        e0i: dict = {}
        with D.solid_cache(cache):
            for f in frames:
                try:
                    r = baseline_row(f, cell.item, "pm")
                    if r is None or not all(np.isfinite(r[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
                        e0["views"][f.id] = {"usable": False}
                    else:
                        e0["views"][f.id] = {"usable": True, "ext_scale_rel": float(r["ext_scale_rel"]), "raw_ml": float(r["raw"]), "extent_matched_ml": float(r["extent_matched"]), "hP_m": float(r["lidar_h_cm"]) / 100.0, "LP_m": float(r["lidar_len_cm"]) / 100.0}
                        if c.get("e0i_check"):
                            pl = D.midterm_placement(f, cell.item, cache)
                            e0i[f.id] = {"resid_mm": pl.resid_mm, "icp_ok": bool(pl.icp_ok), "ext_scale_rel": float(pl.ext_scale_rel)}
                        if fill and "fill" not in rec:
                            try:
                                rec["fill"] = {**fresh_fill_check(f.sam("pm"), cache), "frame": f.id}
                            except Exception as e2:                                                  # noqa: BLE001
                                rec["fill_error"] = repr(e2)[:150]
                except Exception as e:                                                               # noqa: BLE001
                    e0["views"][f.id] = {"usable": False, "error": repr(e)[:150]}
                finally:
                    F._release(f)
        ok = [v for v in e0["views"].values() if v["usable"]]
        if len(ok) >= K.MIN_VIEWS:
            e0["S_raw_ml"], e0["S_ext_ml"] = float(np.median([v["raw_ml"] for v in ok])), float(np.median([v["extent_matched_ml"] for v in ok]))
        e0["hP_m"], e0["LP_m"] = (ok[0]["hP_m"], ok[0]["LP_m"]) if ok else (None, None)
        rec["e0"], rec["e0i"] = e0, e0i
        rec["views"] = {"n_view_files": len(frames), "n_mesh_files": meshes_present, "n_checked": len(e0["views"]), "n_usable_of_checked": len(ok)}
    rec["leak"] = g1.receipt()
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def work_group(pl: dict) -> str:
    from eval import s3dfit_fit as FIT
    root, out = Path(pl["root"]), Path(pl["out"])
    cells = pl["cells"]
    for c in cells:
        K.check_dev(c)
    todo = [c for c in cells if not (out / "smoke" / c["celltag"] / f"{c['scene']}.json").exists()]
    if not todo:
        return f"{cells[0]['masks']}/{cells[0]['scene']}: skipped"
    iid = K.item_id_of(cells[0], root)
    vfiles = D.view_files(root / "s3deasy" / "views", cells[0]["masks"], cells[0]["scene"], iid)
    cache = K.LayeredCache(out / "solidcache_local", root / "s3dfit" / "solidcache")
    msgs = []
    for k, c in enumerate(todo):
        try:
            rec = smoke_cell(FIT, c, root, iid, vfiles, cache, fill=(k == 0))                       # the voxel fill is recomputed once per group
        except K.LeakError:
            raise
        except Exception:                                                                            # noqa: BLE001
            rec = {"celltag": c["celltag"], "scene": c["scene"], "error": traceback.format_exc()[-1200:]}
        K.write_json(out / "smoke" / c["celltag"] / f"{c['scene']}.json", rec)
        msgs.append(f"{c['celltag']} {'ERROR' if 'error' in rec else str(rec['seconds']) + 's'}")
    return f"{cells[0]['masks']}/{cells[0]['scene']}: " + ", ".join(msgs)


# ------------------------------------------------------------------------------------------------------------------------------ the summary and the environment gate
def env_gate(out: Path, cells: list[dict], s3e, extent, align_dir: Path | None, limit_rel: float | None = None) -> dict:
    """A3 item 7 / A3.1: the largest absolute and relative difference per quantity between the values recomputed here and the committed values of stage 1a.  `limit_rel` None = a read-out that stops nothing (A3.1 (b));
    a number = the stop rule of A3.1 (a): every quantity of E0 and E0i within `limit_rel` relative, no ICP success flag of E0i different."""
    q: dict = {}

    def upd(name: str, tag: str, new, old) -> None:
        if new is None or old is None or not np.isfinite(float(new)) or not np.isfinite(float(old)):
            return
        d = abs(float(new) - float(old))
        rel = d / abs(float(old)) if float(old) != 0 else (0.0 if d == 0 else float("inf"))
        e = q.setdefault(name, {"n": 0, "max_abs": 0.0, "max_rel": 0.0, "worst_abs": None, "worst_rel": None})
        e["n"] += 1
        if d > e["max_abs"]:
            e["max_abs"], e["worst_abs"] = d, tag
        if rel > e["max_rel"]:
            e["max_rel"], e["worst_rel"] = rel, tag
    n0 = n1 = 0
    vers: dict = {}                                                                                   # the versions the cells were computed with (a summary may be made on another machine than the run)
    aligns: dict = {}
    for c in cells:
        p = Path(out) / "smoke" / c["celltag"] / f"{c['scene']}.json"
        if not p.exists():
            continue
        r = K.jload(p)
        if "error" in r or "e0" not in r:
            continue
        tag = f"{c['celltag']}/{c['scene']}"
        e0 = r["e0"]
        n0 += 1
        if r.get("versions"):
            vers.setdefault(json.dumps(r["versions"], sort_keys=True), []).append(tag)
        if s3e is not None:
            ref = s3e[(s3e["celltag"] == c["celltag"]) & (s3e["scene"] == c["scene"])]
            for arm, key, name in (("S_ext", "S_ext_ml", "S_ext_ml"), ("S_raw", "S_raw_ml", "S_raw_ml")):
                row = ref[ref["arm"] == arm]
                if len(row):
                    upd(name, tag, e0.get(key), float(row.iloc[0]["volume_ml"]))
        if extent is not None:
            er = extent[(extent["celltag"] == c["celltag"]) & (extent["scene"] == c["scene"])]
            if len(er):
                upd("hP_m", tag, e0.get("hP_m"), float(er.iloc[0]["hP"]))
                upd("LP_m", tag, e0.get("LP_m"), float(er.iloc[0]["LP"]))
        al = None
        if align_dir is not None and c["rung"] == "B":                                                # the saved alignments hold the midterm placements of the RUNG-B cell of each sensor only (s3dfit_ceil_run.align_group): the per-mesh
            ak = (c["masks"], c["scene"])                                                             # ext_scale_rel, the E0i residual and its ICP flag exist for B cells; the cells at NP are compared through S_ext, S_raw, hP and LP
            if ak not in aligns:
                ap = Path(align_dir) / c["masks"] / f"{c['scene']}.json"
                aligns[ak] = K.jload(ap) if ap.exists() else None
            al = aligns[ak]
        for fid, v in e0["views"].items():
            pl = ((al or {}).get("views", {}).get(fid, {}).get("placements") or {}).get(c["sensor"]) or {}
            if v.get("usable") and "ext_scale_rel" in pl:
                upd("ext_scale_rel", f"{tag}/{fid}", v["ext_scale_rel"], pl["ext_scale_rel"])
        if r.get("e0i"):
            n1 += 1
            for fid, v in r["e0i"].items():
                pl = ((al or {}).get("views", {}).get(fid, {}).get("placements") or {}).get(c["sensor"]) or {}
                if "e0i_resid_mm" in pl and v["icp_ok"] and pl.get("icp_ok", True):
                    upd("e0i_resid_mm", f"{tag}/{fid}", v["resid_mm"], pl["e0i_resid_mm"])
                if "icp_ok" in pl:
                    e = q.setdefault("e0i_icp_ok_mismatches", {"n": 0, "max_abs": 0.0, "max_rel": 0.0, "worst_abs": None, "worst_rel": None})
                    e["n"] += 1
                    if bool(pl["icp_ok"]) != bool(v["icp_ok"]):
                        e["max_abs"] = e["max_rel"] = e["max_abs"] + 1.0
                        e["worst_abs"] = e["worst_rel"] = f"{tag}/{fid}"
        if r.get("fill"):
            upd("local_volume_m3_fresh_fill", tag, r["fill"]["fresh"], r["fill"]["cached"])
    vol_max = max((q[k]["max_rel"] for k in VOLUME_QUANTITIES if k in q), default=0.0)
    stop_names = [k for k in q if k != "e0i_icp_ok_mismatches"]                                       # A3.1 (a): every recomputed quantity of E0 and E0i
    rel_max = max((q[k]["max_rel"] for k in stop_names), default=0.0)
    mism = q.get("e0i_icp_ok_mismatches", {}).get("max_abs", 0.0)
    ok = True if limit_rel is None else bool(rel_max <= limit_rel and mism == 0.0)
    if len(vers) == 1:
        vout, vsrc = json.loads(next(iter(vers))), "cell files"
    elif vers:
        vout, vsrc = {"mixed": [json.loads(k) for k in vers]}, "cell files (MIXED)"
    else:
        vout, vsrc = versions(), "this interpreter (the cell files carry none)"
    return {"versions": vout, "versions_source": vsrc, "quantities": q, "n_cells_e0": n0, "n_cells_e0i": n1, "mode": "read-out" if limit_rel is None else "stop", "limit_rel": limit_rel, "rel_max_all": rel_max,
            "icp_flag_mismatches": mism, "volume_rel_max": vol_max, "ok": ok,
            "note": "committed values: S_ext / S_raw of results/s3deasy/item_rows.csv, hP / LP of results/s3dfit/ceil/extent_rows.csv, ext_scale_rel and e0i_resid_mm of the saved alignments of stage 1a"}


def summarise(out: Path, cells: list[dict], item_rows: Path | None, extent_rows: Path | None = None, align_dir: Path | None = None, limit_rel: float | None = None) -> dict:
    import pandas as pd
    s3e = pd.read_csv(item_rows, low_memory=False) if item_rows and Path(item_rows).exists() else None
    ext = pd.read_csv(extent_rows, low_memory=False) if extent_rows and Path(extent_rows).exists() else None
    s: dict = {"expected": len(cells), "missing": [], "errors": [], "same_frame_failures": [], "grid_failures": [], "no_f": [], "f_diff_max": 0.0, "carve_diff_max": 0.0, "few_meshes": [], "dirty_receipts": [], "no_sigma": 0,
               "grid_mb_max": 0.0, "seconds_median": None, "n_P_min": None}
    secs, nps = [], []
    for c in cells:
        p = Path(out) / "smoke" / c["celltag"] / f"{c['scene']}.json"
        tag = f"{c['celltag']}/{c['scene']}"
        if not p.exists():
            s["missing"].append(tag)
            continue
        r = K.jload(p)
        if "error" in r:
            s["errors"].append(tag)
            continue
        secs.append(r["seconds"])
        nps.append(r["n_P"])
        if not r["same_frame"]["same"]:
            s["same_frame_failures"].append(tag)
        if not r["grid"]["ok"]:
            s["grid_failures"].append(tag)
        if (r["f"] or {}).get("f_ml") is None:
            s["no_f"].append(tag)
        if r["scan"]["sigma_mm"] is None:
            s["no_sigma"] += 1
        if r["views"]["n_view_files"] < K.MIN_VIEWS or r["views"]["n_mesh_files"] < r["views"]["n_view_files"] or r["views"]["n_usable_of_checked"] < K.MIN_VIEWS:
            s["few_meshes"].append(tag)
        s["grid_mb_max"] = max(s["grid_mb_max"], r["grid"]["grid_mb"])
        from eval import s3deasy_leak as GL
        if not GL.audit_receipt(r["leak"], c["masks"])["ok"]:
            s["dirty_receipts"].append(tag)
        if s3e is not None:
            ref = s3e[(s3e["celltag"] == c["celltag"]) & (s3e["scene"] == c["scene"])]
            fr, base = ref[ref["arm"] == "f"], ref[ref["arm"] == "stock|stock"]
            if len(fr) and (r["f"] or {}).get("f_ml") is not None:
                s["f_diff_max"] = max(s["f_diff_max"], abs(float(r["f"]["f_ml"]) - float(fr.iloc[0]["volume_ml"])))
            if len(base) and r["carve"]["v_carve"] is not None:
                s["carve_diff_max"] = max(s["carve_diff_max"], abs(float(r["carve"]["v_carve"]) - float(base.iloc[0]["v_carve"])), abs(float(r["carve"]["hidden_ml"] or 0.0) - float(base.iloc[0]["hidden_ml"])))
    s["seconds_median"] = float(np.median(secs)) if secs else None
    s["n_P_min"] = int(min(nps)) if nps else None
    s["env_gate"] = env_gate(out, cells, s3e, ext, align_dir, limit_rel)
    s["loads_ok"] = bool(not (s["missing"] or s["errors"] or s["same_frame_failures"] or s["grid_failures"] or s["no_f"] or s["few_meshes"] or s["dirty_receipts"]) and s["f_diff_max"] <= 1e-6 and s["carve_diff_max"] <= 1e-6)
    s["ok"] = bool(s["loads_ok"] and s["env_gate"]["ok"])
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=Path, default=Path("results/s3dfit/stage2/cells_dev_fit.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--committed", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--extent-rows", type=Path, default=Path("results/s3dfit/ceil/extent_rows.csv"))
    ap.add_argument("--align", type=Path, default=None, help="the saved alignments of stage 1a (default <root>/s3dfit/ceil/align, else the local copy)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--nice", type=int, default=10)
    ap.add_argument("--only", default="")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", default="0/1", help="i/n: the groups i, i + n, ... (one shard per task of a cluster array); the summary then covers those cells only")
    ap.add_argument("--gate-rel", type=float, default=None, help="the stop rule of A3.1 (a): relative limit on every compared quantity (the cluster job: 1e-9); without it the gate is a read-out that stops nothing")
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args(argv)
    root = K.mirror_root(a.root)
    cells = RUN.t0_cells(K.read_cells(a.cells, root))
    for c in cells:
        K.check_dev(c)
    for i, c in enumerate(sorted(cells, key=lambda c: (c["celltag"], c["scene"]))):
        c["e0i_check"] = bool(i % 8 == 0)                                                           # E0i for every eighth cell of the sorted list of ALL cells (before any selection)
    if a.only:
        cells = [c for c in cells if c["celltag"] in set(a.only.split(","))]
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        cells = [c for c in cells if c["scene"] in keep]
    groups = K.take_shard(RUN.groups_of(cells), a.shard)
    if a.limit:
        groups = groups[: a.limit]
    if a.shard != "0/1" or a.limit:
        cells = [c for g in groups for c in g]                                                       # the summary of a shard (or of a trial) covers its own cells
    if not a.summary_only:
        units = [(f"{g[0]['masks']}/{g[0]['scene']}", {"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(root), "out": str(a.out)}) for g in groups]
        K.run_units(units, work_group, a.workers, a.out / "smoke_log.txt", a.nice)
    align = a.align or ((root / "s3dfit" / "ceil" / "align") if (root / "s3dfit" / "ceil" / "align").is_dir() else (LOCAL_ALIGN if LOCAL_ALIGN.is_dir() else None))
    s = summarise(a.out, cells, a.committed, a.extent_rows, align, a.gate_rel)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / ("smoke_summary.json" if a.shard == "0/1" else f"smoke_summary_{a.shard.replace('/', 'of')}.json")).write_text(json.dumps(s, indent=1))     # a shard of a cluster array has its own file
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in s.items() if k != "env_gate"}))
    print("environment gate:", json.dumps({"versions": s["env_gate"]["versions"], "versions_source": s["env_gate"]["versions_source"], "mode": s["env_gate"]["mode"], "limit_rel": s["env_gate"]["limit_rel"], "rel_max_all": s["env_gate"]["rel_max_all"], "volume_rel_max": s["env_gate"]["volume_rel_max"],
                                               "ok": s["env_gate"]["ok"], **{k: {"max_abs": v["max_abs"], "max_rel": v["max_rel"], "n": v["n"]} for k, v in s["env_gate"]["quantities"].items()}}))
    if not s["env_gate"]["ok"]:
        print(f"STOP: a quantity of E0 or E0i differs from the committed value by more than {a.gate_rel:g} relative (or an ICP flag differs) on at least one cell (A3.1 (a)): the batch stops")
        return 3
    return 0 if s["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
