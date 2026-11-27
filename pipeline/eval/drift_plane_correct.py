"""Per-view table-plane pose correction (software only, no markers), applied to the poses BEFORE fuse / carve.

    from eval.drift_plane_correct import correct_poses
    poses, info = correct_poses(Scan(dir, poses="arkit"))     # {frame.index: corrected 4x4 camera-to-world}, per-view diagnostics

Per view: back-project the depth (conf >= min_conf, <= max_depth) with the recorded pose, keep the points within `band` of the current
consensus table plane, RANSAC-fit a plane (3 mm) and refine by least squares. The consensus plane = median normal of all views, offset =
median height of the per-view table centroids along it. Each view then gets the 3-DOF rigid correction that puts its table plane on the
consensus plane with minimal motion: rotation n_v -> n_consensus about the view's table centroid c_v (tilt: roll + pitch), then a shift
along the consensus normal (z offset). In-plane x, y, yaw are unobservable from a plane and are left alone. Iterated `iters` times.
Guards: a view with < `min_pts` table points, a tilt > `max_tilt_deg` or a shift > `max_shift` is left unchanged.

CLI (symlink views with corrected frames.jsonl, for run_meal / mf3d_e2e_run --view-root):
    python -m eval.drift_plane_correct views SRC_ROOT DST_ROOT [--variants orbit] [--keys a,b]  (SRC_ROOT/<variant>/<key>/ scans)
    python -m eval.drift_plane_correct scan SRC_SCAN DST_SCAN                                   (one scan dir)
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

from foodscan.volume import Plane, fit_support_plane_info

_FLIP = np.diag([1.0, -1.0, -1.0, 1.0])      # loader._ARKIT_TO_CV (its own inverse)


def _rot_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Minimal rotation taking unit vector a to unit vector b (Rodrigues)."""
    v = np.cross(a, b); s = np.linalg.norm(v); c = float(a @ b)
    if s < 1e-12:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)


def _backproject(f, stride: int, min_conf: int, max_depth: float, T: np.ndarray) -> np.ndarray:
    full = f.masked_depth(min_conf=min_conf, max_depth=max_depth)
    d = full[::stride, ::stride]
    v, u = np.mgrid[0:full.shape[0]:stride, 0:full.shape[1]:stride]
    K = f.K_depth; ok = d > 0
    pc = np.stack([(u - K[0, 2]) / K[0, 0] * d, (v - K[1, 2]) / K[1, 1] * d, d], -1)[ok]
    return pc @ T[:3, :3].T + T[:3, 3]


def _ransac_plane(p: np.ndarray, up: np.ndarray, thresh: float, rng, iters: int = 150):
    if len(p) > 4000:
        p = p[rng.choice(len(p), 4000, replace=False)]
    best, bn = None, -1
    for _ in range(iters):
        t = p[rng.integers(0, len(p), 3)]
        n = np.cross(t[1] - t[0], t[2] - t[0]); l = np.linalg.norm(n)
        if l < 1e-12:
            continue
        n /= l
        m = np.abs((p - t[0]) @ n) < thresh
        if m.sum() > bn:
            bn, best = m.sum(), m
    if best is None:
        return None
    for _ in range(2):                                             # least-squares refinement on the inliers
        c = p[best].mean(0); n = np.linalg.svd(p[best] - c, full_matrices=False)[2][-1]
        best = np.abs((p - c) @ n) < thresh
        if best.sum() < 50:
            return None
    c = p[best].mean(0); n = np.linalg.svd(p[best] - c, full_matrices=False)[2][-1]
    return (n if n @ up > 0 else -n), c, int(best.sum())


