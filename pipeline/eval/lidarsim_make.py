"""lidar_v3 variants of the paired tdsim / nightgen scenes (CPU, from the kept render-resolution depth; eval.lidarsim_refinalize.build).

    python -m eval.lidarsim_make --gen GEN_ROOT --scenes SCENES.txt --out VAR_ROOT --variants v3p,v3a,... [--shard I/N] [--seed 0]
    python -m eval.lidarsim_make --list-variants

GEN_ROOT = synth.batch root (scans/, specs/, raw/).  VAR_ROOT/<variant>/<scene> are scans readable by eval.tdsim_run (RGB, GT and exported poses shared
with GEN_ROOT/scans/<scene>; only depth/, smooth_depth/, conf/, gt/depth_clean differ).  Same layout and list format as eval.tdsim_make, so eval.tdsim_run
and eval.lidarsim_score consume them unchanged.
"""
from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

from eval.lidarsim_refinalize import build
from synth.lidar_v3 import LidarV3Params

# name -> (preset or None, --set overrides)
VARIANTS: dict[str, tuple[str | None, list[str]]] = {
    "v3": (None, []),                                        # class defaults (close-range constants, fixed confidence thresholds)
    "v3p": ("plate", []),                                    # PRIMARY: pixel-space structure fitted on ARKitScenes, plate-range noise, 1 % low confidence
    "v3a": ("arkit_room", []),                               # room-scale ARKit fit extrapolated to plate range (larger bias, low dropout slope): sensitivity
    "v3p_g16": ("plate", ["grid_nx=16", "grid_ny=16"]),      # 256 dots: thin-structure loss grows with dot spacing
    "v3p_g36": ("plate", ["grid_nx=36", "grid_ny=36"]),      # 1296 dots
    "v3p_noleak": ("plate", ["leak_strength_m=0.0"]),
    "v3p_noanchornoise": ("plate", ["anchor_sigma_a_m=0.0", "anchor_sigma_b=0.0", "bias_amp_m=0.0"]),   # structure only (blur, edges, dropout), no random error
    # lidar_v3b: plate-range calibration (docs/LIDAR_SIM_V3.md sections 8-9); three persistent-bias levels 0.5 / 1.5 / 4.8 mm
    "v3b_low": ("v3b_low", []),
    "v3b_nom": ("v3b_nom", []),
    "v3b_high": ("v3b_high", []),
    "v3b_nom_g36": ("v3b_nom", ["grid_nx=36", "grid_ny=36"]),    # sensitivity: 1296 dots (v3b passes P8 temporal consistency only with this density)
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen"), ap.add_argument("--scenes"), ap.add_argument("--out")
    ap.add_argument("--variants", default="v3p")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--list-variants", action="store_true")
    a = ap.parse_args()
    if a.list_variants:
        print("\n".join(VARIANTS))
        return
    gen, out = Path(a.gen), Path(a.out)
    ids = [s.strip() for s in open(a.scenes) if s.strip()]
    i, n = map(int, a.shard.split("/"))
    for k, sid in enumerate(ids):
        if k % n != i:
            continue
        for v in a.variants.split(","):
            o = out / v / sid
            if (o / "gt.json").exists():
                continue
            preset, sets = VARIANTS[v]
            t = time.time()
            os.environ.pop("LIDAR_V3_PRESET", None)
            if preset:
                os.environ["LIDAR_V3_PRESET"] = preset
            try:
                build(gen / "scans" / sid, gen / "raw" / sid, o, seed=a.seed, sets=sets)
            finally:
                os.environ.pop("LIDAR_V3_PRESET", None)
            print(sid, v, f"{time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
