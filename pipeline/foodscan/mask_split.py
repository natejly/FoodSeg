"""Pre-lift 2D split of SAM masks into per-item parts (opt-in: run_meal --mask-split).

One SAM mask often spans several touching items of the same prompt name (rice + dal under "white rice").  Before the co-vote linker and the 3D lift,
each frame's mask is cut into parts using test-time cues only, on the low-res (depth-resolution) frame:
  seeds  depth: connected components of the mask after removing depth jumps / normal creases (+ erosion);  colour: k-means (k = 2, 3) in Lab, each cluster's
         largest connected component;
  parts  marker watershed from the seeds inside the mask; parts whose median Lab colour is within `lab_min` of an adjacent part are merged back (no split on a
         crease or ridge of one food);
  names  a part inherits the parent's name counts, so the linker joins same-food fragments across views as before.
Pieces that the lift would re-join by name need the post-lift merge off or instance-aware (--merge none / instance / instance+generic).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .segment import FIRST_RAW_ID, _fill_parts, _lowres_frames, _lowres_mask, _up_parts


@dataclass
class SplitOpts:
    seeds: str = "both"            # depth | colour | both
    dz_cut: float = 0.006          # m between 4-neighbours
    ang_cut: float = 35.0          # degrees between neighbouring normals
    erode: int = 1                 # px at 256x192 after removing edges
    seed_frac: float = 0.08        # a seed holds this share of the mask (and >= min_seed_px)
    min_seed_px: int = 12
    lab_min: float = 10.0          # parts closer than this in median Lab are one item
    min_area_frac: float = 0.0     # ignore masks below this share of the frame
    fisher_min: float = 0.0        # parts also merge unless the median-Lab distance is >= fisher_min x the mean within-part Lab spread (bimodality)
    solidity: float = 0.0          # a part whose area / convex-hull area is below this is textured speckle, not an item: the whole split is rejected
    max_parts: int = 4
    lowres: tuple = (256, 192)
    cache_dir: str | None = None
    log: list = field(default_factory=list)


def _edges(ok, z, nrm, o: SplitOpts):
    """True where a pixel is separated from a 4-neighbour inside the mask by a depth jump or normal crease."""
    bad = np.zeros(ok.shape, bool)
    cosc = np.cos(np.radians(o.ang_cut))
    for a, b in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))), ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        j = ok[a] & ok[b] & ((np.abs(z[a] - z[b]) > o.dz_cut) | ((nrm[a] * nrm[b]).sum(-1) < cosc))
        bad[a] |= j
        bad[b] |= j
    return bad


def _cc_seeds(cand, n, o: SplitOpts):
    from scipy import ndimage as ndi
    cc, k = ndi.label(cand)
    if k == 0:
        return []
    sz = np.bincount(cc.ravel())[1:]
    thr = max(o.min_seed_px, o.seed_frac * n)
    return [cc == (i + 1) for i in np.flatnonzero(sz >= thr)]


def _depth_seeds(ml, L, o):
    from scipy import ndimage as ndi
    ok = ml & (L["z"] > 0)
    cand = ok & ~ndi.binary_dilation(_edges(ok, L["z"], L["nrm"], o))
    if o.erode:
        cand = ndi.binary_erosion(cand, iterations=o.erode)
    return _cc_seeds(cand, int(ml.sum()), o)


def _colour_seeds(ml, L, o, k):
    import cv2
    from scipy import ndimage as ndi
    lab = cv2.GaussianBlur(L["lab"], (0, 0), 1.0)
    cv2.setRNGSeed(0)
    _, lbl, _ = cv2.kmeans(lab[ml].astype(np.float32), k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    part = np.zeros(ml.shape, np.int32)
    part[ml] = lbl.ravel() + 1
    out = []
    for c in range(1, k + 1):
        cc, n = ndi.label(ndi.binary_erosion(part == c, iterations=1) if o.erode else part == c)
        if n:
            big = np.argmax(np.bincount(cc.ravel())[1:]) + 1
            s = cc == big
            if s.sum() >= max(o.min_seed_px, o.seed_frac * ml.sum()):
                out.append(s)
    return out


def _grow(ml, seeds, L):
    """Marker watershed on the Lab image from `seeds` inside `ml` -> int part map (0 outside)."""
    import cv2
    mk = np.zeros(ml.shape, np.int32)
    for i, s in enumerate(seeds):
        mk[s] = i + 1
    mk[~ml & (mk == 0)] = len(seeds) + 1
    img = np.clip(L["lab"] * np.array([2.55, 1.0, 1.0]) + np.array([0, 128, 128]), 0, 255).astype(np.uint8)
    cv2.watershed(img, mk)
    part = np.where((mk >= 1) & (mk <= len(seeds)) & ml, mk, 0)
    return _fill_parts(part, ml)


def _merge_similar(part, L, lab_min, fisher_min=0.0):
    """Merge adjacent parts whose median Lab colours are within lab_min (loop to a fixed point); returns relabelled parts."""
    from scipy import ndimage as ndi
    while True:
        ids = [int(i) for i in np.unique(part) if i > 0]
        if len(ids) < 2:
            return part
        med = {i: np.median(L["lab"][part == i], axis=0) for i in ids}
        sd = {i: float(np.sqrt(L["lab"][part == i].var(0).sum() / 3)) for i in ids}
        best = None
        for a in ids:
            da = ndi.binary_dilation(part == a, iterations=1)
            for b in ids:
                if b > a and (da & (part == b)).any():
                    d = float(np.linalg.norm(med[a] - med[b]))
                    if (d < lab_min or d < fisher_min * 0.5 * (sd[a] + sd[b])) and (best is None or d < best[0]):
                        best = (d, a, b)
        if best is None:
            return part
        part[part == best[2]] = best[1]


def _solidity(m):
    from .segment import _hull_ratio
    return _hull_ratio(m)


def split_mask(ml, L, o: SplitOpts):
    """-> int part map (>= 2 parts) or None."""
    cands = []
    if o.seeds in ("depth", "both"):
        cands.append(_depth_seeds(ml, L, o))
    if o.seeds in ("colour", "both"):
        cands += [_colour_seeds(ml, L, o, k) for k in (2, 3)]
    best = None
    for seeds in cands:
        if len(seeds) < 2:
            continue
        part = _merge_similar(_grow(ml, seeds[:o.max_parts], L), L, o.lab_min, o.fisher_min)
        k = len({int(i) for i in np.unique(part) if i > 0})
        if k >= 2 and o.solidity and min(_solidity(part == i) for i in np.unique(part) if i > 0) < o.solidity:
            continue
        if k >= 2 and (best is None or k > best[0]):
            best = (k, part)
    return None if best is None else best[1]


def split_raw(scan_dir, raw: dict, name_px: dict, frame_scores: dict, o: SplitOpts, lr: dict | None = None):
    """Split every food mask (ids >= FIRST_RAW_ID) of the unlinked per-frame maps; returns (raw, name_px, frame_scores) copies (as segment.postprocess_raw)."""
    raw = {fi: m.copy() for fi, m in raw.items()}
    name_px = {g: dict(d) for g, d in name_px.items()}
    frame_scores = {fi: dict(d) for fi, d in frame_scores.items()}
    lr = lr if lr is not None else _lowres_frames(scan_dir, o.lowres, o.cache_dir)
    nxt = max([int(m.max()) for m in raw.values()] + [FIRST_RAW_ID]) + 1
    for fi in sorted(raw):
        L, m_ = lr.get(fi), raw[fi]
        if L is None:
            continue
        for g in [int(g) for g in np.unique(m_) if g >= FIRST_RAW_ID]:
            mk = m_ == g
            if mk.sum() < o.min_area_frac * m_.size:
                continue
            ml = _lowres_mask(mk, o.lowres)
            if ml.sum() < 40:
                continue
            part = split_mask(ml, L, o)
            if part is None:
                continue
            pieces = _up_parts(part, mk)
            if len(pieces) < 2:
                continue
            tot = sum(int(p.sum()) for p in pieces)
            for k, p in enumerate(pieces):
                if k:
                    m_[p] = nxt
                    frame_scores[fi][nxt] = frame_scores[fi].get(g, 0.0)
                    name_px[nxt] = {n: int(v * p.sum() / tot) for n, v in name_px.get(g, {}).items()}
                    nxt += 1
            o.log.append({"frame": fi, "id": g, "parts": len(pieces)})
    assert nxt < 65000
    return raw, name_px, frame_scores
