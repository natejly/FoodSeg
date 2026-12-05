"""s3deasy_views: the SAM 3D input views of the EASY-single study (docs/S3D_EASY.md 0.9.3 and 0.9.4; amendment A1: K = 12).

    python -m eval.s3deasy_views gt  --list LIST --out VIEWS [--prefix gt] [--k 12] [--shard i --nshards n] [--only a,b]
    python -m eval.s3deasy_views sam --items ITEMS.csv --replay ROOT --out VIEWS [--k 12] [--shard i --nshards n]

LIST: lines `scene<TAB>scan_dir` (the iphone_v2 scan: its RGB frames, its depth for the SAM 3D pointmap, its ground-truth masks `gt/masks`).  ITEMS.csv: columns `scene,item_id,scan_dir` (the scored SAM
instance of each scene, from round 1's SAM rows); ROOT/<scene>/run1/masks_sam/<frame>.png are the label maps of the replay of the SAM 3 dump (`eval.s3deasy_stock` captures of the cell, ROOT = captures/<celltag>).

The frame rule is the midterm's 12-frame rule (`sam3d_real_more.sbatch`: build_views.py --n 12 --even --elev 15 80), applied to the masks of the arm, with the area tiers of 0.9.3:
  candidates = frames with normal tracking and a non-empty item mask whose mask (960 x 720) does not touch the border (12 px) and whose camera elevation is in [15, 80] degrees (up = +y, the gravity axis of the
  session frame; elev = arcsin(-fwd . up), fwd = third column of the camera-to-world rotation of the scan's own exported pose); area >= A_min with A_min the first of (8000, 2500, 1000, 400, 100) px that leaves
  K candidates (else the lowest tier's candidates); the K picks are evenly spaced in frame index over the candidates (`np.linspace(0, n - 1, K)` rounded, the `--even` code of build_views.py).
A view file is build_views.py's format: rgb 960 x 720 (bilinear), mask, depth (the scan's depth, conf < 1 and non-positive values NaN, nearest-resized), K for 960 px, T_cw (raw exported pose), item id, name.
No truth, no SAM 3D output and no volume enters a pick; only the mask source of the arm is read.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 960, 720
K_FRAMES = 12
ELEV = (15.0, 80.0)
TIERS = (8000, 2500, 1000, 400, 100)
BORDER = 12
UP = np.array([0.0, 1.0, 0.0])
FORBIDDEN = range(996000, 998000)


# ------------------------------------------------------------------------------------------------------------------------------ the rule (pure)
def camera_elevation(T_cw: np.ndarray) -> float:
    """Elevation of the viewing direction above the horizontal in degrees (positive = looking down), up = +y."""
    fwd = np.asarray(T_cw, float)[:3, 2]
    return float(np.degrees(np.arcsin(np.clip(-float(fwd @ UP), -1.0, 1.0))))


def frame_record(idx: int, T_cw: np.ndarray, mask: np.ndarray | None) -> dict:
    """The facts the rule reads about one frame: mask area (px at 960 x 720), whether the mask touches the border, the camera elevation."""
    rec = {"idx": int(idx), "elev": camera_elevation(T_cw), "area": 0, "touches_border": False}
    if mask is None or not mask.any():
        return rec
    ys, xs = np.nonzero(mask)
    rec["area"] = int(mask.sum())
    rec["touches_border"] = bool(xs.min() < BORDER or ys.min() < BORDER or xs.max() > W - 1 - BORDER or ys.max() > H - 1 - BORDER)
    return rec


def select_frames(recs: list[dict], k: int = K_FRAMES, elev: tuple = ELEV, tiers: tuple = TIERS) -> tuple[list[dict], int | None, int]:
    """(picks, tier used, number of candidates at that tier): the midterm's `--even` rule over the candidates, with the tiers of 0.9.3."""
    pre = [r for r in recs if r["area"] > 0 and not r["touches_border"] and elev[0] <= r["elev"] <= elev[1]]
    cs, used = [], None
    for t in tiers:
        cs = [r for r in pre if r["area"] >= t]
        used = t
        if len(cs) >= k:
            break
    byi = sorted(cs, key=lambda r: r["idx"])
    if not byi:
        return [], used, 0
    kk = min(k, len(byi))
    return [byi[int(round(j))] for j in np.linspace(0, len(byi) - 1, kk)], used, len(byi)


def ray_centre(rays: list[tuple[np.ndarray, np.ndarray]]) -> np.ndarray | None:
    """Diagnostics only: the point closest (least squares) to the rays (origin, unit direction) through the mask centroid of every frame (an estimate of the item's centre that does not depend on which side the depth sees)."""
    if len(rays) < 2:
        return None
    A, b = np.zeros((3, 3)), np.zeros(3)
    for o, d in rays:
        M = np.eye(3) - np.outer(d, d)
        A += M
        b += M @ o
    try:
        return np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        return None


