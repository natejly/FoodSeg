"""Bundle builder of the name3d study (docs/NAME_3D.md).  CPU only, local or cluster.

    python -m eval.name3d_prep build --data DATA --scans SCANS --out OUT --scenes s901000,... | @file --mask-src gt|sam [--k 5] [--side 896]

DATA   = the crop-naming data dir (runs/vlm/kcalgoal/<scene>.json, main_vlm/<scene>/masks, list.txt -> scene dirs with gt/masks, gt.json); instances exactly as
         eval.cropname_crops.build_instances (sam: the stored `vlm` run's items; gt: one instance per GT item), so every arm is paired on the same instances as B0.
SCANS  = scene dirs with frames.jsonl, rgb/, depth/, conf/ (read-only; the scan mirror).
OUT/<mask_src>/<scene>/{<key>_<r>_dim.jpg, pts_<key>.npz, meta.json}

Per instance (docs/NAME_3D.md section 2):
  * point cloud: masked LiDAR depth of every view (mask eroded one depth pixel, confidence >= 1), world frame, colours from the RGB frame; <= 12000 points stored
  * metric size / shape (name3d_geom.instance_geometry) against a table plane fitted by RANSAC on the scene's depth
  * view choice: score(view) = visible mask area x unoccluded fraction x (0.5 if the mask touches the frame border); the unoccluded fraction is the share of the
    instance's 3D points (all views pooled) that the camera sees unoccluded and in the image (z-buffer test on the LiDAR depth); greedy with >= 40 deg azimuth
    separation around the instance (relaxed 40 -> 20 -> 0).  k = 5 views stored in selection order: k = 1, 3, 5 are prefixes.
  * crops: the study's `dim` rendering (blurred / darkened surroundings), same filters and margins as eval.cropname_crops.render.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

from eval import cropname_crops as CC
from eval import name3d_geom as G

MAXPTS = 12000


def render_dim(rgb: Image.Image, blur: Image.Image, m: np.ndarray, box, side: int) -> Image.Image:
    """The `dim` crop of cropname_crops.render (the blurred+darkened frame `blur` is built once per frame)."""
    w, h = rgb.size
    pb = CC.square_box(box, w, h, 0.25)
    mi = Image.fromarray((m * 255).astype(np.uint8))
    soft = mi.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
    return CC._fit(Image.composite(rgb, blur, soft).crop(pb), side)


def blur_frame(rgb: Image.Image) -> Image.Image:
    return rgb.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.35))


def load_conf(sd: Path, i: int, shape):
    p = sd / "conf" / f"{i:06d}.u8"
    return np.fromfile(p, dtype=np.uint8).reshape(shape) if p.exists() else None


def build_scene3d(data: Path, scans: Path, out: Path, scene: str, src: str, k: int = 5, side: int = 896, save_crops: bool = True,
                  override: tuple[Path, dict, Path] | None = None) -> dict:
    """override = (scan dir, {key: [mask ids]}, label-mask dir) for scans outside the study's layout (the real scans); data / scans are then unused."""
    from foodscan.loader import Scan
    if override:
        scan_dir, inst, mdir = override
    else:
        _, nfr, inst, mdir = CC.build_instances(data, scene, src)
        scan_dir = scans / scene
    scan = Scan(scan_dir, poses="arkit")
    fr = scan.frames
    size = (fr[0].rgb_size[0], fr[0].rgb_size[1])
    dsz = fr[0].depth_size
    od = out / src / scene
    od.mkdir(parents=True, exist_ok=True)
    depth = {f.index: f.depth() for f in fr}
    conf = {f.index: load_conf(scan_dir, f.index, (dsz[1], dsz[0])) for f in fr}
    labs = {f.index: np.array(Image.open(mdir / f"{f.index:06d}.png")) for f in fr if (mdir / f"{f.index:06d}.png").exists()}
    byi = {f.index: f for f in fr}
    # ---- per-frame masks of every instance (rgb resolution) and their depth-grid versions (GM0 plain, GM eroded one depth pixel)
    M, GM0, GM, AREA, BOX, BORDER = {}, {}, {}, {}, {}, {}
    for key, ids in inst.items():
        for i, lab in labs.items():
            m = CC.up_mask(lab, ids, size)
            st = CC.view_stats(None, m)
            if st is None:
                continue
            M[(key, i)] = m
            AREA[(key, i)], BOX[(key, i)], BORDER[(key, i)] = st["area"], st["box"], st["border"]
            g = G.mask_to_grid(m, dsz)
            GM0[(key, i)] = g
            ge = ndimage.binary_erosion(g, iterations=1)
            GM[(key, i)] = ge if ge.sum() >= 6 else g
    # ---- table plane from the whole scene's depth
    allp = np.concatenate([G.backproject(depth[i], byi[i].K_depth, byi[i].T_cw, sel=None, conf=conf[i])[0][::5] for i in depth])
    try:
        n, p0, pfrac = G.fit_plane(allp)
    except ValueError:
        n, p0, pfrac = np.array([0.0, 1.0, 0.0]), allp.mean(0), 0.0
    # non-food points (outside every instance mask, dilated 2 depth pixels): table / plate / bowl surface for the support height of each item
    bgp = []
    for i in (j for j in depth if j in labs):
        un = np.zeros((dsz[1], dsz[0]), bool)
        for key in inst:
            if (key, i) in GM0:
                un |= GM0[(key, i)]
        bgp.append(G.backproject(depth[i], byi[i].K_depth, byi[i].T_cw, sel=~ndimage.binary_dilation(un, iterations=2), conf=conf[i])[0][::3])
    bg_uv, bg_h = G.plane_coords(np.concatenate(bgp), n, p0)
    keepbg = bg_h < 0.12
    bg_uv, bg_h = bg_uv[keepbg], bg_h[keepbg]
    meta = {"scene": scene, "mask_src": src, "plane": {"n": n.tolist(), "p0": p0.tolist(), "inlier_frac": pfrac}, "side": side, "k": k, "instances": {}}
    rgbs, blurs = {}, {}
    # ---- per instance
    for key, ids in sorted(inst.items()):
        frames_k = sorted(i for (kk, i) in M if kk == key)
        pts, cols = [], []
        for i in frames_k:
            f = byi[i]
            P, (v, u) = G.backproject(depth[i], f.K_depth, f.T_cw, sel=GM[(key, i)], conf=conf[i])
            if len(P) == 0:
                continue
            if i not in rgbs:
                rgbs[i] = f.rgb()
            ru = np.clip(((u + 0.5) * size[0] / dsz[0]).astype(int), 0, size[0] - 1)
            rv = np.clip(((v + 0.5) * size[1] / dsz[1]).astype(int), 0, size[1] - 1)
            pts.append(P)
            cols.append(rgbs[i][rv, ru])
        rec = {"ids": [int(x) for x in ids], "n_visible_frames": len(frames_k), "views": [], "geom": None}
        if pts:
            P, C = np.concatenate(pts), np.concatenate(cols)
            keep = G.clean_points(P)
            P, C = P[keep], C[keep]
            rec["geom"] = G.instance_geometry(P, n, p0, bg_uv=bg_uv, bg_h=bg_h)
            rec["centroid"] = P.mean(0).tolist()
            sel = np.random.default_rng(0).permutation(len(P))[:MAXPTS]
            np.savez_compressed(od / f"pts_{key}.npz", xyz=P[sel].astype(np.float32), rgb=C[sel].astype(np.uint8))
            Psub = P[np.random.default_rng(1).permutation(len(P))[:1500]]
            score, az, vf = {}, {}, {}
            cen = P.mean(0)
            for i in frames_k:
                f = byi[i]
                vf[i] = G.view_visibility(Psub, f.K_depth, f.T_cw, depth[i], conf[i])
                score[i] = AREA[(key, i)] * vf[i] * (0.5 if BORDER[(key, i)] else 1.0)
                az[i] = float(G.azimuth_deg(f.T_cw[:3, 3][None], cen, n)[0])
            chosen = G.pick_views(score, az, k)
            if not chosen:                                    # all views have zero visibility: fall back to the largest masks
                chosen = G.pick_views({i: float(AREA[(key, i)]) for i in frames_k}, az, k)
            for r, i in enumerate(chosen):
                if save_crops:
                    if i not in rgbs:
                        rgbs[i] = byi[i].rgb()
                    if i not in blurs:
                        blurs[i] = blur_frame(Image.fromarray(rgbs[i]))
                    im = render_dim(Image.fromarray(rgbs[i]), blurs[i], M[(key, i)], BOX[(key, i)], side)
                    im.save(od / f"{key}_{r}_dim.jpg", quality=92)
                rec["views"].append({"frame": int(i), "area": int(AREA[(key, i)]), "vf": float(vf[i]), "border": bool(BORDER[(key, i)]),
                                     "score": float(score[i]), "az": az[i]})
            rec["all_views"] = {str(i): [int(AREA[(key, i)]), float(vf[i]), bool(BORDER[(key, i)])] for i in frames_k}
        meta["instances"][str(key)] = rec
    (od / "meta.json").write_text(json.dumps(meta, default=float))
    return meta


