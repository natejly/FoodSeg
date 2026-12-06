"""s3dfit_ceil_score: the tables of stage 1a of track MAIN/s3dfit (docs/S3D_FIT.md 0.12 (f)), computed from the committed rows of `eval.s3dfit_ceil_rows` with the statistics of the earlier track.

    python -m eval.s3dfit_ceil_score --rows results/s3dfit/ceil --out results/s3dfit/ceil [--B 10000]

Reads `item_rows.csv` (oracle arms + references on the same rows), `align_rows.csv` (one row per mesh), `extent_rows.csv` (one row per cell, T0 and T6).  Writes
    q1_tables.csv   Q1, the composition with the TRUE shape at its true pose (TRUE x ORACLE): per context (masks, rung), set (all 46 scenes / without the six flagged), population (all / 20 mL and above): the metrics of
                    0.7 of the declaration per configuration (per-sensor median APE with intervals, signed medians, p90, score = the worse sensor's, category-clustered intervals, paired differences to plane|stock and to the
                    owner's blend), the references (plane|stock, blend|w0.75, stock|stock, S_hid, S_ext, O_ext, O_hid1, O_hid2) on the same rows
    q2_tables.csv   Q2, SAM 3D's shape at its best placement for the truth (SAM x ORACLE): the aligned mesh alone, V_close, V_tight, V_mesh; median over views, best view by IoU (SAMbest), 8 parameters (SAM8)
    align_summary.csv, by_category.csv, by_convexity.csv   IoU / Chamfer / volume ratio (mesh level and item level, best view, the 8-parameter read-out, the starts), medians per category and convex / concave
    extent_summary.csv, extent_paired.csv, extent_corr.csv  Q5, the extent step per quantity by (capture, masks, rung, sensor), T6 against T0, and the azimuth gap against the long-axis ratio
Configurations are paired on the items every compared configuration has (the numbers dropped are in `n_dropped`); B = 10 000 category-clustered draws, seed 20261206, the same draws for every configuration of a table.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_score as SC
from eval import voldial_r2a as R
from eval import voldial_stats as S

CONTEXTS = (("gt", "B"), ("gt", "NP"), ("sam", "B"))
SETS = ("all46", "without6")
POPS = ("all", "ge20")
REFS = ["plane|stock", "blend|w0.75", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2"]
Q1_ARMS = REFS + ["TRUE|V_close", "TRUE|V_tight", "TRUE|V_mesh", "TRUE|V_close_unclipped", "TRUE|V_tight_shell"]
Q2_ARMS = REFS + [f"{p}|{q}" for p in ("SAM", "SAMbest", "SAM8") for q in ("aligned", "V_close", "V_tight", "V_mesh")] + ["SAM|V_close_unclipped", "SAM|V_tight_shell"]
CONVEX_CUT = SC.CONVEX_CUT
OPTIONAL = ("O_hid1", "O_hid2")      # the budget ceilings of the earlier track exist for GT masks only (no chain-mask row has them): absent from a context, not a reason to drop the context
EXT_QUANT = ("r_h", "r_L", "r_W", "s_ext", "s_ext_cubed", "cover_2mm", "az_gap_deg")


def kind_of(arm: str) -> str:
    if arm in ("O_ext", "O_hid1", "O_hid2") or arm.startswith(("TRUE|", "SAM|", "SAMbest|", "SAM8|")):
        return "oracle"
    return "S" if arm in ("S_hid", "S_ext") else "baseline"


# ------------------------------------------------------------------------------------------------------------------------------ Q1 / Q2 tables
def matrix(rows: pd.DataFrame, masks: str, rung: str, arms: list[str], drop_flagged: bool, pop: str) -> tuple[R.Matrix2 | None, dict]:
    """The matrix of one context on the items every arm of `arms` has under every sensor, and the population."""
    meta, piv = SC.context_frames(rows, masks, rung, drop_flagged)
    arms = [a for a in arms if a in piv or a not in OPTIONAL]
    missing = [a for a in arms if a not in piv]
    if missing:
        return None, {"missing_arms": missing}
    keep, info = SC.paired_rows(meta, piv, arms)
    T = meta[keep].reset_index(drop=True)
    cf = R.Cfgs()
    cf.add(R.STOCK_NAME, T["volume_ml"].to_numpy(float), "F2", "stock", {})
    for a in arms:
        cf.add(a, piv[a][keep], "REF", a, {})
    M = R.population(R.Matrix2(T, cf), pop)
    info["n_rows"] = int(len(M.meta))
    return M, info


def table(rows: pd.DataFrame, q: str, arms: list[str], B: int) -> pd.DataFrame:
    out = []
    for masks, rung in CONTEXTS:
        for set_ in SETS:
            for pop in POPS:
                M, info = matrix(rows, masks, rung, arms, set_ == "without6", pop)
                if M is None or len(M.meta) == 0:
                    continue
                st = R.Stats(M, B)
                plane, b75 = M.name_idx["plane|stock"], M.name_idx["blend|w0.75"]
                for a in ["stock|stock"] + arms:
                    if a not in M.name_idx:
                        continue
                    j = M.name_idx[a]
                    r = {"q": q, "masks": masks, "rung": rung, "set": set_, "pop": pop, "config": a, "kind": kind_of(a), "n_items": info["items_kept"] if pop == "all" else int(len(M.meta) // len(M.sensors())),
                         "n_dropped": info["items"] - info["items_kept"], **R.score_summary(M, st, j)}
                    r["d_plane"], r["d_plane_lo"], r["d_plane_hi"] = R.delta(st, j, plane)
                    r["d_bl75"], r["d_bl75_lo"], r["d_bl75_hi"] = R.delta(st, j, b75)
                    out.append(r)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ the alignment, per category and convexity
def pct(x, q) -> float:
    return float(np.percentile(np.asarray(x, float), q))


def align_summary(arows: pd.DataFrame, B: int) -> pd.DataFrame:
    out = []
    ok = arows[arows["iou"].notna()]
    for masks, g in ok.groupby("masks"):
        it = g.groupby("scene").agg(iou=("iou", "median"), chamfer_mm=("chamfer_mm", "median"), vol_ratio=("vol_ratio", "median"), category=("category", "first"))
        best = g.loc[g.groupby("scene")["iou"].idxmax()].set_index("scene")
        boot = S.Boot(sorted(set(it["category"].astype(str))), B=B)
        ci = boot.index(it["category"].astype(str).to_numpy())
        for q, vals in (("iou", g["iou"]), ("chamfer_mm", g["chamfer_mm"]), ("vol_ratio", g["vol_ratio"]), ("abs_vol_ratio_error_pct", (g["vol_ratio"] - 1).abs() * 100)):
            out.append({"level": "mesh", "masks": masks, "quantity": q, "n": int(len(vals)), "median": float(vals.median()), "p10": pct(vals, 10), "p90": pct(vals, 90), "lo": np.nan, "hi": np.nan})
        for q in ("iou", "chamfer_mm", "vol_ratio"):
            lo, hi = S.interval(boot.median(it[q].to_numpy(float), ci))
            out.append({"level": "item_median_over_views", "masks": masks, "quantity": q, "n": int(len(it)), "median": float(it[q].median()), "p10": pct(it[q], 10), "p90": pct(it[q], 90), "lo": lo, "hi": hi})
        itb = best[["iou", "chamfer_mm", "vol_ratio"]].join(it["category"])
        for q in ("iou", "chamfer_mm", "vol_ratio"):
            lo, hi = S.interval(boot.median(itb[q].to_numpy(float), boot.index(itb["category"].astype(str).to_numpy())))
            out.append({"level": "item_best_view", "masks": masks, "quantity": q, "n": int(len(itb)), "median": float(itb[q].median()), "p10": pct(itb[q], 10), "p90": pct(itb[q], 90), "lo": lo, "hi": hi})
        e8 = g[g["iou8"].notna()]
        if len(e8):
            for q, a, b in (("iou8", e8["iou8"], None), ("iou8_minus_iou7", e8["iou8"] - e8["iou"], None), ("chamfer8_mm", e8["chamfer8_mm"], None), ("vol_ratio8", e8["vol_ratio8"], None), ("k8", e8["k8"], None)):
                out.append({"level": "mesh_8_parameters", "masks": masks, "quantity": q, "n": int(len(a)), "median": float(a.median()), "p10": pct(a, 10), "p90": pct(a, 90), "lo": np.nan, "hi": np.nan})
        for q, a in (("iou_minus_iou_e0_start_only", g["iou"] - g["iou_e0"]), ("iou_minus_iou_e0i_start_only", (g["iou"] - g["iou_e0i"]).dropna()), ("iou_minus_best_icp_before_polish", g["iou"] - g["iou_icp_best"])):
            out.append({"level": "starts", "masks": masks, "quantity": q, "n": int(len(a)), "median": float(a.median()), "p10": pct(a, 10), "p90": pct(a, 90), "lo": np.nan, "hi": np.nan})
        for q, a in (("share_best_start_is_e0i", (g["start"] == "e0i").astype(float)), ("share_best_start_is_upright_yaw0", (g["start"] == "e0_yaw0_up").astype(float)),
                     ("share_e0_start_alone_misses_by_over_0.02", ((g["iou"] - g["iou_e0"]) > 0.02).astype(float)), ("share_iou_below_0.8", (g["iou"] < 0.8).astype(float))):
            out.append({"level": "starts", "masks": masks, "quantity": q, "n": int(len(a)), "median": float(a.mean()), "p10": np.nan, "p90": np.nan, "lo": np.nan, "hi": np.nan})
    return pd.DataFrame(out).rename(columns={"lo": "median_lo", "hi": "median_hi"})


def by_group(rows: pd.DataFrame, arows: pd.DataFrame, group: str, masks: str = "gt", rung: str = "B") -> pd.DataFrame:
    """Median APE (both sensors pooled) of the main arms, and the median IoU / Chamfer of the item's meshes, per category (group = 'category') or per convex / concave (group = 'convex')."""
    d = rows[(rows["masks"] == masks) & (rows["rung"] == rung)].copy()
    d["gt_id"] = d["gt_id"].astype(float).astype(int)
    d["convex"] = np.where(pd.to_numeric(d["gt_convexity"], errors="coerce").isna(), "unknown", np.where(pd.to_numeric(d["gt_convexity"], errors="coerce") >= CONVEX_CUT, "convex", "concave"))
    arms = ["plane|stock", "blend|w0.75", "S_hid", "TRUE|V_close", "TRUE|V_tight", "SAM|aligned", "SAM|V_close", "SAM|V_tight", "SAMbest|V_close", "SAM|V_mesh"]
    d = d[d["arm"].isin(arms)]
    d["ape"] = 100 * (d["volume_ml"].astype(float) - d["true_vol_ml"].astype(float)).abs() / d["true_vol_ml"].astype(float)
    d["signed"] = 100 * (d["volume_ml"].astype(float) - d["true_vol_ml"].astype(float)) / d["true_vol_ml"].astype(float)
    a = arows[(arows["masks"] == masks) & arows["iou"].notna()].copy()
    cat_of_scene = d.drop_duplicates("scene").set_index("scene")[["category", "convex"]]
    a = a.join(cat_of_scene[["convex"]], on="scene")
    out = []
    for key, g in d.groupby(group):
        r = {group: key, "masks": masks, "rung": rung, "n_items": int(g["scene"].nunique())}
        for arm in arms:
            v = g[g["arm"] == arm]
            r[f"ape_{arm}"] = float(v["ape"].median()) if len(v) else np.nan
            r[f"signed_{arm}"] = float(v["signed"].median()) if len(v) else np.nan
        ga = a[a[group] == key]
        r["iou_median"], r["chamfer_mm_median"], r["vol_ratio_median"], r["n_meshes"] = (float(ga["iou"].median()), float(ga["chamfer_mm"].median()), float(ga["vol_ratio"].median()), int(len(ga))) if len(ga) else (np.nan, np.nan, np.nan, 0)
        out.append(r)
    return pd.DataFrame(out).sort_values(f"ape_SAM|V_close" if "ape_SAM|V_close" in out[0] else group).reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------------------------------ Q5
