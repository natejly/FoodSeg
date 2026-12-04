"""Gate-sigma demonstration (CPU, local, no cluster): the depth-noise estimate of the carve gate recomputed per frame subset from a scan folder, inside an otherwise unmodified run of the shipped stage.

A runtime hook on `foodscan.volume.depth_noise_sigma` (a module global read at call time inside `carve_plan`; no file of `foodscan/` is edited, the value is returned unchanged) records, for the
exact views and support plane the gate used, the per-view residuals |observed - predicted depth| of the table pixels (a copy of the loop of `depth_noise_sigma`: same stride 3, same +-20 mm band),
the camera elevations about the least-squares look-at point, the support-plane block of the run (tilt against gravity, gravity fallback) and the gate record of the run.  Subsets: all frames (must equal
the gate's own value), for a T2 scan the stock 24 frames (indices 0-23) and the 8 appended low frames, and an elevation split at 35 deg.

    python gate_sigma_pilot_demo.py ARM SCENE RUNG OUTDIR [WORKDIR]       ARM T0 | T2, RUNG B | P; pilot scans under /home/nate/data/foodseg_main/lowring/pilot/<arm>/scans/<scene>
    (the work copies of the run go to WORKDIR, default /home/nate/data/foodseg_par/posereal_gate/pilot_demo/run, and are deleted by the run; OUTDIR gets <arm>_<scene>_<rung>.json)

Rung B = shipped (exported, drifting) poses with the in-run refinement; rung P = spec ground-truth poses, refinement off (`eval.lowring_run.install_spec_gt`, the adapter of the lowring runs).
GT masks, oracle names, learned correction off, `volume="auto"`: the arguments of `eval.volseg_run.run_one` as `eval.surfbias_run` passes them.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

WT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WT))
sys.path.insert(0, str(WT / "pipeline"))

import numpy as np  # noqa: E402

PILOT = Path("/home/nate/data/foodseg_main/lowring/pilot")
WORK = Path("/home/nate/data/foodseg_par/posereal_gate/pilot_demo/run")


def per_view_residuals(views, plane, stride: int = 3, band: float = 0.02):
    """Per view: |observed - predicted| depth (m) of the table pixels the estimator keeps (copy of the loop of foodscan.volume.depth_noise_sigma)."""
    out = []
    for K, T, depth in views:
        d = depth[::stride, ::stride]
        v, u = np.mgrid[0:depth.shape[0]:stride, 0:depth.shape[1]:stride]
        dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
        slope = (dc @ T[:3, :3].T) @ plane.normal
        h0 = plane.height(T[:3, 3][None])[0]
        ok = (d > 0) & (slope < -1e-3)
        zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
        r = (d - zp)[ok & (np.abs(d - zp) < band)]
        out.append(np.abs(r))
    return out


def elevations(views, plane):
    """Elevation (deg) of every camera about the least-squares look-at point of the views (the dish centre), measured from the table plane."""
    C = np.array([T[:3, 3] for _, T, _ in views])
    A, b = np.zeros((3, 3)), np.zeros(3)
    for _, T, _ in views:
        c, f = T[:3, 3], T[:3, 2]
        P = np.eye(3) - np.outer(f, f)
        A += P
        b += P @ c
    ctr = np.linalg.solve(A, b)
    rel = C - ctr
    z = rel @ plane.normal
    rho = np.linalg.norm(rel - np.outer(z, plane.normal), axis=1)
    return np.degrees(np.arctan2(z, rho))


def sigma_of(parts) -> float | None:
    """The estimator's reduction: 1.4826 x median |r| over the pooled residuals, None below 2001 pixels (foodscan.volume.depth_noise_sigma)."""
    r = np.concatenate(parts) if parts else np.zeros(0)
    return float(1.4826 * np.median(r)) if len(r) > 2000 else None


def main() -> None:
    arm, scene, rung, outdir = sys.argv[1:5]
    work = Path(sys.argv[5]) if len(sys.argv) > 5 else WORK
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    sd = PILOT / arm / "scans" / scene
    import foodscan.volume as FV
    from eval import lowring_run as LR
    from eval import volseg_run as V

    LR.install_spec_gt()                       # P rung: spec-based GT poses (checked against the harness reconstruction), as in the lowring runs
    box: dict = {}
    orig = FV.depth_noise_sigma

    def hook(views, plane, stride: int = 3, band: float = 0.02):
        sig = orig(views, plane, stride, band)
        box["calls"] = box.get("calls", 0) + 1
        if box["calls"] == 1:                  # carve_plan calls it once per run
            box["sigma_m"] = sig
            box["per_view"] = per_view_residuals(views, plane, stride, band)
            box["elev"] = elevations(views, plane)
            box["n_views"] = len(views)
        return sig

    FV.depth_noise_sigma = hook
    t0 = time.time()
    try:
        res = V.run_one(sd, scene, rung, "gt", None, work, f"{arm}_{rung}", {}, None, None, "sam", 3.0)
    finally:
        FV.depth_noise_sigma = orig
    carve = (res.get("support") or {}).get("carve") or res.get("carve") or {}
    n = box["n_views"]
    pv = box["per_view"]
    el = box["elev"]
    sub = {"all": list(range(n))}
    if arm == "T2":
        sub["stock24 (frames 0-23)"] = list(range(24))
        sub["low8 (frames 24-31)"] = list(range(24, n))
    sub["elev>=35"] = [i for i in range(n) if el[i] >= 35.0]
    sub["elev<35"] = [i for i in range(n) if el[i] < 35.0]
    sig = {k: (None if sigma_of([pv[i] for i in idx]) is None else 1e3 * sigma_of([pv[i] for i in idx])) for k, idx in sub.items() if idx}
    sup = res.get("support") or {}
    plane_blk = {k: (v if isinstance(v, (int, float, str, bool, type(None))) else None) for k, v in (sup.get("plane") or {}).items()}
    views_blk = {k: (v if isinstance(v, (int, float, str, bool, type(None))) else None) for k, v in (sup.get("views") or {}).items()}
    out = {"arm": arm, "scene": scene, "rung": rung, "seconds": round(time.time() - t0, 1), "pipeline_version": res.get("pipeline_version"),
           "plane": plane_blk, "views_policy": views_blk, "pose_refine_mode": (((sup.get("pose_correct") or {}).get("refine")) or {}).get("mode"),
           "gate_run": {k: carve.get(k) for k in ("mode", "used", "why", "sigma_mm", "margin_mm", "gate_centre")},
           "sigma_hook_all_mm": None if box["sigma_m"] is None else 1e3 * box["sigma_m"], "n_views": n,
           "subset_sigma_mm": sig, "subset_n_frames": {k: len(v) for k, v in sub.items() if v},
           "per_view": [{"i": i, "n_px": int(len(pv[i])), "med_abs_mm": (None if not len(pv[i]) else 1e3 * float(np.median(pv[i]))), "elev_deg": float(el[i])} for i in range(n)]}
    (outdir / f"{arm}_{scene}_{rung}.json").write_text(json.dumps(out, indent=1))
    print(arm, scene, rung, "run sigma", carve.get("sigma_mm"), "hook all", out["sigma_hook_all_mm"], "subsets", {k: (None if v is None else round(v, 3)) for k, v in sig.items()}, "gate", carve.get("used"), flush=True)


if __name__ == "__main__":
    main()
