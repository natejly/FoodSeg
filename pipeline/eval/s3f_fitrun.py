"""s3f_fitrun: the LOCAL runner of the DEV fits (docs/S3D_FIT.md 0.13 (a), (e), (f)): cells -> the fit library -> one JSON per cell.  Not run on any food before the methods freeze of the fit library.

    python -u -m eval.s3f_fitrun run --cells results/s3deasy/inputs/cells_stock_T0.tsv --root ROOT --out DIR [--workers 20] [--nice 10] [--only TAGS] [--scenes a,b] [--limit N]
                                     [--specs results/s3dfit/stage2/fit_specs.json] [--shape-input results/s3dfit/stage2/shape_input.json | --raw-mesh] [--no-truefit] [--shard i/n]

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

THE SHAPE INPUT OF THE FITS ON SAM 3D's MESHES (docs/S3D_FIT.md amendment A4 items 3 to 5, stage 2d; `results/s3dfit/stage2/shape_input.json`, option `--shape-input`, the default).  SAM 3D's meshes are double walls and the
library's `Shape` reads one closed surface, so E0i, R7 and R8 on a SAM 3D mesh are given the SINGLE-WALL surface of the same filled solid whose volume the candidates score (`cache.solid`): `eval.s3f_shapein.solid_mesh`
with `match="auto"`, built once per mesh.  E0 (the midterm's extent placement, also the start of R7 and R8) is computed on the RAW mesh exactly as before; TRUE x FIT is untouched (the true single-wall shape).  A view whose
corrected shape is not VALID (the library's volume of it over the solid's volume outside [0.95, 1.05]) is not fitted: its record holds E0 and `shape_input` (valid False, the ratio, the reason) and no E0i / R7 / R8, so it
is left out of every aggregate of the fitted candidates; the gates count it and record scene and category.  Every cell file carries `shape_input` = {tag, sha256 of the file, module sha256, ...} (`raw` for the old
behaviour) and the time it was written; every fit record of a SAM 3D view carries the shape it was computed on.  `--raw-mesh` is the EXPLICIT switch of the old behaviour (the raw mesh to every fit, as run 1 of stage 2b);
a work-group payload without a shape input means the same.  `--no-truefit` is the SAM x FIT only mode (run 2).  `check_cell_tags` refuses an output folder that holds a cell file with another tag or none (the runner skips
finished cells, so a run 2 pointed at run 1's folder would silently keep run 1's cells).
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
from eval import s3f_shapein as SI
from eval.splat_s3d.s3d_baseline import baseline_row

SHAPE_INPUT_DEFAULT = Path("results/s3dfit/stage2/shape_input.json")
RAW_TAG = "raw"                                    # the shape-input tag of the old behaviour (the raw mesh to every fit)
SHAPE_APPLIES_TO = {"E0": "raw", "E0i": "candidate", "R7": "candidate", "R8": "candidate"}        # A4 item 3: which shape each fit on a SAM 3D mesh is given
VALID_RATIO = (0.95, 1.05)                         # A4 item 4: the library's volume of the corrected shape over the solid's volume, a view is valid inside (both ends included)
A4_CANDIDATE = {"function": "eval.s3f_shapein.solid_mesh", "match": "auto", "smooth": 0.7, "level": 0.5, "binary": False, "iters": 16, "k_max": 1.05, "level_bracket": [0.2, 0.5]}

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


# ------------------------------------------------------------------------------------------------------------------------------ the shape input (A4)
def module_sha256() -> str:
    """sha256 of the source file of `eval.s3f_shapein` as loaded (the corrected input is exactly that code)."""
    return hashlib.sha256(Path(SI.__file__).read_bytes()).hexdigest()


def check_shape_input(si: dict) -> None:
    """The file describes what A4 states and what the code does, or ValueError: version, the shapes of E0 / E0i / R7 / R8, the construction (function, match, smoothing, level, K_MAX, the level bracket) equal to the
    values of the amendment AND to the constants of `eval.s3f_shapein`, the validity bounds, the module's sha256 equal to the file that is loaded."""
    c, v = si.get("candidate") or {}, si.get("validity") or {}
    if si.get("version") != 1 or not si.get("tag"):
        raise ValueError("shape input: version 1 and a tag are required")
    if si.get("applies_to") != SHAPE_APPLIES_TO:
        raise ValueError(f"shape input: applies_to {si.get('applies_to')!r} is not A4 item 3's {SHAPE_APPLIES_TO!r}")
    for k, want in A4_CANDIDATE.items():
        if c.get(k) != want:
            raise ValueError(f"shape input: candidate.{k} = {c.get(k)!r}, A4 states {want!r}")
    if (c["smooth"], c["level"], c["k_max"], list(SI.LEVEL_BRACKET)) != (SI.SMOOTH, SI.LEVEL, SI.K_MAX, c["level_bracket"]):
        raise ValueError("shape input: the parameters of the file differ from the constants of eval.s3f_shapein")
    if (v.get("lo"), v.get("hi")) != VALID_RATIO or v.get("invalid") != "skip":
        raise ValueError(f"shape input: validity {v.get('lo')!r} .. {v.get('hi')!r} / {v.get('invalid')!r} is not A4 item 4's {VALID_RATIO!r} / skip")
    if c.get("module_sha256") != module_sha256():
        raise ValueError(f"shape input: module_sha256 {c.get('module_sha256')!r} is not the sha256 of the loaded eval/s3f_shapein.py ({module_sha256()})")


