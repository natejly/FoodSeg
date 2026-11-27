"""Real vs legacy-sim vs iphone_v1-sim sensor statistics on analytic plate scenes (no Blender), plus edge-ramp fitting.

    python -m eval.lidar_validate OUT.json [--real real_stats.json] [--seeds 6] [--fit-edge]

Scene: table plane, a 8 mm plate disc (r 9 cm), a food cylinder (r 4 cm, h 3 cm); 24-view orbit at 0.45 m, elevations 25-60 deg;
the same Acc statistics as for the real scans (synth.lidar_stats). `--fit-edge` grid-searches (edge_sigma_px, edge_shift_px) against
the real normalised edge profile.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from synth.lidar import D_H, D_W, LidarParams, simulate
from synth.lidar_stats import Acc, SD_BINS

W, H = 640, 480
K_HR = np.array([[1606.0 * W / 1920, 0, W / 2], [0, 1606.0 * W / 1920, H / 2], [0, 0, 1.0]])


def lookat(eye, tgt=(0, 0, 0.02)):
    f = np.asarray(tgt, float) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    c2w = np.eye(4)
    c2w[:3, :3] = np.stack([r, u, -f], 1)       # Blender: +X right, +Y up, -Z forward
    c2w[:3, 3] = eye
    return c2w


def render(c2w, plate_h=0.008, food_h=0.03, food_r=0.04, plate_r=0.09):
    v, u = np.mgrid[0:H, 0:W] + 0.5
    dc = np.stack([(u - K_HR[0, 2]) / K_HR[0, 0], -(v - K_HR[1, 2]) / K_HR[1, 1], -np.ones_like(u)], -1)
    dw = dc @ c2w[:3, :3].T
    o = c2w[:3, 3]
    best = np.full(u.shape, np.inf); seg = np.zeros(u.shape, np.uint8)

    def disc(z, rad, label):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (z - o[2]) / dw[..., 2]
        x, y = o[0] + t * dw[..., 0], o[1] + t * dw[..., 1]
        ok = (t > 0) & (np.hypot(x, y) <= rad) & (t < best)
        best[ok] = t[ok]; seg[ok] = label

    disc(0.0, 10.0, 0); disc(plate_h, plate_r, 254)
    disc(plate_h + food_h, food_r, 1)
    a = dw[..., 0] ** 2 + dw[..., 1] ** 2
    b = 2 * (o[0] * dw[..., 0] + o[1] * dw[..., 1]); c = o[0] ** 2 + o[1] ** 2 - food_r ** 2
    disc_ = b * b - 4 * a * c
    with np.errstate(invalid="ignore", divide="ignore"):
        t = (-b - np.sqrt(disc_)) / (2 * a)
    z = o[2] + t * dw[..., 2]
    ok = (disc_ > 0) & (t > 0) & (z >= plate_h) & (z <= plate_h + food_h) & (t < best)
    best[ok] = t[ok]; seg[ok] = 1
    best[~np.isfinite(best)] = 0
    return best.astype(np.float32), seg


def sim_stats(params: LidarParams, seed: int, n_az=24, elevs=(30, 45, 60), dist=0.45) -> dict:
    rng = np.random.default_rng(seed)
    acc = Acc()
    rgb = np.full((H, W, 3), 128, np.uint8)
    Kd = np.diag([D_W / W, D_H / H, 1.0]) @ K_HR
    Kd[0, 2] -= 0.5; Kd[1, 2] -= 0.5
    for i in range(n_az):
        el = np.deg2rad(elevs[i % len(elevs)]); az = 2 * np.pi * i / n_az
        eye = dist * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        c2w = lookat(eye)
        dep, seg = render(c2w)
        s = simulate(dep, rgb, K_HR, rng, params, c2w=c2w, seg=seg)
        m = np.asarray(__import__("PIL.Image", fromlist=["Image"]).fromarray(seg).resize((D_W, D_H), 0)) == 1
        acc.add(s["depth"], s["conf"], Kd, m)
    return acc.summary()


def pooled_real(rows):
    """Median over scans of the scalar stats; the edge profile / confidence from the scans that have them."""
    ok = [r for r in rows if r["scan"] not in ("20261017_201428_scan", "20261017_201507_scan", "20261017_201530_scan")]
    med = lambda k: float(np.median([r[k] for r in ok]))
    out = {"sigma_mad_mm": med("sigma_mad_mm"), "sigma_hp_mm": med("sigma_hp_mm"), "sigma_lowfreq_mm": med("sigma_lowfreq_mm"),
           "bridged_frac_raw": med("bridged_frac_raw"), "n_scans": len(ok)}
    for k in ("autocorr_h", "autocorr_v", "hp_autocorr_h", "hp_autocorr_v"):
        out[k] = {l: float(np.median([r[k][l] for r in ok])) for l in ok[0][k]}
    out["conf_hist"] = list(np.median([r["conf_hist"] for r in ok], 0))
    for k in ("sigma_vs_incidence_mm", "sigma_vs_conf_mm", "sigma_vs_z_mm"):
        keys = sorted({b for r in ok for b in r[k]})
        out[k] = {b: float(np.median([r[k][b][0] for r in ok if b in r[k]])) for b in keys if sum(b in r[k] for r in ok) >= 3}
    pr = [r for r in ok if "edge_profile" in r]
    out["edge_profile"] = {b: float(np.median([r["edge_profile"][b] for r in pr])) for b in pr[0]["edge_profile"]} if pr else None
    out["bleed_px"] = float(np.median([r["bleed_px"] for r in pr])) if pr else None
    return out


def edge_loss(prof, real):
    ks = [str(b) for b in range(-4, 4)]
    return float(np.sqrt(np.mean([(prof[k] - real[k]) ** 2 for k in ks if k in prof and not np.isnan(prof[k])])))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--real", type=Path, default=Path("../results/synth_v5/real_stats.json"))
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--fit-edge", action="store_true")
    a = ap.parse_args()
    real = pooled_real(json.loads(a.real.read_text()))
    res = {"real": real}
    if a.fit_edge:
        grid = []
        for sg in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            for sh in (0.0, 0.5, 1.0):
                p = replace(LidarParams.iphone_v1(), edge_sigma_px=sg, edge_shift_px=sh)
                st = sim_stats(p, 0, n_az=12)
                grid.append((edge_loss({str(k): v for k, v in st["edge_profile"].items()}, {str(k): v for k, v in real["edge_profile"].items()}), sg, sh, st["edge_profile"]))
                print("edge fit", sg, sh, round(grid[-1][0], 4), flush=True)
        res["edge_grid"] = [(l, sg, sh) for l, sg, sh, _ in grid]
    runs = {}
    for name, mk in (("legacy", lambda s: LidarParams.sample(np.random.default_rng([s, 1]))), ("iphone_v1", lambda s: LidarParams.iphone_v1(np.random.default_rng([s, 1])))):
        sts = [sim_stats(mk(s), s) for s in range(a.seeds)]
        runs[name] = sts
        print(name, [round(x["sigma_mad_mm"], 2) for x in sts], flush=True)
    res["sim"] = {k: [{kk: vv for kk, vv in s.items()} for s in v] for k, v in runs.items()}
    a.out.write_text(json.dumps(res, indent=1, default=float))
    res = json.loads(a.out.read_text())
    a.out.with_suffix(".md").write_text(table(res))
    print(table(res))


def _med(sts, f):
    return float(np.median([f(s) for s in sts]))


def table(res, extra: dict | None = None) -> str:
    """Markdown real-vs-sim table; `extra` = {column name: [stats dicts]} (e.g. Blender smoke scans)."""
    real = res["real"]
    cols = {"real iPad (n=%d)" % real["n_scans"]: None, **{k: v for k, v in res["sim"].items()}, **(extra or {})}
    def row(label, fr, fs, fmt="%.2f"):
        cells = [fmt % fr if fr is not None else "-"]
        for k, v in list(cols.items())[1:]:
            try:
                cells.append(fmt % _med(v, fs))
            except (KeyError, TypeError):
                cells.append("-")
        return "| %s | %s |" % (label, " | ".join(cells))
    L = ["| statistic | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    L.append(row("within-frame sigma, MAD (mm)", real["sigma_mad_mm"], lambda s: s["sigma_mad_mm"]))
    L.append(row("  smooth part (mm)", real["sigma_lowfreq_mm"], lambda s: s["sigma_lowfreq_mm"]))
    L.append(row("  3 px high-pass part (mm)", real["sigma_hp_mm"], lambda s: s["sigma_hp_mm"], "%.3f"))
    for l in ("1", "2", "4", "8"):
        L.append(row("autocorr lag %s (h+v)/2" % l, (real["autocorr_h"][l] + real["autocorr_v"][l]) / 2, lambda s, l=l: (s["autocorr_h"][l] + s["autocorr_v"][l]) / 2))
    for l in ("1", "2"):
        L.append(row("high-pass autocorr lag %s" % l, (real["hp_autocorr_h"][l] + real["hp_autocorr_v"][l]) / 2, lambda s, l=l: (s["hp_autocorr_h"][l] + s["hp_autocorr_v"][l]) / 2))
    for b in ("0-25", "25-45", "45-60", "60-75"):
        L.append(row("sigma, incidence %s deg (mm)" % b, real["sigma_vs_incidence_mm"].get(b), lambda s, b=b: s["sigma_vs_incidence_mm"][b][0]))
    for c in ("1", "2"):
        L.append(row("sigma, conf %s (mm)" % c, real["sigma_vs_conf_mm"].get(c), lambda s, c=c: s["sigma_vs_conf_mm"][c][0]))
    for i, nm in enumerate(("conf 0", "conf 1", "conf 2")):
        L.append(row("share %s" % nm, real["conf_hist"][i], lambda s, i=i: s["conf_hist"][i], "%.3f"))
    L.append(row("edge ramp: bridged fraction", real["bridged_frac_raw"], lambda s: s["bridged_frac_raw"]))
    if real.get("edge_profile"):
        for b in ("-2", "-1", "0", "1", "3"):
            L.append(row("edge profile at %s px (0 = outside level, 1 = object top)" % b, real["edge_profile"][b], lambda s, b=b: s["edge_profile"][b]))
        L.append(row("edge bleed outside the mask (px)", real["bleed_px"], lambda s: s["bleed_px"]))
        L.append(row("edge conf-2 share at -1 px", 1.0, lambda s: s["edge_conf2_share"]["-1"], "%.2f"))
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
