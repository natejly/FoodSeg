"""voldial_score: the tables of rounds 1 and 2 of the volume-dial study, the leave-one-category-out selection, the guards and the one-shot TEST scoring (docs/VOL_DIAL.md sections 0.4 to 0.7).  numpy / pandas only.

    python -m eval.voldial_score round1  --items ITEMS.csv --out DIR [--boot 10000] [--strata results/voldial/easy_strata.tsv]      (A3 item 5: strata, items below / above 20 mL, the target, the gate path, the worst categories)
    python -m eval.voldial_score round2a --items ITEMS.csv --out DIR [--size-rule RULE.json]          family tables, nested LOCO per family, and the mechanical plan of stage 2b (plan_2b.json, knobs_2b.json)
    python -m eval.voldial_score select  --items ITEMS.csv --capture T2|T6 --out DIR [--size-rule RULE.json] [--real-runs DIR --real-cells CSV] [--val-items CSV]
    python -m eval.voldial_score test    --frozen FROZEN.json --items ITEMS.csv --out DIR            the one scoring event on the TEST objects (needs the committed frozen-choice file)

ITEMS.csv = the output of eval.voldial_collect (one row per cell x item, with category / split joined).  Only DEV rows are read by round1, round2a and select; TEST rows raise unless the frozen-choice file is given
(`test`).  Population: scored items with n_gt = 1 and a finite stock volume.  Intervals: eval.voldial_stats (category-cluster bootstrap, B = 10 000, seed 20261206, the same draws everywhere).
Configuration = (estimator, knob set); estimators: stock, carve (forced carve), plane (plane closing), size_rule (RULE.json: {"policy": "P3", "params": {"tau": 20.0}} = eval.size_policy, published parameters).
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_common as C
from eval import voldial_knobs as K
from eval import voldial_stats as S

COMPONENTS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual")
HINTS = {"support": "none of F1-F8 (the support height: a new family would be needed)", "top": "F4 shell, F5 margin / votes", "side": "F5 margin / votes, F7 silhouette carving", "bottom_vis": "F1 capture, F5",
         "hidden": "F1 capture, F3 hidden scale, F7", "hidden_model": "F3 hidden scale", "neighbour": "none (no neighbour on a single-food plate)", "far": "F5 votes, F7 silhouette carving",
         "deep": "F5 margin", "shell": "F4 shell scale", "mesh_closing": "F2 estimator (plane-closing path only)", "residual": "none (truth discretisation, clamps)"}
TOL = 0.3                   # points of the score: the selection tolerance of 0.7
G1_ABS = 2.0                # signed median within +-2 %
G2_LOW, G2_HIGH = 10.0, 15.0
G3_POINTS, G4_POINTS = 2.0, 1.0
MAX_CANDIDATES = 5
F7_PCT = 1.0                # the trigger of 0.5
FAMILY_ORDER = {"F2": 0, "F3": 1, "F4": 2, "F5": 3, "F6": 4}
SENSORS = ("ip", "v3b")


# ------------------------------------------------------------------------------------------------------------------------------ io and preparation
def md_table(df: pd.DataFrame, fmt: str = "{:.2f}") -> str:
    if df is None or not len(df):
        return "(no rows)\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(fmt.format(v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if v is None or (isinstance(v, float) and not np.isfinite(v)) else str(v)))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def load_items(path, allow_test=None) -> pd.DataFrame:
    d = pd.read_csv(path, low_memory=False)
    if "split" in d.columns and (d["split"] == "TEST").any() and not allow_test:
        raise PermissionError("the items hold TEST rows: TEST objects are scored once, at the end, with the committed frozen-choice file (docs/VOL_DIAL.md 0.2 and 0.7)")
    return d


def prepare(d: pd.DataFrame, split: str = "DEV") -> tuple[pd.DataFrame, dict]:
    """Scored single-owner items with a finite stock volume of the given split, plus the counts of what was left out."""
    n0 = len(d)
    d = d[d["split"] == split] if split else d
    cnt = {"rows_split": int(len(d)), "rows_all": int(n0)}
    ok = d["scored"].astype(bool) & (d["n_gt"] == 1) & np.isfinite(d["v_stock"].astype(float)) & (d["true_vol_ml"].astype(float) > 0)
    cnt["rows_unscored_or_dropped"] = int((~ok).sum())
    d = d[ok].copy()
    if "category" not in d.columns or d["category"].isna().any():
        raise ValueError("item rows without a category: join the scans table in eval.voldial_collect (--scans)")
    d["category"] = d["category"].astype(str)
    d["true_vol_ml"] = d["true_vol_ml"].astype(float)
    d["band"] = S.band_label(d["true_vol_ml"].values)
    d["r_eq_mm"] = 10.0 * (3.0 * d["true_vol_ml"] / (4.0 * math.pi)) ** (1.0 / 3.0)
    return d, cnt


def est_volume(d: pd.DataFrame, est: str, size_rule: dict | None = None) -> np.ndarray:
    vs = d["v_stock"].astype(float).values
    if est == "stock":
        return vs
    vc = np.where(np.isfinite(d["v_carve"].astype(float).values), d["v_carve"].astype(float).values, vs)
    vp = np.where(np.isfinite(d["v_plane"].astype(float).values), d["v_plane"].astype(float).values, vs)
    if est == "carve":
        return vc
    if est == "plane":
        return vp
    if est == "size_rule":
        from eval import size_policy as SP
        if not size_rule:
            raise ValueError("estimator size_rule needs --size-rule")
        hm = d["x_height_med_mm"].astype(float).values if "x_height_med_mm" in d.columns else None
        return np.asarray(SP.apply(size_rule["policy"], size_rule.get("params", {}), vs, vc, vp, hm), float)
    raise ValueError(est)


def group_keys(d, keys):
    for k, g in d.groupby(list(keys), sort=True):
        yield (k if isinstance(k, tuple) else (k,)), g


# ------------------------------------------------------------------------------------------------------------------------------ round 1
def baseline_table(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob")):
        ci = boot.index(g["category"])
        for est in ("stock", "carve", "plane"):
            v = est_volume(g, est)
            a, s = S.ape(v, g["true_vol_ml"]), S.signed(v, g["true_vol_ml"])
            m, lo, hi = S.median_ci(boot, a, ci)
            mm, mlo, mhi = S.mean_ci(boot, a, ci)
            sm, slo, shi = S.median_ci(boot, s, ci)
            n_imp = int((~np.isfinite(g["v_carve"].astype(float))).sum()) if est == "carve" else int((~np.isfinite(g["v_plane"].astype(float))).sum()) if est == "plane" else 0
            rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "knob": k[4], "estimator": est, "n": len(g), "n_imputed_with_stock": n_imp, "scenes": g["scene"].nunique(), "categories": g["category"].nunique(),
                         "median_ape": m, "med_lo": lo, "med_hi": hi, "mean_ape": mm, "mean_lo": mlo, "mean_hi": mhi, "p90_ape": S.pct(a, 90), "signed_median": sm, "sm_lo": slo, "sm_hi": shi,
                         "plane_path_share": float((~g["gate_used"].astype(bool)).mean()) if est == "stock" else np.nan})
    return pd.DataFrame(rows)


def band_table(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob", "band")):
        a, s = S.ape(g["v_stock"], g["true_vol_ml"]), S.signed(g["v_stock"], g["true_vol_ml"])
        r = {"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "knob": k[4], "band": k[5], "n": len(g), "median_ape": S.median(a), "signed_median": S.median(s)}
        if "b_total_ml" in g.columns and g["b_total_ml"].notna().any():
            h = g[g["b_total_ml"].notna() & (g["b_area_cm2"] > 0)]
            r["median_offset_mm"] = S.median(10.0 * h["b_total_ml"] / h["b_area_cm2"]) if len(h) else np.nan
        rows.append(r)
    out = pd.DataFrame(rows)
    out["_b"] = out["band"].map({b: i for i, b in enumerate(S.BAND_LABELS)})
    return out.sort_values(["masks", "rung", "capture", "sensor", "knob", "_b"]).drop(columns="_b").reset_index(drop=True)


def category_table(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d[(d["masks"] == "gt") & (d["rung"] == "B")], ("capture", "sensor", "knob", "category")):
        a, s = S.ape(g["v_stock"], g["true_vol_ml"]), S.signed(g["v_stock"], g["true_vol_ml"])
        r = {"capture": k[0], "sensor": k[1], "knob": k[2], "category": k[3], "n": len(g), "median_ape": S.median(a), "signed_median": S.median(s)}
        if "stratum" in g.columns:
            r["stratum"] = str(g["stratum"].iloc[0])
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------------ strata of amendment A3 (item 5), the target, the gate path, the worst categories
SMALL_ML = 20.0              # A3 item 5: objects below 20 mL are reported separately; the target is also stated for items of 20 mL and above
WORST_K = 5


def load_strata(path) -> dict[str, str]:
    """category -> stratum, from a TSV with the header `category`, `stratum` (results/voldial/easy_strata.tsv)."""
    out: dict[str, str] = {}
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            c, s = (r.get("category") or "").strip(), (r.get("stratum") or "").strip()
            if not c or not s:
                raise ValueError(f"{path}: a row without category or stratum: {r}")
            if c in out and out[c] != s:
                raise ValueError(f"{path}: category {c!r} is in two strata")
            out[c] = s
    return out


def attach_strata(d: pd.DataFrame, strata: dict[str, str]) -> pd.DataFrame:
    """The `stratum` column of the item rows; a category without a stratum is an error (nothing is guessed)."""
    missing = sorted(set(d["category"].astype(str)) - set(strata))
    if missing:
        raise ValueError(f"categories without a stratum: {missing}")
    d = d.copy()
    d["stratum"] = d["category"].astype(str).map(strata)
    return d


def stratum_subsets(d: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The reported subsets: `all`, `ge20` (true volume of at least 20 mL), `lt20` (below 20 mL) and, when the rows carry a `stratum` column, `stratum:<name>` for each stratum."""
    out = {"all": d, "ge20": d[d["true_vol_ml"] >= SMALL_ML], "lt20": d[d["true_vol_ml"] < SMALL_ML]}
    if "stratum" in d.columns:
        for s in sorted(d["stratum"].astype(str).unique()):
            out[f"stratum:{s}"] = d[d["stratum"] == s]
    return {k: v for k, v in out.items() if len(v)}


