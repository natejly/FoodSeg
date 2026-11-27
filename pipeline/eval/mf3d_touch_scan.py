"""Multi-item MetaFood3D scans with exact per-item GT: touching pairs (+ one isolated item) on one table.

    python -m eval.mf3d_touch_scan TAR XLSX --out OUT [--n-scenes 60] [--shard K --nshards N]
    python -m eval.mf3d_touch_scan --selfcheck          # two touching boxes -> scan -> run_meal (see tests)

Each scene: item 0 and 1 touch (gap ~0.5 mm, random direction/yaw), item 2 (if any) is isolated (>= 40 mm away).
`same_name` scenes use two objects of one category (two pieces of the same food touching). Scans have the same
format as eval.mf3d_to_scan (ARKit frames, 24 orbit + overhead), gt/masks/*.png hold instance ids 1..K,
gt/masks/instances.json the oracle names, gt.json per-item mesh volume (mL), touching flags and the pair contact.
Items are flat-shaded with the mean texture colour (the lift under test only needs GT masks; SAM is not run).
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image

from eval.mf3d_to_scan import (DH, DW, FLIP, M, Renderer, camera, load_mesh, load_sheet, mesh_volume, stream_objects,
                               table_rgb, trajectory, write_scan)


def place_touching(a, b, rng, gap=0.0005, extra_yaw=True):
    """Move mesh b (in place) beside mesh a along a random direction until the closest surface points are `gap` apart."""
    if extra_yaw:
        b.rotate(o3d.geometry.get_rotation_matrix_from_xyz([0, 0, rng.uniform(0, 2 * np.pi)]), center=(0, 0, 0))
    pa = np.asarray(a.sample_points_uniformly(6000).points)
    pb0 = np.asarray(b.sample_points_uniformly(6000).points)
    from scipy.spatial import cKDTree
    tree = cKDTree(pa)
    th = rng.uniform(0, 2 * np.pi)
    d = np.array([np.cos(th), np.sin(th), 0.0])
    lo, hi = 0.0, 0.6
    for _ in range(30):                       # bisection on the separation along d: smallest s with min dist >= gap
        s = 0.5 * (lo + hi)
        dm = tree.query(pb0 + s * d)[0].min()
        lo, hi = (s, hi) if dm < gap else (lo, s)
    b.translate(hi * d)
    return d


def compose(meshes: list, rng, isolated_last: bool, iso_gap=0.04):
    """meshes[0], [1] touching; meshes[2] (if isolated_last) 40 mm clear of the pair."""
    place_touching(meshes[0], meshes[1], rng)
    if isolated_last and len(meshes) > 2:
        pair = o3d.geometry.TriangleMesh(meshes[0])
        pair += meshes[1]
        place_touching(pair, meshes[2], rng, gap=iso_gap)


class MultiRenderer(Renderer):
    """One RaycastingScene geometry per item; gt id = geometry id + 1; flat colour per item with Lambert shading."""

    def __init__(self, meshes, colors, rgb_w, rng):
        merged = o3d.geometry.TriangleMesh()
        for m in meshes:
            merged += m
        merged.triangle_uvs = o3d.utility.Vector2dVector()
        super().__init__(merged, rgb_w, rng)
        self.scene = o3d.t.geometry.RaycastingScene()
        for m in meshes:
            self.scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(m))
        self.colors = np.asarray(colors)

    def rgb(self, R, eye):
        t, tp, food, hit, d = self.cast(R, eye, self.K, self.w, self.h)
        img = np.zeros((len(t), 3))
        tab = ~food & np.isfinite(tp)
        p = eye + tp[tab, None] * d[tab]
        img[tab] = table_rgb(p[:, :2], self.rng)
        img[~food & ~tab] = 0.5
        gid = np.zeros(len(t), np.uint8)
        if food.any():
            g = hit["geometry_ids"].numpy()[food].astype(int)
            nrm = hit["primitive_normals"].numpy()[food]
            dn = d[food] / np.linalg.norm(d[food], axis=1, keepdims=True)
            shade = 0.6 + 0.4 * np.abs((nrm * dn).sum(1))
            img[food] = self.colors[g] * shade[:, None]
            gid[food] = g + 1
        img = np.clip(img + self.rng.normal(0, 0.006, img.shape), 0, 1)
        self.last_ids = gid.reshape(self.h, self.w)
        return (img.reshape(self.h, self.w, 3) * 255).astype(np.uint8), food.reshape(self.h, self.w)


def drift_walk(n, rng, trans_step=0.0015, rot_step_deg=0.1, momentum=0.6, jump_p=0.05, jump_m=(0.005, 0.01)):
    """Cumulative pose drift like the nvsynth sensor sim (momentum random walk + occasional jumps): [(dt (3,), dR (3,3))] per frame."""
    vt, vr, t, r, out = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3), []
    for _ in range(n):
        vt = momentum * vt + rng.normal(0, trans_step / np.sqrt(3), 3)      # per-step rms = trans_step (synth/lidar.py)
        vr = momentum * vr + rng.normal(0, np.radians(rot_step_deg) / np.sqrt(3), 3)
        t, r = t + vt, r + vr
        if rng.random() < jump_p:
            t = t + rng.normal(0, 1, 3) / np.sqrt(3) * rng.uniform(*jump_m)
        out.append((t.copy(), o3d.geometry.get_rotation_matrix_from_xyz(r)))
    return out


def render_multi(meshes, colors, names, out: Path, key: str, rng, rgb_w=480, depth_noise=0.002, n_orbit=24,
                 pose_noise_mm=0.0, pose_noise_deg=0.0, drift=False) -> dict:
    R_ = MultiRenderer(meshes, colors, rgb_w, rng)
    v = np.concatenate([np.asarray(m.vertices) for m in meshes])
    lo, hi = v.min(0), v.max(0)
    centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] / 2])
    dist = max(0.35, 2.7 * np.linalg.norm(hi - lo) / 2)
    frames = []
    dr = drift_walk(n_orbit + 2, np.random.default_rng(int(key[5:]) + 17)) if drift else None
    for fi, (eye, target) in enumerate(trajectory(centre, dist, rng, n_orbit)):
        R = camera(eye, target, R_.Kd)
        depth, ok = R_.depth(R, eye, depth_noise)
        rgb, _ = R_.rgb(R, eye)
        T = M @ np.r_[np.c_[R.T, eye], [[0, 0, 0, 1]]] @ FLIP
        if drift:                                   # recorded pose = true pose + cumulative drift
            T = T.copy()
            T[:3, :3] = dr[fi][1] @ T[:3, :3]
            T[:3, 3] += dr[fi][0]
        elif pose_noise_mm or pose_noise_deg:
            dR = o3d.geometry.get_rotation_matrix_from_xyz(np.radians(rng.normal(0, pose_noise_deg, 3)))
            T = T.copy()
            T[:3, :3] = dR @ T[:3, :3]
            T[:3, 3] += rng.normal(0, pose_noise_mm / 1000, 3)
        frames.append({"rgb": rgb, "depth": depth, "conf": np.where(ok, 2, 0), "mask": R_.last_ids[::2, ::2],
                       "K": R_.K, "T": T})
    info = {"source": key, "dist_m": float(dist), "n_orbit": n_orbit, "depth_noise_m": depth_noise, "rgb_width": R_.w,
            "pose_noise_mm": pose_noise_mm, "pose_noise_deg": pose_noise_deg, "up_axis": "y"}
    write_scan(out / "orbit" / key, frames, info, names[0], (R_.w, R_.h))
    (out / "orbit" / key / "gt" / "masks" / "instances.json").write_text(json.dumps(
        {str(i + 1): {"name": n, "concept_index": i, "mean_score": 1.0, "kind": "food"} for i, n in enumerate(names)}))
    xyz = np.concatenate([np.asarray(m.sample_points_uniformly(30000).points) for m in meshes])
    lab = np.concatenate([np.full(30000, k + 1) for k in range(len(meshes))])
    np.savez_compressed(out / "orbit" / key / "gt" / "points.npz", xyz=(xyz @ M[:3, :3].T).astype(np.float32), label=lab.astype(np.int16))
    return info


def mean_color(files) -> np.ndarray:
    img = next((f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png"))), None)
    if img is None:
        return np.array([0.6, 0.45, 0.3])
    import io
    return np.asarray(Image.open(io.BytesIO(files[img])).convert("RGB").resize((32, 32))).reshape(-1, 3).mean(0) / 255.0


def load_pool(tar, xlsx, per_cat=3, min_h=0.012, max_n=400):
    """[(cat, inst, mesh, colour, mesh_vol_ml)] watertight, non-bowl, >= 12 mm tall, footprint < 16 cm."""
    sheet = load_sheet(xlsx)
    pool = []
    for _, cat, inst, files in stream_objects(tar, sheet, per_cat):
        if "(bowl)" in cat.lower():
            continue
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            wt, vol = mesh_volume(mesh)
            ext = np.ptp(np.asarray(mesh.vertices), 0)
            if not wt or ext[2] < min_h or ext[:2].max() > 0.16:
                continue
            mesh.vertex_colors = o3d.utility.Vector3dVector(np.zeros((len(mesh.vertices), 3)))
            pool.append((cat, inst, mesh, mean_color(files), vol, sheet[(cat, inst.lower())]))
        except Exception:  # noqa: BLE001
            continue
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if len(pool) >= max_n:
            break
    return pool


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path)
    ap.add_argument("xlsx", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n-scenes", type=int, default=60)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rgb-width", type=int, default=480)
    ap.add_argument("--pose-noise-mm", type=float, default=0.0)
    ap.add_argument("--pose-noise-deg", type=float, default=0.0)
    ap.add_argument("--drift", action="store_true", help="nvsynth-like cumulative pose drift (~10-15 mm offsets)")
    args = ap.parse_args()
    pool = load_pool(args.tar, args.xlsx)
    print(f"pool: {len(pool)} objects", flush=True)
    rng = np.random.default_rng(args.seed)
    for s in range(args.n_scenes):
        same = s % 6 == 5                                    # every 6th scene: two pieces of one category touch
        three = not same and s % 6 != 4                      # most scenes carry a third, isolated item
        n = 3 if three else 2
        if same:
            cat = pool[rng.integers(len(pool))][0]
            cand = [i for i, p in enumerate(pool) if p[0] == cat]
            if len(cand) < 2:
                continue
            pick = list(rng.choice(cand, 2, replace=False))
        else:
            pick = [int(i) for i in rng.choice(len(pool), n, replace=False)]
        if s % args.nshards != args.shard:
            continue
        key = f"touch{s:03d}"
        if (args.out / "orbit" / key / "gt.json").exists():
            continue
        r = np.random.default_rng(1000 + s + 7919 * args.seed)
        meshes = [o3d.geometry.TriangleMesh(pool[i][2]) for i in pick]
        compose(meshes, r, three)
        names = [pool[i][0].lower().replace("_", " ").strip() for i in pick]
        info = render_multi(meshes, [pool[i][3] for i in pick], names, args.out, key, r, args.rgb_width,
                            pose_noise_mm=args.pose_noise_mm, pose_noise_deg=args.pose_noise_deg, drift=args.drift)
        items = [{"id": k + 1, "name": names[k], "cat": pool[i][0], "inst": pool[i][1], "mesh_vol_ml": pool[i][4],
                  "weight_g": pool[i][5]["weight_g"], "touching": k < 2,
                  "height_mm": float(np.ptp(np.asarray(meshes[k].vertices)[:, 2]) * 1000)} for k, i in enumerate(pick)]
        (args.out / "orbit" / key / "gt.json").write_text(json.dumps(
            {"key": key, "same_name": same, "items": items, "scan": info}, indent=1))
        print(f"[{s}] {key} {names} same={same}", flush=True)


if __name__ == "__main__":
    main()
