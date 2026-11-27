"""Naming diagnosis on the MF3D scans: what the VLM is shown (pick_views frames), how large the food is in them, and a contact
sheet of misses.

    python -m eval.mf3d_naming_diag SCANS NAMES_DIR OUT_PREFIX [--n 20] [--variant orbit]

NAMES_DIR/<variant>/<key>.json from `mf3d_e2e_run names`. Writes OUT_PREFIX_sheet.jpg (per miss: the 3 frames sent, 1024-side JPEG as
the VLM gets them, plus the GT-mask tight crop of view 1; label = key | predicted names) and OUT_PREFIX_stats.json (fraction of
the frame the GT food bbox covers in the frames sent, over all scans).
"""
import argparse
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from eval.mf3d_e2e_report import toks
from foodscan.loader import Scan
from foodscan.naming import pick_views


def gt_box(scan: Path, fi: int):
    p = scan / "gt/masks" / f"{fi:06d}.png"
    if not p.exists():
        return None
    m = np.asarray(Image.open(p)) > 0
    if not m.any():
        return None
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, m.shape


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path); ap.add_argument("names", type=Path); ap.add_argument("out")
    ap.add_argument("--n", type=int, default=20); ap.add_argument("--variant", default="orbit")
    a = ap.parse_args()
    frac, miss = [], []
    for f in sorted((a.names / a.variant).glob("*.json")):
        r = json.loads(f.read_text())
        key = r["key"]
        sd = a.scans / a.variant / key
        sc = Scan(sd, poses="arkit")
        fr = sc.good_frames()
        idx = []
        down = np.array([0.0, -1.0, 0.0]); axes = np.array([x.T_cw[:3, 2] for x in fr]); i0 = int(np.argmax(axes @ down))
        idx = [fr[(i0 + k * (len(fr) // 4)) % len(fr)].index for k in range(3)]
        fs = []
        for fi in idx:
            b = gt_box(sd, fi)
            if b:
                fs.append((b[2] - b[0]) * (b[3] - b[1]) / (b[4][0] * b[4][1]))
        frac.append((key, float(np.mean(fs)) if fs else None))
        ok = bool(toks(key.split("__")[0]) & set().union(*[toks(n) for n in r["names"]])) if r["names"] else False
        if not ok:
            miss.append((key, r["names"], idx))
    v = np.array([x for _, x in frac if x is not None])
    stats = {"n_scans": len(frac), "gt_bbox_frac_of_frame_pctiles": {p: float(np.percentile(v, p)) for p in (5, 25, 50, 75, 95)}}
    Path(a.out + "_stats.json").write_text(json.dumps(stats, indent=1)); print(stats)
    random.seed(0)
    pick = random.sample(miss, min(a.n, len(miss)))
    W = 320
    rows = []
    for key, names, idx in pick:
        sd = a.scans / a.variant / key
        sc = Scan(sd, poses="arkit")
        tiles = []
        for fi in idx:
            im = Image.open(sd / "rgb" / f"{fi:06d}.jpg").convert("RGB"); b = gt_box(sd, fi)
            tiles.append(im.resize((W, W * 3 // 4)))
            if fi == idx[0] and b:
                sx, sy = im.width / b[4][1], im.height / b[4][0]   # GT masks are lower resolution than the RGB
                x0, y0, x1, y1 = b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy; x0, y0, x1, y1 = map(int, (x0, y0, x1, y1)); pad = int(0.25 * max(x1 - x0, y1 - y0)) + 4
                c = im.crop((max(x0 - pad, 0), max(y0 - pad, 0), x1 + pad, y1 + pad)); c.thumbnail((W, W * 3 // 4))
                t = Image.new("RGB", (W, W * 3 // 4)); t.paste(c); tiles.append(t)
        row = Image.new("RGB", (W * 4, W * 3 // 4 + 16), "white")
        for j, t in enumerate(tiles[:4]):
            row.paste(t, (j * W, 16))
        ImageDraw.Draw(row).text((2, 2), f"{key}  ->  {names}", fill="black")
        rows.append(row)
    for part in range(0, len(rows), 10):
        sheet = Image.new("RGB", (W * 4, rows[0].height * len(rows[part:part + 10])), "white")
        for i, r in enumerate(rows[part:part + 10]):
            sheet.paste(r, (0, i * r.height))
        sheet.save(f"{a.out}_sheet{part // 10 + 1}.jpg", quality=88)


if __name__ == "__main__":
    main()
