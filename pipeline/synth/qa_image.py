"""Image / structure half of the synthetic-scene QA gate: file layout, json sanity, mask/amodal consistency,
exposure, depth validity, missing textures, noise, JPEG size, plus contact sheets.

Every check has the signature  f(scene, assets=None, thresh=None) -> {check_name: res(...)}  (res / grade from
qa_common), reads ALL its numbers from IMAGE_THRESH at call time (override with `thresh`), never raises
(broken required data -> fail "could not evaluate: ..."; absent optional data -> "na").
Offending item ids go in `items`, offending frame indices in `frames` of a result.
Numpy / scipy / PIL only.
"""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .qa_common import CONTAINER_ID, DISTRACTOR_ID, TABLE_ID, STATUS_ORDER, SceneData, grade, res

D_W, D_H = 256, 192

IMAGE_THRESH: dict = {
    # ---- A: structure ----
    "expected_frames_default": 24,          # generator's n_views when neither frames.jsonl nor meta.savedFrames says
    "rot_err": {"warn": 1e-4, "fail": 1e-2},        # max |R^T R - I| and |det R - 1| of the camera pose (float32 round-trip ~1e-6)
    "pose_last_row_err": 1e-6,              # bottom row of a 4x4 transform must be [0,0,0,1]
    "focal_over_width": (0.35, 2.0),        # fx / imageWidth plausible range (phone wide ~0.7-0.8, ultrawide 0.4)
    "fx_fy_rel": 0.02,                      # |fx - fy| / fx: square pixels
    "principal_margin": 0.0,                # principal point must lie inside [margin, size - margin] px
    "intrinsics_scale_rel": 0.05,           # intrinsics scale vs the first frame's (fx / W) must agree within 5 %
    "depth_aspect_rel": 0.01,               # |depthW/depthH - W/H| / (W/H)
    "ids_max": 250,                         # item ids are 1..250 (252..254 reserved for table / clutter / container)
    # ---- D: masks ----
    "min_px_frac": 100 / (960 * 720),       # an item counts as visible in a frame at >= 1.45e-4 of the image area (generator rule: 100 px at 960x720)
    "visible_frames": {"warn": 6, "fail": 3},     # min over items of #frames visible; generator drops items < 3
    "footprint_median_frac": 3.0e-4,        # warn when an item's median (visible-frame) area is below 3e-4 of image (~2x the min footprint)
    "amodal_dilate_px": 2,                  # tolerance (full-res px) when testing visible subset of amodal (antialias / raster)
    "amodal_outside_frac": {"warn": 0.01, "fail": 0.05},    # pooled fraction of an item's visible pixels outside its amodal mask
    "amodal_min_vis_px": 200,               # items with fewer pooled visible px (full res) are not judged by D3
    "amodal_area_slack": 0.98,              # amodal area must be >= this * visible area (per frame)
    "amodal_area_bad_frames": 0,            # more than this many frames with amodal < slack*visible -> warn
    "mask_seg_mismatch_frac": {"warn": 0.0, "fail": 1e-5},  # masks must equal seg_ids with 253/254 zeroed: exact
    "seg_extra_ids_allowed": (TABLE_ID,),   # ids besides 0, items, 253, 254 allowed in seg_ids
    # ---- F: pixels ----
    "dark_mean": 12.0,                      # frame mean luminance below this (of 255) = black frame
    "dark_frac": {"px_below": 4, "frac": 0.5},      # ... or > 50 % of pixels below 4 levels
    "bright_mean": 240.0,                   # frame mean above this = blown out
    "bright_frac": {"px_above": 250, "frac": 0.4},  # ... or > 40 % of pixels above 250
    "clipped_level_frac": 0.25,             # a frame "clips" when > 25 % of its pixels are < 4 or > 250
    "clipped_frames_frac": {"warn": 0.15, "fail": 1.1},   # warn when > 15 % of frames clip (fail only via black / blown frames)
    "depth_valid_frac": {"warn": 0.7, "fail": 0.3},        # min over frames of share of finite & > 0 depth px (lower worse; real scenes see ~0.99)
    "smooth_valid_frac": {"warn": 0.7, "fail": 0.3},       # same for smooth_depth
    "depth_range_m": (0.1, 3.0),            # plausible scan distances (table-top capture 0.3-1 m)
    "depth_out_of_range_frac": {"warn": 0.15, "fail": 0.5},   # share of valid px outside depth_range_m (real scenes: up to 7 %, camera sees past the table to the horizon)
    "depth_clean_med_err_m": {"warn": 0.01, "fail": 0.03},    # max over frames of median |depth - depth_clean| (noise model: sigma ~1-3 mm + bias)
    "depth_clean_gt5cm_frac": {"warn": 0.15, "fail": 0.4},    # max over frames of fraction of px with |err| > 5 cm (real max 5 %: edge smear / dropout fill)
    "depth_clean_err_m": 0.05,              # the 5 cm of the line above
    "depth_clean_overlap_frac": {"warn": 0.6, "fail": 0.2},   # min over frames share of px valid in both (lower worse)
    "magenta_rgb": {"rb_min": 150, "g_over_rb": 0.3, "rb_diff": 0.3},   # magenta px: r,b >= 150, g <= 0.3*min(r,b), |r-b| <= 0.3*max(r,b)
    "magenta_item_frac": 0.05,              # a frame is magenta for an item when > 5 % of the mask is magenta
    "magenta_item_frames": {"warn": 1, "fail": 3},   # number of such frames (fail needs several, per spec)
    "magenta_image_frac": {"warn": 0.02, "fail": 0.10},   # share of the whole image that is magenta (worst frame)
    "magenta_min_mask_frac": 4.0e-4,        # masks smaller than this fraction of the image are not judged
    "tex_min_item_frac": 0.003,             # items below 0.3 % of the image area in every frame are not textured-tested
    "tex_blur_px": 4.0,                     # sigma (px of the 1/4-scale image) of the low-frequency shading removed
    "tex_erode_px": 2,                      # px eroded off the mask (edges / background mixing)
    "tex_std_levels": {"warn": 2.0, "fail": 0.5},    # band-passed colour std inside an item; lower worse (flat fill ~0, real items 7.9-36)
    "tex_top_frames": 3,                    # median over the item's N largest frames
    "noise_central_crop": 0.5,              # central share (per side) of the frame used
    "noise_frames": 6,                      # frames measured at full resolution
    "noise_sigma_levels": {"warn": 4.0, "fail": 10.0},  # Immerkaer sigma (levels), real scenes 0.4-0.5; phone model max noise_sigma ~8 before its own denoise
    "firefly_levels": 70,                   # isolated bright px above 3x3 median by this many levels
    "firefly_frac": {"warn": 2.0e-5, "fail": 2.0e-4},  # share of crop pixels that are fireflies
    "jpeg_median_ratio": (0.3, 3.0),        # per-frame size vs scene median (warn outside)
    "jpeg_min_bytes_per_px": 0.01,          # 15 kB at 1920x1440 = 0.0054 B/px: below this the image is nearly empty (fail)
    "jpeg_bytes_per_px": (0.02, 0.5),       # scene-median file size range, B/px (warn outside; check on real data)
    "thumb_default": (320, 240),
}


