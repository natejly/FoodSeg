"""Contact sheets and the render-based colour check for the open assets (CPU; companion of openassets_preview_bpy.py).

    cd pipeline && python -m eval.openassets_preview --index INDEX.jsonl --out PREVIEW_DIR

Reads PREVIEW_DIR/{asset,dish,hdri,table}/<id>.png and PREVIEW_DIR/mask/<id>.png (written by the Blender script), writes
PREVIEW_DIR/sheet_<kind>_<n>.jpg (labelled grids) and PREVIEW_DIR/colour_check.json: for each food, the mean Lab of its
rendered pixels (alpha > 0.99, eroded, L* percentile band, as synth.qa_colour) against the mean Lab of its texture
(index field texture.lab), with qa_colour.compare numbers and verdict ok | hue_shift | low_chroma_texture | grey_render.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from synth import qa_colour


def colour_check(index: list[dict], out: Path) -> dict:
    res = {}
    for r in index:
        mp = out / "mask" / f"{r['id']}.png"
        if r.get("pool_kind") != "asset" or not mp.exists() or not r.get("texture"):
            continue
        a = np.asarray(Image.open(mp).convert("RGBA"))
        m = ndimage.binary_erosion(a[..., 3] >= 252, iterations=2)
        if m.sum() < 300:
            res[r["id"]] = {"verdict": "not_visible"}
            continue
        lab = qa_colour.rgb_to_lab(a[..., :3][m])
        lo, hi = np.percentile(lab[:, 0], qa_colour.COLOUR_THRESH["colour_l_range"])
        lab = lab[(lab[:, 0] >= lo) & (lab[:, 0] <= hi)]
        c = qa_colour.compare(lab.mean(0), r["texture"]["lab"])
        t = qa_colour.COLOUR_THRESH
        if c["chroma_texture"] < t["colour_min_chroma_tex"]:
            v = "low_chroma_texture"
        elif c["chroma_render"] < t["colour_min_chroma_render"]:
            v, c["hue_shift_deg"] = "grey_render", 90.0
        else:
            v = "hue_shift" if c["hue_shift_deg"] > t["colour_hue_shift_deg"] else "ok"
        res[r["id"]] = {"verdict": v, **c}
    return res


def sheet(items: list[tuple[str, Path]], dest: Path, cols: int = 4, cell=(384, 288)) -> list[Path]:
    paths = []
    per = cols * 4
    for n in range(0, len(items), per):
        chunk = items[n:n + per]
        rows = (len(chunk) + cols - 1) // cols
        im = Image.new("RGB", (cols * cell[0], rows * (cell[1] + 16)), (30, 30, 30))
        d = ImageDraw.Draw(im)
        for i, (label, p) in enumerate(chunk):
            x, y = (i % cols) * cell[0], (i // cols) * (cell[1] + 16)
            if p.exists():
                im.paste(Image.open(p).convert("RGB").resize(cell), (x, y + 16))
            d.text((x + 3, y + 2), label[:60], fill=(255, 255, 0))
        fn = dest.with_name(f"{dest.stem}_{n // per}.jpg")
        im.save(fn, quality=88)
        paths.append(fn)
    return paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    index = [json.loads(l) for l in Path(args.index).read_text().splitlines() if l.strip()]
    cc = colour_check(index, out)
    (out / "colour_check.json").write_text(json.dumps(cc, indent=1))
    print({v: sum(x["verdict"] == v for x in cc.values()) for v in {x["verdict"] for x in cc.values()}})
    for kind in ("asset", "dish", "hdri", "table"):
        items = [(f"{r['id']}{'' if r['open_ok'] else ' [REJ]'}", out / kind / f"{r['id']}.png")
                 for r in index if r.get("pool_kind") == kind and (out / kind / f"{r['id']}.png").exists()]
        if items:
            print(kind, [str(p) for p in sheet(items, out / f"sheet_{kind}", cols=4 if kind in ("asset", "dish") else 6,
                                               cell=(384, 288) if kind in ("asset", "dish") else (256, 192))])


if __name__ == "__main__":
    main()