def extent_summary(ext: pd.DataFrame, B: int) -> pd.DataFrame:
    out = []
    d = ext.copy()
    d["signed_cube_pct"] = (d["s_ext_cubed"] - 1.0) * 100.0
    d["height_cube_pct"] = (d["r_h"] ** 1.5 - 1.0) * 100.0
    d["long_cube_pct"] = (d["r_L"] ** 1.5 - 1.0) * 100.0
    d["width_cube_pct"] = (d["r_W"] ** 1.5 - 1.0) * 100.0
    qs = list(EXT_QUANT) + ["signed_cube_pct", "height_cube_pct", "long_cube_pct", "width_cube_pct"]
    for (cap, masks, rung, sensor), g in d.groupby(["capture", "masks", "rung", "sensor"]):
        g = g.dropna(subset=["category"])
        boot = S.Boot(sorted(set(g["category"].astype(str))), B=B)
        ci = boot.index(g["category"].astype(str).to_numpy())
        for q in qs:
            x = g[q].to_numpy(float)
            lo, hi = S.interval(boot.median(x, ci))
            out.append({"capture": cap, "masks": masks, "rung": rung, "sensor": sensor, "quantity": q, "n": int(np.isfinite(x).sum()), "median": float(np.nanmedian(x)), "lo": lo, "hi": hi, "p10": float(np.nanpercentile(x, 10)), "p90": float(np.nanpercentile(x, 90))})
    return pd.DataFrame(out).rename(columns={"lo": "median_lo", "hi": "median_hi"})


