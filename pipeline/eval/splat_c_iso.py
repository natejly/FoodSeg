"""splatfuse stage C: ISOLATED-item splat renders as SAM 3D input views (docs/SPLAT_FUSION.md section 4, C.1).

    python -m eval.splat_c_iso --list LIST --splats DIR --stock ROOT --views VIEWS_DIR --refit-dir DIR [--sam-lift-root RUNS] [--limit N] [--only a,b]

For every raw view `R__<scene>__i<id>__f<frame>.npz` of the plated-study recipe (eval.splat_c_raw) the same item is rendered from the SAME captured viewpoint with its neighbours removed:
  Idish  item + the dish / table Gaussians within 0.16 m of the item (no other food item), GT-mask labels (the lift of the stock rung-B run labels the Gaussians: nearest labelled point <= 6 mm; the dish context only takes Gaussians on the lifted non-food surface, <= 4 mm)
  Iitem  the item alone (same labels)
  Isam   as Idish but the item and the other food items are selected by the labels of the baseline SAM lift (P0), the SAM instance matched to the GT item by point overlap
and from one canonical oblique view (45 deg elevation, azimuth = the item's outward direction from the dish centre, 0.30 m): `<cond>__<scene>__i<id>__fcanon.npz`.
View format = the old SAM 3D input: rgb (720 x 960) uint8, mask (the item's alpha > 0.5), depth = the splat's expected depth (metres, NaN where alpha < 0.5; the context included for Idish / Isam),
K (960 x 720), T_cw (OpenCV camera-to-world of the REFINED pose in the splat frame), plane_n, plane_d, item_id, name.  The splat has never seen a held-out frame problem here: the production splat uses all 24 frames.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import splat_core as S
from eval import splat_views as V

W, H = 960, 720
CTX_R = 0.16
NONFOOD = (0, 253, 254)


def parse(stem: str):
    """`<cond>__<scene>__i<id>__f<frame>`; the raw views built by eval.splat_c_raw (first version) are named `R__R_<scene>__...` (the scratch dir name), accepted here."""
    cond, scene, item, frame = stem.split("__")
    if scene.startswith(cond + "_s"):
        scene = scene[len(cond) + 1:]
    return cond, scene, int(item[1:]), frame[1:]


def sam_to_gt_map(gt_lab: np.ndarray, gt_xyz: np.ndarray, sam_lab: np.ndarray, sam_xyz: np.ndarray, tol: float = 0.003, min_share: float = 0.5) -> dict:
    """GT item id -> SAM lift label: the SAM label carried by >= min_share of the GT item's points (nearest SAM point within tol), and the SAM instance has >= min_share of its points within tol of that GT item."""
    from scipy.spatial import cKDTree
    out = {}
    ts, tg = cKDTree(sam_xyz), cKDTree(gt_xyz)
    d, j = ts.query(gt_xyz)
    for g in np.unique(gt_lab):
        if g <= 0 or g >= 252:
            continue
        m = gt_lab == g
        lab = np.where(d[m] <= tol, sam_lab[j[m]], 0)
        lab = lab[(lab > 0) & (lab < 252)]
        if len(lab) < 0.5 * m.sum():
            continue
        vals, cnt = np.unique(lab, return_counts=True)
        l = int(vals[np.argmax(cnt)])
        if cnt.max() / m.sum() < min_share:
            continue
        pm = sam_lab == l
        dg, _ = tg.query(sam_xyz[pm])
        near = dg <= tol
        if len(near) and (near & (gt_lab[_] == g)).sum() / pm.sum() >= min_share:
            out[int(g)] = l
    return out


def render_item(spl: S.Splat, sel_item: np.ndarray, sel_ctx: np.ndarray | None, T_cv: np.ndarray, K: np.ndarray) -> dict:
    """rgb (H,W,3) uint8 over white, mask (item alpha > 0.5), depth (NaN where the rendered scene has alpha < 0.5)."""
    item = spl.subset(sel_item)
    ri = V.render_native(item, T_cv[None], K[None], (W, H))
    mask = ri["alpha"][0] > 0.5
    if sel_ctx is None:
        rgb, depth, alpha = ri["rgb"][0], ri["depth"][0], ri["alpha"][0]
    else:
        ctx = spl.subset(sel_item | sel_ctx)
        rc = V.render_native(ctx, T_cv[None], K[None], (W, H))
        rgb, depth, alpha = rc["rgb"][0], rc["depth"][0], rc["alpha"][0]
    d = np.where(alpha > 0.5, depth, np.nan).astype(np.float32)
    d[d <= 0] = np.nan
    return {"rgb": rgb, "mask": mask, "depth": d}


