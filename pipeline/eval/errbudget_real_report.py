"""Tables for the real-scan error budget from results/error_budget/real/runs/*_sh*.json (written by errbudget_real_run.py).

Writes results/error_budget/real/tables.md and tables.json. Truth: kiwi 90.5 mL, sweet potato 252 mL (data/demo_truth.json, NOT a measurement; see part report).
Bootstrap = 10000 resamples of the SCANS (2 clusters, 2 items each); with 2 clusters only {A,A},{A,B},{B,B} exist, so the interval is
the range of those three, reported because the brief asks for it, not because it is a real 95 % CI.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results/error_budget/real"
SCANS = ["20261017_212836_scan", "20261017_213105_scan"]
GT = {"kiwi": 90.5, "sweet potato": 252.0}
ITEMS = [(s, n) for s in SCANS for n in ("kiwi", "sweet potato")]
rng = np.random.default_rng(0)

runs = {s: {} for s in SCANS}
for s in SCANS:
    reps = []
    for f in sorted((R / "runs").glob(f"{s}_sh*.json")):
        for tag, v in json.loads(f.read_text()).items():
            if tag in ("base", "base_rerun"):
                reps.append(v)
            else:
                runs[s][tag] = v
    runs[s]["_reps"] = reps


def vols(run, s):
    """{kiwi: mL, sweet potato: mL}: the smaller item is the kiwi (checked on the masks: ids 1 / 2)."""
    it = sorted(run["items"].values(), key=lambda i: i["env"])
    return {"kiwi": it[0]["vol"], "sweet potato": it[1]["vol"]} if len(it) == 2 else None


def carved_env(run):
    it = sorted(run["items"].values(), key=lambda i: i["env"])
    return it


base = {}
noise = {}
for s in SCANS:
    V = [vols(r, s) for r in runs[s]["_reps"]]
    base[s] = {n: float(np.mean([v[n] for v in V])) for n in GT}
    noise[s] = {n: (float(np.std([v[n] for v in V], ddof=1)), float(min(v[n] for v in V)), float(max(v[n] for v in V)), len(V)) for n in GT}


def signed(v, n):
    return 100 * (v / GT[n] - 1)


def row(tag):
    """4 signed errors, or None if any scan lacks the variant (or has a non-2-item result)."""
    out = []
    for s, n in ITEMS:
        r = base[s] if tag == "base" else (vols(runs[s][tag], s) if tag in runs[s] else None)
        if r is None:
            return None
        out.append(signed(r[n], n))
    return np.array(out)


def stat(e, idx=None):
    e = e if idx is None else e[idx]
    return float(np.median(np.abs(e)))


def boot_delta(e, e0, B=10000):
    """paired bootstrap over scans of the change in median APE (variant - default)."""
    cl = np.array([0, 0, 1, 1])
    d = []
    for _ in range(B):
        pick = rng.integers(0, 2, 2)
        idx = np.concatenate([np.nonzero(cl == p)[0] for p in pick])
        d.append(stat(e, idx) - stat(e0, idx))
    return np.percentile(d, [2.5, 97.5])


e0 = row("base")
tags = ["base"] + [t for t in dict.fromkeys(t for s in SCANS for t in runs[s]) if t != "_reps"]
lines = ["| variant | kiwi 212836 | sweet pot. 212836 | kiwi 213105 | sweet pot. 213105 | median APE | mean APE | median signed | d median APE vs default [boot over 2 scans] | d mean APE | margin mm (212836/213105) | carve on (212836/213105) |", "|" + "---|" * 12]
tab = {}
for t in tags:
    e = row(t)
    if e is None:
        continue
    lo, hi = boot_delta(e, e0) if t != "base" else (0, 0)
    mg = [runs[s][t]["carve"]["margin_mm"] if t in runs[s] and runs[s][t].get("carve") else None for s in SCANS] if t != "base" else \
        [runs[s]["_reps"][0]["carve"]["margin_mm"] for s in SCANS]
    tab[t] = {"signed": e.tolist(), "median_ape": stat(e), "mean_ape": float(np.abs(e).mean()), "median_signed": float(np.median(e)), "d_median_ape": stat(e) - stat(e0), "ci": [float(lo), float(hi)]}
    lines.append(f"| {t} | " + " | ".join(f"{x:+.1f}" for x in e) + f" | {stat(e):.1f} | {np.abs(e).mean():.1f} | {np.median(e):+.1f} | {stat(e) - stat(e0):+.2f} [{lo:+.2f}, {hi:+.2f}] | {np.abs(e).mean() - np.abs(e0).mean():+.2f} | "
                 + "/".join("-" if m is None else f"{m:.1f}" for m in mg) + " | " + "/".join(("-" if (t != "base" and t not in runs[s]) else ("yes" if (runs[s]["_reps"][0] if t == "base" else runs[s][t])["carve"] and (runs[s]["_reps"][0] if t == "base" else runs[s][t])["carve"]["used"] else "NO")) for s in SCANS) + " |")

out = ["## Default and run-to-run noise (8 replicate runs per scan: base + base_rerun in each of 4 array shards, cluster code copy without the RNG-seed fix)",
       "| scan | item | mean mL | sd mL | min-max mL | n runs | signed err of mean % | sd as % of GT |", "|---|---|---|---|---|---|---|---|"]
for s in SCANS:
    for n in GT:
        sd, lo, hi, k = noise[s][n]
        out.append(f"| {s[:15]} | {n} | {base[s][n]:.1f} | {sd:.2f} | {lo:.1f}-{hi:.1f} | {k} | {signed(base[s][n], n):+.2f} | {100 * sd / GT[n]:.2f} |")
out += ["", "## All variants (signed % error per item-measurement; default row = mean of the 8 replicates)", *lines]

# ---- per-item sensitivities: slope of volume change (% of the default volume) per mm of plane shift / per px of mask shift
def pct(tag, s, n):
    r = vols(runs[s][tag], s) if tag in runs[s] else None
    return None if r is None else 100 * (r[n] / base[s][n] - 1)


def fmt(tag, s, n):
    v = pct(tag, s, n)
    off = tag in runs[s] and runs[s][tag].get("carve") and not runs[s][tag]["carve"]["used"]
    return "-" if v is None else f"{v:+.1f}" + ("*" if off else "")


out += ["", "## Sensitivities (change in volume, % of default volume; * = auto gate fell back to plane closing, i.e. carving was OFF)", "| item | " + " | ".join(f"plane {d:+g} mm" for d in (-3, -2, -1, 1, 2, 3)) + " |", "|" + "---|" * 7]
for s, n in ITEMS:
    out.append(f"| {s[9:15]} {n} | " + " | ".join(fmt(f"plane_dz{d:+g}mm", s, n) for d in (-3, -2, -1, 1, 2, 3)) + " |")
out += ["", "| item | " + " | ".join(f"mask {p:+d} px" for p in (-6, -3, -2, -1, 1, 2, 3, 6)) + " |", "|" + "---|" * 9]
for s, n in ITEMS:
    out.append(f"| {s[9:15]} {n} | " + " | ".join(fmt(f"mask{p:+d}px", s, n) for p in (-6, -3, -2, -1, 1, 2, 3, 6)) + " |")

# ---- mask boundary statistics (mask long side 960 px; 1 mask px = 2 RGB px, ~0.37 mm at 0.3 m)
mstat = {}
M = Path("/Users/natejly/Desktop/Thesis/results/real_meals")
st = ndimage.generate_binary_structure(2, 1)
for s in SCANS:
    areas = {1: [], 2: []}
    bnd = {1: [], 2: []}
    for p in sorted((M / s / "masks").glob("*.png")):
        m = np.asarray(Image.open(p))
        for lab, item in ((1, 1), (2, 2), (3, 2)):
            b = m == lab
            if b.any():
                areas[item].append(int(b.sum()))
                bnd[item].append(int((b & ~ndimage.binary_erosion(b, st)).sum()))
    mstat[s] = {k: {"frames_visible": len(areas[k]), "median_area_px": float(np.median(areas[k])) if areas[k] else None,
                    "dA_over_A_per_px_pct": float(100 * np.median(np.array(bnd[k]) / np.array(areas[k]))) if areas[k] else None} for k in areas}
out += ["", "## Mask boundary statistics (label ids as in the lift: 1, 2; 3 merged into 2; median over frames where visible)", "| scan | id | frames | median area px | boundary px / area = d area per 1 px (%) |", "|---|---|---|---|---|"]
for s in SCANS:
    for k, v in mstat[s].items():
        out.append(f"| {s[:15]} | {k} | {v['frames_visible']} | {v['median_area_px']:.0f} | {v['dA_over_A_per_px_pct']:.1f} |")

why = {sc: sorted({(v["carve"] or {}).get("why", "") for t, v in runs[sc].items() if t != "_reps" and v.get("carve") and not v["carve"]["used"]}) for sc in SCANS}
out += ["", "## Auto-gate reasons when carving fell back to plane closing", json.dumps(why, indent=1)]
out += ["", "## Plane refits: shift of the fitted plane (d) vs default and the volume change", "| scan | variant | d shift mm | kiwi dV % | sweet potato dV % |", "|---|---|---|---|---|"]
for sc in SCANS:
    d0 = np.mean([r["plane"]["fit_d"] for r in runs[sc]["_reps"]])
    for t in ("plane_fit_thr1mm", "plane_fit_thr3mm", "plane_fit_band10mm", "plane_fit_band40mm", "plane_fit_seed1", "plane_fit_seed2", "plane_fit_nonrobust"):
        if t in runs[sc]:
            out.append(f"| {sc[9:15]} | {t} | {(runs[sc][t]['plane']['fit_d'] - d0) * 1e3:+.2f} | {pct(t, sc, 'kiwi'):+.1f} | {pct(t, sc, 'sweet potato'):+.1f} |")
out += ["", "## Ground-truth scale sensitivity of the DEFAULT errors (GT multiplied by f, common mode; GT is derived, see part report)", "| f | median APE | mean APE | median signed |", "|---|---|---|---|"]
for f in (0.93, 0.95, 0.97, 1.0, 1.03, 1.05, 1.07):
    e = np.array([100 * (base[sc][n] / (GT[n] * f) - 1) for sc, n in ITEMS])
    out.append(f"| {f} | {np.median(np.abs(e)):.1f} | {np.abs(e).mean():.1f} | {np.median(e):+.1f} |")
(R / "tables.md").write_text("\n".join(out) + "\n")
(R / "tables.json").write_text(json.dumps({"variants": tab, "noise": noise, "mask": mstat, "base": base}, indent=1))


# ---- compact budget: |dV| (% of default volume) per stage over the 4 item-measurements
def dv(tags):
    return np.array([[pct(t, s, n) for s, n in ITEMS] for t in tags if all(t in runs[s] for s in SCANS)], float)


stages = {"run-to-run (8 reps)": None,
          "plane refit (thr/band/seed/nonrobust, d shift <= 0.8 mm)": dv(["plane_fit_thr1mm", "plane_fit_thr3mm", "plane_fit_band10mm", "plane_fit_band40mm", "plane_fit_seed1", "plane_fit_seed2", "plane_fit_nonrobust"]),
          "plane shift +-1 mm": dv(["plane_dz-1mm", "plane_dz+1mm"]),
          "plane shift +-0.5 mm": dv(["plane_dz-0.5mm", "plane_dz+0.5mm"]),
          "mask +-1 px (0.4 mm)": dv(["mask-1px", "mask+1px"]),
          "mask +-3 px (1.1 mm)": dv(["mask-3px", "mask+3px"]),
          "carve margin k 0.75 / 1.5 (shell as shipped)": dv(["k0.75", "k1.5"]),
          "carve margin fixed 4 / 6 mm (default 5.5 / 4.4)": dv(["margin4mm", "margin6mm"]),
          "shell 0 vs 0.7": dv(["shell0"]),
          "pose correction on (shell 0.7)": dv(["posecorr_shell0.7"]),
          "pose correction on (shipped: shell 0)": dv(["posecorr"])}
bl = ["", "## Budget summary: |dV| in % of the default volume over the 4 item-measurements (x variants)", "| stage / perturbation | n | median | max | note |", "|---|---|---|---|---|"]
for k, v in stages.items():
    if v is None:
        sd = [100 * noise[s][n][0] / base[s][n] for s, n in ITEMS]
        bl.append(f"| {k} | 4 | {np.median(sd):.2f} (sd) | {max(sd):.2f} | |")
    else:
        a = np.abs(v).ravel()
        bl.append(f"| {k} | {len(a)} | {np.median(a):.1f} | {a.max():.1f} | signed median {np.median(v):+.1f} |")
with open(R / "tables.md", "a") as f:
    f.write("\n".join(bl) + "\n")
print("\n".join(out + bl))
