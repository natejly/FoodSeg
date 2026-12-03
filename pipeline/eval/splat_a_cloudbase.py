"""splatfuse stage A baseline for photorealism: the held-out frames rendered from the existing fused COLOURED LiDAR cloud (`eval.heat_field` cloud cache: TSDF-fused points with colours, 24 frames) with a
z-buffered 3 x 3 point splat and 4-px nearest hole filling (the renderer of the earlier P5 arm, docs/SAM_PROMPTING.md), scored on the same ROI pixels as the splat.  OPTIMISTIC for the cloud: its TSDF
fusion used the depth of ALL 24 frames including the held-out ones (the splat never saw them).

    python -m eval.splat_a_cloudbase --list LIST --cloud-dir DIR --a-root ROOT --a-tag a1 --out DIR [--boot 2000]

Pose frame: the cloud's own refined poses (`T` in the cache, OpenCV c2w) for the frame it is rendered into; intrinsics from frames.jsonl.  PSNR / SSIM (11 x 11 Gaussian, masked) / no LPIPS (numpy only).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from eval import splat_core as S

W, H = 960, 720


def render_cloud(pts: np.ndarray, rgb: np.ndarray, T_cv: np.ndarray, K: np.ndarray, full: tuple) -> np.ndarray:
    from scipy.ndimage import distance_transform_edt
    Kr = S.scaled_K(K, full, (W, H))
    Pc = (pts - T_cv[:3, 3]) @ T_cv[:3, :3]
    z = Pc[:, 2]
    ok = z > 0.05
    u = np.round(Pc[ok, 0] / z[ok] * Kr[0, 0] + Kr[0, 2] - 0.5).astype(int)
    v = np.round(Pc[ok, 1] / z[ok] * Kr[1, 1] + Kr[1, 2] - 0.5).astype(int)
    zz, col = z[ok], rgb[ok]
    pix, dep, ids = [], [], []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            x, y = u + dx, v + dy
            m = (x >= 0) & (x < W) & (y >= 0) & (y < H)
            pix.append(y[m] * W + x[m]), dep.append(zz[m]), ids.append(np.nonzero(m)[0])
    pix, dep, ids = np.concatenate(pix), np.concatenate(dep), np.concatenate(ids)
    order = np.lexsort((dep, pix))
    pix, ids = pix[order], ids[order]
    first = np.r_[True, pix[1:] != pix[:-1]]
    idm = np.full(H * W, -1, np.int64)
    idm[pix[first]] = ids[first]
    idm = idm.reshape(H, W)
    empty = idm < 0
    if empty.any() and (~empty).any():
        d, (iy, ix) = distance_transform_edt(empty, return_indices=True)
        fill = empty & (d <= 4)
        idm[fill] = idm[iy[fill], ix[fill]]
    img = np.zeros((H, W, 3), np.float32)
    okp = idm >= 0
    img[okp] = col[idm[okp]].astype(np.float32) / 255.0
    return img


def ssim_masked(a: np.ndarray, b: np.ndarray, m: np.ndarray) -> float:
    from scipy.ndimage import gaussian_filter
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    vals = []
    for ch in range(3):
        x, y = a[..., ch], b[..., ch]
        mx, my = gaussian_filter(x, 1.5), gaussian_filter(y, 1.5)
        vx, vy, cxy = gaussian_filter(x * x, 1.5) - mx ** 2, gaussian_filter(y * y, 1.5) - my ** 2, gaussian_filter(x * y, 1.5) - mx * my
        vals.append(((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2)))
    return float(np.mean(np.mean(vals, 0)[m]))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--cloud-dir", type=Path, required=True)
    ap.add_argument("--a-root", type=Path, required=True)
    ap.add_argument("--a-tag", default="a1")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    a.out.mkdir(parents=True, exist_ok=True)
    res = {}
    for sset, d in lines:
        sd = Path(d)
        fj, fc = a.a_root / a.a_tag / f"{sd.name}.json", a.cloud_dir / f"{sd.name}.cloud.npz"
        if not fj.exists() or not fc.exists():
            continue
        z = json.loads(fj.read_text())
        if "error" in z:
            continue
        c = np.load(fc, allow_pickle=True)
        pts, rgb, Tc = c["pts"].astype(np.float64), c["rgb"], c["T"]
        rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
        ho = z["heldout_positions"]
        box = z["box"]
        poses = np.stack([np.eye(4)] * len(rows))                      # only the LiDAR ROI mask needs poses: use the cloud's own
        for k in range(len(rows)):
            poses[k] = Tc[k] @ S.C.CV
        v = S.load_views(sd, poses, ho)
        roi = S.upsample_mask(S.roi_masks(v, np.array(box["lo"]), np.array(box["hi"]), 1), (W, H))
        ps, ss = [], []
        for k, p in enumerate(ho):
            img = render_cloud(pts, rgb, Tc[p], np.array(rows[p]["intrinsics"], float), v.rgb_size)
            gt = S.read_rgb(sd, int(rows[p]["index"]), (W, H))
            m = roi[k]
            ps.append(S.psnr_masked(img, gt, m)), ss.append(ssim_masked(img, gt, m))
        res[sd.name] = {"psnr": float(np.mean(ps)), "ssim": float(np.mean(ss)), "splat_psnr": z["heldout"]["psnr"], "splat_ssim": z["heldout"]["ssim"]}
        print(sd.name, {k: round(x, 3) for k, x in res[sd.name].items()}, flush=True)
    (a.out / "cloud_baseline.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
