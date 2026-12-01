"""N5k single-view dish-mass scatter: diagnostics + fix arms (results/n5k_e2e/SCATTER.md, SCATTER_PREREG.md). CPU only.

    python -m eval.n5k_scatter diag  N5K DEPTH_DIR SEGDIR IDS OUT [--workers 4]      per-dish geometry / coverage / volume rows
    python -m eval.n5k_scatter arms  N5K DEPTH_DIR SEGDIR IDS OUT [--keys ..]        fix arms S0..Sn (added after SCATTER_PREREG.md)

DEPTH_DIR/<dish>/depth_raw.png, SEGDIR/<dish>.npz (lab_B0, meta_B0; stored SAM 3 C1 output, Qwen3-VL names).
"""
from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)

from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

from eval.n5k_e2e import _price, ids_of
from eval.n5k_mass import Frame, er, evaluate as evaluate_m0
from eval.nutrition5k import BOWL_RIM, CX, CY, F_PX, ON_SCALE_RIM, UP, backproject, dish_volume, load_depth_m, ring_plane
from foodscan import matching
from foodscan.volume import fit_support_plane_info, height_map_volume

COUNTER_BAND = 30


def plane_info(depth, mask):
    """Plane through the mask's points: (plane, info, rms residual of inliers m, distance camera->plane m, tilt vs up deg)."""
    pts = backproject(depth, mask)
    pl, info = fit_support_plane_info(pts, dist_thresh=0.003, up_hint=UP)
    r = pl.height(pts)
    inl = np.abs(r) < 0.003
    rms = float(np.sqrt(np.mean(r[inl] ** 2))) if inl.any() else float("nan")
    return pl, rms, float(abs(pl.d)), float(np.degrees(np.arccos(np.clip(pl.normal @ UP, -1, 1)))), int(len(pts))


