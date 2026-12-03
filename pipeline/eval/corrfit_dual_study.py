"""corrfit dual-estimator study driver (docs/CORRECTION_REFIT.md D / D.2).  Reads only TRAIN+VAL rows (held-out nightgen categories and TEST are filtered out by split).

    python corrfit_dual_study.py --gt dual_gt_items.csv --sam dual_sam_items.csv --sam-scenes dual_sam_scenes.csv \
        [--cond NAME=items.csv ...] [--sensor NAME=items.csv ...] --out results/corrfit_dual/study [--workers 5] [--B 2000] [--skip-perm]

Outputs study.json, study.md, lofo_oof_gt.csv (per-row out-of-fold log-corrections of every model).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_dual_fit as D  # noqa: E402
import corrfit_fit as C  # noqa: E402

BASE = ["none", "bias_global", "plane_only", "plane_bias", "carve_bias", "two_param", "blend_stock", "bias_kind:gt", "bias_kind:pred", "small_gbm:gt", "small_gbm:pred", "small_gbm:none", "refit"]
DUAL = ["blend_dual", "blend_path", "small_gbm_dual:gt", "small_gbm_dual:pred", "small_gbm_dual:none", "refit_dual"]
GUARDED = ["small_gbm:pred+guard", "small_gbm_dual:pred+guard", "refit+guard", "refit_dual+guard"]
PERM_BASE = ["blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual"]
PAIRS = [("blend_dual", "blend_stock"), ("blend_path", "blend_stock"), ("small_gbm_dual:pred", "small_gbm:pred"), ("small_gbm_dual:gt", "small_gbm:gt"), ("small_gbm_dual:none", "small_gbm:none"),
         ("refit_dual", "refit"), ("small_gbm_dual:pred+guard", "small_gbm:pred+guard"), ("refit_dual+guard", "refit+guard"), ("small_gbm:pred+guard", "small_gbm:pred"),
         ("refit+guard", "refit"), ("small_gbm_dual:pred+guard", "small_gbm_dual:pred"), ("refit_dual+guard", "refit_dual"), ("small_gbm:gt", "small_gbm:pred"), ("small_gbm:pred", "small_gbm:none"),
         ("blend_dual", "small_gbm:pred"), ("refit_dual", "small_gbm_dual:pred"), ("blend_dual", "plane_bias"), ("small_gbm_dual:pred", "plane_bias"),
         ("refit_dual", "plane_bias"), ("plane_bias", "bias_global"), ("plane_only", "none"), ("blend_dual", "bias_global")]
SELECT_ORDER = ["none", "bias_global", "plane_bias", "two_param", "blend_stock", "blend_dual", "blend_path", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual"]
SEEDS = D.PERM_SEEDS


def load(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in ("kind", "dish", "category", "family"):
        df[c] = df[c].fillna("na").astype(str)
    df = C.prepare(df)
    if "family" not in df.columns:
        df["family"] = df["category"]
    return D.add_dual_features(df)


def trval(df):
    return df[df["split"].isin(["train", "val"])].reset_index(drop=True)


def perm_names():
    return [f"perm{s}:{n}" for n in PERM_BASE for s in SEEDS]


def perm_avg_ape(df, oof):
    return {f"permavg:{n}": np.mean([D.ape(df, oof[f"perm{s}:{n}"]) for s in SEEDS], axis=0) for n in PERM_BASE if f"perm{SEEDS[0]}:{n}" in oof}


def family_table(df, oof, names):
    rows = []
    for fam, idx in df.groupby("family").indices.items():
        sub = df.iloc[idx]
        r = {"family": fam, "n": len(idx), "kind": sub["kind"].mode().iat[0]}
        for n in names:
            r[n] = float(D.ape(sub, oof[n][idx]).mean())
        rows.append(r)
    return pd.DataFrame(rows)


def strata(df, oof, B, names=("none", "bias_global", "plane_bias", "blend_stock", "blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual")):
    conv = df["f_dual_hf_convexity"].to_numpy(float)
    med = np.nanmedian(conv)
    lab = {"path": np.where(df["dual_path_plane"] > 0.5, "plane", "carve"), "dish(GT, stratum only)": df["dish"].to_numpy(), "recipe": df["recipe"].to_numpy(),
           "convexity": np.where(np.isnan(conv), "na", np.where(conv < med, "concave(<median)", "convex(>=median)")), "kind(GT, stratum only)": np.where(df["kind"] == "elongated", "elongated", "not elongated")}
    out = {}
    for s, v in lab.items():
        for lv in sorted(set(v)):
            m = v == lv
            sub = df[m].reset_index(drop=True)
            if sub["family"].nunique() < 3:
                continue
            pairs = [("blend_dual", "blend_stock"), ("small_gbm_dual:pred", "small_gbm:pred"), ("refit_dual", "refit")]
            out[f"{s}={lv}"] = D.cluster_stats(sub, {n: oof[n][m] for n in names}, pairs=pairs, B=min(B, 1000))
    return out


def md_models(st, names, title):
    L = [f"### {title}", "", f"N items {st['n_items']}, clusters {st['n_clusters']}; mean / median per-item APE %, [95 % cluster CI]; d = paired delta (negative = first model better), CI in pp; "
         "worse = share of clusters where the model is worse than the reference.", "",
         "| model | mean | median | signed mean / median | macro | d mean vs none | d mean vs global bias | d median vs global bias | clusters worse than none / than global bias |", "|---|---|---|---|---|---|---|---|---|"]
    for n in names:
        if n not in st["models"]:
            continue
        e = st["models"][n]
        pn, pg = st["pairs"].get(f"{n} - none"), st["pairs"].get(f"{n} - bias_global")
        L.append(f"| {n} | {D.fmt(e)} | {D.fmt(e, 'median')} | {e['signed_mean']:+.1f} / {e['signed_median']:+.1f} | {e['macro']:.1f} | {D.fmt_pair(pn) if pn else ''} | "
                 f"{D.fmt_pair(pg) if pg else ''} | {D.fmt_pair(pg, 'median') if pg else ''} | {(str(round(100 * pn['share_clusters_worse'])) + ' %') if pn else ''} / {(str(round(100 * pg['share_clusters_worse'])) + ' %') if pg else ''} |")
    return "\n".join(L)


def md_pairs(st, pairs, title):
    L = [f"### {title}", "", "| a - b | d mean [CI] | d median [CI] | clusters where a is worse |", "|---|---|---|---|"]
    for a, b in pairs:
        p = st["pairs"].get(f"{a} - {b}")
        if p:
            L.append(f"| {a} - {b} | {D.fmt_pair(p)} | {D.fmt_pair(p, 'median')} | {100 * p['share_clusters_worse']:.0f} % |")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--sam")
    ap.add_argument("--sam-scenes")
    ap.add_argument("--cond", nargs="*", default=[])
    ap.add_argument("--sensor", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--skip-perm", action="store_true")
    ap.add_argument("--only-cond", action="store_true", help="skip LOFO / VAL / SAM; run only the --cond and --sensor parts (output study_cond.*)")
    a = ap.parse_args(argv)
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res: dict = {}
    md: list[str] = ["# corrfit dual-estimator study (LOFO over TRAIN+VAL; held-out and TEST not read)", ""]
    gt = load(a.gt)
    tv = trval(gt)
    trn = gt[gt["split"] == "train"].reset_index(drop=True)
    if not a.only_cond:
        names = BASE + DUAL + GUARDED + ([] if a.skip_perm else perm_names())
        res["data"] = {"n_items": len(tv), "n_scenes": int(tv["scene"].nunique()), "n_families": int(tv["family"].nunique()), "path_plane_share": float(tv["dual_path_plane"].mean()),
                       "dual_carve_nan_share": float(tv["dual_v_carve"].isna().mean())}
        md.append(f"Data (GT masks): {res['data']}")
        # ---- primary: LOFO on GT masks
        oof = D.lofo(tv, names, workers=a.workers)
        pd.DataFrame({n: oof[n] for n in names}).assign(scene=tv["scene"], item_id=tv["item_id"], family=tv["family"]).to_csv(out_dir / "lofo_oof_gt.csv", index=False)
        extra = perm_avg_ape(tv, oof)
        keep = [n for n in names if not n.startswith("perm")]
        st = D.cluster_stats(tv, {n: oof[n] for n in keep}, pairs=PAIRS + [(n, "permavg:" + n) for n in PERM_BASE], B=a.B, extra_ape=extra)
        res["lofo_gt"] = st
        md.append(md_models(st, keep + [f"permavg:{n}" for n in PERM_BASE], "Primary: LOFO over TRAIN+VAL, GT masks (family-clustered)"))
        md.append(md_pairs(st, PAIRS + [(n, "permavg:" + n) for n in PERM_BASE], "Paired comparisons (dual vs stock-only, guard, labels, real vs permuted targets)"))
        ft = family_table(tv, oof, ["none", "bias_global", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual", "blend_dual"])
        ft.to_csv(out_dir / "lofo_by_family.csv", index=False)
        res["strata_gt"] = strata(tv, oof, a.B)
        for k, v in res["strata_gt"].items():
            md.append(md_models(v, ["none", "bias_global", "blend_stock", "blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual"], f"Stratum {k}"))
            md.append(md_pairs(v, [("blend_dual", "blend_stock"), ("small_gbm_dual:pred", "small_gbm:pred"), ("refit_dual", "refit")], f"Stratum {k}: dual minus stock-only"))
        # label predictor accuracy (LOFO, same cross-fit as the models)
        accs = []
        for fam in sorted(tv["family"].unique()):
            te = tv[tv["family"] == fam]
            tr = tv[(tv["family"] != fam) & (~tv["scene"].isin(te["scene"].unique()))]
            p = D.LabelPredictor().fit(tr).predict(te)
            accs.append({"family": fam, "n": len(te), "kind_acc": float((p["kind"] == te["kind"]).mean()), "dish_acc": float((p["dish"] == te["dish"]).mean())})
        la = pd.DataFrame(accs)
        res["label_acc"] = {"kind": float(np.average(la["kind_acc"], weights=la["n"])), "dish": float(np.average(la["dish_acc"], weights=la["n"]))}
        md.append(f"Label predictors, LOFO accuracy (item weighted): kind {res['label_acc']['kind']:.2f}, dish {res['label_acc']['dish']:.2f}")
        # ---- secondary: fit on TRAIN, score VAL, selection
        trn, val = gt[gt["split"] == "train"].reset_index(drop=True), gt[gt["split"] == "val"].reset_index(drop=True)
        vnames = [n for n in BASE + DUAL + GUARDED]
        vo = {n: D.fit_predict(n, trn, val, None, {}) for n in vnames}
        sv = D.cluster_stats(val, vo, cluster="family", pairs=PAIRS, B=a.B)
        sv_scene = D.cluster_stats(val, vo, cluster="scene", pairs=PAIRS, B=a.B)
        res["val"], res["val_scene_clustered"] = sv, sv_scene
        res["val_selection"] = D.select_on(val, vo, SELECT_ORDER)
        md.append(md_models(sv, vnames, "Secondary: fit on TRAIN, score VAL (clusters = the 6 VAL families)"))
        md.append(md_pairs(sv_scene, PAIRS[:6], "VAL, scene-clustered paired comparisons (dual - stock-only)"))
        md.append(f"VAL selection (rule of section D, pred labels only): {json.dumps(res['val_selection'])}")
        # ---- SAM masks
        if a.sam:
            sam = load(a.sam)
            stv = trval(sam)
            snames = [n for n in ["none", "bias_global", "blend_stock", "blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual", "small_gbm:pred+guard", "refit_dual+guard"]]
            scn = pd.read_csv(a.sam_scenes) if a.sam_scenes else None
            miss = None
            if scn is not None:
                q = scn[scn["split"].isin(["train", "val"])]
                miss = {"unmatched_gt": int(q["n_unmatched"].sum()), "gt_scored": int(q["n_gt_scored"].sum()), "miss_rate": float(q["n_unmatched"].sum() / max(q["n_gt_scored"].sum(), 1))}
            res["sam_miss"] = miss
            res["data_sam"] = {"n_items": len(stv), "n_scenes": int(stv["scene"].nunique())}
            o_s = D.lofo(stv, snames, workers=a.workers)
            st_s = D.cluster_stats(stv, o_s, pairs=PAIRS[:6], B=a.B)
            o_x = D.lofo(tv, snames, test=stv, workers=a.workers)
            st_x = D.cluster_stats(stv, o_x, pairs=PAIRS[:6], B=a.B)
            res["lofo_sam_trained"], res["lofo_gt_trained_sam_deployed"] = st_s, st_x
            md.append(f"SAM-mask table: {res['data_sam']}, unmatched GT items (miss rate): {miss}")
            md.append(md_models(st_s, snames, "SAM masks: LOFO trained and tested on SAM-mask rows (matched items)"))
            md.append(md_models(st_x, snames, "SAM masks: trained on GT-mask rows, deployed on SAM-mask rows (matched items)"))
            if miss:
                strict = {}
                for lab, o in (("sam_trained", o_s), ("gt_trained", o_x)):
                    for n in snames:
                        ap_ = D.ape(stv, o[n])
                        strict[f"{lab}:{n}"] = float((ap_.sum() + 100.0 * miss["unmatched_gt"]) / (len(ap_) + miss["unmatched_gt"]))
                res["sam_strict_mean"] = strict
                md.append("Strict per-item mean (misses count 100 %, point estimate): " + json.dumps({k: round(v, 1) for k, v in strict.items()}))

    # ---- robustness conditions on VAL scenes (models fitted on TRAIN, stock sensing)
    res["cond"] = {}
    cnames = ["none", "bias_global", "plane_only", "plane_bias", "carve_bias", "blend_stock", "blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual", "small_gbm:pred+guard", "refit_dual+guard"]
    fitted_pred = {n: None for n in cnames}
    for spec in a.cond:
        k, p = spec.split("=", 1)
        cdf = load(p)
        cv = cdf[cdf["split"] == "val"].reset_index(drop=True)
        if not len(cv):
            continue
        co = {n: D.fit_predict(n, trn, cv, None, {}) for n in cnames}
        sc = D.cluster_stats(cv, co, cluster="scene", pairs=PAIRS[:6], B=a.B)
        res["cond"][k] = sc
        md.append(md_models(sc, cnames, f"Robustness on VAL scenes, condition {k} (models fitted on TRAIN under stock sensing; scene-clustered)"))
    # ---- sensor shift (report only): models fitted on all TRAIN+VAL, scored on other-sensor DEV rows
    res["sensor"] = {}
    for spec in a.sensor:
        k, p = spec.split("=", 1)
        sdf = load(p)
        so = {n: D.fit_predict(n, tv, sdf, None, {}) for n in cnames}
        ss = D.cluster_stats(sdf, so, cluster="scene", pairs=PAIRS[:6], B=a.B)
        res["sensor"][k] = ss
        md.append(md_models(ss, cnames, f"Sensor shift {k} (fitted on all TRAIN+VAL, stock sensing; report only; scene-clustered)"))
    suf = "_cond" if a.only_cond else ""
    (out_dir / f"study{suf}.json").write_text(json.dumps(res, indent=1, default=float))
    (out_dir / f"study{suf}.md").write_text("\n\n".join(md))
    print("wrote", out_dir)


if __name__ == "__main__":
    main()