# ---------------------------------------------------------------------------------------------------------
# plumbing
# ---------------------------------------------------------------------------------------------------------
def T(thresh: dict | None, key: str):
    return (thresh or {}).get(key, IMAGE_THRESH[key])


def _g(v, t, **kw):
    """grade with a {"warn","fail"} threshold dict; lower-is-worse when fail < warn."""
    w, f = t["warn"], t["fail"]
    return grade(v, w, f, higher_is_worse=f >= w, **kw)


def check(*names):
    """Wrap a check so that nothing escapes: any exception -> fail "could not evaluate"."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapped(scene, assets=None, thresh=None):
            try:
                return fn(scene, assets, thresh)
            except Exception as e:      # noqa: BLE001
                return {n: res("fail", None, None, f"could not evaluate: {type(e).__name__}: {e}") for n in names}
        wrapped.check_names = names
        return wrapped
    return deco


def _n_frames(scene: SceneData, thresh=None) -> int:
    fr = scene.frames
    if fr:
        return len(fr)
    m = scene.meta or {}
    if m.get("savedFrames"):
        return int(m["savedFrames"])
    return int(T(thresh, "expected_frames_default"))


def _img_size(scene: SceneData) -> tuple[int, int]:
    fr = scene.frames
    if fr and "imageWidth" in fr[0]:
        return int(fr[0]["imageWidth"]), int(fr[0]["imageHeight"])
    for p in scene.files("rgb", "jpg")[:1]:
        with Image.open(p) as im:
            return im.size
    raise RuntimeError("image size unknown")


def _stem(i: int) -> str:
    return f"{i:06d}"


def _fail(names, msg):
    return {n: res("fail", None, None, f"could not evaluate: {msg}") for n in names}


def load_rgb(path: Path, div: int = 1) -> np.ndarray:
    with Image.open(path) as im:
        if div > 1:
            im.draft("RGB", (im.width // div, im.height // div))
        return np.asarray(im.convert("RGB"))


def _gray_small(scene: SceneData) -> list:
    """Luminance of every frame at ~1/8 scale (None where unreadable), cached."""
    def go():
        out = []
        for i in range(_n_frames(scene)):
            try:
                with Image.open(scene.dir / "rgb" / f"{_stem(i)}.jpg") as im:
                    im.draft("L", (im.width // 8, im.height // 8))
                    out.append(np.asarray(im.convert("L")))
            except Exception:       # noqa: BLE001
                out.append(None)
        return out
    return scene._memo("gray8", go)


def _rgb4(scene: SceneData, i: int):
    """RGB of frame i at ~1/4 scale, cached (None if unreadable)."""
    c = scene._cache.setdefault("rgb4", {})
    if i not in c:
        try:
            c[i] = load_rgb(scene.dir / "rgb" / f"{_stem(i)}.jpg", 4)
        except Exception:       # noqa: BLE001
            c[i] = None
    return c[i]


def _read_png(p: Path):
    with Image.open(p) as im:
        return np.asarray(im)


def mask_info(scene: SceneData) -> dict:
    """One pass over gt/masks and gt/seg_ids (cached): per-frame label counts at full resolution, the number of
    pixels where masks != seg-with-253/254-zeroed, and the masks subsampled by 2 (for later checks)."""
    def go():
        n = _n_frames(scene)
        cnt = np.zeros((n, 256), np.int64)
        scnt = np.zeros((n, 256), np.int64)
        mism = np.zeros(n, np.int64)
        m2: list = [None] * n
        npx = 0
        have_m = [False] * n
        have_s = [False] * n
        for i in range(n):
            m = s = None
            try:
                m = _read_png(scene.dir / "gt" / "masks" / f"{_stem(i)}.png")
                cnt[i] = np.bincount(m.ravel(), minlength=256)[:256]
                m2[i] = m[::2, ::2].copy()
                have_m[i] = True
                npx = m.size
            except Exception:       # noqa: BLE001
                pass
            try:
                s = _read_png(scene.dir / "gt" / "seg_ids" / f"{_stem(i)}.png")
                scnt[i] = np.bincount(s.ravel(), minlength=256)[:256]
                have_s[i] = True
            except Exception:       # noqa: BLE001
                pass
            if m is not None and s is not None and m.shape == s.shape:
                food = np.where((s == CONTAINER_ID) | (s == DISTRACTOR_ID), 0, s)
                mism[i] = int((food != m).sum())
        return {"n": n, "cnt": cnt, "scnt": scnt, "mism": mism, "m2": m2, "px": npx,
                "have_m": have_m, "have_s": have_s}
    r = scene._memo("mask_info", go)
    if r is None:
        raise RuntimeError(scene.err("mask_info") or "mask_info failed")
    return r


def _item_ids(scene: SceneData) -> list[int]:
    return [int(it["id"]) for it in scene.items if isinstance(it.get("id"), (int, np.integer))]


def _mask_at(m2: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    """Stride-2 mask resampled (nearest) to `shape` (H, W)."""
    if m2.shape == shape:
        return m2
    ys = (np.arange(shape[0]) * m2.shape[0] // shape[0])
    xs = (np.arange(shape[1]) * m2.shape[1] // shape[1])
    return m2[np.ix_(ys, xs)]


# ---------------------------------------------------------------------------------------------------------
# A: structure
# ---------------------------------------------------------------------------------------------------------
@check("A1_files")
def a1_files(scene, assets=None, thresh=None):
    n = _n_frames(scene, thresh)
    specs = [("rgb", "jpg"), ("depth", "f32"), ("conf", "u8"), ("smooth_depth", "f32"),
             ("gt/masks", "png"), ("gt/seg_ids", "png")]
    problems, missing_all, extra_all = [], [], []
    for sub, ext in specs:
        have = {p.stem for p in scene.files(sub, ext)}
        want = {_stem(i) for i in range(n)}
        miss, extra = sorted(want - have), sorted(have - want)
        if miss:
            missing_all += [f"{sub}/{s}.{ext}" for s in miss]
        if extra:
            extra_all += [f"{sub}/{s}.{ext}" for s in extra]
    sizes = {"depth": D_W * D_H * 4, "smooth_depth": D_W * D_H * 4}
    bad_size = []
    for sub, ext in (("depth", "f32"), ("smooth_depth", "f32"), ("conf", "u8")):
        want_b = sizes.get(sub, D_W * D_H)
        for p in scene.files(sub, ext):
            if p.stat().st_size != want_b:
                bad_size.append(f"{sub}/{p.name}={p.stat().st_size}B")
    for f in ("gt.json", "meta.json", "frames.jsonl"):
        if not (scene.dir / f).is_file():
            missing_all.append(f)
    problems = missing_all + [f"extra {e}" for e in extra_all] + [f"bad size {b}" for b in bad_size]
    if problems:
        return {"A1_files": res("fail", len(problems), 0, f"{len(problems)} problems: " + "; ".join(problems[:6])
                                 + (" ..." if len(problems) > 6 else ""), missing=missing_all[:50],
                                 extra=extra_all[:50], bad_size=bad_size[:50])}
    return {"A1_files": res("pass", 0, 0, f"{n} frames x 6 file kinds complete")}


@check("A2_frames_jsonl")
def a2_frames_jsonl(scene, assets=None, thresh=None):
    fr = scene.frames
    if not fr:
        return {"A2_frames_jsonl": res("fail", None, None, f"frames.jsonl unreadable or empty: {scene.err('frames')}")}
    probs, bad_frames = [], set()
    worst = 0.0
    sizes = set()
    last_t = -math.inf
    rot_t = T(thresh, "rot_err")
    lo, hi = T(thresh, "focal_over_width")
    for k, r in enumerate(fr):
        try:
            if r.get("index", k) != k:
                probs.append(f"frame {k}: index {r.get('index')}")
                bad_frames.add(k)
            M = np.array(r["transform"], float)
            if M.shape != (4, 4) or not np.isfinite(M).all():
                probs.append(f"frame {k}: transform not finite 4x4")
                bad_frames.add(k)
                continue
            R = M[:3, :3]
            e = max(np.abs(R.T @ R - np.eye(3)).max(), abs(np.linalg.det(R) - 1.0))
            worst = max(worst, float(e))
            if e > rot_t["fail"]:
                probs.append(f"frame {k}: rotation error {e:.2g}")
                bad_frames.add(k)
            if np.abs(M[3] - [0, 0, 0, 1]).max() > T(thresh, "pose_last_row_err"):
                probs.append(f"frame {k}: bad last row")
                bad_frames.add(k)
            K = np.array(r["intrinsics"], float)
            w, h = float(r["imageWidth"]), float(r["imageHeight"])
            sizes.add((w, h))
            if K.shape != (3, 3) or not np.isfinite(K).all() or K[0, 0] <= 0 or K[1, 1] <= 0:
                probs.append(f"frame {k}: bad intrinsics")
                bad_frames.add(k)
            elif not (0 <= K[0, 2] <= w and 0 <= K[1, 2] <= h):
                probs.append(f"frame {k}: principal point outside image")
                bad_frames.add(k)
            elif not (lo <= K[0, 0] / w <= hi):
                probs.append(f"frame {k}: fx/W={K[0, 0] / w:.2f} implausible")
                bad_frames.add(k)
            ts = r.get("timestamp")
            if ts is not None:
                if not np.isfinite(ts) or ts < last_t:
                    probs.append(f"frame {k}: timestamp not monotone")
                    bad_frames.add(k)
                last_t = float(ts)
        except Exception as e:      # noqa: BLE001
            probs.append(f"frame {k}: {type(e).__name__}: {e}")
            bad_frames.add(k)
    if len(sizes) > 1:
        probs.append(f"inconsistent image sizes {sorted(sizes)}")
    n_exp = (scene.meta or {}).get("savedFrames")
    if n_exp is not None and int(n_exp) != len(fr):
        probs.append(f"frames.jsonl has {len(fr)} records, meta savedFrames {n_exp}")
    if probs:
        return {"A2_frames_jsonl": res("fail", worst, rot_t, f"{len(probs)} problems: " + "; ".join(probs[:5]),
                                       frames=sorted(bad_frames))}
    st = _g(worst, rot_t, msg=f"{len(fr)} poses, max rotation error {worst:.2g}")
    return {"A2_frames_jsonl": st}


@check("A3_gt_json")
def a3_gt_json(scene, assets=None, thresh=None):
    gt = scene.gt
    if not isinstance(gt, dict):
        return {"A3_gt_json": res("fail", None, None, f"gt.json unreadable: {scene.err('gt')}")}
    items = scene.items
    if not items:
        return {"A3_gt_json": res("fail", 0, 1, "no items")}
    fails, warns, bad_items = [], [], set()
    seen = set()
    idmax = T(thresh, "ids_max")
    for k, it in enumerate(items):
        i = it.get("id")
        ok_id = isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= idmax
        if not ok_id:
            fails.append(f"item #{k}: bad id {i!r}")
        elif i in seen:
            fails.append(f"duplicate id {i}")
            bad_items.add(i)
        else:
            seen.add(i)
        for key in ("volume_ml", "mass_g"):
            v = it.get(key)
            if v is None:
                if key == "mass_g":
                    warns.append(f"item {i}: mass_g None")
                else:
                    fails.append(f"item {i}: volume_ml missing")
                    bad_items.add(i)
                continue
            if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                fails.append(f"item {i}: {key}={v!r}")
                bad_items.add(i)
        if not it.get("name") or not it.get("category"):
            fails.append(f"item {i}: name/category missing")
            bad_items.add(i)
    c = gt.get("container")
    if not isinstance(c, dict) or not c.get("kind"):
        fails.append("container.kind missing")
    try:
        W = np.array(gt["world_to_arkit"], float)
        if W.shape != (4, 4) or not np.isfinite(W).all() or abs(np.linalg.det(W)) < 1e-9:
            fails.append("world_to_arkit not an invertible 4x4")
    except Exception:       # noqa: BLE001
        fails.append("world_to_arkit missing")
    if not gt.get("table_plane_arkit"):
        fails.append("table_plane_arkit missing")
    bi = sorted(x for x in bad_items if isinstance(x, int))
    if fails:
        return {"A3_gt_json": res("fail", len(fails), 0, "; ".join(fails[:5]), items=bi)}
    if warns:
        return {"A3_gt_json": res("warn", len(warns), 0, "; ".join(warns[:5]))}
    return {"A3_gt_json": res("pass", len(items), 0, f"{len(items)} items valid")}


@check("A4_image_sizes")
def a4_image_sizes(scene, assets=None, thresh=None):
    fr = scene.frames
    if not fr:
        return {"A4_image_sizes": res("fail", None, None, "frames.jsonl unreadable")}
    probs, bad = [], set()
    for k, r in enumerate(fr):
        w, h = int(r["imageWidth"]), int(r["imageHeight"])
        for sub, ext in (("rgb", "jpg"), ("gt/masks", "png"), ("gt/seg_ids", "png")):
            p = scene.dir / sub / f"{_stem(k)}.{ext}"
            if not p.is_file():
                continue        # A1 reports missing files
            try:
                with Image.open(p) as im:
                    if im.size != (w, h):
                        probs.append(f"{sub}/{_stem(k)} is {im.size[0]}x{im.size[1]}, frames.jsonl {w}x{h}")
                        bad.add(k)
            except Exception as e:      # noqa: BLE001
                probs.append(f"{sub}/{_stem(k)} unreadable: {type(e).__name__}")
                bad.add(k)
        K = np.array(r["intrinsics"], float)
        if abs(K[0, 0] - K[1, 1]) / K[0, 0] > T(thresh, "fx_fy_rel"):
            probs.append(f"frame {k}: fx {K[0, 0]:.0f} != fy {K[1, 1]:.0f}")
            bad.add(k)
        k0 = np.array(fr[0]["intrinsics"], float)
        s0, s1 = k0[0, 0] / fr[0]["imageWidth"], K[0, 0] / w
        if abs(s1 - s0) / s0 > T(thresh, "intrinsics_scale_rel"):
            probs.append(f"frame {k}: fx/W {s1:.3f} vs frame 0 {s0:.3f}")
            bad.add(k)
        dw, dh = r.get("depthWidth", D_W), r.get("depthHeight", D_H)
        if abs((dw / dh) / (w / h) - 1) > T(thresh, "depth_aspect_rel"):
            probs.append(f"frame {k}: depth aspect {dw}x{dh} vs image {w}x{h}")
            bad.add(k)
    if probs:
        return {"A4_image_sizes": res("fail", len(probs), 0, f"{len(probs)} problems: " + "; ".join(probs[:4]),
                                      frames=sorted(bad))}
    return {"A4_image_sizes": res("pass", 0, 0, "image / mask / intrinsics / depth sizes consistent")}


# ---------------------------------------------------------------------------------------------------------
# D: masks
# ---------------------------------------------------------------------------------------------------------
def _amodal_pixels(path: Path):
    z = np.load(path)
    ids, packed = z["ids"], z["masks"]
    width = int(z["width"]) if "width" in z.files else packed.shape[2] * 8
    return ids, packed, width


@check("D3_visible_in_amodal")
def d3_visible_in_amodal(scene, assets=None, thresh=None):
    files = scene.files("gt/amodal", "npz")
    if not files:
        return {"D3_visible_in_amodal": res("na", None, None, "no gt/amodal files")}
    mi = mask_info(scene)
    tol = int(T(thresh, "amodal_dilate_px"))
    it_r = max(1, int(round(tol / 2)))        # we work at stride 2
    out_px: dict[int, int] = {}
    vis_px: dict[int, int] = {}
    frames_bad: dict[int, set] = {}
    area_bad = []
    slack = T(thresh, "amodal_area_slack")
    for p in files:
        try:
            i = int(p.stem)
        except ValueError:
            continue
        if i >= mi["n"] or mi["m2"][i] is None:
            continue
        ids, packed, width = _amodal_pixels(p)
        m2 = mi["m2"][i]
        for k, iid in enumerate(ids):
            iid = int(iid)
            am = np.unpackbits(packed[k], -1)[..., :width][::2, ::2].astype(bool)
            if am.shape != m2.shape:
                continue
            vis = m2 == iid
            nv = int(vis.sum())
            if nv == 0:
                continue
            dil = ndimage.binary_dilation(am, iterations=it_r) if am.any() else am
            o = int((vis & ~dil).sum())
            out_px[iid] = out_px.get(iid, 0) + o
            vis_px[iid] = vis_px.get(iid, 0) + nv
            if o / nv > T(thresh, "amodal_outside_frac")["warn"]:
                frames_bad.setdefault(iid, set()).add(i)
            if am.sum() < slack * nv:
                area_bad.append((i, iid))
    if not vis_px:
        return {"D3_visible_in_amodal": res("na", None, None, "no item visible in any amodal frame")}
    full = 4          # stride-2 pixels -> full-res pixels
    minpx = T(thresh, "amodal_min_vis_px")
    fr = {i: out_px[i] / vis_px[i] for i in vis_px if vis_px[i] * full >= minpx}
    if not fr:
        return {"D3_visible_in_amodal": res("na", None, None, "visible areas too small to judge")}
    worst_id = max(fr, key=fr.get)
    th = T(thresh, "amodal_outside_frac")
    r = _g(fr[worst_id], th, msg=f"worst item {worst_id}: {100 * fr[worst_id]:.2f}% of visible px outside amodal")
    bad_items = sorted(i for i, v in fr.items() if v > th["warn"])
    if bad_items:
        r["items"] = bad_items
        r["frames"] = sorted(set().union(*(frames_bad.get(i, set()) for i in bad_items)))
    if area_bad and len({a for a in area_bad}) > T(thresh, "amodal_area_bad_frames"):
        if STATUS_ORDER[r["status"]] < 1:
            r["status"] = "warn"
        r["msg"] += f"; amodal area < visible in {len(area_bad)} (frame,item) pairs"
        r.setdefault("items", sorted({b for _, b in area_bad}))
        r.setdefault("frames", sorted({a for a, _ in area_bad}))
    return {"D3_visible_in_amodal": r}


@check("D4_masks_vs_seg")
def d4_masks_vs_seg(scene, assets=None, thresh=None):
    mi = mask_info(scene)
    if not any(mi["have_m"]) or not any(mi["have_s"]):
        return {"D4_masks_vs_seg": res("fail", None, None, "could not evaluate: gt/masks or gt/seg_ids missing")}
    ids = set(_item_ids(scene))
    ok_seg = ids | {0, CONTAINER_ID, DISTRACTOR_ID} | set(T(thresh, "seg_extra_ids_allowed"))
    ok_mask = ids | {0}
    seg_present = {int(v) for v in np.nonzero(mi["scnt"].sum(0))[0]}
    mask_present = {int(v) for v in np.nonzero(mi["cnt"].sum(0))[0]}
    extra_seg, extra_mask = sorted(seg_present - ok_seg), sorted(mask_present - ok_mask)
    frac = float(mi["mism"].sum()) / max(1, mi["px"] * max(1, sum(mi["have_m"])))
    th = T(thresh, "mask_seg_mismatch_frac")
    r = _g(frac, th, msg=f"masks != seg(253/254 zeroed) on {100 * frac:.4f}% of pixels")
    bad_frames = [int(i) for i in np.nonzero(mi["mism"])[0]]
    if bad_frames:
        r["frames"] = bad_frames
    if extra_seg or extra_mask:
        r["status"] = "fail"
        r["msg"] += f"; unknown ids seg {extra_seg} mask {extra_mask}"
        r["items"] = sorted(set(extra_seg + extra_mask))
    if not all(mi["have_m"]) or not all(mi["have_s"]):
        r["msg"] += "; some mask/seg files missing (see A1)"
    return {"D4_masks_vs_seg": r}


def _visibility(scene: SceneData, thresh=None):
    mi = mask_info(scene)
    if not any(mi["have_m"]):
        raise RuntimeError("gt/masks missing")
    area = mi["px"]
    min_px = T(thresh, "min_px_frac") * area
    return mi, min_px


@check("D5_item_visibility")
def d5_item_visibility(scene, assets=None, thresh=None):
    ids = _item_ids(scene)
    if not ids:
        return {"D5_item_visibility": res("fail", None, None, "could not evaluate: no items in gt.json")}
    mi, min_px = _visibility(scene, thresh)
    nvis = {i: int((mi["cnt"][:, i] >= min_px).sum()) for i in ids}
    th = T(thresh, "visible_frames")
    worst = min(nvis.values())
    r = _g(worst, th, msg=f"min visible frames per item {worst} (>= {min_px:.0f} px each); per item {nvis}")
    gtv = {int(it["id"]): it.get("frames_visible") for it in scene.items if "id" in it}
    r["per_item"] = nvis
    r["gt_frames_visible"] = gtv
    bad = sorted(i for i, v in nvis.items() if v < th["warn"])
    if bad:
        r["items"] = bad
        r["frames"] = []
    return {"D5_item_visibility": r}


@check("D6_item_footprint")
def d6_item_footprint(scene, assets=None, thresh=None):
    ids = _item_ids(scene)
    if not ids:
        return {"D6_item_footprint": res("fail", None, None, "could not evaluate: no items in gt.json")}
    mi, min_px = _visibility(scene, thresh)
    stats, fail_ids, warn_ids = {}, [], []
    for i in ids:
        a = mi["cnt"][:, i]
        vis = a[a >= min_px]
        mx = int(a.max())
        med = float(np.median(vis)) if vis.size else 0.0
        stats[i] = {"max_px": mx, "median_px": med}
        if mx < min_px:
            fail_ids.append(i)
        elif med < T(thresh, "footprint_median_frac") * mi["px"]:
            warn_ids.append(i)
    mn = min(s["max_px"] for s in stats.values())
    if fail_ids:
        r = res("fail", mn, min_px, f"items {fail_ids} never reach {min_px:.0f} px", items=fail_ids)
    elif warn_ids:
        r = res("warn", mn, min_px, f"items {warn_ids} have a tiny median footprint", items=warn_ids)
    else:
        r = res("pass", mn, min_px, f"smallest max footprint {mn} px")
    r["per_item"] = stats
    return {"D6_item_footprint": r}


# ---------------------------------------------------------------------------------------------------------
# F: pixels
# ---------------------------------------------------------------------------------------------------------
@check("F1_exposure")
def f1_exposure(scene, assets=None, thresh=None):
    g = _gray_small(scene)
    if not any(x is not None for x in g):
        return {"F1_exposure": res("fail", None, None, "could not evaluate: no readable rgb frames")}
    dm, df, bm, bf = T(thresh, "dark_mean"), T(thresh, "dark_frac"), T(thresh, "bright_mean"), T(thresh, "bright_frac")
    cl = T(thresh, "clipped_level_frac")
    black, blown, unread, clipped = [], [], [], []
    means = []
    for i, a in enumerate(g):
        if a is None:
            unread.append(i)
            continue
        mean = float(a.mean())
        means.append(mean)
        lo, hi = float((a < df["px_below"]).mean()), float((a > bf["px_above"]).mean())
        if mean < dm or lo > df["frac"]:
            black.append(i)
        elif mean > bm or hi > bf["frac"]:
            blown.append(i)
        elif lo + hi > cl:
            clipped.append(i)
    n = len(g)
    bad = sorted(black + blown + unread)
    if bad:
        return {"F1_exposure": res("fail", len(bad), 0, f"black frames {black}, blown-out {blown}, unreadable {unread}",
                                   frames=bad)}
    frac = len(clipped) / n
    r = _g(frac, T(thresh, "clipped_frames_frac"),
           msg=f"{len(clipped)}/{n} frames with > {100 * cl:.0f}% clipped px; mean luminance {min(means):.0f}-{max(means):.0f}")
    if clipped:
        r["frames"] = clipped
    return {"F1_exposure": r}


def _read_depth(p: Path):
    a = np.fromfile(p, "<f4")
    if a.size != D_W * D_H:
        raise ValueError(f"{p.name}: {a.size} floats")
    return a.reshape(D_H, D_W)


@check("F2_depth_valid")
def f2_depth_valid(scene, assets=None, thresh=None):
    n = _n_frames(scene, thresh)
    rng_m = T(thresh, "depth_range_m")
    out = {}
    probs, bad_frames = [], set()
    vmin = {"depth": 1.0, "smooth_depth": 1.0}
    oor_max = 0.0
    seen = 0
    for sub in ("depth", "smooth_depth"):
        for i in range(n):
            p = scene.dir / sub / f"{_stem(i)}.f32"
            if not p.is_file():
                continue          # A1 reports missing files
            seen += 1
            d = _read_depth(p)
            if not np.isfinite(d).all():
                probs.append(f"{sub}/{_stem(i)} has NaN/inf")
                bad_frames.add(i)
            valid = np.isfinite(d) & (d > 0)
            if not valid.any():
                probs.append(f"{sub}/{_stem(i)} all zero / invalid")
                bad_frames.add(i)
                vmin[sub] = 0.0
                continue
            vmin[sub] = min(vmin[sub], float(valid.mean()))
            v = d[valid]
            oor_max = max(oor_max, float(((v < rng_m[0]) | (v > rng_m[1])).mean()))
    if seen == 0:
        return {"F2_depth_valid": res("fail", None, None, "could not evaluate: no depth files")}
    if probs:
        return {"F2_depth_valid": res("fail", len(probs), 0, "; ".join(probs[:4]), frames=sorted(bad_frames))}
    r1 = _g(vmin["depth"], T(thresh, "depth_valid_frac"), msg="")
    r2 = _g(vmin["smooth_depth"], T(thresh, "smooth_valid_frac"), msg="")
    r3 = _g(oor_max, T(thresh, "depth_out_of_range_frac"), msg="")
    worst = max((r1, r2, r3), key=lambda r: STATUS_ORDER[r["status"]])
    msg = (f"min valid frac depth {vmin['depth']:.3f} / smooth {vmin['smooth_depth']:.3f}; "
           f"max share outside {rng_m[0]}-{rng_m[1]} m {oor_max:.3f}")
    r = res(worst["status"], worst["value"], worst["threshold"], msg)
    return {"F2_depth_valid": r}


@check("F3_depth_vs_clean")
def f3_depth_vs_clean(scene, assets=None, thresh=None):
    if not scene.files("gt/depth_clean", "f32"):
        return {"F3_depth_vs_clean": res("na", None, None, "no gt/depth_clean")}
    n = _n_frames(scene, thresh)
    e5 = T(thresh, "depth_clean_err_m")
    med_max, frac_max, ov_min = 0.0, 0.0, 1.0
    worst_f = {}
    for i in range(n):
        pa, pb = scene.dir / "depth" / f"{_stem(i)}.f32", scene.dir / "gt" / "depth_clean" / f"{_stem(i)}.f32"
        if not (pa.is_file() and pb.is_file()):
            continue
        a, b = _read_depth(pa), _read_depth(pb)
        va, vb = np.isfinite(a) & (a > 0), np.isfinite(b) & (b > 0)
        both = va & vb
        ov = float(both.sum() / max(1, vb.sum()))
        ov_min = min(ov_min, ov)
        if not both.any():
            worst_f[i] = 1.0
            continue
        err = np.abs(a[both] - b[both])
        med, fr = float(np.median(err)), float((err > e5).mean())
        med_max, frac_max = max(med_max, med), max(frac_max, fr)
        worst_f[i] = med
    if not worst_f:
        return {"F3_depth_vs_clean": res("fail", None, None, "could not evaluate: no frame pairs")}
    t_med, t_fr, t_ov = (T(thresh, k) for k in ("depth_clean_med_err_m", "depth_clean_gt5cm_frac", "depth_clean_overlap_frac"))
    rs = [_g(med_max, t_med), _g(frac_max, t_fr), _g(ov_min, t_ov)]
    worst = max(rs, key=lambda r: STATUS_ORDER[r["status"]])
    bad_frames = sorted(i for i, v in worst_f.items() if v > t_med["warn"])
    msg = (f"max-over-frames median |err| {1000 * med_max:.1f} mm, share > {1000 * e5:.0f} mm {frac_max:.3f}, "
           f"min overlap {ov_min:.3f}")
    r = res(worst["status"], worst["value"], worst["threshold"], msg)
    if bad_frames and r["status"] != "pass":
        r["frames"] = bad_frames
    r["median_err_m"], r["gt5cm_frac"], r["overlap_min"] = med_max, frac_max, ov_min
    return {"F3_depth_vs_clean": r}


def _magenta(a: np.ndarray, t: dict) -> np.ndarray:
    r_, g_, b_ = (a[..., k].astype(np.int16) for k in range(3))
    lo, hi = np.minimum(r_, b_), np.maximum(r_, b_)
    return (lo >= t["rb_min"]) & (g_ <= t["g_over_rb"] * lo) & ((hi - lo) <= t["rb_diff"] * hi)


@check("F4_magenta")
def f4_magenta(scene, assets=None, thresh=None):
    mi = mask_info(scene)
    ids = _item_ids(scene)
    n = mi["n"]
    mt = T(thresh, "magenta_rgb")
    item_frames: dict[int, list] = {i: [] for i in ids}
    img_worst, img_frames = 0.0, []
    read = 0
    for f in range(n):
        a = _rgb4(scene, f)
        if a is None:
            continue
        read += 1
        mg = _magenta(a, mt)
        fr_img = float(mg.mean())
        img_worst = max(img_worst, fr_img)
        if fr_img > T(thresh, "magenta_image_frac")["warn"]:
            img_frames.append(f)
        m2 = mi["m2"][f]
        if m2 is None:
            continue
        m = _mask_at(m2, mg.shape)
        for i in ids:
            sel = m == i
            na_ = int(sel.sum())
            if na_ >= T(thresh, "magenta_min_mask_frac") * m.size and (mg & sel).sum() / na_ > T(thresh, "magenta_item_frac"):
                item_frames[i].append(f)
    if read == 0:
        return {"F4_magenta": res("fail", None, None, "could not evaluate: no readable rgb frames")}
    th = T(thresh, "magenta_item_frames")
    worst_i = max(ids, key=lambda i: len(item_frames[i])) if ids else None
    nmax = len(item_frames[worst_i]) if ids else 0
    r_item = grade(nmax, th["warn"] - 1, th["fail"] - 1)
    r_img = _g(img_worst, T(thresh, "magenta_image_frac"))
    bad_items = sorted(i for i in ids if len(item_frames[i]) >= th["warn"])
    worst = max((r_item, r_img), key=lambda r: STATUS_ORDER[r["status"]])
    msg = f"item {worst_i} magenta in {nmax} frames; worst whole-image magenta {100 * img_worst:.2f}%"
    r = res(worst["status"], worst["value"], worst["threshold"], msg)
    if r["status"] in ("warn", "fail"):
        r["items"] = bad_items
        r["frames"] = sorted(set(img_frames).union(*(item_frames[i] for i in bad_items)) if bad_items else img_frames)
    return {"F4_magenta": r}


def _nblur(x: np.ndarray, m: np.ndarray, s: float) -> np.ndarray:
    num = ndimage.gaussian_filter(x * m, s)
    den = ndimage.gaussian_filter(m.astype(np.float32), s)
    return num / np.maximum(den, 1e-3)


@check("F5_item_texture")
def f5_item_texture(scene, assets=None, thresh=None):
    mi = mask_info(scene)
    ids = _item_ids(scene)
    n = mi["n"]
    sig, er, topn = T(thresh, "tex_blur_px"), int(T(thresh, "tex_erode_px")), int(T(thresh, "tex_top_frames"))
    minf = T(thresh, "tex_min_item_frac")
    stds: dict[int, float] = {}
    for i in ids:
        order = np.argsort(-mi["cnt"][:, i])[:topn]
        vals = []
        for f in order:
            if mi["cnt"][f, i] < minf * mi["px"] or mi["m2"][f] is None:
                continue
            a = _rgb4(scene, int(f))
            if a is None:
                continue
            m = _mask_at(mi["m2"][f], a.shape[:2]) == i
            m = ndimage.binary_erosion(m, iterations=er) if er else m
            if m.sum() < 100:
                continue
            ys, xs = np.nonzero(m)
            pad = int(4 * sig) + 1
            y0, y1 = max(0, ys.min() - pad), min(m.shape[0], ys.max() + pad + 1)
            x0, x1 = max(0, xs.min() - pad), min(m.shape[1], xs.max() + pad + 1)
            mc = m[y0:y1, x0:x1].astype(np.float32)
            c = a[y0:y1, x0:x1].astype(np.float32)
            lum = c @ np.array([0.299, 0.587, 0.114], np.float32)
            chans = [lum, c[..., 2] - lum, c[..., 0] - lum]
            v = []
            for ch in chans:
                res_ = (ch - _nblur(ch, mc, sig))[mc > 0]
                v.append(float(res_.var()))
            vals.append(math.sqrt(sum(v)))
        if vals:
            stds[i] = float(np.median(vals))
    if not stds:
        return {"F5_item_texture": res("na", None, None, "no item large enough to judge texture")}
    th = T(thresh, "tex_std_levels")
    worst_i = min(stds, key=stds.get)
    r = _g(stds[worst_i], th, msg=f"lowest band-passed colour std {stds[worst_i]:.2f} levels (item {worst_i}); per item "
                                  + ", ".join(f"{k}:{v:.1f}" for k, v in stds.items()))
    r["per_item"] = stds
    bad = sorted(i for i, v in stds.items() if v < th["warn"])
    if bad and r["status"] != "pass":
        r["items"] = bad
    return {"F5_item_texture": r}


@check("F6_noise_fireflies")
def f6_noise_fireflies(scene, assets=None, thresh=None):
    n = _n_frames(scene, thresh)
    k = min(int(T(thresh, "noise_frames")), n)
    idx = sorted({int(round(x)) for x in np.linspace(0, n - 1, k)})
    cc = T(thresh, "noise_central_crop")
    fl_lv = T(thresh, "firefly_levels")
    mads, flies, bad_noise, bad_fly = [], [], [], []
    tn, tf = T(thresh, "noise_sigma_levels"), T(thresh, "firefly_frac")
    for i in idx:
        p = scene.dir / "rgb" / f"{_stem(i)}.jpg"
        if not p.is_file():
            continue
        with Image.open(p) as im:
            g = np.asarray(im.convert("L"), dtype=np.float32)
        h, w = g.shape
        dy, dx = int(h * (1 - cc) / 2), int(w * (1 - cc) / 2)
        g = g[dy:h - dy, dx:w - dx]
        med = ndimage.median_filter(g, size=3)
        r_ = g - med
        # Immerkaer fast noise estimate: the kernel kills smooth shading, its response has std 6*sigma on white noise.
        # Median (not mean) of |response| = 0.6745 * std for Gaussian noise and ignores edges / texture (a minority of
        # pixels), unlike the 3x3-median MAD which reads exactly 0 on the phone model's denoised images.
        conv = ndimage.convolve(g, np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32), mode="nearest")[1:-1, 1:-1]
        mad = float(np.median(np.abs(conv))) / (0.6745 * 6.0)
        nb = ndimage.maximum_filter(g, footprint=np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], bool))
        ff = float(((r_ > fl_lv) & (g > nb)).mean())
        mads.append(mad)
        flies.append(ff)
        if mad > tn["warn"]:
            bad_noise.append(i)
        if ff > tf["warn"]:
            bad_fly.append(i)
    if not mads:
        return {"F6_noise_fireflies": res("fail", None, None, "could not evaluate: no readable rgb frames")}
    rs = [_g(max(mads), tn), _g(max(flies), tf)]
    worst = max(rs, key=lambda r: STATUS_ORDER[r["status"]])
    msg = f"Immerkaer noise sigma max {max(mads):.2f} levels (median {np.median(mads):.2f}); firefly frac max {max(flies):.2g}"
    r = res(worst["status"], worst["value"], worst["threshold"], msg, noise_sigma=max(mads), firefly_frac=max(flies))
    if r["status"] != "pass":
        r["frames"] = sorted(set(bad_noise + bad_fly))
    return {"F6_noise_fireflies": r}


@check("F7_jpeg_size")
def f7_jpeg_size(scene, assets=None, thresh=None):
    files = scene.files("rgb", "jpg")
    if not files:
        return {"F7_jpeg_size": res("fail", None, None, "could not evaluate: no rgb files")}
    sz = np.array([p.stat().st_size for p in files], float)
    w, h = _img_size(scene)
    bpp = sz / (w * h)
    med = float(np.median(sz))
    lo_r, hi_r = T(thresh, "jpeg_median_ratio")
    lo_b, hi_b = T(thresh, "jpeg_bytes_per_px")
    tiny = [i for i, b in enumerate(bpp) if b < T(thresh, "jpeg_min_bytes_per_px")]
    odd = [i for i, s in enumerate(sz) if s < lo_r * med or s > hi_r * med]
    msg = f"median {med / 1024:.0f} kB ({np.median(bpp):.3f} B/px), range {sz.min() / 1024:.0f}-{sz.max() / 1024:.0f} kB"
    if tiny:
        return {"F7_jpeg_size": res("fail", float(bpp.min()), T(thresh, "jpeg_min_bytes_per_px"),
                                    msg + f"; tiny files in frames {tiny}", frames=tiny)}
    if odd:
        return {"F7_jpeg_size": res("warn", float(np.median(bpp)), [lo_r, hi_r], msg + f"; frames {odd} far from median",
                                    frames=odd)}
    if not (lo_b <= np.median(bpp) <= hi_b):
        return {"F7_jpeg_size": res("warn", float(np.median(bpp)), [lo_b, hi_b], msg + "; B/px outside expected range")}
    return {"F7_jpeg_size": res("pass", float(np.median(bpp)), [lo_b, hi_b], msg)}


CHECKS = [a1_files, a2_frames_jsonl, a3_gt_json, a4_image_sizes, d3_visible_in_amodal, d4_masks_vs_seg,
          d5_item_visibility, d6_item_footprint, f1_exposure, f2_depth_valid, f3_depth_vs_clean, f4_magenta,
          f5_item_texture, f6_noise_fireflies, f7_jpeg_size]


# ---------------------------------------------------------------------------------------------------------
# G: contact sheets
# ---------------------------------------------------------------------------------------------------------
def _bad_checks(result: dict) -> list[tuple[str, dict]]:
    ch = result.get("checks", {})
    return [(k, v) for k, v in ch.items() if v.get("status") == "fail"]


def _red_items(result: dict) -> set[int]:
    bad = _bad_checks(result) or [(k, v) for k, v in result.get("checks", {}).items() if v.get("status") == "warn"]
    return {int(i) for _, v in bad for i in (v.get("items") or [])}


def _bad_frames(result: dict) -> list[int]:
    out: list[int] = []
    for _, v in _bad_checks(result):
        out += [int(f) for f in (v.get("frames") or [])]
    return out


def _palette(k: int) -> tuple[int, int, int]:
    h = (k * 0.61803398875) % 1.0
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(h, 0.65, 0.95)
    return int(r * 255), int(g * 255), int(b * 255)


def _frame_thumb(scene: SceneData, i: int, size: tuple[int, int], red: set[int]) -> Image.Image:
    try:
        with Image.open(scene.dir / "rgb" / f"{_stem(i)}.jpg") as im:
            im.draft("RGB", size)
            t = im.convert("RGB").resize(size)
    except Exception:       # noqa: BLE001
        return Image.new("RGB", size, (60, 60, 60))
    if red:
        try:
            m = _read_png(scene.dir / "gt" / "masks" / f"{_stem(i)}.png")
            ms = np.asarray(Image.fromarray(m).resize(size, Image.NEAREST))
            arr = np.asarray(t).copy()
            for k in red:
                sel = ms == k
                if sel.any():
                    edge = sel & ~ndimage.binary_erosion(sel, iterations=2)
                    arr[edge] = (255, 0, 0)
            t = Image.fromarray(arr)
        except Exception:       # noqa: BLE001
            pass
    return t


def _overlay(scene: SceneData, i: int, size: tuple[int, int], red: set[int]) -> Image.Image:
    base = _frame_thumb(scene, i, size, set())
    try:
        s = _read_png(scene.dir / "gt" / "seg_ids" / f"{_stem(i)}.png")
    except Exception:       # noqa: BLE001
        try:
            s = _read_png(scene.dir / "gt" / "masks" / f"{_stem(i)}.png")
        except Exception:       # noqa: BLE001
            return base
    ss = np.asarray(Image.fromarray(s).resize(size, Image.NEAREST))
    col = np.zeros(ss.shape + (3,), np.uint8)
    for v in np.unique(ss):
        if v == 0:
            continue
        if v in red:
            col[ss == v] = (255, 0, 0)
        elif v == CONTAINER_ID:
            col[ss == v] = (120, 120, 120)
        elif v == DISTRACTOR_ID:
            col[ss == v] = (200, 200, 60)
        else:
            col[ss == v] = _palette(int(v))
    a = np.asarray(base).astype(np.float32)
    out = np.where((ss > 0)[..., None], 0.35 * a + 0.65 * col, a)
    return Image.fromarray(out.astype(np.uint8))


def _fmt_val(v) -> str:
    return f"{v:.3g}" if isinstance(v, float) else str(v)


def make_scene_sheet(scene: SceneData, result: dict, out_path: Path, n_frames: int = 4) -> None:
    """One jpg: n_frames rgb frames (2x2), seg overlay of one frame, verdict + failing checks as text."""
    n = max(1, _n_frames(scene))
    idx = sorted({int(round(x)) for x in np.linspace(0, n - 1, max(1, n_frames))})
    red = _red_items(result)
    bf = _bad_frames(result)
    ov = bf[0] if bf else idx[len(idx) // 2]
    if bf and ov not in idx:
        idx[-1] = ov if len(idx) >= n_frames else idx[-1]
    tw, th = 480, 360
    cols = 2
    rows = int(math.ceil(len(idx) / cols))
    strip = 220
    W = tw * cols + tw
    H = max(th * rows, th) + strip
    canvas = Image.new("RGB", (W, H), (20, 20, 20))
    d = ImageDraw.Draw(canvas)
    for k, i in enumerate(idx):
        x, y = (k % cols) * tw, (k // cols) * th
        canvas.paste(_frame_thumb(scene, i, (tw, th), red), (x, y))
        d.text((x + 4, y + 4), f"frame {i}", fill=(255, 255, 0))
    canvas.paste(_overlay(scene, ov, (tw, th), red), (tw * cols, 0))
    d.text((tw * cols + 4, 4), f"seg overlay frame {ov}", fill=(255, 255, 0))
    y0 = max(th * rows, th) + 6
    status = result.get("status", "?")
    d.text((6, y0), f"scene {result.get('scene', scene.id)}   verdict: {status.upper()}   red items: {sorted(red)}",
           fill=(255, 80, 80) if status == "fail" else (80, 255, 80))
    lines = []
    for name, r in result.get("checks", {}).items():
        if r.get("status") in ("fail", "warn"):
            lines.append(f"{r['status'].upper():4s} {name}: {_fmt_val(r.get('value'))}  {str(r.get('msg', ''))[:150]}")
    lines.sort(key=lambda s: s[0] != "F")
    for k, ln in enumerate(lines[:14]):
        d.text((6, y0 + 16 + 14 * k), ln, fill=(255, 160, 160) if ln.startswith("FAIL") else (255, 220, 120))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=88)


def make_set_sheet(entries: list, out_path: Path, thumb: tuple[int, int] = (320, 240), cols: int = 4) -> None:
    """Grid of one thumbnail per FAILED scene with the scene id and its first failing check printed on it."""
    bad = [(s, r) for s, r in entries if r.get("status") == "fail"]
    tw, th = thumb
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not bad:
        im = Image.new("RGB", (tw * min(cols, 2), 60), (20, 20, 20))
        ImageDraw.Draw(im).text((6, 20), f"no failed scenes of {len(entries)}", fill=(80, 255, 80))
        im.save(out_path, quality=88)
        return
    rows = int(math.ceil(len(bad) / cols))
    canvas = Image.new("RGB", (tw * cols, th * rows), (20, 20, 20))
    d = ImageDraw.Draw(canvas)
    for k, (s, r) in enumerate(bad):
        x, y = (k % cols) * tw, (k // cols) * th
        n = max(1, _n_frames(s))
        bf = _bad_frames(r)
        i = bf[0] if bf and bf[0] < n else n // 2
        canvas.paste(_frame_thumb(s, i, thumb, _red_items(r)), (x, y))
        fb = _bad_checks(r)
        label = f"{r.get('scene', s.id)}  {fb[0][0] if fb else ''}"
        d.rectangle([x, y, x + tw, y + 24], fill=(0, 0, 0))
        d.text((x + 3, y + 2), label[:48], fill=(255, 80, 80))
        if fb:
            d.text((x + 3, y + 13), str(fb[0][1].get("msg", ""))[:56], fill=(255, 200, 200))
    canvas.save(out_path, quality=88)


def run_all(scene: SceneData, assets=None, thresh=None) -> dict:
    """Convenience: every check merged into one {name: res} dict."""
    out: dict = {}
    for c in CHECKS:
        out.update(c(scene, assets, thresh))
    return out