def load_shape_input(path) -> dict | None:
    """The corrected shape input (`results/s3dfit/stage2/shape_input.json`) as a dict with the file's sha256 under `sha256`, after `check_shape_input`; None = the old behaviour (the raw mesh to every fit)."""
    if path is None:
        return None
    raw = Path(path).read_bytes()
    si = json.loads(raw)
    check_shape_input(si)
    si["sha256"] = hashlib.sha256(raw).hexdigest()
    return si


def shape_record(si: dict | None) -> dict:
    """What a cell file says about its shape input: the tag, the sha256 of the file that was read, and the sha256 of the module that built the shapes (`raw`: the old behaviour)."""
    if si is None:
        return {"tag": RAW_TAG, "sha256": None, "module_sha256": None}
    return {"tag": si["tag"], "sha256": si["sha256"], "module_sha256": si["candidate"]["module_sha256"], "match": si["candidate"]["match"], "applies_to": dict(si["applies_to"]),
            "validity": [si["validity"]["lo"], si["validity"]["hi"]]}


def check_cell_tags(files, si: dict | None) -> None:
    """Refuse (RuntimeError) when a cell file does not carry the tag of this run's shape input: another tag, another sha256 of the file, or none (a cell of run 1).  The runner skips finished cells, so such a file
    would be kept as a result of this run."""
    want = shape_record(si)
    bad = []
    for p in files:
        try:
            r = json.loads(Path(p).read_text()).get("shape_input") or {}
        except Exception:                                                                                 # noqa: BLE001
            r = {}
        if r.get("tag") != want["tag"] or r.get("sha256") != want["sha256"]:
            bad.append(f"{p} (tag {r.get('tag')!r})")
    if bad:
        raise RuntimeError(f"refusing to run: {len(bad)} cell file(s) do not carry the shape-input tag {want['tag']!r} (sha256 {want['sha256']}); this output folder belongs to another run, e.g. {bad[:3]}")


