"""s3dfit_synth_tables: the tables of docs/S3D_FIT_METHODS.md section 4 from the rows of the sweep (results/s3dfit/synth/rows.csv).

    PYTHONPATH=pipeline python3 -m eval.s3dfit_synth_tables [--rows results/s3dfit/synth/rows_A.csv.gz] [--block A|B|AB] [--out results/s3dfit/synth/tables_<block>] [--height-rows ...]

Every table is also written as CSV.  Errors are 100 (V / V_true - 1) in percent; `x_*` = the excess over the oracle placement of the same scene, cell and input (error of the fit minus error of `orc`).  The scenes used are those of
a block (docs/S3D_FIT_METHODS.md 3.6: A = even volume rank = the freeze of sections 4 to 7, B = odd rank = the confirmation of section 8; medians are over the scenes of the block).
Do-no-harm: thresholds are chosen on the `cal` half (volume rank 0, 1 mod 4: in block A ranks 0, 4, 8, 12, 16) and their firing is read on the `test` half (rank 2, 3 mod 4: in A 2, 6, 10, 14, 18), see `dnh_tables`.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["family", "seed", "cam", "gap", "noise_mm", "band_px", "input", "pose_px"]
VOLS = ("mesh", "close", "tight", "sil")


def load(path, block: str = "AB") -> pd.DataFrame:
    """The rows of the sweep (a file or a DataFrame) restricted to the scenes of a block ('A' = even volume rank, 'B' = odd rank, 'AB' = all; docs/S3D_FIT_METHODS.md 3.6), with the columns `block`, `rank` (the size class of
    the scene) and `half` ('cal' = rank 0, 1 mod 4, 'test' = rank 2, 3 mod 4: the two halves of the do-no-harm split of 3.6 item 5)."""
    from eval import s3dfit_synth as SY
    if block not in SY.BLOCKS:
        raise ValueError(block)
    df = path.copy() if isinstance(path, pd.DataFrame) else pd.read_csv(path, dtype={"input": str, "start_kind": str, "fit": str, "family": str, "cam": str})
    key = pd.Series(list(zip(df.family, df.seed.astype(int))), index=df.index)
    uniq = {k: (SY.block_of(*k), SY.volume_rank(*k), SY.half_of(*k)) for k in set(key)}
    df["block"] = key.map(lambda k: uniq[k][0])
    df["rank"] = key.map(lambda k: uniq[k][1])
    df["half"] = key.map(lambda k: uniq[k][2])
    df = df[df.block.isin(list(block))].reset_index(drop=True)
    for k in VOLS:
        df[f"e_{k}"] = (df[f"v_{k}_ml"] / df["v_true_ml"] - 1.0) * 100.0
    df["e_close_unclipped"] = (df["v_close_unclipped_ml"] / df["v_true_ml"] - 1.0) * 100.0
    df["e_ext"] = (df["v_ext_ml"] / df["v_true_ml"] - 1.0) * 100.0 if "v_ext_ml" in df else np.nan
    orc = df[df.fit == "orc"].drop_duplicates(KEYS)[KEYS + [f"e_{k}" for k in VOLS]].rename(columns={f"e_{k}": f"o_{k}" for k in VOLS})
    df = df.merge(orc, on=KEYS, how="left")
    for k in VOLS:
        df[f"x_{k}"] = df[f"e_{k}"] - df[f"o_{k}"]
    if "start_scale" not in df:
        df["start_scale"] = np.nan
    df["cell"] = df.cam + df.gap.astype(int).astype(str).where(df.cam == "A", "") + "/" + df.noise_mm.astype(str) + "/" + df.band_px.astype(str)
    df["ok"] = df.failed.fillna(0) == 0
    return df


def md(df: pd.DataFrame, nd: int = 1, index: bool = True) -> str:
    d = df.reset_index() if index else df
    cols = [str(c) if not isinstance(c, tuple) else " ".join(map(str, c)) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in d.iterrows():
        lines.append("| " + " | ".join((f"{v:.{nd}f}" if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if isinstance(v, (float, np.floating)) else str(v))) for v in r.values) + " |")
    return "\n".join(lines)


def md_digits(df: pd.DataFrame) -> int:
    """Decimals of the markdown view of a table: 2 if every number in it is below 1 in absolute value, else 1; text columns are skipped (`dnh_single_scores` has some: `df.abs()` of the whole frame raised on them in the first run on the rows of block A, 2026-12-06 17:23 CST; only the view was affected, the CSV of a table is written before its view)."""
    num = df.select_dtypes(include=["number", "bool"])
    return 2 if num.abs().max().max() < 1 else 1


def med(df, by, col, fn="median"):
    return df.groupby(by)[col].agg(fn)


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    """P(score of a random positive > score of a random negative) (Mann-Whitney), ties half."""
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    allv = np.concatenate([pos, neg])
    r = pd.Series(allv).rank().values
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def tables(df: pd.DataFrame) -> dict:
    out: dict = {}
    main = df[(df.start_kind == "t5") & (df.pose_px == 0) & (df.input == "true") & df.ok]
    # ---- (a) E0: the extent step with the true shape, by gap and band
    e0 = main[main.fit.isin(["E0o", "E0"])]
    for fit in ("E0o", "E0"):
        d = e0[e0.fit == fit]
        out[f"a_{fit}_gap_band"] = d.groupby(["cam", "gap", "noise_mm", "band_px"])["e_ext"].median().unstack("band_px")
        out[f"a_{fit}_family"] = d[(d.cam == "A") & (d.gap == 80)].groupby(["family", "noise_mm", "band_px"])["e_ext"].median().unstack(["noise_mm", "band_px"])
    r = main[main.fit == "E0o"].assign(r_h=lambda x: x.hP / x.hM, r_L=lambda x: x.LP / x.LM)
    out["a_E0o_extent_ratios"] = r.groupby(["cam", "gap", "noise_mm", "band_px"])[["r_h", "r_L"]].median()
    out["a_E0o_extent_ratios_family"] = r[(r.cam == "A") & (r.gap == 80)].groupby(["family", "noise_mm", "band_px"])[["r_h", "r_L"]].median().unstack(["noise_mm", "band_px"])
    pl = main[main.fit.str.startswith("E0o")].assign(plane_mm=lambda x: x.fit.str.extract(r"\+(\d+)")[0].astype(float).fillna(0.0))
    out["a_E0o_plane_offset"] = pl.groupby(["cam", "gap", "noise_mm", "band_px", "plane_mm"])["e_ext"].median().unstack("plane_mm")
    out["a_E0o_plane_offset_family"] = pl[(pl.cam == "A") & (pl.gap == 80) & (pl.noise_mm == 1.0) & (pl.band_px == 2)].groupby(["family", "plane_mm"])["e_ext"].median().unstack("plane_mm")
    d = e0[e0.fit == "E0o"]
    d = d.assign(loss=np.log(d.v_ext_ml / d.v_true_ml))
    rows = []
    for nz in (1.0, 3.0):
        for fam_all in (True,):
            x = d[(d.noise_mm == nz) & (d.cam == "A")]
            g0b0 = x[(x.gap == 0) & (x.band_px == 0)].loss.median()
            rows.append(dict(noise_mm=nz, loss_gap0_band0=100 * np.expm1(g0b0), gap80_band0=100 * np.expm1(x[(x.gap == 80) & (x.band_px == 0)].loss.median()), gap150_band0=100 * np.expm1(x[(x.gap == 150) & (x.band_px == 0)].loss.median()),
                             gap0_band2=100 * np.expm1(x[(x.gap == 0) & (x.band_px == 2)].loss.median()), gap0_band4=100 * np.expm1(x[(x.gap == 0) & (x.band_px == 4)].loss.median()),
                             gap80_band4=100 * np.expm1(x[(x.gap == 80) & (x.band_px == 4)].loss.median()), gap150_band4=100 * np.expm1(x[(x.gap == 150) & (x.band_px == 4)].loss.median())))
    out["a_E0o_decomposition"] = pd.DataFrame(rows).set_index("noise_mm")
    # ---- (b) true shape: R1 R2 R3 R3f E0i orc by cell
    fits = ["orc", "E0i", "R1", "R2", "R3", "R3f"]
    t = main[main.fit.isin(fits)]
    for k in VOLS:
        out[f"b_signed_{k}"] = t.groupby(["cell", "fit"])[f"e_{k}"].median().unstack("fit").reindex(columns=[f for f in fits if f in set(t.fit)])
        out[f"b_abs_{k}"] = t.assign(a=t[f"e_{k}"].abs()).groupby(["cell", "fit"])["a"].median().unstack("fit").reindex(columns=[f for f in fits if f in set(t.fit)])
    for k in ("mesh", "tight"):
        out[f"b_excess_{k}"] = t[t.fit != "orc"].assign(a=t[f"x_{k}"].abs()).groupby(["cell", "fit"])["a"].median().unstack("fit")
    hard = t[(t.cam == "A") & (t.gap == 80) & (t.noise_mm == 1.0) & (t.band_px == 2) | (t.cam == "A") & (t.gap == 150) & (t.noise_mm == 3.0) & (t.band_px == 4)]
    out["b_family_mesh"] = hard.groupby(["cell", "family", "fit"])["e_mesh"].median().unstack("fit")
    out["b_family_tight"] = hard.groupby(["cell", "family", "fit"])["e_tight"].median().unstack("fit")
    out["b_failure_rates"] = t[t.fit.isin(["E0i", "R1", "R2", "R3", "R3f"])].assign(gt5=lambda x: (x.e_mesh.abs() > 5) * 100.0, gt10=lambda x: (x.e_mesh.abs() > 10) * 100.0, tx5=lambda x: (x.x_tight.abs() > 5) * 100.0).groupby(["cell", "fit"])[["gt5", "gt10", "tx5"]].mean().unstack("fit")
    # ---- ablation of the multi-start
    ab = main[main.fit.isin(["R1", "R1.single", "R1.scales", "R1.turns"])]
    out["b_ablation_mesh_abs"] = ab.assign(a=ab.e_mesh.abs()).groupby(["cell", "fit"])["a"].median().unstack("fit")
    out["b_ablation_fail_gt5"] = ab.assign(a=(ab.e_mesh.abs() > 5) * 100.0).groupby(["cell", "fit"])["a"].mean().unstack("fit")
    out["b_ablation_objective"] = ab.groupby(["cell", "fit"])["objective"].median().unstack("fit")
    # ---- tilt levels
    tl = df[(df.input == "true") & (df.pose_px == 0) & df.ok & df.fit.isin(["E0", "R1", "R2", "R3", "R3f"]) & df.cell.isin(df[df.start_kind == "r30"].cell.unique())]
    out["tilt_mesh_signed"] = tl.groupby(["start_kind", "fit"])["e_mesh"].median().unstack("fit")
    out["tilt_mesh_abs"] = tl.assign(a=tl.e_mesh.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit")
    out["tilt_tight_excess_abs"] = tl[tl.fit != "E0"].assign(a=tl.x_tight.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit")
    out["tilt_fail_gt5"] = tl[tl.fit != "E0"].assign(a=(tl.e_mesh.abs() > 5) * 100.0).groupby(["start_kind", "fit"])["a"].mean().unstack("fit")
    out["tilt_by_cell_mesh_abs"] = tl[tl.fit != "E0"].assign(a=tl.e_mesh.abs()).groupby(["cell", "start_kind", "fit"])["a"].median().unstack("fit")
    # ---- pose error
    pe = df[(df.input == "true") & df.ok & df.fit.isin(["orc", "E0o", "R1", "R1s", "R3f", "R2", "R2s"]) & (df.start_kind == "t5") & df.cell.isin(df[df.pose_px > 0].cell.unique())]
    for k in ("mesh", "tight", "close"):
        out[f"pose_{k}_signed"] = pe.groupby(["pose_px", "fit"])[f"e_{k}"].median().unstack("fit")
        out[f"pose_{k}_abs"] = pe.assign(a=pe[f"e_{k}"].abs()).groupby(["pose_px", "fit"])["a"].median().unstack("fit")
    out["pose_s_sil"] = pe.groupby(["pose_px", "fit"])["s_sil"].median().unstack("fit")
    # ---- other inputs
    oi = df[(df.start_kind == "t5") & (df.pose_px == 0) & df.ok & df.cell.isin(["A80/1.0/2", "A80/3.0/4"])]
    fits_o = ["orc", "E0i", "R1", "R2", "R3", "R3f"]
    for k in VOLS:
        out[f"c_signed_{k}"] = oi[oi.fit.isin(fits_o)].groupby(["input", "fit"])[f"e_{k}"].median().unstack("fit").reindex(columns=fits_o)
        out[f"c_abs_{k}"] = oi[oi.fit.isin(fits_o)].assign(a=oi[f"e_{k}"].abs()).groupby(["input", "fit"])["a"].median().unstack("fit").reindex(columns=fits_o)
    out["c_E0_ext"] = oi[oi.fit == "E0o"].groupby("input")["e_ext"].median()
    out["c_s_sil"] = oi[oi.fit.isin(fits_o)].groupby(["input", "fit"])["s_sil"].median().unstack("fit").reindex(columns=fits_o)
    out["c_kappa"] = oi[oi.fit.isin(["R2", "R3", "R3f"])].groupby(["input", "fit"])["kappa"].median().unstack("fit")
    # ---- extent-step start
    es = df[(df.pose_px == 0) & (df.input == "true") & df.ok & df.fit.isin(["R1", "R2", "R3", "R3f"]) & df.start_kind.isin(["t5", "e0"]) & df.cell.isin(["A80/1.0/2", "A80/3.0/4"])]
    out["e0start_mesh_signed"] = es.groupby(["start_kind", "fit"])["e_mesh"].median().unstack("fit")
    out["e0start_mesh_abs"] = es.assign(a=es.e_mesh.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit")
    out["e0start_tight_abs"] = es.assign(a=es.e_tight.abs()).groupby(["start_kind", "fit"])["a"].median().unstack("fit")
    out["e0start_scale_ratio"] = es[es.fit == "R1"].groupby("start_kind")["start_scale"].describe()[["mean", "25%", "50%", "75%"]]
    # ---- pass mark of the survey
    pm = main[main.fit.isin(["R1", "R2", "R3", "R3f", "E0o"]) & (main.start_scale >= 1 / 1.3) & (main.start_scale <= 1.3)]
    pm = pm.assign(ok2=lambda x: np.where(x.fit == "E0o", x.e_ext.abs() < 2, x.e_mesh.abs() < 2) * 100.0)
    out["passmark_by_cell"] = pm.groupby(["cell", "fit"])["ok2"].mean().unstack("fit")
    out["passmark_all"] = pm.groupby("fit")["ok2"].agg(["mean", "count"])
    # ---- cost
    cost = df[df.fit.isin(["E0", "E0i", "R1", "R2", "R3", "R3f", "R1s"]) & df.ok & (df.time_s > 0)]
    out["cost_s"] = cost.groupby("fit")["time_s"].describe(percentiles=[0.5, 0.9, 0.99])[["count", "mean", "50%", "90%", "99%", "max"]]
    # ---- volumes of the composition at the oracle: V_sil against V_tight, f
    o = df[(df.fit == "orc") & (df.input == "true") & (df.pose_px == 0) & (df.start_kind == "t5")]
    out["orc_sil_vs_tight"] = o.groupby("cell")[["e_mesh", "e_close", "e_tight", "e_sil", "s_sil"]].median()
    f = o.assign(e_f=(o.v_f_ml / o.v_true_ml - 1) * 100)
    out["f_hull_heightmap"] = f.groupby(["cam", "gap"])["e_f"].describe()[["count", "25%", "50%", "75%"]]
    return out


PAIRS = [("R3f", "R1"), ("R2", "R1"), ("R2s", "R2"), ("R2s", "R3f"), ("R3", "R1"), ("R1.single", "R1")]


def paired_tables(df: pd.DataFrame, B: int = 2000, seed: int = 20261206) -> dict:
    """Paired differences of the ABSOLUTE error of a fit minus that of another on the same scene, cell, input, start and pose level (negative: the first is better): median over scenes and a 95 % percentile
    interval of B bootstrap draws that resample the scenes (family, seed) with replacement.  For V_mesh and for the excess of V_tight over the oracle."""
    d = df[df.ok & (df.input == "true")].copy()
    d["a_mesh"] = d.e_mesh.abs()
    d["a_xtight"] = d.x_tight.abs()
    d["scene"] = d.family + "_" + d.seed.astype(str)
    rs = np.random.RandomState(seed)
    out: dict = {}
    for col, name in (("a_mesh", "paired_mesh_abs"), ("a_xtight", "paired_tight_excess_abs")):
        rows = []
        for a, b in PAIRS:
            x = d[d.fit == a].set_index(["scene", "cell", "start_kind", "pose_px"])[col]
            y = d[d.fit == b].set_index(["scene", "cell", "start_kind", "pose_px"])[col]
            j = pd.concat([x.rename("a"), y.rename("b")], axis=1, join="inner").dropna()
            if j.empty:
                continue
            j["diff"] = j.a - j.b
            j = j.reset_index()
            for (cell, sk, pe), g in j.groupby(["cell", "start_kind", "pose_px"]):
                sc = g.groupby("scene")["diff"].median()
                v = sc.values
                meds = [np.median(v[rs.randint(0, len(v), len(v))]) for _ in range(B)] if len(v) > 1 else [v[0]]
                rows.append(dict(pair=f"{a} - {b}", cell=cell, start=sk, pose_px=pe, n_scenes=len(v), median_diff=float(np.median(v)), lo=float(np.percentile(meds, 2.5)), hi=float(np.percentile(meds, 97.5))))
        out[name] = pd.DataFrame(rows).set_index(["pair", "cell", "start", "pose_px"]) if rows else pd.DataFrame()
    return out


def cell_name(c) -> str:
    """The `cell` label of `load` for a design cell (cam, gap, noise_mm, band_px): 'A80/1.0/2', 'B/1.0/2'."""
    return f"{c[0]}{int(c[1]) if c[0] == 'A' else ''}/{c[2]}/{c[3]}"


POSE_PAIRS = [("R3f", "R1"), ("R1s", "R1"), ("R2s", "R2"), ("R2", "R1"), ("R3f", "R1s")]
TILT_PAIRS = [("R3", "R1"), ("R3f", "R1"), ("R2", "R1"), ("R2s", "R2"), ("R2s", "R3f")]


def paired_pooled(df: pd.DataFrame, B: int = 2000, seed: int = 20261206) -> dict:
    """Paired differences pooled over the cells that a decision of docs/S3D_FIT_METHODS.md 3.7 is about (first fit minus second; negative = the first is better): per scene the median over the pooled cells of the
    difference of the ABSOLUTE errors of the two fits in the same cell, input and start, then the median over the scenes and a 95 % interval of B bootstrap draws over scenes.  For V_mesh (`_mesh`) and for the
    excess of V_tight over the oracle (`_tight`).  paired_pose_*: the four cells with per-frame pose error, per pose level (0, 1, 3 px), start t5 (the silhouette term with and without: R3f, R1s against R1, R2s against R2);
    paired_tilt_*: the same four cells at pose 0 per start kind (t0, t5, t15, r30; R3 against R1); paired_e0start_*: the two cells of the extent-step start (start e0) and, for reference, the same cells at t5."""
    from eval import s3dfit_synth as SY
    d = df[df.ok & (df.input == "true")].copy()
    d["a_mesh"] = d.e_mesh.abs()
    d["a_tight"] = d.x_tight.abs()
    d["scene"] = d.family + "_" + d.seed.astype(str)
    rs = np.random.RandomState(seed)
    tilt = [cell_name(c) for c in SY.TILT_CELLS]
    other = [cell_name(c) for c in SY.OTHER_INPUT_CELLS]

    def pooled(pairs, col, cells, by, starts, poses):
        dd = d[d.cell.isin(cells) & d.start_kind.isin(starts) & d.pose_px.isin(poses)]
        rows = []
        for a, b in pairs:
            x = dd[dd.fit == a].set_index(["scene", "cell", "start_kind", "pose_px"])[col]
            y = dd[dd.fit == b].set_index(["scene", "cell", "start_kind", "pose_px"])[col]
            j = pd.concat([x.rename("a"), y.rename("b")], axis=1, join="inner").dropna().reset_index()
            if j.empty:
                continue
            j["diff"] = j.a - j.b
            for key, g in j.groupby(by):
                v = g.groupby("scene")["diff"].median().values
                meds = [np.median(v[rs.randint(0, len(v), len(v))]) for _ in range(B)] if len(v) > 1 else [v[0]]
                rows.append(dict(pair=f"{a} - {b}", **dict(zip(by, key if isinstance(key, tuple) else (key,))), n_scenes=len(v), n_cells=int(g.cell.nunique()), median_diff=float(np.median(v)),
                                 lo=float(np.percentile(meds, 2.5)), hi=float(np.percentile(meds, 97.5))))
        return pd.DataFrame(rows).set_index(["pair"] + by) if rows else pd.DataFrame()
    out: dict = {}
    for col, nm in (("a_mesh", "mesh"), ("a_tight", "tight")):
        out[f"paired_pose_{nm}"] = pooled(POSE_PAIRS, col, tilt, ["pose_px"], ["t5"], [0.0, 1.0, 3.0])
        out[f"paired_tilt_{nm}"] = pooled(TILT_PAIRS, col, tilt, ["start_kind"], ["t0", "t5", "t15", "r30"], [0.0])
        out[f"paired_e0start_{nm}"] = pooled(TILT_PAIRS, col, other, ["start_kind"], ["e0", "t5"], [0.0])
    return out


DNH_FITS = ["R1", "R2", "R3f", "R2s"]                                          # the library fits whose do-no-harm rule is read (E0i only in the single-score table)


def dnh_tables(df: pd.DataFrame) -> dict:
    """Do-no-harm (3.6 item 5: thresholds on the `cal` half = the scenes of volume rank 0, 1 mod 4, read on the `test` half = rank 2, 3 mod 4; and the reverse as a read-out).  Positives = fits whose V_mesh error is at least
    10 %, negatives = below 5 %, over the fits R1 R2 R3f R2s E0i (any input, any start, no pose error).
    dnh_single_scores: per fit and score (the median residual, the share of the shape outside the survivors, S_sil), the Youden threshold of one half, the true / false positive rates and the AUC on the other.
    dnh_rule_best: the combined rule (fire when res_med_mm > T_res or frac_out_vol > T_out; T_res in 1.5 .. 5 mm, T_out in 0.05 .. 0.30) with the thresholds that maximise TPR - FPR on the pooled `cal` rows of R1 R2 R3f R2s,
    and its rates on `cal` and on `test`; dnh_rule_grid: the rates of every grid point on both halves, with the firing rate on the true shape and on the other inputs; dnh_fire_cell / dnh_fire_input: the firing of the
    rule at the thresholds of dnh_rule_best on the `test` half by cell (true shape) and by input, per fit."""
    out: dict = {}
    d = df[df.ok & (df.pose_px == 0) & df.fit.isin(DNH_FITS + ["E0i"]) & np.isfinite(df.res_med_mm) & np.isfinite(df.frac_out_vol)].copy()
    d["bad"] = d.e_mesh.abs() >= 10
    d["good"] = d.e_mesh.abs() < 5
    rows = []
    for fit in DNH_FITS + ["E0i"]:
        x = d[d.fit == fit]
        for tag, cal, tst in (("cal->test", x[x.half == "cal"], x[x.half == "test"]), ("test->cal", x[x.half == "test"], x[x.half == "cal"])):
            for score in ("res_med_mm", "frac_out_vol", "s_sil"):
                sgn = -1.0 if score == "s_sil" else 1.0
                p, n = sgn * cal[cal.bad][score].dropna().values, sgn * cal[cal.good][score].dropna().values
                if len(p) < 5 or len(n) < 5:
                    continue
                grid = np.unique(np.quantile(np.concatenate([p, n]), np.linspace(0.02, 0.98, 97)))
                yj = [(np.mean(p > g) - np.mean(n > g), g) for g in grid]
                j, g = max(yj)
                tp, tn = sgn * tst[tst.bad][score].dropna().values, sgn * tst[tst.good][score].dropna().values
                rows.append(dict(fit=fit, split=tag, score=score, threshold=sgn * g, youden_cal=j, tpr_test=float(np.mean(tp > g)) if len(tp) else np.nan, fpr_test=float(np.mean(tn > g)) if len(tn) else np.nan,
                                 auc_test=auc(tp, tn), n_bad=len(tp), n_good=len(tn)))
    out["dnh_single_scores"] = pd.DataFrame(rows)
    x = d[d.fit.isin(DNH_FITS)]
    cal, tst = x[x.half == "cal"], x[x.half == "test"]
    if cal.empty or tst.empty or not cal.bad.any() or not cal.good.any():
        return out

    def rates(y, tr, to):
        fire = (y.res_med_mm > tr) | (y.frac_out_vol > to)
        t, w = y.input == "true", y.input != "true"
        return dict(tpr=float(fire[y.bad].mean()) if y.bad.any() else np.nan, fpr=float(fire[y.good].mean()) if y.good.any() else np.nan, fire_true_input=float(fire[t].mean()) if t.any() else np.nan,
                    fire_other_inputs=float(fire[w].mean()) if w.any() else np.nan, n_bad=int(y.bad.sum()), n_good=int(y.good.sum()))
    best = None
    for tr in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0):
        for to in (0.05, 0.08, 0.10, 0.15, 0.20, 0.30):
            r = rates(cal, tr, to)
            if best is None or (r["tpr"] - r["fpr"]) > best[0]:
                best = (r["tpr"] - r["fpr"], tr, to)
    _, tr_b, to_b = best
    rc, rt = rates(cal, tr_b, to_b), rates(tst, tr_b, to_b)
    out["dnh_rule_best"] = pd.DataFrame([dict(max_res_mm=tr_b, max_out=to_b, youden_cal=best[0], tpr_cal=rc["tpr"], fpr_cal=rc["fpr"], tpr_test=rt["tpr"], fpr_test=rt["fpr"], n_bad_cal=rc["n_bad"], n_good_cal=rc["n_good"], n_bad_test=rt["n_bad"], n_good_test=rt["n_good"])])
    grid = []
    for tr in (2.0, 3.0, 4.0, 5.0):
        for to in (0.05, 0.10, 0.15, 0.20):
            rc, rt = rates(cal, tr, to), rates(tst, tr, to)
            grid.append(dict(max_res_mm=tr, max_out=to, **{f"{k}_cal": v for k, v in rc.items() if not k.startswith("n_")}, **{f"{k}_test": v for k, v in rt.items() if not k.startswith("n_")}))
    out["dnh_rule_grid"] = pd.DataFrame(grid)
    fire = lambda y: (y.res_med_mm > tr_b) | (y.frac_out_vol > to_b)                           # noqa: E731
    # S_sil as a third condition (3.7): fire also when s_sil < T_S, T_S from the `cal` half given the two thresholds above (grid 0.70 .. 0.95); the question is whether it raises TPR - FPR on the `test` half
    def sil_rates(y, ts):
        f = fire(y) | (y.s_sil < ts) if ts is not None else fire(y)
        return float(f[y.bad].mean()), float(f[y.good].mean())
    cands = [None, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    ts_b = max(cands[1:], key=lambda ts: sil_rates(cal, ts)[0] - sil_rates(cal, ts)[1])
    rows = []
    for name, ts in (("two conditions", None), (f"plus S_sil < {ts_b}", ts_b)):
        (tc, fc), (tt_, ft) = sil_rates(cal, ts), sil_rates(tst, ts)
        rows.append(dict(rule=name, t_sil=ts_b if ts is not None else np.nan, tpr_cal=tc, fpr_cal=fc, youden_cal=tc - fc, tpr_test=tt_, fpr_test=ft, youden_test=tt_ - ft))
    t = pd.DataFrame(rows).set_index("rule")
    t["delta_youden_test"] = t.youden_test - t.youden_test.iloc[0]
    out["dnh_rule_sil"] = t
    # the fallback to E0i (3.7): on the `test` rows that the rule flags and that E0i also has, the median absolute error of the fit and of E0i on the same scene, cell, input and start
    e0i = df[df.ok & (df.fit == "E0i") & (df.pose_px == 0)].set_index(["family", "seed", "cell", "input", "start_kind"])
    rows = []
    for fit in DNH_FITS:
        y = tst[(tst.fit == fit)]
        y = y[fire(y)].set_index(["family", "seed", "cell", "input", "start_kind"])
        j = y[["e_mesh", "e_close"]].join(e0i[["e_mesh", "e_close"]], how="inner", rsuffix="_e0i")
        if j.empty:
            continue
        rows.append(dict(fit=fit, n_flagged_with_e0i=len(j), fit_abs_mesh=j.e_mesh.abs().median(), e0i_abs_mesh=j.e_mesh_e0i.abs().median(), e0i_better_mesh_pct=100.0 * (j.e_mesh_e0i.abs() < j.e_mesh.abs()).mean(),
                         fit_abs_close=j.e_close.abs().median(), e0i_abs_close=j.e_close_e0i.abs().median(), e0i_better_close_pct=100.0 * (j.e_close_e0i.abs() < j.e_close.abs()).mean()))
    out["dnh_fallback"] = pd.DataFrame(rows).set_index("fit") if rows else pd.DataFrame()
    tt = tst[tst.input == "true"]
    out["dnh_fire_cell"] = tt.assign(f=fire(tt) * 100.0).groupby(["cell", "fit"])["f"].mean().unstack("fit").reindex(columns=[f for f in DNH_FITS if f in set(tt.fit)])
    out["dnh_fire_input"] = tst.assign(f=fire(tst) * 100.0).groupby(["input", "fit"])["f"].mean().unstack("fit").reindex(columns=[f for f in DNH_FITS if f in set(tst.fit)])
    return out


H_FITS = ["orc", "R1", "R1s", "R3f", "R2", "R2s"]
H_PAIRS = [("R1s", "R1"), ("R3f", "R1"), ("R2", "R1"), ("R2s", "R2"), ("R2s", "R3f")]


def height_tables(h: pd.DataFrame, B: int = 2000, seed: int = 20261207) -> dict:
    """Bias of the fitted HEIGHT and footprint of the TRUE shape, from the height read-out run (pipeline/tools/s3dfit_height_run.py; `h` = `load(its rows)`): r_h = h_m / h_true_m and r_L = L_m / L_true_m (1 = unbiased,
    below 1 = too low / too small), start t5, pose level 0, input true.  `h_ratio_cell` / `L_ratio_cell`: median over the scenes per cell and fit (and the 25th / 75th percentiles); `h_loss_share`: the percentage of
    rows with r_h < 0.95; `h_ratio_noise_band`: per noise level and outline band, the A cameras with the gaps 0 and 80 pooled (per scene the median over the two gaps, then the median over the scenes) with a 95 % interval
    of B bootstrap draws over scenes; `h_paired`: the paired differences of r_h (first fit minus second; positive = the first is taller) in the same pooled form; `h_ratio_family` for the two hard cells."""
    d = h[(h.input == "true") & (h.start_kind == "t5") & (h.pose_px == 0) & h.ok & h.fit.isin(H_FITS)].copy()
    d["r_h"] = d.h_m / d.h_true_m
    d["r_L"] = d.L_m / d.L_true_m
    d["scene"] = d.family + "_" + d.seed.astype(str)
    order = [f for f in H_FITS if f in set(d.fit)]
    out: dict = {}
    out["h_ratio_cell"] = d.groupby(["cell", "fit"]).r_h.median().unstack("fit").reindex(columns=order)
    out["h_ratio_cell_p25"] = d.groupby(["cell", "fit"]).r_h.quantile(0.25).unstack("fit").reindex(columns=order)
    out["h_ratio_cell_p75"] = d.groupby(["cell", "fit"]).r_h.quantile(0.75).unstack("fit").reindex(columns=order)
    out["L_ratio_cell"] = d.groupby(["cell", "fit"]).r_L.median().unstack("fit").reindex(columns=order)
    out["h_loss_share"] = d.assign(lo=(d.r_h < 0.95) * 100.0).groupby(["cell", "fit"]).lo.mean().unstack("fit").reindex(columns=order)
    out["h_orc_check"] = d[d.fit == "orc"][["r_h", "r_L"]].describe().loc[["count", "min", "max"]]
    pooled = d[(d.cam == "A") & d.gap.isin([0, 80])]
    rs = np.random.RandomState(seed)

    def boot(v):
        meds = [np.median(v[rs.randint(0, len(v), len(v))]) for _ in range(B)] if len(v) > 1 else [v[0]]
        return float(np.median(v)), float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))
    rows = []
    sc = pooled.groupby(["noise_mm", "band_px", "fit", "scene"]).r_h.median()
    for (nz, bd, fit), g in sc.groupby(level=[0, 1, 2]):
        m, lo, hi = boot(g.values)
        rows.append(dict(noise_mm=nz, band_px=bd, fit=fit, n_scenes=len(g), median=m, lo=lo, hi=hi))
    nb = pd.DataFrame(rows)
    out["h_ratio_noise_band"] = nb.set_index(["noise_mm", "band_px", "fit"])
    out["h_ratio_noise_band_wide"] = nb.pivot(index=["noise_mm", "band_px"], columns="fit", values="median").reindex(columns=order)
    rows = []
    for a, b in H_PAIRS:
        x = pooled[pooled.fit == a].set_index(["scene", "cell"]).r_h
        y = pooled[pooled.fit == b].set_index(["scene", "cell"]).r_h
        j = pd.concat([x.rename("a"), y.rename("b")], axis=1, join="inner").dropna().reset_index()
        if j.empty:
            continue
        j["diff"] = j.a - j.b
        j = j.merge(pooled[["scene", "cell", "noise_mm", "band_px"]].drop_duplicates(), on=["scene", "cell"])
        for (nz, bd), g in j.groupby(["noise_mm", "band_px"]):
            v = g.groupby("scene")["diff"].median().values
            m, lo, hi = boot(v)
            rows.append(dict(pair=f"{a} - {b}", noise_mm=nz, band_px=bd, n_scenes=len(v), median_diff=m, lo=lo, hi=hi))
    out["h_paired"] = pd.DataFrame(rows).set_index(["pair", "noise_mm", "band_px"]) if rows else pd.DataFrame()
    hard = d[d.cell.isin(["A80/1.0/2", "A80/3.0/4"])]
    out["h_ratio_family"] = hard.groupby(["cell", "family", "fit"]).r_h.median().unstack("fit").reindex(columns=order)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, default=Path("results/s3dfit/synth/rows_A.csv.gz"))
    ap.add_argument("--block", default="A", choices=["A", "B", "AB"], help="the scenes used: block A (even volume rank; the freeze of sections 4 to 7), block B (odd rank; section 8) or both")
    ap.add_argument("--out", type=Path, default=None, help="default results/s3dfit/synth/tables_<block>")
    ap.add_argument("--height-rows", type=Path, default=None, help="the rows of the height read-out run (adds the h_* tables)")
    a = ap.parse_args(argv)
    out = a.out or Path(f"results/s3dfit/synth/tables_{a.block}")
    df = load(a.rows, a.block)
    tabs = {**tables(df), **paired_tables(df), **paired_pooled(df), **dnh_tables(df)}
    if a.height_rows is not None:
        tabs.update(height_tables(load(a.height_rows, a.block)))
    out.mkdir(parents=True, exist_ok=True)
    parts = [f"# Tables of the sweep, block {a.block} (rows: {a.rows}; {len(df)} rows, {int(df.ok.sum())} without failure; scenes {df.groupby(['family', 'seed']).ngroups}; block A = even volume rank, B = odd rank: docs/S3D_FIT_METHODS.md 3.6)\n"]
    for k, v in tabs.items():
        v = v if isinstance(v, pd.DataFrame) else v.to_frame()
        v.to_csv(out / f"{k}.csv")
        parts.append(f"\n## {k}\n\n" + md(v, md_digits(v)))
    (out.parent / f"{out.name}.md").write_text("\n".join(parts) + "\n")
    print(f"{len(tabs)} tables -> {out}")


if __name__ == "__main__":
    main()
