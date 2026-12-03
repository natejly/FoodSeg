"""madima track: SAM 3 text-prompted masks of the 40 LiDAR views (the DEPLOYMENT mask condition of docs/MADIMA23.md section 6).

    python -m eval.madima_sam dump  --rgb-dir DIR --names names.json --out DUMP_DIR          GPU: raw SAM 3 detections of every prompt, one npz per view (foodscan.sam_replay format)
    python -m eval.madima_sam masks --dump DUMP_DIR --names names.json --out MASK_DIR        CPU: replay through the shipped foodscan.segment.segment_scan (image mode, shipped thresholds), one frame
    python -m eval.madima_sam match --masks MASK_DIR --root DATA --out FILE.json             CPU: instances -> GT items by IoU (min 0.3, one-to-one); GT items without a match are MISSES, unmatched instances ORPHANS

Prompts = exactly the pipeline's: the generic 'food' concept (thresh 0.3), the item names (the truth names of the meal = the oracle-name condition used by every other track; 1:1 with `segment.prompt_names`,
no simplification), containers (plate, bowl, cup) and clutter (fork, knife, spoon, napkin, phone).  The image is the dataset's 576 x 768 RGB, not resized (segment_scan resizes only above 1008 px).
With one frame there is nothing to link: the identity linker below names every instance by its name-prompt pixel votes (the video branch's rule, `_choose_name`).
`names.json` = {"Meal00_40": ["tenderloin", "mashed potato"], ...} (written from the dataset's details.txt by `make_names`; no volume is read).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def make_names(root: Path, out: Path) -> dict:
    from eval import madima_io as IO
    names = {}
    for m in IO.list_meals(root):
        for d in IO.DISTANCES:
            v = IO.load_lidar(m["dir"], d)
            names[f"{m['meal']}_{d}"] = sorted(set(IO.item_masks(v)))
    out.write_text(json.dumps(names, indent=1))
    return names


def view_rgb_path(rgb_dir: Path, key: str) -> Path:
    for ext in ("png", "jpg"):
        p = Path(rgb_dir) / f"{key}.{ext}"
        if p.exists():
            return p
    raise FileNotFoundError(key)


def cmd_dump(a):
    from foodscan import segment
    from foodscan.sam_replay import save_dump
    names = json.loads(Path(a.names).read_text())
    be = segment.Sam3ImageBackend(min_thresh=0.05, cap=60)
    a.out.mkdir(parents=True, exist_ok=True)
    aux = list(segment.CONTAINER_PROMPTS) + list(segment.CLUTTER_PROMPTS)
    for key in sorted(names):
        f = a.out / f"{key}.npz"
        if f.exists():
            continue
        prompts = [segment.FOOD] + segment.prompt_names(names[key], 12, False) + aux
        img = Image.open(view_rgb_path(a.rgb_dir, key)).convert("RGB")
        sc = segment.IMAGE_SIDE / max(img.size) if hasattr(segment, "IMAGE_SIDE") else 1008 / max(img.size)
        if sc < 1:
            img = img.resize((round(img.width * sc), round(img.height * sc)), Image.BILINEAR)
        st = be.set_image(img)
        dets = {p: be.detect(st, p) for p in prompts}
        save_dump(f, prompts, [dets], extra={"names": names[key], "image_hw": [img.height, img.width], "min_thresh": 0.05})
        print(key, {p: int(len(dets[p][1])) for p in prompts}, flush=True)


def identity_linker(raw_maps, name_px, frame_scores):
    """Single-frame 'linking': keep the raw instance ids; name = majority name-prompt votes (segment._choose_name)."""
    from foodscan import segment
    meta = {}
    for g, px in name_px.items():
        sc = [v.get(g) for v in frame_scores.values() if g in v]
        meta[g] = {"name": segment._choose_name(px), "concept_index": 0, "mean_score": float(np.mean(sc)) if sc else 0.0, "kind": "food", "name_px": px}
    return raw_maps, meta, frame_scores, {"linker": "identity (single frame)"}


def cmd_masks(a):
    from foodscan import segment
    from foodscan.sam_replay import ReplayBackend
    import tempfile
    names = json.loads(Path(a.names).read_text())
    a.out.mkdir(parents=True, exist_ok=True)
    for key in sorted(names):
        f = a.dump / f"{key}.npz"
        if not f.exists() or (a.out / key / "instances.json").exists():
            continue
        with tempfile.TemporaryDirectory() as td:
            sd = Path(td) / "scan"
            (sd / "rgb").mkdir(parents=True)
            hw = json.loads(str(np.load(f, allow_pickle=False)["index"]))["frames"]["0"]["hw"]
            Image.new("RGB", (hw[1], hw[0])).save(sd / "rgb" / "000000.jpg")     # segment_scan only lists the frame files; the replay backend serves the detections (and checks the size)
            segment.segment_scan(sd, names[key], mode="image", predictor=ReplayBackend(f), linker=identity_linker, out_dir=a.out / key, simplify_names=False)


def match_instances(label_map: np.ndarray, instances: dict, gt_masks: dict, min_iou: float = 0.3):
    """One-to-one assignment of SAM food instances to GT items by IoU (Hungarian).  Returns ({gt name: bool mask}, misses [gt names], orphans [instance ids], ious {gt name: iou})."""
    from scipy.optimize import linear_sum_assignment
    ids = [int(k) for k in instances]
    gn = list(gt_masks)
    M = np.zeros((len(gn), len(ids)))
    inst_m = {i: label_map == i for i in ids}
    for r, n in enumerate(gn):
        for c, i in enumerate(ids):
            u = np.logical_or(gt_masks[n], inst_m[i]).sum()
            M[r, c] = np.logical_and(gt_masks[n], inst_m[i]).sum() / max(u, 1)
    out, ious, used = {}, {}, set()
    if M.size:
        r, c = linear_sum_assignment(-M)
        for rr, cc in zip(r, c):
            if M[rr, cc] >= min_iou:
                out[gn[rr]] = inst_m[ids[cc]]
                ious[gn[rr]] = float(M[rr, cc])
                used.add(ids[cc])
    return out, [n for n in gn if n not in out], [i for i in ids if i not in used], ious


def cmd_match(a):
    from eval import madima_io as IO
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    res = {}
    for d in sorted(Path(a.masks).iterdir()):
        if not (d / "instances.json").exists():
            continue
        meal, dist = d.name.split("_")
        v = IO.load_lidar(meals[meal]["dir"], dist)
        lm = np.asarray(Image.open(d / "000000.png"))
        H, W = v["depth"].shape
        lm = np.asarray(Image.fromarray(lm).resize((W, H), Image.NEAREST))
        inst = json.loads((d / "instances.json").read_text())
        gt = IO.item_masks(v)
        m, miss, orph, ious = match_instances(lm, inst, gt)
        res[d.name] = {"misses": miss, "orphans": orph, "iou": ious, "n_instances": len(inst), "instance_names": {k: v_["name"] for k, v_ in inst.items()}}
    Path(a.out).write_text(json.dumps(res, indent=1))
    n_gt = sum(len(r["iou"]) + len(r["misses"]) for r in res.values())
    print("views", len(res), "gt items", n_gt, "misses", sum(len(r["misses"]) for r in res.values()), "orphans", sum(len(r["orphans"]) for r in res.values()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("dump")
    d.add_argument("--rgb-dir", type=Path, required=True)
    d.add_argument("--names", type=Path, required=True)
    d.add_argument("--out", type=Path, required=True)
    m = sp.add_parser("masks")
    m.add_argument("--dump", type=Path, required=True)
    m.add_argument("--names", type=Path, required=True)
    m.add_argument("--out", type=Path, required=True)
    t = sp.add_parser("match")
    t.add_argument("--masks", type=Path, required=True)
    t.add_argument("--root", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    n = sp.add_parser("names")
    n.add_argument("--root", type=Path, required=True)
    n.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    {"dump": cmd_dump, "masks": cmd_masks, "match": cmd_match, "names": lambda a: make_names(a.root, a.out)}[a.cmd](a)


if __name__ == "__main__":
    main()