def circular_max_gap(az_deg) -> float | None:
    a = np.sort(np.asarray(list(az_deg), float))
    if len(a) == 0:
        return None
    if len(a) == 1:
        return 360.0
    return float(np.diff(np.concatenate([a, [a[0] + 360.0]])).max())


def azimuth_gaps(centre: np.ndarray | None, cams: dict[int, np.ndarray], pool_cams: dict[int, np.ndarray] | None = None) -> dict:
    """Diagnostics only: azimuths (degrees, about `centre`, world x-z plane, y up) of the picked cameras, the largest circular gap among them and among the whole candidate pool."""
    if centre is None:
        return {"az": {}, "max_gap": None, "pool_max_gap": None}
    az = lambda cam: float(np.degrees(np.arctan2(cam[2] - centre[2], cam[0] - centre[0])))      # noqa: E731
    a = {int(i): az(cam) for i, cam in cams.items()}
    return {"az": a, "max_gap": circular_max_gap(a.values()), "pool_max_gap": circular_max_gap(az(c) for c in (pool_cams or {}).values()) if pool_cams else None}


# ------------------------------------------------------------------------------------------------------------------------------ views
def depth960(f) -> np.ndarray:
    """The frame's LiDAR depth as build_views.py makes it for SAM 3D: NaN where the confidence is below 1 or the value is not positive, nearest-resized to 960 x 720."""
    dep = f.depth().astype(np.float32)
    conf = f.confidence()
    if conf is not None:
        dep = np.where(conf >= 1, dep, np.nan).astype(np.float32)
    dep[dep <= 0] = np.nan
    return np.array(Image.fromarray(dep).resize((W, H), Image.NEAREST))