def build_candidate(FIT, ms, si: dict) -> dict:
    """The corrected shape of ONE mesh from its cached solid `ms` and its validity (A4 items 3 and 4): `eval.s3f_shapein.solid_mesh` with the parameters of the file, the library's `Shape` of that surface, and the ratio
    of the library's own volume of it (`vol_c x u^3`) to the solid's volume.  Returns {"shape": Shape or None, "valid": bool, "record": the JSON-able record of the construction}; a construction that fails is not valid
    (reason recorded), never an exception."""
    c, lo, hi = si["candidate"], si["validity"]["lo"], si["validity"]["hi"]
    rec: dict = {"valid": False, "ratio": None, "reason": None, "branch": None, "rescale": None, "level": None, "mesh_over_solid": None, "watertight": None, "n_faces": None}
    try:
        V, Fc, info = SI.solid_mesh(ms, smooth=c["smooth"], binary=c["binary"], level=c["level"], match=c["match"], iters=c["iters"])
        shape = FIT.Shape(V, Fc)
        ratio = float(shape.vol_c * shape.u ** 3 / float(ms.vol_local_m3))
    except Exception as e:                                                                                # noqa: BLE001
        rec["reason"] = f"construction failed: {e!r}"[:200]
        return {"shape": None, "valid": False, "record": rec}
    ok = bool(np.isfinite(ratio) and lo <= ratio <= hi)
    rec.update(valid=ok, ratio=ratio, reason=None if ok else f"library volume over solid volume {ratio:.4f} outside [{lo}, {hi}]", branch=info["branch"], rescale=float(info["rescale"]), level=float(info["level"]),
               mesh_over_solid=float(info["mesh_volume"] / info["solid_volume"]), watertight=bool(info["watertight"]), n_faces=int(info["n_faces"]))
    return {"shape": shape if ok else None, "valid": ok, "record": rec}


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


def fit_record(FIT, res, shape, scan, make_solid, ctx: dict, dnh_rule: bool = True, shape_tag: str | None = None) -> dict:
    """Everything stored about one fitted placement: the placement, the objective parts, residuals, flags, the four volumes (native compositions + V_sil), the library's volumes, the scale decomposition.  `shape` is the
    shape the library was given (the library's own volumes and the centroid gap are read from it); `shape_tag` ("raw" / "candidate") is stored as `shape_input` when given (the fits on SAM 3D meshes)."""
    pl = res.placement
    sol = make_solid(pl)
    comps = C.compositions(ctx["surv"], sol, ctx["v_carve"], ctx["hidden"], ctx["n"], ctx["d"])
    fg = ctx["fg"]
    comps["V_sil"] = K.v_sil(sol, fg) if fg is not None else None
    lib = FIT.volumes(shape, pl, scan, ctx["v_carve"] + ctx["hidden"], f_grid=None if fg is None else (fg.occ, fg.affine))
    s_h, kap = K.scale_kappa(pl.A, scan.n)
    sc = ctx.get("solid_centroid")
    cen_gap = None if sc is None else float(np.linalg.norm(pl.apply(shape.trimesh.center_mass[None])[0] - pl.apply(np.asarray(sc)[None])[0]) * 1e3)      # the library's shape and the cached solid share the mesh's local frame
    rec = {"A": pl.A, "t": pl.t, "objective": res.objective, "j_seen": res.j_seen, "j_free": res.j_free, "j_sil": res.j_sil, "j_prior": res.j_prior, "res_med_mm": res.res_med_mm, "res_p90_mm": res.res_p90_mm,
           "frac_out": res.frac_out, "s_sil": res.s_sil, "start": res.start, "n_starts": res.n_starts, "nfev": res.nfev, "time_s": res.time_s, "kappa_lib": res.kappa, "failed": bool(res.failed),
           "dnh": dnh_flag(FIT, res, dnh_rule), "scale_h": s_h, "kappa": kap, "centroid_gap_mm": cen_gap, "info": {k: v for k, v in res.info.items() if k != "centre"},
           "comps": {k: (None if v is None else float(v)) for k, v in comps.items()}, "lib": {k: (None if v is None else float(v)) for k, v in lib.items()}}
    if shape_tag is not None:
        rec["shape_input"] = shape_tag
    return rec


