"""Error budget, real scans: sensitivity harness around foodscan.run_meal (read-only use of the pipeline).

One process per scan; fuse() is memoised (poses and depth are identical across variants). Variants patch only
module-level names of foodscan.run_meal (plane fitter) or change CLI-equivalent arguments / the masks dir.

  python pipeline/eval/errbudget_real_run.py SCAN OUT.json [--only tag1,tag2]
Run from the repo root with pipeline/.venv/bin/python, OMP_NUM_THREADS=1.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.environ.get("EB_PIPE", str(ROOT / "pipeline")))
from foodscan import run_meal as RM  # noqa: E402
from foodscan import volume as V  # noqa: E402

MAIN = Path("/Users/natejly/Desktop/Thesis")           # read-only: scans and SAM 3 masks
WORK = Path(os.environ.get("EB_WORK", ROOT / "results/error_budget/real/work"))
SCANS = Path(os.environ.get("EB_SCANS", ROOT / "data/scans"))
MASKS = Path(os.environ.get("EB_MASKS", MAIN / "results/real_meals"))   # <root>/<scan>/masks (SAM 3 label maps)
GT = {"kiwi": 90.5, "sweet potato": 252.0}

_fuse = RM.fuse
_cache = {}


def fuse_cached(scan, voxel=0.0015, stride=2):
    key = (len(scan.frames), voxel, stride, tuple(round(float(f.T_cw[:3, 3].sum()), 7) for f in scan.frames[::10]))
    if key not in _cache:
        _cache[key] = _fuse(scan, voxel=voxel, stride=stride)
    return _cache[key]


RM.fuse = fuse_cached
_fit = V.fit_support_plane_info
PLANE = {"dz": 0.0, "kw": {}}


def fit_patched(pts, **kw):
    plane, info = _fit(pts, **{**kw, **PLANE["kw"]})
    info = dict(info, fit_d=float(plane.d), fit_n=plane.normal.tolist())
    return V.Plane(plane.normal, plane.d - PLANE["dz"]), info    # dz > 0: plane raised by dz metres


RM.fit_support_plane_info = fit_patched


def morph_masks(src: Path, dst: Path, px: int):
    """Erode (px<0) or dilate (px>0) every food label of every mask by |px| mask pixels (mask long side 960)."""
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.suffix == ".png":
            m = np.asarray(Image.open(f)).copy()
            out = m.copy()
            st = ndimage.generate_binary_structure(2, 1)
            labs = [l for l in np.unique(m) if 0 < l < 253]
            if px < 0:
                for l in labs:
                    b = m == l
                    out[b & ~ndimage.binary_erosion(b, st, iterations=-px)] = 0
            else:
                for l in labs:
                    g = ndimage.binary_dilation(m == l, st, iterations=px)
                    out[g & ((out == 0) | (out >= 253))] = l
            Image.fromarray(out.astype(m.dtype)).save(dst / f.name)
        else:
            shutil.copy(f, dst / f.name)


def scan_dir_for(scan: str, mask_px: int) -> Path:
    d = WORK / f"{scan}_m{mask_px:+d}"
    d.mkdir(parents=True, exist_ok=True)
    for n in ("conf", "depth", "frames.jsonl", "meta.json", "rgb", "smooth_depth"):
        t = d / n
        if not t.exists() and not t.is_symlink():
            t.symlink_to(SCANS / scan / n)
    if not (d / "masks").exists():
        src = MASKS / scan / "masks"
        if mask_px == 0:
            (d / "masks").symlink_to(src)
        else:
            morph_masks(src, d / "masks", mask_px)
    return d


def run_one(scan, mask_px=0, dz=0.0, plane_kw=None, **kw):
    PLANE["dz"], PLANE["kw"] = dz, plane_kw or {}
    r = RM._run(scan_dir_for(scan, mask_px), nutrition=False, carve_legacy=True, **kw)
    sup = r["support"]
    return {"items": {str(i["id"]): {"vol": i["volume_ml"], "env": i["volume_envelope_ml"], "carved": i.get("volume_carved_ml"),
                                     "h_mm": i["height_mm"], "fp_cm2": i["footprint_cm2"], "npts": i["n_points"]} for i in r["items"]},
            "carve": sup.get("carve"), "pose": sup.get("pose_correct"), "plane": {k: sup["plane"][k] for k in ("tilt_deg", "n_inliers", "fit_d")}}


VARIANTS = {"base": {}}
for dz in (-3, -2, -1, -0.5, 0.5, 1, 2, 3):
    VARIANTS[f"plane_dz{dz:+g}mm"] = {"dz": dz / 1000}
VARIANTS["plane_fit_thr1mm"] = {"plane_kw": {"dist_thresh": 0.001}}
VARIANTS["plane_fit_thr3mm"] = {"plane_kw": {"dist_thresh": 0.003}}
VARIANTS["plane_fit_band10mm"] = {"plane_kw": {"band": 0.01}}
VARIANTS["plane_fit_band40mm"] = {"plane_kw": {"band": 0.04}}
VARIANTS["plane_fit_seed1"] = {"plane_kw": {"seed": 1}}
VARIANTS["plane_fit_seed2"] = {"plane_kw": {"seed": 2}}
VARIANTS["plane_fit_nonrobust"] = {"plane_kw": {"robust": False}}
for px in (-6, -3, -2, -1, 1, 2, 3, 6):
    VARIANTS[f"mask{px:+d}px"] = {"mask_px": px}
VARIANTS["shell0"] = {"carve_shell_mm": 0.0}
VARIANTS["shell1.4"] = {"carve_shell_mm": 1.4}
for k in (0.5, 0.75, 1.5, 2.0):
    VARIANTS[f"k{k}"] = {"carve_margin_k": k}
for k in (0.5, 0.75, 1.5, 2.0):
    VARIANTS[f"k{k}_shell0"] = {"carve_margin_k": k, "carve_shell_mm": 0.0}
for mm in (1, 2, 3, 4, 6, 8):
    VARIANTS[f"margin{mm}mm"] = {"carve_margin_mm": float(mm)}
    VARIANTS[f"margin{mm}mm_shell0"] = {"carve_margin_mm": float(mm), "carve_shell_mm": 0.0}
VARIANTS["plane_closing"] = {"volume": "plane"}
VARIANTS["posecorr"] = {"pose_correct": True}
VARIANTS["posecorr_shell0.7"] = {"pose_correct": True, "carve_shell_mm": 0.7}
VARIANTS["base_rerun"] = {}


if __name__ == "__main__":
    scan, out = sys.argv[1], Path(sys.argv[2])
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    sh, nsh = map(int, sys.argv[sys.argv.index("--shard") + 1].split("/")) if "--shard" in sys.argv else (0, 1)
    res = json.loads(out.read_text()) if out.exists() else {}
    for n, (tag, kw) in enumerate(VARIANTS.items()):
        if (only and tag not in only) or tag in res or (n % nsh != sh and tag not in ("base", "base_rerun")):
            continue
        t = time.time()
        res[tag] = run_one(scan, **kw)
        res[tag]["sec"] = round(time.time() - t, 1)
        out.write_text(json.dumps(res, indent=1))
        print(tag, {k: round(v["vol"], 1) for k, v in res[tag]["items"].items()}, res[tag]["sec"], flush=True)
