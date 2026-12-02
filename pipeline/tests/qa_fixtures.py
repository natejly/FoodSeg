"""Tiny but complete synthetic scene dirs for the QA-gate tests (same layout as synth.finalize writes).

    make_scene(root, sid="s000001", items=None, container=None, n_frames=24, size=(192, 144), faults=()) -> Path

World frame: z up, table plane z = 0, plate/bowl at the origin. Everything (rgb, masks, depth, points, amodal) is
rasterised from the SAME surface samples (z-buffer splatting + 3x3 hole filling), so geometry given through `items`
(overlapping, floating, sunk, below the table, off the plate) is rendered consistently.

items: list of {"kind": "box", "size": (x, y, z) m, "centre": (x, y, z) world m (z optional -> rests on the plate),
                "rot_z_deg": float, "name": str, "volume_ml": optional}
container: dict overriding the plate parameters ({"kind": "bowl"} gives a bowl profile).
faults (strings): missing_frame, black_frame, nan_depth, magenta_item, flat_item, no_visible_item, bad_amodal,
                  mask_seg_mismatch, truncated_depth, bad_frames_jsonl, gt_no_items.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

D_W, D_H = 256, 192
CONTAINER_ID, TABLE_ID = 254, 252
_BIG = np.iinfo(np.int64).max
LIDAR_PARAMS = {"sigma0_m": 0.001, "sigma_z2": 0.004, "z0_m": 0.3, "bias_sigma_m": 0.0012, "bias_scale_px": 25.0,
                "lateral_px": 0.0, "bleed_px": 0.0, "dark_lum": 0.06, "p_drop_dark": 0.1, "grazing_deg": 75.0,
                "p_drop_grazing": 0.0, "edge_jump_m": 0.01, "min_range_m": 0.12, "smooth_factor": 0.4,
                "noise_blur_px": 1.0, "profile": "iphone_v2"}
PLATE = {"kind": "plate", "R": 0.12, "H": 0.012, "floor": 0.004, "q": 2.0, "well_r": 0.05, "rim_w": 0.003,
         "wall": 0.003, "edge_r": 0.002, "foot_r": 0.08, "square": 0.0, "capacity_ml": 150.0,
         "color": [0.92, 0.91, 0.85], "roughness": 0.2}
BOWL = {**PLATE, "kind": "bowl", "R": 0.062, "H": 0.045, "floor": 0.006, "q": 3.8, "rim_w": 0.005, "wall": 0.004,
        "foot_r": 0.03, "capacity_ml": 200.0}
ITEM_COLOURS = [(200, 70, 55), (70, 160, 70), (210, 170, 60), (90, 90, 190)]


# ------------------------------------------------------------------------------------------------ geometry
def _profile(c, r):
    return c["floor"] + (c["H"] - c["floor"]) * (np.clip(r, 0, c["R"]) / c["R"]) ** c["q"]


def _container_samples(c, spacing=0.002):
    """Top (inner) and underside samples of the plate / bowl: xyz, normals, albedo."""
    R = c["R"]
    g = np.arange(-R, R + 1e-9, spacing)
    X, Y = np.meshgrid(g, g)
    X, Y = X.ravel(), Y.ravel()
    r = np.hypot(X, Y)
    m = r <= R
    X, Y, r = X[m], Y[m], r[m]
    f = _profile(c, r)
    df = (c["H"] - c["floor"]) * c["q"] * (np.clip(r, 1e-6, R) / R) ** (c["q"] - 1) / R
    n_top = np.stack([-df * X / np.maximum(r, 1e-6), -df * Y / np.maximum(r, 1e-6), np.ones_like(r)], 1)
    n_top /= np.linalg.norm(n_top, axis=1, keepdims=True)
    top = np.stack([X, Y, f], 1)
    under = np.stack([X, Y, np.maximum(f - c["wall"], 0.0)], 1)
    xyz = np.concatenate([top, under])
    nrm = np.concatenate([n_top, -n_top])
    col = np.array(c["color"]) * 255
    alb = np.tile(col, (len(xyz), 1)) * (0.96 + 0.04 * np.sin(120 * xyz[:, :1]) * np.cos(120 * xyz[:, 1:2]))
    rim = np.concatenate([r, r]) > R - c["rim_w"] * 3
    alb[rim] *= 0.9
    return xyz, nrm, alb


def _box_samples(size, rot_z_deg, centre, colour, spacing=0.0012, seed=0):
    sx, sy, sz = size
    rng = np.random.default_rng(seed)
    pts, nrm = [], []
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        gu = np.linspace(-size[o[0]] / 2, size[o[0]] / 2, max(2, int(np.ceil(size[o[0]] / spacing)) + 1))
        gv = np.linspace(-size[o[1]] / 2, size[o[1]] / 2, max(2, int(np.ceil(size[o[1]] / spacing)) + 1))
        U, V = np.meshgrid(gu, gv)
        for sgn in (-1, 1):
            p = np.zeros((U.size, 3))
            p[:, o[0]], p[:, o[1]], p[:, ax] = U.ravel(), V.ravel(), sgn * size[ax] / 2
            n = np.zeros_like(p)
            n[:, ax] = sgn
            pts.append(p)
            nrm.append(n)
    p, n = np.concatenate(pts), np.concatenate(nrm)
    t = np.deg2rad(rot_z_deg)
    Rz = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    world = p @ Rz.T + np.asarray(centre)
    tex = 0.85 + 0.15 * np.sin(260 * p[:, :1] + 3 * seed) * np.sin(260 * p[:, 1:2] + 260 * p[:, 2:3]) \
        + rng.normal(0, 0.05, (len(p), 1))
    return world, n @ Rz.T, np.array(colour, float) * tex, Rz


def _hash_noise(x, y):
    return np.sin(x * 190.0) * np.sin(y * 230.0) * 0.5 + np.sin(x * 47 + y * 31) * 0.5


# ------------------------------------------------------------------------------------------------ camera
def _poses(n, dist=0.4, elev_deg=45.0, sweep=1.8 * np.pi):
    el = np.deg2rad(elev_deg)
    out = []
    for az in np.linspace(0, sweep, n, endpoint=False):
        pos = dist * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        f = -pos / np.linalg.norm(pos)
        right = np.cross(f, [0, 0, 1.0])
        right /= np.linalg.norm(right)
        up = np.cross(right, f)
        T = np.eye(4)
        T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = right, up, -f, pos
        out.append(T)
    return out


def _K(w, h):
    f = 1459.3 * w / 1920.0
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])


def _min3(a):
    """3x3 minimum filter (exact on int64; scipy's goes through float)."""
    p = np.pad(a, 1, constant_values=_BIG)
    h, w = a.shape
    return np.minimum.reduce([p[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)])


def _splat(P, nrm, c2w, K, w, h, tag):
    """z-buffer splat of samples; returns (key buffer (h, w) int64 = zq << 32 | index, with 3x3 hole filling)."""
    c = (P - c2w[:3, 3]) @ c2w[:3, :3]
    z = -c[:, 2]
    zs = np.where(z > 1e-3, z, np.inf)
    iu = np.floor(K[0, 0] * c[:, 0] / zs + K[0, 2])
    iv = np.floor(K[1, 1] * -c[:, 1] / zs + K[1, 2])
    face = ((c2w[:3, 3] - P) * nrm).sum(1) > 0          # back faces never seen
    ok = (z > 1e-3) & (iu >= 0) & (iu < w) & (iv >= 0) & (iv < h) & face
    idx = np.flatnonzero(ok)
    key = np.full(h * w, _BIG, np.int64)
    if len(idx):
        pix = (iv[idx].astype(np.int64) * w + iu[idx].astype(np.int64))
        k = (np.minimum(z[idx], 4.0) * 1e6).astype(np.int64) << 32 | idx.astype(np.int64)
        order = np.argsort(-k)                           # last write = smallest key
        key[pix[order]] = k[order]
    key = key.reshape(h, w)
    for _ in range(3):                                   # fill holes from the nearest neighbour
        key = np.where(key == _BIG, _min3(key), key)
    return key


def _table(c2w, K, w, h):
    """Analytic table plane (z = 0): z-depth and world xy per pixel (inf where the ray misses)."""
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    d_cam = np.stack([(u - K[0, 2]) / K[0, 0], -(v - K[1, 2]) / K[1, 1], -np.ones_like(u)], -1)
    d = d_cam @ c2w[:3, :3].T
    with np.errstate(divide="ignore", invalid="ignore"):
        s = -c2w[2, 3] / d[..., 2]
    s = np.where((d[..., 2] < -1e-6) & (s > 0), s, np.inf)
    xy = c2w[:2, 3] + s[..., None] * d[..., :2]
    return s, xy


# ------------------------------------------------------------------------------------------------ main
def make_scene(root, sid="s000001", *, items=None, container=None, n_frames=24, size=(192, 144), faults=()) -> Path:
    faults = set(faults)
    root = Path(root)
    out = root / sid
    for s in ["rgb", "depth", "smooth_depth", "conf", "gt/masks", "gt/seg_ids", "gt/container", "gt/depth_clean",
              "gt/amodal"]:
        (out / s).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(int("".join(ch for ch in sid if ch.isdigit()) or 1))
    w, h = size
    cont = {**(BOWL if (container or {}).get("kind") == "bowl" else PLATE), **(container or {})}

    # --- world -> ARKit (as the real scenes: arkit_x = a x + b y, arkit_y = z, arkit_z = b x - a y)
    th = 0.7
    a, b = np.cos(th), np.sin(th)
    W2A = np.array([[a, b, 0, -0.12], [0, 0, 1, -0.74], [b, -a, 0, -0.51], [0, 0, 0, 1.0]])

    # --- items
    if items is None:
        items = [{"kind": "box", "size": (0.06, 0.05, 0.04), "centre": (-0.04, 0.0), "name": "red box"},
                 {"kind": "box", "size": (0.05, 0.05, 0.04), "centre": (0.045, 0.01), "rot_z_deg": 20.0,
                  "name": "green box"}]
    cxyz, cn, calb = _container_samples(cont)
    P, N, A, L = [cxyz], [cn], [calb], [np.full(len(cxyz), CONTAINER_ID)]
    recs = []
    for k, it in enumerate(items):
        iid = k + 1
        size3 = tuple(it["size"])
        cen = list(it["centre"])
        if len(cen) == 2:
            rr = float(np.hypot(*cen))
            cen.append(float(_profile(cont, rr)) + size3[2] / 2)
        rot = float(it.get("rot_z_deg", 0.0))
        p, n, alb, Rz = _box_samples(size3, rot, cen, ITEM_COLOURS[k % len(ITEM_COLOURS)], seed=iid)
        P.append(p), N.append(n), A.append(alb), L.append(np.full(len(p), iid))
        vol = float(it.get("volume_ml", np.prod(size3) * 1e6))
        local = np.eye(4)
        local[:3, :3], local[:3, 3] = Rz, cen
        recs.append({"id": iid, "name": it.get("name", f"item{iid}"), "vol": vol, "local": local,
                     "off": bool(np.hypot(cen[0], cen[1]) > cont["R"] + cont["rim_w"]), "size": size3, "cen": cen})
    P, N, A, L = np.concatenate(P), np.concatenate(N), np.concatenate(A), np.concatenate(L)
    # light shading (fixed light), baked into the albedo => consistent across frames
    shade = 0.62 + 0.38 * np.clip(N @ np.array([0.3, 0.2, 0.93]), 0, 1)
    A = A * shade[:, None]

    # --- cameras
    c2ws = _poses(n_frames)
    K, Kd = _K(w, h), _K(D_W, D_H)
    vis_any = np.zeros(len(P), bool)
    seen = np.zeros(len(recs) + 1, int)
    amodal_every = 3
    for i, T in enumerate(c2ws):
        name = f"{i:06d}"
        # rgb + seg
        key = _splat(P, N, T, K, w, h, "rgb")
        s_t, xy = _table(T, K, w, h)
        has = key != _BIG
        sidx = np.where(has, key & 0xFFFFFFFF, 0)
        zq = np.where(has, (key >> 32) / 1e6, np.inf)
        # table depth (z along the optical axis) of the plane per pixel
        z_t = _table_z(T, K, w, h)
        top = has & (zq < z_t)
        tex = 105 + 28 * _hash_noise(xy[..., 0], xy[..., 1]) + 12 * (((np.floor(xy[..., 0] / 0.03) + np.floor(xy[..., 1] / 0.03)) % 2))
        tex = np.where(np.isfinite(tex), tex, 90.0)
        rgb = np.where(top[..., None], A[sidx], tex[..., None] * np.array([1.0, 0.98, 0.95]))
        rgb = gaussian_filter(rgb, (0.7, 0.7, 0))      # soft edges (no aliased 1-px specks), then sensor noise
        rgb = rgb + rng.normal(0, 2.0, rgb.shape)
        seg = np.where(top, L[sidx], 0).astype(np.uint8)
        vis_any[np.unique(sidx[top])] = True
        if "flat_item" in faults:
            rgb[seg == 1] = (180, 60, 50)
        if "magenta_item" in faults:
            rgb[seg == 1] = (255, 0, 255)
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        if "black_frame" in faults and i == 7:
            rgb[:] = 0
        Image.fromarray(rgb).save(out / "rgb" / f"{name}.jpg", quality=95)
        food = np.where(seg >= CONTAINER_ID, 0, seg).astype(np.uint8)
        if "no_visible_item" in faults and len(recs) > 1:
            food[food == 2] = 0
            seg[seg == 2] = 0
        Image.fromarray(seg).save(out / "gt" / "seg_ids" / f"{name}.png")
        Image.fromarray(food).save(out / "gt" / "masks" / f"{name}.png")
        Image.fromarray(((seg == CONTAINER_ID) * 255).astype(np.uint8)).save(out / "gt" / "container" / f"{name}.png")
        for iid in np.unique(food):
            if iid:
                seen[iid] += 1
        # depth (256x192): z-buffer of the same samples, analytic table
        keyd = _splat(P, N, T, Kd, D_W, D_H, "depth")
        hd = keyd != _BIG
        zd = np.where(hd, (keyd >> 32) / 1e6, np.inf)
        z_td = _table_z(T, Kd, D_W, D_H)
        clean = np.minimum(zd, z_td)
        clean = np.where(np.isfinite(clean), clean, 0.0).astype("<f4")
        noisy = clean + rng.normal(0, 0.001, clean.shape).astype("<f4")
        holes = rng.random(clean.shape) < 0.003
        noisy = np.where(holes | (clean == 0), 0.0, noisy).astype("<f4")
        smooth = np.where(noisy > 0, clean + rng.normal(0, 0.0003, clean.shape), 0.0).astype("<f4")
        conf = np.where(noisy > 0, 2, 0).astype(np.uint8)
        noisy.tofile(out / "depth" / f"{name}.f32")
        smooth.tofile(out / "smooth_depth" / f"{name}.f32")
        conf.tofile(out / "conf" / f"{name}.u8")
        clean.tofile(out / "gt" / "depth_clean" / f"{name}.f32")
        # amodal: each item alone, every 3rd frame
        if i % amodal_every == 0 and recs:
            ms = []
            for r in recs:
                sel = L == r["id"]
                ka = _splat(P[sel], N[sel], T, K, w, h, "amodal")
                m = (ka != _BIG) | (food == r["id"])
                ms.append(np.packbits(m, axis=-1))
            ms = np.stack(ms).astype(np.uint8)
            if "bad_amodal" in faults and i == 0:
                ms[0] = 0
            np.savez_compressed(out / "gt" / "amodal" / f"{name}.npz", ids=np.array([r["id"] for r in recs], np.uint8),
                                masks=ms, width=np.int64(w))

    # --- frames.jsonl
    lines = []
    for i, T in enumerate(c2ws):
        lines.append(json.dumps({"index": i, "timestamp": i / 6.0, "trackingState": "normal",
                                 "intrinsics": K.tolist(), "transform": (W2A @ T).tolist(), "imageWidth": w,
                                 "imageHeight": h, "depthWidth": D_W, "depthHeight": D_H,
                                 "exposureDuration": 0.01, "exposureOffset": 0.0}))
    if "bad_frames_jsonl" in faults:
        lines[4] = '{"index": 4, "transform": [[1,0'
    (out / "frames.jsonl").write_text("\n".join(lines) + "\n")
    (out / "meta.json").write_text(json.dumps({"formatVersion": 1, "app": "synth/blenderproc", "device": "synthetic",
                                               "synthetic": True, "savedFrames": n_frames, "scene": sid, "name": sid},
                                              indent=2))

    # --- ground-truth points (ARKit frame), container, underside
    tg = np.arange(-0.3, 0.3001, 0.006)
    TX, TY = np.meshgrid(tg, tg)
    tp = np.stack([TX.ravel(), TY.ravel(), np.zeros(TX.size)], 1)
    tp = tp[np.hypot(tp[:, 0], tp[:, 1]) <= 0.3]
    allP = np.concatenate([P, tp])
    allL = np.concatenate([L, np.full(len(tp), TABLE_ID)]).astype(np.uint8)
    arkit = (allP @ W2A[:3, :3].T + W2A[:3, 3]).astype(np.float32)
    np.savez_compressed(out / "gt" / "points.npz", xyz=arkit, label=allL)
    cm = L == CONTAINER_ID
    cp = P[cm]
    np.savez_compressed(out / "gt" / "container.npz", points=cp[rng.permutation(len(cp))[:20000]],
                        name=f"synthetic_{cont['kind']}")
    ctree = cKDTree(cp[cp[:, 2] >= 0])
    under, gitems = {}, []
    for r in recs:
        m = L == r["id"]
        p = P[m]
        near = np.zeros(len(p), bool)
        cand = p[:, 2] < cont["H"] + 0.01
        if cand.any():
            near[cand] = ctree.query(p[cand], distance_upper_bound=0.003)[0] <= 0.003
        contact = (p[:, 2] <= 0.003) | near
        under[f"hidden_{r['id']}"] = p[~vis_any[m]].astype(np.float32)
        under[f"contact_{r['id']}"] = p[contact].astype(np.float32)
        pa = p @ W2A[:3, :3].T + W2A[:3, 3]
        vol = r["vol"]
        gitems.append({"id": r["id"], "name": r["name"], "category": r["name"], "source": "procedural_piece",
                       "asset_id": f"fixture_box_{r['id']}", "volume_ml": vol, "mass_g": vol * 1.0, "procedural": True,
                       "generated": False, "density_g_ml": 1.0, "mass_source": "density", "scene_volume_ml": vol,
                       "frames_visible": 0 if ("no_visible_item" in faults and r["id"] == 2) else int(seen[r["id"]]),
                       "off_container": r["off"], "pose_arkit": (W2A @ r["local"]).tolist(), "fill": None,
                       "shape": {"kind": "box", "size": list(r["size"])},
                       "visible_surface_frac": float(vis_any[m].mean()), "contact_surface_frac": float(contact.mean()),
                       "volume_envelope_ml": vol, "hull_volume_ml": vol, "envelope_ratio": 1.0,
                       "bulk_density_g_ml": 1.0, "n_gt_points": int(m.sum()),
                       "bbox_arkit": [pa.min(0).tolist(), pa.max(0).tolist()],
                       "volume_above_container_ml": 0.0, "volume_above_table_ml": vol})
    np.savez_compressed(out / "gt" / "underside.npz", **under)
    gt = {"scene_id": sid, "synthetic": True, "preset": "fixture", "distractors": [], "phone_camera": None,
          "container": cont, "table_plane_arkit": {"normal": (W2A[:3, :3] @ [0, 0, 1]).tolist(),
                                                   "point": W2A[:3, 3].tolist()},
          "world_to_arkit": W2A.tolist(), "items": [] if "gt_no_items" in faults else gitems,
          "total_volume_ml": 0.0 if "gt_no_items" in faults else float(sum(g["volume_ml"] for g in gitems)),
          "lidar_params": dict(LIDAR_PARAMS), "pose_noise": None, "render": {"spp": 1, "timing_s": {}},
          "provenance": {"seed": 0, "n_views": n_frames, "views": n_frames, "preset": "fixture",
                         "git_commit": None, "generator_version": "synth-2.2-fixture"}}
    (out / "gt.json").write_text(json.dumps(gt, indent=1))

    # --- file-level faults
    if "missing_frame" in faults:
        (out / "rgb" / "000005.jpg").unlink()
    if "nan_depth" in faults:
        np.full((D_H, D_W), np.nan, "<f4").tofile(out / "depth" / "000003.f32")
    if "truncated_depth" in faults:
        raw = (out / "depth" / "000002.f32").read_bytes()
        (out / "depth" / "000002.f32").write_bytes(raw[: len(raw) // 2])
    if "mask_seg_mismatch" in faults:
        m = np.array(Image.open(out / "gt" / "masks" / "000004.png"))
        m[:20, :20] = 1
        m[m == 2] = 1 if (m == 2).any() else 0
        Image.fromarray(m).save(out / "gt" / "masks" / "000004.png")
    return out


def _table_z(c2w, K, w, h):
    """z-depth (along the optical axis) of the table plane per pixel, inf where the ray misses."""
    s, _ = _table(c2w, K, w, h)
    u, v = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    # z-depth = s * (unit-z component): ray direction in camera frame has z = -1 (unnormalised) -> z = s
    return s


if __name__ == "__main__":
    import sys
    import tempfile
    import time
    t0 = time.time()
    d = make_scene(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp()))
    print(d, f"{time.time() - t0:.2f}s")