def strata_table(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    """The baseline table (three estimators, median / mean / p90 APE, signed median, category-cluster intervals) of each subset of `stratum_subsets`.  The intervals are domain estimates under the SAME draws as every
    other table (a replicate draws categories from all DEV categories, so the number of a stratum's categories in a replicate varies, and a replicate without any is left out of the interval)."""
    tabs = []
    for name, sub in stratum_subsets(d).items():
        t = baseline_table(sub, boot)
        t.insert(0, "subset", name)
        tabs.append(t)
    return pd.concat(tabs, ignore_index=True) if tabs else pd.DataFrame()


def target_table(st: pd.DataFrame) -> pd.DataFrame:
    """The target of docs/VOL_DIAL.md 0.1 / 0.7 read per (subset, masks, rung, capture, estimator) for the subsets `all` and `ge20` (A3 item 5), stock knobs, from the rows of `strata_table`: the median APE and the signed
    median under each sensor, the WORSE sensor, its distance to 5 % and to the 3 % stretch, the larger |signed median|, and whether the point estimates meet the target (worse median <= 5 and |signed| <= 2 under both
    sensors), meet it with confidence (the upper end of the median interval too) and meet the stretch.  `rank` orders the estimator / capture combinations of one (subset, masks, rung) by the worse sensor: descriptive only."""
    t = st[(st["knob"] == "stock") & st["subset"].isin(["all", "ge20"]) & st["sensor"].isin(SENSORS)]
    rows = []
    for k, g in group_keys(t, ("subset", "masks", "rung", "capture", "estimator")):
        if set(g["sensor"]) != set(SENSORS):
            continue
        ip, v3 = g[g["sensor"] == "ip"].iloc[0], g[g["sensor"] == "v3b"].iloc[0]
        worst, bias, upper = max(ip["median_ape"], v3["median_ape"]), max(abs(ip["signed_median"]), abs(v3["signed_median"])), max(ip["med_hi"], v3["med_hi"])
        rows.append({"subset": k[0], "masks": k[1], "rung": k[2], "capture": k[3], "estimator": k[4], "n_ip": int(ip["n"]), "n_v3b": int(v3["n"]), "median_ape_ip": ip["median_ape"], "median_ape_v3b": v3["median_ape"],
                     "worst_median_ape": worst, "worst_upper": upper, "gap_to_5": worst - 5.0, "gap_to_3": worst - 3.0, "signed_ip": ip["signed_median"], "signed_v3b": v3["signed_median"], "max_abs_signed": bias,
                     "meets_target": bool(worst <= 5.0 and bias <= 2.0), "meets_with_confidence": bool(upper <= 5.0 and bias <= 2.0), "meets_stretch": bool(worst <= 3.0 and bias <= 2.0)})
    out = pd.DataFrame(rows)
    if len(out):
        out["rank"] = out.groupby(["subset", "masks", "rung"])["worst_median_ape"].rank(method="first").astype(int)
        out = out.sort_values(["subset", "masks", "rung", "rank"]).reset_index(drop=True)
    return out


def paths_table(d: pd.DataFrame) -> pd.DataFrame:
    """The stock gate's path by (masks, rung, capture, sensor), stock knobs: items and scenes on the plane-closing path (`gate_used` false) and on the carving path."""
    rows = []
    for k, g in group_keys(d[d["knob"] == "stock"], ("masks", "rung", "capture", "sensor")):
        plane = ~g["gate_used"].astype(bool)
        rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "n_items": len(g), "n_plane_path": int(plane.sum()), "n_carve_path": int((~plane).sum()), "plane_share": float(plane.mean()),
                     "n_scenes": int(g["scene"].nunique()), "n_scenes_with_plane_item": int(g.loc[plane, "scene"].nunique())})
    return pd.DataFrame(rows)


ITEM_COLS = ("scene", "object", "category", "stratum", "capture", "sensor", "rung", "masks", "item_id", "gt_id", "true_vol_ml", "gate_used", "gate_why", "sigma_mm", "margin_mm", "refine_mode", "refine_gain_all",
             "n_frames", "b_support_err_mm")


def per_item_table(d: pd.DataFrame) -> pd.DataFrame:
    """One line per scored item of the stock cells: identity, true volume, the three volumes with their signed error (mL and %) and APE (raw, a missing forced-carve or plane volume stays empty), the stock gate's
    path and reason, the scan's noise estimate (`sigma_mm`) and the margin it gave, the refinement mode and gain, the support-height error of the budget where there is one."""
    s = d[d["knob"] == "stock"]
    out = s[[c for c in ITEM_COLS if c in s.columns]].copy()
    t = s["true_vol_ml"].astype(float).values
    for name, col in (("stock", "v_stock"), ("carve", "v_carve"), ("plane", "v_plane")):
        v = s[col].astype(float).values
        out[f"v_{name}_ml"], out[f"err_{name}_ml"], out[f"signed_{name}"], out[f"ape_{name}"] = v, v - t, S.signed(v, t), S.ape(v, t)
    return out.sort_values([c for c in ("masks", "rung", "capture", "sensor", "scene", "item_id") if c in out.columns]).reset_index(drop=True)


def worst_categories(ct: pd.DataFrame, k: int = WORST_K) -> pd.DataFrame:
    """The k categories with the largest median APE per (capture, sensor, knob) of `category_table` (GT masks, rung B), ties by name."""
    rows = []
    for key, g in group_keys(ct, ("capture", "sensor", "knob")):
        g = g.sort_values(["median_ape", "category"], ascending=[False, True]).head(k)
        for rank, (_, r) in enumerate(g.iterrows(), 1):
            rows.append({"capture": key[0], "sensor": key[1], "knob": key[2], "rank": rank, **{c: r[c] for c in g.columns if c not in ("capture", "sensor", "knob")}})
    return pd.DataFrame(rows)


