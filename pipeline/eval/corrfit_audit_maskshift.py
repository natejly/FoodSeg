"""corraudit step D: GT-mask -> SAM-mask transfer proxy for the learned correction (no nightgen SAM-mask table exists in results/corrfit).

    cd pipeline && OMP_NUM_THREADS=1 nice -n 15 python eval/corrfit_audit_maskshift.py [--B 2000]

Data: results/corrfit/s3dgt_items.csv and s3dsam_items.csv (corrfit stage 1 on the 167-174 old sam3_lora dev scenes, GT instance masks vs SAM 3 replay; NOT nightgen,
NOT MetaFood3D plated; the scene family overlaps stack_sam_v2's training pool, so frozen_old is not scored).  Scored rows only (target > 1 mL, n_gt >= 1).
Scene-grouped 5-fold CV (folds over the union of scenes, seed 0).  For each test fold, scored on the SAM-arm rows of the test scenes:
  none; bias_global / small_gbm / frozen_recipe_refit fitted on the GT-arm rows of the training scenes ("train GT -> deploy SAM", what corrfit proposes);
  the same models fitted on the SAM-arm rows of the training scenes ("train SAM -> deploy SAM").
`kind` (no SPLIT shape kind here) and `dish` are whatever the tables carry (constant fallbacks).  Outputs results/corrfit_audit/maskshift.{json,md}.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

import corrfit_audit_common as A
from corrfit_audit_common import C

MODELS = ["bias_global", "small_gbm", "frozen_recipe_refit"]


def prep(path):
    d = pd.read_csv(path)
    d = d[d["y"].notna()].copy()
    for c in ("category", "kind"):
        d[c] = d[c].fillna("unknown")
    d["dish"] = d["dish"].fillna("unknown")
    return C.prepare(d)


def make(n):
    return C.make_model(n, with_q=False, features=list(C.SMALL_FEATURES)) if n == "small_gbm" else C.make_model(n, with_q=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=A.B_DEF)
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args(argv)
    g, s = prep(A.REPO / "results/corrfit/s3dgt_items.csv"), prep(A.REPO / "results/corrfit/s3dsam_items.csv")
    scenes = np.array(sorted(set(g["scene"]) | set(s["scene"])))
    rng = np.random.default_rng(0)
    fold = dict(zip(rng.permutation(scenes), np.arange(len(scenes)) % a.k))
    g["fold"], s["fold"] = g["scene"].map(fold), s["scene"].map(fold)
    oof = {"none": np.zeros(len(s))}
    for n in MODELS:
        oof[f"{n}__trainGT"] = np.full(len(s), np.nan)
        oof[f"{n}__trainSAM"] = np.full(len(s), np.nan)
    for f in range(a.k):
        te = np.flatnonzero(s["fold"].to_numpy() == f)
        dte = s.iloc[te].reset_index(drop=True)
        for n in MODELS:
            oof[f"{n}__trainGT"][te] = make(n).fit(g[g["fold"] != f].reset_index(drop=True)).predict(dte)
            oof[f"{n}__trainSAM"][te] = make(n).fit(s[s["fold"] != f].reset_index(drop=True)).predict(dte)
    apes = {k: A.ape(s, v) for k, v in oof.items()}
    boot = A.cluster_boot(apes, s["scene"].to_numpy(), a.B, 0, refs=("none",))
    pair = {}
    for n in MODELS:
        pb = A.cluster_boot({"trainGT": apes[f"{n}__trainGT"], "trainSAM": apes[f"{n}__trainSAM"]}, s["scene"].to_numpy(), a.B, 0, refs=("trainSAM",))
        pair[n] = pb["trainGT"]
    res = {"n_sam_rows": len(s), "n_gt_rows": len(g), "n_scenes": int(s["scene"].nunique()), "boot": boot, "gt_minus_sam_training": pair}
    md = ["# corraudit D: train on GT-mask features, deploy on SAM-mask features (old sam3_lora scenes; proxy, not nightgen)", "",
          f"SAM-arm scored rows {len(s)} ({s['scene'].nunique()} scenes), GT-arm training pool {len(g)} rows; scene-grouped {a.k}-fold; scene-clustered bootstrap B = {a.B}.", "",
          "| arm (scored on SAM-mask rows of held-out scenes) | mean [CI] | median [CI] | d mean vs none | d median vs none |", "|---|---|---|---|---|"]
    for k in oof:
        e = boot[k]
        md.append(f"| {k} | {A.fmt_ci(e, 'mean')} | {A.fmt_ci(e, 'median')} | {A.fmt_d(e, 'd_mean_vs_none')} | {A.fmt_d(e, 'd_median_vs_none')} |")
    md += ["", "Paired: fitted on GT-mask rows minus fitted on SAM-mask rows (same SAM test rows; positive = GT-trained is worse):", ""]
    for n, e in pair.items():
        md.append(f"* {n}: d mean {A.fmt_d(e, 'd_mean_vs_trainSAM')}, d median {A.fmt_d(e, 'd_median_vs_trainSAM')}")
    A.jdump(res, A.OUT / "maskshift.json")
    (A.OUT / "maskshift.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "maskshift.md")


if __name__ == "__main__":
    main()
