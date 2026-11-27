"""Render MetaFood3D meshes as fake ARKit scans that `python -m foodscan.run_meal` reads unchanged.

    python -m eval.mf3d_to_scan TAR XLSX --out OUT [--shard K --nshards N] [--limit 5]
    python -m eval.mf3d_to_scan --selfcheck          # box of known volume -> scan -> run_meal

Meshes are streamed from the tar (one object folder at a time is written to a temp dir, the archive is
never extracted), set on a table (z = 0, Z up), and rendered from a hand-held-like trajectory:
24 orbit views (elevation 30-50 deg, ~35 cm, azimuth / distance / aim jitter) + 2 overhead views.
Per scan (OUT/orbit/<cat>__<inst>/ and OUT/top1/..., top1 = the first overhead frame alone):
    meta.json, frames.jsonl (ARKit camera-to-world, +Y up / -Z forward, world Y up), rgb/NNNNNN.jpg,
    depth/NNNNNN.f32 (256x192 LE float32 m, 0 = no return, sigma --depth-noise along the ray), conf/NNNNNN.u8,
    gt/masks/NNNNNN.png + gt/masks/instances.json (food = 1; use run_meal --masks <scan>/gt/masks),
    gt.json (sheet row, mesh volume, extent, watertight, camera info).
RGB comes from the mesh texture (ray-cast triangle id + barycentric UV, no GL) over a procedural neutral
table. RGB is --rgb-width wide (default 960, 4:3; the iPad writes 1920x1440 and SAM 3 resizes to ~1000 anyway).
Selection: up to 3 objects per category (tar order) with sheet Volume >= 20 mL; `bowl` flags X(bowl) categories.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image

MIN_VOL = 20.0        # mL, same floor as mf3d_views
PER_CAT = 3
DW, DH = 256, 192     # ARKit LiDAR depth size
K1920 = (1606.9261, 956.7355, 722.2203)   # fx, cx, cy of a real scan at 1920x1440
# Z-up table world -> ARKit world (Y up): (x, y, z) -> (x, z, -y)
M = np.eye(4)
M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
FLIP = np.diag([1.0, -1.0, -1.0, 1.0])    # OpenCV camera <-> ARKit camera


# ---- mesh + camera ---------------------------------------------------------------------------

def load_mesh(obj: str, to_m: float | None = None, yup: bool = False):
    """Legacy mesh from an .obj path, centred in xy with its lowest point on the table (z = 0), in metres.
    NV-3D: to_m = the asset's scale to metres (assets_nv.jsonl), yup = Polycam OBJ axes (Y up) -> table Z up (x, -z, y)."""
    mesh = o3d.io.read_triangle_mesh(obj, enable_post_processing=False)
    v = np.asarray(mesh.vertices)
    if len(v) == 0:                                  # assimp rejects a few Polycam OBJs ("Invalid number of components")
        import trimesh
        t = trimesh.load(obj, force="mesh", process=False)
        mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(t.vertices), o3d.utility.Vector3iVector(t.faces))
        if getattr(t.visual, "uv", None) is not None:
            mesh.triangle_uvs = o3d.utility.Vector2dVector(np.asarray(t.visual.uv)[t.faces].reshape(-1, 2))
        v = np.asarray(mesh.vertices)
    if len(v) == 0:
        raise ValueError("empty mesh")
    if yup:
        mesh.vertices = o3d.utility.Vector3dVector(v[:, [0, 2, 1]] * [1, -1, 1])
        v = np.asarray(mesh.vertices)
    if to_m is not None:
        mesh.scale(to_m, center=np.zeros(3))
        v = np.asarray(mesh.vertices)
    elif np.ptp(v, 0).max() > 2.0:                   # stored in mm
        mesh.scale(1e-3, center=np.zeros(3))
        v = np.asarray(mesh.vertices)
    mesh.translate([-v[:, 0].mean(), -v[:, 1].mean(), -v[:, 2].min()])
    return mesh


def camera(eye, target, K):
    z = target - eye
    z = z / np.linalg.norm(z)
    up = np.array([0, 1.0, 0]) if abs(z[2]) > 0.99 else np.array([0, 0, 1.0])
    x = np.cross(z, up)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z])         # rows = camera axes in world (OpenCV: x right, y down, z fwd)