def extent_paired(ext: pd.DataFrame, B: int) -> pd.DataFrame:
    """T6 minus T0 on the same scene, GT masks, same sensor and rung: the median difference of each quantity with a category-clustered interval."""
    out = []
    d = ext[ext["masks"] == "gt"]
    for (rung, sensor), g in d.groupby(["rung", "sensor"]):
        a, b = g[g["capture"] == "T0"].set_index("scene"), g[g["capture"] == "T6"].set_index("scene")
        both = a.index.intersection(b.index)
        if len(both) == 0:
            continue
        cats = a.loc[both, "category"].astype(str).to_numpy()
        boot = S.Boot(sorted(set(cats)), B=B)
        ci = boot.index(cats)
        for q in EXT_QUANT:
            x = (b.loc[both, q].astype(float) - a.loc[both, q].astype(float)).to_numpy()
            lo, hi = S.interval(boot.median(x, ci))
            out.append({"rung": rung, "sensor": sensor, "quantity": q, "n": int(len(both)), "median_T0": float(np.median(a.loc[both, q].astype(float))), "median_T6": float(np.median(b.loc[both, q].astype(float))), "median_diff": float(np.median(x)), "lo": lo, "hi": hi})
    return pd.DataFrame(out).rename(columns={"lo": "median_diff_lo", "hi": "median_diff_hi"})


