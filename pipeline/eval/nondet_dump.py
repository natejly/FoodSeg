"""Dump the intermediates of one run_meal run (mode A of mf3d_e2e_run on a NV-3D / MF3D scan) to an npz, to find where two runs of the same scan first diverge.

    python -m eval.nondet_dump SCAN_DIR OUT.npz [--threads N]      # SCAN_DIR = <scans>/orbit/<key> (a symlink view is made next to OUT)
    python -m eval.nondet_dump --diff A.npz B.npz                  # stage-by-stage comparison
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

STAGES = ("pts", "plane", "sigma_mm", "margin_mm", "labels", "item_pts", "cand", "votes", "keep", "carved_ml", "envelope_ml", "total_ml")


def run_dump(scan: Path, out: Path) -> dict:
    from eval.mf3d_e2e_run import make_view, oracle_name
    from foodscan import run_meal as rm, volume as V
    view = make_view(scan, out.parent / (out.stem + "_view"))
    gt = json.loads((scan / "gt.json").read_text())
    D: dict = {}
    f0, p0, c0, l0, s0 = rm.fuse, rm.fit_support_plane_info, rm.carve_plan, rm.lift_for_meal, V.carve_survivors

    def fuse(*a, **k):
        r = f0(*a, **k)
        D["pts"] = np.asarray(r[1].points).copy()
        D["mesh_verts"] = np.asarray(r[0].vertices).copy()
        return r

    def plane(*a, **k):
        r = p0(*a, **k)
        D["plane"] = np.r_[r[0].normal, r[0].d]
        D["plane_ninl"] = np.array([r[1]["n_inliers"]])
        return r

    def plan(*a, **k):
        r = c0(*a, **k)
        D["sigma_mm"] = np.array([r[2]["sigma_mm"]]); D["margin_mm"] = np.array([r[1] * 1e3])
        return r

    def lift(*a, **k):
        r = l0(*a, **k)
        D["labels"] = np.asarray(r.lift_label).copy()
        return r

    def surv(X, views, margin=0.004, min_votes=1, pix_off=0.5, carve_no_return=False):
        """carve_survivors, plus the per-point vote count."""
        votes = np.zeros(len(X), np.int16); keep = np.ones(len(X), bool)
        for K, T, depth in views:
            idx = np.nonzero(keep)[0]
            if len(idx) == 0:
                break
            c = (X[idx] - T[:3, 3]) @ T[:3, :3]; z = c[:, 2]; zs = np.where(z > 1e-6, z, 1.0)
            u = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2] + pix_off).astype(int)
            v = np.floor(K[1, 1] * c[:, 1] / zs + K[1, 2] + pix_off).astype(int)
            h, w = depth.shape
            ins = (z > 1e-6) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
            d = np.full(len(idx), -1.0); d[ins] = depth[v[ins], u[ins]]
            d = np.where(d > 0, d, np.inf if carve_no_return else -1.0); d[~ins] = -1.0
            votes[idx[z < d - margin]] += 1
            keep &= votes < min_votes
        D["cand"] = X.copy(); D["votes"] = votes; D["keep"] = keep; D["min_votes"] = np.array([min_votes])
        return keep

    rm.fuse, rm.fit_support_plane_info, rm.carve_plan, rm.lift_for_meal, V.carve_survivors = fuse, plane, plan, lift, surv
    c1 = rm.carve_item_volume

    def civ(item_pts, *a, **k):
        D["item_pts"] = np.asarray(item_pts).copy()
        r = c1(item_pts, *a, **k)
        D["carved_ml"] = np.array([r[0]])
        return r

    rm.carve_item_volume = civ
    try:
        res = rm.run(view, masks_dir=view / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume="auto", carve_legacy=True)
    finally:
        rm.fuse, rm.fit_support_plane_info, rm.carve_plan, rm.lift_for_meal, V.carve_survivors = f0, p0, c0, l0, s0
        rm.carve_item_volume = c1
    D["envelope_ml"] = np.array([res["items"][0]["volume_envelope_ml"]]); D["total_ml"] = np.array([res["totals"]["volume_ml"]])
    np.savez(out, **D)
    return res


def maxdiff(a, b):
    if a.shape != b.shape:
        return f"SHAPE {a.shape} vs {b.shape}"
    if a.dtype == bool or np.issubdtype(a.dtype, np.integer):
        return f"{int((a != b).sum())} / {a.size} differ"
    d = np.abs(a - b)
    return f"max {d.max():.3g}, n differ {int((d > 0).sum())} / {a.size}"


def diff(pa: Path, pb: Path) -> None:
    A, B = np.load(pa), np.load(pb)
    for k in A.files:
        if k in B.files:
            print(f"  {k:10s} {maxdiff(A[k], B[k])}")
    if "pts" in A.files and A["pts"].shape == B["pts"].shape:
        d = np.abs(A["pts"] - B["pts"]).max(1)
        print(f"  pts: rows with |dx|>1e-7: {(d > 1e-7).sum()}, >1e-5: {(d > 1e-5).sum()}, >1e-3: {(d > 1e-3).sum()}")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path); ap.add_argument("b", type=Path)
    ap.add_argument("--diff", action="store_true")
    args = ap.parse_args()
    if args.diff:
        diff(args.a, args.b)
    else:
        run_dump(args.a, args.b)
