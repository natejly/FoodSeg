"""What can n real items say about a <5% median-APE claim? Simulation from the MF3D per-item error SHAPE (ESTIMATE, not a measurement).

Error model: the signed volume errors of the shipped default (gate OFF+0.7) on the 125 MF3D watertight non-bowl scans are rescaled
by one constant so that their median APE equals the assumed true value m (shape and heavy tail kept, sign kept; bias scales with it).
Items are drawn iid (rho = 0) or, for rho > 0, n is divided by the design effect 1 + (k-1) rho (k = items per scan).
Writes results/error_budget/real/power.json and power.md.
"""
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/error_budget/real"
RAW = ROOT / "results/metafood3d/e2e/runs/gate_validation/raw/off/A/orbit"
GT = ROOT / "results/metafood3d/e2e/gt"
rng = np.random.default_rng(0)


def mf3d_errors():
    out = []
    for f in sorted(RAW.glob("*.json")):
        j = json.loads(f.read_text())
        r = j.get("result")
        gt = json.loads((GT / f.stem / "gt.json").read_text())
        if r is None or gt["bowl"] or not gt["watertight"]:
            continue
        v = sum(i.get("volume_ml") or 0.0 for i in r["items"] if i["volume_envelope_ml"] > 0)
        out.append(100 * (v - gt["mesh_vol"]) / gt["mesh_vol"])
    return np.array(out)


E = mf3d_errors()
base_med = np.median(np.abs(E))


def draw(m, n, size):
    e = E * (m / base_med)
    return e[rng.integers(0, len(e), (size, n))]


def med_ape(x):
    return np.median(np.abs(x), axis=1)


res = {"mf3d_n": int(len(E)), "mf3d_median_ape": float(base_med), "mf3d_mean_ape": float(np.abs(E).mean()),
       "mf3d_sd_signed": float(E.std()), "mf3d_mad_sigma_signed": float(1.4826 * np.median(np.abs(E - np.median(E)))),
       "mf3d_frac_ape_gt_10": float((np.abs(E) > 10).mean()), "mf3d_p90_ape": float(np.percentile(np.abs(E), 90))}

# 1. n = 4 item-measurements: which true median APE is consistent with an observed sample median of 3.7 (4 APEs 0.3 / 3.3 / 4.1 / 10.6 => mean 4.6)?
obs = {"212836 kiwi": 0.3, "212836 sweet potato": 10.6, "213105 kiwi": -4.1, "213105 sweet potato": -3.3}
obs_med = float(np.median(np.abs(list(obs.values()))))
grid = np.arange(1.0, 20.01, 0.5)
tab = []
for m in grid:
    s = med_ape(draw(m, 4, 20000))
    tab.append((float(m), float((s <= obs_med).mean()), float((s >= obs_med).mean())))
lo = min(m for m, pl, pg in tab if pg >= 0.05)       # smallest true median APE under which a sample median >= observed has prob >= 5 %
hi = max(m for m, pl, pg in tab if pl >= 0.05)       # largest true median APE under which a sample median <= observed has prob >= 5 %
res["n4"] = {"observed_apes": {k: abs(v) for k, v in obs.items()}, "observed_sample_median_ape": obs_med, "consistent_true_median_ape_range_90pct": [lo, hi],
             "P(sample median<=obs | true=5)": [t for t in tab if t[0] == 5.0][0][1], "P(sample median<=obs | true=8)": [t for t in tab if t[0] == 8.0][0][1],
             "P(sample median<=obs | true=4.1)": [t for t in tab if t[0] == 4.0][0][1]}
# exact binomial: 3 of 4 items under 5 % APE; median APE < 5 % means p(APE<5 %) > 0.5
from math import comb
p_ge3 = sum(comb(4, k) * 0.5 ** 4 for k in (3, 4))
res["n4"]["binomial_P(X>=3|p=0.5)"] = p_ge3
from scipy.stats import beta
res["n4"]["clopper_pearson_95_p_APE_lt_5"] = [float(beta.ppf(0.025, 3, 2)), float(beta.ppf(0.975, 4, 1))]   # 3 of 4 items under 5 %

# 2. n needed. Rule: pass if sample median APE < c. c from the 5th percentile of the sample median under the failing truth (type I = 5 %).
def required_n(m_pass, m_fail, power=0.9, rho_k=(0.0, 3), ns=tuple(sorted(set(int(x) for x in np.geomspace(6, 800, 60)))), reps=6000):
    rho, k = rho_k
    for n in ns:
        n_eff = max(int(round(n / (1 + (k - 1) * rho))), 4)
        c = np.percentile(med_ape(draw(m_fail, n_eff, reps)), 5)
        pw = float((med_ape(draw(m_pass, n_eff, reps)) < c).mean())
        if pw >= power:
            return n, float(c), pw
    return None, None, None


res["power"] = {}
for m_pass, m_fail in ((5.0, 8.0), (4.1, 5.0), (4.5, 6.0), (3.0, 5.0)):
    for rho in (0.0, 0.3):
        n, c, pw = required_n(m_pass, m_fail, rho_k=(rho, 3))
        res["power"][f"pass={m_pass} vs fail={m_fail}, rho={rho}, k=3"] = {"items_needed": n, "scans_needed_if_3_items_per_scan": None if n is None else int(np.ceil(n / 3)),
                                                                          "pass_if_sample_median_below": c, "power": pw}
# 3. certify "median APE < 5 %" by the upper end of a one-sided 95 % bootstrap CI of the sample median (what a reader would accept)
def certify(m_true, n, reps=1500, B=1500):
    ok = 0
    e = E * (m_true / base_med)
    for _ in range(reps):
        x = np.abs(e[rng.integers(0, len(e), n)])
        bm = np.median(x[rng.integers(0, n, (B, n))], axis=1)
        ok += np.percentile(bm, 95) < 5.0
    return ok / reps


res["certify_upper95_lt_5"] = {f"true={m}": {str(n): certify(m, n, reps=400, B=600) for n in (4, 10, 20, 40, 80, 160)} for m in (3.0, 4.1, 4.5)}
(OUT / "power.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
