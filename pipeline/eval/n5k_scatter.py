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

from eval.n5k_e2e import ids_of
from eval.n5k_mass import Frame, er, item_geom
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("n5k"); ap.add_argument("depth"); ap.add_argument("seg"); ap.add_argument("ids"); ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    ids = ids_of(a.ids)
    fn = {"diag": diag_one}[a.cmd]
    with Pool(a.workers) as p:
        res = dict(p.imap_unordered(fn, [(a.n5k, a.depth, a.seg, d) for d in ids], chunksize=2))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res))
    print("done", len(res))


if __name__ == "__main__":
    main()
