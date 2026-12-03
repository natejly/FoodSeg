"""realcheck 3(a): gravity / up direction and support height on the REAL scans (label-free; ARKit keeps gravity from the IMU, the simulator's drift has no such anchor).

    python -m eval.realcheck_gravity SCAN_DIR [...] --masks-from ROOT --out OUT.json [--stride 1] [--oracle-names]

For each scan and each pose set (raw = the exported ARKit poses, refined = the shipped pose_refine output with run_meal's default kwargs and the stored food masks):
  * fused cloud as run_meal fuses it (voxel 1.5 mm, view_policy stride / confidence), then
      - angle between the ungated fitted table-plane normal (gate_mode="fit") and ARKit +Y; the gated plane the pipeline uses (default `hard` gate, 2 deg) and whether its gravity fallback fires;
      - the gravity-horizontal plane through the lowest band (what the fallback uses; forced by max_tilt_deg = 0);
  * per frame: the dominant plane of that frame's own depth points (RANSAC, world frame): angle of its normal to +Y (median, p90, linear trend per frame index) and its height at the
    item centre above the fused fitted plane (mm; spread over frames = table-height spread, mean-removed), plus the per-frame median residual of table points to the fused fitted plane;
  * the support height under every item at its centre (mm above the fused ungated plane): gravity-horizontal plane, the gate-selected plane, the local-ring estimate of the shipped
    support_local (mask_evidence.item_support, const and plane fits), and the dish-rim up estimate (posefix_arm_level g2) as a tilt: a plane through the item with the rim normal shifts by
    tan(angle) x footprint radius across the item, reported for the item's radius.
No ground truth: the table is assumed horizontal, so each angle is (frame up error) + (table tilt) + (fit error); a table that is genuinely level on a table top makes it an upper bound on the up error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

Y = np.array([0.0, 1.0, 0.0])
NAMES = {"20261017_212836_scan": {1: "kiwi", 2: "sweet potato", 3: "sweet potato"}, "20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}}


def ang(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))))


def frame_points(f, min_conf=2, max_depth=0.6):
    d = f.masked_depth(min_conf=min_conf, max_depth=max_depth)
    v, u = np.nonzero(d > 0)
    z = d[v, u].astype(np.float64)
    K = f.K_depth
    c = np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], 1)
    return c @ f.T_cw[:3, :3].T + f.T_cw[:3, 3], (v, u)


def per_frame(scan, plane_fit, centre, stride):
    from foodscan.volume import ransac_plane
    rows = []
    n_f = np.asarray(plane_fit.normal, float)
    for f in scan.good_frames(stride):
        X, _ = frame_points(f)
        if len(X) < 1500:
            continue
        h = plane_fit.height(X)
        band = np.abs(h) < 0.006
        res = float(np.median(h[band])) * 1e3 if band.sum() > 300 else None
        try:
            m, inl = ransac_plane(X, 0.002, 500, 0)
        except Exception:
            continue
        if len(inl) < 800:
            continue
        n = m[:3] if m[:3] @ Y >= 0 else -m[:3]
        d = m[3] if m[:3] @ Y >= 0 else -m[3]
        # height of this frame's own plane at the item centre (point on the fused plane under the centre), mm above the fused plane
        z = -(n @ centre + d) * 1e3
        rows.append(dict(index=f.index, tilt_deg=ang(n, Y), tilt_vs_fit_deg=ang(n, n_f), z_mm=float(z), band_median_mm=res, n_inl=int(len(inl)), elev_cam_deg=None))
    return rows


def item_points(scan, masks, labelmap, plane, min_h=0.003):
    """{name: world points (N,3)} of the depth pixels inside each item's mask (labels merged by name), above `plane` by min_h."""
    out = {}
    fr = {f.index: f for f in scan.good_frames()}
    for idx, L in masks.items():
        f = fr.get(idx)
        if f is None:
            continue
        X, (v, u) = frame_points(f, max_depth=0.8)
        mh, mw = L.shape
        dh, dw = f.depth_size[1], f.depth_size[0]
        lab = L[np.clip(((v + 0.5) * mh / dh).astype(int), 0, mh - 1), np.clip(((u + 0.5) * mw / dw).astype(int), 0, mw - 1)]
        for k, nm in labelmap.items():
            m = lab == k
            if m.any():
                out.setdefault(nm, []).append(X[m])
    res = {}
    for nm, v in out.items():
        X = np.concatenate(v)
        X = X[plane.height(X) > min_h]
        res[nm] = X
    return res


