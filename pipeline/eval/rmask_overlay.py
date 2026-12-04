"""MAIN/realmask: overlay figures stored masks vs live masks (small PNGs for the report; the two real scans are not sealed).

    python -m eval.rmask_overlay --scan SCAN_NAME --scan-dir DIR --stored DIR/masks --live DIR/masks --cell-json cell.json --out OUT_PREFIX [--frames 3]

Panels per chosen frame (cropped to the two items): stored masks | live masks | difference (stored only red, live only blue, both light).
Items: kiwi green, sweet potato orange.  Frames chosen from the cell's per-frame IoU: the worst, the median and the best frame of the item with the lowest mean IoU.
Local, numpy + PIL only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

STORED_NAMES = {"20261017_212836_scan": {"1": "kiwi", "2": "sweet potato", "3": "sweet potato"},
                "20261017_213105_scan": {"1": "sweet potato", "2": "kiwi"}}
COL = {"kiwi": (40, 200, 60), "sweet potato": (255, 140, 0)}


def lab(md: Path, stem: str) -> np.ndarray:
    return np.asarray(Image.open(md / f"{stem}.png")).astype(np.int32)


def item_masks_stored(scan: str, L: np.ndarray) -> dict:
    return {n: np.isin(L, [int(k) for k, v in STORED_NAMES[scan].items() if v == n]) for n in COL}


def item_masks_live(rec: dict, L: np.ndarray) -> dict:
    idm = {int(k): v for k, v in rec["id_map"].items()}          # raw label -> item id
    match = {int(k): s for k, s in rec["item_match"].items()}     # item id -> stored name
    out = {n: np.zeros(L.shape, bool) for n in COL}
    for g, item in idm.items():
        n = match.get(item)
        if n:
            out[n] |= L == g
    return out


def per_frame_iou(scan, stored_md, live_md, rec, stems) -> dict:
    res = {n: [] for n in COL}
    for st in stems:
        S = item_masks_stored(scan, lab(stored_md, st))
        Lv = item_masks_live(rec, lab(live_md, st))
        for n in COL:
            u = (S[n] | Lv[n]).sum()
            res[n].append((S[n] & Lv[n]).sum() / u if u else 1.0)
    return {n: np.array(v) for n, v in res.items()}


def tint(img: np.ndarray, masks: dict, alpha=0.5) -> np.ndarray:
    out = img.astype(np.float32).copy()
    for n, m in masks.items():
        c = np.array(COL[n], np.float32)
        out[m] = (1 - alpha) * out[m] + alpha * c
    return out.astype(np.uint8)


def diff_img(img: np.ndarray, S: dict, Lv: dict) -> np.ndarray:
    out = (img.astype(np.float32) * 0.5 + 60).astype(np.float32)
    for n in COL:
        both, so, lo = S[n] & Lv[n], S[n] & ~Lv[n], Lv[n] & ~S[n]
        out[both] = 0.4 * out[both] + 0.6 * np.array([235, 235, 235.0])
        out[so] = np.array([230, 40, 40.0])
        out[lo] = np.array([40, 90, 240.0])
    return out.astype(np.uint8)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--scan-dir", type=Path, required=True)
    ap.add_argument("--stored", type=Path, required=True)
    ap.add_argument("--live", type=Path, required=True)
    ap.add_argument("--cell-json", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--title", default="")
    a = ap.parse_args(argv)
    rec = json.loads(a.cell_json.read_text())
    stems = sorted(p.stem for p in a.live.glob("*.png"))
    iou = per_frame_iou(a.scan, a.stored, a.live, rec, stems)
    worst_item = min(iou, key=lambda n: float(iou[n].mean()))
    o = np.argsort(iou[worst_item])
    pick = [int(o[0]), int(o[len(o) // 2]), int(o[-1])][:a.frames]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    info = {"worst_item": worst_item, "mean_iou": {n: float(v.mean()) for n, v in iou.items()}, "frames": []}
    for k, fi in enumerate(pick):
        st = stems[fi]
        img = np.asarray(Image.open(a.scan_dir / "rgb" / f"{st}.jpg").convert("RGB").resize((960, 720), Image.BILINEAR))
        S = item_masks_stored(a.scan, lab(a.stored, st))
        Lv = item_masks_live(rec, lab(a.live, st))
        u = np.zeros(img.shape[:2], bool)
        for n in COL:
            u |= S[n] | Lv[n]
        ys, xs = np.nonzero(u)
        if not len(ys):
            continue
        cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2
        half = int(max(ys.max() - ys.min(), xs.max() - xs.min()) * 0.65) + 20
        y0, y1, x0, x1 = max(cy - half, 0), min(cy + half, 720), max(cx - half, 0), min(cx + half, 960)
        panels = [tint(img, S)[y0:y1, x0:x1], tint(img, Lv)[y0:y1, x0:x1], diff_img(img, S, Lv)[y0:y1, x0:x1]]
        h = 420
        ims = [Image.fromarray(p).resize((int(p.shape[1] * h / p.shape[0]), h), Image.BILINEAR) for p in panels]
        W = sum(i.width for i in ims) + 8 * (len(ims) - 1)
        canvas = Image.new("RGB", (W, h + 26), (255, 255, 255))
        x = 0
        for i in ims:
            canvas.paste(i, (x, 26))
            x += i.width + 8
        d = ImageDraw.Draw(canvas)
        ar = {n: (float(Lv[n].sum()) / max(float(S[n].sum()), 1)) for n in COL}
        d.text((4, 6), f"{a.title} | {a.scan[-13:-5]} frame {st}: stored | live | diff (red = stored only, blue = live only) | IoU kiwi {iou['kiwi'][fi]:.2f} SP {iou['sweet potato'][fi]:.2f} | area live/stored kiwi {ar['kiwi']:.2f} SP {ar['sweet potato']:.2f}", fill=(0, 0, 0))
        out = a.out.with_name(f"{a.out.name}_{k}_{st}.png")
        canvas.save(out)
        info["frames"].append({"stem": st, "file": out.name, "iou": {n: float(iou[n][fi]) for n in COL}, "area_ratio": ar})
    (a.out.with_name(a.out.name + "_info.json")).write_text(json.dumps(info, indent=1))
    print(json.dumps(info))


if __name__ == "__main__":
    main()
