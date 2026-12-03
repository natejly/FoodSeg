"""madima track step D: single-view volume estimators on the Madima23 LiDAR views (protocol pre-declared in docs/MADIMA23.md section 6 BEFORE any volume was computed).

What can run on this capture: ONE RGB-D view per distance, no poses, no confidence.  The shipped multi-view machinery (TSDF fusion, space carving, the view-count / azimuth / noise gate of
foodscan.volume.auto_carve) cannot.  What is reused unchanged from foodscan.volume: `height_map_volume` (2 mm cell-mean height map above a support plane, holes filled), `item_volume_result`
(its plane-closing branch applies `underside_corrected_ml`, k = 0.20), `points_above_plane` (3 mm floor), `fit_support_plane` and `depth_noise_sigma` (the gate statistic).

Estimators (all parameters fixed before the run; none fitted on volumes):
  ENV  height-map envelope of the visible top surface closed vertically to the support plane  (= `volume_envelope_ml`; the single-view equivalent of what a visual hull gives before its shell and
       hidden-volume terms: with one view the carved hull IS the viewing cone, and carve's min_votes floor of 2 makes the shipped carve a no-op with 1 view)
  PC   plane closing = ENV minus the shipped underside correction (`item_volume_result(..., carved_ml=None)["volume_ml"]`)
  STOCK the shipped gate (volume=auto) needs >= 8 views: with 1 view it returns plane closing, so STOCK == PC by construction (reported once)
Support plane: robust least-squares plane through the RING around the items (plate surface 8-30 px outside the union of all item masks), normal toward the camera.
Depth adapter (format adapter, constants from the debug half's GT geometry only, results/madima/adapter_constants.json):  z = (h_d - c_ring) + (real - L_ring) / b_d with L_ring = median real over
the ring, b_d the fixed gain (file units per mm) of distance d; K = [f, 0, 288; 0, f, 384] on the 576 x 768 grid (f = rig constant).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage

W0, H0 = 576, 768


@dataclass
class Adapter:
    f_px: float
    h_mm: dict
    gain: dict                 # file units per mm of range (negative: real_depth decreases with range)
    c_ring_mm: float
    source: str = ""

    @classmethod
    def load(cls, path) -> "Adapter":
        d = json.loads(Path(path).read_text())
        return cls(float(d["f_px"]), {k: float(v) for k, v in d["h_mm"].items()}, {k: float(v) for k, v in d["gain_units_per_mm"].items()}, float(d["c_ring_mm"]), d.get("source", ""))


def intrinsics(adapter: Adapter, centres_on_integers: bool = True) -> np.ndarray:
    """K of the 576 x 768 depth grid.  `centres_on_integers` = foodscan Frame.K_depth convention (principal point shifted by half a pixel)."""
    sh = 0.5 if centres_on_integers else 0.0
    return np.array([[adapter.f_px, 0.0, W0 / 2 - sh], [0.0, adapter.f_px, H0 / 2 - sh], [0.0, 0.0, 1.0]])


def range_m(real: np.ndarray, level_ref: float, z_ref_mm: float, gain: float) -> np.ndarray:
    """Metric range (m) from file units: z = z_ref + (real - level_ref) / gain; 0 where real <= 0."""
    z = (z_ref_mm + (real - level_ref) / gain) / 1000.0
    return np.where(real > 0, z, 0.0)


def backproject(z_m: np.ndarray, sel: np.ndarray, K: np.ndarray) -> np.ndarray:
    """Camera-frame points (OpenCV axes, metres) of the pixels in `sel` (K with pixel centres on integers)."""
    v, u = np.nonzero(sel & (z_m > 0))
    z = z_m[v, u]
    return np.stack([(u - K[0, 2]) / K[0, 0] * z, (v - K[1, 2]) / K[1, 1] * z, z], 1)


def ring_mask(items_union: np.ndarray, valid: np.ndarray, lo: int = 8, hi: int = 30, exclude: np.ndarray | None = None) -> np.ndarray:
    dist = ndimage.distance_transform_edt(~items_union)
    m = (dist > lo) & (dist <= hi) & valid
    if exclude is not None:
        m &= ~ndimage.binary_dilation(exclude, iterations=6)
    return m


def fit_ring_plane(pts: np.ndarray, iters: int = 4, trim: float = 3.0, min_pts: int = 150):
    """Robust LS plane (foodscan.volume.Plane) through ring points, normal pointing toward the camera (camera looks along +z, so the normal's z is negative).  None if too few points."""
    from foodscan.volume import Plane, _lsq_plane
    if len(pts) < min_pts:
        return None
    keep = np.ones(len(pts), bool)
    n, d = _lsq_plane(pts)
    for _ in range(iters):
        n, d = _lsq_plane(pts[keep])
        r = pts @ n + d
        s = max(1.4826 * np.median(np.abs(r[keep] - np.median(r[keep]))), 5e-4)
        keep = np.abs(r - np.median(r[keep])) < trim * s
        if keep.sum() < min_pts:
            break
    if n[2] > 0:
        n, d = -n, -d
    return Plane(n, float(d))


def estimate_items(real: np.ndarray, masks: dict, dist: str, adapter: Adapter, gain: float | None = None, exclude: np.ndarray | None = None, extra_union: np.ndarray | None = None,
                   support_drop_mm: dict | None = None) -> dict:
    """ENV and PC volumes (mL) of every mask, plus diagnostics.  masks: {name: bool (768, 576)}.  `gain` overrides the adapter's fixed gain (the oracle-gain variant passes the view's GT-fitted one).
    `support_drop_mm` ({name: mm}, DIAGNOSTIC ONLY, uses ground truth, not deployable): lowers the ring plane of that item by the given amount (the GT height difference between the plate surface of the ring and
    the item's base), to separate the support-plane error from the sensing error.
    Returns {name: {...}} with NaN volumes when the ring is too small or fewer than 50 item points rise 3 mm above the support."""
    from foodscan.volume import height_map_volume, item_volume_result, points_above_plane
    K = intrinsics(adapter)
    b = adapter.gain[dist] if gain is None else gain
    valid = real > 0
    union = np.any(list(masks.values()), 0) if masks else np.zeros(real.shape, bool)
    if extra_union is not None:                      # food the segmenter found that is not one of the scored items (orphans): never part of the ring
        union = union | extra_union
    ring = ring_mask(union, valid, exclude=exclude)
    if ring.sum() < 400:
        ring = ring_mask(union, valid, lo=6, hi=70, exclude=exclude)
    out = {}
    if ring.sum() < 150:
        return {n: {"volume_envelope_ml": float("nan"), "volume_pc_ml": float("nan"), "why": "no ring"} for n in masks}
    level = float(np.median(real[ring]))
    z_ref = adapter.h_mm[dist] - adapter.c_ring_mm
    z_m = range_m(real, level, z_ref, b)
    plane = fit_ring_plane(backproject(z_m, ring, K))
    if plane is None:
        return {n: {"volume_envelope_ml": float("nan"), "volume_pc_ml": float("nan"), "why": "ring plane"} for n in masks}
    tilt = float(np.degrees(np.arccos(np.clip(abs(plane.normal @ np.array([0, 0, 1.0])), 0, 1))))
    from foodscan.volume import Plane
    for name, m in masks.items():
        pl = plane if not support_drop_mm or name not in support_drop_mm else Plane(plane.normal, plane.d + support_drop_mm[name] / 1000.0)
        pts = points_above_plane(backproject(z_m, m, K), pl)
        if len(pts) < 50:
            out[name] = {"volume_envelope_ml": float("nan"), "volume_pc_ml": float("nan"), "why": f"{len(pts)} points above the plane", "n_px": int(m.sum())}
            continue
        env = height_map_volume(pts, pl)
        res = item_volume_result(env, pts, pl, name)
        pc = float(res["volume_ml"])
        out[name] = {"volume_envelope_ml": float(env), "volume_pc_ml": pc, "footprint_cm2": float(res["footprint_cm2"]), "height_mm": float(res["height_mm"]),
                     "height_max_mm": float(res["height_max_mm"]), "kind": res["kind"], "n_pts": int(len(pts)), "n_px": int(m.sum()), "ring_px": int(ring.sum()), "ring_tilt_deg": tilt,
                     "underside_ml": float(env - pc)}
    return out


def gate_statistic(real: np.ndarray, rgb: np.ndarray, items_union: np.ndarray, dist: str, adapter: Adapter, card: np.ndarray | None = None, stride: int = 4) -> dict:
    """The shipped gate's depth-noise estimate (foodscan.volume.depth_noise_sigma, sigma = 1.4826 x median |residual| about the plane within +-2 cm) on this one view, plus the shipped gate's decision
    (auto_carve: views < 8 -> plane closing whatever sigma is).  Table plane: foodscan.volume.fit_support_plane (RANSAC 2 mm) on the adapter's metric depth, whose table level is anchored at the rig
    camera height (z = h_d + (real - median table level) / gain).  The RGB-detected table surface (dark pixels) supplies the level; items, plate and card are excluded."""
    from eval.madima_depth import table_from_rgb
    from foodscan.volume import auto_carve, depth_noise_sigma, fit_support_plane
    K = intrinsics(adapter)
    valid = real > 0
    tab = table_from_rgb(rgb) & valid & ~ndimage.binary_dilation(items_union, iterations=40)
    if card is not None:
        tab &= ~ndimage.binary_dilation(card, iterations=12)
    if tab.sum() < 5000:
        return {"sigma_mm": None, "why": "no table pixels"}
    level = float(np.median(real[tab]))
    z_m = range_m(real, level, adapter.h_mm[dist], adapter.gain[dist])
    sub = np.zeros(real.shape, bool)
    sub[::stride, ::stride] = True
    pts = backproject(z_m, valid & sub, K)
    plane = fit_support_plane(pts, up_hint=np.array([0.0, 0.0, -1.0]))
    views = [(K, np.eye(4), z_m.astype(np.float32))]
    sigma = depth_noise_sigma(views, plane)
    use, why = auto_carve(views, sigma, centre=np.zeros(3), plane=plane)
    return {"sigma_mm": None if sigma is None else float(sigma * 1000), "carve_gate_open": bool(use), "gate_why": why, "plane_tilt_deg": float(np.degrees(np.arccos(abs(plane.normal[2])))) if plane is not None else None}