# the two real iPad scans (docs/REAL_CHECK.md): stored SAM 3 mask ids -> food, the same map as eval.realcheck_run.NAMES (mask ids 2 and 3 of the first scan are one sweet potato)
REAL = {"20261017_212836_scan": ("r212836", {"1": ["kiwi", [1]], "2": ["sweet potato", [2, 3]]}),
        "20261017_213105_scan": ("r213105", {"1": ["kiwi", [2]], "2": ["sweet potato", [1]]})}


def real_main(a) -> None:
    out_names = {}
    for sc in a.real_scans:
        scene, inst = REAL[sc.name]
        mdir = a.masks_from / sc.name
        mdir = mdir / "masks" if (mdir / "masks").is_dir() else mdir
        build_scene3d(Path("."), Path("."), a.out, scene, "sam", a.k, a.side, not a.no_crops,
                      override=(sc, {int(k): v[1] for k, v in inst.items()}, mdir))
        out_names[scene] = {k: v[0] for k, v in inst.items()}
        print(scene, "done", flush=True)
    (a.out / "truth_real.json").write_text(json.dumps({"sam": out_names}))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "real"])
    ap.add_argument("--data", type=Path, default=None)
    ap.add_argument("--scans", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", default=None, help="comma list or @file")
    ap.add_argument("--real-scans", type=Path, nargs="*", default=[])
    ap.add_argument("--masks-from", type=Path, default=None)
    ap.add_argument("--mask-src", default="gt", choices=["sam", "gt"])
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--side", type=int, default=896)
    ap.add_argument("--no-crops", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "real":
        return real_main(a)
    scenes = Path(a.scenes[1:]).read_text().split() if a.scenes.startswith("@") else a.scenes.split(",")
    for s in scenes:
        if (a.out / a.mask_src / s / "meta.json").exists():
            continue
        m = build_scene3d(a.data, a.scans, a.out, s, a.mask_src, a.k, a.side, not a.no_crops)
        print(s, a.mask_src, {kk: (len(v["views"]), None if v["geom"] is None else round(v["geom"]["height_cm"], 1)) for kk, v in m["instances"].items()}, flush=True)


if __name__ == "__main__":
    sys.exit(main())
