"""P2 Sensor simulation: clean render depth, simulated LiDAR depth at its native 256x192 resolution, their difference and the confidence channel of
one frame, under the iPhone LiDAR model and under the second sensor model; and a row of crops at the edge of an item.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_sensor.py --scan SCAN_DIR --frame 6 --out OUT_STEM \
        --variant "second sensor model, nominal=VARIANT_DIR" --variant "second sensor model, high=VARIANT_DIR"

SCAN_DIR is a standard-capture scan folder (iPhone LiDAR model); each VARIANT_DIR is the same scan under the second sensor model (it needs depth/ and
conf/ only; the clean depth, the RGB and the masks are read from SCAN_DIR). Writes OUT_STEM_frame.png and OUT_STEM_edge.png (300 dpi).
All depth maps are SIMULATED (rendered scene + simulated sensor): not measurements of a real sensor.
"""
from __future__ import annotations

import argparse

import numpy as np

import writeup_img_common as C

W, H = 256, 192


def load_sensor(scan, idx):
    return C.read_f32(f"{scan}/depth/{idx:06d}.f32"), C.read_u8(f"{scan}/conf/{idx:06d}.u8")


def edge_window(clean, label_small, half_w=18, half_h=13):
    """Window (x0, y0) of 2*half_w x 2*half_h depth pixels centred on the strongest horizontal depth step of the clean render that lies on an item's boundary."""
    gx = np.abs(np.diff(clean, axis=1, prepend=clean[:, :1]))
    on_edge = C.outline(label_small > 0) | C.outline(label_small == 0)
    on_edge[:, :half_w] = False; on_edge[:, -half_w:] = False; on_edge[:half_h, :] = False; on_edge[-half_h:, :] = False
    g = np.where(on_edge, gx, 0)
    y, x = np.unravel_index(np.argmax(g), g.shape)
    return int(x - half_w), int(y - half_h), int(y), int(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--frame", type=int, default=6)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", action="append", default=[], help='"label=DIR" (repeatable)')
    ap.add_argument("--diff-mm", type=float, default=10.0, help="half range of the difference colour scale (mm); larger errors are clipped")
    a = ap.parse_args()
    plt = C.mpl()
    idx = a.frame
    clean = C.read_f32(f"{a.scan}/gt/depth_clean/{idx:06d}.f32")
    sensors = [("iPhone LiDAR model", *load_sensor(a.scan, idx))]
    for v in a.variant:
        lab, d = v.split("=", 1)
        sensors.append((lab[0].upper() + lab[1:], *load_sensor(d, idx)))
    lo, hi = np.percentile(clean, [1, 99])
    dmap = C.diverging_cmap()
    cmap_conf = C.confidence_cmap()

    # ---------------------------------------------------------------------------------------------- frame figure
    nr = len(sensors)
    fig, axes = plt.subplots(nr, 4, figsize=(C.PAGE_W, 1.18 * nr + 0.85), gridspec_kw=dict(hspace=0.06, wspace=0.05, left=0.085, right=0.985, top=0.905, bottom=0.115))
    heads = ["clean render depth", "simulated LiDAR depth", "simulated − clean", "confidence"]
    stats = []
    for r, (lab, d, cf) in enumerate(sensors):
        diff = (d - clean) * 1000.0
        stats.append((lab, float(np.median(diff)), float(np.percentile(np.abs(diff), 95)), float((cf == 2).mean()), float((cf == 1).mean()), float((cf == 0).mean())))
        ims = [axes[r, 0].imshow(clean, cmap=C.DEPTH_CMAP, vmin=lo, vmax=hi),
               axes[r, 1].imshow(d, cmap=C.DEPTH_CMAP, vmin=lo, vmax=hi),
               axes[r, 2].imshow(diff, cmap=dmap, vmin=-a.diff_mm, vmax=a.diff_mm),
               axes[r, 3].imshow(cf, cmap=cmap_conf, vmin=-0.5, vmax=2.5)]
        for c in range(4):
            C.tidy_image_axis(axes[r, c])
            if r == 0:
                axes[r, c].set_title(heads[c], fontsize=7.5, pad=3)
        axes[r, 0].set_ylabel(lab.replace("Second sensor model, ", "second sensor\nmodel, ").replace("iPhone LiDAR model", "iPhone LiDAR\nmodel"), fontsize=7, rotation=90, labelpad=4, linespacing=1.1)
        axes[r, 0].yaxis.set_visible(True); axes[r, 0].set_yticks([])
    for ax in axes.ravel():
        for s in ax.spines.values():
            s.set_visible(False)
    # colour bars under the last row
    l, b = 0.085, 0.045
    cw = (0.985 - 0.085 - 3 * 0.05 * 0.26) / 4
    fig.canvas.draw()
    pos = [axes[-1, c].get_position() for c in range(4)]
    cbs = []
    for c, (im, lab, ticks) in enumerate([(axes[-1, 0].images[0], "depth (m)", None), (axes[-1, 1].images[0], "depth (m)", None),
                                           (axes[-1, 2].images[0], "mm, clipped at ±%g" % a.diff_mm, None), (axes[-1, 3].images[0], "", [0, 1, 2])]):
        cax = fig.add_axes([pos[c].x0 + 0.01, 0.062, pos[c].width - 0.02, 0.016])
        cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=ticks, extend="both" if c == 2 else "neither")
        cb.outline.set_linewidth(0.4)
        cb.ax.tick_params(labelsize=6, length=2)
        if c == 3:
            cb.ax.set_xticklabels(["0 low", "1 medium", "2 high"])
        else:
            cb.set_label(lab, fontsize=6.5, labelpad=1)
    out = C.save(fig, a.out + "_frame")
    print("wrote", out)
    for s in stats:
        print("  %-38s median diff %+.2f mm, 95th pct |diff| %.2f mm, confidence high %.3f medium %.3f low %.3f" % s)

    # ---------------------------------------------------------------------------------------------- edge crops
    lab_full = np.asarray(__import__("PIL.Image", fromlist=["Image"]).open(f"{a.scan}/gt/masks/{idx:06d}.png"))
    lab_small = lab_full[::lab_full.shape[0] // H, ::lab_full.shape[1] // W][:H, :W]
    x0, y0, ye, xe = edge_window(clean, lab_small)
    hw, hh = 36, 26
    sl = (slice(y0, y0 + hh), slice(x0, x0 + hw))
    rgb = C.rgb_image(a.scan, idx)
    sx, sy = rgb.shape[1] / W, rgb.shape[0] / H
    rgb_crop = rgb[int(y0 * sy):int((y0 + hh) * sy), int(x0 * sx):int((x0 + hw) * sx)]
    sources = [("clean render", clean)] + [(s[0], s[1]) for s in sensors]
    allv = np.concatenate([s[1][sl].ravel() for s in sources])
    clo, chi = np.percentile(allv, [0.5, 99.5])
    n = len(sources) + 1
    fig = plt.figure(figsize=(C.PAGE_W, 3.9))
    gs = fig.add_gridspec(3, n, height_ratios=[1.0, 0.09, 1.25], hspace=0.5, wspace=0.07, left=0.075, right=0.985, top=0.885, bottom=0.17)
    ax = fig.add_subplot(gs[0, 0]); ax.imshow(rgb_crop); C.tidy_image_axis(ax); ax.set_title("RGB, same window", fontsize=7, pad=3)
    last = None
    for k, (lab, arr) in enumerate(sources):
        ax = fig.add_subplot(gs[0, k + 1])
        last = ax.imshow(arr[sl], cmap=C.DEPTH_CMAP, vmin=clo, vmax=chi)
        C.tidy_image_axis(ax)
        ax.set_title(lab.replace("iPhone LiDAR model", "iPhone LiDAR\nmodel").replace("Second sensor model, ", "second sensor\nmodel, ").replace("clean render", "clean\nrender"), fontsize=7, pad=3, linespacing=1.1)
        ax.axhline(ye - y0, color="white", lw=0.6, ls=(0, (3, 2)))
    cax = fig.add_subplot(gs[1, 1:])
    cb = fig.colorbar(last, cax=cax, orientation="horizontal"); cb.set_label("depth (m), one scale for the four depth crops", fontsize=6.5, labelpad=1)
    cb.ax.tick_params(labelsize=6, length=2); cb.outline.set_linewidth(0.4)
    axp = fig.add_subplot(gs[2, :])
    xs = np.arange(x0, x0 + hw)
    styles = [("#222222", "-", 1.6), ("#D55E00", "-", 1.0), ("#0072B2", "--", 1.0), ("#009E73", ":", 1.4)]
    for (lab, arr), (col, ls, lw) in zip(sources, styles):
        axp.plot(xs, arr[ye, x0:x0 + hw] * 100, color=col, ls=ls, lw=lw, label=lab[0].lower() + lab[1:] if lab.startswith("Second") else lab, marker="o", ms=2.2)
    axp.set_xlabel("depth-image column (pixel; 256 columns), along the dashed row of the crops")
    axp.set_ylabel("depth (cm)")
    axp.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.30), fontsize=6.5, handlelength=2.2)
    axp.invert_yaxis()
    out = C.save(fig, a.out + "_edge")
    print("wrote", out, "| crop window x0 %d y0 %d (%d x %d px of 256 x 192), profile row %d" % (x0, y0, hw, hh, ye))


if __name__ == "__main__":
    main()
