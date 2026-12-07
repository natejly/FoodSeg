"""P1 Capture: RGB frames of one low-ring capture and the camera positions of the standard and the low-ring capture (top and side view).

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_capture.py --scan SCAN_DIR --out OUT_STEM [--std-frames 0,6,13,21] [--low-frames 24,26,28,30]

SCAN_DIR is a low-ring (T2) scan folder: 32 frames, the first 24 are the standard capture (identical to the standard scan), frames 24-31 are the
low ring. Camera positions are the TRUE render poses (regenerated, see writeup_img_common.poses_true), not the drifting exported ones (those are
in writeup_img_pose.py). Simulated scan of a rendered scene: not a photograph of a real plate.
Writes OUT_STEM.png (300 dpi) and OUT_STEM.pdf (the frames are raster inside the PDF).
"""
from __future__ import annotations

import argparse

import numpy as np

import writeup_img_common as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--std-frames", default="0,6,13,21")
    ap.add_argument("--low-frames", default="24,26,28,30")
    a = ap.parse_args()
    plt = C.mpl()
    rows = C.read_frames(a.scan)
    gt = C.read_json(f"{a.scan}/gt.json")
    n = len(rows)
    T = C.poses_true(a.scan, rows)
    cen = T[:, :3, 3]
    c0, R = C.plate_geometry(gt)
    elev, azim, dist = C.camera_elevation_azimuth(cen, c0)
    groups = C.capture_groups(n)
    std = [int(x) for x in a.std_frames.split(",")]
    low = [int(x) for x in a.low_frames.split(",")]

    fig = plt.figure(figsize=(C.PAGE_W, 6.3))
    gs = fig.add_gridspec(2, 4, hspace=0.20, wspace=0.04, left=0.07, right=0.985, top=0.945, bottom=0.505)
    gs2 = fig.add_gridspec(1, 2, wspace=0.34, left=0.085, right=0.985, top=0.415, bottom=0.115)
    for k, idx in enumerate(std + low):
        ax = fig.add_subplot(gs[k // 4, k % 4])
        if k % 4 == 0:
            ax.set_title(("standard capture: 24 frames (4 shown)" if k == 0 else "added by the low-ring capture: 8 frames (4 shown)"), loc="left", fontsize=7.5, pad=3)
        ax.imshow(C.rgb_image(a.scan, idx, (640, 480)))
        C.tidy_image_axis(ax)
        grp = groups[idx]
        C.panel_label(ax, f"frame {idx}  {elev[idx]:.0f}°", "tl", size=6.5)
        for s in ax.spines.values():
            s.set_visible(True); s.set_edgecolor(C.GROUP_COLOURS[grp]); s.set_linewidth(2.0)
    fig.text(0.005, 0.985, "a", fontweight="bold", fontsize=9, va="top")
    fig.text(0.005, 0.455, "b", fontweight="bold", fontsize=9, va="top")
    fig.text(0.515, 0.455, "c", fontweight="bold", fontsize=9, va="top")

    # camera positions, relative to the plate centre at table height, in cm
    d = (cen - c0) * 100.0
    fwd = -T[:, :3, 2]                                    # optical axis in the world (camera looks along its -Z)
    axt = fig.add_subplot(gs2[0, 0])
    axs = fig.add_subplot(gs2[0, 1])
    th = np.linspace(0, 2 * np.pi, 200)
    axt.plot(R * 100 * np.cos(th), R * 100 * np.sin(th), color=C.PLATE_COLOUR, lw=1.2)
    axt.fill(R * 100 * np.cos(th), R * 100 * np.sin(th), color="#EEEEEE", zorder=0)
    axt.plot(d[:, 0], d[:, 2], color="#BBBBBB", lw=0.6, zorder=1)
    for g in ("ring", "top", "low"):
        sel = [i for i in range(n) if groups[i] == g]
        axt.scatter(d[sel, 0], d[sel, 2], s=16, c=C.GROUP_COLOURS[g], marker=C.GROUP_MARKERS[g], zorder=3, linewidths=0.0,
                    label=None)
    for i in range(n):                                    # short tick along the optical axis, projected on the table
        v = fwd[i, [0, 2]]
        v = v / max(np.linalg.norm(v), 1e-9)
        axt.plot([d[i, 0], d[i, 0] + 5 * v[0]], [d[i, 2], d[i, 2] + 5 * v[1]], color=C.GROUP_COLOURS[groups[i]], lw=0.7, zorder=2)
    for i in (0, 19, 20, 23, 24, 31):
        axt.annotate(str(i), (d[i, 0], d[i, 2]), textcoords="offset points", xytext=(3, 3), fontsize=6, color=C.MUTED)
    axt.set_aspect("equal"); axt.set_xlabel("x (cm), table plane"); axt.set_ylabel("z (cm), table plane")
    axt.set_title("top view (plate drawn as a circle of its radius)", loc="left", fontsize=7.5)
    from matplotlib.lines import Line2D
    names = {"ring": "ring, frames 0-19", "top": "from above, 20-23", "low": "low ring, 24-31"}
    handles = [Line2D([], [], color=C.GROUP_COLOURS[g], marker=C.GROUP_MARKERS[g], lw=0, markersize=4.5,
                      label=f"{names[g]}: {elev[[i for i in range(n) if groups[i] == g]].min():.0f}-{elev[[i for i in range(n) if groups[i] == g]].max():.0f}\u00b0")
               for g in ("ring", "top", "low")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=6.5, handletextpad=0.3, columnspacing=1.2, bbox_to_anchor=(0.5, 0.0), title="elevation of the camera above the table, seen from the plate centre", title_fontsize=6.5)

    r = np.hypot(d[:, 0], d[:, 2])
    h = d[:, 1]
    H = float(gt["container"]["H"]) * 100
    axs.axhline(0, color=C.MUTED, lw=0.8)
    axs.fill_between([-R * 100, R * 100], 0, H, color="#EEEEEE", ec=C.PLATE_COLOUR, lw=1.0)
    for i in range(n):
        axs.plot([r[i], 0], [h[i], 1.0], color=C.GROUP_COLOURS[groups[i]], lw=0.35, alpha=0.7, zorder=1)
    for g in ("ring", "top", "low"):
        sel = [i for i in range(n) if groups[i] == g]
        axs.scatter(r[sel], h[sel], s=16, c=C.GROUP_COLOURS[g], marker=C.GROUP_MARKERS[g], zorder=3, linewidths=0.0)
        lo, hi = elev[sel].min(), elev[sel].max()
        axs.text(np.median(r[sel]) + 1.5, np.median(h[sel]) + (3.0 if g != "low" else 2.5), f"{lo:.0f}-{hi:.0f}°", fontsize=6.5, color=C.GROUP_COLOURS[g], ha="left")
    axs.set_xlim(-R * 100 - 2, max(r) + 8); axs.set_ylim(-2, max(h) + 6)
    axs.set_aspect("equal"); axs.set_xlabel("horizontal distance from the plate centre (cm)"); axs.set_ylabel("height above the table (cm)")
    axs.set_title("side view (each ray goes to the plate centre)", loc="left", fontsize=7.5)
    out = C.save(fig, a.out, vector=True)
    print("wrote", out, "| frames", n, "| elevation ring %.0f-%.0f, top %.0f-%.0f, low %.0f-%.0f deg | distance %.2f-%.2f m"
          % (*[v for g in ("ring", "top", "low") for v in (elev[[i for i in range(n) if groups[i] == g]].min(), elev[[i for i in range(n) if groups[i] == g]].max())],
             dist.min(), dist.max()))


if __name__ == "__main__":
    main()