def budget_frame(g: pd.DataFrame, prefix: str = "b_") -> pd.DataFrame | None:
    """Per-item components in % of V_true and in mm (equivalent offset), the total error, for the rows that have a budget (None when there is none)."""
    tcol = f"{prefix}total_ml"
    if tcol not in g.columns:
        return None
    h = g[g[tcol].notna() & (g.get(f"{prefix}area_cm2", pd.Series(np.nan, index=g.index)) > 0)]
    if not len(h):
        return None
    out = pd.DataFrame(index=h.index)
    t = h["true_vol_ml"].astype(float)
    for c in COMPONENTS:
        col = f"{prefix}{c}"
        v = h[col].astype(float).fillna(0.0) if col in h.columns else pd.Series(0.0, index=h.index)
        out[f"{c}_pct"] = 100.0 * v / t
        out[f"{c}_mm"] = 10.0 * v / h[f"{prefix}area_cm2"].astype(float)
    out["total_pct"] = 100.0 * h[tcol].astype(float) / t
    out["total_mm"] = 10.0 * h[tcol].astype(float) / h[f"{prefix}area_cm2"].astype(float)
    out["category"], out["band"] = h["category"], h["band"]
    return out


def budget_table(d: pd.DataFrame, boot: S.Boot, prefix: str = "b_") -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob")):
        f = budget_frame(g, prefix)
        if f is None:
            continue
        ci = boot.index(f["category"])
        e = f["total_pct"].values
        den = float((e * e).sum())
        for c in COMPONENTS + ("total",):
            p, mm = f[f"{c}_pct"].values, f[f"{c}_mm"].values
            m, lo, hi = S.median_ci(boot, p, ci)
            om, olo, ohi = S.median_ci(boot, mm, ci)
            rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "knob": k[4], "component": c, "n": len(f), "median_pct": m, "lo": lo, "hi": hi, "median_abs_pct": S.median(np.abs(p)),
                         "mse_share": (float((p * e).sum()) / den if den > 0 else np.nan) if c != "total" else 1.0, "median_offset_mm": om, "off_lo": olo, "off_hi": ohi, "median_abs_offset_mm": S.median(np.abs(mm))})
    return pd.DataFrame(rows)


def budget_band_table(d: pd.DataFrame, prefix: str = "b_") -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d[(d["masks"] == "gt") & (d["knob"] == "stock")], ("rung", "capture", "sensor")):
        f = budget_frame(g, prefix)
        if f is None:
            continue
        for b, h in f.groupby("band"):
            r = {"rung": k[0], "capture": k[1], "sensor": k[2], "band": b, "n": len(h)}
            for c in COMPONENTS + ("total",):
                r[f"{c}_pct"], r[f"{c}_mm"] = S.median(h[f"{c}_pct"]), S.median(h[f"{c}_mm"])
            rows.append(r)
    out = pd.DataFrame(rows)
    if len(out):
        out["_b"] = out["band"].map({b: i for i, b in enumerate(S.BAND_LABELS)})
        out = out.sort_values(["rung", "capture", "sensor", "_b"]).drop(columns="_b").reset_index(drop=True)
    return out


def carriers_table(bt: pd.DataFrame) -> pd.DataFrame:
    """Components of the GT-mask, rung-B stock cells ranked by their share of the mean square error, with the knob families they point to (0.5)."""
    t = bt[(bt["masks"] == "gt") & (bt["rung"] == "B") & (bt["knob"] == "stock") & (bt["component"] != "total")]
    rows = []
    for k, g in group_keys(t, ("capture", "sensor")):
        g = g.sort_values("mse_share", ascending=False)
        for rank, (_, r) in enumerate(g.iterrows(), 1):
            rows.append({"capture": k[0], "sensor": k[1], "rank": rank, "component": r["component"], "mse_share": r["mse_share"], "median_pct": r["median_pct"], "median_abs_pct": r["median_abs_pct"],
                         "median_offset_mm": r["median_offset_mm"], "points_to": HINTS[r["component"]]})
    return pd.DataFrame(rows)


def f7_trigger(d: pd.DataFrame) -> pd.DataFrame:
    """The mechanical trigger of 0.5: median |side| or median |hidden + hidden_model| at least 1.0 % of V_true (GT masks, rung B, T2 or T6, either sensor)."""
    rows = []
    for k, g in group_keys(d[(d["masks"] == "gt") & (d["rung"] == "B") & (d["knob"] == "stock") & d["capture"].isin(["T2", "T6"])], ("capture", "sensor")):
        f = budget_frame(g)
        if f is None:
            continue
        side, hid = S.median(np.abs(f["side_pct"])), S.median(np.abs(f["hidden_pct"] + f["hidden_model_pct"]))
        rows.append({"capture": k[0], "sensor": k[1], "n": len(f), "median_abs_side_pct": side, "median_abs_hidden_net_pct": hid, "trigger": bool(side >= F7_PCT or hid >= F7_PCT)})
    return pd.DataFrame(rows)


def offset_law(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    """H1: through-origin regression of the signed error (%) on 3 / r_eq (r_eq in mm): slope = the effective offset d* (mm) with its category-cluster interval, R2 against the through-origin fit on 1 (a size-independent
    percentage bias), the log-log slope of |V - V_true| on V_true (2/3: fixed layer, 1: percentage bias) and the offset the 5 % target allows by band (0.05 r_eq / 3, from the median r_eq)."""
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob")):
        if len(g) < 5:
            continue
        ci = boot.index(g["category"])
        x = 3.0 / g["r_eq_mm"].values
        y = S.signed(g["v_stock"], g["true_vol_ml"])
        dstar = float((x * y).sum() / (x * x).sum()) / 100.0                 # y in %, x = 3 / r in 1/mm: y = 100 d x, so the slope / 100 is d* in mm
        lo, hi = S.interval(boot.slope_origin(x, y, ci) / 100.0)
        dv = np.abs(g["v_stock"].values - g["true_vol_ml"].values)
        pos = dv > 0
        ls = np.nan
        if pos.sum() >= 5:
            xx, yy = np.log(g["true_vol_ml"].values[pos]), np.log(dv[pos])
            ls = float(np.polyfit(xx, yy, 1)[0])
        rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "knob": k[4], "n": len(g), "d_star_mm": dstar, "d_lo": lo, "d_hi": hi, "r2_offset_law": S.r2_origin(x, y),
                     "r2_const_bias": S.r2_origin(np.ones(len(y)), y), "loglog_slope": ls, "median_r_eq_mm": float(np.median(g["r_eq_mm"])), "d_required_mm": float(0.05 * np.median(g["r_eq_mm"]) / 3.0)})
    return pd.DataFrame(rows)


def required_offset_bands(d: pd.DataFrame) -> pd.DataFrame:
    """The surface offset the 5 % target allows by size band: d_req = 0.05 r_eq / 3 (docs/VOL_DIAL.md 0.9), from the median r_eq of the items of the band (stock cells)."""
    s = d[d["knob"] == "stock"]
    rows = [{"band": b, "n_items": int(len(g)), "median_r_eq_mm": float(np.median(g["r_eq_mm"])), "d_required_mm": float(0.05 * np.median(g["r_eq_mm"]) / 3.0)} for b, g in s.groupby("band")]
    out = pd.DataFrame(rows)
    if len(out):
        out["_b"] = out["band"].map({b: i for i, b in enumerate(S.BAND_LABELS)})
        out = out.sort_values("_b").drop(columns="_b").reset_index(drop=True)
    return out


