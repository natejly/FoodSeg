"""Thin wrapper over `eval.lowring_run.main` (unchanged) for the posereal study (docs/POSE_REALISTIC.md section 3, 'Runner').  Same command line as `eval.lowring_run`:

    python -m eval.par_posereal_run --list LIST --out ROOT --tag TAG --rungs B [--kw '{"pose_refine": false}'] [--sigma-hook] [--shard i --nshards n]

What it adds.  For every scan it runs, a sidecar `<scene>.pose.json` next to the run json (ROOT/<tag>/<rung>/<set>/<scene>.json) records

  * the refinement mode of the run: refine (accepted) | refused | none (refinement ran but had too few views / no depth) | off (the run switched it off) | not_called, and the scalars of the
    refinement info (held-out gains, moves, view step, gauge, noise estimate);
  * the poses the pipeline was GIVEN (the scan's `transform`s as `Scan(poses="arkit")` read them) and the poses the FUSION USED (the refinement's output: the accepted refinement, else the given poses
    unchanged), as scalar error summaries against the spec GT (`eval.posefix_poseerr.summarize`: raw and rigid-aligned, translation mm / rotation deg; the GT is `eval.gsr_common.spec_gt_poses`,
    never the harness `gt_poses`) and the motion of the refinement (given -> used);
  * the support-plane block of the run (tilt against gravity, gravity fallback) that the run json of `eval.surfbias_run` does not keep.

How.  Two runtime hooks, restored after every scan (the pattern of `eval.posefix_harness._patched`; no file of `foodscan/` is touched): `foodscan.pose_refine.pose_refine` (poses in, poses out, info) and
`foodscan.run_meal.run` (the result's `support` block); and `eval.surfbias_run.run_scene` is wrapped so that the hooks are armed per scan and the sidecar is written after it.  The run json itself,
its numbers and its skip / resume behaviour are those of `eval.lowring_run` / `eval.surfbias_run`.

Sigma hook (amendment A2 item 5, only with `--sigma-hook`: the tier-1b runs, A3 item 15; the tier-1 runs are exactly those declared before A2).  A runtime hook on `foodscan.volume.depth_noise_sigma` (the
module global `carve_plan` reads at call time; the VALUE IS RETURNED UNCHANGED, whatever the recording does) copies the loop of the estimator and records, for the very views and support plane the gate
used, the histogram of |observed - predicted table depth| per view (200 bins of 0.1 mm over 0-20 mm: the estimator's own +-20 mm band), the pixel count per view, and which frame each view is (a
pass-through recorder on `foodscan.run_meal.depth_views`, which builds the list of views from `scan.good_frames`: it changes nothing).  The sidecar then holds, in `sigma`, those histograms, the views'
TRUE camera elevations (spec GT: `eval.par_posereal.true_elevation_rows`), the plane's tilt against gravity and the gravity-fallback flag; the aggregator rebuilds sigma for any frame subset from them
(`eval.par_posereal_1b`).  Cost: a second pass over the depth images, about a second per scan.
"""
from __future__ import annotations

import contextlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from eval import posefix_poseerr as PE
from eval.gsr_common import spec_gt_poses
from eval.par_posereal import SIGMA_BIN_MM, SIGMA_BINS, true_elevation_rows

INFO_SKIP = ("timing", "stages")


def _py(v):
    return v.item() if isinstance(v, (np.integer, np.floating, np.bool_)) else v


def scalars(d) -> dict:
    """The JSON scalars of a dict (numpy scalars converted); nested containers dropped."""
    return {k: _py(v) for k, v in (d or {}).items() if k not in INFO_SKIP and isinstance(_py(v), (int, float, str, bool, type(None)))}


@contextlib.contextmanager
def install_hooks(box: dict):
    """Arm the two runtime hooks for one scan; `box` receives idx, given_cv, used_cv, info, support (poses in the OpenCV camera convention of foodscan, as Scan.frames[i].T_cw).  Restored on exit."""
    import foodscan.pose_refine as PR
    import foodscan.run_meal as RM
    pr0, run0 = PR.pose_refine, RM.run

    def cap(scan, **kw):
        box["pr_calls"] = box.get("pr_calls", 0) + 1
        box["idx"] = [int(f.index) for f in scan.frames]
        box["given_cv"] = np.array([f.T_cw for f in scan.frames], float)            # before the call: a copy of what the pipeline was given
        out, info = pr0(scan, **kw)
        box["used_cv"] = np.array([out[i] for i in box["idx"]], float)             # the poses the fusion uses (= the given ones when the refinement refuses)
        box["info"] = info
        return out, info

    def run(*a, **k):
        r = run0(*a, **k)
        if isinstance(r, dict):
            box["support"] = r.get("support")
        return r

    PR.pose_refine, RM.run = cap, run
    try:
        yield box
    finally:
        PR.pose_refine, RM.run = pr0, run0