def extent_corr(ext: pd.DataFrame) -> pd.DataFrame:
    from scipy.stats import spearmanr
    out = []
    for (cap, masks, rung, sensor), g in ext.groupby(["capture", "masks", "rung", "sensor"]):
        for a, b in (("az_gap_deg", "r_L"), ("az_gap_deg", "r_W"), ("cover_2mm", "r_L"), ("cover_2mm", "r_h"), ("cover_2mm", "s_ext_cubed")):
            m = g[[a, b]].dropna()
            if len(m) > 3 and m[a].nunique() > 1 and m[b].nunique() > 1:
                rho, p = spearmanr(m[a], m[b])
                out.append({"capture": cap, "masks": masks, "rung": rung, "sensor": sensor, "x": a, "y": b, "n": int(len(m)), "spearman": float(rho), "p": float(p)})
    return pd.DataFrame(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    rows = pd.read_csv(a.rows / "item_rows.csv", low_memory=False)
    arows = pd.read_csv(a.rows / "align_rows.csv", low_memory=False)
    ext = pd.read_csv(a.rows / "extent_rows.csv", low_memory=False)
    a.out.mkdir(parents=True, exist_ok=True)
    table(rows, "Q1", Q1_ARMS, a.B).to_csv(a.out / "q1_tables.csv", index=False)
    table(rows, "Q2", Q2_ARMS, a.B).to_csv(a.out / "q2_tables.csv", index=False)
    align_summary(arows, a.B).to_csv(a.out / "align_summary.csv", index=False)
    by_group(rows, arows, "category").to_csv(a.out / "by_category.csv", index=False)
    by_group(rows, arows, "convex").to_csv(a.out / "by_convexity.csv", index=False)
    extent_summary(ext, a.B).to_csv(a.out / "extent_summary.csv", index=False)
    extent_paired(ext, a.B).to_csv(a.out / "extent_paired.csv", index=False)
    extent_corr(ext).to_csv(a.out / "extent_corr.csv", index=False)
    print("tables written to", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
