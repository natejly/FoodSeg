"""Before / after contact sheet of per-item colour (recipe v2 colour correction), one crop pair per item.

    python -m eval.simv2_sheet --before ROOT_A --after ROOT_B --scenes LIST --out sheet.png [--n-items 12] [--frame 8] [--per-scene 2]

ROOT_A/<scene>, ROOT_B/<scene>: two scans of the SAME render (rgb/, gt/masks/, gt.json); e.g. the original scan and a simv2_make variant.  For each scene the `per-scene` items with the largest
mask area in `frame` are cropped (bounding box + margin) from both; each cell is labelled with the item name and the item's food-pixel Lab chroma (median / p95) before -> after.
Left = before, right = after.  The sheet is for LOOKING at (is the colour more natural?); the numbers are only a sanity check.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def _chroma(px: np.ndarray) -> tuple[float, float]:
    from synth.colour_audit import chroma, srgb_to_lab
    c = chroma(srgb_to_lab(px.reshape(-1, 3)))
    return float(np.median(c)), float(np.percentile(c, 95))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-items", type=int, default=12)
    ap.add_argument("--frame", type=int, default=8)
    ap.add_argument("--per-scene", type=int, default=2)
    ap.add_argument("--cell", type=int, default=300)
    a = ap.parse_args()
    cells = []
    for sid in [s.strip() for s in open(a.scenes) if s.strip()]:
        A, B = Path(a.before) / sid, Path(a.after) / sid
        gt = json.loads((A / "gt.json").read_text())
        names = {it["id"]: it.get("name", str(it["id"])) for it in gt["items"]}
        f = f"{a.frame:06d}"
        ia, ib = np.asarray(Image.open(A / "rgb" / f"{f}.jpg").convert("RGB")), np.asarray(Image.open(B / "rgb" / f"{f}.jpg").convert("RGB"))
        seg = np.asarray(Image.open(A / "gt" / "masks" / f"{f}.png"))
        ids = [(int((seg == i).sum()), i) for i in names if (seg == i).sum() > 800]
        for n, i in sorted(ids, reverse=True)[:a.per_scene]:
            m = seg == i
            ys, xs = np.where(m)
            pad = 25
            y0, y1, x0, x1 = max(ys.min() - pad, 0), min(ys.max() + pad, m.shape[0]), max(xs.min() - pad, 0), min(xs.max() + pad, m.shape[1])
            s = max(y1 - y0, x1 - x0)
            y1, x1 = min(y0 + s, m.shape[0]), min(x0 + s, m.shape[1])
            ca, cb = _chroma(ia[m]), _chroma(ib[m])
            tiles = []
            for im in (ia, ib):
                t = Image.fromarray(im[y0:y1, x0:x1]).resize((a.cell, a.cell), Image.LANCZOS)
                tiles.append(t)
            cells.append((f"{sid} {names[i]}", ca, cb, tiles))
    cells = cells[:a.n_items]
    cols = 2
    rows = (len(cells) + cols - 1) // cols
    W = cols * (2 * a.cell + 12)
    sheet = Image.new("RGB", (W, rows * (a.cell + 40)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for k, (lab, ca, cb, tiles) in enumerate(cells):
        x, y = (k % cols) * (2 * a.cell + 12), (k // cols) * (a.cell + 40)
        sheet.paste(tiles[0], (x, y + 36))
        sheet.paste(tiles[1], (x + a.cell + 2, y + 36))
        d.text((x + 4, y + 4), f"{lab}", fill=(255, 255, 255))
        d.text((x + 4, y + 20), f"chroma med/p95 before {ca[0]:.0f}/{ca[1]:.0f} -> after {cb[0]:.0f}/{cb[1]:.0f}", fill=(200, 220, 255))
    sheet.save(a.out)
    print("wrote", a.out, len(cells), "items")


if __name__ == "__main__":
    main()
