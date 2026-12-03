"""samprompt2 GPU runner: SAM 3 prompting arms P0r / P1 / P2 / P3 / P4 written as replayable dumps (foodscan.sam_replay format, frames at 1008 x 756).

    python -m eval.sp2_dump --base-dump DIR --list LIST --out ROOT [--arms p0r,p1,...] [--deadline-min M]

Pre-declared in docs/SAM_PROMPTING.md.  Everything is GT-free except the oracle item names (from gt/masks/instances.json, as every dump in this repo).
Output ROOT/<arm>/<set>/<scene>.npz holds the base dump's prompt list (so the unchanged lift replays) with the arm's detections for the generic key ("food" slot =
the prompt "single food item"), every oracle-name prompt and plate / bowl / cup; the other prompts (clutter, sauce, food item) are copied from the base dump.

States, per frame:  full  = the 1008 x 756 resized frame (what the base dump saw);  crop = the native 1920 x 1440 frame cropped to a square around the dish
(box from the base dump's top plate / bowl detection, else the union of the generic masks, else the whole frame), SAM 3 resizes it to 1008 x 1008 internally;
tiles = four overlapping sub-crops (0.6 of the crop side) of that crop.  Masks are mapped back to the 1008 x 756 canvas.
Arms:
  p0r   all prompts on the full frame again (determinism check + runtime).
  p1    generic + names + plate/bowl/cup on the crop.
  p2    the same on whole crop + 4 tiles, masks merged (NMS + fragment merge across tile borders).
  p3r1 / p3   per-name exemplar refinement on the crop, after one / two rounds: for each name the most confident instance (score >= 0.3) is a positive box exemplar,
        the top instances of touching OTHER names (<= 3) are negative box exemplars; session = text(name) + boxes.  p3p = positive exemplars only (ablation).
        Names only; generic = p1's.   p3g = p3 plus generic := refined name instances + uncovered p1 generic masks.
  p3f / p3fg   the same as p3 / p3g on the full frame (pass 1 = p0r).
  p4    generic "single food item" on the full frame with negative box exemplars (top plate / bowl / cup / clutter detection of the base dump, score >= 0.5, <= 4).
  p4c   the same on the crop with negatives = the crop pass's plate / bowl / cup.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

IMAGE_SIDE = 1008
GENERIC = "single food item"
CONTAINER = ("plate", "bowl", "cup")
CLUTTER = ("fork", "knife", "spoon", "napkin", "phone")
POS_THR, NEG_THR, NEG_MAX, TOUCH_FRAC = 0.3, 0.3, 3, 0.008
CROP_MARGIN, CROP_MIN, TILE_FRAC = 0.08, 640, 0.6
ALL_ARMS = ["p0r", "p1", "p2", "p3r1", "p3", "p3p", "p3g", "p3f", "p3fg", "p4", "p4c"]


# ----------------------------------------------------------------------------- pure helpers (unit-tested)
def mask_bbox(m: np.ndarray):
    ys, xs = np.nonzero(m)
    if not len(ys):
        return None
    return float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)


def dish_box_canvas(dets: dict, thr: float = 0.3, food_thr: float = 0.3):
    """xyxy box in dump pixels around the dish: largest of the top plate/bowl detections, else the union of generic masks, else None."""
    best, bb = 0.0, None
    for p in ("plate", "bowl"):
        m, s = dets[p]
        if len(s) and s[0] >= thr:
            i = int(np.argmax(s))
            a = float(m[i].sum())
            if a > best:
                best, bb = a, mask_bbox(m[i])
    if bb is not None:
        return bb
    m, s = dets["food"]
    sel = [i for i in range(len(s)) if s[i] >= food_thr]
    if sel:
        return mask_bbox(np.any(m[sel], axis=0))
    return None


def crop_rect_native(box, dump_wh, native_wh, margin: float = CROP_MARGIN, min_side: int = CROP_MIN):
    """Square crop (x0, y0, side) in native pixels around `box` (dump pixels); whole short side when box is None."""
    W, H = native_wh
    side_max = min(W, H)
    if box is None:
        return (W - side_max) // 2, (H - side_max) // 2, side_max
    sx, sy = W / dump_wh[0], H / dump_wh[1]
    x0, y0, x1, y1 = box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy
    s = max(x1 - x0, y1 - y0) * (1 + 2 * margin)
    s = int(round(min(max(s, min_side), side_max)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ox = int(round(min(max(cx - s / 2, 0), W - s)))
    oy = int(round(min(max(cy - s / 2, 0), H - s)))
    return ox, oy, s


def tile_rects(rect, frac: float = TILE_FRAC):
    x0, y0, s = rect
    t = int(round(s * frac))
    o = s - t
    return [(x0 + dx, y0 + dy, t) for dy in (0, o) for dx in (0, o)]


def to_canvas(masks: np.ndarray, rect, native_wh, canvas_hw) -> np.ndarray:
    """Masks (n, s, s) bool of a native square crop (x0, y0, s) -> (n, H, W) bool on the dump canvas."""
    H, W = canvas_hw
    x0, y0, s = rect
    fx, fy = W / native_wh[0], H / native_wh[1]
    tw, th = max(1, int(round(s * fx))), max(1, int(round(s * fy)))
    ox, oy = int(round(x0 * fx)), int(round(y0 * fy))
    out = np.zeros((len(masks), H, W), bool)
    for k, m in enumerate(masks):
        r = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((tw, th), Image.BILINEAR)) > 127
        h2, w2 = min(th, H - oy), min(tw, W - ox)
        if h2 > 0 and w2 > 0:
            out[k, oy:oy + h2, ox:ox + w2] = r[:h2, :w2]
    return out


def iou(a: np.ndarray, b: np.ndarray) -> float:
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def cxcywh_norm(box, wh):
    return [(box[0] + box[2]) / 2 / wh[0], (box[1] + box[3]) / 2 / wh[1], (box[2] - box[0]) / wh[0], (box[3] - box[1]) / wh[1]]


def touches_tile_cut(m: np.ndarray, rect, rects_all, native_wh, canvas_hw, pad: int = 3) -> bool:
    """True when mask m (canvas) reaches an INNER edge of the tile `rect` (an edge that is not an edge of the union of all tiles)."""
    H, W = canvas_hw
    fx, fy = W / native_wh[0], H / native_wh[1]
    x0, y0, s = rect
    X0, Y0 = min(r[0] for r in rects_all), min(r[1] for r in rects_all)
    X1, Y1 = max(r[0] + r[2] for r in rects_all), max(r[1] + r[2] for r in rects_all)
    ex0, ey0, ex1, ey1 = int(x0 * fx), int(y0 * fy), int((x0 + s) * fx), int((y0 + s) * fy)
    hit = False
    if x0 > X0:
        hit |= bool(m[:, max(ex0, 0):ex0 + pad].any())
    if y0 > Y0:
        hit |= bool(m[max(ey0, 0):ey0 + pad, :].any())
    if x0 + s < X1:
        hit |= bool(m[:, max(ex1 - pad, 0):ex1].any())
    if y0 + s < Y1:
        hit |= bool(m[max(ey1 - pad, 0):ey1, :].any())
    return hit


def merge_candidates(cands: list, nms_iou: float = 0.5, cover: float = 0.5, union_ov: float = 0.3):
    """cands: [(mask (H,W) bool, score, cut bool, whole bool)] -> (masks, scores).  Greedy by score: a duplicate (IoU > nms_iou) of a kept mask is dropped;
    a CUT fragment (touches an inner tile edge) mostly covered (> `cover` of its area) by a kept mask is dropped; two cut fragments overlapping > union_ov of the smaller
    one are united; everything else is kept."""
    order = sorted(range(len(cands)), key=lambda i: -cands[i][1])
    kept: list[list] = []
    for i in order:
        m, s, cut, whole = cands[i]
        a = float(m.sum())
        if not a:
            continue
        drop = False
        for k in kept:
            if iou(m, k[0]) > nms_iou:
                drop = True
                break
            inter = float((m & k[0]).sum())
            if cut and inter / a > cover:
                drop = True
                break
            if cut and k[2] and inter / min(a, float(k[0].sum())) > union_ov:
                k[0] = k[0] | m
                drop = True
                break
        if not drop:
            kept.append([m, s, cut, whole])
    if not kept:
        return np.zeros((0,) + cands[0][0].shape, bool) if cands else np.zeros((0, 0, 0), bool), np.zeros(0, np.float32)
    return np.stack([k[0] for k in kept]), np.array([k[1] for k in kept], np.float32)


def dedupe_masks(masks: list, thr: float = 0.85) -> list:
    keep = []
    for i, m in enumerate(masks):
        keep.append(not any(keep[j] and iou(m, masks[j]) > thr for j in range(i)))
    return keep


def union_generic(refined: tuple, original: tuple, thr: float = 0.3, cov: float = 0.5, dedupe_thr: float = 0.85):
    """p3g: generic := refined name instances (score >= thr, deduplicated) + original generic masks that are not covered by them."""
    rm, rs = refined
    om, os_ = original
    sel = [i for i in range(len(rs)) if rs[i] >= thr]
    ml = [rm[i] for i in sel]
    sl = [float(rs[i]) for i in sel]
    keep = dedupe_masks(ml, dedupe_thr)
    ml = [m for m, k in zip(ml, keep) if k]
    sl = [s for s, k in zip(sl, keep) if k]
    cov_all = np.any(ml, axis=0) if ml else None
    for i in range(len(os_)):
        m = om[i]
        a = float(m.sum())
        if os_[i] < thr:
            ml.append(m)
            sl.append(float(os_[i]))
            continue
        if cov_all is not None and (a == 0 or (m & cov_all).sum() / a >= cov):
            continue
        if any(iou(m, x) >= thr for x in ml):
            continue
        ml.append(m)
        sl.append(float(os_[i]))
    if not ml:
        return np.zeros((0,) + (om.shape[1:] if len(om) else rm.shape[1:]), bool), np.zeros(0, np.float32)
    order = np.argsort(-np.array(sl))
    return np.stack([ml[i] for i in order]), np.array([sl[i] for i in order], np.float32)


def pick_exemplars(name: str, dets: dict, names: list, dil_px: int, pos_thr: float = POS_THR, neg_thr: float = NEG_THR, neg_max: int = NEG_MAX, use_neg: bool = True):
    """dets {name: (masks (n,H,W), scores)} of the previous round.  -> (pos box xyxy or None, [neg boxes xyxy]).  Positive = most confident instance of `name`
    (score >= pos_thr); negatives = most confident instance of every OTHER name (score >= neg_thr) whose mask touches (within dil_px) or overlaps the positive's mask,
    closest first, at most neg_max."""
    from scipy.ndimage import binary_dilation
    m, s = dets.get(name, (np.zeros((0, 1, 1), bool), np.zeros(0)))
    if not len(s) or s.max() < pos_thr:
        return None, []
    pm = m[int(np.argmax(s))]
    pb = mask_bbox(pm)
    if pb is None or not use_neg:
        return pb, []
    pd = binary_dilation(pm, iterations=max(1, dil_px))
    negs = []
    for o in names:
        if o == name or o not in dets:
            continue
        om, os_ = dets[o]
        if not len(os_) or os_.max() < neg_thr:
            continue
        mm = om[int(np.argmax(os_))]
        ov = int((mm & pd).sum())
        if ov > 0:
            negs.append((-ov, mask_bbox(mm)))
    negs.sort(key=lambda t: t[0])
    return pb, [b for _, b in negs[:neg_max] if b is not None]


# ----------------------------------------------------------------------------- SAM 3 sessions
class Sam:
    def __init__(self, min_thresh: float = 0.05, cap: int = 60):
        from foodscan import segment
        self.b = segment.Sam3ImageBackend(min_thresh=min_thresh, cap=cap)
        self.cap = cap

    def set_image(self, img):
        return self.b.set_image(img)

    def _out(self, o, hw):
        if not len(o["scores"]):
            return np.zeros((0, *hw), bool), np.zeros(0, np.float32)
        m = o["masks"].reshape(-1, *o["masks"].shape[-2:]).bool().cpu().numpy()
        s = o["scores"].float().cpu().numpy()
        top = np.argsort(-s)[:self.cap]
        return m[top], s[top]

    def text(self, st, prompt: str, hw):
        m, s = self.b.detect(st, prompt)
        return m, s

    def session(self, st, text: str, pos: list, neg: list, wh, hw):
        """Text concept `text` + positive / negative box exemplars (xyxy pixels of the state's image, size wh = (w, h))."""
        import torch
        p = self.b.proc
        p.reset_all_prompts(st)
        o = None
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            o = p.set_text_prompt(prompt=text, state=st)
            for b in pos:
                o = p.add_geometric_prompt(cxcywh_norm(b, wh), True, st)
            for b in neg:
                o = p.add_geometric_prompt(cxcywh_norm(b, wh), False, st)
        r = self._out(o, hw)
        p.reset_all_prompts(st)
        return r


def sync():
    import torch
    torch.cuda.synchronize()
    return time.time()


# ----------------------------------------------------------------------------- per-frame arms
def prompts_sets(names_p: list):
    return [GENERIC] + names_p + list(CONTAINER)


def key_of(p: str) -> str:
    return "food" if p == GENERIC else p


def run_prompts(sam: Sam, st, prompts: list, hw) -> dict:
    return {key_of(p): sam.text(st, p, hw) for p in prompts}


def refine(sam: Sam, st, names_p: list, dets: dict, wh, hw, rounds: int, use_neg: bool, dil_px: int) -> list:
    """Per-name exemplar refinement; dets[name] = (masks, scores) of the pass-1 state space.  Returns [dets_after_round_1, dets_after_round_2...]."""
    outs = []
    cur = {n: dets[n] for n in names_p}
    for _ in range(rounds):
        new = {}
        for n in names_p:
            pb, nb = pick_exemplars(n, cur, names_p, dil_px, use_neg=use_neg)
            if pb is None:
                new[n] = cur[n]
                continue
            new[n] = sam.session(st, n, [pb], nb, wh, hw)
            if not len(new[n][1]):
                new[n] = cur[n]
        cur = new
        outs.append(dict(cur))
    return outs


def run_scene(sd: Path, base_path: Path, out_root: Path, sam: Sam, arms: list, set_name: str) -> dict:
    from eval.samlift_dump import prompts_for
    from foodscan import segment
    from foodscan.sam_replay import ReplayBackend, save_dump
    rb = ReplayBackend(base_path)
    prompts = rb.idx["prompts"]
    names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
    names_p = segment.prompt_names(names, 0, False)
    assert prompts == prompts_for(sd), "base dump prompt list differs from prompts_for"
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    frames = {a: [] for a in arms}
    tm = {k: 0.0 for k in ("full", "crop", "tiles", "p3_crop", "p3_full", "p4", "p4c")}
    need_full = any(a in arms for a in ("p0r", "p3f", "p3fg", "p4"))
    need_crop = any(a in arms for a in ("p1", "p2", "p3r1", "p3", "p3p", "p3g", "p4c"))
    need_tiles = "p2" in arms
    rounds_needed = 2
    for fi, f in enumerate(files):
        nat = Image.open(f).convert("RGB")
        full = nat.resize((round(nat.width * IMAGE_SIDE / max(nat.size)), round(nat.height * IMAGE_SIDE / max(nat.size))), Image.BILINEAR)
        hw = (full.height, full.width)
        wh_full = (full.width, full.height)
        base = {p: rb.detect(fi, p) for p in prompts}
        dets_arm: dict[str, dict] = {a: dict(base) for a in arms}
        ps = prompts_sets(names_p)
        # ---- full-frame state
        full_dets = None
        if need_full:
            t = sync()
            st = sam.set_image(full)
            full_dets = run_prompts(sam, st, ps, hw)
            tm["full"] += sync() - t
            if "p0r" in arms:
                dets_arm["p0r"].update(full_dets)
            if any(a in arms for a in ("p3f", "p3fg")):
                t = sync()
                dil = max(2, int(TOUCH_FRAC * hw[1]))
                r = refine(sam, st, names_p, full_dets, wh_full, hw, rounds_needed, True, dil)[-1]
                tm["p3_full"] += sync() - t
                for a in ("p3f", "p3fg"):
                    if a in arms:
                        dets_arm[a].update({n: r[n] for n in names_p})
                if "p3fg" in arms:
                    dets_arm["p3fg"]["food"] = union_generic(_merge_names(r, names_p, hw), base["food"])
            if "p4" in arms:
                t = sync()
                negs = []
                for p in CONTAINER + CLUTTER:
                    m, s = base[p]
                    if len(s) and s.max() >= 0.5:
                        b = mask_bbox(m[int(np.argmax(s))])
                        if b:
                            negs.append(b)
                negs = negs[:4]
                dets_arm["p4"]["food"] = sam.session(st, GENERIC, [], negs, wh_full, hw)
                tm["p4"] += sync() - t
            sam.b.proc.reset_all_prompts(st)
            del st
        # ---- crop state
        if need_crop:
            box = dish_box_canvas(base)
            rect = crop_rect_native(box, wh_full, nat.size)
            crop = nat.crop((rect[0], rect[1], rect[0] + rect[2], rect[1] + rect[2]))
            cwh = (rect[2], rect[2])
            chw = (rect[2], rect[2])
            t = sync()
            st = sam.set_image(crop)
            cd = run_prompts(sam, st, ps, chw)           # masks in crop pixels
            tm["crop"] += sync() - t
            conv = lambda d: {k: (to_canvas(m, rect, nat.size, hw), s) for k, (m, s) in d.items()}   # noqa: E731
            c1 = conv(cd)
            for a in ("p1", "p2"):
                if a in arms:
                    dets_arm[a].update(c1)
            if any(a in arms for a in ("p3r1", "p3", "p3g")):
                t = sync()
                dil = max(2, int(TOUCH_FRAC * rect[2]))
                rs = refine(sam, st, names_p, cd, cwh, chw, 2, True, dil)
                tm["p3_crop"] += sync() - t
                for a, r in (("p3r1", rs[0]), ("p3", rs[1]), ("p3g", rs[1])):
                    if a in arms:
                        dets_arm[a].update(c1)
                        dets_arm[a].update({n: (to_canvas(r[n][0], rect, nat.size, hw), r[n][1]) for n in names_p})
                if "p3g" in arms:
                    dets_arm["p3g"]["food"] = union_generic(_merge_names(dets_arm["p3g"], names_p, hw), c1["food"])
            if "p3p" in arms:
                t = sync()
                dil = max(2, int(TOUCH_FRAC * rect[2]))
                r = refine(sam, st, names_p, cd, cwh, chw, 2, False, dil)[-1]
                tm["p3_crop"] += sync() - t
                dets_arm["p3p"].update(c1)
                dets_arm["p3p"].update({n: (to_canvas(r[n][0], rect, nat.size, hw), r[n][1]) for n in names_p})
            if "p4c" in arms:
                t = sync()
                negs = []
                for p in CONTAINER:
                    m, s = cd[p]
                    if len(s) and s.max() >= 0.5:
                        b = mask_bbox(m[int(np.argmax(s))])
                        if b:
                            negs.append(b)
                dets_arm["p4c"].update(c1)
                r4m, r4s = sam.session(st, GENERIC, [], negs[:4], cwh, chw)
                dets_arm["p4c"]["food"] = (to_canvas(r4m, rect, nat.size, hw), r4s)
                tm["p4c"] += sync() - t
            sam.b.proc.reset_all_prompts(st)
            del st
            # ---- tiles
            if need_tiles:
                t = sync()
                trs = tile_rects(rect)
                cand = {key_of(p): [] for p in ps}
                for k, p in enumerate(ps):
                    m, s = c1[key_of(p)]
                    for i in range(len(s)):
                        cand[key_of(p)].append((m[i], float(s[i]), False, True))
                for tr in trs:
                    tcrop = nat.crop((tr[0], tr[1], tr[0] + tr[2], tr[1] + tr[2]))
                    st = sam.set_image(tcrop)
                    for p in ps:
                        if p in CONTAINER:
                            continue
                        m, s = sam.text(st, p, (tr[2], tr[2]))
                        mc = to_canvas(m, tr, nat.size, hw)
                        for i in range(len(s)):
                            cand[key_of(p)].append((mc[i], float(s[i]), touches_tile_cut(mc[i], tr, trs, nat.size, hw), False))
                    sam.b.proc.reset_all_prompts(st)
                    del st
                for p in ps:
                    if p in CONTAINER:
                        continue
                    cs = cand[key_of(p)]
                    dets_arm["p2"][key_of(p)] = merge_candidates(cs) if cs else (np.zeros((0, *hw), bool), np.zeros(0, np.float32))
                tm["tiles"] += sync() - t
        for a in arms:
            frames[a].append({p: (np.asarray(dets_arm[a][p][0], bool).reshape(-1, *hw), np.asarray(dets_arm[a][p][1], np.float32)) for p in prompts})
        if fi % 6 == 5:
            segment._free_gpu()
    meta = {k: v for k, v in rb.idx.items() if k not in ("prompts", "frames")}
    for a in arms:
        o = out_root / a / set_name / f"{sd.name}.npz"
        o.parent.mkdir(parents=True, exist_ok=True)
        tmp = o.with_name(o.name + ".tmp.npz")
        save_dump(tmp, prompts, frames[a], {**meta, "mask_source": f"sam3_sp2_{a}", "sp2_arm": a, "sp2_timing_s": tm, "base_dump": str(base_path)})
        os.replace(tmp, o)
    return tm


def _merge_names(dets: dict, names_p: list, hw):
    ml, sl = [], []
    for n in names_p:
        m, s = dets[n]
        for i in range(len(s)):
            ml.append(m[i])
            sl.append(float(s[i]))
    if not ml:
        return np.zeros((0, *hw), bool), np.zeros(0, np.float32)
    return np.stack(ml), np.array(sl, np.float32)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default=",".join(ALL_ARMS))
    ap.add_argument("--min-thresh", type=float, default=0.05)
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    arms = a.arms.split(",")
    assert all(x in ALL_ARMS for x in arms), arms
    scenes = [(ln.split("\t")[0], Path(ln.split("\t")[1].strip())) for ln in a.list.read_text().splitlines() if ln.strip()][:a.limit]
    sam, t0 = None, time.time()
    for sset, sd in scenes:
        todo = [x for x in arms if not (a.out / x / sset / f"{sd.name}.npz").exists()]
        if not todo:
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        base = a.base_dump / sset / f"{sd.name}.npz"
        if not base.exists():
            print("no base dump", sd.name, flush=True)
            continue
        try:
            if sam is None:
                sam = Sam(a.min_thresh)
            t = time.time()
            tm = run_scene(sd, base, a.out, sam, todo, sset)
            print("ok", sd.name, f"{time.time() - t:.0f}s", {k: round(v) for k, v in tm.items()}, flush=True)
        except Exception:                                                                     # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
