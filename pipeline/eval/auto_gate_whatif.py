"""Auto-carve gate study on a prepared sam3d_synth root (CPU; read-only use of foodscan, see scripts/bouchet/auto_gate.sbatch).

    python -m eval.auto_gate_whatif ROOT --gt GT_ROOT --out rows.json

ROOT = sam3d_synth_prep --carve output (scans/<scene>/{result.json,lift.npz,...}, split.json), GT_ROOT = data/synth/nvpilot_v3.
Per item: gate components (n views, azimuth gap, sigma_hat, a within-view sigma that ignores per-view offsets), plane volume, and carve
volumes at margins the gate does not currently allow (sigma_hat above the 8 mm bound) so thresholds / margin caps can be compared against GT.
"""
from __future__ import annotations

import argparse
import json
import traceback
from pathlib import Path

import numpy as np

from eval.sam3d_synth_prep import gt_support
from foodscan.loader import Scan
from foodscan.volume import Plane, carve_item_volume, depth_noise_sigma, depth_views, make_owner

KS = (0.5, 1.0, 1.5)
CAPS = (4, 6, 8)           # mm, cap on margin = min(k sigma_hat, cap)


def sigma_within(views, plane: Plane, stride: int = 3, band: float = 0.02):
    """Like depth_noise_sigma but residuals centred per view (removes per-view depth offset / pose jitter): the sensor-noise part."""
    res, offs = [], []
    for K, T, depth in views:
        d = depth[::stride, ::stride]
        v, u = np.mgrid[0:depth.shape[0]:stride, 0:depth.shape[1]:stride]
        dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
        slope = (dc @ T[:3, :3].T) @ plane.normal
        h0 = plane.height(T[:3, 3][None])[0]
        ok = (d > 0) & (slope < -1e-3)
        zp = np.where(ok, -h0 / np.where(ok, slope, -1.0), 0.0)
        r = (d - zp)[ok & (np.abs(d - zp) < band)]
        if len(r) > 200:
            m = np.median(r); offs.append(m); res.append(r - m)
    r = np.concatenate(res) if res else np.zeros(0)
    return (float(1.4826 * np.median(np.abs(r))) if len(r) > 2000 else None), (float(np.sqrt(np.mean(np.square(offs)))) if offs else None)


def azimuth_gap(views, centre, plane: Plane) -> float:
    u, v = plane.basis()
    rel = np.array([T[:3, 3] - centre for _, T, _ in views])
    az = np.sort(np.arctan2(rel @ v, rel @ u))
    return float(np.degrees(np.max(np.diff(np.r_[az, az[0] + 2 * np.pi]))))


def one_scene(scene, split, gt_root: Path, root: Path, min_conf: int = 1) -> list[dict]:
    sd, cl = gt_root / split / "scans" / scene, root / "scans" / scene
    res = json.loads((cl / "result.json").read_text())
    gt = json.loads((sd / "gt.json").read_text())
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    scan = Scan(cl, poses="arkit")
    views = depth_views(scan, stride=1, min_conf=min_conf)
    owner = make_owner(pts, food)
    sigma = depth_noise_sigma(views, plane)
    sig_in, off_rms = sigma_within(views, plane)
    gti = {int(i["id"]): i for i in gt["items"]}
    rows = []
    for it in res["items"]:
        i = it["id"]; g = gti.get(i)
        if g is None:
            continue
        ip = sup.points_above(pts[food == i], min_height=0.001)
        pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
        ipi = pi.height(ip) > 0.001
        gap = azimuth_gap(views, ip.mean(0), pi)
        row = dict(scene=scene, split=split, item=i, gt_ml=g["volume_ml"], off_container=bool(g["off_container"]), n_views=len(views), gap_deg=gap,
                   sigma_mm=None if sigma is None else sigma * 1e3, sigma_in_mm=None if sig_in is None else sig_in * 1e3,
                   view_offset_rms_mm=None if off_rms is None else off_rms * 1e3, sigma_true_mm=res["sigma_true_mm"],
                   plane_ml=it["volume_envelope_ml"], gate_used=bool(it["auto"]["1.0"]["used"]), gate_why=it["auto"]["1.0"]["why"],
                   fixed={m: v for m, v in it["carve_ml_by_margin_mm"].items()})
        c = lambda m: float(carve_item_volume(ip[ipi], pi, views, owner, i, margin=m)[0])      # noqa: E731
        for k in KS:
            if sigma is not None:
                row[f"forced_k{k}_ml"] = c(max(0.001, k * sigma))
                for cap in CAPS:
                    row[f"cap{cap}_k{k}_ml"] = c(min(max(0.001, k * sigma), cap / 1000))
            if sig_in is not None:
                row[f"within_k{k}_ml"] = c(max(0.001, k * sig_in))
        rows.append(row)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path); ap.add_argument("--gt", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    split = json.loads((a.root / "split.json").read_text())
    rows = []
    for s in sorted(split):
        if not (a.root / "scans" / s / "result.json").exists():
            continue
        try:
            rows += one_scene(s, split[s], a.gt, a.root)
        except Exception:                                                  # noqa: BLE001
            print("scene fail", s); traceback.print_exc()
    a.out.write_text(json.dumps(rows, indent=1, default=float))
    print("wrote", len(rows), "rows")


if __name__ == "__main__":
    main()
