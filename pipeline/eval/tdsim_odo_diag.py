"""Why does depth odometry fail on a poseSource none scan? Per-pair diagnostics (no foodscan edits; uses its private helpers read-only).

    python -m eval.tdsim_odo_diag SCAN_DIR [--out JSON] [--full]

Per consecutive pair: SIFT keypoints, ratio-test matches, matches with valid depth, PnP inliers (foodscan.depth_odometry._pnp, the odometry's own front end), true baseline (mm) and
rotation (deg) from the GT poses, and the share of pixels with depth. --full also runs refine_scan and counts the refined_why reasons.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan")
    ap.add_argument("--out", default=None)
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    from eval.tdsim_run import gt_cameras
    from foodscan import depth_odometry as O
    from foodscan.loader import Scan
    sd = Path(a.scan)
    sc = Scan(sd, poses="arkit")
    G, _ = gt_cameras(sd)
    feats = O._features(sc.frames)
    rows = []
    for j in range(len(sc.frames) - 1):
        fj, fi = sc.frames[j], sc.frames[j + 1]
        dj = fj.depth()
        M, inl = O._pnp(fj, dj, feats[j], fi, feats[j + 1])
        import cv2
        m = 0
        if feats[j][1] is not None and feats[j + 1][1] is not None and len(feats[j][1]) > 8 and len(feats[j + 1][1]) > 8:
            kn = cv2.BFMatcher().knnMatch(feats[j][1], feats[j + 1][1], k=2)
            good = [x for x, y in kn if x.distance < 0.8 * y.distance]
            m = len(good)
            qi = np.array([g.queryIdx for g in good], int)
            mv = int(O._lift(fj, dj, feats[j][0][qi])[1].sum()) if m else 0
        else:
            mv = 0
        rel = np.linalg.inv(G[j]) @ G[j + 1]
        ang = float(np.degrees(np.arccos(np.clip((np.trace(rel[:3, :3]) - 1) / 2, -1, 1))))
        rows.append({"pair": j, "kp": int(len(feats[j][0])), "matches": m, "matches_valid_depth": mv, "pnp_inliers": int(inl), "pnp_ok": M is not None,
                     "gt_baseline_mm": float(1e3 * np.linalg.norm(rel[:3, 3])), "gt_rot_deg": ang, "depth_valid_frac": float((dj > 0).mean())})
    s = {k: float(np.median([r[k] for r in rows])) for k in ("kp", "matches", "matches_valid_depth", "pnp_inliers", "gt_baseline_mm", "gt_rot_deg", "depth_valid_frac")}
    s["pnp_ok_frac"] = float(np.mean([r["pnp_ok"] for r in rows]))
    s["pairs_with_inliers_ge_30_frac"] = float(np.mean([r["pnp_inliers"] >= 30 for r in rows]))
    out = {"scan": str(sd), "summary_median": s, "pairs": rows}
    if a.full:
        _, bad, _, _, why = O.refine_scan(sd, method="features", table="drop")
        out["why"] = Counter(w.split("=")[0].split(" ")[0] if w else "ok" for w in why)
        out["n_bad"] = int(bad.sum())
    print(json.dumps({k: v for k, v in out.items() if k != "pairs"}, indent=1, default=float))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