def context_mask(means: np.ndarray, lab_any: np.ndarray, dist: np.ndarray, centre: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Dish / table context: Gaussians lying on the lifted non-food surface (the nearest lifted point, within 4 mm, is table / clutter / container) and within CTX_R of the item centre in the table plane.
    Gaussians whose nearest lifted point is farther than 4 mm (halos and floaters of removed neighbours) are NOT context."""
    q = means - centre
    q = q - np.outer(q @ n, n)
    return np.isin(lab_any, NONFOOD) & (dist <= 0.004) & (np.linalg.norm(q, axis=1) < CTX_R)


def run_scene(sd: Path, splat_dir: Path, stock: Path, views: Path, poses: np.ndarray, sam_lift: Path | None, conds: tuple) -> dict:
    spl, meta = V.load_production(splat_dir, sd.name)
    means = spl.means.detach().cpu().numpy().astype(np.float64)
    z = np.load(stock / "stock/B/segbench" / f"{sd.name}.lift.npz")
    gxyz, glab = z["xyz"].astype(np.float64), z["lift_label"]
    lab_gt, any_gt, d_gt = V.gaussian_labels(means, gxyz, glab, tol=0.006, return_dist=True)
    lab_sam, any_sam, d_sam, smap = None, None, None, {}
    if "Isam" in conds and sam_lift is not None and (sam_lift / f"{sd.name}.lift.npz").exists():
        zs = np.load(sam_lift / f"{sd.name}.lift.npz", allow_pickle=True)
        sxyz, slab = zs["xyz"].astype(np.float64), zs["lift_label"]
        smap = sam_to_gt_map(glab, gxyz, slab, sxyz)
        lab_sam, any_sam, d_sam = V.gaussian_labels(means, sxyz, slab, tol=0.006, return_dist=True)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    pos_of = {int(r["index"]): k for k, r in enumerate(rows)}
    food = (glab > 0) & (glab < 252)
    dish_c = gxyz[food].mean(0)
    done = {"n_views": 0, "n_canon": 0, "no_sam_label": []}
    for vf in sorted(list(views.glob(f"R__{sd.name}__i*__f*.npz")) + list(views.glob(f"R__R_{sd.name}__i*__f*.npz"))):
        _, scene, iid, frame = parse(vf.stem)
        if frame == "canon":
            continue
        d = np.load(vf, allow_pickle=True)
        K, n, pd_, name = d["K"].astype(np.float64), d["plane_n"].astype(float), float(d["plane_d"]), str(d["name"])
        T = poses[pos_of[int(frame)]] @ S.C.CV
        item_pts = gxyz[glab == iid]
        centre = item_pts.mean(0)
        # canonical oblique view: outward direction from the dish centre, in the world x-z plane (ARKit y up)
        out = centre - dish_c
        az = float(np.degrees(np.arctan2(out[0], out[2]))) if np.hypot(out[0], out[2]) > 0.015 else 0.0
        Tc = V.orbit_pose(centre, 45.0, az, 0.30)
        for cond in conds:
            if cond == "Isam":
                if lab_sam is None or iid not in smap:
                    done["no_sam_label"].append(iid)
                    continue
                labs, lany, ldist, item_id = lab_sam, any_sam, d_sam, smap[iid]
            else:
                labs, lany, ldist, item_id = lab_gt, any_gt, d_gt, iid
            sel = labs == item_id
            if sel.sum() < 20:
                continue
            ctx = None if cond == "Iitem" else context_mask(means, lany, ldist, centre, n)
            for tag, Tv in ((frame, T), ("canon", Tc)):
                dst = views / f"{cond}__{scene}__i{iid}__f{tag}.npz"
                if dst.exists():
                    continue
                r = render_item(spl, sel, ctx, Tv, K)
                np.savez_compressed(dst, rgb=r["rgb"], mask=r["mask"], depth=r["depth"], K=K, T_cw=Tv, plane_n=n, plane_d=pd_, item_id=iid, name=name)
                done["n_views" if tag != "canon" else "n_canon"] += 1
    return done


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--splats", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--sam-lift-root", type=Path, default=None)
    ap.add_argument("--conds", default="Idish,Iitem,Isam")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    for sset, d in lines[:a.limit]:
        sd = Path(d)
        if not (a.splats / f"{sd.name}.splat.npz").exists():
            print("no splat", sd.name, flush=True)
            continue
        try:
            t = time.time()
            poses = S.shipped_poses(sd, a.refit_dir)
            print("ok", sd.name, run_scene(sd, a.splats, a.stock, a.views, poses, a.sam_lift_root, tuple(a.conds.split(","))), f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                  # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