def trajectory(centre, dist, rng, n=24):
    """[(eye, target)] hand-held-like orbit (+2 overhead, last two). Orbit elevation sweeps 30-50 deg."""
    az0, out = rng.uniform(0, 360), []
    for k in range(n):
        az = np.radians(az0 + 360 * k / n + rng.normal(0, 3))
        el = np.radians(40 + 10 * np.sin(4 * np.pi * k / n + 1.0) + rng.normal(0, 2))
        d = dist * rng.uniform(0.96, 1.08)
        out.append((np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)]) * d, rng.normal(0, 0.01, 3)))
    for az in (0, 180):
        out.append((np.array([0.02 * np.cos(np.radians(az)), 0.02 * np.sin(np.radians(az)), 1.0]) * dist * rng.uniform(0.98, 1.05),
                    rng.normal(0, 0.005, 3)))
    return [(centre + e, centre + t) for e, t in out]


def rays(R, eye, K, w, h):
    v, u = np.mgrid[0:h, 0:w]
    d = np.stack([(u + 0.5 - K[0, 2]) / K[0, 0], (v + 0.5 - K[1, 2]) / K[1, 1], np.ones((h, w))], -1).reshape(-1, 3) @ R
    return np.c_[np.tile(eye, (len(d), 1)), d].astype(np.float32), d


def table_rgb(xy, rng):
    """Procedural neutral beige table: soft low-frequency mottling + sensor-like grain, function of table position."""
    x, y = xy[:, 0], xy[:, 1]
    low = 0.025 * np.sin(9 * x + 2.0) * np.cos(7 * y - 1.0)
    grain = rng.normal(0, 0.012, len(x))
    return np.clip(np.array([0.80, 0.77, 0.72]) + (low + grain)[:, None], 0, 1)


class Renderer:
    def __init__(self, mesh, rgb_w: int, rng, texture: np.ndarray | None = None):
        self.mesh, self.rng = mesh, rng
        self.scene = o3d.t.geometry.RaycastingScene()
        self.scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        self.tri = np.asarray(mesh.triangles)
        self.uv = np.asarray(mesh.triangle_uvs).reshape(-1, 3, 2) if mesh.has_triangle_uvs() else None
        # texture: the object's jpg (the .mtl names it with a different case on Linux, so o3d never finds it)
        self.tex = [] if self.uv is None else [texture] if texture is not None else [np.asarray(t) for t in mesh.textures]
        self.mid = np.asarray(mesh.triangle_material_ids) if len(self.tex) > 1 else None
        self.w, self.h = rgb_w, rgb_w * 3 // 4
        s = self.w / 1920
        self.K = np.array([[K1920[0] * s, 0, K1920[1] * s], [0, K1920[0] * s, K1920[2] * s], [0, 0, 1.0]])
        self.Kd = np.diag([DW / self.w, DH / self.h, 1.0]) @ self.K

    def cast(self, R, eye, K, w, h):
        r, d = rays(R, eye, K, w, h)
        hit = self.scene.cast_rays(o3d.core.Tensor(r))
        t = hit["t_hit"].numpy()
        tp = np.where(d[:, 2] < -1e-9, -eye[2] / np.minimum(d[:, 2], -1e-9), np.inf)    # table plane z = 0
        food = np.isfinite(t) & (t < tp)
        return t, tp, food, hit, d

    def depth(self, R, eye, sigma):
        t, tp, food, _, d = self.cast(R, eye, self.Kd, DW, DH)
        z = np.where(food, t, tp)                                    # z depth (d_cam.z = 1)
        ok = np.isfinite(z) & (z > 0.05)
        z = z + self.rng.normal(0, sigma, z.shape)   # sigma along z (ray ~ axis)
        z[~ok] = 0.0
        return z.reshape(DH, DW).astype(np.float32), ok.reshape(DH, DW)

    def rgb(self, R, eye):
        t, tp, food, hit, d = self.cast(R, eye, self.K, self.w, self.h)
        img = np.zeros((len(t), 3))
        tab = ~food & np.isfinite(tp)
        p = eye + tp[tab, None] * d[tab]
        img[tab] = table_rgb(p[:, :2], self.rng)
        img[~food & ~tab] = 0.5
        if food.any():
            pid, uv = hit["primitive_ids"].numpy()[food], hit["primitive_uvs"].numpy()[food]
            if self.tex:
                tuv = self.uv[pid]                                   # (n, 3, 2)
                q = (1 - uv.sum(1))[:, None] * tuv[:, 0] + uv[:, :1] * tuv[:, 1] + uv[:, 1:] * tuv[:, 2]
                col = np.zeros((len(pid), 3))
                for m, tx in enumerate(self.tex):
                    sel = np.ones(len(pid), bool) if self.mid is None else self.mid[pid] == m
                    if not sel.any():
                        continue
                    th, tw = tx.shape[:2]
                    px = np.clip((q[sel, 0] % 1.0) * (tw - 1), 0, tw - 1)
                    py = np.clip((1 - q[sel, 1] % 1.0) * (th - 1), 0, th - 1)   # v up in OBJ, image rows down
                    x0, y0 = px.astype(int), py.astype(int)
                    x1, y1 = np.minimum(x0 + 1, tw - 1), np.minimum(y0 + 1, th - 1)
                    fx, fy = (px - x0)[:, None], (py - y0)[:, None]
                    t3 = tx[..., :3].astype(np.float64) / (255.0 if tx.dtype == np.uint8 else 1.0)
                    col[sel] = ((1 - fy) * ((1 - fx) * t3[y0, x0] + fx * t3[y0, x1]) + fy * ((1 - fx) * t3[y1, x0] + fx * t3[y1, x1]))
            else:
                col = np.tile([0.65, 0.5, 0.35], (len(pid), 1))
            img[food] = col
        img = np.clip(img + self.rng.normal(0, 0.006, img.shape), 0, 1)
        return (img.reshape(self.h, self.w, 3) * 255).astype(np.uint8), food.reshape(self.h, self.w)


