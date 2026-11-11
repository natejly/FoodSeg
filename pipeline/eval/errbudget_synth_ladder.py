"""Error-budget oracle ladder on the synth benchmark (diagnosis only; foodscan untouched).

    python -m eval.errbudget_synth_ladder SCENE_DIR [...] --out ROOT --cond G|N|GN [--fine]

Same per-scene pipeline as eval.posecorr_split_run (gt_run: GT-mask stock lift, GT container support, all 24 views, min_conf 1, carve
+ shipped estimates), with substitutions of the INPUT:
  G   GT camera poses (gt_poses) instead of the exported drifted ones, pose_correct off
  N   noise-free depth: gt/depth_clean (+ conf 2 where the clean render hits), exported drifted poses
  GN  both
--fine  adds per item ship_auto_shell0_vox1_ml: the shell-0 carve with a 1 mm carve grid (default 2 mm) = integration resolution probe.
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
from eval.posecorr_split_run import shipped
from eval.sam3d_synth_drift import gt_poses, load_rows, pose_err, write_frames
from foodscan.loader import Scan
from foodscan.volume import Plane, carve_item_volume, carve_plan, depth_views, item_volume_result, make_owner


def fine(cl: Path, sd: Path, res: dict) -> None:
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = prep.gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    views = depth_views(Scan(cl, poses="arkit"), stride=1, min_conf=1)
    owner = make_owner(pts, food)
    for it in res["items"]:
        ip = sup.points_above(pts[food == it["id"]], min_height=0.001)
        pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
        use, margin, _ = carve_plan("auto", views, plane, ip.mean(0))      # `use` is IGNORED: noise-free depth (sigma_hat < 0.3 mm) fails the auto gate; carve is forced
        for vox, key in ((0.002, "carve_vox2_forced_ml"), (0.001, "carve_vox1_forced_ml")):
            it[key] = float(carve_item_volume(ip[pi.height(ip) > 0.001], pi, views, owner, it["id"], vox=vox, margin=margin)[0])
        it["forced_margin_mm"], it["auto_gate_used"] = margin * 1e3, bool(use)
        it["ship_auto_shell0_vox1_ml"] = item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=it["carve_vox1_forced_ml"])["volume_ml"]


def run_scene(sd: Path, root: Path, cond: str, do_fine: bool) -> None:
    cl = root / "scans" / sd.name
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "gt") + (() if "N" in cond else ("depth", "conf", "smooth_depth")):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    if "N" in cond:
        for sub in ("depth", "conf", "smooth_depth"):
            (cl / sub).mkdir(exist_ok=True)
        for p in sorted((sd / "gt/depth_clean").glob("*.f32")):
            for sub in ("depth", "smooth_depth"):
                if not (cl / sub / p.name).exists():
                    (cl / sub / p.name).symlink_to(p)
            c = (np.fromfile(p, dtype="<f4") > 0).astype(np.uint8) * 2
            c.tofile(cl / "conf" / (p.stem + ".u8"))
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    rows = load_rows(cl)
    exp = [np.array(r["transform"]) for r in rows]
    gt = gt_poses(sd, rows)
    perr = {"D": pose_err(exp, gt)}
    if "G" in cond:
        write_frames(cl, rows, gt)
    stride, conf = (2, 2) if cond == "D2" else (1, 1)          # D2 = run_meal's own fuse settings (every 2nd frame, confidence >= 2), everything else as the default row
    res = prep.gt_run(cl, sd, stride, conf, True, 0.004, "stock", True)
    shipped(cl, sd, res)
    if do_fine:
        fine(cl, sd, res)
    res["cond"], res["pose_err"] = cond, perr
    (cl / "result.json").write_text(json.dumps(res, indent=1, default=float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cond", required=True, choices=["G", "N", "GN", "D2"])
    ap.add_argument("--fine", action="store_true")
    ap.add_argument("--fine-only", action="store_true", help="recompute only the forced-carve fine/coarse fields on an existing root")
    a = ap.parse_args()
    for sd in a.scenes:
        t = time.time()
        if a.fine_only:
            cl = a.out / "scans" / sd.name
            res = json.loads((cl / "result.json").read_text())
            fine(cl, sd, res)
            (cl / "result.json").write_text(json.dumps(res, indent=1, default=float))
            print("fine ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
            continue
        if (a.out / "scans" / sd.name / "result.json").exists():
            continue
        try:
            run_scene(sd, a.out, a.cond, a.fine)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
