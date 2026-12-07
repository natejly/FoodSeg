"""s3dfit_freeze_verify: an independent recomputation, from `rows_A.csv.gz` alone, of the quantities on which the decisions of docs/S3D_FIT_METHODS.md sections 4 to 6 are made, compared with the committed tables
of `eval.s3dfit_synth_tables` (track MAIN/s3dfit, stage 1d).

    PYTHONPATH=pipeline python3 -m tools.s3dfit_freeze_verify [--rows results/s3dfit/synth/rows_A.csv.gz] [--tables results/s3dfit/synth/tables_A]
                                                              [--provenance results/s3dfit/synth/parts_provenance.tsv] [--out results/s3dfit/checks]

The code shares nothing with the tables module except pandas' CSV reader: the size class of a scene is read back from its true volume (3.1: V = 15 (400/15)^((rank + 0.5)/20)), the cells of the tilt and the
other-input groups are written out from the design text of 3.1, and the pooled paired medians (3.7 items 1, 3 and 4), the do-no-harm grid search (3.7 item 5), the S_sil threshold and the fallback table (3.7 item 6)
are recomputed with plain loops.  The bootstrap intervals are not recomputed (only the point values that the rules use).  It writes into `--out`:
  freeze_verify.json            every recomputed value, the value in the table, the absolute difference; `ok` is true iff every difference is at most 1e-9 and every decision reads the same;
  rows_A_counts.csv             rows and failed fits per fit, per family, and the totals (the integer claims of the document);
  cost_by_source.csv            `time_s` per fit and `task_s` per scene by the source of the part (cluster / local, from `parts_provenance.tsv`; the first wave's local parts ran at a load of 50 to 95 on 24 threads
                                and are not comparable: the cost statements use the cluster rows);
  b_failure_rates_flat.csv      `b_failure_rates.csv` in long form (cell, fit, gt5, gt10, tx5; the original has duplicate column names, which the number check cannot read), compared with gt5 and gt10 recomputed here;
  provenance_A_counts.csv       the number of block-A scenes whose part in parts/ came from the cluster and from this machine (`parts_provenance.tsv`; the integer claims of the document);
  dnh_fallback_final_rule.csv   the fallback table of 3.7 item 6 for the rule WITH the S_sil condition (a read-out: the table of the module uses the two conditions of `dnh_rule_best`, as pre-declared).
Exit code 0 iff `ok`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

DTYPES = {"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}
TILT_CELLS = ["A80/1.0/2", "A80/3.0/4", "A150/1.0/2", "B/1.0/2"]      # 3.1: the four tilt cells (A80 1 mm band 2, A80 3 mm band 4, A150 1 mm band 2, B 1 mm band 2)
OTHER_CELLS = ["A80/1.0/2", "A80/3.0/4"]                              # 3.1: the two cells of the other inputs
TOL = 1e-9
DNH_FITS = ["R1", "R2", "R3f", "R2s"]
T_RES = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0)                           # 3.7 item 5
T_OUT = (0.05, 0.08, 0.10, 0.15, 0.20, 0.30)
T_SIL = (0.70, 0.75, 0.80, 0.85, 0.90, 0.95)


def load(path) -> pd.DataFrame:
    """The rows of one file or of several files (a list; concatenated in the order given: stage 1f, section 8, for A and B together)."""
    paths = [path] if isinstance(path, (str, Path)) else list(path)
    d = pd.concat([pd.read_csv(p, dtype=DTYPES) for p in paths], ignore_index=True)
    rank = 20.0 * np.log(d.volume_ml / 15.0) / np.log(400.0 / 15.0) - 0.5
    d["rank"] = np.rint(rank).astype(int)
    d["rank_resid"] = (rank - d["rank"]).abs()
    d["scene"] = d.family + "_" + d.seed.astype(int).astype(str)
    d["half"] = np.where(d["rank"] % 4 <= 1, "cal", "test")        # 3.6 item 5: cal = volume rank 0, 1 mod 4, test = rank 2, 3 mod 4 (block A, even ranks only: 0, 4, 8, 12, 16 / 2, 6, 10, 14, 18; block B: 1, 5, 9, 13, 17 / 3, 7, 11, 15, 19)
    for k in ("mesh", "close", "tight", "sil"):
        d[f"e_{k}"] = (d[f"v_{k}_ml"] / d["v_true_ml"] - 1.0) * 100.0
    d["e_ext"] = (d["v_ext_ml"] / d["v_true_ml"] - 1.0) * 100.0
    d["e_f"] = (d["v_f_ml"] / d["v_true_ml"] - 1.0) * 100.0
    d["cell"] = d.cam + np.where(d.cam == "A", d.gap.astype(int).astype(str), "") + "/" + d.noise_mm.map(lambda x: f"{x:.1f}") + "/" + d.band_px.astype(int).astype(str)
    d["ok"] = d.failed.fillna(0) == 0
    return d


class Log:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, name: str, mine, theirs, kind: str = "number") -> None:
        if kind == "number":
            diff = float(abs(float(mine) - float(theirs))) if (np.isfinite(mine) and np.isfinite(theirs)) else (0.0 if (not np.isfinite(mine) and not np.isfinite(theirs)) else float("inf"))
            ok = diff <= TOL
        else:
            diff, ok = None, bool(mine == theirs)
        self.items.append({"name": name, "mine": mine if kind != "number" else float(mine), "table": theirs if kind != "number" else float(theirs), "abs_diff": diff, "ok": ok})


def pooled(d: pd.DataFrame, a: str, b: str, cells: list[str], starts: list[str], poses: list[float], by: str) -> dict:
    """Per scene the median over the pooled cells of |e_mesh|(a) - |e_mesh|(b) in the same cell, start and pose (input = true, failed fits left out), then the median over the scenes, per level of `by`."""
    dd = d[d.ok & (d.input == "true") & d.cell.isin(cells) & d.start_kind.isin(starts) & d.pose_px.isin(poses)].copy()
    dd["abs_e"] = dd.e_mesh.abs()
    key = ["scene", "cell", "start_kind", "pose_px"]
    x = dd[dd.fit == a][key + ["abs_e"]].rename(columns={"abs_e": "xa"})
    y = dd[dd.fit == b][key + ["abs_e"]].rename(columns={"abs_e": "xb"})
    j = x.merge(y, on=key, how="inner").dropna()
    j["diff"] = j.xa - j.xb
    out = {}
    for lvl, g in j.groupby(by):
        per_scene = g.groupby("scene")["diff"].median()
        out[lvl] = {"median_diff": float(per_scene.median()), "n_scenes": int(per_scene.size), "n_cells": int(g.cell.nunique())}
    return out


def table_row(t: pd.DataFrame, pair: str, col: str, lvl) -> pd.Series:
    r = t[(t["pair"] == pair) & np.isclose(t[col].astype(float), float(lvl)) if col == "pose_px" else (t["pair"] == pair) & (t[col] == lvl)]
    assert len(r) == 1, (pair, col, lvl, len(r))
    return r.iloc[0]


def verify_paired(d: pd.DataFrame, tdir: Path, log: Log) -> None:
    pose_pairs = [("R3f", "R1"), ("R1s", "R1"), ("R2s", "R2"), ("R2", "R1"), ("R3f", "R1s")]
    tilt_pairs = [("R3", "R1"), ("R3f", "R1"), ("R2", "R1"), ("R2s", "R2"), ("R2s", "R3f")]
    specs = [("paired_pose_mesh", pose_pairs, TILT_CELLS, ["t5"], [0.0, 1.0, 3.0], "pose_px"),
             ("paired_tilt_mesh", tilt_pairs, TILT_CELLS, ["t0", "t5", "t15", "r30"], [0.0], "start_kind"),
             ("paired_e0start_mesh", tilt_pairs, OTHER_CELLS, ["e0", "t5"], [0.0], "start_kind")]
    for name, pairs, cells, starts, poses, by in specs:
        t = pd.read_csv(tdir / f"{name}.csv")
        mine_all = {}
        for a, b in pairs:
            res = pooled(d, a, b, cells, starts, poses, by)
            for lvl, v in res.items():
                row = table_row(t, f"{a} - {b}", by, lvl)
                tag = f"{name}[{a} - {b}, {by}={lvl}]"
                log.add(tag + ".median_diff", v["median_diff"], row["median_diff"])
                log.add(tag + ".n_scenes", v["n_scenes"], row["n_scenes"])
                log.add(tag + ".n_cells", v["n_cells"], row["n_cells"])
                mine_all[(a, b, lvl)] = v["median_diff"]
        log.add(f"{name}.n_rows", sum(1 for _ in mine_all), len(t))


def rates(y: pd.DataFrame, fire: np.ndarray) -> tuple[float, float]:
    bad, good = y.bad.values, y.good.values
    return float(fire[bad].mean()), float(fire[good].mean())


def verify_dnh(d: pd.DataFrame, tdir: Path, log: Log, out: Path) -> dict:
    x = d[d.ok & (d.pose_px == 0) & d.fit.isin(DNH_FITS) & np.isfinite(d.res_med_mm) & np.isfinite(d.frac_out_vol)].copy()
    x["bad"] = x.e_mesh.abs() >= 10.0
    x["good"] = x.e_mesh.abs() < 5.0
    cal, test = x[x.half == "cal"], x[x.half == "test"]
    # 3.7 item 5: the best pair of the grid (the first of the loop order on a tie)
    best, grid = None, []
    for tr in T_RES:
        for to in T_OUT:
            tp, fp = rates(cal, ((cal.res_med_mm > tr) | (cal.frac_out_vol > to)).values)
            grid.append((tr, to, tp - fp))
            if best is None or tp - fp > best[2]:
                best = (tr, to, tp - fp)
    tr_b, to_b, yj = best
    ties = [g for g in grid if abs(g[2] - yj) <= 1e-12]
    rb = pd.read_csv(tdir / "dnh_rule_best.csv").iloc[0]
    log.add("dnh_rule_best.max_res_mm", tr_b, rb["max_res_mm"])
    log.add("dnh_rule_best.max_out", to_b, rb["max_out"])
    log.add("dnh_rule_best.youden_cal", yj, rb["youden_cal"])
    log.add("dnh_rule_best.n_grid_ties_at_the_maximum", len(ties), 1)
    fire2 = lambda y: ((y.res_med_mm > tr_b) | (y.frac_out_vol > to_b)).values          # noqa: E731
    tp, fp = rates(cal, fire2(cal))
    log.add("dnh_rule_best.tpr_cal", tp, rb["tpr_cal"])
    log.add("dnh_rule_best.fpr_cal", fp, rb["fpr_cal"])
    tpt, fpt = rates(test, fire2(test))
    log.add("dnh_rule_best.tpr_test", tpt, rb["tpr_test"])
    log.add("dnh_rule_best.fpr_test", fpt, rb["fpr_test"])
    log.add("dnh_rule_best.n_bad_test", int(test.bad.sum()), rb["n_bad_test"])
    log.add("dnh_rule_best.n_good_test", int(test.good.sum()), rb["n_good_test"])
    # the firing tables of the pair and the AUC of the single scores (cal -> test)
    tt = test[test.input == "true"]
    fc = (tt.assign(f=fire2(tt) * 100.0).groupby(["cell", "fit"])["f"].mean().unstack("fit"))
    table_cmp(log, "dnh_fire_cell", fc, tdir, ["cell"])
    fi = test.assign(f=fire2(test) * 100.0).groupby(["input", "fit"])["f"].mean().unstack("fit")
    table_cmp(log, "dnh_fire_input", fi, tdir, ["input"])
    sc = pd.read_csv(tdir / "dnh_single_scores.csv")
    sc = sc[sc.split == "cal->test"]
    for _, row in sc.iterrows():
        if row["fit"] not in DNH_FITS:
            continue
        y = test[test.fit == row["fit"]]
        sgn = -1.0 if row["score"] == "s_sil" else 1.0
        pos = (sgn * y[y.bad][row["score"]]).dropna().values
        neg = (sgn * y[y.good][row["score"]]).dropna().values
        log.add(f"dnh_single_scores[{row['fit']}, {row['score']}].auc_test", auc(pos, neg), row["auc_test"])
        log.add(f"dnh_single_scores[{row['fit']}, {row['score']}].n_bad", len(pos), row["n_bad"])
    # 3.7 item 5, S_sil: the best T_S on the cal half (the first on a tie); is the gain of TPR - FPR on the test half at least 0.05?
    fire3 = lambda y, ts: fire2(y) | (y.s_sil < ts).values                                # noqa: E731
    sil_cal = [(ts, rates(cal, fire3(cal, ts))) for ts in T_SIL]
    ts_b = max(sil_cal, key=lambda r: r[1][0] - r[1][1])[0]
    tp3, fp3 = rates(test, fire3(test, ts_b))
    gain = (tp3 - fp3) - (tpt - fpt)
    rs = pd.read_csv(tdir / "dnh_rule_sil.csv")
    row3 = rs[rs["rule"].str.startswith("plus")].iloc[0]
    log.add("dnh_rule_sil.t_sil", ts_b, row3["t_sil"])
    log.add("dnh_rule_sil.youden_test_two", tpt - fpt, rs.iloc[0]["youden_test"])
    log.add("dnh_rule_sil.youden_test_three", tp3 - fp3, row3["youden_test"])
    log.add("dnh_rule_sil.delta_youden_test", gain, row3["delta_youden_test"])
    log.add("decision.s_sil_enters_the_rule (gain >= 0.05)", bool(gain >= 0.05), bool(row3["delta_youden_test"] >= 0.05), kind="flag")
    # 3.7 item 6: the fallback table on the test rows that the rule flags and that E0i also has; the module's table uses the two conditions, the read-out uses the three
    e0i = d[d.ok & (d.fit == "E0i") & (d.pose_px == 0)]
    key = ["scene", "cell", "input", "start_kind"]
    fb = pd.read_csv(tdir / "dnh_fallback.csv").set_index("fit")
    rows_final = []
    for rule, fire in (("two conditions", fire2), ("three conditions", lambda y: fire3(y, ts_b))):
        for fit in DNH_FITS:
            y = test[test.fit == fit]
            y = y[fire(y)]
            j = y[key + ["e_mesh", "e_close"]].merge(e0i[key + ["e_mesh", "e_close"]], on=key, how="inner", suffixes=("", "_e0i"))
            r = {"rule": rule, "fit": fit, "n_flagged_with_e0i": int(len(j)), "fit_abs_mesh": float(j.e_mesh.abs().median()), "e0i_abs_mesh": float(j.e_mesh_e0i.abs().median()),
                 "e0i_better_mesh_pct": float(100.0 * (j.e_mesh_e0i.abs() < j.e_mesh.abs()).mean()), "fit_abs_close": float(j.e_close.abs().median()), "e0i_abs_close": float(j.e_close_e0i.abs().median()),
                 "e0i_better_close_pct": float(100.0 * (j.e_close_e0i.abs() < j.e_close.abs()).mean())}
            r["e0i_named"] = bool(r["e0i_abs_mesh"] < r["fit_abs_mesh"] and r["e0i_better_mesh_pct"] >= 50.0)
            rows_final.append(r)
            if rule == "two conditions":
                for c in ("n_flagged_with_e0i", "fit_abs_mesh", "e0i_abs_mesh", "e0i_better_mesh_pct", "fit_abs_close", "e0i_abs_close", "e0i_better_close_pct"):
                    log.add(f"dnh_fallback[{fit}].{c}", r[c], fb.loc[fit, c])
                log.add(f"decision.fallback_e0i_named[{fit}]", r["e0i_named"], bool(fb.loc[fit, "e0i_abs_mesh"] < fb.loc[fit, "fit_abs_mesh"] and fb.loc[fit, "e0i_better_mesh_pct"] >= 50.0), kind="flag")
    pd.DataFrame([r for r in rows_final if r["rule"] == "three conditions"]).drop(columns="rule").to_csv(out / "dnh_fallback_final_rule.csv", index=False)
    named = [r for r in rows_final if r["e0i_named"]]
    return {"max_res_mm": tr_b, "max_out": to_b, "t_sil": ts_b, "s_sil_enters": bool(gain >= 0.05), "gain": float(gain), "fallback_e0i_named_for": [(r["rule"], r["fit"]) for r in named]}



def norm_index(idx: pd.Index) -> pd.Index:
    """Index labels as strings, numbers through float, so that 80 and 80.0 and '1.0' and 1.0 agree."""
    def one(x):
        try:
            return str(float(x))
        except (TypeError, ValueError):
            return str(x)
    if isinstance(idx, pd.MultiIndex):
        return pd.MultiIndex.from_tuples([tuple(one(x) for x in t) for t in idx], names=idx.names)
    return pd.Index([one(x) for x in idx], name=idx.name)


def table_cmp(log: Log, name: str, mine: pd.DataFrame, tdir: Path, index_cols: list[str]) -> None:
    """Every cell of the committed table `name` against the same cell computed here (the index and the column labels are matched as text)."""
    t = pd.read_csv(tdir / f"{name}.csv").set_index(index_cols)
    t.index = norm_index(t.index)
    m = mine.copy()
    m.columns = [str(c) for c in m.columns]
    m.index = norm_index(m.index)
    cols_missing = [c for c in t.columns if c not in m.columns]
    rows_extra = len(m.index.difference(t.index))
    m = m.reindex(index=t.index, columns=t.columns)
    a, b = m.to_numpy(float), t.to_numpy(float)
    nan_mismatch = int((np.isnan(a) != np.isnan(b)).sum())
    both = ~np.isnan(a) & ~np.isnan(b)
    diff = float(np.abs(a[both] - b[both]).max()) if both.any() else 0.0
    ok = diff <= TOL and nan_mismatch == 0 and not cols_missing and rows_extra == 0
    log.items.append({"name": f"{name}: {int(both.sum())} cells compared", "mine": None, "table": None, "abs_diff": diff, "ok": bool(ok),
                      "nan_mismatch": nan_mismatch, "columns_missing": cols_missing, "rows_only_here": rows_extra})


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    """P(positive score > negative score) + half the ties, by counting against the sorted negatives (not by ranks)."""
    ns = np.sort(neg)
    less = np.searchsorted(ns, pos, side="left")
    leq = np.searchsorted(ns, pos, side="right")
    return float(((less + 0.5 * (leq - less)).sum()) / (len(pos) * len(neg)))


def verify_tables(d: pd.DataFrame, tdir: Path, log: Log, out: Path) -> None:
    main = d[(d.start_kind == "t5") & (d.pose_px == 0) & (d.input == "true") & d.ok]
    # (a) the extent step
    e0 = main[main.fit.isin(["E0o", "E0"])]
    for fit in ("E0o", "E0"):
        table_cmp(log, f"a_{fit}_gap_band", e0[e0.fit == fit].groupby(["cam", "gap", "noise_mm", "band_px"])["e_ext"].median().unstack("band_px"), tdir, ["cam", "gap", "noise_mm"])
    r = main[main.fit == "E0o"].assign(r_h=lambda x: x.hP / x.hM, r_L=lambda x: x.LP / x.LM)
    table_cmp(log, "a_E0o_extent_ratios", r.groupby(["cam", "gap", "noise_mm", "band_px"])[["r_h", "r_L"]].median(), tdir, ["cam", "gap", "noise_mm", "band_px"])
    pl = main[main.fit.str.startswith("E0o")].assign(plane_mm=lambda x: x.fit.str.extract(r"\+(\d+)")[0].astype(float).fillna(0.0))
    table_cmp(log, "a_E0o_plane_offset", pl.groupby(["cam", "gap", "noise_mm", "band_px", "plane_mm"])["e_ext"].median().unstack("plane_mm"), tdir, ["cam", "gap", "noise_mm", "band_px"])
    # (b) the fits with the true shape
    fits = ["orc", "E0i", "R1", "R2", "R3", "R3f"]
    t = main[main.fit.isin(fits)]
    table_cmp(log, "b_signed_mesh", t.groupby(["cell", "fit"])["e_mesh"].median().unstack("fit"), tdir, ["cell"])
    table_cmp(log, "b_abs_mesh", t.assign(a=t.e_mesh.abs()).groupby(["cell", "fit"])["a"].median().unstack("fit"), tdir, ["cell"])
    fr = t[t.fit.isin(["E0i", "R1", "R2", "R3", "R3f"])].assign(gt5=lambda x: (x.e_mesh.abs() > 5) * 100.0, gt10=lambda x: (x.e_mesh.abs() > 10) * 100.0).groupby(["cell", "fit"])[["gt5", "gt10"]].mean()
    flat = pd.read_csv(tdir / "b_failure_rates.csv", header=[0, 1], index_col=0)
    rows = []
    for cell in flat.index:
        for fit in ("E0i", "R1", "R2", "R3", "R3f"):
            row = {"cell": cell, "fit": fit}
            for m in ("gt5", "gt10", "tx5"):
                row[m] = flat.loc[cell, (m, fit)]
            if not np.isnan(row["gt5"]):
                rows.append(row)
    flat_df = pd.DataFrame(rows)
    flat_df.to_csv(out / "b_failure_rates_flat.csv", index=False)
    mine_fr = fr.reset_index().set_index(["cell", "fit"])
    theirs_fr = flat_df.set_index(["cell", "fit"])[["gt5", "gt10"]]
    a = mine_fr.reindex(theirs_fr.index).to_numpy(float)
    b = theirs_fr.to_numpy(float)
    log.items.append({"name": f"b_failure_rates (flattened to checks/b_failure_rates_flat.csv): {int(np.isfinite(b).sum())} cells compared with gt5 and gt10 recomputed from the rows", "mine": None, "table": None,
                      "abs_diff": float(np.abs(a - b).max()), "ok": bool(np.abs(a - b).max() <= TOL and len(mine_fr) == len(theirs_fr)), "nan_mismatch": int((np.isnan(a) != np.isnan(b)).sum()), "columns_missing": [], "rows_only_here": int(len(mine_fr.index.difference(theirs_fr.index)))})
    hard = t[((t.cam == "A") & (t.gap == 80) & (t.noise_mm == 1.0) & (t.band_px == 2)) | ((t.cam == "A") & (t.gap == 150) & (t.noise_mm == 3.0) & (t.band_px == 4))]
    table_cmp(log, "b_family_mesh", hard.groupby(["cell", "family", "fit"])["e_mesh"].median().unstack("fit"), tdir, ["cell", "family"])
    ab = main[main.fit.isin(["R1", "R1.single", "R1.scales", "R1.turns"])]
    table_cmp(log, "b_ablation_mesh_abs", ab.assign(a=ab.e_mesh.abs()).groupby(["cell", "fit"])["a"].median().unstack("fit"), tdir, ["cell"])
    table_cmp(log, "b_ablation_fail_gt5", ab.assign(a=(ab.e_mesh.abs() > 5) * 100.0).groupby(["cell", "fit"])["a"].mean().unstack("fit"), tdir, ["cell"])
    tl = d[(d.input == "true") & (d.pose_px == 0) & d.ok & d.fit.isin(["E0", "R1", "R2", "R3", "R3f"]) & d.cell.isin(d[d.start_kind == "r30"].cell.unique())]
    table_cmp(log, "tilt_mesh_abs", tl.assign(a=tl.e_mesh.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit"), tdir, ["start_kind"])
    tf = tl[tl.fit != "E0"]
    table_cmp(log, "tilt_fail_gt5", tf.assign(a=(tf.e_mesh.abs() > 5) * 100.0).groupby(["start_kind", "fit"])["a"].mean().unstack("fit"), tdir, ["start_kind"])
    pe = d[(d.input == "true") & d.ok & d.fit.isin(["orc", "E0o", "R1", "R1s", "R3f", "R2", "R2s"]) & (d.start_kind == "t5") & d.cell.isin(d[d.pose_px > 0].cell.unique())]
    for k in ("mesh", "tight", "close"):
        table_cmp(log, f"pose_{k}_abs", pe.assign(a=pe[f"e_{k}"].abs()).groupby(["pose_px", "fit"])["a"].median().unstack("fit"), tdir, ["pose_px"])
    table_cmp(log, "pose_s_sil", pe.groupby(["pose_px", "fit"])["s_sil"].median().unstack("fit"), tdir, ["pose_px"])
    es = d[(d.pose_px == 0) & (d.input == "true") & d.ok & d.fit.isin(["R1", "R2", "R3", "R3f"]) & d.start_kind.isin(["t5", "e0"]) & d.cell.isin(["A80/1.0/2", "A80/3.0/4"])]
    table_cmp(log, "e0start_mesh_abs", es.assign(a=es.e_mesh.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit"), tdir, ["start_kind"])
    table_cmp(log, "e0start_scale_ratio", es[es.fit == "R1"].groupby("start_kind")["start_scale"].describe()[["mean", "25%", "50%", "75%"]], tdir, ["start_kind"])
    pm = main[main.fit.isin(["R1", "R2", "R3", "R3f", "E0o"]) & (main.start_scale >= 1 / 1.3) & (main.start_scale <= 1.3)]
    pm = pm.assign(ok2=np.where(pm.fit == "E0o", pm.e_ext.abs() < 2, pm.e_mesh.abs() < 2) * 100.0)
    table_cmp(log, "passmark_all", pm.groupby("fit")["ok2"].agg(["mean", "count"]), tdir, ["fit"])
    o = d[(d.fit == "orc") & (d.input == "true") & (d.pose_px == 0) & (d.start_kind == "t5")]
    table_cmp(log, "orc_sil_vs_tight", o.groupby("cell")[["e_mesh", "e_close", "e_tight", "e_sil", "s_sil"]].median(), tdir, ["cell"])
    table_cmp(log, "f_hull_heightmap", o.groupby(["cam", "gap"])["e_f"].describe()[["count", "25%", "50%", "75%"]], tdir, ["cam", "gap"])
    # (c) wrong proportions and wrong shape
    oi = d[(d.start_kind == "t5") & (d.pose_px == 0) & d.ok & d.cell.isin(["A80/1.0/2", "A80/3.0/4"])]
    fo = oi[oi.fit.isin(fits)]
    for k in ("mesh", "close", "tight", "sil"):
        table_cmp(log, f"c_abs_{k}", fo.assign(a=fo[f"e_{k}"].abs()).groupby(["input", "fit"])["a"].median().unstack("fit"), tdir, ["input"])
    table_cmp(log, "c_s_sil", fo.groupby(["input", "fit"])["s_sil"].median().unstack("fit"), tdir, ["input"])
    table_cmp(log, "c_kappa", oi[oi.fit.isin(["R2", "R3", "R3f"])].groupby(["input", "fit"])["kappa"].median().unstack("fit"), tdir, ["input"])


def counts(d: pd.DataFrame, out: Path) -> None:
    f = d.failed.fillna(0)
    rows = [{"scope": "total", "name": "all", "rows": len(d), "failed": int(f.sum()), "scenes": int(d.scene.nunique()), "task_rows": int((d.fit == "task").sum())}]
    for fit, g in d.groupby("fit"):
        rows.append({"scope": "fit", "name": fit, "rows": len(g), "failed": int(g.failed.fillna(0).sum()), "scenes": int(g.scene.nunique()), "task_rows": 0})
    for fam, g in d.groupby("family"):
        e = g[g.fit == "E0i"]
        rows.append({"scope": "family", "name": fam, "rows": len(g), "failed": int(e.failed.fillna(0).sum()), "scenes": int(g.scene.nunique()), "task_rows": 0})
    per = d.groupby("scene").size()
    rows.append({"scope": "scene", "name": "rows_per_scene_min", "rows": int(per.min()), "failed": 0, "scenes": int(per.size), "task_rows": 0})
    rows.append({"scope": "scene", "name": "rows_per_scene_max", "rows": int(per.max()), "failed": 0, "scenes": int(per.size), "task_rows": 0})
    pd.DataFrame(rows).to_csv(out / "rows_A_counts.csv", index=False)


def cost(d: pd.DataFrame, prov: Path, out: Path, log: Log) -> None:
    p = pd.read_csv(prov, sep="\t")
    src = p[p.block == "A"].drop_duplicates("scene", keep="last").set_index("scene").source
    d = d.copy()
    d["source"] = d.scene.map(src)
    log.add("provenance.every_block_A_scene_has_a_source", int(d.scene.nunique() == d.groupby("scene").source.first().notna().sum()), 1)
    rows = []
    for source, g in d.groupby("source"):
        for fit, h in g.groupby("fit"):
            t = h.time_s.dropna()
            if len(t):
                rows.append({"source": source, "what": "time_s per fit", "name": fit, "count": len(t), "mean": t.mean(), "p50": t.median(), "p90": t.quantile(0.9), "p99": t.quantile(0.99), "max": t.max()})
        s = g.groupby("scene").task_s.max().dropna()
        rows.append({"source": source, "what": "task_s per scene", "name": "all", "count": len(s), "mean": s.mean(), "p50": s.median(), "p90": s.quantile(0.9), "p99": s.quantile(0.99), "max": s.max()})
        for fam, h in g.groupby("family"):
            s = h.groupby("scene").task_s.max().dropna()
            rows.append({"source": source, "what": "task_s per scene", "name": fam, "count": len(s), "mean": s.mean(), "p50": s.median(), "p90": s.quantile(0.9), "p99": s.quantile(0.99), "max": s.max()})
    pd.DataFrame(rows).to_csv(out / "cost_by_source.csv", index=False)
    cs = d[d.source == "cluster"].groupby("scene").source.first()
    log.add("provenance.cluster_scenes", int(len(cs)), int((src == "cluster").sum()))
    log.add("rows.task_s_spread_within_a_scene_is_below_0.01_s (it is stamped per row; the scene's cost is its maximum)", int(d.groupby("scene").task_s.agg(lambda x: x.max() - x.min()).max() < 0.01), 1)
    pd.DataFrame([{"source": s, "scenes": int(n)} for s, n in src.value_counts().items()]).to_csv(out / "provenance_A_counts.csv", index=False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=Path, nargs="+", default=[Path("results/s3dfit/synth/rows_A.csv.gz")], help="one rows file, or several (concatenated: A and B together)")
    ap.add_argument("--tables", type=Path, default=Path("results/s3dfit/synth/tables_A"))
    ap.add_argument("--provenance", type=Path, default=Path("results/s3dfit/synth/parts_provenance.tsv"))
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/checks"))
    ap.add_argument("--block", choices=["A", "B", "AB"], default="A", help="the scenes the rows must hold (A: even volume ranks, B: odd, AB: both); only the checks on the rows' ranks depend on it")
    ap.add_argument("--tables-only", action="store_true", help="skip the counts of block A and the cost / provenance outputs (they describe the freeze's own parts, not other rows); stage 1f uses it for B, A and B, and the cluster's parts")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    d = load(a.rows)
    log = Log()
    log.add("rows.rank_read_back_from_the_volume_is_an_integer (max residual < 1e-6)", int(d.rank_resid.max() < 1e-6), 1)
    if a.block == "A":
        log.add("rows.only_even_ranks (block A)", int((d["rank"] % 2 == 0).all()), 1)
    elif a.block == "B":
        log.add("rows.only_odd_ranks (block B)", int((d["rank"] % 2 == 1).all()), 1)
    log.add("rows.scenes_per_rank_class (10 per family: 10 distinct ranks each)" if a.block != "AB" else "rows.scenes_per_rank_class (A and B: 20 per family: 20 distinct ranks each)", int(d.groupby("family")["rank"].nunique().min()), 20 if a.block == "AB" else 10)
    verify_paired(d, a.tables, log)
    dec = verify_dnh(d, a.tables, log, a.out)
    verify_tables(d, a.tables, log, a.out)
    if not a.tables_only:
        counts(d, a.out)
        cost(d, a.provenance, a.out, log)
    ok = all(i["ok"] for i in log.items)
    res = {"rows": str(a.rows[0]) if len(a.rows) == 1 else [str(p) for p in a.rows], "block": a.block, "tables": str(a.tables), "tolerance": TOL, "n_checks": len(log.items), "n_failed": sum(not i["ok"] for i in log.items),
           "max_abs_diff": max([i["abs_diff"] for i in log.items if i["abs_diff"] is not None] or [0.0]), "decisions": dec, "ok": bool(ok), "checks": log.items}
    (a.out / "freeze_verify.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "checks"}, indent=1))
    for i in log.items:
        if not i["ok"]:
            print("MISMATCH", i)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