# ---- scan writer -----------------------------------------------------------------------------

def write_scan(out: Path, frames: list[dict], info: dict, name: str, rgb_size: tuple[int, int]) -> None:
    for sub in ("rgb", "depth", "conf", "gt/masks"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    rows = []
    for i, f in enumerate(frames):
        Image.fromarray(f["rgb"]).save(out / "rgb" / f"{i:06d}.jpg", quality=92)
        f["depth"].astype("<f4").tofile(out / "depth" / f"{i:06d}.f32")
        f["conf"].astype(np.uint8).tofile(out / "conf" / f"{i:06d}.u8")
        Image.fromarray(f["mask"]).save(out / "gt" / "masks" / f"{i:06d}.png")
        rows.append({"index": i, "timestamp": 100.0 + i / 15, "trackingState": "normal", "imageWidth": rgb_size[0],
                     "imageHeight": rgb_size[1], "depthWidth": DW, "depthHeight": DH, "exposureDuration": 1 / 60,
                     "exposureOffset": 0.0, "intrinsics": f["K"].tolist(), "transform": f["T"].tolist()})
    (out / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    (out / "meta.json").write_text(json.dumps({
        "app": "FoodScan", "cameraConvention": "ARKit: +X right, +Y up, -Z forward; transform is camera-to-world; intrinsics for full-res RGB",
        "confidenceFormat": "uint8: 0 low, 1 medium, 2 high", "depthFormat": "float32 little-endian meters, row-major, ARKit sceneDepth",
        "device": "mf3d_to_scan (simulated)", "formatVersion": 1, "savedFrames": len(frames),
        "rgbFormat": "jpeg", "synthetic": True, **info}, indent=1))
    (out / "gt" / "masks" / "instances.json").write_text(json.dumps(
        {"1": {"name": name, "concept_index": 0, "mean_score": 1.0, "kind": "food"}}))


def iphone_depth(R_, R, eye, rgb, key: str, params, frame: int):
    """iphone_v2 sensor (synth.lidar.simulate) on this frame: noise-free depth cast at RGB resolution (so the 256x192 area average gives the
    mixed edge pixels of the Blender renders), true camera-to-world in Blender axes, deterministic rng per (key, frame). Returns (depth, conf)."""
    import zlib
    from synth.lidar import simulate
    t, tp, food, _, _ = R_.cast(R, eye, R_.K, R_.w, R_.h)
    z = np.where(food, t, tp)
    z = np.where(np.isfinite(z) & (z > 0.05), z, 0.0).reshape(R_.h, R_.w).astype(np.float32)
    c2w = np.eye(4)
    c2w[:3, :3] = np.stack([R[0], -R[1], -R[2]], 1)     # Blender camera axes (x right, y up, -z forward) in the Z-up table world
    c2w[:3, 3] = eye
    rng = np.random.default_rng([zlib.crc32(key.encode()), 2, frame])
    s = simulate(z, rgb, R_.K, rng, params, c2w=c2w)
    return s["depth"], s["conf"]


def render_scan(mesh, out_root: Path, key: str, info: dict, name: str, rng, rgb_w=960, depth_noise=0.002,
                pose_noise_mm=0.0, pose_noise_deg=0.0, n_orbit=24, texture=None, noise_profile="white") -> dict:
    """Render the orbit + 2 overhead views; write OUT/orbit/<key> (all frames) and OUT/top1/<key> (first overhead)."""
    R_ = Renderer(mesh, rgb_w, rng, texture)
    v = np.asarray(mesh.vertices)
    lo, hi = v.min(0), v.max(0)
    centre = np.array([0, 0, hi[2] / 2])
    r = np.linalg.norm(hi - lo) / 2
    dist = max(0.35, 2.7 * r)                         # keep the object inside the 49 deg vertical FOV
    frames = []
    lp = None
    if noise_profile != "white":     # one sensor per scan (same sampling as synth.finalize); "white" (default) keeps the original output bit-identical
        import zlib
        from synth.lidar import LidarParams
        lp = LidarParams.for_profile(noise_profile, np.random.default_rng([zlib.crc32(key.encode()), 1]))
    for fi, (eye, target) in enumerate(trajectory(centre, dist, rng, n_orbit)):
        R = camera(eye, target, R_.Kd)
        depth, ok = R_.depth(R, eye, depth_noise)
        rgb, food = R_.rgb(R, eye)
        T = M @ np.r_[np.c_[R.T, eye], [[0, 0, 0, 1]]] @ FLIP   # true ARKit camera-to-world
        if pose_noise_mm or pose_noise_deg:               # the recorded (estimated) pose differs from the true one
            a = np.radians(rng.normal(0, pose_noise_deg, 3))
            dR = o3d.geometry.get_rotation_matrix_from_xyz(a)
            T = T.copy()
            T[:3, :3] = dR @ T[:3, :3]
            T[:3, 3] += rng.normal(0, pose_noise_mm / 1000, 3)
        conf = np.where(ok, 2, 0)
        if lp is not None:
            depth, conf = iphone_depth(R_, R, eye, rgb, key, lp, fi)
        mask = food[::2, ::2].astype(np.uint8)   # 1 = food, at half RGB res
        frames.append({"rgb": rgb, "depth": depth, "conf": conf, "mask": mask, "K": R_.K, "T": T})
    rgb_size = (R_.w, R_.h)
    info = {**info, "dist_m": float(dist), "n_orbit": n_orbit, "depth_noise_m": depth_noise, **({"noise_profile": noise_profile, "lidar_params": lp.record()} if lp is not None else {}), "rgb_width": R_.w,
            "pose_noise_mm": pose_noise_mm, "pose_noise_deg": pose_noise_deg, "up_axis": "y"}
    write_scan(out_root / "orbit" / key, frames, info, name, rgb_size)
    # fuse.py's TSDF point cloud needs voxel weight > 3 and integrates every 2nd frame, so one frame fuses to
    # nothing: top1 is the same overhead frame (identical depth/rgb/pose) x8, which equals a single frame's data.
    write_scan(out_root / "top1" / key, [frames[n_orbit]] * 8, info, name, rgb_size)
    return info


# ---- selection + sheet ----------------------------------------------------------------------

def load_sheet(xlsx: Path) -> dict:
    import openpyxl
    rows = list(openpyxl.load_workbook(xlsx, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    sheet = {}
    for r in rows[1:]:
        if r[0] and all(isinstance(r[k], (int, float)) for k in (3, 4, 8)) and r[8] > 0:
            sheet[(str(r[0]).strip(), str(r[1]).strip().lower())] = {
                "category": str(r[0]).strip(), "food_type": str(r[1]).strip(), "fndds": r[2], "weight_g": float(r[3]),
                "kcal": float(r[4]), "protein_g": float(r[5] or 0), "fat_g": float(r[6] or 0), "carb_g": float(r[7] or 0),
                "vol_gt": float(r[8])}
    return sheet


def stream_objects(tar_path: Path, sheet: dict, per_cat: int = PER_CAT):
    """Yield (idx, cat, inst, {filename: bytes}) for the selected objects, in tar order (deterministic)."""
    count, idx, cur, files = {}, 0, None, {}

    def flush():
        nonlocal idx
        if cur and any(f.lower().endswith(".obj") for f in files):
            idx += 1
            return (idx - 1, cur[0], cur[1], files)

    with tarfile.open(tar_path, "r|gz") as t:
        for m in t:
            if not m.isfile():
                continue
            parts = m.name.split("/")
            if len(parts) < 4:
                continue
            key = (parts[1], parts[2])
            if key != cur:
                r = flush()
                if r:
                    yield r
                cur, files = key, {}
                s = sheet.get((key[0], key[1].lower()))
                if s is None or s["vol_gt"] < MIN_VOL or count.get(key[0], 0) >= per_cat:
                    cur = None
                else:
                    count[key[0]] = count.get(key[0], 0) + 1
            if cur:
                files[parts[3]] = t.extractfile(m).read()
        r = flush()
        if r:
            yield r


def mesh_volume(mesh) -> tuple[bool, float]:
    """(watertight, volume mL): weld the duplicate vertices an OBJ has at every UV seam (numpy, 1 um grid), closed iff
    every edge is shared by exactly two faces, volume = |sum of signed tetrahedra|."""
    v, f = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
    _, inv = np.unique(np.round(v * 1e6).astype(np.int64), axis=0, return_inverse=True)
    f = inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    wt = bool((cnt == 2).all())
    return wt, float(abs(np.einsum("ij,ij->i", v[np.asarray(mesh.triangles)][:, 0],
                                   np.cross(v[np.asarray(mesh.triangles)][:, 1], v[np.asarray(mesh.triangles)][:, 2])).sum()) / 6 * 1e6) if wt else float("nan")


def patch_meshvol(cat, inst, files, out) -> str:
    """Recompute watertight / mesh_vol in the existing gt.json files (no re-render)."""
    key = f"{cat}__{inst}"
    if not (out / "orbit" / key / "gt.json").exists():
        return "missing"
    tmp = tempfile.mkdtemp()
    try:
        for fn, b in files.items():
            (Path(tmp) / fn).write_bytes(b)
        wt, vol = mesh_volume(load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj"))))
        for var in ("orbit", "top1"):
            p = out / var / key / "gt.json"
            g = json.loads(p.read_text())
            g.update(watertight=wt, mesh_vol=vol)
            p.with_suffix(".tmp").write_text(json.dumps(g, indent=1))
            p.with_suffix(".tmp").replace(p)          # atomic: runners may be reading gt.json
        return f"watertight={wt} vol={vol:.0f}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def process(cat, inst, files, sheet, out, args, rng) -> str:
    key = f"{cat}__{inst}"
    if (out / "orbit" / key / "gt.json").exists():
        return "skip"
    tmp = tempfile.mkdtemp()
    try:
        for fn, b in files.items():
            (Path(tmp) / fn).write_bytes(b)
        obj = next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj"))
        mesh = load_mesh(obj)
        img = next((f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png"))), None)
        texture = np.asarray(Image.open(Path(tmp) / img).convert("RGB")) if img else None
        wt, mvol = mesh_volume(mesh)
        v = np.asarray(mesh.vertices)
        gt = {**sheet[(cat, inst.lower())], "key": key, "inst": inst, "bowl": "(bowl)" in cat.lower(), "watertight": wt,
              "mesh_vol": mvol,
              "extent_cm": (100 * np.ptp(v, 0)).round(1).tolist(), "textured": texture is not None and mesh.has_triangle_uvs()}
        name = cat.lower().replace("(bowl)", "").replace("_", " ").strip()
        info = render_scan(mesh, out, key, {"source": key}, name, rng, args.rgb_width, args.depth_noise,
                           args.pose_noise_mm, args.pose_noise_deg, texture=texture, noise_profile=args.noise_profile)
        gt["scan"] = info
        for var in ("top1", "orbit"):                   # orbit last: its gt.json marks the object done
            (out / var / key / "gt.json").write_text(json.dumps(gt, indent=1))
        return "ok"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- self-check ------------------------------------------------------------------------------

def selfcheck() -> None:
    """A textured-less 10x8x5 cm box (400 mL) on the table -> scan -> run_meal with GT masks: volume within 12 %."""
    from foodscan.run_meal import run
    d = Path(tempfile.mkdtemp())
    box = o3d.geometry.TriangleMesh.create_box(0.10, 0.08, 0.05)
    box.translate([-0.05, -0.04, 0])
    box.compute_vertex_normals()
    rng = np.random.default_rng(0)
    render_scan(box, d, "box", {}, "box", rng, rgb_w=480, depth_noise=0.002)
    assert (d / "orbit/box/frames.jsonl").read_text().count("\n") == 26 and len((d / "top1/box/frames.jsonl").read_text().splitlines()) == 8
    vols = {}
    for var in ("orbit", "top1"):
        res = run(d / var / "box", masks_dir=d / var / "box/gt/masks", names=["box"], nutrition=False, poses="arkit", pose_refine=False, support_local=False, dish_surface="off", fuse_stride=2, fuse_min_conf=2)
        assert len(res["items"]) == 1, res
        vols[var] = res["items"][0]["volume_envelope_ml"]
    print("box 400 mL ->", vols)
    assert abs(vols["orbit"] - 400) < 0.12 * 400, vols
    assert abs(vols["top1"] - 400) < 0.25 * 400, vols      # one overhead frame: looser (plane closing + noise)
    shutil.rmtree(d)
    print("mf3d_to_scan self-check ok")


# ---- NutritionVerse-3D ------------------------------------------------------------------------
# 105 Polycam scans (assets_nv.jsonl, source nv3d). The OBJs are unitless; synth.assets scaled each so that its closed-mesh volume
# equals mass / table density (`to_m`), so the GT volume is mass-derived, not measured. Y-up OBJ axes.

def nv3d_gt(mesh, rec: dict) -> dict:
    """GT block for gt.json (MF3D-compatible keys). truth_src: mesh (closed after weld / trimesh hole fill) or ref (still open)."""
    import trimesh
    wt, vol = mesh_volume(mesh)
    src = "mesh" if wt else None
    voxfill = None
    if not wt:                                       # trivial hole fill
        t = trimesh.Trimesh(np.asarray(mesh.vertices), np.asarray(mesh.triangles), process=False)
        t.merge_vertices()
        trimesh.repair.fill_holes(t)
        if t.is_watertight:
            wt, vol, src = True, abs(float(t.volume)) * 1e6, "mesh_filled"
        else:
            voxfill = float(t.voxelized(float(t.extents.max()) / 200).fill().volume * 1e6)
    v = np.asarray(mesh.vertices)
    xy = v[:, :2] - v[:, :2].mean(0)
    ax = np.linalg.svd(xy, full_matrices=False)[2]
    obb = np.ptp(xy @ ax[0]) * np.ptp(xy @ ax[1]) * np.ptp(v[:, 2]) * 1e6
    ref = rec["ref_volume_ml"]
    return {"watertight": bool(wt), "mesh_vol": vol if wt else float("nan"), "truth_src": src or "ref",
            "vol_gt": vol if wt else ref, "ref_vol": ref, "voxfill_vol": voxfill, "mass_g": rec["mass_g"],
            "gt_fill": float((vol if wt else ref) / max(obb, 1e-9)), "extent_cm": (100 * np.ptp(v, 0)).round(1).tolist(),
            "extent_cm_asset": [round(100 * e, 1) for e in rec["extent_m"]]}


def nv3d_oracle_name(name: str) -> str:
    return re.sub(r"-\d+$", "", name).replace("-", " ")        # 'costco-salad-sushi-roll-3' -> 'costco salad sushi roll'


def nv3d_main(args) -> None:
    recs = [r for r in (json.loads(l) for l in args.nv3d_assets.read_text().splitlines() if l.strip()) if r["source"] == "nv3d"]
    assert all("/datasets/nv3d/" in r["path"] for r in recs), "assets not under datasets/nv3d"
    if args.list:
        for i, r in enumerate(recs):
            print(i, Path(r["path"]).parent.name)
        return
    for idx, r in enumerate(recs):
        if idx % args.nshards != args.shard or (args.limit and idx >= args.limit):
            continue
        d = Path(r["path"]).parent
        key = d.name
        if (args.out / "orbit" / key / "gt.json").exists():
            continue
        try:
            mesh = load_mesh(r["path"], to_m=r["to_m"], yup=True)
            tex = sorted(p for p in d.glob("*.jpg") if "_norm_" not in p.name and "_occl_" not in p.name)
            texture = np.asarray(Image.open(tex[0]).convert("RGB")) if tex else None
            name = nv3d_oracle_name(r["name"])
            gt = {"category": name, "food_type": r["name"], "key": key, "inst": key, "bowl": False, "source_path": r["path"],
                  "textured": texture is not None and mesh.has_triangle_uvs(), "density_g_ml": r["density_g_ml"],
                  "kcal": r["kcal"], **nv3d_gt(mesh, r)}
            info = render_scan(mesh, args.out, key, {"source": key}, name, np.random.default_rng(1000 + idx), args.rgb_width,
                               args.depth_noise, args.pose_noise_mm, args.pose_noise_deg, texture=texture,
                               noise_profile=args.noise_profile)
            gt["scan"] = info
            for var in ("top1", "orbit"):
                (args.out / var / key / "gt.json").write_text(json.dumps(gt, indent=1, default=float))
            st = "ok"
        except Exception as e:                        # noqa: BLE001
            st = f"error {e!r}"
            (args.out / "errors.log").open("a").write(f"{key}: {e!r}\n")
        print(f"[{idx}] {key}: {st}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path, nargs="?")
    ap.add_argument("xlsx", type=Path, nargs="?")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="stop after this many selected objects (smoke test)")
    ap.add_argument("--per-cat", type=int, default=PER_CAT)
    ap.add_argument("--rgb-width", type=int, default=960)
    ap.add_argument("--depth-noise", type=float, default=0.002, help="sigma along the ray, m (1-3 mm)")
    ap.add_argument("--pose-noise-mm", type=float, default=0.0, help="recorded-pose position error (default off)")
    ap.add_argument("--pose-noise-deg", type=float, default=0.0)
    ap.add_argument("--noise-profile", choices=["white", "iphone_v2"], default="white",
                    help="white = Gaussian --depth-noise (default, unchanged output); iphone_v2 = synth.lidar sensor model fitted on real iPad scans (--depth-noise ignored)")
    ap.add_argument("--nv3d-assets", type=Path, help="NutritionVerse-3D mode: assets_nv.jsonl (source nv3d rows); tar/xlsx unused")
    ap.add_argument("--keys", type=Path, default=None, help="tar mode: only render these cat__inst keys (comma / newline separated file); object order and seeds are unchanged")
    ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument("--meshvol-only", action="store_true", help="only recompute watertight/mesh_vol in existing gt.json")
    ap.add_argument("--list", action="store_true", help="print the selection and exit")
    args = ap.parse_args()
    if args.selfcheck:
        return selfcheck()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.nv3d_assets:
        return nv3d_main(args)
    sheet = load_sheet(args.xlsx)
    keep = set(args.keys.read_text().replace("\n", ",").split(",")) - {""} if args.keys else None
    n = 0
    for idx, cat, inst, files in stream_objects(args.tar, sheet, args.per_cat):
        if args.limit and idx >= args.limit:
            break
        if args.list:
            print(idx, cat, inst)
            continue
        if idx % args.nshards != args.shard:
            continue
        if keep is not None and f"{cat}__{inst}" not in keep:
            continue
        try:
            if args.meshvol_only:
                st = patch_meshvol(cat, inst, files, args.out)
                n += 1
                print(f"[{idx}] {cat}/{inst}: {st}", flush=True)
                continue
            st = process(cat, inst, files, sheet, args.out, args, np.random.default_rng(1000 + idx))
        except Exception as e:                        # noqa: BLE001
            st = f"error {e!r}"
            (args.out / "errors.log").open("a").write(f"{cat}__{inst}: {e!r}\n")
        n += 1
        print(f"[{idx}] {cat}/{inst}: {st}", flush=True)
    print(f"shard {args.shard}/{args.nshards}: {n} objects")


if __name__ == "__main__":
    main()