def correct_poses(scan, min_conf: int = 1, max_depth: float = 0.8, stride: int = 3, band: float = 0.02, thresh: float = 0.003,
                  iters: int = 2, min_pts: int = 300, max_tilt_deg: float = 3.0, max_shift: float = 0.03,
                  up_hint=(0.0, 1.0, 0.0), do_tilt: bool = True, do_shift: bool = True, seed: int = 0):
    frames = list(scan.frames)
    P = {f.index: np.array(f.T_cw, float) for f in frames}
    rng = np.random.default_rng(seed)
    up = np.asarray(up_hint, float)
    pool = np.concatenate([_backproject(f, 6, min_conf, max_depth, P[f.index]) for f in frames])
    plane0, _ = fit_support_plane_info(pool[rng.choice(len(pool), min(len(pool), 60000), replace=False)], up_hint=up)
    n_g, d_g = plane0.normal, plane0.d
    info = {"n_corrected": 0, "n_skipped": 0, "per_view": {}}
    for it in range(iters):
        fits = {}
        for f in frames:
            pw = _backproject(f, stride, min_conf, max_depth, P[f.index])
            cand = pw[np.abs(pw @ n_g + d_g) < band]
            r = _ransac_plane(cand, n_g, thresh, rng) if len(cand) >= min_pts else None
            if r is not None and r[2] >= min_pts:
                fits[f.index] = r
        if len(fits) < 3:
            break
        N = np.array([r[0] for r in fits.values()]); C = np.array([r[1] for r in fits.values()])
        n_g = np.median(N, 0); n_g /= np.linalg.norm(n_g)
        d_g = float(np.median(-(C @ n_g)))
        info["per_view"] = {}
        for i, (n_v, c_v, cnt) in fits.items():
            R = _rot_between(n_v, n_g) if do_tilt else np.eye(3)
            tilt = float(np.degrees(np.arccos(np.clip(n_v @ n_g, -1, 1))))
            s = -(c_v @ n_g + d_g) if do_shift else 0.0
            if tilt > max_tilt_deg or abs(s) > max_shift:
                info["per_view"][i] = dict(tilt=tilt, shift_mm=1e3 * s, skipped=True); continue
            T = P[i].copy()
            T[:3, :3] = R @ T[:3, :3]
            T[:3, 3] = R @ (T[:3, 3] - c_v) + c_v + s * n_g
            P[i] = T
            info["per_view"][i] = dict(tilt=tilt, shift_mm=1e3 * s, n=cnt)
    info["n_corrected"] = sum(1 for v in info["per_view"].values() if not v.get("skipped"))
    info["n_skipped"] = len(frames) - info["n_corrected"]
    return P, info


def write_scan_view(src: Path, dst: Path, poses: dict) -> None:
    """Symlink view of `src` whose frames.jsonl carries `poses` ({index: 4x4}); the source is never written."""
    dst.mkdir(parents=True, exist_ok=True)
    for n in os.listdir(src):
        if n in ("frames.jsonl", "masks", "lift.npz") or (dst / n).exists() or (dst / n).is_symlink():
            continue
        os.symlink((src / n).resolve(), dst / n)
    rows = [json.loads(l) for l in (src / "frames.jsonl").read_text().splitlines() if l.strip()]
    with open(dst / "frames.jsonl", "w") as fh:
        for r in rows:
            r = dict(r)
            if r["index"] in poses:
                r["transform"] = (np.asarray(poses[r["index"]]) @ _FLIP).tolist()      # Frame.T_cw (OpenCV) -> recorded ARKit transform
            fh.write(json.dumps(r) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["views", "scan"]); ap.add_argument("src", type=Path); ap.add_argument("dst", type=Path)
    ap.add_argument("--variants", default="orbit"); ap.add_argument("--keys", default="")
    ap.add_argument("--identity", action="store_true", help="write uncorrected views (baseline with the same view layout)")
    a = ap.parse_args()
    from foodscan.loader import Scan
    jobs = [(a.src, a.dst)] if a.cmd == "scan" else [
        (p.parent, a.dst / v / p.parent.name) for v in a.variants.split(",") for p in sorted((a.src / v).glob("*/gt.json"))
        if not a.keys or p.parent.name in a.keys.split(",")]
    for s, d in jobs:
        poses, info = ({}, {"n_corrected": 0}) if a.identity else correct_poses(Scan(s, poses="arkit"))
        write_scan_view(s, d, poses)
        (d / "plane_correct.json").write_text(json.dumps({k: v for k, v in info.items()}, default=float))
        print(s.name, info["n_corrected"], flush=True)


if __name__ == "__main__":
    main()
