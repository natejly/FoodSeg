"""Stages of the run_meal-trained correction (one command each; every stage writes its tables to disk, so a Slurm chain can run them unattended).

    python -m synth_learn.rm_pipeline table  --runs RUNS --out TABLES            collect the stored run_meal results into tables (+ counts)
    python -m synth_learn.rm_pipeline select --tables TABLES --cond sam --out SEL    model selection / ablations / learning curve / calibration / selective prediction (train pool only)
    python -m synth_learn.rm_pipeline freeze --tables TABLES --sel SEL --out FROZEN [--commit C]   fit + freeze the checkpoints, write FROZEN.json and frozen.ok
    python -m synth_learn.rm_pipeline score  --frozen FROZEN --tables TABLES --sets fresh,v4test,v4novel --out SCORE   score every held-out set ONCE (look log)
    python -m synth_learn.rm_pipeline retrain --runs RUNS --out DIR [--commit C]   table + select + freeze in one command (re-run after a change of the pipeline defaults)

Protocol (written before any held-out number): items = kept run_meal items of scans with >= 2 kept items (the gate); target = log(GT target / run_meal volume) with GT target = sum of
the GT items the item covers; selection by out-of-fold median APE on the training pool in folds disjoint in scenes AND mesh assets (synth_learn.data.make_folds 'strict');
interval calibration by split-conformal quantile regression on those out-of-fold predictions; selective prediction by the calibrated interval width.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import itertools
import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import metrics as MT
from synth_learn import rm_apply as A
from synth_learn import rm_data as D
from synth_learn import rm_eval as E
from synth_learn import rm_features as F
from synth_learn import rm_model as M

TRAIN_SETS = ["v3train", "v3val", "gtrain", "gval"]
EVAL_GROUPS = {"fresh_test": ["fresh_test"], "fresh_novel": ["fresh_novel"], "v4test": ["v4test"], "v4novel": ["v4novel"]}
SCORE_SETS = {"fresh": ["fresh_test", "fresh_novel"], "v4test": ["v4test"], "v4novel": ["v4novel"]}
GRID = [M.Spec(loss=lo, depth=d, n_iter=n, leaf=lf) for lo, d, n, lf in itertools.product(("squared_error", "absolute_error"), (2, 3, 4), (100, 200, 300), (10, 20, 40))]
GRID_AGG = [M.Spec(loss=lo, depth=d, n_iter=n, leaf=lf) for lo, d, n, lf in itertools.product(("squared_error", "absolute_error"), (2, 3), (60, 120), (10, 25))]
KEEP = (0.9, 0.8, 0.7, 0.5)
SAM_PRIMARY_MIN_COVERAGE = 0.85      # primary training condition = SAM 3 masks if at least this share of the training scenes has a SAM run, else GT masks
PROTO = ("GATE: scans with >= 2 kept items.  Primary condition: SAM 3 masks when >= 85 % of the training scenes have a clean SAM run, else GT masks.  "
         "Selection: min out-of-fold median APE (strict scene+asset folds, seed 0, 5 folds); ties within 0.2 pp -> fewer trees x depth.  "
         "Intervals: CQR at 80 % on the out-of-fold predictions.  Flag: calibrated width above the 80 %-keep quantile of the out-of-fold widths.")


def code_sha() -> str:
    h = hashlib.sha256()
    for p in sorted(Path(__file__).parent.glob("*.py")):
        h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ table
def cmd_table(a):
    out = Path(a.out)
    for cond in a.conds.split(","):
        res, bad = D.load_results(a.runs, cond)
        if getattr(a, "pipeline_version", None):     # stamp the training runs with the fingerprint of the tree the checkpoint will be used on (provenance: results/plated_volume/ADOPTED_STACK.md)
            log(cond, "pipeline_version of the runs", sorted({str(r.get("pipeline_version"))[:12] for r in res}), "->", a.pipeline_version[:12])
            for r in res:
                r["pipeline_version"] = a.pipeline_version
        log(cond, "scenes ok", len(res), "errored", len(bad), bad[:5])
        (out / cond).mkdir(parents=True, exist_ok=True)
        groups = {"train": TRAIN_SETS, **EVAL_GROUPS}
        cnt = []
        for g, sets in groups.items():
            rr = [r for r in res if r["set"] in sets]
            if not rr:
                continue
            items, scenes, classes, gts = D.build(rr)
            for nm, df in (("items", items), ("scenes", scenes), ("classes", classes), ("gts", gts)):
                df.to_pickle(out / cond / f"{g}_{nm}.pkl")
            sc = D.scored_items(items) if len(items) else items
            c = {"cond": cond, "group": g, "scenes": len(rr), "errored_scenes": sum(b.split(":")[0] in sets for b in bad), "kept_items": len(items), "scored_items": len(sc),
                 "orphan_items": int(items["orphan"].sum()) if len(items) else 0, "merged_items(n_gt>=2)": int((items["n_gt"] >= 2).sum()) if len(items) else 0,
                 "gt_items_scored": len(gts), "unmatched_dropped": int((gts["status"] == "dropped").sum()), "unmatched_no_lift": int((gts["status"] == "no lifted points").sum()),
                 "unmatched_other": int((gts["status"] == "other").sum()), "scenes_ge2_items": int((scenes["n_items"] >= 2).sum()),
                 "versions": ",".join(sorted({str(v)[:12] for v in scenes["pipeline_version"].dropna().unique()}))}
            cnt.append(c)
            log(c)
        pd.DataFrame(cnt).to_csv(out / f"counts_{cond}.csv", index=False)


def load_group(tables, cond, g):
    p = Path(tables) / cond
    return tuple(pd.read_pickle(p / f"{g}_{n}.pkl") for n in ("items", "scenes", "classes", "gts"))


# ------------------------------------------------------------------ helpers shared by select / freeze
def prep_items(items: pd.DataFrame):
    df = items[items["s_n_items"] >= 2].reset_index(drop=True)
    has_y = ((df["n_gt"] >= 1) & (df["target_ml"] > 1.0)).to_numpy()
    y = np.full(len(df), np.nan)
    if has_y.any():
        y[has_y] = M.target_of(df[has_y])
    return df, has_y, y


def usable(df: pd.DataFrame, cols) -> list[str]:
    return [c for c in cols if df[c].nunique(dropna=True) > 1]


def drop_name(cols):
    return [c for c in cols if "kind_" not in c and c not in F.NAME_COLS]


def item_cols(df, use_name=True):
    return usable(df, F.feature_columns(df.columns, use_name))


def agg_cols(df, level):
    ban = {"scene", "name", "kind", "set", "cond", "container", "gt_ml", "gt_total_ml", "n_gt", "n_gt_scored", "status", "seconds", "pipeline_version", "v_item_sum", "target_ml", "touch", "stacked"}
    return usable(df, [c for c in df.columns if c not in ban and not F.is_wallclock(c) and pd.api.types.is_numeric_dtype(df[c])])


def fit_folds(folds, has_y):
    return [(tr[has_y[tr]], te) for tr, te in folds]


def oof_est(df, has_y, y, folds, spec, cols, base_col="v_pipe", seed=0):
    return M.oof(df, fit_folds(folds, has_y), spec, cols, y, base_col, seed)


def med_ape(df, has_y, lr, base_col="v_pipe", tcol="target_ml"):
    m = has_y & np.isfinite(lr)
    est = M.base_of(df, base_col)[m] * np.exp(lr[m])
    return float(np.median(np.abs(est / df[tcol].to_numpy(float)[m] - 1))), float(np.mean(np.abs(est / df[tcol].to_numpy(float)[m] - 1))), int(m.sum())


def pick(rows: list[dict]) -> int:
    best = min(r["med_ape"] for r in rows)
    ok = [i for i, r in enumerate(rows) if r["med_ape"] <= best + 0.002]
    return min(ok, key=lambda i: (rows[i]["n_iter"] * rows[i]["depth"], rows[i]["med_ape"]))


def select_spec(df, has_y, y, folds, cols, grid, base_col="v_pipe", tcol="target_ml", seed=0, quiet=False):
    rows = []
    for sp in grid:
        o = oof_est(df, has_y, y, folds, sp, cols, base_col, seed)
        mape, mean, n = med_ape(df, has_y, o["lr"], base_col, tcol)
        rows.append({**asdict(sp), "med_ape": mape, "mean_ape": mean, "n": n})
        if not quiet:
            log("  ", sp.tag(), f"{mape:.4f} {mean:.4f} n={n}")
    return rows, grid[pick(rows)]


def shift_oof(df, has_y, y, folds):
    """Median log-ratio of the training side (a constant global bias correction): the trivial learned baseline."""
    s = np.full(len(df), np.nan)
    for tr, te in folds:
        t = tr[has_y[tr]]
        s[te] = np.median(y[t])
    return s


def width_thresholds(width, keep=KEEP):
    w = width[np.isfinite(width)]
    return {str(k): float(np.quantile(w, k)) for k in keep}


# ------------------------------------------------------------------ select
def cmd_select(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items, scenes, classes, gts = load_group(a.tables, a.cond, "train")
    df, has_y, y = prep_items(items)
    log(f"[{a.cond}] train rows (scans with >= 2 kept items): {len(df)}, with target {int(has_y.sum())}, scenes {df['scene'].nunique()}")
    cols, cols_nn = item_cols(df, True), item_cols(df, False)
    log("features", len(cols), "without name", len(cols_nn))
    folds = D.scene_folds(df, 5, 0, "strict")
    summary = {"cond": a.cond, "protocol": PROTO, "n_rows": len(df), "n_target": int(has_y.sum()), "n_scenes": int(df["scene"].nunique()), "n_features": len(cols), "n_features_noname": len(cols_nn),
               "fold_train_frac": [float(len(tr) / len(df)) for tr, _ in folds]}
    rows, spec = select_spec(df, has_y, y, folds, cols, GRID)
    pd.DataFrame(rows).to_csv(out / "grid_item.csv", index=False)
    spec_nn = M.Spec(**{**asdict(spec), "use_name": False})
    log("selected", spec.tag())
    summary["spec_item"], summary["spec_item_noname"] = asdict(spec), asdict(spec_nn)
    # out-of-fold predictions of the selected spec (point + raw quantiles), with and without the name
    o, o_nn = oof_est(df, has_y, y, folds, spec, cols), oof_est(df, has_y, y, folds, spec_nn, cols_nn)
    sh = shift_oof(df, has_y, y, folds)
    fold_of = np.full(len(df), -1)
    for i, (_, te) in enumerate(folds):
        fold_of[te] = i
    Q, oc = M.calibrated(o, y)
    Q_nn, oc_nn = M.calibrated(o_nn, y)
    base = M.base_of(df)
    df["v_learned"], df["v_noname"], df["v_shift"] = base * np.exp(o["lr"]), base * np.exp(o_nn["lr"]), base * np.exp(sh)
    df["q10"], df["q90"], df["width"] = base * np.exp(oc["lo_lr"]), base * np.exp(oc["hi_lr"]), oc["width"]
    df["q10_raw"], df["q90_raw"] = base * np.exp(o["lo_lr"]), base * np.exp(o["hi_lr"])
    df["fold"] = fold_of
    summary["cqr_Q"], summary["cqr_Q_noname"] = Q, Q_nn
    summary["width_thr"] = width_thresholds(oc["width"])
    # coverage: raw heads, calibrated, and calibrate-on-some-folds / test-on-others (the honest check)
    m = has_y & np.isfinite(o["lr"])
    cov = {"raw_q10_q90": E.coverage(df["q10_raw"][m], df["q90_raw"][m], df["target_ml"][m]), "calibrated_oof(in-sample Q)": E.coverage(df["q10"][m], df["q90"][m], df["target_ml"][m])}
    rng = np.random.default_rng(0)
    sc_u = df["scene"].unique()
    reps = []
    for r in range(20):
        half = set(rng.choice(sc_u, len(sc_u) // 2, replace=False))
        cal = m & df["scene"].isin(half).to_numpy()
        tst = m & ~df["scene"].isin(half).to_numpy()
        q = M.cqr_q(y[cal], o["lo_lr"][cal], o["hi_lr"][cal])
        lo, hi = base[tst] * np.exp(o["lo_lr"][tst] - q), base[tst] * np.exp(o["hi_lr"][tst] + q)
        reps.append(E.coverage(lo, hi, df["target_ml"][tst])["cover"])
    cov["calibrate_on_half_the_scenes_test_on_the_other(20 splits)"] = {"mean": float(np.mean(reps)), "min": float(np.min(reps)), "max": float(np.max(reps))}
    sub = {}
    for k in sorted(df["kind"].unique()):
        mk = m & (df["kind"] == k).to_numpy()
        if mk.sum() >= 20:
            sub[f"kind={k}"] = E.coverage(df["q10"][mk], df["q90"][mk], df["target_ml"][mk])
    for nm, mk in (("isolated", ~df["stacked"].to_numpy(bool)), ("stacked", df["stacked"].to_numpy(bool)), ("bowl", (df["container"] == "bowl").to_numpy()), ("plate", (df["container"] == "plate").to_numpy())):
        sub[nm] = E.coverage(df["q10"][m & mk], df["q90"][m & mk], df["target_ml"][m & mk])
    cov["subsets_calibrated"] = sub
    summary["coverage_oof"] = cov
    # OOF item report (strict folds), incl. both conventions
    sc_df = df[has_y].reset_index(drop=True)
    g_tr = gts[gts["scene"].isin(df["scene"].unique())]
    rep = E.item_report(sc_df, g_tr, ["v_pipe", "v_shift", "v_learned", "v_noname"], B=2000, B_sub=500)
    rep.to_csv(out / "oof_items.csv", index=False)
    # selective prediction on OOF
    sel = [E.risk_coverage(sc_df["width"], sc_df["v_learned"], sc_df["v_pipe"], sc_df["target_ml"]).assign(rule="calibrated interval width")]
    sel.append(E.risk_coverage(np.abs(np.log(sc_df["v_learned"] / sc_df["target_ml"])), sc_df["v_learned"], sc_df["v_pipe"], sc_df["target_ml"]).assign(rule="oracle (true error)"))
    sel.append(E.risk_coverage(np.random.default_rng(0).random(len(sc_df)), sc_df["v_learned"], sc_df["v_pipe"], sc_df["target_ml"]).assign(rule="random"))
    sel.append(E.risk_coverage(1.0 / np.maximum(sc_df["v_pipe"], 1e-3), sc_df["v_learned"], sc_df["v_pipe"], sc_df["target_ml"]).assign(rule="flag smallest volumes"))
    pd.concat(sel).to_csv(out / "oof_selective.csv", index=False)
    # learning curve: fraction of the training scenes
    lc = []
    for fr in (0.1, 0.2, 0.35, 0.5, 0.75, 1.0):
        for seed in range(3):
            lr_all = np.full(len(df), np.nan)
            rr = np.random.default_rng(100 + seed)
            for tr, te in folds:
                t = tr[has_y[tr]]
                us = np.unique(df["scene"].to_numpy()[t])
                keep = set(rr.choice(us, max(int(round(fr * len(us))), 3), replace=False))
                t2 = t[np.isin(df["scene"].to_numpy()[t], list(keep))]
                b = M.fit(spec, df.iloc[t2], cols, y[t2])
                lr_all[te] = b.point.predict(M.design(df.iloc[te], b.cols))
            mape, mean, n = med_ape(df, has_y, lr_all)
            lc.append({"frac_train_scenes": fr, "seed": seed, "med_ape": mape, "mean_ape": mean, "n_test": n, "approx_train_rows": int(fr * np.mean([has_y[tr].sum() for tr, _ in folds]))})
        log("learning curve", fr, np.mean([r["med_ape"] for r in lc if r["frac_train_scenes"] == fr]))
    pd.DataFrame(lc).to_csv(out / "learning_curve.csv", index=False)
    # class and scene level
    cl_sel = _select_agg(a, out, df, folds, classes, scenes, gts)
    summary.update(cl_sel)
    (out / "selection.json").write_text(json.dumps(summary, indent=1, default=float))
    df.to_pickle(out / "oof_items_table.pkl")
    log("select done", a.cond, "OOF median APE: uncorrected", float(np.median(np.abs(sc_df.v_pipe / sc_df.target_ml - 1))), "learned", float(np.median(np.abs(sc_df.v_learned / sc_df.target_ml - 1))))


def _agg_models(df_agg, base, tcol, seed_folds_scene, grid, tag, out, has_unique):
    ok = (df_agg[tcol] > 1.0).to_numpy() & (df_agg[base] > 0).to_numpy()
    d = df_agg.reset_index(drop=True)
    y = np.full(len(d), np.nan)
    y[ok] = np.clip(np.log(d.loc[ok, tcol].to_numpy(float)) - np.log(M.base_of(d[ok], base)), -M.CLIP, M.CLIP)
    cols = agg_cols(d, tag)
    cols_nn = drop_name(cols)
    folds = D.group_folds(d["scene"], 5, 0)
    rows, spec = select_spec(d, ok, y, folds, cols, grid, base, tcol, quiet=True)
    pd.DataFrame(rows).to_csv(out / f"grid_{tag}.csv", index=False)
    o = oof_est(d, ok, y, folds, spec, cols, base)
    spec_nn = M.Spec(**{**asdict(spec), "use_name": False})
    o_nn = oof_est(d, ok, y, folds, spec_nn, cols_nn, base)
    Q, oc = M.calibrated(o, y)
    Q_nn, oc_nn = M.calibrated(o_nn, y)
    sh = shift_oof(d, ok, y, folds)
    b = M.base_of(d, base)
    d["v_shift"], d["v_model"], d["v_noname"] = b * np.exp(sh), b * np.exp(o["lr"]), b * np.exp(o_nn["lr"])
    d["q10"], d["q90"], d["width"] = b * np.exp(oc["lo_lr"]), b * np.exp(oc["hi_lr"]), oc["width"]
    return d, ok, spec, spec_nn, Q, Q_nn, oc["width"]


def _select_agg(a, out, df_items, folds_items, classes, scenes, gts):
    res = {}
    # scene level: gate = >= 2 kept items; target = all scored GT volume
    sc = scenes[(scenes["n_items"] >= 2) & scenes["gt_total_ml"].notna()].reset_index(drop=True)
    sc["target_ml"] = sc["gt_total_ml"]
    oof_items = df_items.groupby("scene")["v_learned"].sum()
    d, ok, spec, spec_nn, Q, Q_nn, w = _agg_models(sc, "v_sum", "gt_total_ml", None, GRID_AGG, "scene", out, False)
    d["v_item_sum"] = d["scene"].map(oof_items)
    rep = E.block({"v_pipe": d["v_sum"][ok], "v_shift": d["v_shift"][ok], "v_item_sum(oof items)": d["v_item_sum"][ok], "v_scene_model": d["v_model"][ok], "v_scene_noname": d["v_noname"][ok]},
                  d["gt_total_ml"][ok], d["scene"][ok], "v_pipe", 2000)
    rep.to_csv(out / "oof_scene.csv", index=False)
    res["spec_scene"], res["cqr_Q_scene"], res["width_thr_scene"] = asdict(spec), Q, width_thresholds(w)
    res["coverage_oof_scene"] = E.coverage(d["q10"][ok], d["q90"][ok], d["gt_total_ml"][ok])
    d.to_pickle(out / "oof_scene_table.pkl")
    log("scene model", spec.tag(), rep[["estimator", "n", "med_ape"]].round(3).to_dict("records"))
    # class level
    cl = classes[(classes["sc_n_items"] >= 2) & classes["gt_ml"].notna()].reset_index(drop=True)
    cl["target_ml"] = cl["gt_ml"]
    oof_cls = df_items.groupby(["scene", "name"])["v_learned"].sum()
    d2, ok2, spec2, spec2_nn, Q2, Q2_nn, w2 = _agg_models(cl, "v_sum", "gt_ml", None, GRID_AGG, "class", out, False)
    d2["v_item_sum"] = [oof_cls.get((s, n), np.nan) for s, n in zip(d2["scene"], d2["name"])]
    rep2 = E.block({"v_pipe": d2["v_sum"][ok2], "v_shift": d2["v_shift"][ok2], "v_item_sum(oof items)": d2["v_item_sum"][ok2], "v_class_model": d2["v_model"][ok2], "v_class_noname": d2["v_noname"][ok2]},
                   d2["gt_ml"][ok2], d2["scene"][ok2], "v_pipe", 2000)
    rep2.to_csv(out / "oof_class.csv", index=False)
    res["spec_class"], res["cqr_Q_class"], res["width_thr_class"] = asdict(spec2), Q2, width_thresholds(w2)
    res["coverage_oof_class"] = E.coverage(d2["q10"][ok2], d2["q90"][ok2], d2["gt_ml"][ok2])
    d2.to_pickle(out / "oof_class_table.pkl")
    res["spec_scene_noname"], res["spec_class_noname"] = asdict(spec_nn), asdict(spec2_nn)
    res["cqr_Q_scene_noname"], res["cqr_Q_class_noname"] = Q_nn, Q2_nn
    log("class model", spec2.tag(), rep2[["estimator", "n", "med_ape"]].round(3).to_dict("records"))
    return res


# ------------------------------------------------------------------ freeze
def cmd_freeze(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert not (out / "frozen.ok").exists(), "already frozen: use a new directory"
    info = {"created": datetime.datetime.now().isoformat(timespec="seconds"), "protocol": PROTO, "synth_learn_code_sha256": code_sha(), "git_commit_of_snapshot": a.commit, "models": {}}
    prim_cov = {}
    for cond in a.conds.split(","):
        if not (Path(a.sel) / f"sel_{cond}" / "selection.json").exists():
            log("no selection for", cond, "- skipped")
            continue
        sel = json.loads((Path(a.sel) / f"sel_{cond}" / "selection.json").read_text())
        items, scenes, classes, gts = load_group(a.tables, cond, "train")
        prim_cov[cond] = len(scenes) / max(a.n_train_lists, 1)
        df, has_y, y = prep_items(items)
        cols, cols_nn = item_cols(df, True), item_cols(df, False)
        folds = D.scene_folds(df, 5, 0, "strict")
        models, wthr = {}, {}
        for key, spec, cs, Qk in (("item", M.Spec(**sel["spec_item"]), cols, "cqr_Q"), ("item_noname", M.Spec(**sel["spec_item_noname"]), cols_nn, "cqr_Q_noname")):
            tr = np.flatnonzero(has_y)
            b = M.with_cqr(M.fit(spec, df.iloc[tr], cs, y[tr]), sel[Qk])
            models[key] = b
            o = oof_est(df, has_y, y, folds, spec, cs)
            _, oc = M.calibrated(o, y)
            wthr[key] = width_thresholds(oc["width"])
        # scene and class levels
        sc = scenes[(scenes["n_items"] >= 2) & scenes["gt_total_ml"].notna() & (scenes["gt_total_ml"] > 1)].reset_index(drop=True)
        sc["target_ml"] = sc["gt_total_ml"]
        cl = classes[(classes["sc_n_items"] >= 2) & classes["gt_ml"].notna() & (classes["gt_ml"] > 1)].reset_index(drop=True)
        cl["target_ml"] = cl["gt_ml"]
        for lvl, d_, spk, nnk, Qk, Qnk in (("scene", sc, "spec_scene", "spec_scene_noname", "cqr_Q_scene", "cqr_Q_scene_noname"), ("class", cl, "spec_class", "spec_class_noname", "cqr_Q_class", "cqr_Q_class_noname")):
            ok = np.ones(len(d_), bool)
            yy = M.target_of(d_, "target_ml", "v_sum")
            cs = agg_cols(d_, lvl)
            fo = D.group_folds(d_["scene"], 5, 0)
            for key, spec, cc, Qv in ((lvl, M.Spec(**sel[spk]), cs, sel[Qk]), (f"{lvl}_noname", M.Spec(**sel[nnk]), drop_name(cs), sel[Qnk])):
                models[key] = M.with_cqr(M.fit(spec, d_, cc, yy, "v_sum"), Qv)
                o = oof_est(d_, ok, yy, fo, spec, cc, "v_sum")
                wthr[key] = width_thresholds(M.calibrated(o, yy)[1]["width"])
        versions = sorted({str(v) for v in scenes["pipeline_version"].dropna().unique()})
        meta = {"cond": cond, "created": info["created"], "git_commit_of_snapshot": a.commit, "pipeline_versions_of_training_results": versions, "pipeline_version": versions[0] if len(versions) == 1 else None,
                "gate_min_items": 2, "width_thr": wthr, "flag_keep_default": A.KEEP_DEFAULT, "protocol": PROTO, "n_train_rows": int(has_y.sum()), "n_train_scenes": int(df["scene"].nunique()),
                "synth_learn_code_sha256": code_sha(), "train_sets": TRAIN_SETS, "name_info": "item name / kind as given to run_meal (oracle prompts in the benchmark); *_noname models drop every name-derived column"}
        path = out / f"model_{cond}.pkl"
        sha = M.save_ckpt(path, models, meta)
        info["models"][cond] = {"path": str(path), "sha256": sha, "meta": meta}
        log("frozen", cond, sha, "train rows", int(has_y.sum()), "versions", [v[:12] for v in versions])
    info["train_scene_coverage"] = prim_cov
    info["primary"] = "sam" if prim_cov.get("sam", 0.0) >= SAM_PRIMARY_MIN_COVERAGE else next(iter(info["models"]))
    log("primary training condition:", info["primary"], prim_cov)
    (out / "FROZEN.json").write_text(json.dumps(info, indent=1, default=float))
    (out / "frozen.ok").write_text(hashlib.sha256((out / "FROZEN.json").read_bytes()).hexdigest() + "\n")


# ------------------------------------------------------------------ score (held-out sets, one look each)
def claim_look(frozen: Path, name: str, out: Path, force: bool) -> bool:
    if not (frozen / "frozen.ok").exists():
        raise SystemExit("no frozen.ok: freeze before scoring held-out sets")
    info = json.loads((frozen / "FROZEN.json").read_text())
    (out / "looks").mkdir(parents=True, exist_ok=True)
    mark = out / "looks" / f"{name}.done"
    n_prev = len(mark.read_text().splitlines()) if mark.exists() else 0
    entry = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "set": name, "look_number": n_prev + 1, "force": bool(force), "model_sha256": {k: v["sha256"] for k, v in info["models"].items()}}
    with open(out / "looks.log", "a") as f:
        f.write(json.dumps({**entry, **({"refused": True} if n_prev and not force else {})}) + "\n")
    if n_prev and not force:
        log(f"REFUSED {name}: already scored {n_prev} time(s)")
        return False
    with open(mark, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return True


def evaluate(items_o, classes_o, scenes_o, gts, tag: str, out: Path, B: int = 10000, with_noname=True):
    """Every table for one held-out (or OOF) set from the output of rm_apply.predict_tables.  Writes CSVs under `out`."""
    out.mkdir(parents=True, exist_ok=True)
    ests = ["v_pipe", "v_learned"] + (["v_noname"] if with_noname and "v_noname" in items_o else [])
    sc = items_o[(items_o["n_gt"] >= 1) & (items_o["target_ml"] > 1.0)].reset_index(drop=True)
    for src in ("v_pipe", "v_learned"):      # diagnostic: scale every scene's items so that their sum equals the GT total of the items that have a target (isolates the item-split error)
        g = sc.groupby("scene")
        sc[f"{src}_resc"] = sc[src] * g["target_ml"].transform("sum") / g[src].transform("sum").clip(lower=1e-6)
    rep = E.item_report(sc, gts, ests + ["v_pipe_resc", "v_learned_resc"], B=B, B_sub=min(B, 3000))
    rep.to_csv(out / "items.csv", index=False)
    info = {"tag": tag, "n_scenes": int(items_o["scene"].nunique()), "n_kept_items": len(items_o), "n_scored_items": len(sc), "n_orphan_items": int(items_o["orphan"].sum()),
            "n_merged_items": int((items_o["n_gt"] >= 2).sum()), "n_gt_scored": len(gts), "unmatched_gt": gts["status"].value_counts().to_dict() if len(gts) else {}}
    # signed bias, p90 etc are in items.csv; coverage and selective prediction
    m = sc["v_learned_applied"].to_numpy(bool)
    cov = {"calibrated_q10_q90": E.coverage(sc["v_learned_q10"][m], sc["v_learned_q90"][m], sc["target_ml"][m]), "flagged_fraction_applied": float(sc["v_learned_flag"][m].mean()) if m.any() else None}
    sub = {}
    for k in sorted(sc["kind"].unique()):
        mk = m & (sc["kind"] == k).to_numpy()
        if mk.sum() >= 8:
            sub[f"kind={k}"] = E.coverage(sc["v_learned_q10"][mk], sc["v_learned_q90"][mk], sc["target_ml"][mk])
    cov["subsets"] = sub
    info["coverage_item"] = cov
    ap = sc[m]
    if len(ap) >= 10:
        sel = [E.risk_coverage(ap["v_learned_width"], ap["v_learned"], ap["v_pipe"], ap["target_ml"]).assign(rule="calibrated interval width"),
               E.risk_coverage(np.abs(np.log(ap["v_learned"] / ap["target_ml"])), ap["v_learned"], ap["v_pipe"], ap["target_ml"]).assign(rule="oracle (true error)"),
               E.risk_coverage(np.random.default_rng(0).random(len(ap)), ap["v_learned"], ap["v_pipe"], ap["target_ml"]).assign(rule="random")]
        pd.concat(sel).to_csv(out / "selective.csv", index=False)
        thr = items_o.attrs.get("thr80")
        if thr is not None:
            kept = ap["v_learned_width"] <= thr
            info["frozen_flag_rule"] = {"threshold_log_width": thr, "kept_fraction": float(kept.mean()),
                                        **{f"kept_{k}": v for k, v in MT.summarize(ap["v_learned"][kept], ap["target_ml"][kept]).items()},
                                        "uncorrected_on_kept_med_ape": float(np.median(np.abs(ap["v_pipe"][kept] / ap["target_ml"][kept] - 1)))}
    # per class on the dish (matched classes: the class exists in the pipeline; all: absent classes count as estimate 0 = 100 % error)
    cl = classes_o[classes_o["gt_ml"].notna() & (classes_o["gt_ml"] > 1.0)].reset_index(drop=True)
    cest = ["v_sum", "v_item_sum"] + [c for c in ("v_class_model", "v_class_noname") if c in cl]
    cl["target_ml"] = cl["gt_ml"]
    parts = [E.block({c: cl[c] for c in cest}, cl["gt_ml"], cl["scene"], "v_sum", B).assign(convention="classes present in the pipeline")]
    gcl = gts.groupby(["scene", "name"])["gt_ml"].sum().reset_index()
    miss = gcl.merge(cl[["scene", "name"]], on=["scene", "name"], how="left", indicator=True)
    miss = miss[(miss["_merge"] == "left_only") & (miss["gt_ml"] > 1.0)]
    allc = pd.concat([cl[["scene", "gt_ml", *cest]], pd.DataFrame({"scene": miss["scene"], "gt_ml": miss["gt_ml"], **{c: 0.0 for c in cest}})], ignore_index=True)
    parts.append(E.block({c: allc[c] for c in cest}, allc["gt_ml"], allc["scene"], "v_sum", B).assign(convention="all GT classes (missing = 100 % error)"))
    cc = pd.concat(parts)
    cc.to_csv(out / "classes.csv", index=False)
    info["n_classes_present"], info["n_classes_missing"] = len(cl), len(miss)
    if "v_class_model_q10" in cl:
        mm = cl["v_class_model_applied"].to_numpy(bool)
        info["coverage_class"] = E.coverage(cl["v_class_model_q10"][mm], cl["v_class_model_q90"][mm], cl["gt_ml"][mm])
    # dish total
    sc2 = scenes_o[scenes_o["gt_total_ml"].notna() & (scenes_o["gt_total_ml"] > 1.0)].reset_index(drop=True)
    sest = ["v_sum", "v_item_sum"] + [c for c in ("v_scene_model", "v_scene_noname") if c in sc2]
    st = E.block({c: sc2[c] for c in sest}, sc2["gt_total_ml"], sc2["scene"], "v_sum", B)
    st.to_csv(out / "scene_total.csv", index=False)
    if "v_scene_model_q10" in sc2:
        mm = sc2["v_scene_model_applied"].to_numpy(bool)
        info["coverage_scene"] = E.coverage(sc2["v_scene_model_q10"][mm], sc2["v_scene_model_q90"][mm], sc2["gt_total_ml"][mm])
    sc.drop(columns=[c for c in sc.columns if c.startswith(("hf_", "sl_", "pt_", "s_"))]).to_csv(out / "preds_items.csv", index=False)
    (out / "summary.json").write_text(json.dumps(info, indent=1, default=float))
    return rep, cc, st, info


def cmd_score(a):
    frozen, out = Path(a.frozen), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    finfo = json.loads((frozen / "FROZEN.json").read_text())
    prim = a.primary or finfo.get("primary") or next(iter(finfo["models"]))
    for name in a.sets.split(","):
        if not claim_look(frozen, name, out, a.force):
            continue
        groups = SCORE_SETS[name]
        # every (model condition x run_meal condition) pair is part of this ONE look
        for mcond, minfo in finfo["models"].items():
            models, meta = M.load_ckpt(minfo["path"])
            for rcond in a.conds.split(","):
                parts = []
                for g in groups:
                    p = Path(a.tables) / rcond / f"{g}_items.pkl"
                    if p.exists():
                        parts.append(tuple(pd.read_pickle(Path(a.tables) / rcond / f"{g}_{n}.pkl") for n in ("items", "scenes", "classes", "gts")))
                if not parts:
                    continue
                items = pd.concat([p[0] for p in parts], ignore_index=True)
                gts = pd.concat([p[3] for p in parts], ignore_index=True)
                scenes_gt = pd.concat([p[1] for p in parts], ignore_index=True)
                ver = {str(v) for v in scenes_gt["pipeline_version"].dropna().unique()}
                if meta.get("pipeline_version") and ver != {meta["pipeline_version"]}:
                    log("WARNING pipeline version of the held-out results differs from the training results", [v[:10] for v in ver])
                io, co, so, = A.predict_tables(models, meta, items)
                so = so.merge(scenes_gt[["scene", "gt_total_ml", "set", "container", "n_gt_scored"]], on="scene", how="right")
                for c in ("v_sum", "v_item_sum", "v_scene_model", "v_scene_noname"):
                    if c not in so:
                        so[c] = np.nan
                missing_scene = so["v_sum"].isna()          # scenes without any kept item: estimate 0 (a total miss)
                so.loc[missing_scene, ["v_sum", "v_item_sum"]] = 0.0
                co = co.merge(pd.concat([p[2][["scene", "name", "gt_ml"]] for p in parts]).drop_duplicates(["scene", "name"]), on=["scene", "name"], how="left", suffixes=("", "_g"))
                if "gt_ml_g" in co:
                    co["gt_ml"] = co["gt_ml"].fillna(co["gt_ml_g"])
                io.attrs["thr80"] = (meta["width_thr"].get("item") or {}).get(A.KEEP_DEFAULT)
                tag = f"model={mcond}|runmeal={rcond}"
                sub = out / name / f"model_{mcond}__runmeal_{rcond}"
                rep, cc, st, info = evaluate(io, co, so, gts, f"{name} {tag}", sub, B=a.boot)
                info["primary"] = (mcond == prim and rcond == prim)
                log(name, tag, rep[(rep.subset == "all")][["convention", "estimator", "n", "med_ape", "med_lo", "med_hi"]].round(3).to_string(index=False))
                if parts and len(parts) > 1:      # per pool breakdown inside the same look
                    for g, pp in zip(groups, parts):
                        mk = io["set"] == g
                        if mk.any():
                            evaluate(io[mk].reset_index(drop=True), co[co["scene"].isin(io[mk]["scene"])].reset_index(drop=True), so[so["set"] == g].reset_index(drop=True), pp[3], f"{name}/{g} {tag}", sub / g, B=min(a.boot, 3000))


def cmd_transfer(a):
    """Train on GT-mask run_meal rows / SAM-mask rows / both, test on the held-out (strict) folds of either condition: how much of the correction transfers between mask sources."""
    sel = json.loads((Path(a.sel) / "sel_sam" / "selection.json").read_text()) if (Path(a.sel) / "sel_sam" / "selection.json").exists() else json.loads((Path(a.sel) / "sel_gt" / "selection.json").read_text())
    spec = M.Spec(**sel["spec_item"])
    dfs, hy, ys = {}, {}, {}
    for c in ("sam", "gt"):
        dfs[c], hy[c], ys[c] = prep_items(load_group(a.tables, c, "train")[0])
    ref = "sam" if len(dfs["sam"]) else "gt"
    folds = D.scene_folds(dfs[ref], 5, 0, "strict")
    cols = sorted(set(item_cols(dfs["sam"])) & set(item_cols(dfs["gt"])))
    rows = []
    for tc in ("sam", "gt", "both"):
        pred = {c: np.full(len(dfs[c]), np.nan) for c in dfs}
        for tr, te in folds:
            trs, tes = set(dfs[ref]["scene"].to_numpy()[tr]), set(dfs[ref]["scene"].to_numpy()[te])
            parts, ys_ = [], []
            for c in (("sam", "gt") if tc == "both" else (tc,)):
                m = hy[c] & dfs[c]["scene"].isin(trs).to_numpy()
                parts.append(dfs[c][m])
                ys_.append(ys[c][m])
            b = M.fit(spec, pd.concat(parts, ignore_index=True), cols, np.concatenate(ys_))
            for c in dfs:
                mt = dfs[c]["scene"].isin(tes).to_numpy()
                if mt.any():
                    pred[c][mt] = b.point.predict(M.design(dfs[c][mt], b.cols))
        for c in dfs:
            m = hy[c] & np.isfinite(pred[c])
            unc = np.median(np.abs(dfs[c]["v_pipe"][m] / dfs[c]["target_ml"][m] - 1))
            lrn, mean, n = med_ape(dfs[c], hy[c], pred[c])
            rows.append({"train_on": tc, "test_on_run_meal_masks": c, "n": n, "uncorrected_med_ape": float(unc), "learned_med_ape": lrn, "learned_mean_ape": mean})
            log(rows[-1])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "transfer.csv", index=False)


def cmd_retrain(a):
    ns = argparse.Namespace(runs=a.runs, out=str(Path(a.out) / "tables"), conds=a.conds, pipeline_version=a.pipeline_version)
    cmd_table(ns)
    for c in a.conds.split(","):
        cmd_select(argparse.Namespace(tables=str(Path(a.out) / "tables"), cond=c, out=str(Path(a.out) / "sel" / f"sel_{c}")))
    cmd_freeze(argparse.Namespace(tables=str(Path(a.out) / "tables"), sel=str(Path(a.out) / "sel"), out=str(Path(a.out) / "frozen"), commit=a.commit, conds=a.conds, n_train_lists=a.n_train_lists))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("table")
    t.add_argument("--runs", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--conds", default="sam,gt")
    t.add_argument("--pipeline-version", default=None)
    s = sp.add_parser("select")
    s.add_argument("--tables", required=True)
    s.add_argument("--cond", required=True)
    s.add_argument("--out", required=True)
    f = sp.add_parser("freeze")
    f.add_argument("--tables", required=True)
    f.add_argument("--sel", required=True, help="dir holding sel_<cond>/selection.json")
    f.add_argument("--out", required=True)
    f.add_argument("--commit", default="unknown")
    f.add_argument("--conds", default="sam,gt")
    f.add_argument("--n-train-lists", type=int, default=820, help="scenes in the training list (SAM coverage rule)")
    c = sp.add_parser("score")
    c.add_argument("--frozen", required=True)
    c.add_argument("--tables", required=True)
    c.add_argument("--sets", default="fresh,v4test,v4novel")
    c.add_argument("--conds", default="sam,gt", help="run_meal conditions to score (each frozen model on each)")
    c.add_argument("--primary", default=None)
    c.add_argument("--out", required=True)
    c.add_argument("--force", action="store_true")
    c.add_argument("--boot", type=int, default=10000)
    tr = sp.add_parser("transfer")
    tr.add_argument("--tables", required=True)
    tr.add_argument("--sel", required=True)
    tr.add_argument("--out", required=True)
    r = sp.add_parser("retrain")
    r.add_argument("--runs", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--commit", default="unknown")
    r.add_argument("--conds", default="sam,gt")
    r.add_argument("--n-train-lists", type=int, default=820)
    r.add_argument("--pipeline-version", default=None, help="stamp the training runs with this foodscan fingerprint (see cmd_table)")
    a = ap.parse_args(argv)
    {"table": cmd_table, "select": cmd_select, "freeze": cmd_freeze, "score": cmd_score, "retrain": cmd_retrain, "transfer": cmd_transfer}[a.cmd](a)


if __name__ == "__main__":
    main()
