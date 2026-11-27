"""Prompt-variant SAM 3 dumps: same format as eval.samlift_dump (foodscan.sam_replay), so segment_scan / run_meal replay them unchanged.

    python -m eval.samprompt_dump --base DUMP --out ROOT --list LIST --variant NAME [--thr T] [--critic PKL|vlm|oracle|all] [--splitter crop|points_dt|points_col]

Every variant keeps the base dump's prompt KEYS ("food", the scene-name prompts, aux prompts) so the pipeline needs no change; only the detections under a key change.
  base          copy (reference)
  alias         key "food" := the base detections of "food item" (CPU only, no model)
  union         key "food" := base "food" + "food item" detections (the latter dropped when IoU >= 0.8 with a kept one; CPU only)
  food:TEXT     key "food" := fresh SAM 3 detections for the generic text TEXT
  phrase:MODE   fresh SAM 3 detections for every scene-name prompt with another text; "food" and aux copied from the base.  Dev names are hyphenated
                ("toast-with-strawberry-jam") and the default prompt keeps only the last two words ("mac and cheese" -> "and cheese").  MODE: nat = default
                prompt with hyphens/underscores/trailing digits cleaned; full = the full item name, cleaned; sing = nat with the last word singular; fullsing.
  resplit       candidate detections (eval.samprompt_critic.candidates) that the trigger flags as multi-item are replaced by sub-masks (splitter below):
                  crop        re-run the SAME text prompt on an upscaled crop of the mask's bounding box, clip to the mask
                  points_dt   SAM 3 interactive point prompts at distance-transform peaks (the other peaks are negative points), clip to the mask
                  points_col  the same at the two Lab-colour-cluster seeds
                A split is accepted only if >= 2 pieces of >= 10 % of the mask are found and cover >= 60 % of it (overlaps go to the higher score);
                an uncovered remainder >= 10 % stays as a piece with the parent's score.
  trigger (--critic): `all` (every candidate), `oracle` (GT multi label: an upper bound, never a result), a pickled samprompt_critic model (P >= its threshold, or --thr),
                `vlm` (samprompt_vlm.VlmCritic, P >= --thr).
Resumable and work-stealing (eval.runmeal_learned_run.claim).  No GT except the oracle trigger and the oracle scene names, as samlift_dump.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import time
import traceback
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from eval.runmeal_learned_run import claim
from eval.samprompt_critic import Critic, candidates, frame_inputs, iter_ctx
from foodscan import segment
from foodscan.sam_replay import ReplayBackend, frame_entry

IMAGE_SIDE = 1008
MIN_PIECE, MIN_COVER = 0.10, 0.60


def singular(w: str) -> str:
    if w.endswith(("us", "ss", "is")) or len(w) < 4:
        return w
    if w.endswith("ies"):
        return w[:-3] + "y"
    if w.endswith(("oes", "ches", "shes", "xes", "sses")):
        return w[:-2]
    return w[:-1] if w.endswith("s") else w


def phrase(p: str, mode: str, origin: dict | None = None) -> str:
    """Text sent to SAM 3 for scene-name prompt `p` (origin = segment.prompt_origin: p -> full item name)."""
    t = origin[p] if mode.startswith("full") and origin and p in origin else p
    t = re.sub(r"\s+", " ", re.sub(r"[-_]+", " ", t)).strip()
    t = re.sub(r"\s\d+$", "", t)                                    # "costco salad sushi roll 2" -> "... roll"
    if mode.endswith("sing"):
        w = t.split()
        t = " ".join(w[:-1] + [singular(w[-1])])
    return t


def union(d1: tuple, d2: tuple, iou: float = 0.8, cap: int = 60) -> tuple:
    ms, ss = [m for m in d1[0]], [s for s in d1[1]]
    keep = len(ms)
    for m, s in zip(*d2):
        if not any((m & k).sum() / max((m | k).sum(), 1) >= iou for k in ms[:keep]):
            ms.append(m)
            ss.append(s)
    o = np.argsort(-np.asarray(ss, np.float32))[:cap]
    return (np.array([ms[i] for i in o], bool).reshape(-1, *d1[0].shape[-2:]), np.asarray([ss[i] for i in o], np.float32))


# ---------------------------------------------------------------- splitters

def resolve(pieces: list, parent: np.ndarray, score: float):
    """Accept rule shared by the splitters: pieces = [(score, mask)] -> disjoint pieces inside the parent, or None."""
    a = int(parent.sum())
    out, taken = [], np.zeros_like(parent)
    for s, m in sorted(pieces, key=lambda x: -x[0]):
        m = m & parent & ~taken
        if m.sum() >= MIN_PIECE * a:
            out.append((s, m))
            taken |= m
    if len(out) < 2 or taken.sum() < MIN_COVER * a:
        return None
    rest = parent & ~taken
    if rest.sum() >= MIN_PIECE * a:
        out.append((score, rest))
    return out


def crop_split(eng, img: Image.Image, parent: np.ndarray, prompt: str, score: float, thr: float):
    ys, xs = np.nonzero(parent)
    h, w = parent.shape
    pad = int(0.15 * max(xs.max() - xs.min(), ys.max() - ys.min())) + 8
    x0, x1, y0, y1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, w), max(ys.min() - pad, 0), min(ys.max() + pad + 1, h)
    cw, ch = x1 - x0, y1 - y0
    sc = IMAGE_SIDE / max(cw, ch)
    crop = img.crop((x0, y0, x1, y1)).resize((round(cw * sc), round(ch * sc)), Image.BICUBIC)
    ms, ss = eng.detect(eng.set_image(crop), prompt)
    pieces = []
    for m, s in zip(ms, ss):
        if s < thr:
            continue
        full = np.zeros_like(parent)
        full[y0:y1, x0:x1] = cv2.resize(m.astype(np.uint8), (cw, ch), interpolation=cv2.INTER_NEAREST).astype(bool)
        pieces.append((float(s), full))
    return resolve(pieces, parent, score)


def seeds_dt(parent: np.ndarray, img: Image.Image, k_max: int = 4) -> list:
    dt = ndi.distance_transform_edt(parent)
    d = float(dt.max())
    pk = (dt == ndi.maximum_filter(dt, size=max(3, int(0.6 * d) * 2 + 1))) & (dt >= 0.5 * d)
    lab, n = ndi.label(pk)
    pts = [(dt[lab == i].max(), tuple(np.argwhere(lab == i)[0][::-1])) for i in range(1, n + 1)]
    return [p for _, p in sorted(pts, reverse=True)[:k_max]]


def seeds_col(parent: np.ndarray, img: Image.Image) -> list:
    lab = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2LAB).astype(np.float32)
    ys, xs = np.nonzero(parent)
    if len(ys) < 20:
        return []
    _, lb, ctr = cv2.kmeans(lab[ys, xs], 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0), 1, cv2.KMEANS_PP_CENTERS)
    lb = lb.ravel()
    dt = ndi.distance_transform_edt(parent)
    out = []
    for k in (0, 1):
        cl = np.zeros_like(parent)
        cl[ys[lb == k], xs[lb == k]] = True
        cc, n = ndi.label(cl)
        if not n:
            continue
        big = cc == (np.bincount(cc.ravel())[1:].argmax() + 1)
        y, x = np.unravel_index(np.where(big, dt, -1).argmax(), dt.shape)
        out.append((int(x), int(y)))
    return out


def point_split(eng, st, img: Image.Image, parent: np.ndarray, score: float, seeds_fn):
    seeds = seeds_fn(parent, img)
    if len(seeds) < 2:
        return None
    pieces = []
    for k, s in enumerate(seeds):
        pts = np.array([s] + [o for j, o in enumerate(seeds) if j != k], np.float32)
        lab = np.array([1] + [0] * (len(seeds) - 1))
        m, sc, _ = eng.predict_points(st, pts, lab)
        pieces.append((float(sc[0]), m[0].astype(bool)))
    return resolve([(score, m) for _, m in pieces], parent, score)


# ---------------------------------------------------------------- engine, triggers

class Engine(segment.Sam3ImageBackend):
    """segment.Sam3ImageBackend + SAM 3 interactive point prompts (extra decoder, loaded only when `points`)."""

    def __init__(self, points: bool = False, min_thresh: float = 0.05, cap: int = 60, device: str = "cuda"):
        from sam3.model.sam3_image_processor import Sam3Processor
        from sam3.model_builder import build_sam3_image_model
        model = build_sam3_image_model(device="cpu", enable_inst_interactivity=points)
        model.backbone.half()
        self.proc = Sam3Processor(model.to(device), device=device, confidence_threshold=min_thresh)
        self.model, self.cap = model, cap

    def predict_points(self, st, pts, labels):
        import torch
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            return self.model.predict_inst(st, point_coords=pts, point_labels=labels, multimask_output=False)


def make_trigger(spec: str, thr: float | None):
    if spec == "all":
        return lambda c: True
    if spec == "oracle":
        return lambda c: bool(c["label"])
    if spec == "vlm":
        from eval.samprompt_vlm import VlmCritic
        v = VlmCritic()
        return lambda c: v.prob(c) >= thr
    cr = Critic(Path(spec))
    return lambda c: cr.prob(c) >= (cr.thr if thr is None else thr)


def thr_of(prompt: str, names: list[str]) -> float:
    if prompt == segment.FOOD:
        return segment.FOOD_THRESH
    return segment.name_thresholds(segment.prompt_names(names, 12, False))[prompt]


# ---------------------------------------------------------------- scene

def dump_scene(sd: Path, base: Path, out: Path, a, eng, trig) -> tuple[float, dict]:
    t = time.time()
    rb = ReplayBackend(base)
    prompts = rb.idx["prompts"]
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    name_prompts = [p for p in segment.prompt_names(names, 0, False) if p in rb.pi]
    origin = segment.prompt_origin(names, 0, False)
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    ctxs: dict[int, list] = {}
    if a.variant == "resplit":
        for c in iter_ctx(sd, rb, with_gt=a.critic == "oracle"):
            ctxs.setdefault(c["fi"], []).append(c)
    arrs, idx = {}, {"prompts": prompts, "min_thresh": rb.idx.get("min_thresh"), "image_side": IMAGE_SIDE, "frames": {}, "variant": vars(a) | {"base": str(a.base)}}
    stats = dict(cands=0, flagged=0, split=0)
    for fi, f in enumerate(files):
        hw = tuple(rb.idx["frames"][str(fi)]["hw"])
        img = Image.open(f).convert("RGB").resize(hw[::-1], Image.BILINEAR)
        dets = {p: rb.detect(fi, p) for p in prompts}
        st = None
        if a.variant == "alias":
            dets[segment.FOOD] = rb.detect(fi, "food item")
        elif a.variant == "union":
            dets[segment.FOOD] = union(rb.detect(fi, segment.FOOD), rb.detect(fi, "food item"))
        elif a.variant.startswith("food:"):
            dets[segment.FOOD] = eng.detect(eng.set_image(img), a.variant[5:])
        elif a.variant.startswith("phrase:"):
            st = eng.set_image(img)
            for p in name_prompts:
                dets[p] = eng.detect(st, phrase(p, a.variant.split(":")[1], origin))
        elif a.variant == "resplit" and fi in ctxs:
            lst = {p: [(float(s), m) for m, s in zip(*dets[p])] for p in prompts}
            drop: dict[str, set] = {p: set() for p in prompts}
            for c in ctxs[fi]:
                stats["cands"] += 1
                if not trig(c):
                    continue
                stats["flagged"] += 1
                if st is None:
                    st = eng.set_image(img)
                th = thr_of(c["prompt"], names)
                res = (crop_split(eng, img, c["mask"], c["prompt"], c["score"], th) if a.splitter == "crop" else
                       point_split(eng, st, img, c["mask"], c["score"], seeds_dt if a.splitter == "points_dt" else seeds_col))
                if res:
                    stats["split"] += 1
                    drop[c["prompt"]].add(c["i"])
                    lst[c["prompt"]] += res
            for p in prompts:
                if drop[p]:
                    keep = sorted([x for i, x in enumerate(lst[p][:len(dets[p][1])]) if i not in drop[p]] + lst[p][len(dets[p][1]):], key=lambda x: -x[0])[:60]
                    dets[p] = (np.array([m for _, m in keep], bool).reshape(-1, *hw), np.array([s for s, _ in keep], np.float32))
        idx["frames"][str(fi)] = frame_entry(prompts, dets, fi, arrs, list(hw))
        del st
        if fi % 6 == 5:
            segment._free_gpu()
    tmp = out.with_name(out.name + ".tmp.npz")
    np.savez_compressed(tmp, index=np.array(json.dumps(idx, default=str)), **arrs)
    os.replace(tmp, out)
    return time.time() - t, stats


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, required=True, help="dump root (ROOT/<set>/<scene>.npz) of the default prompting")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--variant", required=True, help="base | alias | union | food:TEXT | phrase:nat|full|sing|fullsing | resplit")
    ap.add_argument("--critic", default="all", help="resplit trigger: all | oracle | vlm | model.pkl")
    ap.add_argument("--splitter", default="crop", choices=["crop", "points_dt", "points_col"])
    ap.add_argument("--thr", type=float, default=None)
    ap.add_argument("--sets", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.sets:
        lines = [x for x in lines if x[0] in a.sets.split(",")]
    from eval.samlift_report import check_sets
    check_sets({x[0] for x in lines})
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(lines)
    eng = trig = None
    t0 = time.time()
    for sset, d in lines:
        sd = Path(d)
        f = a.out / sset / f"{sd.name}.npz"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if not claim(a.out, "dump", f"{sset}_{sd.name}"):
            continue
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            if a.variant == "base":
                shutil.copy(a.base / sset / f"{sd.name}.npz", f)
            else:
                if eng is None and a.variant not in ("alias", "union"):
                    eng = Engine(points=a.splitter.startswith("points"))
                if trig is None and a.variant == "resplit":
                    trig = make_trigger(a.critic, a.thr)
                dt, st = dump_scene(sd, a.base / sset / f"{sd.name}.npz", f, a, eng, trig)
                print("ok", sd.name, f"{dt:.0f}s", st, flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()
        shutil.rmtree(a.out / ".claim" / "dump" / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
