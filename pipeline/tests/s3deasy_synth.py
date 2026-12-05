"""A synthetic single-item scene for the tests of eval.s3deasy_* : a sphere of known size resting on the plane y = 0, seen by cameras on a ring.

`make_scene(root, ...)` writes, under `root`:
    sTEST1/         frames.jsonl (24 frames, K for 1920 x 1440), gt.json, gt/points.npz, gt/masks/<frame>.png (1920 x 1440 label maps) + instances.json     (the scan directory of the cell)
    stock/captures/EASY_T0_ip_B_sam_stock/sTEST1/run1/   lift.npz, cloud.npz, poses.npz, run.json (with a `gt_match` record holding a canary true volume), caps.npz (a toy carve capture), masks_sam/<frame>.png  (the stock capture; DONE next to run1)
    views/          <masks>__sTEST1__i1__f<frame>.npz for the picked frames (the SAM 3D inputs)
    sam3d/          <view stem>__pm.npz (the "SAM 3D" meshes: an icosphere at a known local scale and pose, in each camera's PyTorch3D frame)
The sphere's true radius is R_TRUE (m).  Everything is exact geometry: the expected volumes are known.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

R_TRUE = 0.04
R_LOCAL, S_POSE = 0.5, 0.06                      # the mesh: radius 0.5 in its own frame, pose scale 0.06 -> world radius 0.03 (raw), extent-matched up to about R_TRUE
V_SPHERE = lambda r: 4 / 3 * np.pi * r ** 3 * 1e6      # noqa: E731  (mL)
SCENE = "sTEST1"
W, H = 960, 720
K960 = np.array([[800.0, 0.0, 480.0], [0.0, 800.0, 360.0], [0.0, 0.0, 1.0]])
V_CANARY = 123456.789
CELLTAG = "EASY_T0_ip_B_sam_stock"


def lookat_cv(pos, target) -> np.ndarray:
    """OpenCV camera-to-world (x right, y down, z forward) of a camera at `pos` looking at `target`, world up = +y."""
    pos, target = np.asarray(pos, float), np.asarray(target, float)
    fwd = (target - pos) / np.linalg.norm(target - pos)
    right = np.cross(fwd, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = right, down, fwd, pos
    return T


def ring_cameras(n=24, span_deg=360.0, elev_deg=55.0, dist=0.45, centre=(0.0, R_TRUE, 0.0)) -> list[np.ndarray]:
    c = np.asarray(centre, float)
    out = []
    for k in range(n):
        az = np.radians(span_deg * k / n)
        el = np.radians(elev_deg)
        pos = c + dist * np.array([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)])
        out.append(lookat_cv(pos, c))
    return out


def fib_sphere(n=6000, r=R_TRUE, centre=(0.0, R_TRUE, 0.0)) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    return r * np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1) + np.asarray(centre, float)


def silhouette(points: np.ndarray, T: np.ndarray, K: np.ndarray = K960) -> np.ndarray:
    """Bool (720, 960) silhouette of a convex object given by dense surface points: the filled convex hull of their projections."""
    from scipy.spatial import ConvexHull

    from eval.s3deasy_fusion import project
    u, v, z = project(points, T, K)
    ok = z > 0.05
    pts = np.stack([u[ok], v[ok]], 1)
    hull = ConvexHull(pts)
    img = Image.new("L", (W, H), 0)
    ImageDraw.Draw(img).polygon([tuple(p) for p in pts[hull.vertices]], fill=1)
    return np.array(img).astype(bool)


def sam_pose_for(T_cw: np.ndarray, centre=(0.0, R_TRUE, 0.0)) -> np.ndarray:
    """`trans` of a SAM 3D output (P3D camera frame = the OpenCV frame with x, y flipped) that puts the mesh centre at `centre` in the world."""
    cc = T_cw[:3, :3].T @ (np.asarray(centre, float) - T_cw[:3, 3])
    return cc * np.array([-1.0, -1.0, 1.0])


def toy_cap(r=R_TRUE, vox=0.002, nh=30, centre=(0.0, R_TRUE, 0.0), cid=1) -> dict:
    """A toy carve capture in the plane frame (u = x, v = z, n = y, d = 0): columns in a square around the item; survivors = every voxel from the plane up to the sphere's top in the columns inside the disc of radius r
    (the carve's un-carved volume under the item: the envelope prism, a wedge below the sphere)."""
    half = int(np.ceil((r + 0.01) / vox))
    ii, jj = np.meshgrid(np.arange(-half, half), np.arange(-half, half), indexing="ij")
    ii, jj = ii.ravel(), jj.ravel()
    uv0 = np.array([centre[0], centre[2]])
    x = uv0[0] + (ii + 0.5) * vox - centre[0]
    z = uv0[1] + (jj + 0.5) * vox - centre[2]
    rho = np.hypot(x, z)
    top = np.where(rho < r, centre[1] + np.sqrt(np.maximum(r ** 2 - rho ** 2, 0.0)), 0.0)
    hts = (np.arange(nh) + 0.5) * vox
    surv = (hts[None, :] < top[:, None]) & (rho[:, None] < r)
    cand = np.ones_like(surv)
    return {"id": cid, "vox": vox, "d": 0.0, "v_ml": float(surv.sum() * vox ** 3 * 1e6), "shape": (2 * half, 2 * half), "carve_min_votes": 1, "n_pts": 100, "m": 0, "nh": nh, "u": np.array([1.0, 0.0, 0.0]),
            "v": np.array([0.0, 0.0, 1.0]), "n": np.array([0.0, 1.0, 0.0]), "uv0": uv0, "floor_big": None, "ii": ii.astype(np.int64), "jj": jj.astype(np.int64), "cand": cand, "keep": surv[cand]}


def make_scene(root: Path, n_frames=24, picks=None, span_deg=360.0, with_caps=True, v_carve=250.0, hidden_ml=6.0) -> dict:
    root = Path(root)
    scan, cap, views, sam = root / SCENE, root / "stock" / "captures" / CELLTAG / SCENE / "run1", root / "views", root / "sam3d"
    for d in (scan / "gt" / "masks", cap / "masks_sam", views, sam):
        d.mkdir(parents=True, exist_ok=True)
    Ts = ring_cameras(n_frames, span_deg)
    surf = fib_sphere()
    sil = [silhouette(surf, T) for T in Ts]
    Kfull = K960 * 2.0
    Kfull[2, 2] = 1.0
    with open(scan / "frames.jsonl", "w") as fh:
        for k, T in enumerate(Ts):
            fh.write(json.dumps({"index": k, "trackingState": "normal", "imageWidth": 1920, "imageHeight": 1440, "intrinsics": Kfull.tolist(), "transform": (T @ np.diag([1.0, -1.0, -1.0, 1.0])).tolist()}) + "\n")
    for k, m in enumerate(sil):
        lab = m.astype(np.uint8)
        Image.fromarray(np.kron(lab, np.ones((2, 2), np.uint8))).save(scan / "gt" / "masks" / f"{k:06d}.png")           # 1920 x 1440 like the real GT masks
        Image.fromarray(lab).save(cap / "masks_sam" / f"{k:06d}.png")
    (scan / "gt" / "masks" / "instances.json").write_text(json.dumps({"1": {"name": "apple"}}))
    dish = np.stack([0.09 * np.cos(np.linspace(0, 2 * np.pi, 400)), np.full(400, 0.0), 0.09 * np.sin(np.linspace(0, 2 * np.pi, 400))], 1)
    np.savez(scan / "gt" / "points.npz", xyz=np.vstack([fib_sphere(20000), dish]).astype(np.float32), label=np.concatenate([np.full(20000, 1), np.full(400, 254)]).astype(np.int16))
    (scan / "gt.json").write_text(json.dumps({"scene_id": SCENE, "items": [{"id": 1, "name": "apple", "volume_ml": V_SPHERE(R_TRUE)}]}))
    vis = surf[surf[:, 1] > 0.002]
    np.savez(cap / "lift.npz", xyz=vis.astype(np.float32), lift_label=np.ones(len(vis), np.int16))
    np.savez(cap / "cloud.npz", xyz=vis.astype(np.float32), label=np.ones(len(vis), np.int16), n=np.array([0.0, 1.0, 0.0]), d=0.0)
    np.savez(cap / "poses.npz", index=np.arange(n_frames), T_cw=np.stack(Ts), normal=np.ones(n_frames, bool))
    (cap / "run.json").write_text(json.dumps({"kw": {}, "items": [{"id": 1, "name": "apple", "support_local": {"dish_dz_mm": 0.0}, "volume_ml": v_carve, "volume_carved_ml": v_carve, "hidden_ml": hidden_ml}],
                                               "gt_match": {"items": {"1": {"target_ml": V_CANARY}}, "gt_items": [{"id": 1, "volume_ml": V_CANARY}]}}))
    if with_caps:
        from eval import surfbias_run as SR
        SR.save_caps(cap / "caps.npz", [toy_cap()])
    (cap.parent / "DONE").write_text("{}")
    picks = list(range(0, n_frames, max(n_frames // 12, 1)))[:12] if picks is None else list(picks)
    sphere = None
    import trimesh
    sphere = trimesh.creation.icosphere(subdivisions=3, radius=R_LOCAL)
    for src in ("gt", "sam"):
        for k in picks:
            stem = f"{src}__{SCENE}__i1__f{k:06d}"
            np.savez(views / f"{stem}.npz", rgb=np.zeros((H, W, 3), np.uint8), mask=sil[k], depth=np.full((H, W), np.nan, np.float32), K=K960, T_cw=Ts[k], item_id=1, name="apple", scene=SCENE, frame=k, mask_src=src)
            np.savez(sam / f"{stem}__pm.npz", verts=np.asarray(sphere.vertices, np.float32), faces=np.asarray(sphere.faces), quat=np.array([1.0, 0.0, 0.0, 0.0], np.float32),
                     trans=sam_pose_for(Ts[k]).astype(np.float32), scale=np.array([S_POSE], np.float32), sec=1.0)
    return {"root": root, "scan": scan, "run_dir": cap, "stock": root / "stock", "views": views, "sam": sam, "picks": picks, "T": Ts, "sil": sil, "scene": SCENE, "celltag": CELLTAG}


def make_run2(sc: dict, shift: float = 0.0, v_carve: float = 240.0, hidden_ml: float = 4.0) -> Path:
    """The cell of a scene whose stock gate chose plane closing: run1 keeps its item row WITHOUT a carve volume and has no carve capture, run2 (the forced carve) carries `volume_carved_ml`, `hidden_ml`, the capture and,
    with `shift`, poses that differ from run1's by `shift` m in x (the in-run refinement is expected to be deterministic: a real run2 has shift 0)."""
    import shutil
    run1 = Path(sc["run_dir"])
    run2 = run1.parent / "run2"
    shutil.copytree(run1, run2)
    j = json.loads((run1 / "run.json").read_text())
    j1 = json.loads(json.dumps(j))
    for it in j1["items"]:
        it.pop("volume_carved_ml", None)
        it["volume_ml"] = 200.0
    (run1 / "run.json").write_text(json.dumps(j1))
    (run1 / "caps.npz").unlink()
    for it in j["items"]:
        it["volume_carved_ml"], it["hidden_ml"] = v_carve, hidden_ml
    (run2 / "run.json").write_text(json.dumps(j))
    if shift:
        z = dict(np.load(run2 / "poses.npz"))
        T = z["T_cw"].copy()
        T[:, 0, 3] += shift
        np.savez(run2 / "poses.npz", **{**z, "T_cw": T})
    return run2
