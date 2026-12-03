"""splatfuse: cameras and renders from a fitted splat (stages B and C).

  look_at_cv / novel_views   OpenCV camera-to-world poses around the dish (top-down, 45 deg obliques, a 30 deg ring) for novel-view renders.
  render_native              native-resolution renders composited over a plain background.
  gaussian_labels            3D instance label of every Gaussian = label of the nearest lifted LiDAR point (<= 4 mm), 0 otherwise.
  write_s24_scans            for stage B arm S24: per scene a scan-like dir whose rgb/ holds the splat renders of the original 24 viewpoints (so eval.samlift_dump runs on it unchanged).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from eval import splat_core as S


def look_at_cv(eye, target, up_hint=(0.0, 1.0, 0.0)) -> np.ndarray:
    """OpenCV camera-to-world (x right, y down, z forward) of a camera at `eye` looking at `target`; `up_hint` = world up (ARKit: +y)."""
    eye, target, up = np.asarray(eye, float), np.asarray(target, float), np.asarray(up_hint, float)
    z = target - eye
    z /= np.linalg.norm(z)
    down = -up + (up @ z) * z
    y = down / np.linalg.norm(down)
    x = np.cross(y, z)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, eye
    return T


def orbit_pose(centre, elev_deg: float, az_deg: float, dist: float) -> np.ndarray:
    e, a = np.deg2rad(elev_deg), np.deg2rad(az_deg)
    d = np.array([np.cos(e) * np.sin(a), np.sin(e), np.cos(e) * np.cos(a)])
    eye = np.asarray(centre, float) + dist * d
    # at (near) the pole the world up is degenerate: use the horizontal direction opposite to the azimuth as the image-up hint
    up = (0.0, 1.0, 0.0) if elev_deg < 80 else (-np.sin(a), 0.0, -np.cos(a))
    return look_at_cv(eye, centre, up)


def novel_views(centre, which: str = "n13") -> list[dict]:
    """The declared novel-view sets (docs/SPLAT_FUSION.md section 3): n3 = P5's views (top-down, 45 deg at azimuth 0 and 180), n13 = top-down + 45 deg x 4 azimuths + a 30 deg ring of 8, canon = one 45 deg view.
    Distances: 0.45 m top-down, 0.40 m oblique, aimed at the dish centre."""
    v = [{"name": "top", "elev": 90.0, "az": 0.0, "dist": 0.45}]
    if which == "n3":
        v += [{"name": "o45_0", "elev": 45.0, "az": 0.0, "dist": 0.40}, {"name": "o45_180", "elev": 45.0, "az": 180.0, "dist": 0.40}]
    elif which == "n13":
        v += [{"name": f"o45_{a}", "elev": 45.0, "az": float(a), "dist": 0.40} for a in (0, 90, 180, 270)]
        v += [{"name": f"r30_{a}", "elev": 30.0, "az": float(a), "dist": 0.40} for a in range(0, 360, 45)]
    elif which != "top":
        raise ValueError(which)
    for x in v:
        x["T_cv"] = orbit_pose(centre, x["elev"], x["az"], x["dist"])
    return v


def render_native(spl: S.Splat, T_cv: np.ndarray, K: np.ndarray, size: tuple, bg: float = 1.0, mode: str = "RGB+ED", chunk: int = 2) -> dict:
    """Renders (n cameras) composited over a uniform background.  -> rgb (n,h,w,3) uint8, alpha (n,h,w) float32, depth (n,h,w) float32 (0 where alpha < 0.5)."""
    rgbs, als, deps = [], [], []
    for i in range(0, len(T_cv), chunk):
        r = spl.render(T_cv[i:i + chunk], K[i:i + chunk], size, mode=mode)
        a = r["alpha"].cpu().numpy()
        img = r["rgb"].cpu().numpy() + (1.0 - a[..., None]) * bg
        rgbs.append((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
        als.append(a.astype(np.float32))
        d = r["depth"].cpu().numpy() if "depth" in r else np.zeros_like(a)
        deps.append((d * (a > 0.5)).astype(np.float32))
    return {"rgb": np.concatenate(rgbs), "alpha": np.concatenate(als), "depth": np.concatenate(deps)}


def gaussian_labels(means: np.ndarray, cloud_xyz: np.ndarray, cloud_label: np.ndarray, tol: float = 0.004, return_dist: bool = False):
    """Per Gaussian: the label of the nearest cloud point when within `tol`, else 0.  (cloud labels: GT item id / SAM lift label, 0 = none.)  return_dist=True also returns the label of the nearest
    point at ANY distance and that distance (used to keep leftover halo Gaussians of neighbours out of the dish context)."""
    from scipy.spatial import cKDTree
    d, j = cKDTree(np.asarray(cloud_xyz, np.float64)).query(np.asarray(means, np.float64))
    lab_near = np.where(d <= tol, np.asarray(cloud_label)[j], 0).astype(np.int32)
    if return_dist:
        return lab_near, np.asarray(cloud_label)[j].astype(np.int32), d
    return lab_near


def save_jpg(path: Path, rgb: np.ndarray, quality: int = 95) -> None:
    from PIL import Image
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(path, quality=quality)


def load_production(splat_dir: Path, scene: str, device: str = "cuda") -> tuple[S.Splat, dict]:
    p = Path(splat_dir) / f"{scene}.splat.npz"
    spl = S.Splat.load(p, device)
    return spl, spl.meta(p)


def scene_cameras(scan_dir: Path, poses: np.ndarray, positions: list[int]) -> tuple[np.ndarray, np.ndarray, tuple]:
    """(T_cv (n,4,4), K (n,3,3) for the full-resolution RGB, (w, h)) of the given frame positions."""
    v = S.load_views(scan_dir, poses, positions)
    return v.T_cv, v.K, v.rgb_size


def write_s24_scan(spl: S.Splat, scan_dir: Path, poses: np.ndarray, out_dir: Path, quality: int = 95) -> dict:
    """Render the original viewpoints at native resolution into out_dir/rgb/<index>.jpg and link the scan's gt/ (the dump needs gt/masks/instances.json for the prompt names)."""
    sd = Path(scan_dir)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    pos = list(range(len(rows)))
    T, K, size = scene_cameras(sd, poses, pos)
    r = render_native(spl, T, K, size)
    for k, row in enumerate(rows):
        save_jpg(out_dir / "rgb" / f"{int(row['index']):06d}.jpg", r["rgb"][k], quality)
    g = out_dir / "gt"
    if not g.exists() and not g.is_symlink():
        os.symlink(sd / "gt", g)
    (out_dir / "frames.jsonl").write_bytes((sd / "frames.jsonl").read_bytes())
    return {"n": len(rows), "alpha_mean": float(r["alpha"].mean())}
