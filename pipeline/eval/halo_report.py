"""Tables + plots from the halo_diag / halo_carve / halo_support outputs (no foodscan import; bare python is fine).

  python pipeline/eval/halo_report.py     -> results/error_budget/halo_diag/{decomposition.csv, vol_vs_dz.png, halo_profile.png}, prints the tables
"""
import csv
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(__file__).resolve().parents[2] / "results/error_budget/halo_diag"
GT = {"kiwi": 90.5, "sweet potato": 252.0}
SCANS = ["20261017_212836_scan", "20261017_213105_scan"]
DZ_RING = {}                                         # per-item support height (refined poses, ring 4-8 px outside the mask, median over frames), from *.support.json


def curve(c, pose, edit, item):
    pts = []
    for t, v in c.items():
        if "items" not in v:
            continue
        p, e = t.split("_", 1)
        dz = float(e.split("_dz")[1]) if "_dz" in e else 0.0
        if p == pose and e.split("_dz")[0] == edit:
            pts.append((dz, v["items"][item]["vol"]))
    pts.sort()
    return np.array(pts)


def at(cv, dz):
    return float(np.interp(dz, cv[:, 0], cv[:, 1]))


def dz_for_gt(cv, gt):
    x, y = cv[:, 0], cv[:, 1]                         # y decreasing in dz
    return float(np.interp(gt, y[::-1], x[::-1]))


rows = []
fig, axs = plt.subplots(1, 2, figsize=(10, 4))
for k, s in enumerate(SCANS):
    c = json.load(open(D / f"{s}.carve.json"))
    sup = json.load(open(D / f"{s}.support.json"))["ref"]["per_item_ring_height_mm"]
    for item in GT:
        ring = sup[f"{item}|4-8px"]["median"]
        b, o = curve(c, "ref", "base", item), curve(c, "ref", "omt3", item)
        braw = curve(c, "raw", "base", item)
        v0 = c["ref_base"]["items"][item]["vol"]
        r = {"scan": s[:15], "item": item, "GT": GT[item], "refined_base": v0, "halo_only_omt3": c["ref_omt3"]["items"][item]["vol"],
             "ring_support_mm_4_8px": ring, "V_at_ring_dz_base": at(b, ring), "V_at_ring_dz_omt3": at(o, ring),
             "dz_for_GT_base_mm": dz_for_gt(b, GT[item]), "dz_for_GT_omt3_mm": dz_for_gt(o, GT[item]),
             "raw_base": c["raw_base"]["items"][item]["vol"], "raw_omt3": c["raw_omt3"]["items"][item]["vol"],
             "fp_cm2": c["ref_base"]["items"][item]["fp_cm2"],
             "shell_model_adds": c["ref_base"]["items"][item]["model"] - c["ref_base"]["items"][item]["raw"], "hidden_removed": c["ref_base"]["items"][item]["hidden"]}
        r["mL_per_mm_support"] = -float(np.polyfit(b[:, 0], b[:, 1], 1)[0])
        rows.append(r)
        ax = axs[k]
        ax.plot(b[:, 0], b[:, 1], "o-", label=f"{item} refined, default stack")
        ax.plot(o[:, 0], o[:, 1], "s--", label=f"{item} + halo -> support (omt3)")
        ax.axhline(GT[item], color="gray", lw=0.7)
        ax.axvline(ring, color="k", lw=0.5, ls=":")
    ax.set_title(s[:15] + " (plate)" if k == 0 else s[:15] + " (paper towel)")
    axs[k].set_xlabel("support plane raised by dz (mm)")
    axs[k].set_ylabel("volume (mL)")
    axs[k].legend(fontsize=6)
plt.tight_layout()
plt.savefig(D / "vol_vs_dz.png", dpi=110)
keys = list(rows[0])
with open(D / "decomposition.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(keys)
    for r in rows:
        w.writerow([round(r[k], 2) if isinstance(r[k], float) else r[k] for k in keys])
for r in rows:
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})

# halo profile (mean height above the item's local support vs signed px distance, refined poses)
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
for k, s in enumerate(SCANS):
    h = json.load(open(D / f"{s}.halo.json"))["ref"]["items"]
    for item, e in h.items():
        nb = np.array(e["bins_px"])
        m = np.array(e["conf2"]["median_free_mean_h_mm"])
        ref_lvl = np.mean(m[(nb >= 5) & (nb <= 8)])
        axs[k].plot(nb[nb >= -2], (m - ref_lvl)[nb >= -2], "o-", label=item)
    axs[k].axhline(0, color="gray", lw=0.6)
    axs[k].set_xlabel("distance from RGB-mask edge (native depth px; >0 outside)")
    axs[k].set_ylabel("mean height above support (mm)")
    axs[k].set_title(s[:15])
    axs[k].set_ylim(-5, 30)
    axs[k].legend()
plt.tight_layout()
plt.savefig(D / "halo_profile.png", dpi=110)
