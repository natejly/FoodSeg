"""Render single-view RGB / mask / metric depth of textured meshes resting on z=0 (CPU, open3d ray casting).
    python render_views.py <assets_dir> <out_dir>        (needs assets/manifest.json from check_assets.py)

World: z up, object centred in xy, base on z=0, yaw fixed per object. Camera: OpenCV (x right, y down, z fwd).
Views: obl45 (45 deg elevation) and top (overhead). 640x480, 60 deg HFOV, 1 mm depth noise (as eval/mf3d_views.py).
Saves <out>/<name>__<view>.npz : rgb, depth_scene (object+plane), mask, K, R, eye, plus gt_ml, yaw.
"""
import json, sys
from pathlib import Path
import numpy as np, open3d as o3d, trimesh
from PIL import Image

W, H, FOV, NOISE = 640, 480, 60.0, 0.001
VIEWS = {"obl45": 45.0, "top": 90.0}


def load(obj: Path):
    sc = trimesh.load(obj, process=False)
    geoms = list(sc.geometry.values()) if isinstance(sc, trimesh.Scene) else [sc]
    V, F, UV, TID, texs = [], [], [], [], []
    off = 0
    for g in geoms:
        tp = [p for p in (obj.parent / "textured.png", obj.parent.parent / "materials/textures/texture.png") if p.exists()]
        if tp and getattr(g.visual, "uv", None) is not None:      # trimesh mis-resolves the mtl paths: pick the png ourselves
            texs.append(np.asarray(Image.open(tp[0]).convert("RGB"))); uv = np.asarray(g.visual.uv)
        else:
            texs.append(np.full((1, 1, 3), 160, np.uint8)); uv = np.zeros((len(g.vertices), 2))
        V.append(np.asarray(g.vertices)); UV.append(uv); F.append(np.asarray(g.faces) + off)
        TID.append(np.full(len(g.faces), len(texs) - 1)); off += len(g.vertices)
    return np.vstack(V), np.vstack(F), np.vstack(UV), np.concatenate(TID), texs


def tex_color(uv, tid, texs):
    out = np.zeros((len(uv), 3), np.uint8)
    for k, t in enumerate(texs):
        s = tid == k
        h, w = t.shape[:2]
        x = np.clip((uv[s, 0] % 1.0) * (w - 1), 0, w - 1).astype(int)
        y = np.clip((1 - (uv[s, 1] % 1.0)) * (h - 1), 0, h - 1).astype(int)
        out[s] = t[y, x]
    return out


def camera(eye, centre):
    f = (W / 2) / np.tan(np.radians(FOV) / 2)
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])
    z = centre - eye; z /= np.linalg.norm(z)
    up = np.array([0, 1.0, 0]) if abs(z[2]) > 0.99 else np.array([0, 0, 1.0])
    x = np.cross(z, up); x /= np.linalg.norm(x)
    return K, np.stack([x, np.cross(z, x), z])


def plane_rgb(p):                      # deterministic mottled grey table
    n = (np.sin(p[:, 0] * 90) * np.sin(p[:, 1] * 70) + np.sin(p[:, 0] * 23 + p[:, 1] * 31)) * 8
    chk = ((np.floor(p[:, 0] / 0.05) + np.floor(p[:, 1] / 0.05)) % 2) * 14
    return np.clip(125 + n + chk, 0, 255).astype(np.uint8)[:, None].repeat(3, 1)


def main(assets, out):
    assets, out = Path(assets), Path(out); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    for r in json.load(open(assets / "manifest.json")):
        if not r.get("watertight"):
            continue
        V, F, UV, TID, texs = load(assets / r["path"])
        yaw = rng.uniform(0, 2 * np.pi)
        c, s = np.cos(yaw), np.sin(yaw)
        V = V @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
        V = V - [(V[:, 0].max() + V[:, 0].min()) / 2, (V[:, 1].max() + V[:, 1].min()) / 2, V[:, 2].min()]
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.core.Tensor(V.astype(np.float32)), o3d.core.Tensor(F.astype(np.uint32)))
        centre = np.array([0, 0, V[:, 2].max() / 2])
        rad = np.linalg.norm(V - centre, axis=1).max()
        dist = rad / np.sin(np.radians(FOV / 2) * 0.55)
        v, u = np.mgrid[0:H, 0:W]
        for vn, el in VIEWS.items():
            e = np.radians(el)
            eye = centre + dist * np.array([np.cos(e), 0, np.sin(e)]) if el < 90 else centre + [0, 0, dist]
            K, R = camera(eye, centre)
            dc = np.stack([(u + .5 - K[0, 2]) / K[0, 0], (v + .5 - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1).reshape(-1, 3)
            dw = dc @ R
            hit = scene.cast_rays(o3d.core.Tensor(np.c_[np.tile(eye, (H * W, 1)), dw].astype(np.float32)))
            to = hit["t_hit"].numpy().astype(float)
            pid = hit["primitive_ids"].numpy()
            tp = np.where(dw[:, 2] < -1e-9, -eye[2] / dw[:, 2], np.inf)      # plane z=0
            isobj = np.isfinite(to) & (to < tp)
            t = np.where(isobj, to, tp)
            rgb = plane_rgb(eye + t[:, None] * dw)
            bc = hit["primitive_uvs"].numpy()
            ok = np.nonzero(isobj)[0]
            tri = F[pid[ok]]
            uvh = (UV[tri[:, 0]] * (1 - bc[ok, :1] - bc[ok, 1:]) + UV[tri[:, 1]] * bc[ok, :1] + UV[tri[:, 2]] * bc[ok, 1:])
            rgb[ok] = tex_color(uvh, TID[pid[ok]], texs)
            t = t * (1 + rng.normal(0, NOISE, t.shape) / np.maximum(t * np.linalg.norm(dw, axis=1), 1e-6))
            np.savez_compressed(out / f"{r['name']}__{vn}.npz", rgb=rgb.reshape(H, W, 3), depth=t.reshape(H, W).astype(np.float32),
                                mask=isobj.reshape(H, W), K=K, R=R, eye=eye, gt_ml=r["volume_ml"], yaw=yaw)
            Image.fromarray(rgb.reshape(H, W, 3)).save(out / f"{r['name']}__{vn}.png")
        print(r["name"], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
