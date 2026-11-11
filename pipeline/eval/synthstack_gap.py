"""Harness-vs-run_meal gap: swap ONE harness oracle / setting at a time towards what run_meal does, on the same synth scenes.

    python -m eval.synthstack_gap SCENE_DIR [...] --out ROOT [--masks-sub masks] [--variants V0,V1,...]

A lean copy of run_meal's volume path (fuse -> plane -> stock lift_for_meal on the masks -> per-item carve auto -> item_volume_result) with the harness
knobs exposed.  Every variant is a dict of knobs; V0 must reproduce the harness default (`ship_auto_ml` of posecorr_split_run / synthstack_run) and
the last emulated variant must reproduce the real run_meal RM0 run item by item (checked by the report, not assumed).
Knobs
  fs, fc   fuse stride / min_conf                    harness 1 / 1,         run_meal 2 / 2 (CONF_HIGH)
  cs, cc   carve depth_views stride / min_conf       harness 1 / 1,         run_meal (legacy) 2 / 2
  support  'gt' (GT dish top envelope, ICP-registered by GT) | 'table' (fitted table plane; run_meal without --container)
  gate     'item' (carve_plan per item at the item centre, harness) | 'food' (one scan-level gate at the food centre, run_meal `regate`)
  masks    sub-directory of the scan dir with the instance masks (GT masks downscaled, or SAM 3)
Output ROOT/<variant>/<scene>.json = [{id, name, est_ml, env_ml, used}] and ROOT/gt/<scene>.json.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import posecorr_split_run as P
from eval import sam3d_synth_prep as prep

VARIANTS = {
    "V0_harness":      dict(fs=1, fc=1, cs=1, cc=1, support="gt", gate="item"),
    "V1_fuse":         dict(fs=2, fc=2, cs=1, cc=1, support="gt", gate="item"),
    "V2_carveviews":   dict(fs=1, fc=1, cs=2, cc=2, support="gt", gate="item"),
    "V3_table":        dict(fs=1, fc=1, cs=1, cc=1, support="table", gate="item"),
    "V4_foodgate":     dict(fs=1, fc=1, cs=1, cc=1, support="gt", gate="food"),
    "C2_views":        dict(fs=2, fc=2, cs=2, cc=2, support="gt", gate="item"),
    "C3_views_table":  dict(fs=2, fc=2, cs=2, cc=2, support="table", gate="item"),
    "C4_runmeal_emu":  dict(fs=2, fc=2, cs=2, cc=2, support="table", gate="food"),
    "V6_dishfit":      dict(fs=1, fc=1, cs=1, cc=1, support="dishfit", gate="item"),
    "C5_dishfit_runmeal": dict(fs=2, fc=2, cs=2, cc=2, support="dishfit", gate="food"),
    "V5_table_views1_foodgate": dict(fs=1, fc=1, cs=1, cc=1, support="table", gate="food"),
}


def dish_support(pts, lab, plane, cell=0.002):
    """GT-free support estimate. Neither the GT masks nor the SAM 3 output carry a container class (no label 254 in the lift), so the dish is taken to be
    every fused point above the table that is not food and lies within 14 cm of the food centroid. Visible dish top envelope where seen, elsewhere inside the
    dish footprint the floor level = 10th percentile of the visible dish heights (flat plate floor under the food; a bowl floor is deeper: not modelled).
    ponytail: one level per dish, no radial profile; upgrade = robust radial fit (the bowl case)."""
    from foodscan.container import Support
    h = plane.height(pts)
    fp = plane.project_2d(pts[(lab > 0) & (lab < 252)])
    if len(fp) < 50:
        return None
    m = (lab == 0) & (h > 0.002) & (h < 0.15) & (np.linalg.norm(plane.project_2d(pts) - fp.mean(0), axis=1) < 0.14)
    if m.sum() < 500:
        return None
    uv, hd = plane.project_2d(pts[m]), h[m]
    ij = np.floor((uv - uv.min(0)) / cell).astype(np.int64)
    shape = ij.max(0) + 1
    flat = ij[:, 0] * shape[1] + ij[:, 1]
    top = np.full(shape[0] * shape[1], -np.inf)
    np.maximum.at(top, flat, hd)
    grid = np.where(np.isfinite(top), top, np.nan).reshape(shape)
    floor = float(np.percentile(hd, 10))
    c = (uv.min(0) + uv.max(0)) / 2
    R = float(np.percentile(np.linalg.norm(uv - c, axis=1), 95))
    gu, gv = np.meshgrid(np.arange(shape[0]), np.arange(shape[1]), indexing="ij")
    cen = uv.min(0) + np.stack([gu, gv], -1) * cell
    inside = np.linalg.norm(cen - c, axis=-1) <= R
    grid = np.where(np.isnan(grid) & inside, floor, grid)
    return Support(plane=plane, origin_uv=uv.min(0), cell=cell, grid=grid)


def estimate(scan, cl: Path, sd: Path, knobs: dict, masks_sub: str, cache: dict) -> list[dict]:
    from foodscan.fuse import fuse
    from foodscan.labels import estimate_normals, lift_for_meal
    from foodscan.segment import load_masks
    from foodscan.volume import (Plane, auto_carve, carve_item_volume, carve_margin, carve_plan, carve_shell_corrected_ml, crop_mesh_by_label,
                                 depth_views, fit_support_plane_info, item_volume_result, label_mesh_vertices, make_owner, mesh_prism_volume,
                                 points_above_plane)
    key = (knobs["fs"], knobs["fc"], masks_sub)
    if key not in cache:
        mesh, pcd = fuse(scan, voxel=0.0015, stride=knobs["fs"], min_conf=knobs["fc"])
        pts = np.asarray(pcd.points)
        plane, _ = fit_support_plane_info(pts, up_hint=np.array([0.0, 1.0, 0.0]))
        masks, meta = load_masks(cl, cl / masks_sub)
        lab = np.asarray(lift_for_meal(scan, masks, pts, normals=estimate_normals(pts), meta=meta, repair=True, weighting="cos").lift_label, np.int32)
        names = {int(k): v["name"] for k, v in meta.items()}
        food = np.where(lab >= 252, 0, lab)
        vl = label_mesh_vertices(mesh, pts, food, radius=0.003)
        reg = None
        z = np.load(sd / "gt/points.npz")
        above = pts[plane.height(pts) > 0.002]
        reg = prep.reg_icp(above[::3], z["xyz"].astype(float)[::3])
        cache[key] = (mesh, pts, plane, dict(lab=lab, food=food, vl=vl, names=names, reg=reg))
    mesh, pts, plane, L = cache[key]
    food, vl, names = L["food"], L["vl"], L["names"]
    sup = prep.gt_support(sd, plane, L["reg"]) if knobs["support"] == "gt" else dish_support(pts, L["lab"], plane) if knobs["support"] == "dishfit" else None
    views = depth_views(scan, stride=knobs["cs"], min_conf=knobs["cc"])
    owner = make_owner(pts, food)
    items = {}
    for i in sorted(set(food[food > 0].tolist())):
        ip = sup.points_above(pts[food == i], min_height=0.001) if sup else points_above_plane(pts[food == i], plane, min_height=0.001)
        if len(ip) < 50:
            continue
        items[i] = ip
    gate_food = None
    if knobs["gate"] == "food" and items:
        from foodscan.volume import depth_noise_sigma
        sigma = depth_noise_sigma(views, plane)
        gate_food = auto_carve(views, sigma, np.concatenate(list(items.values())).mean(0), plane)
    from scipy.spatial import cKDTree
    z = np.load(sd / "gt/points.npz")
    tG, lG = cKDTree(z["xyz"]), z["label"]
    out = []
    for i, ip in items.items():
        sub, crop = crop_mesh_by_label(mesh, vl, i, ip, min_faces=50)
        env = float(sup.mesh_prism_volume(sub) if sup else mesh_prism_volume(sub, plane))
        if sup:                                         # harness: carve plane lowered to the dish height under the item
            pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
            ipi = pi.height(ip) > 0.001
        else:
            pi, ipi = plane, np.ones(len(ip), bool)
        use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
        if gate_food is not None:
            use = gate_food[0]
        raw = float(carve_item_volume(ip[ipi], pi, views, owner, i, margin=margin)[0]) if use else None
        carved = carve_shell_corrected_ml(raw, margin * 1e3) if use else None
        r = item_volume_result(env, ip, sup or plane, names.get(i, f"item_{i}"), None, carved_ml=carved)
        dd, jj = tG.query(ip[:: max(len(ip) // 400, 1)])                  # item -> GT item: majority GT label of its points within 4 mm of a GT surface point
        gl = lG[jj][(dd < 0.004) & (lG[jj] > 0) & (lG[jj] < 252)]
        gid = int(np.bincount(gl).argmax()) if len(gl) else -1
        out.append({"id": int(i), "gt_id": gid, "gt_frac": float((gl == gid).mean()) if len(gl) else 0.0, "n_points": int(len(ip)), "name": names.get(i), "est_ml": r["volume_ml"], "env_ml": env, "used": bool(use), "sigma_mm": info["sigma_mm"], "margin_mm": info["margin_mm"]})
    return out


def run_scene(sd: Path, root: Path, variants: list[str], masks_sub: str) -> None:
    from foodscan.loader import Scan
    cl = root / "scans" / sd.name
    cl.mkdir(parents=True, exist_ok=True)
    if not (cl / "masks").exists():
        (cl / "masks").mkdir(exist_ok=True)
        from PIL import Image
        for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
            if not (cl / sub).exists():
                (cl / sub).symlink_to(sd / sub)
        for f in ("frames.jsonl", "meta.json", "gt.json"):
            (cl / f).write_bytes((sd / f).read_bytes())
        for p in (sd / "gt/masks").glob("*.png"):
            Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
        (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    scan = Scan(cl, poses="arkit")
    cache: dict = {}
    for v in variants:
        d = root / v
        d.mkdir(exist_ok=True)
        if (d / f"{sd.name}.json").exists():
            continue
        (d / f"{sd.name}.json").write_text(json.dumps(estimate(scan, cl, sd, VARIANTS[v], masks_sub, cache), default=float))
    g = root / "gt"
    g.mkdir(exist_ok=True)
    (g / f"{sd.name}.json").write_text(json.dumps({int(i["id"]): i["volume_ml"] for i in json.loads((sd / "gt.json").read_text())["items"]}))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--masks-sub", default="masks")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    a = ap.parse_args()
    for sd in a.scenes:
        t = time.time()
        try:
            run_scene(sd, a.out, a.variants.split(","), a.masks_sub)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
