"""Assemble the markdown tables of the run_meal-learned chain from the stage outputs.

    python -m synth_learn.rm_report --out OUT      (OUT = $RL/out with tables/, sel/, frozen/, score/, transfer/, safety/)  ->  OUT/TABLES.md
Pure formatting of CSV / JSON written by synth_learn.rm_pipeline and synth_learn.rm_safety (no numbers are computed here except display rounding).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

NAMES = {"v_pipe": "run_meal (uncorrected)", "v_learned": "run_meal + learned", "v_noname": "learned, no name info", "v_shift": "constant bias shift", "v_pipe_resc": "run_meal, scene total set to GT (diagnostic)", "v_learned_resc": "learned, scene total set to GT (diagnostic)",
         "v_sum": "run_meal (uncorrected)", "v_item_sum": "sum of corrected items", "v_item_sum(oof items)": "sum of corrected items", "v_class_model": "class model", "v_class_noname": "class model, no name",
         "v_scene_model": "scene model", "v_scene_noname": "scene model, no name"}


def p(x, d=1):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.{d}f}"


def ci(r, a, b):
    return "" if pd.isna(r.get(a)) else f"[{100 * r[a]:.1f}, {100 * r[b]:.1f}]"


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r) + " |")
    return "\n".join(out)


def err_table(df: pd.DataFrame, extra_cols=()) -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        d = {"estimator": NAMES.get(r["estimator"], r["estimator"]), **{c: r[c] for c in extra_cols}, "n": int(r["n"]), "median APE %": p(r["med_ape"]), "95% CI": ci(r, "med_lo", "med_hi"),
             "signed bias %": p(r["bias"]), "mean APE %": p(r["mean_ape"]), "p90 APE %": p(r["p90_ape"]), "<5%": p(r["f5"], 0), "<10%": p(r["f10"], 0), "<20%": p(r["f20"], 0)}
        d["paired change in median APE vs uncorrected, pp [95% CI]"] = "" if pd.isna(r.get("d_med")) else f"{100 * r['d_med']:+.1f} [{100 * r['d_med_lo']:+.1f}, {100 * r['d_med_hi']:+.1f}]"
        d["paired change in mean APE, pp [95% CI]"] = "" if pd.isna(r.get("d_mean")) else f"{100 * r['d_mean']:+.1f} [{100 * r['d_mean_lo']:+.1f}, {100 * r['d_mean_hi']:+.1f}]"
        rows.append(d)
    return pd.DataFrame(rows)


def read(path):
    return pd.read_csv(path) if Path(path).exists() else None


def sel_section(o: Path, cond: str, L: list):
    d = o / "sel" / f"sel_{cond}"
    if not (d / "selection.json").exists():
        return
    s = json.loads((d / "selection.json").read_text())
    L.append(f"\n### Training pool, condition `{cond}` (out-of-fold, strict scene + asset folds)\n")
    L.append(f"Rows (kept items of scans with >= 2 kept items): {s['n_rows']}, with a GT target: {s['n_target']}, scenes {s['n_scenes']}, features {s['n_features']} ({s['n_features_noname']} without name information). "
             f"Share of the pool that is training data in a fold: {', '.join(f'{x:.2f}' for x in s['fold_train_frac'])}. Selected spec: `{s['spec_item']}`.\n")
    g = read(d / "grid_item.csv")
    if g is not None:
        g = g.sort_values("med_ape").head(8)
        L.append("Top 8 of the selection grid (median APE on the out-of-fold items):\n")
        L.append(md(pd.DataFrame({"loss": g["loss"], "depth": g["depth"], "trees": g["n_iter"], "min leaf": g["leaf"], "median APE %": [p(x) for x in g["med_ape"]], "mean APE %": [p(x) for x in g["mean_ape"]]})))
    it = read(d / "oof_items.csv")
    if it is not None:
        for conv in it["convention"].unique():
            sub = it[(it["convention"] == conv) & (it["subset"] == "all")]
            L.append(f"\nOut-of-fold per-item error, {conv}:\n")
            L.append(md(err_table(sub)))
        sub = it[(it["convention"] == "dropped (matched items only)") & (it["subset"] != "all") & (it["estimator"].isin(["v_pipe", "v_learned"]))]
        piv = sub.pivot_table(index="subset", columns="estimator", values=["med_ape", "n"], aggfunc="first")
        if len(piv):
            t = pd.DataFrame({"subset": piv.index, "n": [int(x) for x in piv[("n", "v_pipe")]], "run_meal median APE %": [p(x) for x in piv[("med_ape", "v_pipe")]],
                              "learned median APE %": [p(x) for x in piv[("med_ape", "v_learned")]]})
            L.append("\nOut-of-fold subsets (median APE):\n")
            L.append(md(t))
    for lvl, f in (("Dish total", "oof_scene.csv"), ("Food class on the dish", "oof_class.csv")):
        x = read(d / f)
        if x is not None:
            L.append(f"\nOut-of-fold {lvl} (scene-grouped folds):\n")
            L.append(md(err_table(x)))
    L.append("\nInterval coverage (nominal 80 %), out-of-fold:\n")
    L.append("```\n" + json.dumps({k: s[k] for k in s if k.startswith("coverage")}, indent=1) + "\n```")
    sv = read(d / "oof_selective.csv")
    if sv is not None:
        sv = sv[sv["coverage"].isin([1.0, 0.9, 0.8, 0.7, 0.5])]
        L.append("\nSelective prediction (out-of-fold; items with the smallest uncertainty kept):\n")
        L.append(md(pd.DataFrame({"rule": sv["rule"], "coverage": sv["coverage"], "n": sv["n"], "learned median APE % on kept": [p(x) for x in sv["med_ape"]], "mean APE %": [p(x) for x in sv["mean_ape"]],
                                  "p90 APE %": [p(x) for x in sv["p90_ape"]], "run_meal median APE % on the same kept items": [p(x) for x in sv["med_ape_uncorrected"]]})))
    lc = read(d / "learning_curve.csv")
    if lc is not None:
        g = lc.groupby("frac_train_scenes").agg(med=("med_ape", "mean"), sd=("med_ape", "std"), rows=("approx_train_rows", "first")).reset_index()
        L.append("\nLearning curve (out-of-fold median APE vs share of the training scenes; mean and sd over 3 subsamples):\n")
        L.append(md(pd.DataFrame({"share of training scenes": g["frac_train_scenes"], "approx. training rows": g["rows"], "median APE %": [p(x) for x in g["med"]], "sd pp": [p(x) for x in g["sd"]]})))


def score_section(o: Path, L: list):
    root = o / "score"
    if not root.exists():
        return
    L.append("\n## Held-out sets (each scored once; see looks.log)\n")
    if (root / "looks.log").exists():
        L.append("Look log:\n```\n" + (root / "looks.log").read_text() + "```\n")
    for sd in sorted(root.iterdir()):
        if not sd.is_dir() or sd.name == "looks":
            continue
        for md_ in sorted(sd.iterdir()):
            if not md_.is_dir():
                continue
            L.append(f"\n### {sd.name}: {md_.name}\n")
            sj = md_ / "summary.json"
            if sj.exists():
                s = json.loads(sj.read_text())
                L.append("Counts: " + ", ".join(f"{k} = {v}" for k, v in s.items() if k.startswith(("n_", "unmatched"))) + "\n")
            it = read(md_ / "items.csv")
            if it is not None:
                for conv in it["convention"].unique():
                    L.append(f"\nPer item, {conv}:\n")
                    L.append(md(err_table(it[(it["convention"] == conv) & (it["subset"] == "all")])))
                sub = it[(it["convention"] == "dropped (matched items only)") & (it["subset"] != "all") & (it["estimator"].isin(["v_pipe", "v_learned"]))]
                piv = sub.pivot_table(index="subset", columns="estimator", values=["med_ape", "n", "bias"], aggfunc="first")
                if len(piv):
                    L.append("\nSubsets (median APE %; bias = median signed %):\n")
                    L.append(md(pd.DataFrame({"subset": piv.index, "n": [int(x) for x in piv[("n", "v_pipe")]], "run_meal": [p(x) for x in piv[("med_ape", "v_pipe")]], "run_meal bias": [p(x) for x in piv[("bias", "v_pipe")]],
                                              "learned": [p(x) for x in piv[("med_ape", "v_learned")]], "learned bias": [p(x) for x in piv[("bias", "v_learned")]]})))
            cl = read(md_ / "classes.csv")
            if cl is not None:
                for conv in cl["convention"].unique():
                    L.append(f"\nPer food class on the dish, {conv}:\n")
                    L.append(md(err_table(cl[cl["convention"] == conv])))
            st = read(md_ / "scene_total.csv")
            if st is not None:
                L.append("\nDish-total volume:\n")
                L.append(md(err_table(st)))
            if sj.exists():
                keys = {k: s[k] for k in s if k.startswith(("coverage", "frozen_flag"))}
                L.append("\nCoverage / flag rule:\n```\n" + json.dumps(keys, indent=1) + "\n```")
            sv = read(md_ / "selective.csv")
            if sv is not None:
                sv = sv[sv["coverage"].isin([1.0, 0.9, 0.8, 0.7, 0.5])]
                L.append("\nSelective prediction (rank within this set):\n")
                L.append(md(pd.DataFrame({"rule": sv["rule"], "coverage": sv["coverage"], "n": sv["n"], "learned median APE % on kept": [p(x) for x in sv["med_ape"]], "mean APE %": [p(x) for x in sv["mean_ape"]],
                                          "run_meal on same kept": [p(x) for x in sv["med_ape_uncorrected"]]})))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    o = a.out
    L = ["# run_meal-learned correction: generated tables", ""]
    for cond in ("sam", "gt"):
        c = read(o / "tables" / f"counts_{cond}.csv")
        if c is not None:
            L.append(f"\n## Data counts, run_meal condition `{cond}`\n")
            L.append(md(c))
    L.append("\n## Selection, ablations, calibration (training pool only)")
    for cond in ("sam", "gt"):
        sel_section(o, cond, L)
    t = read(o / "transfer" / "transfer.csv")
    if t is not None:
        L.append("\n## Transfer between mask sources (out-of-fold, training pool)\n")
        L.append(md(pd.DataFrame({"trained on": t["train_on"], "tested on run_meal with": t["test_on_run_meal_masks"], "n": t["n"], "uncorrected median APE %": [p(x) for x in t["uncorrected_med_ape"]],
                                  "learned median APE %": [p(x) for x in t["learned_med_ape"]], "learned mean APE %": [p(x) for x in t["learned_mean_ape"]]})))
    fz = o / "frozen" / "FROZEN.json"
    if fz.exists():
        f = json.loads(fz.read_text())
        L.append("\n## Frozen checkpoints\n```\n" + json.dumps({k: v for k, v in f.items() if k != "models"} | {"models": {c: {"sha256": m["sha256"], "path": m["path"], "n_train_rows": m["meta"]["n_train_rows"], "pipeline_version": m["meta"]["pipeline_version"]} for c, m in f["models"].items()}}, indent=1) + "\n```")
    score_section(o, L)
    sf = o / "safety" / "safety.json"
    if sf.exists():
        L.append("\n## Single-item safety (correction enabled, gate = >= 2 kept items)\n")
        s = json.loads(sf.read_text())
        L.append(md(pd.DataFrame([{"set": k, **v} for k, v in s.items()])))
    (o / "TABLES.md").write_text("\n".join(L) + "\n")
    print("wrote", o / "TABLES.md")


if __name__ == "__main__":
    main()
