"""P10 Real scans (frames part): RGB frames, the real LiDAR depth and its confidence for the owner's two weighed real scans.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_real.py --scan "real scan A, plate=DIR_A" --scan "real scan B, paper towel=DIR_B" --out OUT_STEM

Each DIR is a real capture folder of the FoodScan app (rgb/, depth/ and conf/ at 256 x 192, frames.jsonl, meta.json). Four RGB frames spread over the capture
(at 8, 36, 64 and 92 percent of the frames), and the depth map and confidence of the frame at 50 percent. The depth is measured by the iPad's LiDAR (a real
sensor, not simulated). Not a licensed dataset: the owner's own data.
"""
from __future__ import annotations

import argparse

import numpy as np

import writeup_img_common as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="append", required=True, help='"label=DIR" (repeatable)')
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plt = C.mpl()
    scans = [s.split("=", 1) for s in a.scan]
    nr = len(scans)
    fig, axes = plt.subplots(nr, 6, figsize=(C.PAGE_W, 1.22 * nr + 0.75), gridspec_kw=dict(hspace=0.42, wspace=0.04, left=0.085, right=0.995, top=0.915, bottom=0.12))
    axes = np.atleast_2d(axes)
    for r, (lab, d) in enumerate(scans):
        rows = C.read_frames(d)
        n = len(rows)
        sel = [int(round(p * (n - 1))) for p in (0.08, 0.36, 0.64, 0.92)]
        for c, idx in enumerate(sel):
            ax = axes[r, c]
            ax.imshow(C.rgb_image(d, rows[idx]["index"], (640, 480)))
            C.tidy_image_axis(ax)
            C.panel_label(ax, f"frame {rows[idx]['index']}", "tl", size=6.2)
            if r == 0 and c == 0:
                ax.set_title("RGB frames spread over the capture", loc="left", fontsize=7.5, pad=3)
        mid = rows[n // 2]["index"]
        depth = C.read_f32(f"{d}/depth/{mid:06d}.f32", rows[n // 2]["depthHeight"], rows[n // 2]["depthWidth"])
        conf = C.read_u8(f"{d}/conf/{mid:06d}.u8", rows[n // 2]["depthHeight"], rows[n // 2]["depthWidth"])
        lo, hi = np.percentile(depth[depth > 0], [1, 99])
        ax = axes[r, 4]; im = ax.imshow(depth, cmap=C.DEPTH_CMAP, vmin=lo, vmax=hi); C.tidy_image_axis(ax)
        cax = ax.inset_axes([0.05, -0.17, 0.9, 0.07]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.ax.tick_params(labelsize=5.5, length=1.5, pad=1); cb.outline.set_linewidth(0.4)
        cb.set_label("depth (m)", fontsize=6, labelpad=0.5)
        ax = axes[r, 5]; im2 = ax.imshow(conf, cmap=C.confidence_cmap(), vmin=-0.5, vmax=2.5); C.tidy_image_axis(ax)
        cax = ax.inset_axes([0.05, -0.17, 0.9, 0.07]); cb = fig.colorbar(im2, cax=cax, orientation="horizontal", ticks=[0, 1, 2]); cb.ax.tick_params(labelsize=5.5, length=1.5, pad=1); cb.outline.set_linewidth(0.4)
        cb.ax.set_xticklabels(["0 low", "1 med.", "2 high"]);
        axes[r, 4].set_title(f"LiDAR depth, frame {mid}", fontsize=6.6, pad=3)
        axes[r, 5].set_title("confidence", fontsize=6.6, pad=3)
        axes[r, 0].set_ylabel(lab.replace(", ", "\n") + f"\n({n} frames)", fontsize=7, labelpad=3, linespacing=1.15)
        axes[r, 0].yaxis.set_visible(True); axes[r, 0].set_yticks([])
        for s in axes[r, 0].spines.values():
            s.set_visible(False)
    print("wrote", C.save(fig, a.out))


if __name__ == "__main__":
    main()