def per_view_abs_residuals(views, plane, stride: int = 3, band: float = 0.02) -> list:
    """Per view the |observed - predicted| depth (m) of the table pixels the gate's estimator keeps: a copy of the loop of `foodscan.volume.depth_noise_sigma` (every `stride`-th pixel, rays that meet the plane,
    residual inside +-`band`).  The estimator's value is 1.4826 x the median of the concatenation of these arrays (None when it has 2000 pixels or fewer): a test pins the equality."""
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


def hist_counts(r_abs: np.ndarray) -> list:
    """Counts of |residual| (m) in SIGMA_BINS bins of SIGMA_BIN_MM over [0, SIGMA_BINS x SIGMA_BIN_MM) mm (a residual is below the estimator's 20 mm band; the last bin takes any rounding overflow)."""
    i = np.minimum((np.asarray(r_abs, float) * 1e3 / SIGMA_BIN_MM).astype(np.int64), SIGMA_BINS - 1)
    return [int(x) for x in np.bincount(i, minlength=SIGMA_BINS)]


@contextlib.contextmanager
def install_sigma_hook(box: dict):
    """Arm the gate-sigma hook for one scan (module doc): `box["sigma"]` receives calls, sigma_hook_m (the value returned), n_views, stride, band_mm, hist (one count list per view), n_px, view_index (the frame
    `index` of every view, None when it cannot be established).  `carve_plan` calls the estimator once per run; only the first call is recorded.  A failure of the recording is noted in `error` and never reaches
    the run: the estimator's own value is returned in every case.  Restored on exit."""
    import foodscan.run_meal as RM
    import foodscan.volume as FV
    sig0, dv0 = FV.depth_noise_sigma, RM.depth_views
    s = box.setdefault("sigma", {"calls": 0})
    built: list = []

    def depth_views(scan, *a, **k):
        views = dv0(scan, *a, **k)
        try:
            stride = k.get("stride", a[0] if a else 2)
            built.append((views, [int(f.index) for f in scan.good_frames(stride)]))
        except Exception as e:                                                          # noqa: BLE001
            s["error_views"] = repr(e)
        return views

    def depth_noise_sigma(views, plane, stride: int = 3, band: float = 0.02):
        out = sig0(views, plane, stride, band)
        s["calls"] += 1
        if s["calls"] == 1:
            try:
                res = per_view_abs_residuals(views, plane, stride, band)
                idx = next((ix for v, ix in reversed(built) if v is views), None)
                s.update(sigma_hook_m=out, n_views=len(views), stride=int(stride), band_mm=1e3 * float(band), hist=[hist_counts(r) for r in res], n_px=[int(len(r)) for r in res],
                         view_index=idx if idx is not None and len(idx) == len(views) else None)
            except Exception as e:                                                      # noqa: BLE001
                s["error"] = repr(e)
        return out

    FV.depth_noise_sigma, RM.depth_views = depth_noise_sigma, depth_views
    try:
        yield box
    finally:
        FV.depth_noise_sigma, RM.depth_views = sig0, dv0


def sigma_block(sbox: dict, rows: list, elev_rows, plane: dict | None) -> dict:
    """The `sigma` block of the sidecar from the hook record: the per-view histograms and pixel counts, the frame index and the TRUE camera elevation (spec GT, `elev_rows` aligned to the rows of
    frames.jsonl) of every view, the plane tilt against gravity and the gravity-fallback flag.  `recorded` is False when the gate never called the estimator or the recording failed."""
    blk: dict = {"schema": 1, "recorded": "hist" in sbox, "calls": int(sbox.get("calls", 0))}
    for k in ("error", "error_views"):
        if k in sbox:
            blk[k] = sbox[k]
    if "hist" not in sbox:
        return blk
    sig = sbox["sigma_hook_m"]
    blk.update(sigma_hook_mm=None if sig is None else 1e3 * float(sig), n_views=int(sbox["n_views"]), stride=sbox["stride"], band_mm=sbox["band_mm"], bins=SIGMA_BINS, bin_mm=SIGMA_BIN_MM,
               n_px=sbox["n_px"], hist=sbox["hist"], view_index=sbox["view_index"], elev_true_deg=None,
               plane_tilt_deg=(plane or {}).get("tilt_deg"), gravity_fallback=(plane or {}).get("gravity_fallback"))
    if sbox["view_index"] is not None and elev_rows is not None and len(elev_rows) == len(rows):
        pos = {int(r["index"]): j for j, r in enumerate(rows)}
        blk["elev_true_deg"] = [float(elev_rows[pos[i]]) if i in pos else None for i in sbox["view_index"]]
    return blk


def _to_arkit(P_cv: np.ndarray) -> np.ndarray:
    return np.einsum("nij,jk->nik", np.asarray(P_cv, float), np.linalg.inv(PE.ARKIT_TO_CV))


def refine_requested(rung: str, kw: dict) -> bool:
    """Effective `pose_refine` of a run: the rung P switches it off (eval.volseg_run.rung_spec), an explicit kw overrides."""
    eff = {**({"pose_refine": False} if "P" in rung else {}), **(kw or {})}
    return bool(eff.get("pose_refine", True))


