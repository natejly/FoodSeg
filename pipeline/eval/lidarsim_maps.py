"""Depth-error maps vs gt/depth_clean for several sensor variants of the same frame (lidarsim validation figure) + per-region error statistics.

    python -m eval.lidarsim_maps --scans NAME=DIR[,NAME=DIR...] --scene s903000 --frames 3,12 --out OUT.png [--json OUT.json]

DIR = a scan root (contains <scene>/), variant scans from eval.lidarsim_make / the iphone_v2 scan itself (GEN/scans).  Error = depth - gt/depth_clean (mm, finite pixels only),
shown with a diverging scale clipped at +-10 mm; rows: RGB, clean depth, one error map per variant.  The JSON holds, per variant, median/MAD and RMS error in four regions
derived from the clean depth: depth-edge band (|grad| > 5 mm/px), plate rim (clean depth gradient 1.5-5 mm/px), small-object proxy (clean depth > 8 mm above the local 41 px median),
flat remainder.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

W, H = 256, 192


def rd(p: Path, dt) -> np.ndarray:
    return np.fromfile(p, dtype=dt).reshape(H, W)


def regions(clean: np.ndarray) -> dict[str, np.ndarray]:
    c = np.where(np.isfinite(clean) & (clean > 0), clean, np.nan)
    fill = np.where(np.isfinite(c), c, np.nanmedian(c))
    gy, gx = np.gradient(fill)
    g = np.hypot(gx, gy) * 1e3
    edge = ndi.binary_dilation(g > 5.0, iterations=1)
    rim = (g > 1.5) & (g <= 5.0) & ~edge
    med = ndi.median_filter(fill, size=41)
    small = ((med - fill) > 0.008) & ~edge
    flat = np.isfinite(c) & ~edge & ~rim & ~small
    return {"edge_band": edge & np.isfinite(c), "plate_rim": rim, "small_object_proxy": small, "flat": flat}


def load_frame(scan: Path, k: int):
    d = rd(scan / "depth" / f"{k:06d}.f32", "<f4")
    gt = scan / "gt" / "depth_clean" / f"{k:06d}.f32"
    clean = rd(gt, "<f4") if gt.exists() else None
    return d, clean


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", required=True)
    ap.add_argument("--scene", required=True)
    ap.add_argument("--frames", default="0")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    V = dict(s.split("=", 1) for s in a.scans.split(","))
    frames = [int(x) for x in a.frames.split(",")]
    stats: dict = {}
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2 + len(V), len(frames), figsize=(3.4 * len(frames), 2.7 * (2 + len(V))), squeeze=False)
    ref_name = next(iter(V))
    for j, k in enumerate(frames):
        d0, clean = load_frame(Path(V[ref_name]) / a.scene, k)
        if clean is None:
            raise SystemExit(f"{V[ref_name]}/{a.scene}: no gt/depth_clean for frame {k}; list the lidar_v3 variant first (its gt/depth_clean is the 256x192 clean depth)")
        rgb = Image.open(Path(V[ref_name]) / a.scene / "rgb" / f"{k:06d}.jpg").convert("RGB").resize((W * 2, H * 2))
        ax[0, j].imshow(rgb); ax[0, j].set_title(f"frame {k} RGB", fontsize=8)
        ax[1, j].imshow(np.where(clean > 0, clean, np.nan), cmap="viridis"); ax[1, j].set_title("clean depth (m)", fontsize=8)
        reg = regions(clean)
        for i, (name, root) in enumerate(V.items()):
            d, _ = load_frame(Path(root) / a.scene, k)
            e = (d - clean) * 1e3
            e[~(np.isfinite(d) & (d > 0) & (clean > 0))] = np.nan
            ax[2 + i, j].imshow(e, cmap="RdBu_r", vmin=-10, vmax=10)
            ax[2 + i, j].set_title(f"{name}: depth - clean (mm)", fontsize=8)
            st = stats.setdefault(name, {}).setdefault(str(k), {})
            for rn, m in reg.items():
                x = e[m & np.isfinite(e)]
                st[rn] = {"n": int(x.size), "median_mm": float(np.median(x)) if x.size else None,
                          "mad_sigma_mm": float(1.4826 * np.median(np.abs(x - np.median(x)))) if x.size else None, "rms_mm": float(np.sqrt((x ** 2).mean())) if x.size else None}
            st["valid_frac"] = float(np.isfinite(d).mean() * (d > 0).mean())
    for x in ax.ravel():
        x.axis("off")
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=130)
    if a.json:
        a.json.write_text(json.dumps(stats, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