def e0_record(FIT, shape, start, scan) -> tuple:
    """E0 on `shape` from `start`: (the library's result, the record stored for it).  Always called on the RAW mesh's shape for a SAM 3D view (A4 item 3)."""
    e0 = FIT.fit_e0(shape, start, scan)
    return e0, {"A": e0.placement.A, "t": e0.placement.t, "s_sil": e0.s_sil, "info": {k: v for k, v in e0.info.items() if k != "centre"}}


def run_all_fits(FIT, specs: dict, shape, start, scan, make_solid, ctx: dict, fit_shape=None, shape_tag: str | None = None) -> dict:
    """E0, E0i and the fits of the specification on one shape from one start; records keyed E0, E0i, R7, R8, ...  E0 is computed on `shape` (for a SAM 3D mesh: the raw mesh, exactly as before) and is the start of R7
    and R8; `fit_shape` (A4 item 3: the corrected single-wall shape of the same solid, in the same local frame) is the shape that E0i, R7 and R8 are given and that their library volumes are read from; None = `shape`
    (TRUE x FIT, and the old behaviour).  `shape_tag` ("candidate" / "raw") is written into every record of a SAM 3D view (E0 is always "raw")."""
    fs = shape if fit_shape is None else fit_shape
    out: dict = {}
    res: dict = {}
    e0, out["E0"] = e0_record(FIT, shape, start, scan)
    res["E0"] = e0
    if shape_tag is not None:
        out["E0"]["shape_input"] = RAW_TAG
    for name, fn in (("E0i", lambda: FIT.fit_e0i(fs, start, scan)), *[(n, (lambda n=n, sp=sp: call_fit(FIT, n, sp, fs, e0.placement, scan, res))) for n, sp in specs["fits"].items()]):
        try:
            res[name] = fn()
            out[name] = fit_record(FIT, res[name], fs, scan, make_solid, ctx, dnh_rule=name in specs["fits"], shape_tag=shape_tag)        # E0i has no residual of its own: only its failure flags it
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
    si = g.get("si")                                                                                    # the corrected shape input (A4) or None = the old behaviour: the raw mesh to every fit
    rec: dict = {"celltag": c["celltag"], "scene": scene, "sensor": c["sensor"], "rung": c["rung"], "masks": masks, "capture": c["capture"], "iid": int(iid), "specs": specs_hash(specs), "fallback": specs.get("fallback", "none"),
                 "shape_input": shape_record(si), "truefit_run": bool(a.get("truefit", True))}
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
                cand = None
                if si is not None:                                                                       # A4: the corrected single-wall shape of the same solid, built once per mesh
                    if key not in g["cand"]:
                        g["cand"][key] = build_candidate(FIT, ms, si)
                    cand = g["cand"][key]
                if cand is not None and not cand["valid"]:                                              # not valid: not fitted; E0 (on the raw mesh) is still computed and kept
                    v = {"E0": e0_record(FIT, shape, start, scan)[1]}
                    v["E0"]["shape_input"] = RAW_TAG
                else:
                    v = run_all_fits(FIT, specs, shape, start, scan, lambda pl, ms=ms: C.Solid(ms.F, ms.c0, ms.pitch, pl.A, pl.t, order=1), {**ctx, "solid_centroid": ms.centroid},
                                     fit_shape=None if cand is None else cand["shape"], shape_tag=RAW_TAG if cand is None else "candidate")
                v.update(mesh_key=key, conv=row["conv"], ext_scale_rel=float(row["ext_scale_rel"]), s_ext_ml=float(row["extent_matched"]))
                if cand is not None:
                    v["shape_input"] = dict(cand["record"])
                views[f.id] = v
            except K.LeakError:
                raise
            except Exception as e:                                                                       # noqa: BLE001
                views[f.id] = {"error": repr(e)[:300], "tb": traceback.format_exc()[-600:]}
            finally:
                F._release(f)
        rec["views"] = views
        rec["n_usable"] = sum(1 for v in views.values() if "E0" in v)                                  # views with a mesh and E0 (the identity of E0 with S_ext is over these)
        rec["n_valid"] = sum(1 for v in views.values() if "E0" in v and (v.get("shape_input") or {}).get("valid", True))        # views that are fitted: a valid corrected shape (all of them in the old behaviour)
        rec["n_invalid"] = rec["n_usable"] - rec["n_valid"]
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
    rec["written_epoch"] = time.time()                                                                  # seconds since the epoch of the machine that wrote it: the run-2 gate compares it with the submission time
    K.write_json(dst, rec)
    return f"{c['celltag']} {rec['seconds']:.0f}s usable {rec['n_usable']} valid {rec['n_valid']}"


