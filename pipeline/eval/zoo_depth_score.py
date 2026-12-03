"""Direct depth error table for eval.zoo_depth outputs: per method, scene-clustered bootstrap CI of the per-scene error, paired delta vs the raw LiDAR.

    python -m eval.zoo_depth_score --root ROOT --methods raw,guided,... [--ref raw] [--out OUT.md] [--boot 5000]
Per scene: pixel-weighted mean over frames of |error| (MAE), RMSE = sqrt of the pixel-weighted mean square, signed bias, for pixel sets all / item / edge; scene value -> mean over scenes
with a bootstrap over scenes (seed 0).  Error = estimate - gt/depth_clean on the 256x192 grid, valid = clean > 0 and LiDAR confidence high and estimate > 0.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def scene_vals(root: Path, m: str, key: str) -> dict[str, dict]:
    out = {}
    for f in sorted((root / m).glob("*/*/metrics.json")):
        j = json.loads(f.read_text())
        n = mae = sq = b = 0.0
        for fr in j["frames"]:
            s = fr.get(key)
            if s:
                n += s["n"]; mae += s["mae"] * s["n"]; sq += s["rmse"] ** 2 * s["n"]; b += s["bias"] * s["n"]
        if n:
            out[j["scene"]] = {"mae": mae / n, "rmse": (sq / n) ** 0.5, "bias": b / n, "sec": j["seconds"] / max(j["n_frames"], 1) * 24, "mem": j.get("gpu_mem_gb", 0)}
    return out


def boot(v: np.ndarray, B: int, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), (B, len(v)))
    m = v[idx].mean(1)
    return float(v.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--methods", required=True)
    ap.add_argument("--ref", default="raw")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args()
    lines = []
    for key in ("all", "item", "edge"):
        ref = scene_vals(a.root, a.ref, key)
        lines += [f"\n### pixels: {key}  (mm vs gt/depth_clean; mean over scenes, 95% scene-bootstrap CI; delta = paired vs {a.ref})\n",
                  "| method | scenes | MAE | RMSE | bias | MAE delta vs ref | s/scene | GPU GB |", "|---|---|---|---|---|---|---|---|"]
        for m in a.methods.split(","):
            v = scene_vals(a.root, m, key)
            sc = sorted(set(v) & set(ref))
            if not sc:
                lines.append(f"| {m} | 0 | not measured / could not run | | | | | |")
                continue
            mae = boot(np.array([v[s]["mae"] for s in sc]), a.boot)
            rm = float(np.mean([v[s]["rmse"] for s in sc]))
            bi = float(np.mean([v[s]["bias"] for s in sc]))
            d = boot(np.array([v[s]["mae"] - ref[s]["mae"] for s in sc]), a.boot)
            lines.append(f"| {m} | {len(sc)} | {mae[0]:.2f} [{mae[1]:.2f}, {mae[2]:.2f}] | {rm:.2f} | {bi:+.2f} | {d[0]:+.2f} [{d[1]:+.2f}, {d[2]:+.2f}] | {np.mean([v[s]['sec'] for s in sc]):.1f} | {max(v[s]['mem'] for s in sc):.1f} |")
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        a.out.write_text(txt + "\n")


if __name__ == "__main__":
    main()
