"""Per-instance multi-view crops for the crop-naming study (docs/CROP_NAMING.md).  CPU only, local or cluster.

    python -m eval.cropname_crops build --data DATA --out OUT --scenes s901000,... [--mask-src sam|gt] [--k 4]

DATA layout (rsynced from the cluster, see scripts/bouchet/cropname_sync.sh):
    DATA/runs/vlm/kcalgoal/<scene>.json        the stored end-to-end run (items with mask_ids)
    DATA/main_vlm/<scene>/masks/NNNNNN.png     SAM 3 label masks (960x720, one file per frame; ids = item mask_ids, 253/254 = plate / background)
    DATA/scans_root/<...>/<scene>/{rgb,frames.jsonl,gt/masks,gt.json}   the scan (path from DATA/list.txt)

An INSTANCE is an item of the stored `vlm` run (its mask_ids in every frame).  mask-src gt instead builds one instance per scored GT item
from gt/masks (the render control: clean instance, same prompts).

View choice (per instance): score = visible mask area x (0.5 if the mask touches the frame border) x sharpness (Laplacian variance of the
masked region, rank-normalised); greedy pick of k views with a minimum azimuth separation of the camera around the scan centroid (relaxed
when fewer than k views qualify).  Crop = square box around the mask bbox.  Three renderings per view:
    plain   the crop with margin 25 %
    dim     the same crop with everything outside the (dilated) mask blurred and darkened
    mark    a wider context crop (margin 100 %) with the instance outlined (set-of-mark)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIDE = 448
MIN_PX = 96            # smallest crop side in source pixels (a tiny object is not blown up into noise)
MIN_AREA = 150         # visible pixels (at rgb resolution) below which a view is not used
AZ_SEP_DEG = 40.0


def scene_dir(data: Path, scene: str) -> Path:
    for ln in (data / "list.txt").read_text().splitlines():
        if ln.strip() and ln.split("\t")[1].rstrip("/").endswith("/" + scene):
            p = ln.split("\t")[1]
            for root in (data / "scans_root", ):
                q = root / p.split("scratch/cpsc4900/cpsc4900_njl36/")[-1]
                if q.exists():
                    return q
            if Path(p).exists():
                return Path(p)
    raise FileNotFoundError(scene)


def load_frames(sd: Path) -> list[dict]:
    return [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]


def cam_azimuth(frames: list[dict]) -> np.ndarray:
    """Azimuth (deg) of each camera around the mean camera position, in the horizontal plane (ARKit world: Y up)."""
    pos = np.array([np.array(f["transform"])[:3, 3] for f in frames])
    c = pos.mean(0)
    return np.degrees(np.arctan2(pos[:, 2] - c[2], pos[:, 0] - c[0]))


def lap_var(gray: np.ndarray, m: np.ndarray) -> float:
    """Variance of the discrete Laplacian over the masked pixels (a cheap sharpness measure)."""
    g = gray.astype(np.float32)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    mm = m[1:-1, 1:-1]
    return float(lap[mm].var()) if mm.sum() > 20 else 0.0


def up_mask(lab: np.ndarray, ids, size) -> np.ndarray:
    m = np.isin(lab, list(ids))
    if m.shape != (size[1], size[0]):
        m = np.array(Image.fromarray((m * 255).astype(np.uint8)).resize(size, Image.NEAREST)) > 127
    return m


def view_stats(rgb_path: Path, m: np.ndarray) -> dict | None:
    area = int(m.sum())
    if area < MIN_AREA:
        return None
    ys, xs = np.where(m)
    h, w = m.shape
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    border = box[0] <= 2 or box[1] <= 2 or box[2] >= w - 2 or box[3] >= h - 2
    return {"area": area, "box": box, "border": bool(border)}


def pick_views(stats: dict[int, dict], sharp: dict[int, float], az: np.ndarray, k: int) -> list[int]:
    """Greedy: best score first, then the best view whose azimuth is >= AZ_SEP_DEG from every chosen one (relaxed 40 -> 20 -> 0 deg)."""
    if not stats:
        return []
    ids = sorted(stats)
    rank = {i: r for r, i in enumerate(sorted(ids, key=lambda i: sharp[i]))}
    sc = {i: stats[i]["area"] * (0.5 if stats[i]["border"] else 1.0) * (0.5 + rank[i] / max(len(ids) - 1, 1)) for i in ids}
    chosen: list[int] = []
    for sep in (AZ_SEP_DEG, AZ_SEP_DEG / 2, 0.0):
        for i in sorted(ids, key=lambda i: -sc[i]):
            if len(chosen) >= k:
                break
            if i in chosen:
                continue
            d = [abs((az[i] - az[j] + 180) % 360 - 180) for j in chosen]
            if all(x >= sep for x in d):
                chosen.append(i)
    return chosen


def square_box(box, w, h, margin: float, min_px: int = MIN_PX):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = max(max(x1 - x0, y1 - y0) * (1 + 2 * margin), min_px) / 2
    a, b = cx - half, cy - half
    a, b = min(max(a, 0), max(w - 2 * half, 0)), min(max(b, 0), max(h - 2 * half, 0))
    return int(a), int(b), int(min(a + 2 * half, w)), int(min(b + 2 * half, h))


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _fit(im: Image.Image, side=None) -> Image.Image:
    side = side or SIDE
    k = side / max(im.size)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BICUBIC)


def render(rgb: Image.Image, m: np.ndarray, box) -> dict[str, Image.Image]:
    w, h = rgb.size
    pb = square_box(box, w, h, 0.25)
    plain = _fit(rgb.crop(pb))
    mi = Image.fromarray((m * 255).astype(np.uint8))
    soft = mi.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    blur = rgb.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.35))
    dim = Image.composite(rgb, blur, soft).crop(pb)
    wb = square_box(box, w, h, 1.0, min_px=2 * MIN_PX)
    mark = rgb.crop(wb)
    inner = np.array(mi.crop(wb)) > 127
    ring = (np.array(mi.crop(wb).filter(ImageFilter.MaxFilter(7))) > 127) & ~inner
    arr = np.array(mark)
    arr[ring] = (255, 0, 255)
    return {"plain": plain, "dim": _fit(dim), "mark": _fit(Image.fromarray(arr))}


def build_instances(data: Path, scene: str, mask_src: str):
    """-> [(key, ids, label-mask loader)]; key = item id (sam) or GT id (gt)."""
    sd = scene_dir(data, scene)
    nfr = len(load_frames(sd))
    if mask_src == "sam":
        run = json.loads((data / "runs/vlm/kcalgoal" / f"{scene}.json").read_text())
        inst = {int(i["id"]): list(i["mask_ids"]) for i in run["items"]}
        mdir = data / "main_vlm" / scene / "masks"
    else:
        gt = json.loads((sd / "gt.json").read_text())
        inst = {int(i["id"]): [int(i["id"])] for i in gt["items"] if float(i["volume_ml"]) > 1.0 and not i.get("off_container")}
        mdir = sd / "gt/masks"
    return sd, nfr, inst, mdir


def build_scene(data: Path, out: Path, scene: str, mask_src: str = "sam", k: int = 4) -> dict:
    sd, nfr, inst, mdir = build_instances(data, scene, mask_src)
    frames = load_frames(sd)
    az = cam_azimuth(frames)
    size = (frames[0]["imageWidth"], frames[0]["imageHeight"])
    labs = {i: np.array(Image.open(mdir / f"{i:06d}.png")) for i in range(nfr) if (mdir / f"{i:06d}.png").exists()}
    rgbs = {i: Image.open(sd / "rgb" / f"{i:06d}.jpg").convert("RGB") for i in labs}
    gray = {i: np.array(rgbs[i].convert("L")) for i in labs}
    meta = {"scene": scene, "mask_src": mask_src, "instances": {}}
    od = out / mask_src / scene
    od.mkdir(parents=True, exist_ok=True)
    for key, ids in sorted(inst.items()):
        stats, sharp, masks = {}, {}, {}
        for i, lab in labs.items():
            m = up_mask(lab, ids, size)
            st = view_stats(None, m)
            if st:
                stats[i], masks[i] = st, m
                sharp[i] = lap_var(gray[i], m)
        views = pick_views(stats, sharp, az, k)
        rec = {"ids": ids, "views": [], "n_visible_frames": len(stats)}
        for r, i in enumerate(views):
            ims = render(rgbs[i], masks[i], stats[i]["box"])
            for var, im in ims.items():
                im.save(od / f"{key}_{r}_{var}.jpg", quality=92)
            rec["views"].append({"frame": i, "area": stats[i]["area"], "border": stats[i]["border"], "az": float(az[i]), "sharp": sharp[i]})
        meta["instances"][str(key)] = rec
    # overview frames (scene-level passes): the two frames with most total food area, azimuth-separated, unmarked + marked with instance numbers
    tot = {i: sum(int(up_mask(labs[i], ids, size).sum()) for ids in inst.values()) for i in labs}
    ov = pick_views({i: {"area": tot[i], "border": False} for i in tot if tot[i] > 0}, {i: 1.0 for i in tot}, az, 2)
    meta["overview_frames"] = ov
    palette = [(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230), (210, 245, 60), (250, 190, 212)]
    for r, i in enumerate(ov):
        _fit(rgbs[i], 896).save(od / f"overview_{r}.jpg", quality=92)
        arr = np.array(rgbs[i]).copy()
        lab_pos = []
        for n, (key, ids) in enumerate(sorted(inst.items())):
            m = up_mask(labs[i], ids, size)
            if m.sum() < MIN_AREA:
                continue
            mi = Image.fromarray((m * 255).astype(np.uint8))
            ring = (np.array(mi.filter(ImageFilter.MaxFilter(9))) > 127) & ~m
            arr[ring] = palette[n % len(palette)]
            ys, xs = np.where(m)
            lab_pos.append((key, n, int(xs.mean()), int(ys.mean())))
        im = Image.fromarray(arr)
        dr = ImageDraw.Draw(im)
        FONT = _font(40)
        for key, n, x, y in lab_pos:
            dr.rectangle((x - 22, y - 22, x + 22, y + 22), fill=palette[n % len(palette)])
            dr.text((x - 14, y - 18), str(key), fill=(0, 0, 0), font=FONT)
        im2 = _fit(im, 896)
        im2.save(od / f"overview_{r}_marked.jpg", quality=92)
    (od / "meta.json").write_text(json.dumps(meta))
    return meta


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", required=True, help="comma list or @file")
    ap.add_argument("--mask-src", default="sam", choices=["sam", "gt"])
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--side", type=int, default=448, help="long side of the saved crops in px")
    a = ap.parse_args(argv)
    global SIDE
    SIDE = a.side
    scenes = Path(a.scenes[1:]).read_text().split() if a.scenes.startswith("@") else a.scenes.split(",")
    for s in scenes:
        m = build_scene(a.data, a.out, s, a.mask_src, a.k)
        print(s, a.mask_src, {k: len(v["views"]) for k, v in m["instances"].items()}, flush=True)


if __name__ == "__main__":
    main()