def capture_table(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    """F1 at stock: T0 / T2 / T6 median APE and the paired differences, items matched by (object, item) per (masks, rung, sensor)."""
    rows = []
    s = d[(d["knob"] == "stock") & (d["masks"] == "gt")]                  # item ids are the ground-truth ids only for GT masks: SAM items cannot be paired across captures
    key = "object" if "object" in s.columns and s["object"].notna().all() else "scene"
    for k, g in group_keys(s, ("masks", "rung", "sensor")):
        piv = g.assign(a=S.ape(g["v_stock"], g["true_vol_ml"]), sg=S.signed(g["v_stock"], g["true_vol_ml"])).pivot_table(index=[key, "item_id", "category"], columns="capture", values=["a", "sg"], aggfunc="first")
        caps = [c for c in ("T0", "T2", "T6") if ("a", c) in piv.columns]
        if len(caps) < 2:
            continue
        row = {"masks": k[0], "rung": k[1], "sensor": k[2], "pairing": key}
        for c in caps:
            col = piv[("a", c)].dropna()
            row[f"{c}_median_ape"], row[f"{c}_n"] = float(col.median()), int(len(col))
        for a_, b_ in (("T2", "T0"), ("T6", "T0"), ("T6", "T2")):
            if a_ in caps and b_ in caps:
                both = piv[[("a", a_), ("a", b_)]].dropna()
                ci = boot.index(both.index.get_level_values("category"))
                dm, lo, hi = S.diff_median_ci(boot, both[("a", a_)].values, both[("a", b_)].values, ci)
                row[f"{a_}-{b_}"], row[f"{a_}-{b_}_lo"], row[f"{a_}-{b_}_hi"], row[f"{a_}-{b_}_n"] = dm, lo, hi, int(len(both))
        rows.append(row)
    return pd.DataFrame(rows)


GROUPS = {"surface": ("top", "side", "bottom_vis", "shell"), "hidden_net": ("hidden", "hidden_model"), "contamination": ("far", "neighbour", "deep"), "unseen": ("hidden", "far"),
          "support": ("support",), "mesh_closing": ("mesh_closing",)}


def group_table(d: pd.DataFrame, boot: S.Boot, prefix: str = "b_") -> pd.DataFrame:
    """The groups of docs/SURFACE_BIAS.md (surface = top + side + bottom_vis + shell, hidden_net = hidden + hidden_model, contamination = far + neighbour + deep) and H2's unseen = hidden + far, per item, median [interval] in %
    of V_true and in mm, per masks x rung x capture x sensor x knob."""
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob")):
        f = budget_frame(g, prefix)
        if f is None:
            continue
        ci = boot.index(f["category"])
        for name, comps in GROUPS.items():
            p_ = sum(f[f"{c}_pct"] for c in comps).values
            mm = sum(f[f"{c}_mm"] for c in comps).values
            m, lo, hi = S.median_ci(boot, p_, ci)
            om, olo, ohi = S.median_ci(boot, mm, ci)
            rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "knob": k[4], "group": name, "n": len(f), "median_pct": m, "lo": lo, "hi": hi, "median_abs_pct": S.median(np.abs(p_)),
                         "median_offset_mm": om, "off_lo": olo, "off_hi": ohi})
    return pd.DataFrame(rows)