def work_group(pl: dict) -> str:
    """One group (scene, mask source): every cell that has no output yet."""
    from eval import s3dfit_fit as FIT
    a = pl
    root, out = Path(a["root"]), Path(a["out"])
    scene, masks, cells = pl["scene"], pl["masks"], pl["cells"]
    for c in cells:
        K.check_dev(c)
    specs = load_specs(Path(pl["specs"]) if pl.get("specs") else None)
    si = load_shape_input(pl.get("shape_input"))                                                        # None (no key) = the old behaviour: the raw mesh to every fit
    done = [out / "cells" / c["celltag"] / f"{scene}.json" for c in cells if (out / "cells" / c["celltag"] / f"{scene}.json").exists()]
    check_cell_tags(done, si)                                                                           # a finished cell is skipped: it must be one of THIS shape input (not a cell of another run)
    todo = [c for c in cells if not (out / "cells" / c["celltag"] / f"{scene}.json").exists()]
    if not todo:
        return f"{masks}/{scene}: skipped"
    iid = K.item_id_of(cells[0], root)
    cache = K.LayeredCache(out / "solidcache_local", root / "s3dfit" / "solidcache")
    g = {"iid": iid, "cache": cache, "vfiles": D.view_files(root / "s3deasy" / "views", masks, scene, iid), "shapes": {}, "cand": {}, "si": si, "true": None, "true_mesh": {}}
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
    ap.add_argument("--no-truefit", action="store_true", help="SAM x FIT only (run 2 of stage 2d: TRUE x FIT is not re-run; no truth file is opened)")
    ap.add_argument("--shape-input", type=Path, default=SHAPE_INPUT_DEFAULT, help="the corrected shape input of E0i, R7 and R8 on SAM 3D meshes (docs/S3D_FIT.md A4)")
    ap.add_argument("--raw-mesh", action="store_true", help="the old behaviour (run 1 of stage 2b): the raw SAM 3D mesh is handed to every fit; the corrected shape input is not used")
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
    si = None if a.raw_mesh else load_shape_input(a.shape_input)
    check_cell_tags(sorted((a.out / "cells").glob("*/*.json")) if (a.out / "cells").is_dir() else [], si)       # BEFORE anything is written: the folder must hold cells of this shape input only
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "fit_specs_used.json").write_text(json.dumps(specs, indent=1))
    (a.out / "shape_input_used.json").write_text(json.dumps({"record": shape_record(si), "file": None if si is None else {k: v for k, v in si.items()}}, indent=1))
    units = [(f"{g[0]['masks']}/{g[0]['scene']}", {"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(root), "out": str(a.out), "specs": str(a.specs), "truefit": not a.no_truefit,
                                                  "shape_input": None if a.raw_mesh else str(a.shape_input)})
             for g in RUN.groups_of(cells)]
    units = K.take_shard(units, a.shard)
    if a.limit:
        units = units[: a.limit]
    done, failed = K.run_units(units, work_group, a.workers, a.out / "fit_log.txt", a.nice)
    print(f"fitrun: {done} groups done, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
