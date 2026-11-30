"""Naming experiments on the MF3D e2e scans: food-box stage (CPU) and VLM naming configs (needs $OPENAI_BASE_URL vLLM).

    python -m eval.mf3d_naming_exp boxes SCANS RES [--shard K --nshards N]      # thesis env: fuse + plane -> per-frame food boxes
    python -m eval.mf3d_naming_exp names SCANS RES --configs base,crop,... [--workers 32] [--keys a,b]   # vlm env, vLLM up

boxes writes RES/boxes/<variant>/<key>.json {idx, boxes, gt_iou}: pixel boxes of the above-plane points (3D footprint, label free) in the
3 pick_frames frames, and their IoU with the GT-mask bbox (quality check only; nothing downstream sees the GT).
names writes RES/<config>/names/<variant>/<key>.json {key, names, items}, the layout `mf3d_e2e_run B --names-from RES/<config>` reads.
Configs: base (3 full frames, the integrated_v1 behaviour), crop (3 tight crops, one joint answer), vote / crop_vote (joint + per-view majority
on full frames / crops), crop1 (the overhead crop alone), crop2s (two-stage: coarse class, then specific name given the class).
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

COARSE = ("meat", "poultry", "fish or seafood", "egg dish", "vegetable", "fruit", "bread or baked good", "pastry or sweet dessert",
          "pasta, rice or grain dish", "potato dish", "soup, stew or sauce", "salad or mixed dish", "cheese or dairy",
          "nuts, seeds or snack", "sandwich, wrap or pizza", "other")
STAGE1 = ("This is a photo of food for a nutrition study. First decide which broad class the food belongs to, from this list only: "
          + "; ".join(COARSE) + ". Answer with JSON only: {\"items\": [{\"name\": str, \"ingredients\": [str], \"container\": str}]} where "
          "'name' is the broad class.")


def gt_box(scan: Path, fi: int, size):
    p = scan / "gt/masks" / f"{fi:06d}.png"
    if not p.exists():
        return None
    m = np.asarray(Image.open(p)) > 0
    if not m.any():
        return None
    ys, xs = np.where(m)
    sx, sy = size[0] / m.shape[1], size[1] / m.shape[0]
    return xs.min() * sx, ys.min() * sy, (xs.max() + 1) * sx, (ys.max() + 1) * sy


def iou(a, b):
    if a is None or b is None:
        return None
    iw, ih = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    i = max(iw, 0) * max(ih, 0)
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u


def boxes_one(scan: Path) -> dict:
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.naming import pick_frames, project_box
    from foodscan.run_meal import ARKIT_UP
    from foodscan.volume import fit_support_plane_info, points_above_plane
    sc = Scan(scan, poses="arkit")
    _, pcd = fuse(sc, voxel=0.003, stride=2)
    pts = np.asarray(pcd.points)
    plane, _ = fit_support_plane_info(pts, up_hint=ARKIT_UP)
    above = points_above_plane(pts, plane, min_height=0.01)   # 3 mm still holds the table's depth noise (top1 scans)
    fr = pick_frames(sc, 3)
    bx = [project_box(f, above) for f in fr]
    return {"idx": [f.index for f in fr], "boxes": [None if b is None else [float(x) for x in b] for b in bx],
            "gt_iou": [iou(b, gt_box(scan, f.index, f.rgb_size)) for b, f in zip(bx, fr)], "n_above": int(len(above))}


def run_cfg(cfg: str, frames: list, crops: list, backend: str = "openai"):
    from foodscan import naming
    if cfg == "base":
        return naming.name_scan(frames)
    if cfg == "crop":
        return naming.name_scan(crops)
    if cfg == "vote":
        return naming.name_scan(frames, vote=True)
    if cfg == "crop_vote":
        return naming.name_scan(crops, vote=True)
    if cfg == "crop_vocab":   # tight crops, names constrained to the FNDDS vocabulary
        return naming.name_scan(crops, constrain=True)
    if cfg == "crop_vote_vocab":
        return naming.name_scan(crops, vote=True, constrain=True)
    if cfg == "crop1":
        return naming.name_scan(crops[:1])
    if cfg == "crop2s":     # coarse class from the crops, then the specific name with the class as a hint
        naming.PROMPTS["_s1"] = STAGE1
        c = naming.name_foods(crops, backend, None, prompt="_s1", constrained=True, multiview=True)
        cls = c[0]["name"] if c else "food"
        k = f"_s2_{cls}"
        naming.PROMPTS[k] = f"The food in the image is a kind of {cls}. " + naming.PROMPT_SPECIFIC
        it = naming.name_foods(crops, backend, None, prompt=k, constrained=True, multiview=True)
        return it or naming.name_scan(crops)
    raise ValueError(cfg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["boxes", "names", "signals"])
    ap.add_argument("scans", type=Path); ap.add_argument("res", type=Path)
    ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--variants", default="orbit,top1"); ap.add_argument("--configs", default="base,crop")
    ap.add_argument("--workers", type=int, default=32); ap.add_argument("--keys", default=""); ap.add_argument("--keys-file", type=Path, default=None)
    a = ap.parse_args()
    keys = sorted(p.parent.name for p in (a.scans / "orbit").glob("*/gt.json"))
    if a.keys:
        keys = [k for k in keys if k in a.keys.split(",")]
    if a.keys_file:     # one key per line (keys may contain spaces)
        want = set(a.keys_file.read_text().splitlines()); keys = [k for k in keys if k in want]
    todo = [(v, k) for k in keys for v in a.variants.split(",")][a.shard::a.nshards]

    def work(t):
        v, k = t
        try:
            if a.stage == "boxes":
                dst = a.res / "boxes" / v / f"{k}.json"
                if dst.exists():
                    return
                out = boxes_one(a.scans / v / k)
                dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(json.dumps(out)); return
            from foodscan.loader import Scan
            from foodscan.naming import crop_view, pick_frames
            if a.stage == "signals":     # opt-in raw signal logging (NAMING_PREREG); crops exactly as the crop_vote config
                dst = a.res / "signals" / v / f"{k}.json"
                prev = json.loads(dst.read_text()) if dst.exists() else None
                if prev and all(s in prev and "err" not in prev[s] for s in ("h0", "logprobs", "samples", "forced", "verify")):
                    return
                fr = pick_frames(Scan(a.scans / v / k, poses="arkit"), 3)
                bj = json.loads((a.res / "boxes" / v / f"{k}.json").read_text())["boxes"]
                from foodscan import naming_signals
                out = naming_signals.collect([crop_view(f.rgb(), b) for f, b in zip(fr, bj)], prev)
                out["meta"] = {"key": k, "variant": v, "commit": open(Path(__file__).resolve().parents[1] / "COMMIT").read().strip() if (Path(__file__).resolve().parents[1] / "COMMIT").exists() else None,
                               "boxes": bj}
                dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(json.dumps(out)); return
            fr = pick_frames(Scan(a.scans / v / k, poses="arkit"), 3)
            imgs = [f.rgb() for f in fr]
            bj = json.loads((a.res / "boxes" / v / f"{k}.json").read_text())["boxes"]
            crops = [crop_view(im, b) for im, b in zip(imgs, bj)]
            for cfg in a.configs.split(","):
                dst = a.res / cfg / "names" / v / f"{k}.json"
                if dst.exists():
                    continue
                items = run_cfg(cfg, imgs, crops)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(json.dumps({"key": k, "variant": v, "mode": "names", "names": [i["name"] for i in items], "items": items}))
        except Exception:      # noqa: BLE001
            print("ERR", v, k, traceback.format_exc()[-600:], file=sys.stderr, flush=True)
    with ThreadPoolExecutor(1 if a.stage == "boxes" else a.workers) as ex:
        for i, _ in enumerate(ex.map(work, todo)):
            if i % 50 == 0:
                print(a.stage, i, len(todo), flush=True)


if __name__ == "__main__":
    main()
