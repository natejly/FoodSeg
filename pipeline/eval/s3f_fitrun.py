"""s3f_fitrun: the LOCAL runner of the DEV fits (docs/S3D_FIT.md 0.13 (a), (e), (f)): cells -> the fit library -> one JSON per cell.  Not run on any food before the methods freeze of the fit library.

    python -u -m eval.s3f_fitrun run --cells results/s3deasy/inputs/cells_stock_T0.tsv --root ROOT --out DIR [--workers 20] [--nice 10] [--only TAGS] [--scenes a,b] [--limit N]
                                     [--specs results/s3dfit/stage2/fit_specs.json] [--no-truefit]

One command, `--workers N` processes (default 20) under `nice`, resumable (one atomic JSON per cell: a finished cell is skipped), `--only` / `--scenes` / `--limit` selectors, one progress line per finished group in
`<out>/fit_log.txt`.  Every input is read below ONE root (`--root`, `S3F_ROOT`, default /home/nate/data/foodseg_main/mirror, read-only): the stock captures, the views, the SAM 3D meshes, the scans, the solid cache
(read from the mirror, new solids written only below `<out>/solidcache_local`).  A unit of work is a group (scene, mask source) = its cells of stage 1a: GT masks at rungs B and NP, the chain's masks at rung B, both sensors
(`s3dfit_ceil_run.t0_cells`); the library's `Shape` of each mesh is built once per group.

Per cell (docs/S3D_FIT.md 0.13 (a)): the scan inputs and F are built and every SAM x FIT fit is run inside `eval.s3deasy_leak.LeakGuard(masks)` and `s3f_core.NoTruth` (no truth on this path); then, inside the oracle guard of
`eval.s3dfit_leak`, the true shape and its registration are read for TRUE x FIT (3 seeded perturbed starts, A2 item 6).  Per usable mesh: E0 (the midterm's extent step), E0i, and the fits of the specification file (R7, R8),
each with the placement, the objective parts, the residuals, `frac_out`, S_sil, the do-no-harm flag (the library's `do_no_harm(res_med_mm, frac_out, s_sil=s_sil)` with its three frozen thresholds, or `failed`; the raw
diagnostics are stored next to the flag, `dnh_flag`), the four volumes (`s3dfit_ceil.compositions` on the native carve capture
+ V_sil) and the library's own volumes as a cross-check (`lib`).  Output `<out>/cells/<celltag>/<scene>.json`.

The specification file `fit_specs.json` (written by stage 2b from the frozen methods document): {"fits": {"R7": {"mode": "r1", "sil": false, "prior": false, "guard": null, "extra_from": null, "scale_starts": null,
"turn_starts_deg": null}, "R8": {"mode": "r2", ..., "extra_from": "R7", "scale_starts": [1.0], "turn_starts_deg": [0]}}, "fallback": "none"}; "guard": "GUARD" means the library's constant; absent file = the default above.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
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
from eval.splat_s3d.s3d_baseline import baseline_row

DEFAULT_SPECS = {"version": 1,
                 "fits": {"R7": {"mode": "r1", "sil": False, "prior": False, "guard": None, "extra_from": None, "scale_starts": None, "turn_starts_deg": None},
                          "R8": {"mode": "r2", "sil": False, "prior": False, "guard": None, "extra_from": "R7", "scale_starts": [1.0], "turn_starts_deg": [0]}},
                 "fallback": "none"}
FALLBACKS = ("none", "e0i", "plane", "drop")
SEEDS = (0, 1, 2)


def load_specs(path: Path | None) -> dict:
    specs = json.loads(Path(path).read_text()) if path and Path(path).exists() else json.loads(json.dumps(DEFAULT_SPECS))
    if specs.get("fallback", "none") not in FALLBACKS:
        raise ValueError(f"unknown fallback mode {specs.get('fallback')!r}; the closed list is {FALLBACKS}")
    for name, sp in specs["fits"].items():
        if sp.get("extra_from") and sp["extra_from"] not in specs["fits"]:
            raise ValueError(f"fit {name}: extra_from {sp['extra_from']!r} is not a fit of the file")
    return specs


def specs_hash(specs: dict) -> str:
    return hashlib.sha1(json.dumps(specs, sort_keys=True).encode()).hexdigest()[:12]


def sam_start(FIT, f, s, conv: str):
    """SAM 3D's own pose in the run frame as an affine `Placement` (the affine of `Frame.sam_to_world`, as the library's tests build it)."""
    base = f.sam_to_world(np.zeros((1, 3)), s, conv)[0]
    A = np.stack([f.sam_to_world(np.eye(3)[i:i + 1], s, conv)[0] - base for i in range(3)], 1)
    return FIT.Placement(A, base)


def call_fit(FIT, name: str, spec: dict, shape, e0_placement, scan, done: dict):
    """One fit of the specification on one shape: `fit_r` started from E0's placement (the extra starts and the restricted start sets that the specification names)."""
    guard = FIT.GUARD if spec.get("guard") == "GUARD" else (None if spec.get("guard") is None else tuple(spec["guard"]))
    kw: dict = dict(mode=spec["mode"], sil=spec.get("sil"), prior=spec.get("prior"), guard=guard, sigma=scan.sigma)
    if spec.get("scale_starts") is not None:
        kw["scale_starts"] = tuple(spec["scale_starts"])
    if spec.get("turn_starts_deg") is not None:
        kw["turn_starts_deg"] = tuple(spec["turn_starts_deg"])
    if spec.get("extra_from"):
        kw["extra_starts"] = [done[spec["extra_from"]].placement]
    if spec.get("use_outline"):
        kw["use_outline"] = True
    return FIT.fit_r(shape, e0_placement, scan, **kw)


