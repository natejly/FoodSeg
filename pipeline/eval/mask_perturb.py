"""Deterministic mask perturbations for the mask-error robustness runs (support_local / halo_fix / mask_carve are the flags that consume masks).

  spec (JSON dict, all keys optional, applied in this order):
    {"dilate": k}            grow (k > 0) or shrink (k < 0) every food label by |k| mask px (Euclidean disc), k in -3..3 is the tested range;
                             growth never overwrites another food label, shrinking turns the label into 0 (background)
    {"noise": sigma}         smooth random displacement of the boundary: every label map is warped (nearest neighbour) by a Gaussian random
                             field of std `sigma` px and correlation length `noise_len` px (default 8); sigma ~1-2 px
    {"seed": n}              base seed (default 0); each frame uses seed_for(n, file name), so a run is reproducible for any shard order
  Food labels are 1..252; 0 background, 253 clutter, 254 container are never dilated/eroded (they only yield to a growing food label).
  Pixel units are those of the STORED mask (960 px long side for the pipeline's own masks; MF3D/NV-3D GT masks at their render size).

Library:  perturb_label_map(m, spec, key)  ->  uint array;   perturb_dir(src_masks_dir, dst_masks_dir, spec)  copies every non-PNG file
(instances.json, ...) and perturbs every PNG.   CLI:  python -m eval.mask_perturb SRC_MASKS DST_MASKS '{"dilate":2}'
Hook: eval/mf3d_e2e_run.py --mask-perturb '{"dilate":2}' (mode A; mode B with --reuse-masks) writes RES/maskperturb/<variant>/<key>/masks and passes it to run_meal.
"""
from __future__ import annotations

import json
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

FOOD_MAX = 252


def seed_for(seed: int, key: str) -> int:
    return (int(seed) * 1_000_003 + zlib.crc32(str(key).encode())) % (2 ** 32)


def _morph(m: np.ndarray, k: int) -> np.ndarray:
    out = m.copy()
    for lab in (int(v) for v in np.unique(m) if 0 < v <= FOOD_MAX):
        b = m == lab
        if k < 0:
            out[b & (ndimage.distance_transform_edt(b) <= -k)] = 0
        else:
            grow = (ndimage.distance_transform_edt(~b) <= k) & ~b & ((out == 0) | (out > FOOD_MAX))
            out[grow] = lab
    return out


def _warp(m: np.ndarray, sigma: float, length: float, rng: np.random.Generator) -> np.ndarray:
    def field():
        f = ndimage.gaussian_filter(rng.standard_normal(m.shape), length, mode="wrap")
        return f * sigma / max(f.std(), 1e-9)
    dy, dx = field(), field()
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    return ndimage.map_coordinates(m, [yy + dy, xx + dx], order=0, mode="nearest")


def perturb_label_map(m: np.ndarray, spec: dict, key: str = "") -> np.ndarray:
    out = np.asarray(m)
    if spec.get("dilate"):
        out = _morph(out, int(spec["dilate"]))
    if spec.get("noise"):
        out = _warp(out, float(spec["noise"]), float(spec.get("noise_len", 8)), np.random.default_rng(seed_for(spec.get("seed", 0), key)))
    return out.astype(m.dtype)


def perturb_dir(src: Path, dst: Path, spec: dict) -> Path:
    """Perturbed copy of a masks directory (label PNGs perturbed, everything else copied). Returns dst."""
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.iterdir()):
        if f.suffix == ".png":
            m = np.asarray(Image.open(f))
            Image.fromarray(perturb_label_map(m, spec, f.name)).save(dst / f.name)
        elif f.is_file():
            shutil.copy(f, dst / f.name)
    return dst


if __name__ == "__main__":
    perturb_dir(Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3]))
