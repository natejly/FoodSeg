"""MF3D plated pilot, step 5: validate generated scenes (no volume pipeline / scorer involved).

    python mf3dplate_validate.py --root S/mf3dplate/pilot --assets P/mf3dplate/assets_mf3d.jsonl --out validation.json

Per scene: frame counts; per item gt volume vs asset mesh volume x scale^3; world mesh volume (settled pose);
resting gap to the dish surface / to another item; overlap with the other items (voxels, mL and share of the
smaller item); frames in which the item has >= MIN_PX mask pixels; dish kind; off-dish / over-the-rim.
Run with PYTHONPATH=<code>/pipeline in the synth env.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from synth.collision import to_blender
from synth.geometry import container_from_json, mesh_volume

MIN_PX = 100          # mask pixels for "item visible in this frame" (the 960 x 720 RGB frame)
VOX = 0.003


def item_world_mesh(it: dict, sdir: Path):
    """Settled world-space mesh of a dropped scan (as synth.presettle.item_world_mesh; no taichi import)."""
    import trimesh
    if it["fmt"] == "npz":
        z = np.load(str(sdir / it["mesh"]))
        V, F = z["V"].astype(np.float64), z["F"].astype(np.int64)
    else:
        m = trimesh.load(it["mesh"], force="mesh", process=False, skip_materials=True)
        V, F = to_blender(np.asarray(m.vertices, np.float64), it["fmt"], it.get("up_axis", "Z")), np.asarray(m.faces, np.int64)
    if "matrix_world" in it:
        M = np.asarray(it["matrix_world"], float)
        V = V @ M[:3, :3].T + M[:3, 3]
    return V, F


def _samples(V, F, rng, spacing):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.maximum(1, np.round(area / spacing ** 2)).astype(int)
    tri = np.repeat(np.arange(len(F)), n)
    u, v = rng.random((2, len(tri)))
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    return a[tri] + u[:, None] * (b - a)[tri] + v[:, None] * (c - a)[tri]


def occupancy_scene(V, F):
    """open3d raycasting scene of the mesh welded on a 1 um grid (OBJ seam duplicates), for inside tests."""
    import open3d as o3d
    _, inv = np.unique(np.round(V * 1e6).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    Vw = np.zeros((inv.max() + 1, 3))
    Vw[inv] = V
    Fw = inv[F]
    Fw = Fw[(Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])]
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.core.Tensor(Vw.astype(np.float32)), o3d.core.Tensor(Fw.astype(np.uint32)))
    return sc


def overlap_ml(wa, wb, sa, sb, pitch=VOX):
    """Interior overlap (mL) of two closed meshes: grid points of the AABB intersection inside both."""
    import open3d as o3d
    lo = np.maximum(wa[0].min(0), wb[0].min(0))
    hi = np.minimum(wa[0].max(0), wb[0].max(0))
    if (hi <= lo).any():
        return 0.0
    g = [np.arange(l + pitch / 2, h, pitch) for l, h in zip(lo, hi)]
    if any(len(x) == 0 for x in g):
        return 0.0
    P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    ia = sa.compute_occupancy(o3d.core.Tensor(P)).numpy() > 0.5
    ib = sb.compute_occupancy(o3d.core.Tensor(P)).numpy() > 0.5
    return float((ia & ib).sum() * pitch ** 3 * 1e6)


def validate_scene(sdir: Path, odir: Path, assets: dict) -> dict:
    spec = json.loads((sdir / "spec.json").read_text())
    gt = json.loads((odir / "gt.json").read_text())
    c = container_from_json(spec["container"])
    out = {"scene": spec["scene_id"], "container_kind": gt["container"]["kind"], "style": spec.get("style"),
           "n_items": len(gt["items"]), "n_rgb": len(list((odir / "rgb").glob("*.jpg"))),
           "n_depth": len(list((odir / "depth").glob("*.f32"))), "n_masks": len(list((odir / "gt/masks").glob("*.png"))),
           "physics": spec.get("physics", {}).get("engine"), "attempts_note": gt["provenance"].get("mesh_only"), "items": [], "problems": []}
    rng = np.random.default_rng(0)
    worlds = {}
    for it in spec["items"]:
        V, F = item_world_mesh(it, sdir)
        worlds[it["id"]] = (V, F)
    # per-frame mask pixel counts
    counts = {it["id"]: [] for it in spec["items"]}
    for p in sorted((odir / "gt/masks").glob("*.png")):
        m = np.asarray(Image.open(p))
        ids, n = np.unique(m, return_counts=True)
        d = dict(zip(ids.tolist(), n.tolist()))
        for k in counts:
            counts[k].append(d.get(k, 0))
    occ = {k: occupancy_scene(*w) for k, w in worlds.items()}
    samp = {k: _samples(*w, rng, 0.002) for k, w in worlds.items()}
    from scipy.spatial import cKDTree
    trees = {k: cKDTree(p) for k, p in samp.items()}
    gitems = {g["id"]: g for g in gt["items"]}
    for it in spec["items"]:
        k = it["id"]
        V, F = worlds[k]
        a = assets[it["asset_id"]]
        g = gitems[k]
        exp = a["volume_ml"] * it["scale"] ** 3
        wv = mesh_volume(V, F) * 1e6
        r = np.hypot(V[:, 0], V[:, 1])
        dish_z = c.z_in(np.minimum(r, c.R))
        # surface samples of this item vs the dish and vs the other items
        P = samp[k]
        rp = np.hypot(P[:, 0], P[:, 1])
        gap_dish = float((P[:, 2] - np.where(rp <= c.R, c.z_in(np.minimum(rp, c.R)), 0.0)).min())
        gap_item = min([float(trees[k2].query(P)[0].min()) for k2 in worlds if k2 != k] or [np.inf])
        ov = []
        for k2 in worlds:
            if k2 > k:
                mlv = overlap_ml(worlds[k], worlds[k2], occ[k], occ[k2])
                small = min(wv, mesh_volume(*worlds[k2]) * 1e6)
                import open3d as o3d
                # penetration depth: how far the surface samples of either item lie inside the other (signed distance < 0)
                d_ab = occ[k2].compute_signed_distance(o3d.core.Tensor(samp[k].astype(np.float32))).numpy()
                d_ba = occ[k].compute_signed_distance(o3d.core.Tensor(samp[k2].astype(np.float32))).numpy()
                ov.append({"with": k2, "ml": mlv, "frac_of_smaller": mlv / max(small, 1e-9),
                           "max_depth_mm": float(max(-d_ab.min(), -d_ba.min(), 0) * 1e3)})
        cnt = np.array(counts[k])
        row = {"id": k, "name": it["name"], "asset": it["asset_id"], "scale": it["scale"], "gt_volume_ml": g["volume_ml"],
               "asset_volume_x_scale3_ml": exp, "gt_over_expected": g["volume_ml"] / exp, "world_mesh_ml": wv,
               "world_over_gt": wv / g["volume_ml"], "scene_volume_ml": g["scene_volume_ml"],
               "lowest_z_mm": float(V[:, 2].min() * 1e3), "gap_to_dish_mm": gap_dish * 1e3,
               "gap_to_nearest_item_mm": gap_item * 1e3 if np.isfinite(gap_item) else None,
               "max_radius_mm": float(r.max() * 1e3), "dish_R_mm": c.R * 1e3, "dish_H_mm": c.H * 1e3,
               "top_z_mm": float(V[:, 2].max() * 1e3), "overlaps": ov,
               "frames_visible_gt": g["frames_visible"], "frames_ge_minpx": int((cnt >= MIN_PX).sum()),
               "median_px": float(np.median(cnt)), "max_px": int(cnt.max()), "occ_selfcheck": overlap_ml(worlds[k], worlds[k], occ[k], occ[k]) / wv, "off_container": g["off_container"],
               "mass_g": g.get("mass_g"), "kcal": g.get("kcal"), "extent_cm": [round(float(e) * 100, 1) for e in (V.max(0) - V.min(0))]}
        out["items"].append(row)
        # flags
        if abs(row["gt_over_expected"] - 1) > 0.02:
            out["problems"].append(f"item {k} {it['name']}: gt volume / (asset x scale^3) = {row['gt_over_expected']:.3f}")
        if row["gap_to_dish_mm"] < -3.0:
            out["problems"].append(f"item {k} {it['name']}: sunk {-row['gap_to_dish_mm']:.1f} mm into the dish")
        if row["gap_to_dish_mm"] > 5.0 and (gap_item * 1e3 > 3.0):
            out["problems"].append(f"item {k} {it['name']}: floating, {row['gap_to_dish_mm']:.1f} mm above dish, {gap_item * 1e3:.1f} mm from nearest item")
        if row["frames_ge_minpx"] < 3:
            out["problems"].append(f"item {k} {it['name']}: >= {MIN_PX} px in only {row['frames_ge_minpx']} frames")
        if g["off_container"] or row["max_radius_mm"] > c.R * 1e3 + 1e3 * c.rim_w:
            out["problems"].append(f"item {k} {it['name']}: off the dish (max radius {row['max_radius_mm']:.0f} mm vs R {c.R * 1e3:.0f} + rim {c.rim_w * 1e3:.0f})")
        elif row["max_radius_mm"] > c.R * 1e3:
            out["problems"].append(f"item {k} {it['name']}: over the rim (max radius {row['max_radius_mm']:.0f} mm > R {c.R * 1e3:.0f})")
        if c.kind == "bowl" and row["top_z_mm"] > c.H * 1e3 + 1:
            out["notes_above_rim"] = out.get("notes_above_rim", []) + [f"item {k} {it['name']} top {row['top_z_mm']:.0f} mm vs rim {c.H * 1e3:.0f}"]
        for o in ov:
            if o["frac_of_smaller"] > 0.05 or o["max_depth_mm"] > 5:
                out["problems"].append(f"items {k}/{o['with']}: overlap {o['ml']:.1f} mL = {o['frac_of_smaller'] * 100:.0f} % of the smaller, max penetration {o['max_depth_mm']:.1f} mm")
    if out["n_rgb"] != 24 or out["n_depth"] != 24 or out["n_masks"] != 24:
        out["problems"].append(f"frames rgb {out['n_rgb']} depth {out['n_depth']} masks {out['n_masks']} (expected 24)")
    if not 2 <= len(spec["items"]) <= 4:
        out["problems"].append(f"{len(spec['items'])} items (requested 2-4)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scenes", nargs="*", default=None)
    a = ap.parse_args()
    root = Path(a.root)
    assets = {r["id"]: r for r in map(json.loads, [l for l in Path(a.assets).read_text().splitlines() if l.strip()])}
    sids = a.scenes or sorted(p.name for p in (root / "scans").iterdir() if (p / "gt.json").exists())
    res = []
    for sid in sids:
        try:
            res.append(validate_scene(root / "specs" / sid, root / "scans" / sid, assets))
        except Exception as e:  # noqa: BLE001
            res.append({"scene": sid, "problems": [f"validation crashed: {type(e).__name__}: {e}"], "items": []})
    Path(a.out).write_text(json.dumps(res, indent=1))
    for r in res:
        print(f"== {r['scene']} {r.get('container_kind')} items {r.get('n_items')} rgb {r.get('n_rgb')} depth {r.get('n_depth')}")
        for it in r["items"]:
            ovm = max([o["frac_of_smaller"] for o in it["overlaps"]] or [0])
            print(f"   {it['id']} {it['name'][:18]:18s} s {it['scale']:.2f} gt {it['gt_volume_ml']:6.1f} mL ratio {it['gt_over_expected']:.4f} "
                  f"world/gt {it['world_over_gt']:.3f} gap_dish {it['gap_to_dish_mm']:5.1f} mm gap_item {it['gap_to_nearest_item_mm'] if it['gap_to_nearest_item_mm'] is None else round(it['gap_to_nearest_item_mm'], 1)} "
                  f"rmax {it['max_radius_mm']:.0f}/{it['dish_R_mm']:.0f} frames {it['frames_ge_minpx']}/{it['frames_visible_gt']} ovl {ovm * 100:.1f}% depth {max([o['max_depth_mm'] for o in it['overlaps']] or [0]):.1f}mm")
        for p in r["problems"]:
            print("   PROBLEM:", p)


if __name__ == "__main__":
    main()
