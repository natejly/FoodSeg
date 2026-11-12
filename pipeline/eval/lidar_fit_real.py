"""Measure depth-sensor statistics on scan directories (real ARKit or simulated; same code path).

    python -m eval.lidar_fit_real OUT.json SCAN_DIR [SCAN_DIR ...] [--stride 4] [--masks SUBDIR]

SUBDIR: food masks relative to each scan (real SAM 3: masks, synthetic: gt/masks); ids 1..252 = food. Optional.
Also writes the temporal same-pixel correlation of the plane residual for near-static frame pairs (real only
meaningful: the synthetic orbit has 24 frames ~5 cm apart).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from foodscan.loader import Scan
from synth.lidar_stats import Acc, frame_plane, residual_map


def food_mask(mdir: Path, idx: int, size):
    p = mdir / f"{idx:06d}.png"
    if not p.exists():
        return None
    a = np.asarray(Image.open(p).resize(size, Image.NEAREST))
    return (a >= 1) & (a <= 252)


def temporal(sc: Scan, slow_deg_s=3.0, lags=(1, 2, 4)):
    """Same-pixel correlation of within-frame table residual between frames k apart, only for pairs whose camera barely moved."""
    rows = [json.loads(l) for l in open(sc.dir / "frames.jsonl") if l.strip()]
    out = {}
    fr = sc.frames
    R = {}
    for k in lags:
        num = den = 0.0
        npair = 0
        for i in range(0, len(fr) - k):
            if max(rows[i].get("angularSpeed", 99), rows[i + k].get("angularSpeed", 99)) > slow_deg_s:
                continue
            if np.linalg.norm(fr[i].T_cw[:3, 3] - fr[i + k].T_cw[:3, 3]) > 0.004:
                continue
            rs = []
            for j in (i, i + k):
                if j not in R:
                    d = fr[j].depth()
                    pl = frame_plane(d, fr[j].K_depth)
                    r = None if pl is None else residual_map(d, fr[j].K_depth, pl)[0]
                    if r is not None:
                        r = np.where(np.abs(r) < 0.02, r, np.nan); r = r - np.nanmean(r)
                    R[j] = r
                rs.append(R[j])
            if rs[0] is None or rs[1] is None:
                continue
            m = np.isfinite(rs[0]) & np.isfinite(rs[1])
            num += float((rs[0][m] * rs[1][m]).sum()); den += float(((rs[0][m] ** 2 + rs[1][m] ** 2) / 2).sum()); npair += 1
        out[k] = (round(num / den, 3), npair) if den > 0 else None
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("scans", nargs="+", type=Path)
    ap.add_argument("--stride", type=int, default=4)
    ap.add_argument("--masks", default=None, help="mask subdir inside each scan (default: masks or gt/masks if present)")
    ap.add_argument("--masks-root", type=Path, default=None, help="DIR/<scan name>/masks instead (real SAM masks live outside data/scans)")
    ap.add_argument("--no-temporal", action="store_true")
    a = ap.parse_args()
    rows = []
    for p in a.scans:
        sc = Scan(p, poses="arkit")
        acc = Acc()
        cands = ([a.masks_root / p.name / "masks"] if a.masks_root else []) + [p / (a.masks or "masks"), p / "gt/masks"]
        sub = next((c for c in cands if c.exists()), None)
        for f in sc.good_frames(a.stride):
            m = food_mask(sub, f.index, f.depth_size) if sub else None
            acc.add(f.depth(), f.confidence(), f.K_depth, m)
        s = acc.summary()
        s.update(scan=p.name, masks=str(sub), depth_size=list(sc.frames[0].depth_size))
        if not a.no_temporal and not (p / "gt.json").exists():
            s["temporal_lag_corr"] = temporal(sc)
        rows.append(s)
        print(p.name, "sigma_mad", round(s["sigma_mad_mm"], 2), "corr_len", s["corr_len_px"], "bleed_px", s.get("bleed_px"), flush=True)
    a.out.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
