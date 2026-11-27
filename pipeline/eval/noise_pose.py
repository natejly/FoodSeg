"""Pose-error instrument for the noise-robustness work: pose_refine on a (drifted, noisy) scan root against the GT poses of the
undrifted root, one JSON per scan (pose error before / after as in eval.pose_refine_nv3d, the refined poses, pose_refine's info).

    python -m eval.noise_pose SCANS GT_SCANS OUT_DIR CFG 'JSON kwargs for pose_refine' --keys-file F [--shard i --nshards n] [--masks-sub gt/masks]

kwargs default to run_meal.POSE_REFINE_DEFAULT_KW (use_masks true -> food masks from SCAN/<masks-sub>); the JSON REPLACES nothing, it updates the defaults.
GT frames.jsonl: SCANS and GT_SCANS must hold the same frame indices.  `refined` = {frame index: 16 floats, row-major T_cw (OpenCV camera-to-world)}.
"""
from __future__ import annotations

import argparse
import json
import time
import zlib
from pathlib import Path

import numpy as np

from eval.pose_refine_nv3d import gt_poses, pose_err, split
from foodscan.loader import Scan
from foodscan.pose_refine import food_masks, pose_refine

DEFAULT_KW = {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("gt", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("cfg")
    ap.add_argument("kwargs", nargs="?", default="{}")
    ap.add_argument("--keys-file", default="")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--masks-sub", default="gt/masks")
    ap.add_argument("--base-defaults", action="store_true", help="use the pose_refine function's own kwarg defaults (not DEFAULT_KW) as the base")
    a = ap.parse_args()
    kw = {} if a.base_defaults else dict(DEFAULT_KW)
    kw.update(json.loads(a.kwargs))
    use_masks = kw.pop("use_masks", False)
    od = a.out / a.cfg
    od.mkdir(parents=True, exist_ok=True)
    keys = sorted(p.name for p in (a.scans / "orbit").iterdir() if (p / "frames.jsonl").exists())
    if a.keys_file:
        want = set(Path(a.keys_file).read_text().strip().replace("\n", ",").split(","))
        keys = [k for k in keys if k in want]
    for n, key in enumerate(keys):
        if n % a.nshards != a.shard or (od / f"{key}.json").exists():
            continue
        t0 = time.time()
        scan = Scan(a.scans / "orbit" / key, poses="arkit")
        G = gt_poses(a.gt / "orbit" / key)
        idx = [f.index for f in scan.frames]
        P0 = np.array([f.T_cw for f in scan.frames])
        Gm = np.array([G[i] for i in idx])
        k2 = dict(kw)
        if use_masks:
            k2["masks"] = food_masks(a.scans / "orbit" / key / a.masks_sub, scan.frames)
        Q, info = pose_refine(scan, **k2)
        P1 = np.array([Q[i] for i in idx])
        e0, r0, p0, v0, h0, ev0 = pose_err(P0, Gm)
        e1, r1, p1, v1, h1, ev1 = pose_err(P1, Gm)
        info = {k: (v if not isinstance(v, (np.floating, np.integer)) else v.item()) for k, v in info.items() if not isinstance(v, (list, np.ndarray, dict))}
        zh = Gm[:, :3, 2] * np.array([1.0, 0.0, 1.0]); zh /= np.maximum(np.linalg.norm(zh, axis=1, keepdims=True), 1e-9)      # GT horizontal viewing direction per frame
        rad0, rad1 = (ev0 * zh).sum(1), (ev1 * zh).sum(1)      # scene-point error along the viewing direction (mm): orbit 'breathing' (+ = content pulled toward the camera)
        json.dump(dict(key=key, rad0=rad0.tolist(), rad1=rad1.tolist(), split=split(key), n=len(idx), e0=e0.tolist(), r0=r0.tolist(), e1=e1.tolist(), r1=r1.tolist(), ev0=ev0.tolist(), ev1=ev1.tolist(),
                       info=info, sec=time.time() - t0, idx=idx, refined=[p.reshape(-1).tolist() for p in P1]), open(od / f"{key}.json", "w"))
        print(key, info.get("mode"), f"pt {np.linalg.norm(ev0, axis=1).mean():.1f}->{np.linalg.norm(ev1, axis=1).mean():.1f} mm rot {r0.mean():.2f}->{r1.mean():.2f}",
              f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