def rung_gap_table(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    """H3: median APE at the rungs B, P, NP of the same items (matched by object / scene and item) and the paired differences B - P and P - NP, per masks x capture x sensor (stock knobs)."""
    rows = []
    s = d[(d["knob"] == "stock") & (d["masks"] == "gt")]
    key = "object" if "object" in s.columns and s["object"].notna().all() else "scene"
    for k, g in group_keys(s, ("masks", "capture", "sensor")):
        piv = g.assign(a=S.ape(g["v_stock"], g["true_vol_ml"]), sg=S.signed(g["v_stock"], g["true_vol_ml"])).pivot_table(index=[key, "item_id", "category"], columns="rung", values=["a", "sg"], aggfunc="first")
        rungs = [r for r in ("B", "P", "NP") if ("a", r) in piv.columns]
        if len(rungs) < 2:
            continue
        row = {"masks": k[0], "capture": k[1], "sensor": k[2], "pairing": key}
        for r in rungs:
            col = piv[("a", r)].dropna()
            row[f"{r}_median_ape"], row[f"{r}_signed_median"], row[f"{r}_n"] = float(col.median()), float(piv[("sg", r)].dropna().median()), int(len(col))
        for a_, b_ in (("B", "P"), ("P", "NP"), ("B", "NP")):
            if a_ in rungs and b_ in rungs:
                both = piv[[("a", a_), ("a", b_)]].dropna()
                ci = boot.index(both.index.get_level_values("category"))
                dm, lo, hi = S.diff_median_ci(boot, both[("a", a_)].values, both[("a", b_)].values, ci)
                row[f"{a_}-{b_}"], row[f"{a_}-{b_}_lo"], row[f"{a_}-{b_}_hi"], row[f"{a_}-{b_}_n"] = dm, lo, hi, int(len(both))
        rows.append(row)
    return pd.DataFrame(rows)


def estimator_table(d: pd.DataFrame, boot: S.Boot) -> pd.DataFrame:
    rows = []
    for k, g in group_keys(d[d["knob"] == "stock"], ("masks", "rung", "capture", "sensor")):
        ci = boot.index(g["category"])
        a0 = S.ape(g["v_stock"], g["true_vol_ml"])
        for est in ("carve", "plane"):
            a1 = S.ape(est_volume(g, est), g["true_vol_ml"])
            dm, lo, hi = S.diff_median_ci(boot, a1, a0, ci)
            rows.append({"masks": k[0], "rung": k[1], "capture": k[2], "sensor": k[3], "estimator": est, "n": len(g), "median_ape": S.median(a1), "minus_stock": dm, "lo": lo, "hi": hi})
    return pd.DataFrame(rows)


def sam_recall(d: pd.DataFrame) -> pd.DataFrame:
    """Item recall of the chain's masks: the share of the scored ground-truth items of the GT-mask stock cells (rung B) that have at least one scored SAM item owned by them (matched by scene and ground-truth id), and how many SAM
    items there are per found ground-truth item (more than 1 = the object was split)."""
    rows = []
    s = d[(d["rung"] == "B") & (d["knob"] == "stock")]
    for k, g in group_keys(s, ("capture", "sensor")):
        gt, sam = g[g["masks"] == "gt"], g[g["masks"] != "gt"]
        if not len(gt) or not len(sam) or "gt_id" not in sam.columns:
            continue
        gt_keys = set(zip(gt["scene"], gt["item_id"].astype(int)))
        sam_keys = list(zip(sam["scene"], sam["gt_id"].astype(float).fillna(-1).astype(int)))
        found = gt_keys & set(sam_keys)
        rows.append({"capture": k[0], "sensor": k[1], "gt_items": len(gt_keys), "gt_items_found": len(found), "recall": len(found) / len(gt_keys), "sam_scored_items": len(sam_keys),
                     "sam_items_per_found_gt_item": (sum(1 for x in sam_keys if x in found) / len(found)) if found else np.nan, "scenes_gt": int(gt["scene"].nunique()), "scenes_sam": int(sam["scene"].nunique())})
    return pd.DataFrame(rows)


def round1(d: pd.DataFrame, boot: S.Boot) -> dict:
    bt = budget_table(d, boot)
    st = strata_table(d, boot)
    cats = category_table(d)
    out = {"baseline": baseline_table(d, boot), "bands": band_table(d), "categories": cats, "worst_categories": worst_categories(cats), "strata": st, "target": target_table(st), "paths": paths_table(d), "items": per_item_table(d), "budget": bt,
           "budget_bands": budget_band_table(d), "carriers": carriers_table(bt) if len(bt) else pd.DataFrame(),
           "f7_trigger": f7_trigger(d), "offset_law": offset_law(d, boot), "captures": capture_table(d, boot), "rung_gaps": rung_gap_table(d, boot), "estimators": estimator_table(d, boot), "groups": group_table(d, boot),
           "required_offset": required_offset_bands(d), "sam_recall": sam_recall(d)}
    b2 = budget_table(d, boot, "b2_")
    if len(b2):
        out["budget_forced_carve"] = b2
    return out


# ------------------------------------------------------------------------------------------------------------------------------ configurations, scores, the selection rule
def config_info(kdf: pd.DataFrame, est: str, order_key=(9, 0)) -> dict:
    """The changes / distance of a configuration from the resolved knob columns of its rows (k_*) and its estimator."""
    r = kdf.iloc[0]
    stock = K.stock_resolved("gt", "B")
    changes, dist, fams = 0, 0.0, set()
    for k in K.NUMERIC:
        v = float(r[f"k_{k}"])
        if v != stock[k]:
            changes += 1
            dist += abs(v - stock[k]) / stock[k]
            fams.add(K.FAMILY_OF[k])
    if str(r["k_refine_order"]) != stock["refine_order"]:
        changes, dist = changes + 1, dist + 1.0
        fams.add("F6")
    if est != "stock":
        changes += 1                                  # an estimator other than stock is one changed constant, but not a knob: it is not part of the distance of 0.7 ("over the non-stock knobs")
        fams.add("F2")
    fam = "stock" if not fams else fams.pop() if len(fams) == 1 else "combined"
    return {"est": est, "knob": str(r["knob"]), "name": f"{est}|{r['knob']}", "changes": changes, "dist": dist, "family": fam,
            "family_rank": -1 if fam == "stock" else FAMILY_ORDER.get(fam, 9), "knobs": {k: (float(r[f"k_{k}"]) if k in K.NUMERIC else str(r[f"k_{k}"])) for k in K.STOCK}}


class Matrix:
    """The per-item errors of every configuration of one capture on the SAME items (rows: scene, item, sensor; columns: configurations)."""

    def __init__(self, d: pd.DataFrame, capture: str, estimators=("stock", "carve", "plane"), size_rule: dict | None = None, masks: str = "gt", rung: str = "B"):
        g = d[(d["capture"] == capture) & (d["masks"] == masks) & (d["rung"] == rung)]
        cols_ape, cols_sg, cfgs = {}, {}, []
        base = None
        for knob, kg in g.groupby("knob", sort=True):
            kg = kg.set_index(["scene", "item_id", "sensor"])
            if kg.index.has_duplicates:
                raise ValueError(f"duplicate rows for knob {knob}: the same scene / item / sensor twice")
            for est in estimators:
                v = est_volume(kg.reset_index(), est, size_rule)
                a = pd.Series(S.ape(v, kg["true_vol_ml"].values), index=kg.index)
                s = pd.Series(S.signed(v, kg["true_vol_ml"].values), index=kg.index)
                info = config_info(kg.reset_index(), est)
                cols_ape[info["name"]], cols_sg[info["name"]] = a, s
                cfgs.append(info)
            if base is None:
                base = kg
        self.dropped = 0
        self.imputed = {"carve": int((~np.isfinite(g["v_carve"].astype(float))).sum()), "plane": int((~np.isfinite(g["v_plane"].astype(float))).sum())}      # rows whose carve / plane volume was replaced by the stock volume (counted, 0.2)
        if not cols_ape:
            self.ape = self.sg = np.zeros((0, 0))
            self.cfgs, self.sensor, self.cat, self.true = [], np.array([]), np.array([]), np.array([])
            return
        A = pd.DataFrame(cols_ape)
        n0 = len(A)
        keep = A.notna().all(axis=1)
        A = A[keep]
        self.dropped = int(n0 - len(A))
        Sg = pd.DataFrame(cols_sg).loc[A.index]
        meta = g[g["knob"] == "stock"].set_index(["scene", "item_id", "sensor"]).loc[A.index] if "stock" in set(g["knob"]) else base.loc[A.index]
        # plan-file order: family rank, distance, name
        cfgs.sort(key=lambda c: (c["family_rank"], c["dist"], c["name"]))
        for i, c in enumerate(cfgs):
            c["order"] = i
        self.cfgs = cfgs
        names = [c["name"] for c in cfgs]
        self.ape, self.sg = A[names].values, Sg[names].values
        self.sensor = A.index.get_level_values("sensor").values.astype(str)
        self.cat = meta["category"].astype(str).values
        self.true = meta["true_vol_ml"].astype(float).values
        self.index = A.index
        self.name_idx = {n: i for i, n in enumerate(names)}
        self.stock_idx = self.name_idx.get("stock|stock")

    def sensors(self):
        return [s for s in SENSORS if (self.sensor == s).any()] or sorted(set(self.sensor))


def scores(M: Matrix, rows: np.ndarray) -> tuple[np.ndarray, dict, dict]:
    """In-sample score of every configuration on the given rows: the worse (larger) of the sensors' median APE, the signed medians per sensor, and the per-(sensor, category) median APE."""
    sens = M.sensors()
    med = np.stack([np.median(M.ape[rows & (M.sensor == s)], axis=0) for s in sens])
    sg = {s: np.median(M.sg[rows & (M.sensor == s)], axis=0) for s in sens}
    cats = sorted(set(M.cat[rows]))
    catmed = {s: {c: np.median(M.ape[rows & (M.sensor == s) & (M.cat == c)], axis=0) for c in cats if (rows & (M.sensor == s) & (M.cat == c)).any()} for s in sens}
    return med.max(axis=0), sg, catmed


def guard_g1_g2(M: Matrix, sg: dict, catmed: dict) -> np.ndarray:
    """Boolean per configuration: G1 (signed median within +-2 % under both sensors) and G2 (no category with a stock median APE below 10 % ends above 15 %), on the rows the scores come from."""
    K_ = len(M.cfgs)
    ok = np.ones(K_, bool)
    for s, v in sg.items():
        ok &= np.abs(v) <= G1_ABS
    si = M.stock_idx
    if si is not None:
        for s, cm in catmed.items():
            for c, v in cm.items():
                if cm[c][si] < G2_LOW:
                    ok &= v <= G2_HIGH
    return ok


def pick(sc: np.ndarray, M: Matrix, allowed: np.ndarray, tol: float = TOL) -> int | None:
    """The rule of 0.7: among the allowed configurations within `tol` points of the best score, the one with the fewest changed constants; ties: smaller distance from stock, then the plan order."""
    idx = np.nonzero(allowed)[0]
    if not len(idx):
        return None
    best = sc[idx].min()
    within = idx[sc[idx] <= best + tol + 1e-12]
    return int(min(within, key=lambda j: (M.cfgs[j]["changes"], M.cfgs[j]["dist"], M.cfgs[j]["order"])))


def rank_candidates(M: Matrix, rows: np.ndarray, n: int = MAX_CANDIDATES, use_guards: bool = True, subset: np.ndarray | None = None) -> list[dict]:
    """The candidates in the order the rule examines them: the winner, then the winner among the rest, ...; each with its score, signed medians and guard flags."""
    sc, sg, catmed = scores(M, rows)
    g12 = guard_g1_g2(M, sg, catmed)
    avail = np.ones(len(M.cfgs), bool) if subset is None else subset.copy()
    out = []
    while avail.any() and len(out) < n:
        allowed = avail & (g12 if use_guards else True)
        j = pick(sc, M, allowed)
        if j is None:
            break
        out.append({"config": M.cfgs[j]["name"], "score": float(sc[j]), "changes": M.cfgs[j]["changes"], "dist": M.cfgs[j]["dist"], "g1_g2": bool(g12[j]), **{f"signed_{s}": float(v[j]) for s, v in sg.items()}})
        avail[j] = False
    return out


def loco(M: Matrix, subset: np.ndarray | None = None, use_guards: bool = True) -> dict:
    """The leave-one-category-out score of the PROCEDURE (0.7): for every held-out category the rule is applied to the other categories, the winner (stock when no candidate passes the guards) is applied to the held-out
    items; held-out items are pooled.  Returns the pooled medians per sensor, the score (worse sensor), the signed medians, the guards on the pooled predictions and the winner of every fold."""
    cats = sorted(set(M.cat))
    sub = np.ones(len(M.cfgs), bool) if subset is None else subset
    pa = {s: [] for s in M.sensors()}
    ps = {s: [] for s in M.sensors()}
    pc = {s: [] for s in M.sensors()}
    pk = {s: [] for s in M.sensors()}                   # True where the fold had an admissible candidate (not the stock fallback)
    chosen = {}
    for c in cats:
        train = M.cat != c
        sc, sg, catmed = scores(M, train)
        g12 = guard_g1_g2(M, sg, catmed)
        allowed = sub & (g12 if use_guards else True)
        j = pick(sc, M, allowed) if allowed.any() else None
        had = j is not None
        if j is None:
            j = M.stock_idx
            chosen[c] = "stock|stock (no candidate passed)"
        else:
            chosen[c] = M.cfgs[j]["name"]
        test = M.cat == c
        for s in pa:
            m = test & (M.sensor == s)
            pa[s].append(M.ape[m, j]), ps[s].append(M.sg[m, j]), pc[s].append(M.cat[m]), pk[s].append(np.full(int(m.sum()), had))
    res = {"chosen": chosen, "sensors": {}}
    for s in pa:
        a, sg_, cc = np.concatenate(pa[s]), np.concatenate(ps[s]), np.concatenate(pc[s])
        kk = np.concatenate(pk[s])
        res["sensors"][s] = {"n": int(len(a)), "median_ape": S.median(a), "signed_median": S.median(sg_), "p90_ape": S.pct(a, 90), "mean_ape": float(a.mean()) if len(a) else float("nan"),
                             "n_candidate_folds": int(kk.sum()), "median_ape_candidate_folds": S.median(a[kk]) if kk.any() else float("nan")}
        res.setdefault("_a", {})[s], res.setdefault("_s", {})[s], res.setdefault("_c", {})[s] = a, sg_, cc
    res["score"] = max(v["median_ape"] for v in res["sensors"].values())
    cf = [v["median_ape_candidate_folds"] for v in res["sensors"].values()]
    res["score_candidate_folds"] = max(cf) if all(np.isfinite(cf)) else float("nan")      # the same score over the held-out items of the folds that had an admissible candidate
    res["g1"] = all(abs(v["signed_median"]) <= G1_ABS for v in res["sensors"].values())
    viol = []                                   # G2 on the pooled held-out predictions: a category whose stock median was below 10 % may not end above 15 %
    if M.stock_idx is not None:
        for s in pa:
            a, cc = res["_a"][s], res["_c"][s]
            for c in sorted(set(cc)):
                base = float(np.median(M.ape[(M.sensor == s) & (M.cat == c), M.stock_idx]))
                got = float(np.median(a[cc == c]))
                if base < G2_LOW and got > G2_HIGH:
                    viol.append({"sensor": s, "category": c, "stock_median": base, "held_out_median": got})
    res["g2"], res["g2_violations"] = not viol, viol
    res["folds_no_candidate"] = int(sum(1 for v in chosen.values() if v.endswith("(no candidate passed)")))
    return res


# ------------------------------------------------------------------------------------------------------------------------------ round 2a
def family_subset(M: Matrix, fam: str) -> np.ndarray:
    """Configurations of one family alone (+ stock): F2 = estimators at stock knobs; F3 .. F6 = knob sets of that family at the stock estimator."""
    out = np.zeros(len(M.cfgs), bool)
    for j, c in enumerate(M.cfgs):
        if c["name"] == "stock|stock":
            out[j] = True
        elif fam == "F2" and c["family"] == "F2" and c["knob"] == "stock":
            out[j] = True
        elif fam != "F2" and c["family"] == fam and c["est"] == "stock":
            out[j] = True
    return out


def family_table(M: Matrix, boot: S.Boot, capture: str) -> pd.DataFrame:
    """Per family and level: the in-sample score, the sensors' medians and signed medians, and the paired change of the score against stock with its category-cluster interval."""
    rows_all = np.ones(len(M.ape), bool)
    ci = boot.index(M.cat)
    sens = M.sensors()
    rep = {}
    for j in range(len(M.cfgs)):
        rep[j] = np.max(np.stack([boot.median(M.ape[M.sensor == s, j], ci[M.sensor == s]) for s in sens]), axis=0)
    sc, sg, catmed = scores(M, rows_all)
    g12 = guard_g1_g2(M, sg, catmed)                                      # information only at the family level (A1 item 1): the guards act on whole configurations
    si = M.stock_idx
    rows = []
    for fam in ("F2", "F3", "F4", "F5", "F6"):
        for j in np.nonzero(family_subset(M, fam))[0]:
            lo, hi = S.interval(rep[j] - rep[si])
            r = {"capture": capture, "family": fam, "config": M.cfgs[j]["name"], "changes": M.cfgs[j]["changes"], "score": float(sc[j]), "delta_vs_stock": float(sc[j] - sc[si]), "delta_lo": lo, "delta_hi": hi,
                 "g1_g2_pass": bool(g12[j])}
            for s in sens:
                r[f"median_{s}"] = float(np.median(M.ape[M.sensor == s, j]))
                r[f"signed_{s}"] = float(sg[s][j])
            rows.append(r)
    return pd.DataFrame(rows)


def best_per_family(M: Matrix) -> dict:
    """The best level of each family alone by the rule of 0.7 (in-sample, all DEV; the tolerance and the fewest-changes rule WITHOUT the guards G1 / G2, which act on the final selection among whole configurations,
    amendment A1) and whether it beats stock by more than the tolerance: {family: {config, score, stock_score, kept}}."""
    sc, _, _ = scores(M, np.ones(len(M.ape), bool))
    si = M.stock_idx
    out = {}
    for fam in ("F2", "F3", "F4", "F5", "F6"):
        sub = family_subset(M, fam)
        j = pick(sc, M, sub)
        out[fam] = {"config": M.cfgs[j]["name"], "score": float(sc[j]), "stock_score": float(sc[si]), "kept": bool(j != si and sc[si] - sc[j] > TOL)}
    return out


def combined_knobsets(M: Matrix, best: dict) -> dict[str, dict]:
    """Stage 2b (0.6): every non-empty subset of the kept knob families (F3, F4, F5, F6), each at its best level, as a knob set; {name: overrides}."""
    kept = {}
    for fam in ("F3", "F4", "F5", "F6"):
        b = best.get(fam)
        if b and b["kept"]:
            c = M.cfgs[M.name_idx[b["config"]]]
            kept[fam] = {k: v for k, v in c["knobs"].items() if v != K.stock_resolved("gt", "B")[k]}
    out: dict[str, dict] = {}
    fams = sorted(kept)
    for r in range(1, len(fams) + 1):
        for sub in itertools.combinations(fams, r):
            if len(sub) == 1:
                continue                                    # a single family is already a stage-2a knob set
            over: dict = {}
            for f in sub:
                over.update(kept[f])
            if "refine_order" in over:
                over["refine_order"] = "other"              # resolved order -> the knob value that means 'the other order'
            out[K.knob_name(over)] = K.validate(over)
    return out


def round2a(d: pd.DataFrame, boot: S.Boot, size_rule: dict | None = None) -> dict:
    res: dict = {"families": {}, "best": {}, "loco": {}, "knobs_2b": {}, "dropped": {}, "imputed": {}}
    ests = ("stock", "carve", "plane") + (("size_rule",) if size_rule else ())
    tables, loco_rows = [], []
    for cap in ("T2", "T6"):
        M = Matrix(d, cap, ests, size_rule)
        if not len(M.cfgs):
            continue
        res["dropped"][cap] = M.dropped
        res["imputed"][cap] = M.imputed
        tables.append(family_table(M, boot, cap))
        best = best_per_family(M)
        res["best"][cap] = best
        res["knobs_2b"][cap] = combined_knobsets(M, best)
        for fam in ("F2", "F3", "F4", "F5", "F6"):
            sub = family_subset(M, fam)
            lo = loco(M, sub, use_guards=False)                 # one family alone: the guards would reject nearly every level (the signed median is far from 0 until several are combined)
            loco_rows.append({"capture": cap, "family": fam, "loco_score": lo["score"], **{f"loco_median_{s}": v["median_ape"] for s, v in lo["sensors"].items()},
                              **{f"loco_signed_{s}": v["signed_median"] for s, v in lo["sensors"].items()}, "stock_score": float(scores(M, np.ones(len(M.ape), bool))[0][M.stock_idx]),
                              "folds_not_stock": int(sum(1 for v in lo["chosen"].values() if not v.startswith("stock|stock")))})
    res["family_table"] = pd.concat(tables, ignore_index=True) if tables else pd.DataFrame()
    res["loco_table"] = pd.DataFrame(loco_rows)
    return res


# ------------------------------------------------------------------------------------------------------------------------------ guards G3 and G4 and the final selection
def real_apes(runs_dir: Path, cells_csv: Path, knob: str) -> pd.DataFrame:
    """APE of the stock-gate / forced-carve / plane volumes of the four real cells under a knob set (eval.voldial_run real) against the weighed truth."""
    pub = pd.read_csv(cells_csv).astype({"n": str}).query("n == 'all'")
    rows = []
    for _, r in pub.iterrows():
        got = {}
        for mode in ("auto", "carve"):
            fs = sorted(Path(runs_dir).glob(f"{r['scan']}*__nall_p0_{mode}__{knob}.json"))
            if not fs:
                got = None
                break
            j = json.loads(fs[0].read_text())
            if "error" in j:
                got = None
                break
            got[mode] = {i["name"]: i for i in j["items"]}
        if got is None or r["item"] not in got["auto"] or r["item"] not in got["carve"]:
            rows.append({"scan": r["scan"], "item": r["item"], "knob": knob, "available": False})
            continue
        vs, vc, vp = got["auto"][r["item"]]["volume_ml"], got["carve"][r["item"]]["volume_ml"], got["auto"][r["item"]]["volume_plane_ml"]
        rows.append({"scan": r["scan"], "item": r["item"], "knob": knob, "available": True, "truth_ml": float(r["truth_ml"]), "stock": vs, "carve": vc, "plane": vp, "hmed": got["auto"][r["item"]].get("height_med_mm")})
    return pd.DataFrame(rows)


def guard_g3(runs_dir, cells_csv, knob: str, est: str, size_rule: dict | None = None) -> dict:
    """G3: each of the four real cells not worse than stock (stock knob set, stock estimator) by more than 2 points of APE against the weighed truth.  The estimator of the candidate is applied to the real cells' own three volumes
    (stock gate, forced carve, plane closing); a size rule is applied with its published parameters and the cells' median heights."""
    c, s = real_apes(Path(runs_dir), Path(cells_csv), knob), real_apes(Path(runs_dir), Path(cells_csv), "stock")
    if not len(c) or not c["available"].all() or not s["available"].all():
        return {"evaluated": False, "pass": None, "why": "real cells missing for this knob set or for stock"}
    if est == "size_rule":
        if not size_rule:
            return {"evaluated": False, "pass": None, "why": "size rule without parameters"}
        from eval import size_policy as SP
        vc_ = np.asarray(SP.apply(size_rule["policy"], size_rule.get("params", {}), c["stock"].values, c["carve"].values, c["plane"].values, c["hmed"].astype(float).values if c["hmed"].notna().all() else None), float)
    else:
        vc_ = c[est].values
    ape_c = S.ape(vc_, c["truth_ml"])
    ape_s = S.ape(s["stock"], s["truth_ml"])
    worse = ape_c - ape_s
    return {"evaluated": True, "pass": bool((worse <= G3_POINTS).all()), "max_worse_points": float(worse.max()), "cells": int(len(c)), "ape_candidate": [float(x) for x in ape_c], "ape_stock": [float(x) for x in ape_s]}


def guard_g4(val_items: pd.DataFrame, knob: str, est: str, size_rule: dict | None = None) -> dict:
    """G4 (a label): on the validation plates (GT masks, T2, iphone_v2) the median APE of the configuration not worse than stock by more than 1.0 point, else 'single-food mode only'."""
    v = val_items[(val_items["masks"] == "gt") & (val_items["rung"] == "B")]
    for col, val in (("split", "VAL"), ("capture", "T2"), ("sensor", "ip")):             # the validation plates: GT masks, T2, iphone_v2 (docs/VOL_DIAL.md 0.7)
        if col in v.columns:
            v = v[v[col] == val]
    v = v[v["scored"].astype(bool) & (v["n_gt"] == 1)]
    a, b = v[v["knob"] == knob], v[v["knob"] == "stock"]
    if not len(a) or not len(b):
        return {"evaluated": False, "label": None}
    ea, eb = S.ape(est_volume(a, est, size_rule), a["true_vol_ml"]), S.ape(est_volume(b, "stock"), b["true_vol_ml"])
    worse = S.median(ea) - S.median(eb)
    return {"evaluated": True, "n": int(len(a)), "median_candidate": S.median(ea), "median_stock": S.median(eb), "worse_points": float(worse), "label": "single-food mode only" if worse > G4_POINTS else "ok"}


def select(d: pd.DataFrame, boot: S.Boot, capture: str, size_rule: dict | None = None, real_runs=None, real_cells=None, val_items: pd.DataFrame | None = None) -> dict:
    """The final selection for one capture (0.7): the LOCO score of the procedure, the candidates examined in the order of the rule with G1 / G2 on all DEV, G3 on the real cells, the label of G4."""
    ests = ("stock", "carve", "plane") + (("size_rule",) if size_rule else ())
    M = Matrix(d, capture, ests, size_rule)
    if not len(M.cfgs):
        raise ValueError(f"no rows for capture {capture}")
    allrows = np.ones(len(M.ape), bool)
    lo = loco(M)
    cands = rank_candidates(M, allrows, n=MAX_CANDIDATES)
    unguarded = rank_candidates(M, allrows, n=MAX_CANDIDATES, use_guards=False)          # what the rule would pick without G1 / G2, flagged: the planner sees what the guards removed
    frozen = None
    for c in cands:
        cfg = M.cfgs[M.name_idx[c["config"]]]
        c["g3"] = guard_g3(real_runs, real_cells, cfg["knob"], cfg["est"], size_rule) if (real_runs and real_cells) else {"evaluated": False, "pass": None}
        c["g4"] = guard_g4(val_items, cfg["knob"], cfg["est"], size_rule) if val_items is not None else {"evaluated": False, "label": None}
        c["fix"] = ({sen: fix_label(d, boot, cfg["knob"], capture, sen, cfg["est"])["label"] for sen in M.sensors()} if cfg["knob"] != "stock" else None)   # reported, never used for the selection
        c["passes"] = bool(c["g1_g2"] and c["g3"].get("pass") is not False)
        if frozen is None and c["passes"] and c["g3"].get("evaluated"):
            frozen = c["config"]
    sc, sg, _ = scores(M, allrows)
    si = M.stock_idx
    return {"capture": capture, "n_items": int(len(M.ape)), "n_dropped_incomplete": M.dropped, "n_imputed_with_stock": M.imputed, "stock_score": float(sc[si]), "loco": {k: v for k, v in lo.items() if not k.startswith("_")}, "candidates": cands, "unguarded_top": unguarded,
            "frozen": frozen, "frozen_note": None if frozen else "no candidate passed G1, G2 and G3 with G3 evaluated (G3 needs the real-cell runs of the candidates)", "configs": [c["name"] for c in M.cfgs]}


def fix_label(d: pd.DataFrame, boot: S.Boot, knob: str, capture: str, sensor: str, est: str = "stock") -> dict:
    """FIX or COMPENSATION (docs/SURFACE_BIAS.md 0.4, reported, never used for selection): the paired per-item APE change of a configuration against stock at the rungs B, P, NP (median of the per-item differences, category-cluster
    interval).  FIX = the interval lies below 0 at two or more rungs and above 0 at none; COMPENSATION = it helps at B and at no other rung; 'no gain' otherwise; 'not evaluable' unless all three rungs have the knob set."""
    out = {"knob": knob, "estimator": est, "capture": capture, "sensor": sensor, "rungs": {}}
    g = d[(d["capture"] == capture) & (d["sensor"] == sensor) & (d["masks"] == "gt")]
    for rung in ("B", "P", "NP"):
        r = g[g["rung"] == rung]
        a, b = r[r["knob"] == knob].set_index(["scene", "item_id"]), r[r["knob"] == "stock"].set_index(["scene", "item_id"])
        idx = a.index.intersection(b.index)
        if not len(idx):
            continue
        va, vb = est_volume(a.loc[idx].reset_index(), est), est_volume(b.loc[idx].reset_index(), "stock")
        t = b.loc[idx, "true_vol_ml"].values.astype(float)
        diff = S.ape(va, t) - S.ape(vb, t)
        ci = boot.index(b.loc[idx, "category"])
        m, lo, hi = S.median_ci(boot, diff, ci)
        out["rungs"][rung] = {"n": int(len(idx)), "median_change": m, "lo": lo, "hi": hi, "improves": bool(hi < 0), "worse": bool(lo > 0)}
    r = out["rungs"]
    if set(r) != {"B", "P", "NP"}:
        out["label"] = "not evaluable (needs rungs B, P and NP)"
    else:
        imp = [k for k, v in r.items() if v["improves"]]
        worse = [k for k, v in r.items() if v["worse"]]
        out["label"] = "FIX" if len(imp) >= 2 and not worse else "COMPENSATION" if imp == ["B"] else "no gain"
    return out


# ------------------------------------------------------------------------------------------------------------------------------ TEST, once
def test_once(d: pd.DataFrame, frozen: dict, boot: S.Boot) -> dict:
    """The one scoring event on the TEST objects (0.7).  Per masks x rung x capture x sensor the STOCK configuration (stock knobs, stock estimator) and every frozen configuration of that capture (its knob set, its estimator, a
    size rule with its published parameters) are scored: median / mean / p90 APE and the signed median with category-clustered intervals.  The verdict is per configuration and needs BOTH sensors: the median at most 5 % and
    the signed median within +-2 % under each sensor ('met'), and the upper end of the median interval also at most 5 % ('met with confidence')."""
    d, cnt = prepare(d, "TEST")
    rows = []
    for k, g in group_keys(d, ("masks", "rung", "capture", "sensor", "knob")):
        masks, rung, cap, sen, knob = k
        todo = [("stock", "stock", None)] if knob == "stock" else []
        todo += [(c["name"], c["estimator"], c.get("size_rule")) for c in frozen["configs"] if str(c["knob"]) == knob and c["capture"] == cap]
        for label, est, sr in todo:
            v = est_volume(g, est, sr)
            a, sgn = S.ape(v, g["true_vol_ml"]), S.signed(v, g["true_vol_ml"])
            ci = boot.index(g["category"])
            m, lo, hi = S.median_ci(boot, a, ci)
            sm, slo, shi = S.median_ci(boot, sgn, ci)
            rows.append({"config": label, "masks": masks, "rung": rung, "capture": cap, "sensor": sen, "knob": knob, "estimator": est, "n": len(g), "categories": g["category"].nunique(), "median_ape": m, "lo": lo, "hi": hi,
                         "mean_ape": float(a.mean()), "p90_ape": S.pct(a, 90), "signed_median": sm, "sm_lo": slo, "sm_hi": shi, "met_sensor": bool(m <= 5.0 and abs(sm) <= 2.0), "conf_sensor": bool(hi <= 5.0 and abs(sm) <= 2.0)})
    table = pd.DataFrame(rows)
    verdict = pd.DataFrame()
    if len(table):
        vr = []
        for k, g in table.groupby(["config", "masks", "rung", "capture"]):
            both = set(g["sensor"]) >= set(SENSORS)
            vr.append({"config": k[0], "masks": k[1], "rung": k[2], "capture": k[3], "sensors": ",".join(sorted(g["sensor"])), "both_sensors": both, "worst_median_ape": float(g["median_ape"].max()),
                       "worst_abs_signed_median": float(g["signed_median"].abs().max()), "met": bool(both and g["met_sensor"].all()), "met_with_confidence": bool(both and g["conf_sensor"].all())})
        verdict = pd.DataFrame(vr)
    return {"table": table, "verdict": verdict, "counts": cnt}


# ------------------------------------------------------------------------------------------------------------------------------ driver
def write_report(out: Path, name: str, title: str, tables: dict, extra: str = "", csv_only: tuple = ("items",)) -> None:
    """One csv per table and a markdown file with the tables (the long per-item table `items` is a csv only)."""
    out.mkdir(parents=True, exist_ok=True)
    md = [f"# {title}\n", extra]
    for k, df in tables.items():
        if isinstance(df, pd.DataFrame):
            df.to_csv(out / f"{name}_{k}.csv", index=False)
            md.append(f"\n## {k}\n\n" + (f"({len(df)} rows: see {name}_{k}.csv)\n" if k in csv_only else md_table(df)))
    (out / f"{name}.md").write_text("\n".join(md))


def make_boot(d: pd.DataFrame, B: int) -> S.Boot:
    return S.Boot(sorted(d["category"].astype(str).unique()), B)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("round1", "round2a", "select", "test"):
        p = sp.add_parser(name)
        p.add_argument("--items", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--boot", type=int, default=S.B_DEFAULT)
        p.add_argument("--report", type=Path, default=None, help="the report.json of eval.voldial_collect: groups with more than 2 %% error cells stop the analysis (docs/VOL_DIAL.md 0.2)")
        p.add_argument("--no-report", action="store_true", help="explicitly run without the collector's report (synthetic rows, rehearsals)")
        p.add_argument("--allow-error-groups", action="store_true", help="go on although the report lists groups over the 2 %% error-cell limit (the planner has been told)")
        if name == "round1":
            p.add_argument("--strata", type=Path, default=None, help="category -> stratum TSV (results/voldial/easy_strata.tsv, docs/VOL_DIAL.md A3 item 5); without it only the size subsets are tabulated")
        if name in ("round2a", "select"):
            p.add_argument("--size-rule", type=Path, default=None)
        if name == "select":
            p.add_argument("--capture", required=True, choices=["T2", "T6"])
            p.add_argument("--real-runs", type=Path, default=None)
            p.add_argument("--real-cells", type=Path, default=None)
            p.add_argument("--val-items", type=Path, default=None)
        if name == "test":
            p.add_argument("--frozen", type=Path, required=True)
    a = ap.parse_args(argv)
    if not a.report and not a.no_report:
        ap.error("give --report (the collector's report.json: it holds the error-cell groups that stop the analysis) or --no-report")
    if a.report:
        rep = json.loads(Path(a.report).read_text())
        if rep.get("error_groups") and not a.allow_error_groups:
            print("STOP: more than 2 % error cells in these groups (docs/VOL_DIAL.md 0.2); the planner has to be told before they are analysed:\n" + json.dumps(rep["error_groups"], indent=1))
            raise SystemExit(2)
    if a.cmd == "test":
        fz = C.load_frozen(a.frozen)
        raw = load_items(a.items, a.frozen)
        d0, _ = prepare(raw, "TEST")
        boot = make_boot(d0, a.boot)
        res = test_once(raw, fz, boot)
        write_report(a.out, "test", "TEST scoring (once)", {"table": res["table"], "verdict": res["verdict"]}, f"frozen choice sha256 {fz['sha256']}; counts {json.dumps(res['counts'])}\n")
        print(md_table(res["verdict"]))
        return
    raw = load_items(a.items)
    d, cnt = prepare(raw, "DEV")
    if getattr(a, "strata", None):
        d = attach_strata(d, load_strata(a.strata))
    boot = make_boot(d, a.boot)
    size_rule = json.loads(a.size_rule.read_text()) if getattr(a, "size_rule", None) else None
    if a.cmd == "round1":
        tabs = round1(d, boot)
        write_report(a.out, "round1", "Round 1: baseline and component budget (DEV)", tabs, f"counts {json.dumps(cnt)}; categories {d['category'].nunique()}; bootstrap B = {boot.B}, seed {boot.seed}; strata {a.strata if a.strata else 'none'}\n")
        (a.out / "round1.json").write_text(json.dumps({"counts": cnt, "f7_trigger": tabs["f7_trigger"].to_dict("records")}, indent=1, default=float))
        print(md_table(tabs["baseline"][tabs["baseline"]["estimator"] == "stock"]))
    elif a.cmd == "round2a":
        res = round2a(d, boot, size_rule)
        write_report(a.out, "round2a", "Round 2a: families and nested leave-one-category-out (DEV)", {"family_table": res["family_table"], "loco_table": res["loco_table"]}, f"counts {json.dumps(cnt)}\n")
        knobs_2b: dict = {"stock": {}}
        groups = []
        for cap, ks in res["knobs_2b"].items():
            knobs_2b.update(ks)
            if ks:
                groups.append({"name": f"r2b_{cap}", "splits": ["DEV"], "captures": [cap], "sensors": ["ip", "v3b"], "rungs": ["B"], "masks": "gt", "masks_src": "-", "knobs": sorted(ks), "budget": True})
        (a.out / "knobs_2b.json").write_text(json.dumps(knobs_2b, indent=1))
        (a.out / "plan_2b.json").write_text(json.dumps({"set": "EASY", "groups": groups}, indent=1))
        (a.out / "round2a.json").write_text(json.dumps({"best": res["best"], "knobs_2b": res["knobs_2b"], "dropped": res["dropped"], "imputed_with_stock": res["imputed"]}, indent=1, default=float))
        print(md_table(res["loco_table"]))
    else:
        vi = load_items(a.val_items) if a.val_items else None                  # the same TEST refusal as every other item file
        res = select(d, boot, a.capture, size_rule, a.real_runs, a.real_cells, vi)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / f"select_{a.capture}.json").write_text(json.dumps(res, indent=1, default=float))
        print(json.dumps({k: res[k] for k in ("capture", "stock_score", "frozen", "frozen_note")}, default=float))


if __name__ == "__main__":
    main()
