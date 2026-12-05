"""F7 on analytic shapes: the measured bias of the production silhouette test next to the predictions committed before it was run (results/voldial/f7/analytic_predictions.json).

    cd pipeline && PYTHONPATH=..:. python3 -m tools.voldial_hull_analytic [--out results/voldial/f7/analytic_measured.json] [--mw 960]

Per shape x capture x candidate set (prism = the pipeline's plane-closed candidates, free = a generous box) x setting dXmY (d pixels at 1920 width, m votes), at mask width --mw (default 960):
the bias of H_only in % of the true volume as measured with eval.voldial_hull.silhouette_votes (perfect ray-cast masks, exact poses), the oracle's value where it is exact (d = 0 for every shape, d > 0 for the sphere)
and the committed prediction.  Also the pose-misalignment run on the sphere (T6): 1 mm rms translation per view, masks from the true poses.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import voldial_hull as H
from tests import hull_synth as S


def _views(Ts):
    K, depth = S.K_depth(), np.zeros((S.DH, S.DW), np.float32)
    return [(K, T, depth) for T in Ts]


def staircase(widths=(1920, 960, 480), d_list=(0.0, 2.0, 4.0, 8.0), D: float = 0.35) -> dict:
    """Effective dilation of a digital disc: the image of the sphere (aimed at its centre) is a disc of radius rho = f r / sqrt(D^2 - r^2) pixels (1920 wide); for each mask width and d the radius (averaged over 720 directions)
    at which the signed distance of eval.voldial_hull.MaskSDF crosses d_eff = d mw / 1920, minus (rho + d), in pixels of the 1920-wide image.  The excess over the exact offset is the staircase of the digital mask."""
    sh = S.Sphere()
    T = S.look_at_cv(sh.centre + np.array([D, 0, 0]), sh.centre)
    rho = S.FX * sh.r / np.sqrt(D ** 2 - sh.r ** 2)
    out: dict = {"rho_px_1920": float(rho)}
    ang = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    for mw in widths:
        s = mw / S.RGB_W
        mask = S.render_mask(sh, T, mw)
        sdf = H.MaskSDF(mask, 8 * s)
        cx, cy = 960 * s, 720 * s
        row = {}
        for d in d_list:
            de = d * s
            rr = np.linspace(rho * s - 3, rho * s + de + 3, 400)
            radii = []
            for a in ang:
                v = sdf.at(cx + rr * np.cos(a), cy + rr * np.sin(a))
                k = int(np.argmax(v > de))
                if v[k] > de:
                    radii.append(rr[k])
            row[f"d{d:g}"] = float(np.mean(radii) / s - (rho + d))
        out[f"mw{mw}"] = row
    return out


def measure(mw: int = 960, vox: float = S.VOX) -> dict:
    pred = {(r["shape"], r["capture"], r["candidates"]): r for r in json.loads((Path(__file__).resolve().parents[2] / "results/voldial/f7/analytic_predictions.json").read_text())["rows"]}
    rows = []
    for sname in S.SHAPES:
        sh = S.make_shape(sname)
        vt = sh.volume_ml()
        for cap in S.CAPTURES:
            Ts = S.cameras(cap, sh.centre)
            masks = [S.render_mask(sh, T, mw) for T in Ts]
            for cname, X in (("prism", S.prism_X(sh, vox)), ("free", S.free_X(sh, vox))):
                d_list = [0.0, 2.0, 4.0, 8.0]
                votes, info = H.silhouette_votes(X, _views(Ts), lambda k: masks[k], d_list)
                p = pred[(sname, cap, cname)]
                row = {"shape": sname, "capture": cap, "candidates": cname, "mask_w": mw, "true_ml": vt, "n_views_used": info["n_used"], "cand_bias_pct": p["cand_bias_pct"]}
                for i, d in enumerate(d_list):
                    for m in S.M_VOTES:
                        key = f"d{d:g}m{m}"
                        row[key] = 100 * ((votes[i] < m).sum() * vox ** 3 * 1e6 / vt - 1)
                        if key in p:
                            row[f"pred_{key}"] = p[key]
                rows.append(row)
    # pose misalignment, sphere T6, prism candidates
    sh = S.Sphere()
    X = S.prism_X(sh, vox)
    Ts = S.cameras("T6", sh.centre)
    masks = [S.render_mask(sh, T, mw) for T in Ts]
    rng = np.random.default_rng(20261205)
    Tp = []
    for T in Ts:
        T2 = T.copy()
        T2[:3, 3] += rng.normal(0.0, 1e-3 / np.sqrt(3.0), 3)
        Tp.append(T2)
    d_list = [2.0, 4.0, 8.0]
    ex, _ = H.silhouette_votes(X, _views(Ts), lambda k: masks[k], d_list)
    pe, _ = H.silhouette_votes(X, _views(Tp), lambda k: masks[k], d_list)
    pose = {f"d{d:g}m{m}": {"exact_poses_pct": 100 * ((ex[i] < m).sum() * vox ** 3 * 1e6 / sh.volume_ml() - 1), "misaligned_1mm_pct": 100 * ((pe[i] < m).sum() * vox ** 3 * 1e6 / sh.volume_ml() - 1)}
            for i, d in enumerate(d_list) for m in S.M_VOTES}
    return {"mask_w": mw, "vox_mm": vox * 1e3, "rows": rows, "pose_misalignment_sphere_T6_prism": pose, "staircase_excess_px_of_1920": staircase()}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--mw", type=int, default=960)
    a = ap.parse_args(argv)
    res = measure(a.mw)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    for r in res["rows"]:
        keys = [k for k in r if k.startswith("d") and k.endswith("m1")]
        print(f'{r["shape"]:10s} {r["capture"]} {r["candidates"]:5s} cand {r["cand_bias_pct"]:+7.2f} | ' + " ".join(f'{k}={r[k]:+6.2f}' + (f'({r["pred_" + k]:+.2f})' if "pred_" + k in r else "") for k in keys))
    print("pose:", {k: (round(v["exact_poses_pct"], 2), round(v["misaligned_1mm_pct"], 2)) for k, v in res["pose_misalignment_sphere_T6_prism"].items()})


if __name__ == "__main__":
    main()
