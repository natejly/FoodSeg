"""P9 Dataset: a gallery of simulated plate scenes, the ground-truth layers of one frame, and a gallery of single-food scenes by food family.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_dataset.py gallery --root SCANS_ROOT --list gallery.tsv --frame 6 --out OUT_STEM
    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_dataset.py layers  --scan SCAN_DIR --frame 6 --out OUT_STEM
    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_dataset.py single  --root SCANS_ROOT --frame 0 --out OUT_STEM [--max-per-family 1]

gallery: gallery.tsv has columns layout, stratum, recipe, scene; each panel is the frame `--frame` of SCANS_ROOT/<scene> (rgb only), captioned with the scene id,
item count and the layout / stratum / recipe the generator drew it from. layers: the layers of one frame that the generator writes next to the RGB
(instance masks, plate mask, clean depth, labelled surface points). single: one frame per food family of single-food scenes (SCANS_ROOT/<scene>, one item on a plate).
All images are renders of scanned food meshes (MetaFood3D, CC BY-NC 4.0) with a simulated camera: not photographs of real meals.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image

import writeup_img_common as C


def cmd_gallery(a):
    plt = C.mpl()
    rows = list(csv.DictReader(open(a.list), delimiter="\t"))
    n = len(rows)
    ncol = 4
    nrow = (n + ncol - 1) // ncol
    fig, axes = plt.subplots(nrow, ncol, figsize=(C.PAGE_W, 1.42 * nrow + 0.1), gridspec_kw=dict(hspace=0.30, wspace=0.03, left=0.005, right=0.995, top=0.955, bottom=0.005))
    for k, r in enumerate(rows):
        ax = axes.ravel()[k]
        sd = Path(a.root) / r["scene"]
        gt = C.read_json(sd / "gt.json")
        ax.imshow(C.rgb_image(sd, a.frame, (480, 360)))
        C.tidy_image_axis(ax)
        ax.set_title(f"{r['scene']}, {len(gt['items'])} items\n{r['layout']} \u00b7 {r['stratum']} \u00b7 recipe {r['recipe']}", fontsize=5.8, pad=1.5, color=C.INK, linespacing=1.15)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    print("wrote", C.save(fig, a.out))


def labelled_points_image(scan, idx, T_true, W=640, H=480, r=1):
    """Render gt/points.npz (xyz in the true-pose ARKit frame, label) seen from frame idx with the TRUE pose into a (H, W, 3) float image on white, nearest point wins,
    each point a (2r+1)^2 px square. Returns the image and the median |z-buffer depth - clean depth| (m) as a check of the pose and the frame."""
    z = np.load(f"{scan}/gt/points.npz")
    xyz, lab = z["xyz"].astype(float), z["label"]
    row = C.read_frames(scan)[idx]
    K = np.array(row["intrinsics"], float)
    u, v, d = C.project_arkit(T_true, K, xyz, row["imageWidth"], row["imageHeight"])
    ok = d > 0.05
    sx, sy = W / row["imageWidth"], H / row["imageHeight"]
    ui, vi = np.round(u[ok] * sx).astype(int), np.round(v[ok] * sy).astype(int)
    d, lab = d[ok], lab[ok]
    order = np.argsort(-d)                                   # far to near: later (nearer) points overwrite
    img = np.ones((H, W, 3))
    zb = np.full((H, W), np.inf)
    cols = {int(l): C.hex_rgb(C.item_colour(int(l))) for l in np.unique(lab) if 0 < l < 200}
    cols[254] = C.hex_rgb(C.PLATE_COLOUR); cols[252] = C.hex_rgb(C.TABLE_COLOUR)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            x, y = ui[order] + dx, vi[order] + dy
            m = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            for l, c in cols.items():
                mm = m & (lab[order] == l)
                img[y[mm], x[mm]] = c
            np.minimum.at(zb, (y[m], x[m]), d[order][m])
    # check against the clean depth (256 x 192 grid) with a separate nearest-point z-buffer on that grid
    clean = C.read_f32(f"{scan}/gt/depth_clean/{idx:06d}.f32")
    sxd, syd = 256 / row["imageWidth"], 192 / row["imageHeight"]
    xd, yd = np.floor(u[ok] * sxd).astype(int), np.floor(v[ok] * syd).astype(int)
    m = (xd >= 0) & (xd < 256) & (yd >= 0) & (yd < 192)
    zd = np.full((192, 256), np.inf)
    np.minimum.at(zd, (yd[m], xd[m]), d[m])
    both = np.isfinite(zd)
    return img, float(np.median(np.abs(zd[both] - clean[both])))


def cmd_layers(a):
    plt = C.mpl()
    sd = Path(a.scan)
    idx = a.frame
    rows = C.read_frames(sd)
    gt = C.read_json(sd / "gt.json")
    items = C.item_table(gt)
    Tt = C.poses_true(sd, rows)[idx]
    rgb = C.rgb_image(sd, idx, (640, 480))
    lab = np.asarray(Image.open(sd / "gt" / "seg_ids" / f"{idx:06d}.png").resize((640, 480), Image.NEAREST))
    cont = np.asarray(Image.open(sd / "gt" / "container" / f"{idx:06d}.png").resize((640, 480), Image.NEAREST)) > 127
    clean = C.read_f32(sd / "gt" / "depth_clean" / f"{idx:06d}.f32")
    pts, med = labelled_points_image(sd, idx, Tt)
    Pe = C.poses_exported(rows)[idx]
    _, med_exp = labelled_points_image(sd, idx, Pe)
    print(f"check: median |depth of the labelled points - clean depth| = {med * 1000:.2f} mm with the true pose, {med_exp * 1000:.2f} mm with the exported (drifting) pose of frame {idx}")
    assert med < 0.003, "the labelled points do not match the clean depth under the true pose"
    fig = plt.figure(figsize=(C.PAGE_W, 4.35))
    gs = fig.add_gridspec(2, 3, hspace=0.20, wspace=0.05, left=0.01, right=0.99, top=0.95, bottom=0.215)
    ax = fig.add_subplot(gs[0, 0]); ax.imshow(rgb); C.tidy_image_axis(ax); ax.set_title("RGB frame (1920 x 1440 px)", fontsize=7, pad=2)
    ax = fig.add_subplot(gs[0, 1]); ax.imshow(C.overlay_items(rgb, lab, [i["id"] for i in items], alpha=0.55, plate_label=254)); C.tidy_image_axis(ax)
    C.number_items(ax, lab, [i["id"] for i in items], scale=1.0, size=6.5); ax.set_title("instance masks (item ids; grey = plate)", fontsize=7, pad=2)
    ax = fig.add_subplot(gs[0, 2]); ax.imshow(cont, cmap="gray", vmin=0, vmax=1); C.tidy_image_axis(ax); ax.set_title("plate (container) mask", fontsize=7, pad=2)
    ax = fig.add_subplot(gs[1, 0]); im = ax.imshow(clean, cmap=C.DEPTH_CMAP); C.tidy_image_axis(ax); ax.set_title("clean render depth (256 x 192 px)", fontsize=7, pad=2)
    cax = fig.add_axes([0.05, 0.150, 0.24, 0.016]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_label("depth (m)", fontsize=6.5, labelpad=1)
    cb.ax.tick_params(labelsize=6, length=2); cb.outline.set_linewidth(0.4)
    ax = fig.add_subplot(gs[1, 1]); ax.imshow(pts); C.tidy_image_axis(ax); ax.set_title("labelled surface points, seen from this frame", fontsize=7, pad=2)
    ax = fig.add_subplot(gs[1, 2]); ax.axis("off")
    ax.text(0.0, 1.0, "the scene's items (true values)", fontsize=7, fontweight="bold", va="top", transform=ax.transAxes)
    for k, it in enumerate(items):
        y = 0.86 - k * 0.135
        ax.add_patch(plt.Rectangle((0.0, y - 0.045), 0.07, 0.085, fc=C.item_colour(it["id"]), ec="none", transform=ax.transAxes))
        ax.text(0.10, y, f"{it['id']}  {it['name']}", fontsize=6.8, va="center", transform=ax.transAxes)
        ax.text(0.10, y - 0.058, f"{it['volume_ml']:.0f} mL, {it['mass_g']:.0f} g, {it['kcal']:.0f} kcal", fontsize=6.0, va="center", color=C.MUTED, transform=ax.transAxes)
    fig.text(0.01, 0.012, "points: ground-truth surface samples of every item (colour), the plate (grey, label 254) and the table (light, label 252);\nthe generator also writes the hidden underside of each item (not shown).",
             fontsize=5.8, color=C.MUTED, va="bottom", linespacing=1.3)
    print("wrote", C.save(fig, a.out))


def cmd_single(a):
    plt = C.mpl()
    import json
    fam: dict[str, list] = {}
    for sd in sorted(Path(a.root).iterdir()):
        if not (sd / "gt.json").exists():
            continue
        g = json.loads((sd / "gt.json").read_text())
        it = g["items"][0]
        key = it["category"].replace("_", " ").lower().strip()
        fam.setdefault(key, []).append((sd.name, it["name"]))
    keys = sorted(fam)
    sel = [(k, fam[k][i]) for k in keys for i in range(min(a.max_per_family, len(fam[k])))]
    n = len(sel)
    ncol = 6
    nrow = (n + ncol - 1) // ncol
    fig, axes = plt.subplots(nrow, ncol, figsize=(C.PAGE_W, 1.12 * nrow + 0.1), gridspec_kw=dict(hspace=0.24, wspace=0.03, left=0.005, right=0.995, top=0.965, bottom=0.005))
    for k, (key, (sid, name)) in enumerate(sel):
        ax = axes.ravel()[k]
        sd = Path(a.root) / sid
        rgb = C.rgb_image(sd, a.frame, (960, 720))
        lab = np.asarray(Image.open(sd / "gt" / "masks" / f"{a.frame:06d}.png"))
        ys, xs = np.nonzero(lab > 0)
        cy, cx = (ys.mean(), xs.mean()) if len(xs) else (720, 960)          # crop around the item so that it is readable at this size
        cx, cy = cx / 2.0, cy / 2.0
        hw, hh = 190, 142
        x0, y0 = int(np.clip(cx - hw, 0, 960 - 2 * hw)), int(np.clip(cy - hh, 0, 720 - 2 * hh))
        ax.imshow(rgb[y0:y0 + 2 * hh, x0:x0 + 2 * hw])
        C.tidy_image_axis(ax)
        ax.set_title(f"{key} ({sid})", fontsize=5.6, pad=1.5)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    print("wrote", C.save(fig, a.out), "| panels", n, "| families", len(keys))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gallery"); g.add_argument("--root", required=True); g.add_argument("--list", required=True); g.add_argument("--frame", type=int, default=6); g.add_argument("--out", required=True)
    l = sub.add_parser("layers"); l.add_argument("--scan", required=True); l.add_argument("--frame", type=int, default=6); l.add_argument("--out", required=True)
    s = sub.add_parser("single"); s.add_argument("--root", required=True); s.add_argument("--frame", type=int, default=0); s.add_argument("--out", required=True); s.add_argument("--max-per-family", type=int, default=1)
    a = ap.parse_args()
    {"gallery": cmd_gallery, "layers": cmd_layers, "single": cmd_single}[a.cmd](a)


if __name__ == "__main__":
    main()
