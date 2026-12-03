#!/usr/bin/env python3
"""Run a simulated LiDAR profile on ARKitScenes frames (lidarsim task).

Uses the ARKitScenes Faro-derived `highres_depth` (1920x1440) as the clean render-resolution depth and the `wide` RGB as the
guide, simulates 256x192 depth + confidence under `iphone_v2` or `lidar_v3`, and writes a mirrored scene tree
(wide/, highres_depth/ symlinks; lowres_depth/, confidence/ simulated) so that eval.lidarsim_arkit_stats can measure the SAME
statistics on real and simulated depth of the SAME frames.  Room-scale: range-dependent constants are extrapolated.

    python -m eval.lidarsim_sim_on_arkit ROOT OUT PROFILE [--frames-per-scene 8] [--seed 0] [--set key=json ...] [--params-json F]
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

from synth import lidar as L
from synth.lidar_v3 import LidarV3Params, simulate_v3

K_HI = np.array([[212.75 * 7.5, 0, 124.385 * 7.5], [0, 212.75 * 7.5, 94.686 * 7.5], [0, 0, 1.0]])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root"), ap.add_argument("out"), ap.add_argument("profile", choices=["iphone_v2", "lidar_v3"])
    ap.add_argument("--frames-per-scene", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--params-json")
    ap.add_argument("--preset")
    a = ap.parse_args(argv)
    root, out = Path(a.root), Path(a.out)
    for si, sd in enumerate(sorted(p for p in root.iterdir() if p.is_dir())):
        stems = sorted(f.stem for f in (sd / "lowres_depth").glob("*.png"))
        stems = [stems[i] for i in np.unique(np.linspace(0, len(stems) - 1, a.frames_per_scene).astype(int))]
        for sub in ("lowres_depth", "confidence", "wide", "highres_depth"):
            (out / sd.name / sub).mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng([a.seed, si, 77])
        if a.profile == "lidar_v3":
            p = LidarV3Params.for_scan(rng)
            if a.preset:
                p = LidarV3Params.preset(a.preset, base=p)
            if a.params_json:
                p = LidarV3Params.from_json(a.params_json, base=p)
            if a.set:
                p = p.with_overrides({k: json.loads(v) for k, v in (s.split("=", 1) for s in a.set)})
        else:
            p = L.LidarParams.for_profile("iphone_v2", rng)
        for fi, st in enumerate(stems):
            hi = np.array(Image.open(sd / "highres_depth" / f"{st}.png")).astype(np.float32) / 1000.0
            rgb = np.array(Image.open(sd / "wide" / f"{st}.png").convert("RGB"))
            frng = np.random.default_rng([a.seed, si, fi, 5])
            if a.profile == "lidar_v3":
                r = simulate_v3(hi, rgb, K_HI, frng, p, c2w=np.eye(4))
            else:
                r = L.simulate(hi, rgb, K_HI, frng, p, c2w=np.eye(4))
            d = np.nan_to_num(r["depth"], nan=0.0)
            Image.fromarray(np.clip(np.round(d * 1000), 0, 65535).astype(np.uint16)).save(out / sd.name / "lowres_depth" / f"{st}.png")
            Image.fromarray(r["conf"].astype(np.uint8)).save(out / sd.name / "confidence" / f"{st}.png")
            for sub in ("wide", "highres_depth"):
                dst = out / sd.name / sub / f"{st}.png"
                if not dst.exists():
                    os.symlink((sd / sub / f"{st}.png").resolve(), dst)
        print(sd.name, len(stems), flush=True)


if __name__ == "__main__":
    main()
