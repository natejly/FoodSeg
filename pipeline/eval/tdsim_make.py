"""Depth-sensor variants of the paired scenes (CPU only, from the kept render-resolution depth; synth.truedepth_scan.build).

    python -m eval.tdsim_make --gen GEN_ROOT --scenes SCENES.txt --out VAR_ROOT --variants td,tdclean,... [--shard I/N] [--seed 0]
    python -m eval.tdsim_make --list-variants

GEN_ROOT = the synth.batch root (scans/, specs/, raw/); VAR_ROOT/<variant>/<scene> are the scans. The LiDAR scan itself (iphone_v2, 256x192) is GEN_ROOT/scans/<scene>.
Every variant shares RGB and exported poses with it (symlinks); only depth/, smooth_depth/, conf/ (and frames.jsonl depth size) differ.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from synth.truedepth_scan import build


VARIANTS: dict[str, dict] = {
    "td": dict(kind="td"),                                   # truedepth_v1 defaults (sigma0 1.0 mm at 300 mm, p 1.5, baseline 25 mm, shadows + edge blend on)
    "tdclean": dict(kind="td_clean"),                        # noise-free 640x480 (resolution effect alone)
    "lidclean": dict(kind="lidar_clean"),                    # noise-free 256x192 (the LiDAR grid, clean)
    "td_nopose": dict(kind="td", nopose=True),               # poseSource none (real front scans): depth odometry
    "tdclean_nopose": dict(kind="td_clean", nopose=True),   # noise-free depth, no poses: separates scene effects from sensor degradation in the odometry study
    "td_filtered": dict(kind="td", filtered_as_depth=True),  # Apple-style spatially filtered depth as depth/
}
for p in (1.0, 2.0):                                         # sensitivity grid (CPU only, same noise draws): exponent x sigma0, shadows + edges on
    for s in (0.3, 1.0, 1.5):
        VARIANTS[f"sens_p{p:g}_s{s:g}"] = dict(kind="td", sets=[f"sigma_exp={p}", f"sigma0_m={s / 1000}"])
VARIANTS["sens_p1.5_s1"] = dict(kind="td", sets=["sigma_exp=1.5", "sigma0_m=0.001"])      # = td (alias, kept so the grid is complete in one place)
VARIANTS["sens_noshadow"] = dict(kind="td", sets=["shadows=false"])
VARIANTS["sens_noedge"] = dict(kind="td", sets=["edge_blend=false"])        # median sampling, no blend band (the sharp-edge model)
# error STRUCTURE (matched = LiDAR iphone_v1/v2 structure at TrueDepth magnitude) and edge handling, review items 1 and 3
VARIANTS["tdm"] = dict(kind="td", sets=['structure="matched"'])                                                       # matched structure, sigma0 1.0 mm
for s_ in (0.3, 1.8):
    VARIANTS[f"tdm_s{s_:g}"] = dict(kind="td", sets=['structure="matched"', f"sigma0_m={s_ / 1000}"])               # 1.8 mm = LiDAR's own smooth-error magnitude
for p_ in (1.0, 2.0):
    VARIANTS[f"tdm_p{p_:g}"] = dict(kind="td", sets=['structure="matched"', f"sigma_exp={p_}"])
VARIANTS["sens_area_edge"] = dict(kind="td", sets=['downsample="area"'])                                              # area mix + ramp (the doubled-edge model)
VARIANTS["sens_baseline50"] = dict(kind="td", sets=["baseline_m=0.05"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen")
    ap.add_argument("--scenes")
    ap.add_argument("--out")
    ap.add_argument("--variants", default="td")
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
            t = time.time()
            spec = dict(VARIANTS[v])
            kind = spec.pop("kind")
            build(gen / "scans" / sid, gen / "raw" / sid, o, kind=kind, seed=a.seed, **spec)
            print(sid, v, f"{time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
