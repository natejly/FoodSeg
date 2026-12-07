"""P5 (2D part) Segmentation: the chain's SAM 3 masks over several frames, next to the true masks, with the same item colour in every panel.

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_masks.py --scan SCAN_DIR --masks MASKS_DIR --run RUN_JSON \
        --rows-items results/frozen/val/rows_items.csv --arm FROZEN1 --scene s992220 --frames 0,10,21,27 --out OUT_STEM

SCAN_DIR: synthetic scan folder (rgb, gt/masks, gt.json). MASKS_DIR: the per-view masks of a pipeline run (`<run>/<arm>/<set>/<scene>.masks`: NNNNNN.png label
images at 960 x 720 with the raw instance ids, 254 = plate, 253 = clutter; instances.json). RUN_JSON: the run record (its `support.lift.merged_ids` maps a raw
per-view id to the final item). ROWS_ITEMS: the scorer's item table; its `gid` (true item) and `row_item` (the run's item) give the matching that the scores use.
A chain item is drawn in the colour of the TRUE item it was matched to; a chain item with no true match would be drawn dark grey (none occurs when all items are found).
IoU is computed per matched item on the 960 x 720 grid, against the true mask reduced by nearest neighbour.
"""
from __future__ import annotations

import argparse
import csv
import json

import numpy as np
from PIL import Image

import writeup_img_common as C


def load_mapping(rows_items, arm, scene):
    """{run item id: true item id} from the scorer's table."""
    m = {}
    with open(rows_items) as f:
        for r in csv.DictReader(f):
            if r["arm"] == arm and r["scene"] == scene and r["found"] in ("1", "True", "1.0") and r["row_item"] not in ("", "nan"):
                m[int(float(r["row_item"]))] = int(r["gid"])
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--masks", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--rows-items", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--scene", required=True)
    ap.add_argument("--frames", default="0,10,21,27")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plt = C.mpl()
    gt = C.read_json(f"{a.scan}/gt.json")
    items = C.item_table(gt)
    run = json.loads(open(a.run).read())
    merged = {int(k): int(v) for k, v in (run["support"].get("lift", {}).get("merged_ids") or {}).items()}
    mapping = load_mapping(a.rows_items, a.arm, a.scene)
    rows = C.read_frames(a.scan)
    groups = C.capture_groups(len(rows))
    frames = [int(x) for x in a.frames.split(",")]
    W, H = 960, 720
    fig, axes = plt.subplots(len(frames), 3, figsize=(C.PAGE_W, 1.62 * len(frames) + 0.55),
                             gridspec_kw=dict(hspace=0.04, wspace=0.03, left=0.085, right=0.995, top=0.945, bottom=0.085 if len(frames) > 2 else 0.12))
    axes = np.atleast_2d(axes)
    ious_all = []
    for r, f in enumerate(frames):
        rgb = C.rgb_image(a.scan, f, (W, H))
        gt_lab = np.asarray(Image.open(f"{a.scan}/gt/masks/{f:06d}.png"))[::2, ::2]
        raw = np.asarray(Image.open(f"{a.masks}/{f:06d}.png"))
        chain = np.zeros_like(raw, dtype=np.int32)                 # chain label image re-expressed in TRUE item ids; plate 254; unmatched 99
        for rid in np.unique(raw):
            rid = int(rid)
            if rid == 0 or rid == 253:
                continue
            if rid == 254:
                chain[raw == 254] = 254
                continue
            fin = merged.get(rid, rid)
            chain[raw == rid] = mapping.get(fin, 99)
        ious = {}
        for it in items:
            g, c = gt_lab == it["id"], chain == it["id"]
            if g.any() or c.any():
                ious[it["id"]] = float((g & c).sum() / max((g | c).sum(), 1))
        ious_all.append(ious)
        panels = [(rgb, None), (C.overlay_items(rgb, gt_lab, [i["id"] for i in items]), gt_lab),
                  (C.overlay_items(rgb, np.where(chain == 99, 0, chain), None, plate_label=254), chain)]
        for c, (img, lab) in enumerate(panels):
            ax = axes[r, c]
            ax.imshow(img)
            C.tidy_image_axis(ax)
            if lab is not None:
                C.number_items(ax, np.where(lab == 99, 0, lab), [i["id"] for i in items if (lab == i["id"]).sum() > 20])
            if r == 0:
                ax.set_title(["RGB frame", "true masks (renderer)", "chain's SAM 3 masks"][c], fontsize=7.5, pad=3)
        grp = {"ring": "ring", "top": "from above", "low": "low ring"}[groups[f]]
        axes[r, 0].set_ylabel(f"frame {f}\n({grp})", fontsize=7, labelpad=3)
        axes[r, 0].yaxis.set_visible(True); axes[r, 0].set_yticks([])
        for s in axes[r, 0].spines.values():
            s.set_visible(False)
        missed = [k for k, v in ious.items() if (gt_lab == k).any() and not (chain == k).any()]
        C.panel_label(axes[r, 2], "mean IoU %.2f" % np.mean(list(ious.values())) + ("; not found: %s" % ", ".join(map(str, missed)) if missed else ""), "br", size=6.5)
    from matplotlib.patches import Patch
    handles = [Patch(fc=C.item_colour(i["id"]), ec="none", label=f"{i['id']} {i['name']}") for i in items]
    fig.legend(handles=handles, loc="lower center", ncol=min(len(handles), 5), fontsize=6.5, handlelength=1.2, columnspacing=1.2, bbox_to_anchor=(0.5, 0.0),
               title="colour and number = true item (the chain's item takes the colour of the true item it was matched to)", title_fontsize=6.5)
    out = C.save(fig, a.out)
    print("wrote", out, "| matching run item -> true item:", mapping)
    for f, ious in zip(frames, ious_all):
        print("  frame", f, {k: round(v, 3) for k, v in ious.items()})


if __name__ == "__main__":
    main()
