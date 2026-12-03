#!/usr/bin/env python3
"""Bit-identity check of the opt-in LiDAR profiles against earlier committed code (lidarsim task).

    cd pipeline && python3 -I tools/lidarsim_bitident_check.py [--ref-lidar 0c88be30^] [--ref-v3 d5c943af] [--seeds 3]

(1) iphone_v2 / iphone_v1 / legacy: `synth.lidar.simulate` (working tree) vs `git show <ref-lidar>:pipeline/synth/lidar.py` executed as a module: depth, smooth_depth, conf, clean
    and the RNG state afterwards must be bit-identical.
(2) lidar_v3 class defaults and the `plate` preset: `synth.lidar_v3.simulate_v3` (working tree) vs `git show <ref-v3>:pipeline/synth/lidar_v3.py`.
Needs a git checkout with history (a `git archive` deploy has none: run it locally).  Exit code 1 on any mismatch.
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))


def load_old(ref: str, rel: str, name: str):
    src = subprocess.run(["git", "show", f"{ref}:{rel}"], capture_output=True, text=True, check=True, cwd=HERE).stdout
    spec = importlib.util.spec_from_loader(f"synth.{name}", loader=None)
    m = importlib.util.module_from_spec(spec)
    m.__package__ = "synth"
    m.__file__ = str(HERE.parent / rel.split("pipeline/", 1)[1])      # presets json is read next to the module file
    sys.modules[f"synth.{name}"] = m
    exec(compile(src, f"{ref}:{rel}", "exec"), m.__dict__)
    return m


def scene(seed: int):
    rng = np.random.default_rng(seed)
    H, W = 480, 640
    depth = (0.35 + 0.05 * np.sin(np.linspace(0, 6, W))[None, :] + np.zeros((H, 1))).astype(np.float32)
    depth[100:200, 200:300] = 0.30
    depth[300:330, 400:420] = 0.28
    rgb = rng.integers(0, 255, (H, W, 3), dtype=np.uint8)
    K = np.array([[500.0, 0, 320], [0, 500.0, 240], [0, 0, 1]])
    return depth, rgb, K


def same(a: dict, b: dict, ra: float, rb: float) -> bool:
    return ra == rb and all(np.array_equal(a[k], b[k], equal_nan=True) for k in ("depth", "smooth_depth", "conf", "clean"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-lidar", default="0c88be30^")
    ap.add_argument("--ref-v3", default="d5c943af")
    ap.add_argument("--seeds", type=int, default=3)
    a = ap.parse_args()
    import synth.lidar as new
    import synth.lidar_v3 as new3
    ok = True
    old = load_old(a.ref_lidar, "pipeline/synth/lidar.py", "lidar_old")
    for prof in ("iphone_v2", "iphone_v1", "legacy"):
        for seed in range(a.seeds):
            depth, rgb, K = scene(seed)
            outs = []
            for mod in (old, new):
                r = np.random.default_rng([seed, 1])
                p = mod.LidarParams.for_profile(prof, r)
                o = mod.simulate(depth, rgb, K, r, p, c2w=np.eye(4))
                outs.append((o, r.random()))
            s = same(outs[0][0], outs[1][0], outs[0][1], outs[1][1])
            ok &= s
            print(f"lidar.simulate {prof:10s} seed {seed}: {'identical' if s else 'MISMATCH'}")
    old3 = load_old(a.ref_v3, "pipeline/synth/lidar_v3.py", "lidar_v3_old")
    for label, mk in (("v3 defaults", lambda m, r: m.LidarV3Params.for_scan(r)), ("v3 plate preset", lambda m, r: m.LidarV3Params.preset("plate", base=m.LidarV3Params.for_scan(r)))):
        for seed in range(a.seeds):
            depth, rgb, K = scene(seed)
            outs = []
            for mod in (old3, new3):
                r = np.random.default_rng([seed, 2])
                p = mk(mod, r)
                o = mod.simulate_v3(depth, rgb, K, r, p, c2w=np.eye(4))
                outs.append((o, r.random()))
            s = same(outs[0][0], outs[1][0], outs[0][1], outs[1][1])
            ok &= s
            print(f"lidar_v3.simulate_v3 {label:16s} seed {seed}: {'identical' if s else 'MISMATCH'}")
    print("ALL BIT-IDENTICAL" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