def dnh_flag(FIT, res, rule: bool = True) -> bool:
    """The do-no-harm flag of one fit as the methods freeze states it (docs/S3D_FIT_METHODS.md section 6: `FIT.do_no_harm(r.res_med_mm, r.frac_out, s_sil=r.s_sil) or r.failed`): the fit failed, or its median
    seen-surface residual exceeds DNH_MAX_RES_MM, or more than DNH_MAX_OUT of its volume lies in voxels seen empty, or S_sil is below DNH_MIN_S_SIL (a nan S_sil does not fire).  `rule` False = a fit without a residual of
    its own (E0i): only its failure flags it.  The thresholds are the library's own (nothing is copied here)."""
    return bool(res.failed or (FIT.do_no_harm(res.res_med_mm, res.frac_out, s_sil=res.s_sil) if rule else False))


def fit_record(FIT, res, shape, scan, make_solid, ctx: dict, dnh_rule: bool = True) -> dict:
    """Everything stored about one fitted placement: the placement, the objective parts, residuals, flags, the four volumes (native compositions + V_sil), the library's volumes, the scale decomposition."""
    pl = res.placement
    sol = make_solid(pl)
    comps = C.compositions(ctx["surv"], sol, ctx["v_carve"], ctx["hidden"], ctx["n"], ctx["d"])
    fg = ctx["fg"]
    comps["V_sil"] = K.v_sil(sol, fg) if fg is not None else None
    lib = FIT.volumes(shape, pl, scan, ctx["v_carve"] + ctx["hidden"], f_grid=None if fg is None else (fg.occ, fg.affine))
    s_h, kap = K.scale_kappa(pl.A, scan.n)
    sc = ctx.get("solid_centroid")
    cen_gap = None if sc is None else float(np.linalg.norm(pl.apply(shape.trimesh.center_mass[None])[0] - pl.apply(np.asarray(sc)[None])[0]) * 1e3)      # the library's shape and the cached solid share the mesh's local frame
    return {"A": pl.A, "t": pl.t, "objective": res.objective, "j_seen": res.j_seen, "j_free": res.j_free, "j_sil": res.j_sil, "j_prior": res.j_prior, "res_med_mm": res.res_med_mm, "res_p90_mm": res.res_p90_mm,
            "frac_out": res.frac_out, "s_sil": res.s_sil, "start": res.start, "n_starts": res.n_starts, "nfev": res.nfev, "time_s": res.time_s, "kappa_lib": res.kappa, "failed": bool(res.failed),
            "dnh": dnh_flag(FIT, res, dnh_rule), "scale_h": s_h, "kappa": kap, "centroid_gap_mm": cen_gap, "info": {k: v for k, v in res.info.items() if k != "centre"},
            "comps": {k: (None if v is None else float(v)) for k, v in comps.items()}, "lib": {k: (None if v is None else float(v)) for k, v in lib.items()}}


