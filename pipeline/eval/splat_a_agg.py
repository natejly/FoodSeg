"""splatfuse stage A aggregation (docs/SPLAT_FUSION.md section 2): held-out view quality, depth error vs the raw LiDAR (paired on the same pixels), metric scale, cost; pilot arms; real scans.

    python -m eval.splat_a_agg --root ROOT --out DIR [--a1 a1] [--arms a2,a3] [--real-tag a1_real] [--pilot s901000,...] [--boot 2000]

ROOT/<tag>/<scene>.json are eval.splat_run outputs.  Scene-clustered bootstrap (2000, seed 0).  Pure numpy.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

REGIONS = ("all", "food", "edge", "plate")


def boot(vals, n=2000, seed=0, stat=np.median):
    v = np.asarray(vals, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    est = np.array([stat(v[rng.integers(0, len(v), len(v))]) for _ in range(n)])
    return float(stat(v)), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def fmt(t, d=2):
    return "n/a" if not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def load(root: Path, tag: str) -> dict:
    out = {}
    for f in sorted((root / tag).glob("s*.json")) + sorted((root / tag).glob("2*.json")):
        z = json.loads(f.read_text())
        if "error" not in z and z.get("heldout"):
            out[z["scene"]] = z
    return out


def dish_of(scene: str) -> str:
    return "plate" if int(scene[1:]) % 2 == 0 else "bowl"


def metric(z, k):
    return z["heldout"].get(k, float("nan"))


def depth(z, grp, reg, k="med_abs_mm"):
    return z["heldout"]["depth"].get(grp, {}).get(reg, {}).get(k, float("nan"))


def table_quality(R: dict, n: int) -> list[str]:
    L = ["| set | n | PSNR dB | SSIM | LPIPS | PSNR dB native 1920x1440 | PSNR dB food + dish pixels | PSNR dB food pixels |", "|---|---|---|---|---|---|---|---|"]
    sets = {"all": list(R), "even (plates, tune half)": [s for s in R if int(s[1:]) % 2 == 0], "odd (bowls, check half)": [s for s in R if int(s[1:]) % 2 == 1]}
    for name, sc in sets.items():
        if not sc:
            continue
        row = [fmt(boot([metric(R[s], k) for s in sc], n), 2 if k == "psnr" else 3) for k in ("psnr", "ssim", "lpips")] + [fmt(boot([metric(R[s], "psnr_full") for s in sc], n)), fmt(boot([metric(R[s], "psnr_obj") for s in sc], n)), fmt(boot([metric(R[s], "psnr_food") for s in sc], n))]
        L.append(f"| {name} | {len(sc)} | " + " | ".join(row) + " |")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--a1", default="a1")
    ap.add_argument("--arms", default="a2,a3")
    ap.add_argument("--real-tag", default="a1_real")
    ap.add_argument("--pilot", default="s901000,s901002,s902004,s901001,s901007,s901009")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    n = a.boot
    R = load(a.root, a.a1)
    res: dict = {"n_scenes": len(R)}
    L = [f"# Stage A: LiDAR-supervised splat, held-out frames 3 / 9 / 15 / 21 (A1 = 2D surfels + LiDAR depth loss), {len(R)} DEV scenes", ""]
    L += ["## Held-out view quality (ROI pixels; median over scenes [scene-clustered 95 % CI])"] + table_quality(R, n) + [""]
    # ---- depth, paired
    L += ["## Depth error on the held-out frames vs the clean GT depth (median abs mm per scene, then median over scenes; paired = pixels where both splat and LiDAR have a value)",
          "| region | splat | raw LiDAR | paired splat - LiDAR | splat signed bias | LiDAR signed bias | scenes splat better |", "|---|---|---|---|---|---|---|"]
    res["depth"] = {}
    for reg in REGIONS:
        s = np.array([depth(z, "paired_splat", reg) for z in R.values()])
        l = np.array([depth(z, "paired_lidar", reg) for z in R.values()])
        sb = np.array([depth(z, "paired_splat", reg, "bias_mm") for z in R.values()])
        lb = np.array([depth(z, "paired_lidar", reg, "bias_mm") for z in R.values()])
        d = s - l
        res["depth"][reg] = {"splat": boot(s, n), "lidar": boot(l, n), "diff": boot(d, n), "bias_splat": boot(sb, n), "bias_lidar": boot(lb, n), "better": int((d < 0).sum()), "n": int(np.isfinite(d).sum())}
        L.append(f"| {reg} | {fmt(boot(s, n))} | {fmt(boot(l, n))} | {fmt(boot(d, n))} | {fmt(boot(sb, n))} | {fmt(boot(lb, n))} | {int((d < 0).sum())} / {int(np.isfinite(d).sum())} |")
    vl = np.array([depth(z, "vs_lidar", "all") for z in R.values()])
    L += ["", f"Splat depth vs the raw LiDAR on the held-out frames (what the splat never saw): median abs {fmt(boot(vl, n))} mm.", ""]
    # ---- scale
    sc = np.array([abs(z["scale_check"]["scale_pct"]) for z in R.values()])
    rd = np.array([abs(z["heldout"]["depth_ratio_median"] - 1) * 100 for z in R.values()])
    res["scale"] = {"abs_scale_pct_max": float(sc.max()), "abs_ratio_pct_max": float(rd.max()), "abs_scale_pct": boot(sc, n), "abs_ratio_pct": boot(rd, n)}
    L += ["## Metric scale", f"|Sim(3) scale of the opaque Gaussian centres vs the fused LiDAR cloud| %: median {fmt(boot(sc, n), 3)}, max {sc.max():.3f}; |median rendered / LiDAR depth - 1| % on the held-out frames: median {fmt(boot(rd, n), 3)}, max {rd.max():.3f}.",
          f"Mean nearest distance of the Gaussian centres to the LiDAR cloud: median {fmt(boot([z['scale_check']['mean_nn_mm'] for z in R.values()], n))} mm.", ""]
    # ---- cost
    L += ["## Cost (one H100 or the local RTX 2060 as recorded per run; see the `torch` / device fields)",
          f"fit seconds {fmt(boot([z['fit_seconds'] for z in R.values()], n), 0)}, peak GPU MB {fmt(boot([z['gpu_mb'] for z in R.values()], n), 0)}, Gaussians {fmt(boot([z['n_gaussians'] for z in R.values()], n), 0)}, splat file MB {fmt(boot([z.get('splat_mb') or np.nan for z in R.values()], n), 1)}.", ""]
    # ---- decision rule
    ps, ls = np.median([metric(z, "psnr") for z in R.values()]), np.median([metric(z, "lpips") for z in R.values()])
    a_ok = ps >= 24 and ls <= 0.35
    b_ok = res["depth"]["plate"]["diff"][2] < 0 and res["depth"]["food"]["diff"][2] < 0 and res["depth"]["edge"]["diff"][0] <= 0.5
    c_ok = res["scale"]["abs_ratio_pct_max"] <= 0.3 and res["scale"]["abs_scale_pct_max"] <= 0.5
    res["decision"] = {"a_photoreal": bool(a_ok), "b_depth": bool(b_ok), "c_metric_scale": bool(c_ok), "psnr_median": float(ps), "lpips_median": float(ls)}
    L += ["## Pre-declared decision rule (docs/SPLAT_FUSION.md section 2)", f"(a) PSNR median {ps:.2f} >= 24 dB and LPIPS median {ls:.3f} <= 0.35: {'PASS' if a_ok else 'FAIL'};  (b) splat depth error below the raw LiDAR at plate and food with the paired CI excluding 0, food-edge difference <= +0.5 mm: {'PASS' if b_ok else 'FAIL'};  (c) |ratio - 1| <= 0.3 % and |Sim(3) scale| <= 0.5 % on every scene: {'PASS' if c_ok else 'FAIL'}.", ""]
    # ---- pilot arms
    pil = [s for s in a.pilot.split(",") if s in R]
    arms = {a.a1: R}
    for t in a.arms.split(","):
        if t:
            arms[t] = load(a.root, t)
    if len(arms) > 1 and pil:
        L += [f"## Pilot arms on {len(pil)} scenes ({', '.join(pil)}): per-scene means; A1 = 2D surfels + depth loss, A2 = 3DGS + depth loss, A3 = 2D surfels without depth loss", "| arm | scenes | PSNR | SSIM | LPIPS | depth plate (mm, vs clean) | depth food | depth edge | median depth ratio |max dev| % | fit s |", "|---|---|---|---|---|---|---|---|---|---|"]
        res["pilot"] = {}
        for t, Rt in arms.items():
            sc_ = [s for s in pil if s in Rt]
            if not sc_:
                continue
            g = lambda f: np.mean([f(Rt[s]) for s in sc_])                                           # noqa: E731
            row = {"psnr": g(lambda z: metric(z, "psnr")), "ssim": g(lambda z: metric(z, "ssim")), "lpips": g(lambda z: metric(z, "lpips")), "plate": g(lambda z: depth(z, "paired_splat", "plate")),
                   "food": g(lambda z: depth(z, "paired_splat", "food")), "edge": g(lambda z: depth(z, "paired_splat", "edge")), "ratio_dev": max(abs(Rt[s]["heldout"]["depth_ratio_median"] - 1) * 100 for s in sc_), "fit_s": g(lambda z: z["fit_seconds"])}
            res["pilot"][t] = {"n": len(sc_), **row}
            L.append(f"| {t} | {len(sc_)} | {row['psnr']:.2f} | {row['ssim']:.3f} | {row['lpips']:.3f} | {row['plate']:.2f} | {row['food']:.2f} | {row['edge']:.2f} | {row['ratio_dev']:.3f} | {row['fit_s']:.0f} |")
        L.append("")
        lid = np.mean([depth(R[s], "paired_lidar", "plate") for s in pil]), np.mean([depth(R[s], "paired_lidar", "food") for s in pil]), np.mean([depth(R[s], "paired_lidar", "edge") for s in pil])
        L += [f"Raw LiDAR on the same pilot scenes (paired pixels): plate {lid[0]:.2f}, food {lid[1]:.2f}, edge {lid[2]:.2f} mm.", ""]
    # ---- real
    RR = load(a.root, a.real_tag)
    if RR:
        L += ["## Real scans (held-out frames between the 24 train frames; no GT depth, so depth is vs the raw LiDAR only)", "| scan | PSNR | SSIM | LPIPS | PSNR native | splat vs LiDAR (mm, median abs) | median depth ratio | Sim(3) scale % | fit s | Gaussians |", "|---|---|---|---|---|---|---|---|---|---|"]
        res["real"] = {}
        for s, z in RR.items():
            h = z["heldout"]
            res["real"][s] = {"psnr": h["psnr"], "ssim": h["ssim"], "lpips": h.get("lpips"), "ratio": h["depth_ratio_median"], "scale_pct": z["scale_check"]["scale_pct"]}
            L.append(f"| {s} | {h['psnr']:.2f} | {h['ssim']:.3f} | {h.get('lpips', float('nan')):.3f} | {h.get('psnr_full', float('nan')):.2f} | {depth(z, 'vs_lidar', 'all'):.2f} | {h['depth_ratio_median']:.4f} | {z['scale_check']['scale_pct']:+.3f} | {z['fit_seconds']:.0f} | {z['n_gaussians']} |")
        L.append("")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "A_scores.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "A_scores.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
