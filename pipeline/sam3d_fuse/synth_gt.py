"""GT mesh of one synthetic-scene item in the harness PIPELINE frame (for the oracle fusion / diagnosis of sam3d_fuse.analyze).

Frames: spec mesh (local) -> ARKit via gt.json items[].pose_arkit (= W2A @ blender local2world, scale included) -> pipeline via (X - t) @ R with
the harness result.json reg_R / reg_t (same as eval.sam3d_synth_prep.gt_support).
Local frame of the item mesh as rendered (synth/render.py 2195-2240):
  npz meshes (procedural pieces / MPM / toppings): mesh as stored (matrix_world of the settled item = pose_arkit);
  obj (nv3d) meshes: Blender importer up Y / forward -Z -> Z up, (x, y, z) -> (x, -z, y), then for dynamic items the origin is set to the
  centre of volume (mesh coords move by -c_local), so local = conv(V) - centre_of_volume(conv(V)).
Leafy items (cloth sheets) are not given a GT mesh (the solid GT of a thin sheet is the thickened sheet, not this mesh).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree


def _load_local(it: dict, specdir: Path):
    p = Path(it["mesh"])
    if not p.is_absolute():
        p = specdir / p
    if it["fmt"] == "npz":
        z = np.load(p)
        return np.asarray(z["V"], float), np.asarray(z["F"], np.int64), False
    m = trimesh.load(str(p), force="mesh", process=False, skip_materials=True)
    m.merge_vertices()
    V = np.asarray(m.vertices, float)
    V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)               # OBJ y-up / -z forward -> z up (Blender importer)
    return V, np.asarray(m.faces, np.int64), True


def build_gt(scan_raw: Path, specdir: Path, item_id: int, reg_R, reg_t, gt_ml: float | None = None, allow_open: bool = False):
    """-> (gt dict for analyze() or None, info dict). scan_raw = raw scan dir (gt.json, gt/points.npz, gt/underside.npz)."""
    gj = json.loads((scan_raw / "gt.json").read_text())
    git = {int(g["id"]): g for g in gj["items"]}[int(item_id)]
    spec = {int(s["id"]): s for s in json.loads((specdir / "spec.json").read_text())["items"]}[int(item_id)]
    info = {"mesh_src": spec.get("mesh"), "fmt": spec.get("fmt")}
    if spec.get("cloth") or git["source"] == "procedural_leaves":
        info["skip"] = "leaf"
        return None, info
    V, F, is_obj = _load_local(spec, specdir)
    if is_obj and spec.get("dynamic") and spec.get("matrix_world") is None:
        tm = trimesh.Trimesh(V, F, process=False)
        V = V - (tm.center_mass if tm.is_watertight else tm.centroid)
    P = np.asarray(git["pose_arkit"], float)
    Vw = V @ P[:3, :3].T + P[:3, 3]
    R, t = np.asarray(reg_R, float), np.asarray(reg_t, float)
    Vp = (Vw - t) @ R
    mesh = trimesh.Trimesh(Vp, F, process=False)
    info["watertight"] = bool(mesh.is_watertight)
    info["mesh_ml"] = float(abs(mesh.volume) * 1e6) if mesh.is_watertight else None
    if not mesh.is_watertight and not allow_open:
        info["skip"] = "not_watertight"
        return None, info
    z = np.load(scan_raw / "gt/points.npz")
    sel = z["label"] == int(item_id)
    X = (z["xyz"][sel].astype(float) - t) @ R
    info["n_surf"] = int(len(X))
    hidden = None
    up = scan_raw / "gt/underside.npz"
    if up.exists() and f"hidden_{item_id}" in np.load(up).files:
        A = np.array(gj["world_to_arkit"])
        H = np.load(up)[f"hidden_{item_id}"].astype(float)
        H = ((H @ A[:3, :3].T + A[:3, 3]) - t) @ R
        if len(H):
            hidden = cKDTree(H).query(X)[0] < 5e-4
    vol = None if gt_ml is None else float(gt_ml) * 1e-6
    return {"mesh": mesh, "vol_m3": vol, "surf": X, "hidden": hidden}, info


def check(gt: dict, n_samples: int = 20000) -> dict:
    """Placement check: median / p90 nearest distance of the labelled GT points to the mesh surface (mm), mesh volume vs the stored GT volume."""
    S = np.asarray(trimesh.sample.sample_surface(gt["mesh"], n_samples, seed=0)[0])
    d = cKDTree(S).query(gt["surf"])[0] * 1e3
    d2 = cKDTree(gt["surf"]).query(S)[0] * 1e3
    return {"nn_med_mm": float(np.median(d)), "nn_p90_mm": float(np.percentile(d, 90)), "rev_med_mm": float(np.median(d2)),
            "mesh_ml": float(abs(gt["mesh"].volume) * 1e6)}