def run_all_fits(FIT, specs: dict, shape, start, scan, make_solid, ctx: dict) -> dict:
    """E0, E0i and the fits of the specification on one shape from one start; records keyed E0, E0i, R7, R8, ..."""
    out: dict = {}
    res: dict = {}
    e0 = FIT.fit_e0(shape, start, scan)
    res["E0"] = e0
    out["E0"] = {"A": e0.placement.A, "t": e0.placement.t, "s_sil": e0.s_sil, "info": {k: v for k, v in e0.info.items() if k != "centre"}}
    for name, fn in (("E0i", lambda: FIT.fit_e0i(shape, start, scan)), *[(n, (lambda n=n, sp=sp: call_fit(FIT, n, sp, shape, e0.placement, scan, res))) for n, sp in specs["fits"].items()]):
        try:
            res[name] = fn()
            out[name] = fit_record(FIT, res[name], shape, scan, make_solid, ctx, dnh_rule=name in specs["fits"])        # E0i has no residual of its own: only its failure flags it
        except K.LeakError:
            raise
        except Exception as e:                                                                          # noqa: BLE001
            out[name] = {"error": repr(e)[:300], "tb": traceback.format_exc()[-500:]}                     # a fit that nests a failed one (extra_from) then fails on the missing solution and is recorded the same way
            res.pop(name, None)
    return out


def true_fit_cell(FIT, specs: dict, true: D.TrueShape, mesh_cache: dict, R: np.ndarray, t: np.ndarray, scene: str, scan, ctx: dict) -> dict:
    """TRUE x FIT of a cell (an oracle row): the true mesh from three seeded perturbed starts through E0i and the fits; the item value is the median over the seeds (rows step)."""
    if scene not in mesh_cache:
        V, Fc, info = K.true_mesh(true)
        mesh_cache[scene] = (FIT.Shape(V, Fc), V, info)
    shape, V, minfo = mesh_cache[scene]
    A_true, t_true = R.T, -R.T @ t                                                                           # true frame -> run frame
    cen_run = A_true @ shape.trimesh.center_mass + t_true
    n = scan.n
    h_true = float(np.ptp(((true.pts - t) @ R) @ n))
    sol_true = true.solid()
    out: dict = {"mesh": minfo, "h_true_m": h_true, "seeds": {}}
    for seed in SEEDS:
        pert = K.draw_perturbation(scene, seed)
        A0, t0 = K.perturb(A_true, t_true, cen_run, pert)
        recs = run_all_fits(FIT, specs, shape, FIT.Placement(A0, t0), scan, lambda pl: sol_true.placed(pl.A, pl.t), {**ctx, "solid_centroid": None})
        for name, r in recs.items():
            if "A" in r and name != "E0":
                r["h_fit_m"] = float(np.ptp(np.asarray(V) @ np.asarray(r["A"]).T @ n))
                r["h_ratio"] = r["h_fit_m"] / h_true
        out["seeds"][str(seed)] = {"pert": {k: np.asarray(v).tolist() if not np.isscalar(v) else float(v) for k, v in pert.items()}, "fits": recs}
    return out


