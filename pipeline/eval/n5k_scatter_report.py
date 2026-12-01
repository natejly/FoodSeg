"""Tables + PNGs for results/n5k_e2e/SCATTER.md from scatter/tune_diag.json, scatter/tune_arms.json, mass/tune_mass_raw.json.
    python -m eval.n5k_scatter_report N5K OUTDIR
Diagnostic only: uses GT ingredient lists and masses (labelled in the output)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from foodscan import matching
from foodscan.density_table import estimate_mass
from eval.nutrition5k import read_metadata

CATS = [("leafy", r"arugula|greens|spinach|lettuce|salad|kale|chard|tatsoi|bok choy|cilantro|parsley|basil"),
        ("liquid/dairy", r"juice|milk|yogurt|cream|buttermilk|soup|broth|coffee|tea|water|vinegar"),
        ("grain/starch", r"rice|quinoa|millet|oatmeal|wheat|potato|hash brown|yam|waffle|tortilla|pizza|pasta|noodle|lentil|bean|chickpea|corn|granola|flour|bread"),
        ("meat/fish/egg/tofu", r"chicken|fish|salmon|beef|sausage|bacon|egg|tofu|turkey|pork|ham|shrimp|steak"),
        ("fruit", r"apple|pineapple|watermelon|grape|berr|melon|pear|cantaloupe|orange|strawberr|raisin|avocado|grapefruit|lime|lemon"),
        ("veg", r"cauliflower|broccoli|carrot|squash|tomato|brussels|eggplant|cucumber|onion|olive|mushroom|pepper|asparagus|artichoke|radish|turnip|zucchini|shallot|garlic|parsnip|pickle|jalapeno|snow pea|green bean|tomatillo")]


def cat_of(ing):
    tot = sum(g for _, g in ing) or 1
    s = {}
    for n, g in ing:
        c = next((k for k, rx in CATS if re.search(rx, n.lower())), "other")
        s[c] = s.get(c, 0) + g / tot
    k = max(s, key=s.get)
    return k if s[k] >= 0.5 else "mixed"


def rsd(x):
    return 1.4826 * float(np.median(np.abs(x - np.median(x))))


def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    matching.set_level("L1")
    meta = read_metadata(root)
    dg = json.loads((out / "tune_diag.json").read_text())
    arms = json.loads((out / "tune_arms.json").read_text())
    ids = sorted(dg)
    gt = np.array([meta[d]["mass"] for d in ids])
    dens = {}

    def dn(n):
        if n not in dens:
            dens[n] = estimate_mass(n, None, 1000.0, None, None)["mass_g"] / 1000
        return dens[n]
    dgt = np.array([sum(g for _, g in meta[d]["ingredients"]) / sum(g / dn(n) for n, g in meta[d]["ingredients"]) for d in ids])   # DIAGNOSTIC: table density of the TRUE mix
    A = lambda k: np.array([dg[d].get(k, np.nan) for d in ids], float)           # noqa: E731
    pm = {k: np.array([arms[d][k]["mass"] for d in ids]) for k in ("S0", "S1n", "S1")}
    sv = {k: np.array([arms[d][k]["sumv"] for d in ids]) for k in pm}
    ok = pm["S0"] > 0
    lr = np.log(np.maximum(pm["S0"], 1e-3) / gt)
    res = {}
    # T1 geometry
    g = {}
    for k, lab in (("raw_median", "median raw depth (units)"), ("counter_dist_cm", "camera to counter plane (cm)"), ("counter_tilt_deg", "counter plane tilt (deg)"),
                   ("counter_rms_mm", "counter plane RMS (mm)"), ("ring_h_counter_mm", "ring plane height over counter (mm)"), ("ring_rms_mm", "ring-plane RMS of ring pixels (mm)"),
                   ("ring_tilt_deg", "ring plane tilt (deg)"), ("ring_inlier_frac", "ring pixels within 3 mm of plane"), ("invalid_frac_food", "food pixels without depth"),
                   ("dish_diam_cm", "tray/dish component diameter (cm)"), ("dish_rim_mm", "dish rim height over counter (mm)")):
        a = A(k)
        g[lab] = [float(np.nanpercentile(a, q)) for q in (10, 50, 90)]
    g["camera to ring plane (cm)"] = [float(np.nanpercentile(A("counter_dist_cm") - A("ring_h_counter_mm") / 10, q)) for q in (10, 50, 90)]
    res["geometry"] = g
    # T2 spearman with log mass ratio
    keys = ["raw_median", "counter_dist_cm", "counter_tilt_deg", "counter_rms_mm", "ring_h_counter_mm", "ring_rms_mm", "ring_tilt_deg", "ring_inlier_frac", "invalid_frac_food",
            "food_h_neg_frac", "food_h_p50_mm", "food_h_p98_mm", "union_area_cm2", "cov5", "nonfood5", "cov10", "nonfood10", "dish_diam_cm", "dish_rim_mm"]
    res["spearman_log_mass_ratio"] = {k: float(spearmanr(A(k)[ok & np.isfinite(A(k))], lr[ok & np.isfinite(A(k))])[0]) for k in keys}
    res["spearman_log_mass_ratio"]["gt_mass"] = float(spearmanr(gt[ok], lr[ok])[0])
    # T3 volume vs density decomposition (B0 volumes)
    vu = A("V_union")
    g2 = ok & (vu > 0)
    sd = lambda x: float(np.std(np.log(x[g2])))             # noqa: E731
    res["decomp_B0"] = {"sd log(pred/true mass), B0": sd(pm["S0"] / gt), "sd log(V_union x table density of TRUE mix / true mass)  [density oracle, B0 volume]": sd(vu * dgt / gt),
                        "sd log(our density / true-mix density)  [density part]": sd(pm["S0"] / (sv["S0"] * dgt)), "sd log implied density (true mass / V_union)": sd(gt / vu),
                        "sd log true-mix table density": sd(dgt), "sd log our effective density (pred mass / V)": sd(pm["S0"] / sv["S0"]),
                        "median mass APE, B0": float(np.median(np.abs(pm["S0"] - gt) / gt)), "median mass APE, density oracle, B0 volume": float(np.median(np.abs(vu * dgt - gt) / gt))}
    tv = gt / dgt
    area = A("union_area_cm2")
    th_true, th_our = 10 * tv / area, 10 * vu / np.maximum(area, 1e-9)
    res["thickness"] = {"median true mean thickness mm (true mass / table density / area)": float(np.median(th_true[g2])), "median our (B0) mean thickness mm": float(np.median(th_our[g2])),
                        "sd log true thickness": float(np.std(np.log(th_true[g2]))), "sd log our thickness": float(np.std(np.log(th_our[g2]))),
                        "corr log true vs log our thickness": float(np.corrcoef(np.log(th_true[g2]), np.log(th_our[g2]))[0, 1]),
                        "corr log true mass vs log area": float(np.corrcoef(np.log(gt[g2]), np.log(area[g2]))[0, 1]),
                        "corr log true mass vs log V_union": float(np.corrcoef(np.log(gt[g2]), np.log(vu[g2]))[0, 1]),
                        "height residual (V_union - true volume)/area, mm: median / sd": [float(np.median(10 * (vu - tv)[g2] / area[g2])), float(np.std(10 * (vu - tv)[g2] / area[g2]))]}
    # T4 breakdown, B0 and S1 volumes with density oracle
    cats = np.array([cat_of(meta[d]["ingredients"]) for d in ids])
    rh = A("ring_h_counter_mm")
    grp = {"mass tercile": np.where(gt < np.percentile(gt, 33), "low", np.where(gt < np.percentile(gt, 66), "mid", "high")),
           "food type (GT ingredients, >=50 % of mass)": cats,
           "ring surface": np.where(rh < 30, "ring at counter level (<30 mm)", np.where(rh > 75, "ring on rim / raised (>75 mm)", "ring at tray level (30-75 mm)"))}
    e0 = np.log(np.maximum(sv["S0"], 1e-3) * 1.0)  # placeholder to keep shapes
    eB0 = np.log(np.maximum(pm["S0"], 1e-3) / gt)
    eS1 = np.log(np.maximum(pm["S1"], 1e-3) / gt)
    tab = {}
    for gname, lab in grp.items():
        tab[gname] = {}
        for c in sorted(set(lab)):
            s = lab == c
            tab[gname][c] = {"n": int(s.sum()), "B0 median log err": float(np.median(eB0[s])), "B0 robust sd": rsd(eB0[s]), "S1 median log err": float(np.median(eS1[s])), "S1 robust sd": rsd(eS1[s]),
                             "B0 mass APE med": float(np.median(np.abs(pm["S0"][s] - gt[s]) / gt[s])), "S1 mass APE med": float(np.median(np.abs(pm["S1"][s] - gt[s]) / gt[s]))}
    res["breakdown"] = tab
    res["robust_sd"] = {"B0": rsd(eB0), "S1n": rsd(np.log(np.maximum(pm["S1n"], 1e-3) / gt)), "S1": rsd(eS1)}
    res["plain_sd_excluding_failures"] = {k: float(np.std(np.log(pm[k][pm[k] > 0] / gt[pm[k] > 0]))) for k in pm}
    # T5 coverage
    res["coverage"] = {k: [float(np.nanpercentile(A(k), q)) for q in (10, 50, 90)] for k in ("cov5", "nonfood5", "cov10", "nonfood10", "invalid_frac_food")}
    mv = np.array([dg[d]["V_R_missing10"] / max(dg[d]["V_union"], 1e-6) for d in ids])
    res["coverage"]["volume above the +10 mm plate-plane mask but outside SAM masks / V_union"] = [float(np.percentile(mv, q)) for q in (10, 50, 75, 90)]
    (out / "scatter_tables.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    # ---- plots
    fig, ax = plt.subplots(2, 4, figsize=(17, 7.5))
    for a_, (k, lab) in zip(ax.ravel(), (("raw_median", "median raw depth (units)"), ("ring_h_counter_mm", "ring plane height over counter (mm)"), ("ring_rms_mm", "ring RMS (mm)"),
                                          ("invalid_frac_food", "food px without depth"), ("food_h_neg_frac", "food px below ring plane"), ("food_h_p50_mm", "median food height over ring plane (mm)"),
                                          ("nonfood10", "SAM px < 10 mm above plane"), ("union_area_cm2", "food mask area (cm2)"))):
        a_.scatter(A(k)[ok], lr[ok], s=14, alpha=.7)
        a_.axhline(0, c="k", lw=.6)
        a_.set_xlabel(lab); a_.set_ylabel("log(pred / true mass), B0")
        a_.set_title(f"spearman {spearmanr(A(k)[ok & np.isfinite(A(k))], lr[ok & np.isfinite(A(k))])[0]:+.2f}", fontsize=9)
        if k == "union_area_cm2":
            a_.set_xscale("log")
    fig.tight_layout(); fig.savefig(out / "fig1_logratio_vs_geometry.png", dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    ax[0].scatter(gt[g2], (vu * dgt)[g2], s=14); ax[0].set(xscale="log", yscale="log", xlabel="true mass (g)", ylabel="B0 volume x true-mix density (g)", title="density oracle, B0 volume (diagnostic)")
    ax[1].scatter(th_true[g2], th_our[g2], s=14); ax[1].set(xscale="log", yscale="log", xlabel="true mean thickness (mm)", ylabel="our B0 mean thickness (mm)", title=f"thickness: corr log {res['thickness']['corr log true vs log our thickness']:.2f}")
    for a_ in ax[:2]:
        lim = [min(a_.get_xlim()[0], a_.get_ylim()[0]), max(a_.get_xlim()[1], a_.get_ylim()[1])]; a_.plot(lim, lim, "k", lw=.6)
    ax[2].scatter(10 * (vu - tv)[g2] / area[g2], A("ring_h_counter_mm")[g2], s=14); ax[2].set(xlabel="height residual (V_union - true vol) / area (mm)", ylabel="ring plane height over counter (mm)", title="additive height error vs ring height")
    fig.tight_layout(); fig.savefig(out / "fig2_volume_vs_density.png", dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    for a_, k, ttl in ((ax[0], "S0", "B0 (S0) ring plane"), (ax[1], "S1", "S1 local floor")):
        a_.scatter(gt[ok], np.maximum(pm[k], 1)[ok], s=14); a_.set(xscale="log", yscale="log", xlabel="true dish mass (g)", ylabel="predicted (g)", title=f"{ttl}: robust SD of log ratio {res['robust_sd']['B0' if k == 'S0' else 'S1']:.2f}")
        a_.plot([10, 2000], [10, 2000], "k", lw=.6)
    ax[2].hist([eB0, eS1], bins=np.linspace(-1.5, 2, 36), label=["B0", "S1"]); ax[2].legend(); ax[2].set_xlabel("log(pred / true mass)")
    fig.tight_layout(); fig.savefig(out / "fig3_s0_vs_s1_mass.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    main()
