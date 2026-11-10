"""Re-render the non-bowl watertight MF3D objects once, write one scan set per depth-noise condition.

    python -m eval.mf3d_noise_render TAR XLSX KEYS.txt OUT [--shard K --nshards N] [--rgb-width 480]

Per object the trajectory, RGB, masks and the noise-free depth are rendered once; each condition adds its own depth
noise and writes OUT/<cond>/{orbit,top1}/<key>/ (same layout as eval.mf3d_to_scan). Conditions:
    s1 s2 s3 s4   white depth noise sigma = 1..4 mm along the ray, exact poses
    ipad          iPad-like artefacts: sigma(z) = 2.5 mm x z / 0.4 m (depth dependent), edge smoothing + flying pixels at depth
                  discontinuities (> 2 cm; 3x3 blur, half the pixels additionally mixed with a random neighbour), and pose
                  jitter of 3 mm / 0.5 deg on the recorded poses.
KEYS.txt: one cat__inst key per line (the non-bowl watertight objects of the run-A set).
"""
from __future__ import annotations

import argparse
import json
import shutil
import zlib
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image
from scipy import ndimage

from eval import mf3d_to_scan as S

CONDS = {"s1": 1.0, "s2": 2.0, "s3": 3.0, "s4": 4.0, "ipad": 2.5}
ARCS = {"arc90": 18, "arc150": 14, "arc210": 10}     # ipad scan keeping the first m+1 orbit frames (15 deg apart): largest azimuth gap 90/150/210 deg, no overhead


def noisy_depth(z0, ok, cond, rng):
    """z0: noise-free z depth (DH, DW), ok: valid mask. Returns the depth image with the condition's noise."""
    sig = CONDS[cond] / 1000
    if cond == "ipad":
        z = z0 + rng.normal(0, 1, z0.shape) * sig * z0 / 0.4
        jump = (ndimage.maximum_filter(z0, 3) - ndimage.minimum_filter(z0, 3)) > 0.02
        blur = ndimage.uniform_filter(z, 3)
        shift = np.roll(z, rng.integers(-1, 2, 2), axis=(0, 1))
        z = np.where(jump, np.where(rng.random(z.shape) < 0.5, blur, shift), z)
    else:
        z = z0 + rng.normal(0, sig, z0.shape)
    z = np.where(ok, z, 0.0)
    return z.astype(np.float32)


def render_all(mesh, out: Path, key: str, info: dict, name: str, rng, rgb_w: int, texture) -> None:
    R_ = S.Renderer(mesh, rgb_w, rng, texture)
    v = np.asarray(mesh.vertices)
    lo, hi = v.min(0), v.max(0)
    centre = np.array([0, 0, hi[2] / 2])
    dist = max(0.35, 2.7 * np.linalg.norm(hi - lo) / 2)
    base = []
    for eye, target in S.trajectory(centre, dist, rng, 24):
        R = S.camera(eye, target, R_.Kd)
        z0, ok = R_.depth(R, eye, 0.0)
        rgb, food = R_.rgb(R, eye)
        T = S.M @ np.r_[np.c_[R.T, eye], [[0, 0, 0, 1]]] @ S.FLIP
        base.append((z0, ok, rgb, food, T))
    for cond in CONDS:
        crng = np.random.default_rng(zlib.crc32(f"{key}{cond}".encode()))
        frames = []
        for z0, ok, rgb, food, T in base:
            if cond == "ipad":                                     # recorded pose differs from the true one
                dR = o3d.geometry.get_rotation_matrix_from_xyz(np.radians(crng.normal(0, 0.5, 3)))
                T = T.copy()
                T[:3, :3] = dR @ T[:3, :3]
                T[:3, 3] += crng.normal(0, 0.003, 3)
            frames.append({"rgb": rgb, "depth": noisy_depth(z0, ok, cond, crng), "conf": np.where(ok, 2, 0),
                           "mask": food[::2, ::2].astype(np.uint8), "K": R_.K, "T": T})
        meta = {**info, "dist_m": float(dist), "n_orbit": 24, "noise_cond": cond, "depth_noise_m": CONDS[cond] / 1000,
                "rgb_width": R_.w, "up_axis": "y"}
        rs = (R_.w, R_.h)
        S.write_scan(out / cond / "orbit" / key, frames, meta, name, rs)
        S.write_scan(out / cond / "top1" / key, [frames[24]] * 8, meta, name, rs)
    for arc, m in ARCS.items():                                   # `frames` is the ipad scan here
        S.write_scan(out / arc / "orbit" / key, frames[:m + 1], {**meta, "noise_cond": arc}, name, rs)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path)
    ap.add_argument("xlsx", type=Path)
    ap.add_argument("keys", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--rgb-width", type=int, default=480)
    a = ap.parse_args()
    keys = {l.strip() for l in a.keys.read_text().split() if l.strip()}
    sheet = S.load_sheet(a.xlsx)
    n = 0
    for idx, cat, inst, files in S.stream_objects(a.tar, sheet):
        key = f"{cat}__{inst}"
        if key not in keys or idx % a.nshards != a.shard or (a.out / "ipad" / "orbit" / key / "gt.json").exists():
            continue
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = S.load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            img = next((f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png"))), None)
            tex = np.asarray(Image.open(Path(tmp) / img).convert("RGB")) if img else None
            wt, mvol = S.mesh_volume(mesh)
            gt = {**sheet[(cat, inst.lower())], "key": key, "inst": inst, "bowl": "(bowl)" in cat.lower(), "watertight": wt,
                  "mesh_vol": mvol}
            name = cat.lower().replace("(bowl)", "").replace("_", " ").strip()
            render_all(mesh, a.out, key, {"source": key}, name, np.random.default_rng(1000 + idx), a.rgb_width, tex)
            for cond in [*ARCS, *CONDS]:                            # ipad last: its gt.json marks the object done
                for var in ("orbit",) if cond in ARCS else ("top1", "orbit"):
                    (a.out / cond / var / key / "gt.json").write_text(json.dumps(gt, indent=1))
            n += 1
            print(f"[{idx}] {key} ok", flush=True)
        except Exception as e:                                      # noqa: BLE001
            print(f"[{idx}] {key} error {e!r}", flush=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"shard {a.shard}/{a.nshards}: {n} objects")


if __name__ == "__main__":
    main()