def build_sidecar(sd, rung: str, kw: dict, box: dict, G: np.ndarray | None, rows: list, seconds: float | None = None, elev_rows=None) -> dict:
    """The sidecar of one run (pure function of the hook record, the spec GT and the scan's frames.jsonl rows).  G: spec GT in frames.jsonl order (None: no spec, pose errors skipped).  elev_rows: the true camera
    elevation of every row (spec GT, `eval.par_posereal.true_elevation_rows`), used by the `sigma` block that the gate-sigma hook (`--sigma-hook`) leaves in `box`."""
    sd = Path(sd)
    side: dict = {"schema": 1, "scene": sd.name, "scan": str(sd), "rung": rung, "kw": scalars(kw), "refine_requested": refine_requested(rung, kw), "seconds": seconds}
    info = box.get("info")
    if info is not None:
        side["refine_mode"] = str(info.get("mode", "?"))
        side["refine_info"] = scalars(info)
    else:
        side["refine_mode"] = "off" if not side["refine_requested"] else "not_called"
        side["refine_info"] = {}
    sup = box.get("support") or {}
    side["plane"] = scalars(sup.get("plane"))
    if "sigma" in box:                                                                 # armed by --sigma-hook (tier 1b): histograms, true elevations, plane tilt and gravity fallback
        side["sigma"] = sigma_block(box["sigma"], rows, elev_rows, side["plane"])
    rres = ((sup.get("pose_correct") or {}).get("refine") or {})
    side["refine_mode_from_result"] = rres.get("mode")
    idx_rows = [int(r["index"]) for r in rows]
    if "idx" in box:
        idx = box["idx"]
        given = _to_arkit(box["given_cv"])
        used = _to_arkit(box["used_cv"])
    else:                                                                              # refinement did not run: the given poses are the frames.jsonl transforms and the fusion used them as given
        idx = idx_rows
        given = used = np.array([r["transform"] for r in rows], float)
    side["n_frames"] = len(idx)
    if G is None:
        side["qa_error"] = "spec GT not found"
        return side
    if len(G) != len(idx_rows):
        side["qa_error"] = f"{len(idx_rows)} rows but {len(G)} GT poses"
        return side
    pos = {i: k for k, i in enumerate(idx_rows)}
    try:
        Gs = np.array([G[pos[i]] for i in idx], float)
    except KeyError as e:
        side["qa_error"] = f"frame index {e} not in frames.jsonl"
        return side
    if "P" in rung:                       # rungs P / NP write the spec GT poses into the work copy (eval.volseg_run.setup): the fusion was given and used them, not the scan's exported poses
        given = used = Gs.copy()
        side["poses_replaced_by_gt"] = True
    side["given"] = scalars(PE.summarize(given, Gs))
    side["used"] = scalars(PE.summarize(used, Gs))
    mv = np.linalg.norm(used[:, :3, 3] - given[:, :3, 3], axis=1) * 1e3
    rv = PE.rot_angle_deg(given[:, :3, :3], used[:, :3, :3])
    side["moved"] = {"t_mm_med": float(np.median(mv)), "t_mm_max": float(mv.max()), "r_deg_med": float(np.median(rv)), "r_deg_max": float(rv.max())}
    return side


def write_sidecar(out_root, tag: str, rung: str, sset: str, scene: str, side: dict) -> Path:
    p = Path(out_root) / tag / rung / sset / f"{scene}.pose.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(side, default=float))
    os.replace(tmp, p)
    return p


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    sigma_hook = "--sigma-hook" in argv                         # ours, not lowring_run's: taken out of the arguments handed on
    argv = [x for x in argv if x != "--sigma-hook"]
    from eval import lowring_run as LR
    from eval import surfbias_run as SB
    run_scene0 = SB.run_scene

    def run_scene(sd, sset, rung, out_root, tag, kw, *a, **k):
        box: dict = {}
        t0 = time.time()
        with contextlib.ExitStack() as stack:
            stack.enter_context(install_hooks(box))
            if sigma_hook:
                stack.enter_context(install_sigma_hook(box))
            res = run_scene0(sd, sset, rung, out_root, tag, kw, *a, **k)
        sec = round(time.time() - t0, 1)
        try:
            rows = [json.loads(ln) for ln in (Path(sd) / "frames.jsonl").read_text().splitlines() if ln.strip()]
            elev = None
            if sigma_hook:
                try:
                    elev = true_elevation_rows(sd)
                except Exception as e:                                                  # noqa: BLE001  the histograms are still recorded; the elevation split of this scene is then unavailable
                    print(f"[par_posereal_run] true elevations of {Path(sd).name} failed: {e!r}", flush=True)
            write_sidecar(out_root, tag, rung, sset, Path(sd).name, build_sidecar(sd, rung, kw, box, spec_gt_poses(Path(sd)), rows, sec, elev))
        except Exception as e:                                                          # noqa: BLE001  the run json is what counts; a missing sidecar shows up in the aggregation
            print(f"[par_posereal_run] sidecar of {Path(sd).name} failed: {e!r}", flush=True)
        return res

    SB.run_scene = run_scene
    try:
        LR.main(argv)
    finally:
        SB.run_scene = run_scene0


if __name__ == "__main__":
    main()