def analyse(scan_dir: Path, masks_dir: Path, stride: int) -> dict:
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.pose_refine import food_masks, pose_refine
    from foodscan.run_meal import POSE_REFINE_DEFAULT_KW, view_policy
    from foodscan.segment import load_masks
    from foodscan.volume import fit_support_plane_info
    from eval import posefix_arm_level as L
    from foodscan import mask_evidence as ME

    work = Path("/tmp") / f"rcg_{scan_dir.name}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if (scan_dir / sub).exists():
            (work / sub).symlink_to(scan_dir / sub)
    shutil.copy(scan_dir / "frames.jsonl", work); shutil.copy(scan_dir / "meta.json", work)
    scan = Scan(work, poses="arkit")
    masks_all, _ = load_masks(work, masks_dir)
    labelmap = NAMES[scan_dir.name]
    raw = {f.index: np.array(f.T_cw, float) for f in scan.frames}
    rkw = dict(POSE_REFINE_DEFAULT_KW)
    rkw.pop("use_masks")
    P_ref, rinfo = pose_refine(scan, up_hint=Y, masks=food_masks(masks_dir, scan.frames), **rkw)
    out = {"scan": scan_dir.name, "n_frames": len(scan.frames), "refine_info": {k: v for k, v in rinfo.items() if isinstance(v, (int, float, str, bool, type(None)))}, "sets": {}}
    for tag, P in (("raw", raw), ("refined", P_ref)):
        for f in scan.frames:
            f.T_cw = np.array(P[f.index], float)
        vp = view_policy(scan)
        _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
        pts = np.asarray(pcd.points)
        pl_fit, i_fit = fit_support_plane_info(pts, up_hint=Y, gate_mode="fit")
        pl_used, i_used = fit_support_plane_info(pts, up_hint=Y)
        pl_grav, i_grav = fit_support_plane_info(pts, up_hint=Y, max_tilt_deg=0.0)
        s = {"view_policy": vp, "n_cloud_pts": int(len(pts)),
             "fit_tilt_deg": ang(pl_fit.normal, Y), "used_tilt_deg": ang(pl_used.normal, Y), "gate_fallback_fires": bool(i_used.get("gravity_fallback")),
             "gate_info_tilt_deg": i_used.get("tilt_deg"), "fit_normal": list(map(float, pl_fit.normal))}
        items = item_points(scan, masks_all, labelmap, pl_fit)
        # plan-view item centres on the fitted plane (world point under the item centroid)
        cent = {}
        for nm, X in items.items():
            c = np.median(X, 0)
            cent[nm] = (c - pl_fit.height(c[None])[0] * pl_fit.normal, float(np.percentile(np.linalg.norm(pl_fit.project_2d(X) - pl_fit.project_2d(c[None])[0], axis=1), 90)), len(X))
        centre = np.mean([v[0] for v in cent.values()], 0)
        pf = per_frame(scan, pl_fit, centre, stride)
        t = np.array([r["tilt_deg"] for r in pf]); z = np.array([r["z_mm"] for r in pf]); ix = np.array([r["index"] for r in pf], float)
        bm = np.array([r["band_median_mm"] for r in pf if r["band_median_mm"] is not None])
        s["per_frame"] = {"n": len(pf), "tilt_median_deg": float(np.median(t)), "tilt_p90_deg": float(np.percentile(t, 90)), "tilt_sd_deg": float(t.std()),
                          "tilt_trend_deg_per_100_frames": float(np.polyfit(ix, t, 1)[0] * 100),
                          "z_median_mm": float(np.median(z)), "z_sd_mm": float(z.std()), "z_mad_sd_mm": float(1.4826 * np.median(np.abs(z - np.median(z)))), "z_range_mm": float(z.max() - z.min()),
                          "z_p5_p95_mm": [float(np.percentile(z, 5)), float(np.percentile(z, 95))],
                          "band_median_sd_mm": float(bm.std()) if len(bm) else None, "band_median_mean_mm": float(bm.mean()) if len(bm) else None,
                          "series": {"index": ix.astype(int).tolist(), "tilt_deg": t.round(3).tolist(), "z_mm": z.round(3).tolist()}}
        # support heights under the items
        est1 = L.estimate_up(pts, "g1")
        est2 = L.estimate_up(pts, "g2")
        s["up_estimates_deg_from_Y"] = {"fit": ang(pl_fit.normal, Y), "g1_table_ring": ang(est1["u_hat"], Y) if est1["valid"] else None,
                                       "g2_dish_rim": ang(est2["u_hat"], Y) if est2["valid"] else None, "coarse": est1.get("coarse_tilt_deg"),
                                       "g2_reason": est2.get("reason"), "dish": est1.get("dish")}
        mviews = ME.frame_views(scan.good_frames(), masks_all, min_conf=vp["min_conf"])
        ring = ME.ring_points(mviews, pl_used)
        from scipy.spatial import cKDTree
        trees = {nm: cKDTree(X[:: max(len(X) // 3000, 1)]) for nm, X in items.items()}
        d_item = np.stack([tr.query(ring["X"])[0] for tr in trees.values()], 1) if len(ring["X"]) else np.zeros((0, len(trees)))
        owner = np.where(d_item.min(1) <= 0.025, d_item.argmin(1), -1) if len(d_item) else np.zeros(0, int)
        it = {}
        for k, (nm, (pc, r90, npt)) in enumerate(cent.items()):
            sel = owner == k
            dz_c = dz_p = None
            info = {}
            if sel.any():
                dz, info = ME.item_support(ring, sel, items[nm], pl_used, fit="plane")
                dz_c, dz_p = info.get("dz_const_mm"), info.get("dz_plane_mm")
            # heights (mm) above the fused ungated plane, at the item centre; note ring heights are above pl_used (gated), so convert via the planes' offset at the centre
            used_off = float(-pl_used.height(pc[None])[0]) * 1e3        # gated plane's height above the fit plane at pc
            grav_off = float(-pl_grav.height(pc[None])[0]) * 1e3
            rim_tilt = ang(est2["u_hat"], pl_fit.normal) if est2["valid"] else None
            it[nm] = {"n_pts": npt, "radius_p90_mm": 1e3 * r90, "gravity_plane_mm": grav_off, "used_plane_mm": used_off,
                      "ring_const_mm_above_used": dz_c, "ring_plane_mm_above_used": dz_p,
                      "ring_const_mm_above_fit": None if dz_c is None else dz_c + used_off, "ring_n_px": int(sel.sum()), "ring_status": info.get("status"),
                      "rim_vs_fit_deg": rim_tilt, "rim_shift_across_radius_mm": None if rim_tilt is None else float(np.tan(np.radians(rim_tilt)) * r90 * 1e3),
                      "fit_vs_gravity_shift_across_radius_mm": float(np.tan(np.radians(ang(pl_fit.normal, Y))) * r90 * 1e3)}
        s["items"] = it
        out["sets"][tag] = s
        print(scan_dir.name, tag, "fit_tilt", round(s["fit_tilt_deg"], 2), "used", round(s["used_tilt_deg"], 2), "fallback", s["gate_fallback_fires"],
              "frame tilt med", round(s["per_frame"]["tilt_median_deg"], 2), "z sd", round(s["per_frame"]["z_sd_mm"], 2), flush=True)
    shutil.rmtree(work, ignore_errors=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", nargs="+", type=Path)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stride", type=int, default=1)
    a = ap.parse_args(argv)
    res = []
    for sd in a.scans:
        m = a.masks_from / sd.name
        m = m / "masks" if (m / "masks").is_dir() else m
        res.append(analyse(sd, m, a.stride))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
