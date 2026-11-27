"""Pose error before/after pose_refine (and the feature correction) on drifted NV-3D scans, against the GT poses of the clean-pose render.

    python -m eval.pose_refine_nv3d SCANS_DD SCANS_D OUT_DIR CFG_NAME 'JSON kwargs for pose_refine' [--shard i --nshards n] [--keys a,b] [--method refine|feature]

Per scan one JSON: pose error (camera-centre mm, rotation deg, per frame) after the best rigid alignment to GT (Umeyama, no scale), for the
original (drifted) poses and the refined ones, plus pose_refine's info. Split: dev if crc32(key) % 2 == 0 else test (fixed).
"""
from __future__ import annotations

import argparse
import json
import time
import zlib
from pathlib import Path

import numpy as np

from foodscan.loader import _ARKIT_TO_CV, Scan


def split(key: str) -> str:
    return "dev" if zlib.crc32(key.encode()) % 2 == 0 else "test"


def gt_poses(scan_d: Path) -> dict:
    rows = [json.loads(l) for l in (scan_d / "frames.jsonl").read_text().splitlines() if l.strip()]
    return {r["index"]: np.array(r["transform"]) @ _ARKIT_TO_CV for r in rows}


def pose_err(P: np.ndarray, G: np.ndarray):
    """P, G: (n,4,4). Best rigid alignment of P onto G (centres + rotation), returns per-frame (mm, deg)."""
    A, B = P[:, :3, 3], G[:, :3, 3]
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    et = np.linalg.norm((A - ca) @ R.T - (B - cb), axis=1) * 1e3
    er = [np.degrees(np.arccos(np.clip((np.trace(R @ p[:3, :3] @ g[:3, :3].T) - 1) / 2, -1, 1))) for p, g in zip(P, G)]
    # scene-point error: the point nearest to all GT optical axes (the object), seen from each frame: estimate vs GT world position
    z, o = G[:, :3, 2], G[:, :3, 3]
    M = sum(np.eye(3) - np.outer(a, a) for a in z)
    c0 = np.linalg.solve(M, sum((np.eye(3) - np.outer(a, a)) @ b for a, b in zip(z, o)))
    ep = []
    for p, g in zip(P, G):
        pc = np.linalg.inv(g) @ np.r_[c0, 1.0]
        ep.append((R @ (p @ pc)[:3] + (cb - R @ ca)) - c0)
    ep = np.array(ep)
    return et, np.array(er), np.linalg.norm(ep, axis=1) * 1e3, np.abs(ep[:, 1]) * 1e3, np.linalg.norm(ep[:, [0, 2]], axis=1) * 1e3, ep * 1e3     # total, vertical (world y), horizontal, vectors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans_dd", type=Path)
    ap.add_argument("scans_d", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("cfg")
    ap.add_argument("kwargs", nargs="?", default="{}")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--keys", default="")
    ap.add_argument("--method", default="refine", choices=["refine", "feature"])
    ap.add_argument("--only", default="", help="dev | test")
    ap.add_argument("--variant", default="orbit")
    ap.add_argument("--consistency", action="store_true", help="also store silhouette / food-depth consistency of the drifted, refined and GT pose sets (needs --masks-sub)")
    ap.add_argument("--masks-sub", default="", help="e.g. gt/masks: load food masks from SCAN/<this> and pass masks= to pose_refine (silhouette term / object-region check)")
    a = ap.parse_args()
    kw = json.loads(a.kwargs)
    od = a.out / a.cfg
    od.mkdir(parents=True, exist_ok=True)
    keys = sorted(p.name for p in (a.scans_dd / a.variant).iterdir() if (p / "frames.jsonl").exists())
    if a.keys:
        keys = [k for k in keys if k in a.keys.split(",")]
    if a.only:
        keys = [k for k in keys if split(k) == a.only]
    for n, key in enumerate(keys):
        if n % a.nshards != a.shard or (od / f"{key}.json").exists():
            continue
        t0 = time.time()
        scan = Scan(a.scans_dd / a.variant / key, poses="arkit")
        G = gt_poses(a.scans_d / a.variant / key)
        idx = [f.index for f in scan.frames]
        P0 = np.array([f.T_cw for f in scan.frames])
        Gm = np.array([G[i] for i in idx])
        if a.method == "refine":
            from foodscan.pose_refine import pose_refine
            if a.masks_sub:
                from foodscan.pose_refine import food_masks
                kw["masks"] = food_masks(a.scans_dd / a.variant / key / a.masks_sub, scan.frames)
            Q, info = pose_refine(scan, **kw)
        else:
            from foodscan.pose_correct import pose_correct
            Q, info = pose_correct(scan, **kw)
        P1 = np.array([Q[i] for i in idx])
        e0, r0, p0, v0, h0, ev0 = pose_err(P0, Gm)
        e1, r1, p1, v1, h1, ev1 = pose_err(P1, Gm)
        info = {k: (v if not isinstance(v, (np.floating, np.integer)) else v.item()) for k, v in info.items() if not isinstance(v, (list, np.ndarray))}
        zh = Gm[:, :3, 2] * np.array([1.0, 0.0, 1.0]); zh /= np.maximum(np.linalg.norm(zh, axis=1, keepdims=True), 1e-9)      # GT horizontal viewing direction per frame
        mc = dict(rad0=(ev0 * zh).sum(1).tolist(), rad1=(ev1 * zh).sum(1).tolist())      # scene-point error along the viewing direction (mm): orbit 'breathing'
        if a.consistency:      # pose-set diagnostics on every view pair: silhouette residual / violation share, food-point depth residual (drift, result, GT)
            from foodscan.pose_refine import food_masks, mask_consistency
            fm = food_masks(a.scans_dd / a.variant / key / a.masks_sub, scan.frames)
            mc.update({n: mask_consistency(scan, fm, dict(zip(idx, PP))) for n, PP in (("mc0", P0), ("mc1", P1), ("mcg", Gm))})
        json.dump(dict(key=key, **mc, split=split(key), n=len(idx), e0=e0.tolist(), r0=r0.tolist(), e1=e1.tolist(), r1=r1.tolist(), p0=p0.tolist(), p1=p1.tolist(), ev0=ev0.tolist(), ev1=ev1.tolist(), v0=v0.tolist(), v1=v1.tolist(), h0=h0.tolist(), h1=h1.tolist(), info=info,
                       sec=time.time() - t0), open(od / f"{key}.json", "w"))
        print(key, split(key), info.get("mode"), f"cam {e0.mean():.1f}->{e1.mean():.1f} mm pt {p0.mean():.1f}->{p1.mean():.1f} mm {r0.mean():.2f}->{r1.mean():.2f} deg", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