def centroid_ray(mask: np.ndarray, K: np.ndarray, T_cw: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """(camera centre, unit direction in the world) of the ray through the centroid of the mask (pixel centres at +0.5, K for 960 x 720)."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    d = np.array([(xs.mean() + 0.5 - K[0, 2]) / K[0, 0], (ys.mean() + 0.5 - K[1, 2]) / K[1, 1], 1.0])
    d = np.asarray(T_cw, float)[:3, :3] @ (d / np.linalg.norm(d))
    return np.asarray(T_cw, float)[:3, 3], d


def label_map960(path: Path) -> np.ndarray:
    im = Image.open(path)
    if im.size != (W, H):
        im = im.resize((W, H), Image.NEAREST)
    return np.array(im)


def build_item_views(scan_dir: Path, scene: str, item_id: int, name: str, mask_fn, out: Path, prefix: str, mask_src: str, k: int = K_FRAMES) -> dict:
    """Pick the frames of one item by the rule and write its views.  mask_fn(frame index) -> bool (720, 960) item mask or None (no mask file)."""
    from foodscan.loader import Scan
    scan = Scan(scan_dir, poses="arkit")
    recs, masks = [], {}
    for f in scan.frames:
        if f.tracking_state != "normal":
            continue
        m = mask_fn(f.index)
        recs.append(frame_record(f.index, f.T_cw, m))
        if m is not None:
            masks[f.index] = m
    picks, tier, ncand = select_frames(recs, k)
    by_idx = {f.index: f for f in scan.frames}
    out.mkdir(parents=True, exist_ok=True)
    def K960(f):
        K = f.K_rgb.copy() * (W / f.rgb_size[0])
        K[2, 2] = 1.0
        return K
    rays = [r for r in (centroid_ray(masks[i], K960(by_idx[i]), by_idx[i].T_cw) for i in masks) if r is not None]
    centre = ray_centre(rays)
    cams = {}
    for p in picks:
        f = by_idx[p["idx"]]
        K = K960(f)
        depu = depth960(f)
        rgb = np.array(Image.open(scan_dir / "rgb" / f"{f.index:06d}.jpg").convert("RGB").resize((W, H), Image.BILINEAR))
        np.savez_compressed(out / f"{prefix}__{scene}__i{item_id}__f{f.index:06d}.npz", rgb=rgb, mask=masks[f.index], depth=depu, K=K, T_cw=f.T_cw, item_id=item_id, name=name, scene=scene,
                            frame=f.index, mask_src=mask_src, elev=p["elev"], area=p["area"])
        cams[f.index] = f.T_cw[:3, 3]
    ok_pool = [r["idx"] for r in recs if r["area"] > 0 and not r["touches_border"] and ELEV[0] <= r["elev"] <= ELEV[1] and (tier is None or r["area"] >= tier)]
    az = azimuth_gaps(centre, cams, {i: by_idx[i].T_cw[:3, 3] for i in ok_pool})
    return {"scene": scene, "item_id": int(item_id), "name": name, "mask_src": mask_src, "prefix": prefix, "k": k, "n_frames_tracked": len(recs), "tier": tier, "n_candidates": ncand,
            "n_picked": len(picks), "picks": [{**p, "az": az["az"].get(p["idx"])} for p in picks], "max_az_gap_deg": az["max_gap"], "pool_max_az_gap_deg": az["pool_max_gap"]}


def _check_scene(scene: str) -> None:
    n = int(scene.lstrip("s")) if scene.lstrip("s").isdigit() else None
    if n is not None and n in FORBIDDEN:
        raise PermissionError(f"scene {scene} belongs to the sealed block s996000-s997999")


def gt_item_ids(scan_dir: Path) -> dict[int, str]:
    inst = json.loads((scan_dir / "gt/masks/instances.json").read_text())
    return {int(i): v["name"] for i, v in inst.items() if int(i) < 252}


def run_gt(lines: list[tuple[str, str]], out: Path, prefix: str, k: int) -> None:
    (out / "picks").mkdir(parents=True, exist_ok=True)
    for scene, d in lines:
        _check_scene(scene)
        sd = Path(d)
        for iid, name in gt_item_ids(sd).items():
            rec = out / "picks" / f"{prefix}__{scene}__i{iid}.json"
            if rec.exists():
                continue
            try:
                def mask_fn(idx, sd=sd, iid=iid):
                    p = sd / "gt/masks" / f"{idx:06d}.png"
                    return (label_map960(p) == iid) if p.exists() else None
                r = build_item_views(sd, scene, iid, name, mask_fn, out, prefix, "gt", k)
                rec.write_text(json.dumps(r))
                print("ok", scene, iid, name, "picked", r["n_picked"], "tier", r["tier"], "candidates", r["n_candidates"], "max az gap", r["max_az_gap_deg"], "pool", r["pool_max_az_gap_deg"], flush=True)
            except Exception:                                                                   # noqa: BLE001
                print("FAIL", scene, iid, flush=True)
                traceback.print_exc()


def run_sam(items: list[dict], replay: Path, out: Path, k: int) -> None:
    (out / "picks").mkdir(parents=True, exist_ok=True)
    for it in items:
        scene, iid, sd = it["scene"], int(it["item_id"]), Path(it["scan_dir"])
        _check_scene(scene)
        rec = out / "picks" / f"sam__{scene}__i{iid}.json"
        if rec.exists():
            continue
        try:
            md = replay / scene / "run1" / "masks_sam"                                  # run 1 of the cell = the stock run (volume auto); eval.s3deasy_stock layout
            names = json.loads((md / "instances.json").read_text())
            name = str(names.get(str(iid), {}).get("name", "item"))

            def mask_fn(idx, md=md, iid=iid):
                p = md / f"{idx:06d}.png"
                return (label_map960(p) == iid) if p.exists() else None
            r = build_item_views(sd, scene, iid, name, mask_fn, out, "sam", "sam", k)
            rec.write_text(json.dumps(r))
            print("ok", scene, iid, name, "picked", r["n_picked"], "tier", r["tier"], "candidates", r["n_candidates"], "max az gap", r["max_az_gap_deg"], "pool", r["pool_max_az_gap_deg"], flush=True)
        except Exception:                                                                       # noqa: BLE001
            print("FAIL", scene, iid, flush=True)
            traceback.print_exc()


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gt")
    g.add_argument("--list", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--prefix", default="gt")
    g.add_argument("--only", default="")
    s = sub.add_parser("sam")
    s.add_argument("--items", type=Path, required=True)
    s.add_argument("--replay", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--only", default="")
    for p in (g, s):
        p.add_argument("--k", type=int, default=K_FRAMES)
        p.add_argument("--shard", type=int, default=0)
        p.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    only = set(a.only.split(",")) if a.only else None
    if a.cmd == "gt":
        lines = [tuple(ln.split("\t")[:2]) for ln in a.list.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        lines = [x for x in lines if only is None or x[0] in only][a.shard::a.nshards]
        run_gt(lines, a.out, a.prefix, a.k)
    else:
        import csv
        with open(a.items) as fh:
            items = [r for r in csv.DictReader(fh)]
        items = [r for r in items if only is None or r["scene"] in only][a.shard::a.nshards]
        run_sam(items, a.replay, a.out, a.k)


if __name__ == "__main__":
    main()
