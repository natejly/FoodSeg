"""Which centre does the --volume auto azimuth-gap gate use, and does it matter on the real scans?

run_meal passes `above.mean(0)` (every fused point > 3 mm above the support: food AND room clutter) as the centre of
volume.auto_carve's largest-azimuth-gap test (gate: gap <= 210 deg). Compare with the centre of the food-labelled points and the
orbit look-at point. Read-only use of foodscan; run from the repo root with pipeline/.venv/bin/python.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from foodscan import volume as V  # noqa: E402
from foodscan.fuse import fuse  # noqa: E402
from foodscan.labels import estimate_normals, lift_for_meal  # noqa: E402
from foodscan.loader import Scan  # noqa: E402
from foodscan.run_meal import look_at  # noqa: E402
from foodscan.segment import load_masks  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from errbudget_real_run import scan_dir_for  # noqa: E402  (also builds the symlinked work dir)

out = {}
for s in ("20261017_212836_scan", "20261017_213105_scan"):
    d = scan_dir_for(s, 0)
    scan = Scan(d, poses=None)
    mesh, pcd = fuse(scan, voxel=0.0015, stride=2)
    pts = np.asarray(pcd.points)
    plane, _ = V.fit_support_plane_info(pts, up_hint=np.array([0.0, 1.0, 0.0]))
    above = V.points_above_plane(pts, plane, min_height=0.003)
    masks, meta = load_masks(d, d / "masks")
    lift = lift_for_meal(scan, masks, pts, normals=estimate_normals(pts), meta=meta, repair=True, weighting="cos+qual")
    food = pts[(lift.lift_label > 0) & (lift.lift_label < 253)]
    food = food[plane.height(food) > 0.001]
    views = V.depth_views(scan)
    r = {}
    for name, c in (("pipeline: mean of all points >3mm above plane", above.mean(0)), ("mean of food-labelled points", food.mean(0)), ("orbit look-at (nearest point to optical axes)", look_at(scan))):
        ok, why = V.auto_carve(views, 0.005, c, plane)
        r[name] = {"gate": why, "centre_height_above_plane_mm": float(plane.height(c[None])[0] * 1e3), "centre_xy_offset_from_food_cm": float(np.linalg.norm(plane.project_2d(c[None])[0] - plane.project_2d(food.mean(0)[None])[0]) * 100)}
    r["n_above"], r["n_food"], r["n_pts"] = int(len(above)), int(len(food)), int(len(pts))
    out[s] = r
    print(s, json.dumps(r, indent=1), flush=True)
(ROOT / "results/error_budget/real/gate_centre.json").write_text(json.dumps(out, indent=1))
