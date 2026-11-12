"""Metric tables for the run_meal-trained correction: per item, per food class on the dish, dish total; both conventions for unmatched GT items; subsets;
interval coverage; selective prediction.  Scene-clustered bootstrap (10000, seed 0) CIs and paired deltas vs the uncorrected run_meal volume (`base`).
numpy / pandas only (synth_learn.metrics)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from synth_learn import metrics as M

COLS = ["n", "med_ape", "med_lo", "med_hi", "bias", "mean_ape", "p90_ape", "f5", "f10", "f20", "d_med", "d_med_lo", "d_med_hi", "d_mean", "d_mean_lo", "d_mean_hi"]


def block(est: dict, gt, groups, base: str, B: int = 10000, paired: bool = True) -> pd.DataFrame:
    """Rows = estimators: summarize(est, gt) + median APE CI + paired change vs `base` (negative = better)."""
    gt = np.asarray(gt, float)
    rows = []
    for name, e in est.items():
        e = np.asarray(e, float)
        s = M.summarize(e, gt)
        if not s.get("n"):
            continue
        r = {"estimator": name, "n": s["n"], "med_ape": s["med_ape"], "bias": s["bias"], "mean_ape": s["mean_ape"], "p90_ape": s["p90_ape"], "f5": s["f5"], "f10": s["f10"], "f20": s["f20"]}
        if len(np.unique(groups)) >= 2:
            _, r["med_lo"], r["med_hi"] = M.med_ape_ci(e, gt, groups, B)
            if paired and name != base:
                for st, k in (("med_ape", "d_med"), ("mean_ape", "d_mean")):
                    d, lo, hi = M.paired_delta(e, np.asarray(est[base], float), gt, groups, B, 0, st)
                    r[k], r[k + "_lo"], r[k + "_hi"] = d, lo, hi
        rows.append(r)
    return pd.DataFrame(rows)


def with_unmatched(df: pd.DataFrame, gts: pd.DataFrame, est_cols, gt_col: str = "target_ml") -> pd.DataFrame:
    """Append a pseudo row per scored GT item without a pipeline item (status != matched) with estimate 0 (= 100 % error) for every estimator column."""
    um = gts[gts["status"] != "matched"]
    um = um[um["scene"].isin(df["scene"].unique())]
    ex = pd.DataFrame({"scene": um["scene"].to_numpy(), gt_col: um["gt_ml"].to_numpy(), **{c: 0.0 for c in est_cols}, "pseudo": True})
    out = df[["scene", gt_col, *est_cols]].copy()
    out["pseudo"] = False
    return pd.concat([out, ex], ignore_index=True)


def item_subsets(df: pd.DataFrame) -> dict:
    t = M.size_tercile(df["target_ml"].to_numpy(float))
    s = {"all": np.ones(len(df), bool), "isolated": ~df["stacked"].to_numpy(bool), "stacked": df["stacked"].to_numpy(bool), "plate": (df["container"] == "plate").to_numpy(), "bowl": (df["container"] == "bowl").to_numpy(),
         "single GT item": (df["n_gt"] == 1).to_numpy(), "merged (>=2 GT items)": (df["n_gt"] >= 2).to_numpy(), "size small": t == "small", "size mid": t == "mid", "size large": t == "large"}
    for k in sorted(df["kind"].unique()):
        s[f"kind={k}"] = (df["kind"] == k).to_numpy()
    return s


def item_report(items: pd.DataFrame, gts: pd.DataFrame, est_cols: list[str], base: str = "v_pipe", B: int = 10000, B_sub: int = 2000) -> pd.DataFrame:
    """items = scored rows (n_gt >= 1) with the estimator columns (volumes).  -> long table: convention x subset x estimator."""
    out = []
    est = {c: items[c] for c in est_cols}
    full = block(est, items["target_ml"], items["scene"], base, B)
    out.append(full.assign(convention="dropped (matched items only)", subset="all"))
    pu = with_unmatched(items, gts, est_cols)
    out.append(block({c: pu[c] for c in est_cols}, pu["target_ml"], pu["scene"], base, B).assign(convention="unmatched counted as 100 % error", subset="all"))
    for name, m in item_subsets(items).items():
        if name == "all" or m.sum() < 5:
            continue
        sub = items[m]
        out.append(block({c: sub[c] for c in est_cols}, sub["target_ml"], sub["scene"], base, B_sub).assign(convention="dropped (matched items only)", subset=name))
    return pd.concat(out, ignore_index=True)


def coverage(y_lo, y_hi, y) -> dict:
    y = np.asarray(y, float)
    ok = np.isfinite(y_lo) & np.isfinite(y_hi) & np.isfinite(y)
    return {"n": int(ok.sum()), "cover": float(((y >= y_lo) & (y <= y_hi))[ok].mean()), "below_lo": float((y < y_lo)[ok].mean()), "above_hi": float((y > y_hi)[ok].mean()),
            "median_width_log": float(np.median(np.log(np.asarray(y_hi)[ok] / np.asarray(y_lo)[ok])))}


def risk_coverage(score, est, base, gt, grid=(1.0, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3)) -> pd.DataFrame:
    """Keep the `c` fraction with the smallest `score` (uncertainty); error of the corrected estimate and of the uncorrected one on the kept items."""
    score, est, base, gt = (np.asarray(a, float) for a in (score, est, base, gt))
    order = np.argsort(score, kind="stable")
    rows = []
    for c in grid:
        k = max(int(round(c * len(score))), 1)
        ix = order[:k]
        a, b = np.abs(est[ix] / gt[ix] - 1), np.abs(base[ix] / gt[ix] - 1)
        rows.append({"coverage": c, "n": k, "med_ape": float(np.median(a)), "mean_ape": float(a.mean()), "p90_ape": float(np.percentile(a, 90)), "bias": float(np.median(est[ix] / gt[ix] - 1)),
                     "med_ape_uncorrected": float(np.median(b))})
    return pd.DataFrame(rows)
