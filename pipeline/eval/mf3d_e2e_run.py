"""Run the FoodSeg pipeline (foodscan.run_meal) on the fake ARKit scans from eval.mf3d_to_scan, one shard per task.

    python -m eval.mf3d_e2e_run SCANS RES MODE [--shard K --nshards N] [--variants orbit,top1] [--limit N]

MODE (RES/<mode>/<variant>/<cat>__<inst>.json, one file per scan, resumable):
    names   VLM item names (naming.name_scan(pick_views(scan, 3)), Qwen3-VL-8B behind $OPENAI_BASE_URL): run in
            the `vlm` env while vLLM is up; writes RES/names/...
    A       oracle: --names <category> + GT masks (scan/gt/masks), geometry + density only
    B       full: SAM 3 (--segment, prompts = the VLM names from RES/names, exactly run_meal --vlm-names) + lift;
            also scores the 2D foreground mask IoU against GT.
All modes use poses=arkit (the scans have clean ARKit poses; arkit_runaway on 1-frame top1 scans is meaningless) and
nutrition off (compute nodes are offline; kcal is derived in mf3d_e2e_report from the mass).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image


def mask_iou(scan: Path) -> dict:
    """Foreground IoU (pred labels 1..252 vs GT food) averaged over frames, plus the pooled IoU."""
    ious, inter, union = [], 0, 0
    for g in sorted((scan / "gt/masks").glob("*.png")):
        p = scan / "masks" / g.name
        if not p.exists():
            continue
        gt = np.asarray(Image.open(g)) > 0
        pr = np.asarray(Image.open(p).resize(gt.shape[::-1], Image.NEAREST))
        pr = (pr > 0) & (pr < 253)
        i, u = int((gt & pr).sum()), int((gt | pr).sum())
        inter, union = inter + i, union + u
        if gt.any():
            ious.append(i / max(u, 1))
    return {"mask_iou_mean": float(np.mean(ious)) if ious else None, "mask_iou_pooled": inter / union if union else None,
            "n_frames_scored": len(ious)}


POSES = "arkit"      # run_meal poses= for mode A (--poses; "anchor" etc. for the drift benchmark)


def oracle_name(gt: dict) -> str:
    return gt["category"].lower().replace("(bowl)", "").replace("_", " ").strip()


def make_view(src: Path, dst: Path, masks_from: Path | None = None) -> Path:
    """Symlink view of a scan (own masks/ and lift.npz; the source scan is never written). masks_from = another view whose masks/ is copied in."""
    dst.mkdir(parents=True, exist_ok=True)
    for n in ("rgb", "depth", "conf", "frames.jsonl", "meta.json", "gt", "gt.json"):
        if (src / n).exists() and not (dst / n).exists():
            os.symlink((src / n).resolve(), dst / n)
    shutil.rmtree(dst / "masks", ignore_errors=True)
    (dst / "lift.npz").unlink(missing_ok=True)
    if masks_from is not None:
        shutil.copytree(masks_from / "masks", dst / "masks", ignore=shutil.ignore_patterns("raw"))
    return dst


def one(mode: str, scan: Path, res: Path, variant: str, key: str, gt: dict, volume: str = "plane", reuse: bool = False, **carve) -> dict:
    out: dict = {"key": key, "variant": variant, "mode": mode}
    t = time.time()
    perturb = carve.pop("mask_perturb", None)      # mask_perturb spec: perturbed copy of the masks the pipeline reads (RES/maskperturb/<variant>/<key>/masks)
    pdir = res / "maskperturb" / variant / key / "masks"
    if mode == "names":
        from foodscan.loader import Scan
        from foodscan.naming import name_scan, pick_views
        items = name_scan(pick_views(Scan(scan, poses="arkit"), 3))
        out.update(names=[i["name"] for i in items], items=items)
    else:
        from foodscan.run_meal import run
        if mode == "A":
            md = scan / "gt/masks"
            if perturb:
                from eval.mask_perturb import perturb_dir
                md = perturb_dir(md, pdir, perturb)
                out["mask_perturb"] = perturb
            r = run(scan, masks_dir=md, names=[oracle_name(gt)], nutrition=False, poses=POSES, volume=volume, **carve)
        else:
            nf = res / "names" / variant / f"{key}.json"
            names = json.loads(nf.read_text())["names"] if nf.exists() else []
            # an empty VLM answer is what run_meal --vlm-names sees too: names=[] -> SAM 3 prompts "food" only
            out["vlm_empty"] = not names
            if not reuse:      # reuse: the view already holds the masks of a finished B run (no SAM 3)
                shutil.rmtree(scan / "masks", ignore_errors=True)
            bkw = {}
            if reuse and perturb:      # B has no masks before SAM 3 runs: perturb only the reused ones
                from eval.mask_perturb import perturb_dir
                bkw["masks_dir"] = perturb_dir(scan / "masks", pdir, perturb)
                out["mask_perturb"] = perturb
            r = run(scan, names=names, segment=not reuse, nutrition=False, poses="arkit", volume=volume, carve_legacy=carve.get("carve_legacy", False),
                    **{k: carve[k] for k in ("support_local", "support_local_fit", "halo_fix", "mask_carve") if k in carve and (reuse or carve[k] is False)},
                    **{k: carve[k] for k in ("pose_refine", "pose_refine_kw", "dish_surface", "fuse_stride", "fuse_min_conf") if k in carve}, **bkw)
            out.update(prompts=names, **mask_iou(scan))
            shutil.rmtree(scan / "masks" / "raw", ignore_errors=True)
        out["result"] = r
    out["seconds"] = round(time.time() - t, 1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("res", type=Path)
    ap.add_argument("mode", choices=["names", "A", "B"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--variants", default="orbit,top1")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--volume", default="plane", choices=["plane", "carve", "auto"], help="run_meal --volume (geometry re-run, results/metafood3d/e2e/runs/geom_*)")
    ap.add_argument("--carve-margin-k", type=float, default=None)
    ap.add_argument("--carve-margin-floor-mm", type=float, default=None)
    ap.add_argument("--carve-margin-mm", type=float, default=None)
    ap.add_argument("--carve-prevote", action="store_true", help="vote_frac 0 (min_votes 1: the pre-adaptive carving); was --carve-legacy before the carve-stack default change")
    ap.add_argument("--carve-legacy", action="store_true", help="run_meal carve_legacy: stride 2 + constant shell + no hidden model (the pre-2026-11 default; new default = all views + shell model + hidden frac)")
    ap.add_argument("--view-root", type=Path, default=None, help="run on symlink views of the scans under this root (own masks/, lift.npz)")
    ap.add_argument("--reuse-masks", type=Path, default=None, help="B only, needs --view-root: copy masks/ from this view root (a finished B run) and skip SAM 3")
    ap.add_argument("--names-from", type=Path, default=None, help="B only: RES dir whose names/ holds the VLM names (default: res)")
    ap.add_argument("--keys", default="", help="comma list of cat__inst keys (default all)")
    ap.add_argument("--pairs", default="", help="file with KEY:VARIANT lines: run only those scans (robust re-run of the failures)")
    ap.add_argument("--pose-correct", action="store_true", help="run_meal pose_correct=True")
    ap.add_argument("--shell-mm", type=float, default=None, help="override foodscan.volume.CARVE_SHELL_MM for this run (0 = shell correction off)")
    ap.add_argument("--pose-refine", action="store_const", const=True, default=None, dest="pose_refine", help="run_meal pose_refine=True (default on unless --carve-legacy; empty --pose-refine-kw = built-in masks/raw/object kwargs)")
    ap.add_argument("--no-pose-refine", action="store_const", const=False, dest="pose_refine", help="run_meal pose_refine=False (the later of the two flags wins)")
    ap.add_argument("--dish-surface", default=None, choices=["off", "flat", "surface"], help="run_meal dish_surface (default flat, off under --carve-legacy; off = ring-only support)")
    ap.add_argument("--dish-subtract", action="store_true", help="run_meal dish_subtract (these scans carry no plate/bowl mask, so it falls through to the stock dish path: a no-regression check)")
    ap.add_argument("--fuse-stride", type=int, default=None, help="run_meal fuse_stride (default: view policy; 2 under --carve-legacy)")
    ap.add_argument("--fuse-min-conf", type=int, default=None, help="run_meal fuse_min_conf (default: view policy; 2 under --carve-legacy)")
    ap.add_argument("--pose-refine-kw", default="{}", help="JSON kwargs for pose_refine")
    ap.add_argument("--carve-shell-mm", type=float, default=None, help="run_meal carve_shell_mm (shell for every pose mode; default: 0 if pose-correct applied else 0.7)")
    ap.add_argument("--carve-margin-cap-mm", type=float, default=None, help="run_meal opt-in margin cap (default off)")
    ap.add_argument("--carve-shell-taper-mm", type=float, default=0.0, help="run_meal opt-in shell taper (default off)")
    ap.add_argument("--carve-all-views", action="store_true", help="run_meal opt-in: carve with every valid frame (stride 1)")
    ap.add_argument("--carve-gate-centre", default="food", choices=["all", "food"], help="run_meal auto-gate azimuth centre (default food; all = the pre-fix behaviour)")
    ap.add_argument("--carve-shell-model", action="store_true", help="run_meal opt-in derived hull-offset correction (replaces the constant shell)")
    ap.add_argument("--carve-shell-model-scale", type=float, default=1.0)
    ap.add_argument("--carve-hidden-model", default=None, choices=["dump", "geom", "frac", "reg", "none"], help="run_meal hull-excess estimate (default frac unless --carve-legacy; none = off)")
    ap.add_argument("--no-support-local", action="store_const", const=False, dest="support_local", help="run_meal support_local=False (the later of the two flags wins; beats --mask-evidence's support-local)")
    ap.add_argument("--support-local", action="store_const", const=True, default=None, dest="support_local", help="run_meal item-local (default on unless --carve-legacy) support height (foodscan.mask_evidence; needs masks before the run: mode A, or B with --reuse-masks)")
    ap.add_argument("--support-local-fit", default="plane", choices=["plane", "const"])
    ap.add_argument("--halo-fix", action="store_true", help="run_meal opt-in depth-halo repair at the food masks")
    ap.add_argument("--mask-carve", action="store_true", help="run_meal opt-in silhouette carving")
    ap.add_argument("--mask-evidence", action="store_true", help="--support-local --halo-fix --mask-carve")
    ap.add_argument("--mask-perturb", default="", help="JSON mask_perturb spec, e.g. '{\"dilate\":2}' or '{\"noise\":1.5,\"seed\":1}': perturb the masks fed to run_meal (mode A GT masks; mode B only with --reuse-masks)")
    ap.add_argument("--poses", default="arkit", help="mode A: run_meal poses= (default arkit)")
    ap.add_argument("--merge", default=None, choices=["name", "instance"], help="run_meal merge (default: not passed = name); instance = opt-in instance-aware merge of touching same-name fragments")
    ap.add_argument("--partition", default=None, choices=["columns", "nearest"], help="run_meal partition (default: not passed = columns); nearest = opt-in scene partition of touching items")
    args = ap.parse_args()
    global POSES
    POSES = args.poses
    if args.shell_mm is not None and not args.carve_legacy:
        ap.error("--shell-mm overrides the constant shell, which only the --carve-legacy stack uses")
    if args.shell_mm is not None:
        from foodscan import volume as V
        V.CARVE_SHELL_MM = args.shell_mm
    if args.carve_prevote:
        from foodscan import volume as V
        V.CARVE_VOTE_FRAC, V.CARVE_MIN_VOTES = 0.0, 1
    carve = {k: getattr(args, k) for k in ("carve_margin_k", "carve_margin_floor_mm", "carve_margin_mm")}
    if args.pose_correct:
        carve["pose_correct"] = True
    if args.pose_refine is not None:
        carve["pose_refine"] = args.pose_refine
    if json.loads(args.pose_refine_kw):      # empty = run_meal's built-in kwargs (POSE_REFINE_DEFAULT_KW)
        carve["pose_refine_kw"] = json.loads(args.pose_refine_kw)
    if args.carve_shell_mm is not None:
        carve["carve_shell_mm"] = args.carve_shell_mm
    if args.carve_margin_cap_mm is not None:
        carve["carve_margin_cap_mm"] = args.carve_margin_cap_mm
    if args.carve_shell_taper_mm:
        carve["carve_shell_taper_mm"] = args.carve_shell_taper_mm
    if args.carve_all_views:
        carve["carve_view_stride"] = 1
    if args.carve_legacy:
        carve["carve_legacy"] = True
    carve["carve_gate_centre"] = args.carve_gate_centre
    if args.carve_hidden_model:
        carve["carve_hidden_model"] = args.carve_hidden_model
    if args.carve_shell_model:
        carve["carve_shell_model"] = True
    carve["carve_shell_model_scale"] = args.carve_shell_model_scale
    if args.support_local or (args.support_local is None and args.mask_evidence):
        carve["support_local"], carve["support_local_fit"] = True, args.support_local_fit
    elif args.support_local is False:
        carve["support_local"] = False
    if args.halo_fix or args.mask_evidence:
        carve["halo_fix"] = True
    if args.mask_carve or args.mask_evidence:
        carve["mask_carve"] = True
    for k in ("dish_surface", "fuse_stride", "fuse_min_conf"):
        if getattr(args, k) is not None:
            carve[k] = getattr(args, k)
    if args.dish_subtract:
        carve["dish_subtract"] = True
    if args.mask_perturb:
        carve["mask_perturb"] = json.loads(args.mask_perturb)
    if args.partition:
        carve["partition"] = args.partition
    if args.merge:
        carve["merge"] = args.merge
    keys = sorted(p.parent.name for p in (args.scans / "orbit").glob("*/gt.json"))
    if args.keys:
        keys = [k for k in keys if k in args.keys.split(",")]
    if args.limit:
        keys = keys[:args.limit]
    todo = [(v, k) for k in keys for v in args.variants.split(",")]
    if args.pairs:
        want = {tuple(l.strip().split(":")[::-1]) for l in open(args.pairs) if l.strip()}
        todo = [t for t in todo if t in want]
    n = 0
    for i, (variant, key) in enumerate(todo):
        if i % args.nshards != args.shard:
            continue
        dst = args.res / args.mode / variant / f"{key}.json"
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        scan = args.scans / variant / key
        gt = json.loads((scan / "gt.json").read_text())
        try:
            if args.view_root:
                scan = make_view(scan, args.view_root / variant / key, args.reuse_masks / variant / key if args.reuse_masks else None)
            out = one(args.mode, scan, args.names_from or args.res, variant, key, gt, args.volume, bool(args.reuse_masks), **carve)
        except Exception as e:                      # noqa: BLE001
            out = {"key": key, "variant": variant, "mode": args.mode, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        dst.write_text(json.dumps(out, default=float))
        n += 1
        print(f"[{args.mode}] {variant}/{key}: {'ERR ' + out['error'] if 'error' in out else 'ok %ss' % out['seconds']}", flush=True)
    print(f"shard {args.shard}/{args.nshards}: {n} scans", file=sys.stderr)


if __name__ == "__main__":
    main()
