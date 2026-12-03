"""splatfuse stage B: how do the novel-view splat renders look where no real frame saw (docs/SPLAT_FUSION.md section 3).

    python -m eval.splat_b_sheet --list LIST --renders DIR --refit-dir DIR --out DIR [--only a,b] [--views top,o45_0,o45_180,r30_90]

Per scene and novel view: every render pixel (stride 8) with splat alpha > 0.5 is lifted through the splat depth and tested against the 24 REAL frames: seen = projects inside a frame whose LiDAR depth (conf >= 1)
agrees within 6 mm.  Reports the share of unseen render pixels per view and writes a JPEG montage (render | the same render with unseen pixels tinted red) for the chosen views.  CPU only (numpy, PIL).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from eval import splat_core as S


def unseen_map(depth: np.ndarray, alpha: np.ndarray, K: np.ndarray, T_cv: np.ndarray, real, stride: int = 8, tol: float = 0.006) -> tuple[np.ndarray, float]:
    """(bool map at stride resolution: True = unseen, share of unseen among opaque pixels)."""
    h, w = depth.shape
    vv, uu = np.mgrid[stride // 2:h:stride, stride // 2:w:stride]
    z = depth[vv, uu].astype(np.float64)
    ok = (alpha[vv, uu] > 127) & (z > 0.05)
    P = np.stack([(uu + 0.5 - K[0, 2]) * z / K[0, 0], (vv + 0.5 - K[1, 2]) * z / K[1, 1], z], -1) @ T_cv[:3, :3].T + T_cv[:3, 3]
    seen = np.zeros(z.shape, bool)
    for r in real:
        Pc = (P.reshape(-1, 3) - r["T"][:3, 3]) @ r["T"][:3, :3]
        zz = Pc[:, 2]
        u = np.floor(Pc[:, 0] / np.maximum(zz, 1e-6) * r["K"][0, 0] + r["K"][0, 2]).astype(int)
        v = np.floor(Pc[:, 1] / np.maximum(zz, 1e-6) * r["K"][1, 1] + r["K"][1, 2]).astype(int)
        H, W = r["depth"].shape
        inb = (zz > 0.05) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        d = r["depth"][np.clip(v, 0, H - 1), np.clip(u, 0, W - 1)]
        c = r["conf"][np.clip(v, 0, H - 1), np.clip(u, 0, W - 1)]
        seen |= (inb & (d > 0) & (c >= 1) & (np.abs(d - zz) < tol)).reshape(z.shape)
    uns = ok & ~seen
    return uns, float(uns.sum() / max(ok.sum(), 1))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--renders", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--views", default="top,o45_0,o45_180,r30_90")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    a.out.mkdir(parents=True, exist_ok=True)
    res = {}
    for sset, d in lines:
        sd = Path(d)
        rd = a.renders / sd.name
        if not (rd / "meta.json").exists():
            continue
        meta = json.loads((rd / "meta.json").read_text())
        K0 = np.array(meta["K"], float)
        poses = S.shipped_poses(sd, a.refit_dir)
        v = S.load_views(sd, poses, list(range(len(poses))))
        real = [{"T": v.T_cv[k], "K": C_depthK(v.K[k], v.rgb_size, v.depth_size), "depth": v.depth[k], "conf": v.conf[k]} for k in range(len(v.index))]
        res[sd.name] = {}
        tiles = []
        for vw in meta["views"]:
            z = np.load(rd / f"{vw['name']}.depth.npz")
            uns, share = unseen_map(z["depth"].astype(np.float32), z["alpha"], K0, np.array(vw["T_cv"]), real)
            res[sd.name][vw["name"]] = share
            if vw["name"] in a.views.split(","):
                im = np.asarray(Image.open(rd / f"{vw['name']}.jpg").convert("RGB").resize((480, 360), Image.BILINEAR)).copy()
                m = np.asarray(Image.fromarray(uns.astype(np.uint8) * 255).resize((480, 360), Image.NEAREST)) > 0
                tint = im.copy()
                tint[m] = (0.5 * tint[m] + 0.5 * np.array([255, 0, 0])).astype(np.uint8)
                tiles.append(np.concatenate([im, tint], 0))
        if tiles:
            Image.fromarray(np.concatenate(tiles, 1)).save(a.out / f"{sd.name}.novel.jpg", quality=80)
        print(sd.name, {k: round(x, 3) for k, x in res[sd.name].items()}, flush=True)
    (a.out / "novel_unseen.json").write_text(json.dumps(res, indent=1))


def C_depthK(K, full, dsize):
    return S.scaled_K(K, full, dsize)


if __name__ == "__main__":
    main()