def diag_one(args):
    n5k, ddir, segdir, d = args
    matching.set_level("L1")
    raw = cv2.imread(str(Path(ddir) / d / "depth_raw.png"), cv2.IMREAD_UNCHANGED)
    depth = load_depth_m(Path(ddir) / d / "depth_raw.png")
    z = np.load(Path(segdir) / f"{d}.npz")
    lab = z["lab_B0"]
    if lab.shape != depth.shape:
        lab = cv2.resize(lab, depth.shape[::-1], interpolation=cv2.INTER_NEAREST)
    inst = {int(g): n for g, n in json.loads(str(z["meta_B0"])).items()}
    H, W = depth.shape
    fr = Frame(depth)
    valid = depth > 0
    union = np.isin(lab, list(inst)) if inst else np.zeros((H, W), bool)
    row = {"dish": d, "raw_median": float(np.median(raw[raw > 0])), "invalid_frac_img": float(1 - valid.mean()),
           "union_px": int(union.sum()), "invalid_frac_food": float((union & ~valid).sum() / max(union.sum(), 1))}
    # counter plane (border band)
    border = np.zeros((H, W), bool)
    border[:COUNTER_BAND] = border[-COUNTER_BAND:] = True
    border[:, :COUNTER_BAND] = border[:, -COUNTER_BAND:] = True
    cpl, rms, dist, tilt, n = plane_info(depth, border)
    row.update(counter_rms_mm=1000 * rms, counter_dist_cm=100 * dist, counter_tilt_deg=tilt)
    v, u = np.mgrid[0:H, 0:W]
    P = np.stack([(u - CX) * depth / F_PX, (v - CY) * depth / F_PX, depth], -1)
    hc = np.where(valid, cpl.height(P.reshape(-1, 3)).reshape(H, W), np.nan)
    # dish extent (component above the counter touching the food, as dish_volume)
    above = (np.nan_to_num(hc, nan=0.0) > 0.025).astype(np.uint8)
    above = cv2.morphologyEx(above, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    above = cv2.morphologyEx(above, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    nc, cl = cv2.connectedComponents(above)
    best = max(range(1, nc), key=lambda k: ((cl == k) & union).sum(), default=None) if nc > 1 else None
    if best is not None and ((cl == best) & union).sum() >= 50:
        comp = cl == best
        cnt, _ = cv2.findContours(comp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        filled = np.zeros((H, W), np.uint8)
        cv2.drawContours(filled, cnt, -1, 1, -1)
        filled = filled > 0
        row["dish_diam_cm"] = float(2 * np.sqrt((fr.area[filled & valid].sum() + (filled & ~valid).sum() * fr.mean_area) / np.pi))
        row["dish_rim_mm"] = float(1000 * np.nanpercentile(hc[filled & valid], 97))
    else:
        filled = None
        row["dish_diam_cm"] = row["dish_rim_mm"] = float("nan")
    row["bowl"] = bool(row["dish_rim_mm"] > 1000 * BOWL_RIM) if np.isfinite(row["dish_rim_mm"]) else False
    row["off_scale"] = bool(not np.isfinite(row["dish_rim_mm"]) or row["dish_rim_mm"] < 1000 * ON_SCALE_RIM)
    # ring plane (the B0 volume reference)
    ring = ring_plane(depth, union)
    f8 = union.astype(np.uint8)
    dk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))  # noqa: E731
    rmask = (cv2.dilate(f8, dk(25)) > 0) & ~(cv2.dilate(f8, dk(5)) > 0)
    rp = backproject(depth, rmask)
    rr = ring.height(rp) if len(rp) else np.zeros(1)
    row.update(ring_n=int(len(rp)), ring_rms_mm=1000 * float(np.sqrt(np.mean(rr[np.abs(rr) < 0.003] ** 2))) if (np.abs(rr) < 0.003).any() else float("nan"),
               ring_tilt_deg=float(np.degrees(np.arccos(np.clip(ring.normal @ UP, -1, 1)))),
               ring_h_counter_mm=float(1000 * np.median(cpl.height(rp))) if len(rp) else float("nan"),
               ring_inlier_frac=float((np.abs(rr) < 0.003).mean()))
    hr = np.where(valid, ring.height(P.reshape(-1, 3)).reshape(H, W), np.nan)
    uh = hr[union & valid]
    row.update(food_h_p50_mm=float(1000 * np.median(uh)), food_h_p98_mm=float(1000 * np.percentile(uh, 98)),
               food_h_neg_frac=float((uh < 0).mean()), food_h_over15_frac=float((uh > 0.15).mean())) if len(uh) else None
    # coverage vs "everything above the plate plane" mask R
    for thr in (0.005, 0.010):
        R = (np.nan_to_num(hr, nan=-1) > thr)
        R = cv2.morphologyEx(R.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        nr, rl = cv2.connectedComponents(R.astype(np.uint8))
        keep = np.zeros_like(R)
        for k in range(1, nr):
            c = rl == k
            if (c & union).sum() >= 50:
                keep |= c
        if filled is not None:
            keep &= filled
        t = f"{int(thr * 1000)}"
        row[f"R{t}_px"] = int(keep.sum())
        row[f"cov{t}"] = float((keep & union).sum() / max(keep.sum(), 1))          # share of R covered by SAM food
        row[f"nonfood{t}"] = float((union & ~keep).sum() / max(union.sum(), 1))      # share of SAM food outside R
        pr = fr.pts(er(keep & ~union))
        h_ = ring.height(pr) if len(pr) else np.zeros(0)
        ok = (h_ > 0) & (h_ < 0.15)
        row[f"V_R_missing{t}"] = float(height_map_volume(pr[ok], ring)) if ok.sum() >= 4 else 0.0     # volume in R outside SAM masks
        prr = fr.pts(er(keep))
        h2 = ring.height(prr) if len(prr) else np.zeros(0)
        ok2 = (h2 > 0) & (h2 < 0.15)
        row[f"V_R{t}"] = float(height_map_volume(prr[ok2], ring)) if ok2.sum() >= 4 else 0.0
    pu = fr.pts(er(union))
    hu = ring.height(pu) if len(pu) else np.zeros(0)
    ok = (hu > 0) & (hu < 0.15)
    row["V_union"] = float(height_map_volume(pu[ok], ring)) if ok.sum() >= 4 else 0.0
    row["union_area_cm2"] = float(fr.area[union & valid].sum() + (union & ~valid).sum() * fr.mean_area)
    return d, row


# ------------------------------------------------------------------ fix arms (SCATTER_PREREG.md)
RING_A, RING_B, BAND, MAX_H, MIN_RING, MAX_RING_PTS = 5, 25, 0.020, 0.15, 50, 6000


def _disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def height_map(fr, plane):
    P = np.stack([fr.X, fr.Y, fr.depth], -1)
    H, W = fr.depth.shape
    return np.where(fr.valid, plane.height(P.reshape(-1, 3)).reshape(H, W), np.nan)


def local_floor(h, fr, union, ring_b=RING_B):
    """S1: floor (height above the ring plane) per pixel, linear interpolation of the ring pixels (5-25 px outside the union,
    within +-20 mm of the plane, valid depth); nearest fallback outside the hull. None if fewer than MIN_RING ring pixels."""
    f8 = union.astype(np.uint8)
    ring = (cv2.dilate(f8, _disk(ring_b)) > 0) & ~(cv2.dilate(f8, _disk(RING_A)) > 0) & fr.valid
    ring &= np.abs(np.nan_to_num(h, nan=9.0)) < BAND
    ys, xs = np.nonzero(ring)
    if len(xs) < MIN_RING:
        return None
    if len(xs) > MAX_RING_PTS:
        i = np.random.default_rng(0).choice(len(xs), MAX_RING_PTS, replace=False)
        ys, xs = ys[i], xs[i]
    xy, hv = np.c_[xs, ys], h[ys, xs]
    try:
        lin, near = LinearNDInterpolator(xy, hv), NearestNDInterpolator(xy, hv)
    except Exception:                                                       # noqa: BLE001  (collinear ring)
        return None
    H, W = h.shape
    qy, qx = np.nonzero(union)
    f = lin(qx, qy)
    bad = np.isnan(f)
    f[bad] = near(qx[bad], qy[bad])
    out = np.zeros((H, W))
    out[qy, qx] = f
    return out


def item_geom_floor(fr, h, floor, m):
    e = er(m)
    sel = e & fr.valid
    t = np.clip(h[sel] - floor[sel], 0.0, MAX_H)
    mt = float(t.mean()) if len(t) else 0.0
    v = float(np.sum(t * fr.area[sel]) * 100 + (e & ~fr.valid).sum() * mt * 100 * fr.mean_area) if sel.sum() >= 4 else 0.0
    allv = m & fr.valid
    tt = np.clip(h[allv] - floor[allv], 0.0, MAX_H)
    fp = float(np.sum(fr.area[allv]) + (m & ~fr.valid).sum() * fr.mean_area)
    return {"v": v, "fp": fp, "hh": float(1000 * np.percentile(tt, 98)) if len(tt) else 0.0, "px": int(m.sum())}


def price_items(inst, geo):
    m = k = unn = 0.0
    nz = 0
    for g, x in geo.items():
        if x["v"] <= 0:
            nz += 1
            continue
        p = _price(inst[g], x["v"], x["fp"], x["hh"])
        m += p["mass"]
        k += p["mass"] * p["kcal100"] / 100
        if inst[g] == "food":
            unn += p["mass"]
    return {"mass": m, "kcal": k, "items": len(inst), "zero": nz, "unnamed": unn, "sumv": sum(x["v"] for x in geo.values()), "vu": None}


def eval_s1(fr, lab, inst, null=False, ring_b=RING_B):
    union = np.isin(lab, list(inst))
    plane = ring_plane(fr.depth, union)
    h = height_map(fr, plane)
    floor = None if null else local_floor(h, fr, union, ring_b)
    if floor is None:
        floor = np.zeros_like(h)
    geo = {g: item_geom_floor(fr, h, floor, lab == g) for g in inst}
    out = price_items(inst, geo)
    out["floor_mean_mm"] = float(1000 * floor[union].mean())
    return out


ARMS = {"S0": lambda fr, lab, inst: evaluate_m0(fr, lab, inst, {}), "S1": eval_s1,
        "S1n": lambda fr, lab, inst: eval_s1(fr, lab, inst, null=True),      # control: S1 code path with floor = ring plane
        "S1r15": lambda fr, lab, inst: eval_s1(fr, lab, inst, ring_b=15),     # ring-width sensitivity (not candidates)
        "S1r40": lambda fr, lab, inst: eval_s1(fr, lab, inst, ring_b=40)}

def arms_one(args):
    n5k, ddir, segdir, d, keys = args
    matching.set_level("L1")
    depth = load_depth_m(Path(ddir) / d / "depth_raw.png")
    z = np.load(Path(segdir) / f"{d}.npz")
    lab = z["lab_B0"]
    if lab.shape != depth.shape:
        lab = cv2.resize(lab, depth.shape[::-1], interpolation=cv2.INTER_NEAREST)
    inst = {int(g): n for g, n in json.loads(str(z["meta_B0"])).items()}
    fr = Frame(depth)
    out = {}
    for k in keys:
        try:
            out[k] = ARMS[k](fr, lab, inst) if inst else {"mass": 0.0, "kcal": 0.0, "items": 0, "zero": 0, "unnamed": 0.0, "sumv": 0.0, "vu": None}
        except Exception as e:                                              # noqa: BLE001
            out[k] = {"error": repr(e), "mass": 0.0, "kcal": 0.0, "items": 0, "zero": 0, "unnamed": 0.0, "sumv": 0.0, "vu": None}
    return d, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("n5k"); ap.add_argument("depth"); ap.add_argument("seg"); ap.add_argument("ids"); ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--keys", default="S0,S1")
    a = ap.parse_args()
    ids = ids_of(a.ids)
    fn = {"diag": diag_one, "arms": arms_one}[a.cmd]
    extra = (a.keys.split(","),) if a.cmd == "arms" else ()
    with Pool(a.workers) as p:
        res = dict(p.imap_unordered(fn, [(a.n5k, a.depth, a.seg, d, *extra) for d in ids], chunksize=2))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res))
    print("done", len(res))


if __name__ == "__main__":
    main()
