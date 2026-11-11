"""Diagnose what pose_refine does to a scan: per-frame motion by DoF, object-mask reprojection consistency, held-out residual by region.

    python -m eval.pose_refine_diag SCAN_DIR MASKS_DIR [--force] [--kw JSON]

Mask consistency: every object (food-labelled mask) depth pixel of view i is reprojected into view j with the pose set under test; we report
the fraction landing inside j's food mask (silhouette precision), the median signed pixel distance outside it, and the depth residual of
food pixels against j's depth map. Pairs are the same for every pose set, so before/after are comparable.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from foodscan.loader import Scan
from foodscan.pose_refine import pose_refine, food_masks, mask_consistency
from foodscan.run_meal import ARKIT_UP


def motion_by_dof(P0: dict, P1: dict, up: np.ndarray, tilt_n: np.ndarray | None = None) -> dict:
    """World-frame camera-centre shift split into vertical (along `up`) / horizontal, rotation split into yaw about `up` and tilt."""
    ks = sorted(P0)
    dv, dh, yaw, tilt = [], [], [], []
    for k in ks:
        d = P1[k][:3, 3] - P0[k][:3, 3]
        dv.append(d @ up); dh.append(np.linalg.norm(d - (d @ up) * up))
        R = P1[k][:3, :3] @ P0[k][:3, :3].T
        c = np.clip((np.trace(R) - 1) / 2, -1, 1); th = np.arccos(c)
        ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); ax = ax / max(np.linalg.norm(ax), 1e-12)
        yaw.append(np.degrees(th * (ax @ up))); tilt.append(np.degrees(th * np.linalg.norm(ax - (ax @ up) * up)))
    f = lambda a: dict(med=float(np.median(np.abs(a))), p90=float(np.percentile(np.abs(a), 90)), max=float(np.abs(a).max()))
    return dict(vert_mm={k: 1e3 * v for k, v in f(np.array(dv)).items()}, horiz_mm={k: 1e3 * v for k, v in f(np.array(dh)).items()},
                yaw_deg=f(np.array(yaw)), tilt_deg=f(np.array(tilt)), vert_signed_mm=[round(1e3 * x, 1) for x in dv[::max(1, len(dv) // 12)]])


def radial_tangential(scan, fm, P0: dict, P1: dict, up: np.ndarray) -> dict:
    """Horizontal camera-centre shift relative to the food centroid: radial (along centroid -> camera; an orbit 'breathing' mode that the
    depth data barely constrains) vs tangential, plus the mean (a common translation)."""
    from foodscan.pose_refine import _prepare, _world
    frames = list(scan.frames)[::4]
    views = _prepare(frames, None, 4, 0.8, 1, 9, False, fm)
    W = _world(views, [P0[f.index] for f in frames])
    c = np.concatenate([w[0][v["food"]] for w, v in zip(W, views) if "food" in v]).mean(0)
    rad, tan, common = [], [], []
    for f in scan.frames:
        d = P1[f.index][:3, 3] - P0[f.index][:3, 3]
        r = P0[f.index][:3, 3] - c
        r = r - (r @ up) * up
        rn = r / np.linalg.norm(r)
        dh = d - (d @ up) * up
        rad.append(dh @ rn); tan.append(np.linalg.norm(dh - (dh @ rn) * rn)); common.append(dh)
    common = np.mean(common, 0)
    return dict(radial_mean_mm=1e3 * float(np.mean(rad)), radial_std_mm=1e3 * float(np.std(rad)), tangential_med_mm=1e3 * float(np.median(tan)),
                common_horizontal_mm=1e3 * float(np.linalg.norm(common)), orbit_radius_mm=1e3 * float(np.mean([np.linalg.norm((P0[f.index][:3, 3] - c) - ((P0[f.index][:3, 3] - c) @ up) * up) for f in scan.frames])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan"); ap.add_argument("masks")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--kw", default="{}")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    scan = Scan(a.scan, poses="arkit")
    kw = json.loads(a.kw)
    if a.force:
        kw["force"] = True
    fm = food_masks(a.masks, scan.frames)
    if kw.pop("use_masks", False):
        kw["masks"] = fm
    P1, info = pose_refine(scan, up_hint=ARKIT_UP, **kw)
    P0 = {f.index: np.array(f.T_cw, float) for f in scan.frames}
    up = np.asarray(ARKIT_UP, float)
    out = dict(info={k: v for k, v in info.items() if not isinstance(v, (list, dict))}, motion=motion_by_dof(P0, P1, up))
    out["mask_consistency"] = {"before": mask_consistency(scan, fm, P0), "after": mask_consistency(scan, fm, P1)}
    out["radial"] = radial_tangential(scan, fm, P0, P1, up)
    print(json.dumps(out, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
