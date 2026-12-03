"""Is the underside of a scan usable when an item is rendered flipped?  Per asset: colour of the bottom vs the top of the mesh in its capture pose.

    python -m eval.plating_underside --assets assets_all.jsonl --out underside.json

Vertex colours are sampled from the texture (trimesh `visual.to_color`), 'top' / 'bottom' = the vertices in the upper / lower 15 % of the local z extent (capture pose, Blender import frame).
Reported per asset: mean Lab of each, dE between them, luminance ratio bottom / top, and the share of bottom vertices that are near-black (L < 12).  A scan is photographed from above and the
sides, so a hole-filled or unseen bottom is typically dark or smeared; `plating.max_flip_deg` keeps such sides from facing the camera.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    c = np.asarray(rgb, float) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frac", type=float, default=0.15)
    ap.add_argument("--flip-ok", default=None, help="also write the json list of asset ids whose bottom is close to their top (dE <= --flip-ok-dE) here")
    ap.add_argument("--flip-ok-dE", type=float, default=25.0)
    a = ap.parse_args(argv)
    import trimesh
    from synth.collision import to_blender
    out = {}
    for ln in Path(a.assets).read_text().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        m = trimesh.load(r["path"], force="mesh")
        V = to_blender(np.asarray(m.vertices, float), r["fmt"], r.get("up_axis", "Z"))
        try:
            col = np.asarray(m.visual.to_color().vertex_colors)[:, :3]
        except Exception as e:  # noqa: BLE001
            out[r["id"]] = {"error": repr(e)}
            continue
        z = V[:, 2]
        lo, hi = np.percentile(z, 100 * a.frac), np.percentile(z, 100 * (1 - a.frac))
        top, bot = col[z >= hi], col[z <= lo]
        Lt, Lb = srgb_to_lab(top), srgb_to_lab(bot)
        mt, mb = Lt.mean(0), Lb.mean(0)
        out[r["id"]] = {"category": r["category"], "top_lab": mt.round(1).tolist(), "bottom_lab": mb.round(1).tolist(),
                        "dE_bottom_vs_top": float(np.linalg.norm(mt - mb)), "L_ratio_bottom_over_top": float(mb[0] / max(mt[0], 1e-6)),
                        "bottom_near_black_share": float((Lb[:, 0] < 12).mean()), "bottom_L_std": float(Lb[:, 0].std()), "n_vertices": int(len(V))}
        print(r["id"], out[r["id"]]["dE_bottom_vs_top"], flush=True)
    Path(a.out).write_text(json.dumps(out, indent=1))
    if a.flip_ok:
        Path(a.flip_ok).write_text(json.dumps(sorted(k for k, v in out.items() if v.get("dE_bottom_vs_top", 1e9) <= a.flip_ok_dE and v.get("bottom_near_black_share", 1) < 0.05)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
