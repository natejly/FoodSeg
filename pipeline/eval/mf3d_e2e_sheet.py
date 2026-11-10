"""Contact sheet of fake-scan frames: python -m eval.mf3d_e2e_sheet SCAN_DIR [SCAN_DIR ...] --out sheet.png
Per scan: RGB + metric depth for 4 frames (orbit start/mid/end + overhead), GT mask outline, and the TSDF-fused
cloud (top and side view, run_meal's own fuse). Needs matplotlib + open3d (run with pipeline/.venv)."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from foodscan.fuse import fuse
from foodscan.loader import Scan

ap = argparse.ArgumentParser()
ap.add_argument("scans", nargs="+", type=Path)
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
fig, ax = plt.subplots(len(a.scans) * 2, 6, figsize=(18, 6 * len(a.scans)))
ax = ax.reshape(-1, 6)
for r, d in enumerate(a.scans):
    sc = Scan(d, poses="arkit")
    n = len(sc.frames)
    idx = [0, n // 4, n // 2, n - 2 if n > 8 else 0]
    gt = json.loads((d / "gt.json").read_text())
    for c, i in enumerate(idx):
        f = sc.frames[i]
        rgb, dep = f.rgb(), f.depth()
        m = np.asarray(Image.open(d / "gt/masks" / f"{i:06d}.png").resize(rgb.shape[1::-1], Image.NEAREST)) > 0
        ax[2 * r, c].imshow(rgb)                       # plain RGB; GT mask drawn as a thin outline (no tint)
        ax[2 * r, c].contour(m, levels=[0.5], colors="cyan", linewidths=0.6)
        ax[2 * r, c].set_title(f"{gt['key']} f{i}", fontsize=8)
        im = ax[2 * r + 1, c].imshow(np.where(dep > 0, dep, np.nan), cmap="turbo", vmin=0.2, vmax=0.7)
        ax[2 * r + 1, c].set_title("depth (m)", fontsize=8)
    mesh, pcd = fuse(sc, voxel=0.0015, stride=2)
    p = np.asarray(pcd.points)
    p = p[np.linalg.norm(p - np.median(p, 0), axis=1) < 0.25]
    col = np.asarray(pcd.colors)[np.linalg.norm(np.asarray(pcd.points) - np.median(np.asarray(pcd.points), 0), axis=1) < 0.25]
    for k, (u, v, t) in enumerate(((0, 2, "top (x,z)"), (0, 1, "side (x,y up)"))):
        ax[2 * r + k, 4].scatter(p[::3, u], p[::3, v] * (1 if v == 1 else -1), s=0.3, c=col[::3]); ax[2 * r + k, 4].set_aspect("equal"); ax[2 * r + k, 4].set_title("fused " + t, fontsize=8)
    ax[2 * r, 5].axis("off")
    ax[2 * r + 1, 5].axis("off")
    ax[2 * r, 5].text(0, 0.5, f"{gt['category']}/{gt['food_type']}\nsheet vol {gt['vol_gt']:.0f} mL, mesh {gt['mesh_vol']:.0f}\nextent {gt['extent_cm']} cm\nweight {gt['weight_g']:.0f} g", fontsize=9)
for x in ax.ravel():
    x.set_xticks([]); x.set_yticks([])
plt.tight_layout()
fig.savefig(a.out, dpi=70)
