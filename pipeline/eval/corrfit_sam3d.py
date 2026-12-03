"""corrfit section A (docs/CORRECTION_REFIT.md): SAM 3D outputs as FEATURES of the learned volume correction, Stage A (old sam3_lora dev scenes, no GPU).

    python corrfit_sam3d.py --items-gt gt_items.csv --items-sam sam_items.csv \
        --feat-gt results/sam3d_plated/features/features_gt.csv --feat-sam .../features_sam.csv --out results/corrfit/s3d

items-*: corrfit_collect output (119 f_ pipeline features per kept item) of corrfit_run on the same scenes with GT / SAM masks; feat-*: S3 features of sam3d_plated.
Join on (scene, item_id).  y = log(target_ml / s0_ml) from the S3 file (the SAM 3D study's own target and S0 volume); the join is validated by comparing s0_ml to geom_vol_ml.
Folds: grouped by scene, 5 folds, repeats seeds 0..2, identical for every variant.  Paired deltas via corrfit_fit.Boot (scene-clustered).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_fit as C  # noqa: E402

G_ABS = {"s3_abs_single_flat": "sam_single_flat_ml", "s3_abs_single_table": "sam_single_table_ml", "s3_abs_cons_flat": "sam_cons_flat_ml", "s3_abs_cons_table": "sam_cons_table_ml"}
G_RATIO = {"s3_ratio_single_flat": "ratio_single_flat", "s3_ratio_cons_flat": "ratio_cons_flat", "s3_ratio_cons_table": "ratio_cons_table"}
G_QUAL = {"s3_view_spread": "view_spread", "s3_sam_share": "sam_share", "s3_icp_resid": "icp_resid_mm_med", "s3_ext_scale": "ext_scale_med", "s3_n_views": "n_views"}
GROUPS = {"abs": list(G_ABS), "ratio": list(G_RATIO), "qual": list(G_QUAL)}
GROUPS["all"] = GROUPS["abs"] + GROUPS["ratio"] + GROUPS["qual"]
VARIANTS = ["base", "abs", "ratio", "qual", "all"]
FAMILIES = ["frozen_recipe_refit", "small_gbm"]
K, REPEATS = 5, (0, 1, 2)


def build_table(items_csv, feat_csv) -> tuple[pd.DataFrame, dict]:
    it = pd.read_csv(items_csv)
    ft = pd.read_csv(feat_csv)
    n_feat = len(ft)
    m = it.merge(ft[["scene", "item_id", "s0_ml", "target_ml"] + sorted(set(list(G_ABS.values()) + list(G_RATIO.values()) + list(G_QUAL.values())))], on=["scene", "item_id"], how="inner")
    info = {"items_run": int(len(it)), "features_rows": int(n_feat), "joined": int(len(m))}
    rel = (m["geom_vol_ml"] / m["s0_ml"] - 1).abs()
    info["s0_vs_geom_rel_diff"] = {"median": float(rel.median()), "p95": float(rel.quantile(0.95)), "frac_over_1pct": float((rel > 0.01).mean())}
    m = m[(m["target_ml"] > C.FLOOR_ML) & (m["s0_ml"] > 0)].reset_index(drop=True)
    m["true_vol_ml"], m["geom_vol_ml"] = m["target_ml"], m["s0_ml"]
    m["y"] = np.clip(np.log(m["target_ml"] / np.maximum(m["s0_ml"], C.FLOOR_ML)), -C.CLIP, C.CLIP)
    for k, c in G_ABS.items():
        m["f_" + k] = np.log1p(m[c].astype(float))
    for k, c in G_RATIO.items():
        m["f_" + k] = np.log(np.clip(m[c].astype(float), 1e-3, 1e3))
    for k, c in G_QUAL.items():
        m["f_" + k] = m[c].astype(float)
    m["kind"] = m["rm_kind"].astype(str)
    m["category"] = m["scene"].astype(str)
    m["split"] = "train"
    m["recipe"] = "old"
    info["n_items"], info["n_scenes"] = int(len(m)), int(m["scene"].nunique())
    info["sam3d_coverage"] = float(m["f_s3_abs_single_table"].notna().mean())
    return m, info


def folds_by_scene(df: pd.DataFrame, seed: int, k: int = K) -> np.ndarray:
    sc = np.array(sorted(df["scene"].unique()))
    np.random.default_rng(seed).shuffle(sc)
    fid = {s: i % k for i, s in enumerate(sc)}
    return np.array([fid[s] for s in df["scene"]])


def make(family: str, variant: str):
    extra = GROUPS.get(variant, [])
    if family == "small_gbm":
        return C.make_model("small_gbm", with_q=False, features=list(C.SMALL_FEATURES) + extra)
    return C.make_model(family, with_q=False)


def oof(df: pd.DataFrame, family: str, variant: str, fold: np.ndarray) -> np.ndarray:
    sam_cols = ["f_" + c for c in GROUPS["all"]]
    use = df if variant != "base" else df.drop(columns=sam_cols)
    if family == "frozen_recipe_refit" and variant != "base":
        keep = [c for c in sam_cols if c in [("f_" + g) for g in GROUPS[variant]]]
        use = df.drop(columns=[c for c in sam_cols if c not in keep])
    if family == "small_gbm":          # small_gbm only reads the columns named in its feature list
        use = df
    out = np.full(len(df), np.nan)
    for f in range(K):
        tr, te = fold != f, fold == f
        mdl = make(family, variant).fit(use[tr].reset_index(drop=True))
        out[te] = mdl.predict(use[te].reset_index(drop=True))
    return out


def analyse(df: pd.DataFrame, B: int, seed: int = 0) -> dict:
    boot = C.Boot(df["scene"], B, seed)
    res: dict = {"n_items": int(len(df)), "n_scenes": int(df["scene"].nunique()), "repeats": {}}
    for rep in REPEATS:
        fold = folds_by_scene(df, rep)
        yh = {"none": np.zeros(len(df))}
        yh["bias_global"] = np.full(len(df), np.nan)
        for f in range(K):
            yh["bias_global"][fold == f] = C.make_model("bias_global", with_q=False).fit(df[fold != f].reset_index(drop=True)).predict(df[fold == f].reset_index(drop=True))
        for fam in FAMILIES:
            for var in VARIANTS:
                yh[f"{fam}|{var}"] = oof(df, fam, var, fold)
        r = {"scores": C.score_models(df, yh, boot, "none"), "paired_vs_base": {}, "strata": {}}
        for fam in FAMILIES:
            base = yh[f"{fam}|base"]
            for var in VARIANTS[1:]:
                r["paired_vs_base"][f"{fam}|{var}"] = {s: C.paired_delta(df, yh[f"{fam}|{var}"], base, boot, s) for s in ("item_mape", "item_medape")}
        if rep == REPEATS[0]:
            fam = FAMILIES[0]
            strata = {"dish": df["dish"].astype(str).to_numpy(), "kind": df["kind"].astype(str).to_numpy()}
            conv = df["f_hf_convexity"].to_numpy(float)
            med = np.nanmedian(conv)
            strata["convexity"] = np.where(np.isnan(conv), "na", np.where(conv < med, "concave_irregular(<median)", "convex(>=median)"))
            for sname, lab in strata.items():
                for lv in sorted(set(lab)):
                    mk = lab == lv
                    if mk.sum() < 25 or df.loc[mk, "scene"].nunique() < 8:
                        continue
                    sub = df[mk].reset_index(drop=True)
                    bs = C.Boot(sub["scene"], B, seed)
                    for fam2 in FAMILIES:
                        r["strata"][f"{sname}={lv}|{fam2}"] = {"n_items": int(mk.sum()), "n_scenes": int(sub["scene"].nunique()),
                                                              "base_mape": float(np.mean(np.abs(np.exp(yh[f'{fam2}|base'][mk]) * sub['geom_vol_ml'] / sub['true_vol_ml'] - 1))),
                                                              "all_mape": float(np.mean(np.abs(np.exp(yh[f'{fam2}|all'][mk]) * sub['geom_vol_ml'] / sub['true_vol_ml'] - 1))),
                                                              "delta_all_vs_base": C.paired_delta(sub, yh[f"{fam2}|all"][mk], yh[f"{fam2}|base"][mk], bs, "item_mape")}
        res["repeats"][str(rep)] = r
    return res


def decision(arm_res: dict, family: str = FAMILIES[0], min_gain_pp: float = 1.0) -> dict:
    ds = [arm_res["repeats"][str(r)]["paired_vs_base"][f"{family}|all"]["item_mape"] for r in REPEATS]
    d0 = ds[0]
    med = float(np.median([d["delta"] for d in ds]))
    return {"repeat0_delta": d0["delta"], "repeat0_ci": [d0["lo"], d0["hi"]], "median_delta_over_repeats": med, "all_repeats_ci_excl_0": bool(all(d["hi"] < 0 for d in ds)),
            "pass": bool(d0["hi"] < 0 and d0["delta"] <= -min_gain_pp and med <= -min_gain_pp)}


def markdown(out: dict) -> str:
    L = ["# corrfit section A: SAM 3D features for the learned correction, Stage A (old sam3_lora dev scenes)", ""]
    for arm, ar in out["arms"].items():
        L += [f"## Arm {arm}: {ar['n_items']} items, {ar['n_scenes']} scenes (join: {json.dumps(out['join'][arm])})", ""]
        r0 = ar["repeats"]["0"]["scores"]
        L += [C.score_table(r0, "Out-of-fold scene-grouped CV, repeat 0 (d = paired vs none)")]
        L += ["", "Paired delta (variant minus base, same items and folds; negative = SAM 3D columns help), percentage points, per repeat:", "", "| family|variant | repeat | d item_mape [CI] | d item_medape [CI] |", "|---|---|---|---|"]
        for key in ar["repeats"]["0"]["paired_vs_base"]:
            for rep in REPEATS:
                p = ar["repeats"][str(rep)]["paired_vs_base"][key]
                a, b = p["item_mape"], p["item_medape"]
                L.append(f"| {key} | {rep} | {a['delta']:+.2f} [{a['lo']:+.2f}, {a['hi']:+.2f}] | {b['delta']:+.2f} [{b['lo']:+.2f}, {b['hi']:+.2f}] |")
        L += ["", "Strata (repeat 0; d = all SAM 3D columns minus base, item_mape pp):", "", "| stratum | N items / scenes | base mape | with-SAM3D mape | d [CI] |", "|---|---|---|---|---|"]
        for k, s in ar["repeats"]["0"]["strata"].items():
            d = s["delta_all_vs_base"]
            L.append(f"| {k} | {s['n_items']} / {s['n_scenes']} | {100*s['base_mape']:.1f} | {100*s['all_mape']:.1f} | {d['delta']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}] |")
        L += ["", f"Decision (primary family {FAMILIES[0]}, all columns): {json.dumps(out['decision'][arm])}", ""]
    L.append(f"Stage B triggered: **{out['stage_b']}** (rule: delta <= -1.0 pp, CI excludes 0, median over repeats <= -1.0 pp, in BOTH arms).")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--items-gt", required=True)
    ap.add_argument("--items-sam", required=True)
    ap.add_argument("--feat-gt", required=True)
    ap.add_argument("--feat-sam", required=True)
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out: dict = {"arms": {}, "join": {}, "decision": {}}
    for arm, (ic, fc) in {"gt": (a.items_gt, a.feat_gt), "sam": (a.items_sam, a.feat_sam)}.items():
        df, info = build_table(ic, fc)
        print(arm, info, flush=True)
        out["join"][arm] = info
        out["arms"][arm] = analyse(df, a.B)
        out["decision"][arm] = decision(out["arms"][arm])
    out["stage_b"] = bool(all(d["pass"] for d in out["decision"].values()))
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "s3d.json").write_text(json.dumps(C._jsonable(out), indent=1))
    (o / "s3d.md").write_text(markdown(out))
    print("stage_b", out["stage_b"], "decision", json.dumps(out["decision"], default=float))


if __name__ == "__main__":
    main()