def run_cell(FIT, c: dict, g: dict, a: dict, specs: dict) -> str:
    """One cell: the scan inputs, F, the SAM x FIT fits of every usable mesh and TRUE x FIT."""
    root, out = Path(a["root"]), Path(a["out"])
    scene, masks = c["scene"], c["masks"]
    dst = out / "cells" / c["celltag"] / f"{scene}.json"
    t0 = time.time()
    iid = g["iid"]
    cache = g["cache"]
    rec: dict = {"celltag": c["celltag"], "scene": scene, "sensor": c["sensor"], "rung": c["rung"], "masks": masks, "capture": c["capture"], "iid": int(iid), "specs": specs_hash(specs), "fallback": specs.get("fallback", "none")}
    with K.NoTruth(), K.scope(masks, f"fit inputs {c['celltag']} {scene}") as g1:
        cell = D.load_cell(K.stock_root(c, root), c["celltag"], scene, iid)
        sf = K.same_frame(cell)
        rec["same_frame"] = sf
        if not sf["same"]:
            raise RuntimeError(f"{c['celltag']} {scene}: run1 and the carve run do not share a frame: {sf}")
        carve = cell.carve
        if carve is None or carve["cap"] is None or carve["v_carve"] is None or not np.isfinite(float(carve["v_carve"])):
            raise RuntimeError(f"{c['celltag']} {scene}: no forced-carve volume or capture")
        scan, sdiag = K.build_scan(FIT, cell, masks, c["scan_dir"])
        fg, fdiag = K.f_occupancy(cell.run1, cell.item, masks, c["scan_dir"], iid)
        hid = 0.0 if carve["hidden_ml"] is None or not np.isfinite(float(carve["hidden_ml"])) else float(carve["hidden_ml"])
        surv = C.Survivors(carve["cap"], carve["Pall"])
        ctx = {"surv": surv, "v_carve": float(carve["v_carve"]), "hidden": hid, "n": carve["item"].n, "d": carve["item"].d, "fg": fg}
        base = ctx["v_carve"] + hid
        c_all, c_empty = C.compositions(surv, C.AllSpace(), ctx["v_carve"], hid, ctx["n"], ctx["d"]), C.compositions(surv, C.Empty(), ctx["v_carve"], hid, ctx["n"], ctx["d"])
        rec["identities"] = {"v_carve": ctx["v_carve"], "hidden_ml": hid, "I1_all_space_diff": c_all["V_close_unclipped"] - base, "I2_empty_diff": c_empty["V_close_unclipped"] - (base - surv.far_ml),
                             "I1_tight_all_diff": c_all["V_tight"] - surv.surv_ml, "I2_tight_empty": c_empty["V_tight"]}
        rec["scan"], rec["f"] = sdiag, fdiag
        frames = F.make_frames(g["vfiles"], Path(root) / "s3deasy" / "sam3d_out", cell.run1)
        views: dict = {}
        for f in frames:
            try:
                row = baseline_row(f, cell.item, "pm")
                if row is None or not all(np.isfinite(row[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
                    views[f.id] = {"error": "no mesh or non-finite volume"}
                    continue
                s = f.sam("pm")
                key = cache.key(s.verts.astype(float), s.faces)
                if key not in g["shapes"]:
                    g["shapes"][key] = FIT.Shape(np.asarray(s.mesh.vertices), np.asarray(s.mesh.faces))
                shape = g["shapes"][key]
                ms = cache.solid(s.verts.astype(float), s.faces)
                start = sam_start(FIT, f, s, row["conv"])
                v = run_all_fits(FIT, specs, shape, start, scan, lambda pl, ms=ms: C.Solid(ms.F, ms.c0, ms.pitch, pl.A, pl.t, order=1), {**ctx, "solid_centroid": ms.centroid})
                v.update(mesh_key=key, conv=row["conv"], ext_scale_rel=float(row["ext_scale_rel"]), s_ext_ml=float(row["extent_matched"]))
                views[f.id] = v
            except K.LeakError:
                raise
            except Exception as e:                                                                       # noqa: BLE001
                views[f.id] = {"error": repr(e)[:300], "tb": traceback.format_exc()[-600:]}
            finally:
                F._release(f)
        rec["views"] = views
        rec["n_usable"] = sum(1 for v in views.values() if "E0" in v)
        scan_for_true = scan
    rec["leak_inputs"] = g1.receipt()
    if a.get("truefit", True):
        tdir = K.truth_dir(c, root)
        with K.scope("oracle", f"fit truth {c['celltag']} {scene}") as g2:
            if g.get("true") is None:
                g["true"] = D.true_shape(tdir)
            R, t, info = K.registered(tdir, c["rung"], carve["dir"], carve["run"]["n"], carve["run"]["d"])
        rec["registration"] = info
        rec["truefit"] = true_fit_cell(FIT, specs, g["true"], g["true_mesh"], R, t, scene, scan_for_true, {**ctx, "solid_centroid": None})
        rec["leak_oracle"] = g2.receipt()
    rec["seconds"] = round(time.time() - t0, 1)
    K.write_json(dst, rec)
    return f"{c['celltag']} {rec['seconds']:.0f}s usable {rec['n_usable']}"


def work_group(pl: dict) -> str:
    """One group (scene, mask source): every cell that has no output yet."""
    from eval import s3dfit_fit as FIT
    a = pl
    root, out = Path(a["root"]), Path(a["out"])
    scene, masks, cells = pl["scene"], pl["masks"], pl["cells"]
    for c in cells:
        K.check_dev(c)
    specs = load_specs(Path(pl["specs"]) if pl.get("specs") else None)
    todo = [c for c in cells if not (out / "cells" / c["celltag"] / f"{scene}.json").exists()]
    if not todo:
        return f"{masks}/{scene}: skipped"
    iid = K.item_id_of(cells[0], root)
    cache = K.LayeredCache(out / "solidcache_local", root / "s3dfit" / "solidcache")
    g = {"iid": iid, "cache": cache, "vfiles": D.view_files(root / "s3deasy" / "views", masks, scene, iid), "shapes": {}, "true": None, "true_mesh": {}}
    if len(g["vfiles"]) < K.MIN_VIEWS:
        raise RuntimeError(f"{masks}/{scene}: {len(g['vfiles'])} view files")
    msgs = []
    with D.solid_cache(cache):
        for c in todo:
            try:
                msgs.append(run_cell(FIT, c, g, a, specs))
            except K.LeakError:
                raise
            except Exception:                                                                            # noqa: BLE001
                K.write_json(out / "_errors" / f"{c['celltag']}__{scene}.json", {"celltag": c["celltag"], "scene": scene, "tb": traceback.format_exc()[-2500:]})
                raise
    return f"{masks}/{scene}: " + ", ".join(msgs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("run",))
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--specs", type=Path, default=Path("results/s3dfit/stage2/fit_specs.json"))
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--nice", type=int, default=10)
    ap.add_argument("--only", default="", help="comma list of celltags")
    ap.add_argument("--scenes", default="", help="comma list of scenes, or a file with one scene per line")
    ap.add_argument("--limit", type=int, default=0, help="run at most this many groups")
    ap.add_argument("--shard", default="0/1", help="i/n: the groups i, i + n, ... (one shard per task of a cluster array)")
    ap.add_argument("--no-truefit", action="store_true")
    a = ap.parse_args(argv)
    root = K.mirror_root(a.root)
    cells = RUN.t0_cells(K.read_cells(a.cells, root))
    for c in cells:
        K.check_dev(c)
    if a.only:
        cells = [c for c in cells if c["celltag"] in set(a.only.split(","))]
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        cells = [c for c in cells if c["scene"] in keep]
    specs = load_specs(a.specs)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "fit_specs_used.json").write_text(json.dumps(specs, indent=1))
    units = [(f"{g[0]['masks']}/{g[0]['scene']}", {"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(root), "out": str(a.out), "specs": str(a.specs), "truefit": not a.no_truefit})
             for g in RUN.groups_of(cells)]
    units = K.take_shard(units, a.shard)
    if a.limit:
        units = units[: a.limit]
    done, failed = K.run_units(units, work_group, a.workers, a.out / "fit_log.txt", a.nice)
    print(f"fitrun: {done} groups done, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
