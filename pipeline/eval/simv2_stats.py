"""Label-free scan statistics for comparing simulated recipes (v1 / v2) with real scans (docs/SIM_V2.md).

    python -m eval.simv2_stats SCAN_DIR [SCAN_DIR ...] --out stats.json     # one record per scan, same code for real and simulated scans
    python -m eval.simv2_stats --table --groups NAME=stats1.json,stats2.json ... [--md out.md]

Per scan (everything from frames.jsonl / depth / conf / rgb; nothing needs ground truth):
  fx            median fx at the RGB resolution (px) and fx / imageWidth
  frames, fps   frame count, median timestamp rate (the simulator's timestamps are the nominal capture seconds)
  elev_*        camera elevation = asin(-forward . up) with ARKit up = +Y (90 = straight down): median, p5, p95 over frames
  sweep_deg     orbit arc: range of the unwrapped heading of (camera - orbit centre), centre = median of the points one central-depth in front of the camera
  dist_*        median depth of the central 32x32 window (conf >= 1): camera-to-target distance proxy (m), median / p5 / p95
  conf0/1/2     share of depth pixels with each ARKit confidence value (all frames subsampled)
  food_C_*      (simulated scans with gt/masks) CIE-Lab chroma of the food pixels of the JPEG frames: median, p95, p99 and the share above 60
  img_C_*       the same for the central half of every frame (food + dish; the only chroma number a real scan without masks has)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def _rows(d: Path) -> list[dict]:
    return [json.loads(l) for l in (d / "frames.jsonl").read_text().splitlines() if l.strip()]


def _lab_chroma(rgb: np.ndarray) -> np.ndarray:
    from synth.colour_audit import chroma, srgb_to_lab
    return chroma(srgb_to_lab(rgb.reshape(-1, 3)))


def scan_stats(d: Path, max_frames: int = 48) -> dict:
    d = Path(d)
    rows = _rows(d)
    n = len(rows)
    T = np.array([r["transform"] for r in rows], float)
    K = np.array([r["intrinsics"] for r in rows], float)
    ts = np.array([r.get("timestamp", i) for i, r in enumerate(rows)], float)
    fwd = -T[:, :3, 2]
    elev = np.degrees(np.arcsin(np.clip(-fwd[:, 1], -1, 1)))
    idx = np.unique(np.linspace(0, n - 1, min(n, max_frames)).astype(int))
    dist = np.full(n, np.nan)
    c = np.zeros(3)
    cnt = np.zeros(3)
    for i in idx:
        r = rows[i]
        h, w = int(r["depthHeight"]), int(r["depthWidth"])
        dep = np.fromfile(d / "depth" / f"{i:06d}.f32", "<f4").reshape(h, w)
        cp = d / "conf" / f"{i:06d}.u8"
        conf = np.fromfile(cp, np.uint8).reshape(h, w) if cp.exists() else np.full((h, w), 2, np.uint8)
        win, wc = dep[h // 2 - 16:h // 2 + 16, w // 2 - 16:w // 2 + 16], conf[h // 2 - 16:h // 2 + 16, w // 2 - 16:w // 2 + 16]
        ok = (win > 0) & (wc >= 1)
        if ok.any():
            dist[i] = float(np.median(win[ok]))
        for k in range(3):
            cnt[k] += float((conf == k).sum())
    tgt = np.array([T[i, :3, 3] + fwd[i] * dist[i] for i in idx if np.isfinite(dist[i])])
    centre = np.median(tgt, 0) if len(tgt) else T[:, :3, 3].mean(0)
    rel = T[:, :3, 3] - centre
    head = np.unwrap(np.arctan2(rel[:, 2], rel[:, 0]))
    dt = np.diff(ts)
    out = {"scan": str(d), "frames": n, "fps": float(1.0 / np.median(dt)) if n > 1 and np.median(dt) > 0 else None,
           "duration_s": float(ts[-1] - ts[0]), "fx": float(np.median(K[:, 0, 0])), "fx_over_w": float(np.median(K[:, 0, 0] / [r["imageWidth"] for r in rows])),
           "elev_med": float(np.median(elev)), "elev_p5": float(np.percentile(elev, 5)), "elev_p95": float(np.percentile(elev, 95)),
           "sweep_deg": float(np.degrees(head.max() - head.min())),
           "dist_med": float(np.nanmedian(dist)), "dist_p5": float(np.nanpercentile(dist, 5)), "dist_p95": float(np.nanpercentile(dist, 95)),
           "conf0": float(cnt[0] / cnt.sum()), "conf1": float(cnt[1] / cnt.sum()), "conf2": float(cnt[2] / cnt.sum()),
           "exposureDuration": float(np.median([r.get("exposureDuration", np.nan) for r in rows])),
           "exposureOffset_sd": float(np.nanstd([r.get("exposureOffset", np.nan) for r in rows]))}
    # chroma of the JPEGs
    img_c, food_c = [], []
    for i in idx[::max(1, len(idx) // 8)]:
        im = np.asarray(Image.open(d / "rgb" / f"{i:06d}.jpg").convert("RGB"))
        h, w = im.shape[:2]
        cen = im[h // 4:3 * h // 4:2, w // 4:3 * w // 4:2]
        img_c.append(_lab_chroma(cen)[::3])
        mp = d / "gt" / "masks" / f"{i:06d}.png"
        if mp.exists():
            m = np.asarray(Image.open(mp)) > 0
            if m.any():
                food_c.append(_lab_chroma(im[m])[::2])
    for name, arrs in (("img_C", img_c), ("food_C", food_c)):
        if arrs:
            a = np.concatenate(arrs)
            out.update({f"{name}_med": float(np.median(a)), f"{name}_p95": float(np.percentile(a, 95)), f"{name}_p99": float(np.percentile(a, 99)),
                        f"{name}_gt60": float((a > 60).mean())})
    return out


KEYS = [("fx", "fx (px)"), ("fx_over_w", "fx / W"), ("frames", "frames"), ("elev_med", "elevation median (deg)"), ("elev_p5", "elevation p5"),
        ("elev_p95", "elevation p95"), ("sweep_deg", "orbit arc (deg)"), ("dist_med", "distance median (m)"), ("dist_p5", "distance p5"),
        ("dist_p95", "distance p95"), ("conf0", "conf 0 share"), ("conf1", "conf 1 share"), ("conf2", "conf 2 share"),
        ("exposureDuration", "exposureDuration (s)"), ("exposureOffset_sd", "exposureOffset sd (EV)"),
        ("img_C_p95", "centre-image chroma p95"), ("img_C_p99", "centre-image chroma p99"),
        ("food_C_med", "food chroma median"), ("food_C_p95", "food chroma p95"), ("food_C_p99", "food chroma p99"), ("food_C_gt60", "food px share chroma > 60")]


def table(groups: dict[str, list[dict]]) -> str:
    names = list(groups)
    lines = ["| statistic | " + " | ".join(f"{g} (n={len(groups[g])})" for g in names) + " |", "|---|" + "---|" * len(names)]
    for k, lab in KEYS:
        cells = []
        for g in names:
            v = [r[k] for r in groups[g] if r.get(k) is not None and np.isfinite(r[k])]
            cells.append("n/a" if not v else (f"{np.mean(v):.4g}" if len(v) > 1 else f"{v[0]:.4g}") + (f" [{min(v):.3g}, {max(v):.3g}]" if len(v) > 1 else ""))
        lines.append(f"| {lab} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--groups", nargs="*", default=[], help="NAME=file1.json,file2.json")
    ap.add_argument("--md")
    a = ap.parse_args()
    if a.table:
        groups = {}
        for g in a.groups:
            name, files = g.split("=", 1)
            groups[name] = [r for f in files.split(",") for r in json.load(open(f))]
        t = table(groups)
        print(t)
        if a.md:
            Path(a.md).write_text(t + "\n")
        return
    res = [scan_stats(Path(s)) for s in a.scans]
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    for r in res:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
