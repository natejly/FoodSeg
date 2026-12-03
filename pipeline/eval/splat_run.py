"""splatfuse stage A runner: fit a splat per scan (fixed shipped poses), evaluate on the held-out frames, write a JSON per scene, the splat as npz and a small contact sheet.

    python -m eval.splat_run --list LIST --out ROOT --refit-dir DIR [--tag T] [--cfg JSON] [--real] [--shard i --nshards n] [--limit N] [--no-save-splat] [--sheet]

LIST lines `<set>\t<scan dir>` (or bare scan dirs).  Output ROOT/<tag>/<scene>.json, <scene>.splat.npz, <scene>.sheet.jpg.  Real scans (--real): no GT depth / masks, 24 evenly spaced train frames and
4 held-out frames between them.  The splat never sees the held-out frames (neither RGB nor depth, not even for initialisation).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np

from eval import splat_core as S


def colour_depth(d: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """viridis colouring (near = yellow) of a depth map, black where there is no depth; RGB uint8 (opencv only: the gsplat env has no matplotlib)."""
    import cv2
    x = (np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1) * 255).astype(np.uint8)
    img = cv2.applyColorMap(255 - x, cv2.COLORMAP_VIRIDIS)[..., ::-1].copy()
    img[~(d > 0)] = 0
    return img


def contact_sheet(spl: S.Splat, scan_dir: Path, poses: np.ndarray, cfg: S.Cfg, path: Path, w: int = 320) -> None:
    """Rows = held-out frames; columns = real frame | splat render | |difference| x4 | splat depth | LiDAR depth.  JPEG."""
    import cv2
    _, ho = S.split_positions(len(poses), cfg)
    v = S.load_views(scan_dir, poses, ho)
    W, H = v.rgb_size
    h = int(round(w * H / W))
    rows = []
    for k, idx in enumerate(v.index):
        Kr = S.scaled_K(v.K[k:k + 1], v.rgb_size, (w, h))
        r = spl.render(v.T_cv[k:k + 1], Kr, (w, h), mode="RGB")
        img = r["rgb"][0].cpu().numpy()
        gt = S.read_rgb(scan_dir, idx, (w, h))
        Kd = S.scaled_K(v.K[k:k + 1], v.rgb_size, v.depth_size)
        rd = spl.render(v.T_cv[k:k + 1], Kd, v.depth_size, mode="RGB+ED")
        dd = rd["depth"][0].cpu().numpy() * (rd["alpha"][0].cpu().numpy() > 0.5)
        z = v.depth[k]
        lo, hi = float(np.percentile(z[z > 0], 2)), float(np.percentile(z[z > 0], 98))
        diff = np.clip(np.abs(img - gt) * 4, 0, 1)
        cd = cv2.resize(colour_depth(dd, lo, hi), (w, h), interpolation=cv2.INTER_NEAREST)
        cl = cv2.resize(colour_depth(z, lo, hi), (w, h), interpolation=cv2.INTER_NEAREST)
        rows.append(np.concatenate([(gt * 255).astype(np.uint8), (img * 255).astype(np.uint8), (diff * 255).astype(np.uint8), cd, cl], 1))
    sheet = np.concatenate(rows, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), sheet[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 80])


def run_scene(scan_dir: Path, out: Path, refit_dir: Path, cfg: S.Cfg, real: bool, save_splat: bool, sheet: bool, device: str, tag: str, eval_full: bool = True) -> dict:
    import torch
    sd = Path(scan_dir)
    t0 = time.time()
    poses = S.shipped_poses(sd, refit_dir)
    spl, info = S.fit(sd, poses, cfg, device=device, log=lambda r: None)
    t_fit = time.time() - t0
    box = info["box"]
    t1 = time.time()
    ev = S.evaluate_heldout(spl, sd, poses, cfg, box, synthetic=not real, full_res=eval_full, device=device) if info["heldout_positions"] else None     # production fits (all frames): nothing held out
    vt = S.load_views(sd, poses, info["train_positions"])
    sc = S.scale_check(spl, vt, box, cfg)
    # rendered / LiDAR depth ratio on TRAIN frames as a second metric-scale check
    rec = {"scene": sd.name, "tag": tag, "real": real, "fit_seconds": round(t_fit, 1), "eval_seconds": round(time.time() - t1, 1), "n_gaussians": info["n_gaussians"], "n_init": info["n_init"],
           "gpu_mb": info["gpu_mb"], "train_positions": info["train_positions"], "heldout_positions": info["heldout_positions"], "train_size": info["train_size"], "heldout": ev, "scale_check": sc,
           "box": box, "cfg": info["cfg"], "hist": info["hist"], "torch": torch.__version__}
    if save_splat:
        spl.save(out / tag / f"{sd.name}.splat.npz", meta={"cfg": info["cfg"], "box": box, "train_positions": info["train_positions"], "heldout_positions": info["heldout_positions"]})
    if sheet and info["heldout_positions"]:
        contact_sheet(spl, sd, poses, cfg, out / tag / f"{sd.name}.sheet.jpg")
    rec["splat_mb"] = round((out / tag / f"{sd.name}.splat.npz").stat().st_size / 2 ** 20, 2) if save_splat else None
    return rec


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--tag", default="a1")
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--no-save-splat", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--no-full-res", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--only", default="", help="comma list of scene names")
    a = ap.parse_args(argv)
    cfg = S.cfg_from(json.loads(a.cfg))
    lines = [ln.strip().split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    scenes = [Path(x[-1]) for x in lines]
    if a.only:
        keep = set(a.only.split(","))
        scenes = [s for s in scenes if s.name in keep]
    scenes = scenes[a.shard::a.nshards][:a.limit]
    for sd in scenes:
        f = a.out / a.tag / f"{sd.name}.json"
        if f.exists() and "error" not in json.loads(f.read_text()):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            rec = run_scene(sd, a.out, a.refit_dir, cfg, a.real, not a.no_save_splat, a.sheet, a.device, a.tag, not a.no_full_res)
        except Exception as e:                                                                 # noqa: BLE001
            rec = {"scene": sd.name, "tag": a.tag, "error": repr(e), "tb": traceback.format_exc()[-2500:]}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, default=float))
        os.replace(tmp, f)
        if "error" in rec:
            print(sd.name, "ERROR", rec["error"], flush=True)
        else:
            h = rec["heldout"]
            if h is None:
                print(sd.name, f"production fit {rec['fit_seconds']}s n={rec['n_gaussians']} scale {rec['scale_check']['scale_pct']:+.2f}%", flush=True)
                continue
            print(sd.name, f"fit {rec['fit_seconds']}s n={rec['n_gaussians']} psnr {h['psnr']:.2f} ssim {h['ssim']:.3f} lpips {h.get('lpips', float('nan')):.3f} depth ratio {h['depth_ratio_median']:.4f} scale {rec['scale_check']['scale_pct']:+.2f}%", flush=True)


if __name__ == "__main__":
    main()
