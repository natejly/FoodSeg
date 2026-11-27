"""v3 synth eval (prep path: eval.sam3d_synth_prep.gt_run + --carve) with the working-tree foodscan.pose_correct toggled OFF / ON.

    python -m eval.posecorr_split_run SCENE_DIR [...] --out ROOT [--pose-correct]

Same per-scene setup as sam3d_synth_prep.prep (no SAM views, no split.json write: shards race on it; the sbatch writes it once).
run_meal applies pose_correct to the scan's poses before fuse; gt_run builds its Scan itself, so the equivalent here is to rewrite
cl/frames.jsonl with the corrected poses (P @ FLIP, as eval/posecorr_synth.py) before gt_run. Estimator code is untouched.
Per item, beyond gt_run's native fields (auto, env), result.json gets the SHIPPED estimates as run_meal computes them:
ship_auto_ml  volume.carve_plan('auto') + carve_shell_corrected_ml (0.7 mm shell) via item_volume_result, 12 mm gate
ship_plane_ml item_volume_result(envelope) = plane envelope with the underside correction
Per scene: res["pose_err"] = aligned/raw pose error vs GT for D (exported), their pose_correct (PC) and, with --pose-correct, our
eval-side plane + feature correction (FC).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval import sam3d_synth_prep as prep
from eval.sam3d_synth_drift import gt_poses, load_rows, pose_err, write_frames
from foodscan.loader import Scan
from foodscan.volume import (Plane, carve_item_volume, carve_plan, carve_shell_corrected_ml, depth_views, item_volume_result, make_owner)

FLIP = np.diag([1.0, -1.0, -1.0, 1.0])


def stack_fracs(sd: Path, plane, reg, sup) -> dict:
    """sam3d_synth_leakage.scene's stack_frac_any (GT points only): over item i's 2 mm footprint cells, the fraction where another item's GT surface is > 1 mm higher."""
    z = np.load(sd / "gt/points.npz")
    X, L = z["xyz"].astype(float), z["label"].astype(int)
    if reg is not None:
        X = (X - reg[1]) @ reg[0]
    ub, vb = plane.basis()
    H = plane.height(X) - sup.height_at(X)
    keys = np.floor(np.c_[X @ ub, X @ vb] / 0.002).astype(int)
    cellmax = {}
    for k, h, l in zip(map(tuple, keys), H, L):
        if 0 < l < 252:
            m = cellmax.setdefault(k, {})
            m[l] = max(m.get(l, -9), h)
    cells = {}
    for k, m in cellmax.items():
        for l in m:
            cells.setdefault(l, []).append(k)
    return {int(i): float(sum(any(l != i and hm > cellmax[k][i] + 0.001 for l, hm in cellmax[k].items()) for k in cs) / max(len(cs), 1)) for i, cs in cells.items()}


def shipped(cl: Path, sd: Path, res: dict) -> None:
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = prep.gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    views = depth_views(Scan(cl, poses="arkit"), stride=1, min_conf=1)
    owner = make_owner(pts, food)
    gt = json.loads((sd / "gt.json").read_text())
    gti = {int(i["id"]): i for i in gt["items"]}
    stack = stack_fracs(sd, plane, reg, sup)
    for it in res["items"]:
        g = gti.get(it["id"], {})
        it.update(gt_ml=g.get("volume_ml"), off_container=bool(g.get("off_container")), source=g.get("source"), stack_frac_any=stack.get(it["id"]))
        ip = sup.points_above(pts[food == it["id"]], min_height=0.001)
        pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
        ipi = pi.height(ip) > 0.001
        use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
        raw = float(carve_item_volume(ip[ipi], pi, views, owner, it["id"], margin=margin)[0]) if use else None
        carved = carve_shell_corrected_ml(raw, margin * 1e3) if use else None
        it["ship_auto_shell0_ml"] = item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=raw)["volume_ml"]
        it["ship_auto_ml"] = item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=carved)["volume_ml"]
        it["ship_plane_ml"] = item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=None)["volume_ml"]
        it["ship_auto_used"], it["ship_why"], it["ship_sigma_mm"], it["ship_margin_mm"] = bool(use), info["why"], info["sigma_mm"], info["margin_mm"]


def orig_view(cl: Path, root: Path, rows, exp) -> Path:
    """A scan dir with the ORIGINAL exported poses (cl's frames.jsonl is already corrected)."""
    v = root / "_orig" / cl.name
    v.mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "meta.json"):
        if not (v / sub).exists():
            (v / sub).symlink_to((cl / sub).resolve())
    write_frames(v, rows, exp)
    return v


def run_scene(sd: Path, root: Path, on: bool, refine: dict | None = None) -> None:
    cl = root / "scans" / sd.name
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    rows = load_rows(cl)
    exp = [np.array(r["transform"]) for r in rows]
    gt = gt_poses(sd, rows)
    perr, pinfo = {"D": pose_err(exp, gt)}, {"mode": "off"}
    if refine is not None:      # foodscan.pose_refine (texture-free, self-checked) instead of the feature correction
        from foodscan.pose_refine import pose_refine
        refine = dict(refine)
        if refine.pop("use_masks", False):      # silhouette term / object-region check from the scene's masks
            from foodscan.pose_refine import food_masks
            refine["masks"] = food_masks(cl / "masks", Scan(cl, poses="arkit").frames)
        P, pinfo = pose_refine(Scan(cl, poses="arkit"), **refine)
        to_exp = lambda PP: [PP[r["index"]] @ FLIP for r in rows]                           # noqa: E731
        perr["PR"] = pose_err(to_exp(P), gt)
        write_frames(cl, rows, to_exp(P))
    elif on:
        from foodscan.pose_correct import pose_correct
        P, pinfo = pose_correct(Scan(cl, poses="arkit"))
        to_exp = lambda PP: [PP[r["index"]] @ FLIP for r in rows]                           # noqa: E731
        perr["PC"] = pose_err(to_exp(P), gt)
        write_frames(cl, rows, to_exp(P))
        try:                                                                              # our eval-side implementation, same input, pose comparison only
            from eval.drift_feature_correct import feature_correct
            from eval.drift_plane_correct import correct_poses
            sc = Scan(orig_view(cl, root, rows, exp), poses="arkit")
            P1, _ = correct_poses(sc)
            for f in sc.frames:
                f.T_cw = P1[f.index]
            Q, _ = feature_correct(sc, P1, offsets=(1, 2, 3, 4, 6, 12))
            perr["FC"] = pose_err([Q[r["index"]] @ FLIP for r in rows], gt)
        except Exception:                                                                 # noqa: BLE001
            traceback.print_exc()
    res = prep.gt_run(cl, sd, 1, 1, True, 0.004, "stock", True)
    shipped(cl, sd, res)
    res["pose_correct"], res["pose_err"] = {k: v for k, v in pinfo.items() if not isinstance(v, (list, dict))}, perr
    (cl / "result.json").write_text(json.dumps(res, indent=1, default=float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pose-correct", action="store_true")
    ap.add_argument("--pose-refine", default=None, help="JSON kwargs for foodscan.pose_refine ('{}' = defaults); replaces --pose-correct")
    a = ap.parse_args()
    for sd in a.scenes:
        t = time.time()
        if (a.out / "scans" / sd.name / "result.json").exists():                              # resumable: v4 is processed in passes while it renders
            continue
        try:
            run_scene(sd, a.out, a.pose_correct, json.loads(a.pose_refine) if a.pose_refine is not None else None)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
