"""covgap_sim_stats: the analysis of E-sim of the coverage-gap track, exactly as declared in docs/COV_GAP.md section 3 (written before any score was computed).

    python -m eval.covgap_sim_stats export [--full CSV] [--slim CSV]       the columns of the collected items that the analysis needs (committed, so the tables can be recomputed from git)
    python -m eval.covgap_sim_stats tables [--items CSV] [--out DIR] [--B N]  all tables of section 3: gap scores, paired changes, not-scannable cells, axes, G*, T0 gaps, NP read-out, E-real guard

Rows = `eval.voldial_score.prepare(items, "DEV")` of rung B / NP (GT masks, T0, stock knob set), one row per (scene, sensor, nominal gap, placement); the cluster is the category of the SCENE (checked against the committed
split file with `eval.voldial_test.check_scene_categories`); estimators gate = v_stock, carve = v_carve, plane = v_plane, BL|w = `eval.voldial_r2a.log_blend(v_plane, v_carve, w)`; statistics from `eval.voldial_stats`
(`Boot`, `median_ci`, `diff_median_ci`, `interval`: category-clustered, B = 10 000, the same draws for everything).  numpy and pandas only (no foodscan, no open3d).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from eval import covgap_subset as CS
from eval import voldial_stats as S

GAPS = (0, 60, 90, 120, 150, 180)
SENSORS = ("ip", "v3b")
ARMS = ("gate", "carve", "plane", "bl075", "bl05")
ARM_LABEL = {"gate": "shipped gate", "carve": "forced carve", "plane": "plane closing", "bl075": "BL w=0.75", "bl05": "BL w=0.5"}
BIN_EDGES = (0, 60, 90, 120, 150, 180, 210, 360)
BIN_LABELS = ("0-60", "61-90", "91-120", "121-150", "151-180", "181-210", "211-360")
MIN_FRAMES = 4                                          # a subset with at most 3 kept frames cannot be scanned (docs/COV_GAP.md 3.2)
TIE_PTS = 0.05                                          # a difference below this is printed as a tie (3.4)
BAND_PTS = 0.3                                          # the tolerance band of the rule of 0.7 (3.4 (i), (ii))
ERR_RE = re.compile(r"^COV_T0_(?P<sensor>ip|v3b)_(?P<rung>B|NP)_gt_stock_g(?P<gap>\d{3})_p(?P<p>\d)$")
SLIM_COLS = ["celltag", "scene", "sensor", "rung", "split", "item_id", "gt_id", "name", "category", "true_vol_ml", "n_gt", "scored", "v_stock", "v_carve", "v_plane", "v_env", "gate_used", "gate_why", "sigma_mm",
             "has_run2", "n_frames"]
FULL = Path("/home/nate/data/foodseg_main/covgap/collect/cvg_sim_items.csv")
SLIM = Path("results/covgap/sim/inputs/cvg_sim_items_slim.csv")
SUBSETS = Path("results/covgap/sim/inputs/subsets.tsv")
REPORT = Path("results/covgap/sim/inputs/cvg_sim_report.json")
SPLIT = Path("results/voldial/easy_split_v2.tsv")
REAL = Path("results/covgap/real/real_arcs.csv")
ROUND1 = Path("results/voldial/round1/tables/round1_baseline.csv")
OUT = Path("results/covgap/sim")


# ------------------------------------------------------------------------------------------------------------------------------ loading
def export_slim(full: Path = FULL, slim: Path = SLIM) -> int:
    d = pd.read_csv(full)
    Path(slim).parent.mkdir(parents=True, exist_ok=True)
    d[SLIM_COLS].to_csv(slim, index=False)
    return len(d)


def blend(vp, vc, w: float) -> np.ndarray:
    from eval.voldial_r2a import log_blend
    return log_blend(np.asarray(vp, float), np.asarray(vc, float), w)


def parse_cells(d: pd.DataFrame) -> pd.DataFrame:
    """gap and placement of every row from its celltag; the celltag's sensor and rung must equal the row's own."""
    m = d["celltag"].str.extract(ERR_RE)
    if m["gap"].isna().any():
        raise ValueError("celltags that are not covgap cells: " + str(d.loc[m["gap"].isna(), "celltag"].unique()[:3]))
    if not ((m["sensor"] == d["sensor"]).all() and (m["rung"] == d["rung"]).all()):
        raise ValueError("a celltag disagrees with the row's sensor or rung")
    d = d.copy()
    d["gap"], d["placement"] = m["gap"].astype(int).values, m["p"].astype(int).values
    return d


def load_split_dev(path: Path = SPLIT) -> pd.DataFrame:
    """The committed split file, reduced at once to its DEV scenes (nothing of the other split is kept)."""
    st = pd.read_csv(path, sep="\t", usecols=["category", "scene_id", "split"])
    return st[st["split"] == "DEV"].reset_index(drop=True)


def build_frame(items: pd.DataFrame, subsets: pd.DataFrame, split_dev: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """The analysis frame: one row per scored item row with gap, placement, kept frames, actual gap, the reported gap (fallback: the actual gap, flagged) and the volumes of the five arms (NaN where a volume is missing)."""
    from eval import voldial_score as VS
    from eval import voldial_test as VT
    d, cnt = VS.prepare(items, "DEV")
    VT.check_scene_categories(d, split_dev, "DEV")
    d = parse_cells(d)
    sub = subsets.rename(columns={"gap_deg": "gap"})[["sensor", "scene", "gap", "placement", "n_kept", "actual_gap_deg"]]
    n0 = len(d)
    d = d.merge(sub, on=["sensor", "scene", "gap", "placement"], how="left", validate="many_to_one")
    if d["n_kept"].isna().any() or len(d) != n0:
        raise ValueError("rows without a subset record in the manifest")
    rep = d["gate_why"].map(CS.parse_reported_gap)
    d["reported_gap"] = rep.astype(float)
    d["reported_is_fallback"] = rep.isna()
    d["reported_gap_filled"] = np.where(rep.isna(), d["actual_gap_deg"], rep).astype(float)
    d["truth"] = d["true_vol_ml"].astype(float)
    d["v_gate"] = d["v_stock"].astype(float)
    d["v_carve"] = d["v_carve"].astype(float)
    d["v_plane"] = d["v_plane"].astype(float)
    ok = np.isfinite(d["v_carve"].values) & np.isfinite(d["v_plane"].values)
    d["v_bl075"] = np.where(ok, blend(d["v_plane"].fillna(1.0), d["v_carve"].fillna(1.0), 0.75), np.nan)
    d["v_bl05"] = np.where(ok, blend(d["v_plane"].fillna(1.0), d["v_carve"].fillna(1.0), 0.5), np.nan)
    d["gate_used"] = d["gate_used"].astype(bool)
    cnt.update(rows=len(d), missing_carve=int((~np.isfinite(d["v_carve"].values)).sum()), missing_plane=int((~np.isfinite(d["v_plane"].values)).sum()))
    return d.reset_index(drop=True), cnt


def not_scannable(report: dict, subsets: pd.DataFrame, items: pd.DataFrame | None = None, d: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """The error cells of the batch against the manifest (docs/COV_GAP.md 3.2): every error must be ValueError('high <= 0') on a subset with at most 3 kept frames, every such subset must be an error cell at rung B,
    and every cell of the manifest must be either a row or an error (no missing cell).  Raises (the STOP rule) otherwise.  Returns the list and the counts."""
    sub = subsets.rename(columns={"gap_deg": "gap"})
    rows = []
    for k, v in report["errors"].items():
        tag, scene = k.split("/")
        m = ERR_RE.match(tag)
        if m is None:
            raise ValueError(f"error cell with an unknown tag {k}")
        s = sub[(sub["sensor"] == m["sensor"]) & (sub["scene"] == scene) & (sub["gap"] == int(m["gap"])) & (sub["placement"] == int(m["p"]))]
        if len(s) != 1:
            raise ValueError(f"error cell {k} is not in the manifest")
        rows.append({"rung": m["rung"], "sensor": m["sensor"], "gap": int(m["gap"]), "placement": int(m["p"]), "scene": scene, "n_kept": int(s["n_kept"].iloc[0]), "error": str(v)})
    ns = pd.DataFrame(rows, columns=["rung", "sensor", "gap", "placement", "scene", "n_kept", "error"]).sort_values(["rung", "sensor", "gap", "placement", "scene"]).reset_index(drop=True)
    bad = ns[(ns["n_kept"] >= MIN_FRAMES) | (~ns["error"].str.contains("high <= 0"))]
    if len(bad):
        raise ValueError(f"STOP: error cells that are not 'too few frames' cells: {bad.to_dict('records')[:3]}")
    small_b = sub[(sub["n_kept"] < MIN_FRAMES) & (sub["gap"] > 0)]
    have = {(r.sensor, r.gap, r.placement, r.scene) for r in ns[ns["rung"] == "B"].itertuples()}
    miss = [(r.sensor, r.gap, r.placement, r.scene) for r in small_b.itertuples() if (r.sensor, r.gap, r.placement, r.scene) not in have]
    if miss:
        raise ValueError(f"STOP: subsets with at most 3 kept frames that are not error cells: {miss[:3]}")
    cnt = {"error_cells": len(ns), "max_kept_among_errors": int(ns["n_kept"].max()) if len(ns) else None, "rung_B_subsets_with_at_most_3_frames": int(len(small_b)), "rung_B_errors": int((ns["rung"] == "B").sum())}
    if d is not None:
        exp_b = {(r.sensor, r.scene, r.gap, r.placement, "B") for r in sub.itertuples()}
        exp_np = {(r.sensor, r.scene, r.gap, r.placement, "NP") for r in sub.itertuples() if r.gap in (0, 150)}
        present = {(r.sensor, r.scene, r.gap, r.placement, r.rung) for r in d.itertuples()} | {(r.sensor, r.scene, r.gap, r.placement, r.rung) for r in ns.itertuples()}
        expected = exp_b | exp_np
        if expected - present or present - expected:
            raise ValueError(f"STOP: cells missing ({len(expected - present)}) or not in the manifest ({len(present - expected)})")
        cnt.update(cells_expected=len(expected), cells_present=len(present), rows=len(d))
    return ns, cnt


# ------------------------------------------------------------------------------------------------------------------------------ statistics
def vol(d: pd.DataFrame, arm: str) -> np.ndarray:
    return d[f"v_{arm}"].to_numpy(float)


def arrays(d: pd.DataFrame, arm: str, boot: S.Boot):
    """(ape, signed, cluster index, n rows with a volume, n rows without) of one arm over the rows of `d`; a row without a finite volume is left out of the arm."""
    v, t = vol(d, arm), d["truth"].to_numpy(float)
    ok = np.isfinite(v)
    return S.ape(v[ok], t[ok]), S.signed(v[ok], t[ok]), boot.index(d["category"].to_numpy()[ok]), int(ok.sum()), int((~ok).sum())


def worse(boot: S.Boot, parts: list[tuple[np.ndarray, np.ndarray]]) -> tuple[float, float, float]:
    """The worse-sensor score of medians: (max of the medians, the 2.5 and 97.5 percentiles of the replicate-wise maximum), `parts` = [(x, cluster index)] per sensor, the same draws."""
    meds = [S.median(x) for x, _ in parts]
    reps = np.max([boot.median(x, ci) for x, ci in parts], axis=0)
    return (float(np.max(meds)), *S.interval(reps))


def worse_change(boot: S.Boot, xs: list[tuple[np.ndarray, np.ndarray]], ys: list[tuple[np.ndarray, np.ndarray]]) -> tuple[float, float, float, float, float]:
    """(change, lo, hi, worse score of xs, worse score of ys): the worse-sensor score of xs minus that of ys over the same draws (paired)."""
    mx, my = float(np.max([S.median(x) for x, _ in xs])), float(np.max([S.median(y) for y, _ in ys]))
    rx = np.max([boot.median(x, ci) for x, ci in xs], axis=0)
    ry = np.max([boot.median(y, ci) for y, ci in ys], axis=0)
    return (mx - my, *S.interval(rx - ry), mx, my)


def gap_scores(d: pd.DataFrame, boot: S.Boot, rung: str, gaps, ns_counts: dict | None = None, arms=ARMS) -> pd.DataFrame:
    """Per nominal gap, arm and sensor (plus the worse-sensor row): n, median signed error and median APE with category-clustered intervals."""
    out = []
    for g in gaps:
        Dg = d[(d["rung"] == rung) & (d["gap"] == g)]
        for arm in arms:
            parts = []
            for s in SENSORS:
                Ds = Dg[Dg["sensor"] == s]
                a, sg, ci, n, nm = arrays(Ds, arm, boot)
                if n == 0:
                    continue
                m, lo, hi = S.median_ci(boot, a, ci)
                sm, slo, shi = S.median_ci(boot, sg, ci)
                out.append({"rung": rung, "gap": g, "arm": arm, "sensor": s, "n": n, "n_without_volume": nm, "n_not_scannable": (ns_counts or {}).get((rung, s, g), 0), "scenes": int(Ds["scene"].nunique()),
                            "score": m, "score_lo": lo, "score_hi": hi, "signed": sm, "signed_lo": slo, "signed_hi": shi})
                parts.append((a, ci))
            if len(parts) == len(SENSORS):
                w, lo, hi = worse(boot, parts)
                out.append({"rung": rung, "gap": g, "arm": arm, "sensor": "worse", "n": int(sum(len(x) for x, _ in parts)), "n_without_volume": 0, "n_not_scannable": sum((ns_counts or {}).get((rung, s, g), 0) for s in SENSORS),
                            "scenes": int(Dg["scene"].nunique()), "score": w, "score_lo": lo, "score_hi": hi, "signed": np.nan, "signed_lo": np.nan, "signed_hi": np.nan})
    return pd.DataFrame(out)


def paired_reference(d: pd.DataFrame, rung: str, g: int) -> pd.DataFrame:
    """The rows of gap `g` with the volumes of the gap-0 row of the same (scene, sensor) attached as columns `ref_v_<arm>` (each gap-0 row is repeated once per placement present at gap g)."""
    Dg = d[(d["rung"] == rung) & (d["gap"] == g)]
    D0 = d[(d["rung"] == rung) & (d["gap"] == 0)].set_index(["scene", "sensor"])
    key = pd.MultiIndex.from_frame(Dg[["scene", "sensor"]])
    ref = D0.reindex(key)
    if ref["truth"].isna().any():
        raise ValueError("a gap-g row without its gap-0 partner")
    R = Dg.copy()
    for arm in ARMS:
        R[f"ref_v_{arm}"] = ref[f"v_{arm}"].to_numpy(float)
    return R


def gap_changes(d: pd.DataFrame, boot: S.Boot, rung: str, gaps, arms=ARMS) -> pd.DataFrame:
    """Per gap above 0, arm and sensor (plus worse-sensor): the change of the median APE (and of the signed median) against gap 0, paired on (scene, sensor, placement); the paired reference's own score is printed."""
    out = []
    for g in gaps:
        if g == 0:
            continue
        R = paired_reference(d, rung, g)
        for arm in arms:
            xs, ys = [], []
            for s in SENSORS:
                Rs = R[R["sensor"] == s]
                v, v0, t = vol(Rs, arm), Rs[f"ref_v_{arm}"].to_numpy(float), Rs["truth"].to_numpy(float)
                ok = np.isfinite(v) & np.isfinite(v0)
                if not ok.any():
                    continue
                ci = boot.index(Rs["category"].to_numpy()[ok])
                x, y = S.ape(v[ok], t[ok]), S.ape(v0[ok], t[ok])
                xsg, ysg = S.signed(v[ok], t[ok]), S.signed(v0[ok], t[ok])
                dm, lo, hi = S.diff_median_ci(boot, x, y, ci)
                sdm, slo, shi = S.diff_median_ci(boot, xsg, ysg, ci)
                out.append({"rung": rung, "gap": g, "arm": arm, "sensor": s, "n_pairs": int(ok.sum()), "score_gap": S.median(x), "score_ref": S.median(y), "change": dm, "change_lo": lo, "change_hi": hi,
                            "signed_gap": S.median(xsg), "signed_ref": S.median(ysg), "change_signed": sdm, "change_signed_lo": slo, "change_signed_hi": shi})
                xs.append((x, ci))
                ys.append((y, ci))
            if len(xs) == len(SENSORS):
                ch, lo, hi, mx, my = worse_change(boot, xs, ys)
                out.append({"rung": rung, "gap": g, "arm": arm, "sensor": "worse", "n_pairs": int(sum(len(x) for x, _ in xs)), "score_gap": mx, "score_ref": my, "change": ch, "change_lo": lo, "change_hi": hi,
                            "signed_gap": np.nan, "signed_ref": np.nan, "change_signed": np.nan, "change_signed_lo": np.nan, "change_signed_hi": np.nan})
    return pd.DataFrame(out)


def worst_case(d: pd.DataFrame, ns: pd.DataFrame, cat_of: dict, boot: S.Boot, rung: str, gaps, arms=ARMS) -> pd.DataFrame:
    """3.2 (iii): the score with every not-scannable cell of the gap counted as a row of infinite error (sensor by sensor, then the worse sensor)."""
    out = []
    for g in gaps:
        Dg = d[(d["rung"] == rung) & (d["gap"] == g)]
        nsg = ns[(ns["rung"] == rung) & (ns["gap"] == g)]
        if not len(nsg):
            continue
        for arm in arms:
            parts = []
            for s in SENSORS:
                a, _, ci, n, _ = arrays(Dg[Dg["sensor"] == s], arm, boot)
                extra = nsg[nsg["sensor"] == s]
                a2 = np.concatenate([a, np.full(len(extra), np.inf)])
                ci2 = np.concatenate([ci, boot.index([cat_of[sc] for sc in extra["scene"]])]) if len(extra) else ci
                m, lo, hi = S.median_ci(boot, a2, ci2)
                out.append({"rung": rung, "gap": g, "arm": arm, "sensor": s, "n_scored": n, "n_not_scannable": int(len(extra)), "score": m, "lo": lo, "hi": hi,
                            "median_ape_scannable_only": S.median(a)})
                parts.append((a2, ci2))
            w, lo, hi = worse(boot, parts)
            out.append({"rung": rung, "gap": g, "arm": arm, "sensor": "worse", "n_scored": int(sum(len(x) for x, _ in parts)), "n_not_scannable": int(len(nsg)), "score": w, "lo": lo, "hi": hi,
                        "median_ape_scannable_only": np.nan})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ what the shipped gate did, and the cells with few frames
GATE_PATHS = ("carve", "plane: fewer than 8 views", "plane: gap above 210", "plane: noise estimate outside its range", "other")


def gate_path(gate_used, why) -> str:
    """Which branch of the shipped gate a stock run took: the carve (gate on), or plane closing because of fewer than 8 views, a largest azimuth gap above 210 degrees, or a noise estimate outside its range."""
    if bool(gate_used):
        return "carve"
    w = str(why)
    if re.match(r"^\d+ views < 8$", w):
        return "plane: fewer than 8 views"
    if re.match(r"^largest azimuth gap \d+ deg > 210$", w):
        return "plane: gap above 210"
    if w.startswith("depth noise estimate"):
        return "plane: noise estimate outside its range"
    return "other"


def gate_paths(d: pd.DataFrame, rung: str = "B") -> pd.DataFrame:
    """Per nominal gap and sensor: the number of rows and how many took each branch of the shipped gate."""
    D = d[d["rung"] == rung].copy()
    D["path"] = [gate_path(u, w) for u, w in zip(D["gate_used"], D["gate_why"])]
    out = []
    for (g, s), Dg in D.groupby(["gap", "sensor"]):
        out.append({"rung": rung, "gap": int(g), "sensor": s, "rows": int(len(Dg)), **{p: int((Dg["path"] == p).sum()) for p in GATE_PATHS}})
    return pd.DataFrame(out)


def few_frames_scores(d: pd.DataFrame, boot: S.Boot, rung: str = "B", lo: int = MIN_FRAMES, hi: int = 7, arms=("gate", "carve", "plane", "bl075")) -> pd.DataFrame:
    """The cells with `lo` to `hi` kept frames (the '<n> views < 8' branch), per nominal gap, both sensors pooled (descriptive: a handful of rows): n, median APE and signed median with category-clustered intervals."""
    out = []
    D = d[(d["rung"] == rung) & (d["n_kept"] >= lo) & (d["n_kept"] <= hi)]
    for g, Dg in D.groupby("gap"):
        for arm in arms:
            a, sg, ci, n, _ = arrays(Dg, arm, boot)
            if n == 0:
                continue
            m, mlo, mhi = S.median_ci(boot, a, ci)
            sm, slo, shi = S.median_ci(boot, sg, ci)
            out.append({"rung": rung, "gap": int(g), "arm": arm, "n": n, "scenes": int(Dg["scene"].nunique()), "kept_min": int(Dg["n_kept"].min()), "kept_max": int(Dg["n_kept"].max()), "score": m, "score_lo": mlo, "score_hi": mhi,
                        "signed": sm, "signed_lo": slo, "signed_hi": shi})
    return pd.DataFrame(out)


def sigma_scores(d: pd.DataFrame, boot: S.Boot, rung_gaps=(("B", GAPS), ("NP", (0, 150)))) -> pd.DataFrame:
    """POST HOC (not declared in docs/COV_GAP.md section 3; added after the tables were read, descriptive): the depth-noise estimate of the stock run (`sigma_mm`, mm) per rung, nominal gap and sensor: median with the
    category-clustered interval, quartiles and n."""
    out = []
    for rung, gaps in rung_gaps:
        for g in gaps:
            for s in SENSORS:
                D = d[(d["rung"] == rung) & (d["gap"] == g) & (d["sensor"] == s)]
                x = D["sigma_mm"].to_numpy(float)
                ok = np.isfinite(x)
                if not ok.any():
                    continue
                ci = boot.index(D["category"].to_numpy()[ok])
                m, lo, hi = S.median_ci(boot, x[ok], ci)
                out.append({"rung": rung, "gap": g, "sensor": s, "n": int(ok.sum()), "score": m, "score_lo": lo, "score_hi": hi, "p25": float(np.percentile(x[ok], 25)), "p75": float(np.percentile(x[ok], 75))})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ axes: reported and actual gap bins
def bin_of(x: pd.Series) -> pd.Series:
    return pd.cut(x.astype(float), bins=list(BIN_EDGES), labels=list(BIN_LABELS), right=True, include_lowest=True).astype(str)


def axis_scores(d: pd.DataFrame, boot: S.Boot, axis: str, rung: str = "B", arms=ARMS) -> pd.DataFrame:
    """The scores of every arm on rows pooled over all gaps and placements of `rung`, binned by `axis` ('reported_gap_filled' or 'actual_gap_deg')."""
    D = d[d["rung"] == rung].copy()
    D["bin"] = bin_of(D[axis])
    out = []
    for b in BIN_LABELS:
        Db = D[D["bin"] == b]
        if not len(Db):
            continue
        for arm in arms:
            parts = []
            for s in SENSORS:
                Ds = Db[Db["sensor"] == s]
                a, sg, ci, n, nm = arrays(Ds, arm, boot)
                if n == 0:
                    continue
                m, lo, hi = S.median_ci(boot, a, ci)
                sm, slo, shi = S.median_ci(boot, sg, ci)
                out.append({"axis": axis, "bin": b, "arm": arm, "sensor": s, "n": n, "n_fallback": int(Ds["reported_is_fallback"].sum()) if axis == "reported_gap_filled" else 0, "score": m, "score_lo": lo, "score_hi": hi,
                            "signed": sm, "signed_lo": slo, "signed_hi": shi})
                parts.append((a, ci))
            if len(parts) == len(SENSORS):
                w, lo, hi = worse(boot, parts)
                out.append({"axis": axis, "bin": b, "arm": arm, "sensor": "worse", "n": int(sum(len(x) for x, _ in parts)), "n_fallback": 0, "score": w, "score_lo": lo, "score_hi": hi,
                            "signed": np.nan, "signed_lo": np.nan, "signed_hi": np.nan})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ G* (3.4)
def not_worse_run(s_carve: dict, s_bl: dict, gaps=GAPS, band: float = 0.0) -> dict:
    """The rule of 3.4 on {gap: score}: BL is not worse than the carve at G iff S_BL <= S_carve + band; G* = the largest gap such that it is not worse at every gap of the grid from 0 up to it.
    Labels: 'none' (the run covers the whole grid: no guard needed), 'below the grid' (worse already at gap 0), else the number."""
    nw = {g: bool(s_bl[g] <= s_carve[g] + band) for g in gaps}
    run_end = None
    for g in gaps:
        if nw[g]:
            run_end = g
        else:
            break
    if run_end == gaps[-1]:
        label, gs = "none", None
    elif run_end is None:
        label, gs = "below the grid", None
    else:
        label, gs = str(run_end), run_end
    return {"not_worse": nw, "gstar": gs, "label": label, "band": band,
            "ties": [g for g in gaps if abs(s_bl[g] - s_carve[g]) < TIE_PTS]}


def loco_procedure(d: pd.DataFrame, rung: str, g: int, band: float = BAND_PTS) -> dict:
    """3.4 (ii): the pooled leave-one-category-out score of 'the rule of 0.7 applied to {carve, BL|w0.75}' at gap g: for every held-out category the arm with the lower worse-sensor median APE on the other categories wins
    (within `band` points the forced carve); the winner's APE on the held-out rows is pooled; returns the pooled worse-sensor median and the number of folds each arm won."""
    D = d[(d["rung"] == rung) & (d["gap"] == g)]
    cats = sorted(D["category"].unique())
    A = {arm: {s: S.ape(vol(D[D["sensor"] == s], arm), D[D["sensor"] == s]["truth"].to_numpy(float)) for s in SENSORS} for arm in ("carve", "bl075")}
    cat_of = {s: D[D["sensor"] == s]["category"].to_numpy() for s in SENSORS}
    pooled = {s: [] for s in SENSORS}
    wins = {"carve": 0, "bl075": 0}
    for c in cats:
        sc = {}
        for arm in ("carve", "bl075"):
            sc[arm] = max(float(np.median(A[arm][s][cat_of[s] != c])) for s in SENSORS)
        win = "bl075" if sc["bl075"] < sc["carve"] - band else "carve"
        wins[win] += 1
        for s in SENSORS:
            pooled[s].append(A[win][s][cat_of[s] == c])
    meds = {s: float(np.median(np.concatenate(pooled[s]))) for s in SENSORS}
    return {"gap": g, "loco_worse_score": max(meds.values()), "per_sensor": meds, "folds_won_carve": wins["carve"], "folds_won_bl075": wins["bl075"], "folds": len(cats)}


def guard_on_real(real: pd.DataFrame, gstar: int | None, label: str) -> dict:
    """The guard evaluated on E-real as 0.5 declares: mean absolute signed error over all item rows of the real ablation, per estimator, and for the guarded arm (BL|w0.75 when the reported gap, the actual gap where none is printed,
    is at most G*, otherwise the forced carve) when G* is a number."""
    gap = real["reported_gap_deg"].where(real["reported_gap_deg"].notna(), real["actual_gap_deg"]).astype(float)
    res = {"n_rows": int(len(real)), "gstar_label": label, "mean_abs_error_pct": {k: float(np.mean(np.abs(real[f"err_{k}_pct"]))) for k in ("stock", "carve", "plane", "bl075", "bl05")}}
    if gstar is not None:
        err = np.where(gap.to_numpy() <= gstar, real["err_bl075_pct"].to_numpy(float), real["err_carve_pct"].to_numpy(float))
        res["guarded_mean_abs_error_pct"] = float(np.mean(np.abs(err)))
        res["rows_on_blend"] = int((gap.to_numpy() <= gstar).sum())
    return res


# ------------------------------------------------------------------------------------------------------------------------------ T0 gaps (3.5)
def t0_gap_distribution(d: pd.DataFrame) -> dict:
    """The reported gaps of the gap-0 rung-B rows: min, quartiles, median, max and the counts above each threshold, per sensor and pooled (rows with a printed gap), plus the rows without one."""
    D = d[(d["rung"] == "B") & (d["gap"] == 0)]
    out = {}
    for name, Ds in [("pooled", D)] + [(s, D[D["sensor"] == s]) for s in SENSORS]:
        r = Ds["reported_gap"].dropna().to_numpy(float)
        out[name] = {"rows": int(len(Ds)), "rows_without_reported_gap": int(Ds["reported_gap"].isna().sum()), "min": float(r.min()), "p25": float(np.percentile(r, 25)), "median": float(np.median(r)), "p75": float(np.percentile(r, 75)),
                     "max": float(r.max()), "above": {str(t): int((r > t).sum()) for t in (60, 90, 120, 150, 180, 210)}, "share_above": {str(t): float((r > t).mean()) for t in (60, 90, 120, 150, 180, 210)}}
    return out


def split_at_median(d: pd.DataFrame, boot: S.Boot, arms=ARMS) -> tuple[pd.DataFrame, float]:
    """The round-1 (gap 0, rung B) errors split at the median reported gap of the pooled rows (rows without a printed gap are left out and counted): rows at or below it against rows above it."""
    D = d[(d["rung"] == "B") & (d["gap"] == 0) & d["reported_gap"].notna()]
    med = float(np.median(D["reported_gap"]))
    out = []
    for half, Dh in (("at or below the median", D[D["reported_gap"] <= med]), ("above the median", D[D["reported_gap"] > med])):
        for arm in arms:
            parts = []
            for s in SENSORS:
                a, sg, ci, n, _ = arrays(Dh[Dh["sensor"] == s], arm, boot)
                if n == 0:
                    continue
                m, lo, hi = S.median_ci(boot, a, ci)
                sm, slo, shi = S.median_ci(boot, sg, ci)
                out.append({"half": half, "arm": arm, "sensor": s, "n": n, "score": m, "score_lo": lo, "score_hi": hi, "signed": sm, "signed_lo": slo, "signed_hi": shi})
                parts.append((a, ci))
            if len(parts) == len(SENSORS):
                w, lo, hi = worse(boot, parts)
                out.append({"half": half, "arm": arm, "sensor": "worse", "n": int(sum(len(x) for x, _ in parts)), "score": w, "score_lo": lo, "score_hi": hi, "signed": np.nan, "signed_lo": np.nan, "signed_hi": np.nan})
    return pd.DataFrame(out), med


def round1_identity(scores: pd.DataFrame, baseline: pd.DataFrame, tol: float = 1e-9) -> dict:
    """The gap-0 rung-B rows of the batch against the committed round-1 baseline table (rung B, GT masks, T0, stock knob set; estimator stock = gate): n, median APE with its interval, signed median with its interval, for the
    three estimators of round 1 and both sensors.  The intervals are the same draws (same seed and category list), so they must be equal as well."""
    ref = baseline[(baseline["masks"] == "gt") & (baseline["rung"] == "B") & (baseline["capture"] == "T0") & (baseline["knob"] == "stock")]
    pairs = [("score", "median_ape"), ("score_lo", "med_lo"), ("score_hi", "med_hi"), ("signed", "signed_median"), ("signed_lo", "sm_lo"), ("signed_hi", "sm_hi"), ("n", "n")]
    rows, worst = [], 0.0
    for arm, est in (("gate", "stock"), ("carve", "carve"), ("plane", "plane")):
        for s in SENSORS:
            a = scores[(scores["rung"] == "B") & (scores["gap"] == 0) & (scores["arm"] == arm) & (scores["sensor"] == s)]
            r = ref[(ref["estimator"] == est) & (ref["sensor"] == s)]
            if len(a) != 1 or len(r) != 1:
                rows.append({"arm": arm, "sensor": s, "missing": True})
                worst = float("inf")
                continue
            diffs = {mine: float(abs(float(a[mine].iloc[0]) - float(r[theirs].iloc[0]))) for mine, theirs in pairs}
            worst = max(worst, max(diffs.values()))
            rows.append({"arm": arm, "sensor": s, **diffs})
    return {"what": "gap-0 rung-B rows of cvg_sim against results/voldial/round1/tables/round1_baseline.csv (rung B, GT masks, T0, stock)", "tolerance": tol, "rows": rows, "max_abs_diff": worst, "status": "PASS" if worst <= tol else "STOP"}


# ------------------------------------------------------------------------------------------------------------------------------ markdown
def _c(m, lo=None, hi=None, nd=1, sign=False):
    if m is None or (isinstance(m, float) and not np.isfinite(m)):
        return "-"
    f = f"{{:+.{nd}f}}" if sign else f"{{:.{nd}f}}"
    s = f.format(m)
    return s if lo is None else f"{s} [{f.format(lo)}, {f.format(hi)}]"


def _lookup(df: pd.DataFrame, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    return q.iloc[0] if len(q) else None


def gap_table_md(scores: pd.DataFrame, changes: pd.DataFrame, rung: str, gaps) -> list[str]:
    L = []
    for arm in ARMS:
        L += ["", f"### {ARM_LABEL[arm]} (rung {rung})", "", "| gap G | n ip / v3b | not scannable ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score | change against gap 0 (paired) | paired reference score |",
              "|" + "---|" * 10]
        for g in gaps:
            si, sv, sw = (_lookup(scores, rung=rung, gap=g, arm=arm, sensor=s) for s in ("ip", "v3b", "worse"))
            if si is None or sv is None or sw is None:
                continue
            ch = _lookup(changes, rung=rung, gap=g, arm=arm, sensor="worse") if len(changes) else None
            L.append(f"| {g} | {int(si['n'])} / {int(sv['n'])} | {int(si['n_not_scannable'])} / {int(sv['n_not_scannable'])} | {_c(si['signed'], si['signed_lo'], si['signed_hi'], 1, True)} | "
                     f"{_c(sv['signed'], sv['signed_lo'], sv['signed_hi'], 1, True)} | {_c(si['score'], si['score_lo'], si['score_hi'])} | {_c(sv['score'], sv['score_lo'], sv['score_hi'])} | "
                     f"{_c(sw['score'], sw['score_lo'], sw['score_hi'])} | {'-' if ch is None else _c(ch['change'], ch['change_lo'], ch['change_hi'], 1, True)} | {'-' if ch is None else _c(ch['score_ref'])} |")
    return L


def axis_md(ax: pd.DataFrame, axis: str, title: str) -> list[str]:
    L = ["", f"### {title}", "", "| bin (degrees) | n ip / v3b (fallback) | " + " | ".join(f"{ARM_LABEL[a]}, worse-sensor score" for a in ARMS) + " |", "|" + "---|" * (2 + len(ARMS))]
    for b in BIN_LABELS:
        sub = ax[(ax["bin"] == b)]
        if not len(sub):
            continue
        ip, v3 = _lookup(sub, arm="gate", sensor="ip"), _lookup(sub, arm="gate", sensor="v3b")
        fb = "" if ip is None or v3 is None else f" ({int(ip['n_fallback'])} / {int(v3['n_fallback'])})" if axis == "reported_gap_filled" else ""
        cells = []
        for a in ARMS:
            w = _lookup(sub, arm=a, sensor="worse")
            cells.append("-" if w is None else _c(w["score"], w["score_lo"], w["score_hi"]))
        L.append(f"| {b} | {0 if ip is None else int(ip['n'])} / {0 if v3 is None else int(v3['n'])}{fb} | " + " | ".join(cells) + " |")
    return L


def to_markdown(res: dict) -> str:
    sc, ch, ns, nsc = res["scores_B"], res["changes_B"], res["not_scannable"], res["not_scannable_counts"]
    L = ["# E-sim: the volume estimators under a coverage gap (docs/COV_GAP.md sections 3 and 4)", "",
         "Written by `python -m eval.covgap_sim_stats tables` from `results/covgap/sim/inputs/cvg_sim_items_slim.csv` (the collected items of batch `cvg_sim`), `subsets.tsv` and the committed split file; nothing is typed in. "
         "46 DEV scenes of EASY-single at the standard capture T0 (24 frames), GT masks, both sensor models (ip, v3b), rung B unless a heading says NP; one row = (scene, sensor, nominal gap, placement); four placements per gap above 0, pooled. "
         "Intervals: 95 % category-clustered bootstrap, B = " + str(res["B"]) + ", seed " + str(res["seed"]) + ", the same draws everywhere; the category of a row is its scene's category in `results/voldial/easy_split_v2.tsv`. "
         "APE = 100 |V - truth| / truth, signed = 100 (V - truth) / truth; worse-sensor score = the larger of the two sensors' median APE (interval from the replicate-wise maximum); 'change' = the score at gap G minus the score of the gap-0 rows of the same "
         "(scene, sensor, placement) pairs (the paired reference), points; cells show value [95 % interval].", "",
         "## Cells that cannot be scanned (rule of docs/COV_GAP.md 3.2)", "",
         f"{res['not_scannable_summary']['error_cells']} error cells, all `ValueError('high <= 0')`, all subsets with at most {res['not_scannable_summary']['max_kept_among_errors']} kept frames; every rung-B subset with at most 3 kept frames "
         f"({res['not_scannable_summary']['rung_B_subsets_with_at_most_3_frames']}) is an error cell; {res['not_scannable_summary']['cells_present']} of {res['not_scannable_summary']['cells_expected']} cells present, none missing. Count per gap:", "",
         "| rung | gap G | sensor | not scannable | of cells |", "|---|---|---|---|---|"]
    for r in nsc:
        L.append(f"| {r['rung']} | {r['gap']} | {r['sensor']} | {r['not_scannable']} | {r['cells']} |")
    L += ["", "| rung | sensor | gap G | placement | scene | kept frames |", "|---|---|---|---|---|---|"]
    for r in ns.itertuples():
        L.append(f"| {r.rung} | {r.sensor} | {r.gap} | {r.placement} | {r.scene} | {r.n_kept} |")
    L += ["", "## Rung B: score per nominal gap and estimator"] + gap_table_md(sc, ch, "B", GAPS)
    L += ["", "## Rung B: the worst case for the gaps with not-scannable cells (every such cell counted as a row of infinite error)", "",
          "| gap G | estimator | scored ip / v3b | not scannable ip / v3b | worst-case median APE ip | worst-case median APE v3b | worst-case worse-sensor score | scannable-only median APE ip / v3b |", "|" + "---|" * 8]
    wc = res["worst_case_B"]
    for g in sorted(wc["gap"].unique()) if len(wc) else []:
        for arm in ARMS:
            i, v, w = (_lookup(wc, gap=g, arm=arm, sensor=s) for s in ("ip", "v3b", "worse"))
            L.append(f"| {g} | {ARM_LABEL[arm]} | {int(i['n_scored'])} / {int(v['n_scored'])} | {int(i['n_not_scannable'])} / {int(v['n_not_scannable'])} | {_c(i['score'], i['lo'], i['hi'])} | "
                     f"{_c(v['score'], v['lo'], v['hi'])} | {_c(w['score'], w['lo'], w['hi'])} | {_c(i['median_ape_scannable_only'])} / {_c(v['median_ape_scannable_only'])} |")
    L += ["", "## G* (docs/COV_GAP.md 3.4; reported, not used: A1 item 1)", "", "Worse-sensor scores of the two arms on the same rows, per nominal gap, the difference BL w=0.75 minus the forced carve (negative = the blend is better), and the pooled "
          "leave-one-category-out score of the procedure 'the rule of 0.7 applied to {carve, BL w=0.75}' (sensitivity ii).", "",
          "| gap G | forced carve | BL w=0.75 | BL minus carve | not worse (rule) | not worse (0.3 band) | LOCO procedure score | folds won by carve / BL (of categories) |", "|" + "---|" * 8]
    gs = res["gstar"]
    for g in GAPS:
        lp = gs["loco"][str(g)]
        L.append(f"| {g} | {gs['s_carve'][str(g)]:.2f} | {gs['s_bl'][str(g)]:.2f} | {gs['s_bl'][str(g)] - gs['s_carve'][str(g)]:+.2f}{' (tie)' if g in gs['primary']['ties'] else ''} | {'yes' if gs['primary']['not_worse'][str(g)] else 'no'} | "
                 f"{'yes' if gs['band']['not_worse'][str(g)] else 'no'} | {lp['loco_worse_score']:.2f} | {lp['folds_won_carve']} / {lp['folds_won_bl075']} (of {lp['folds']}) |")
    L += ["", f"**G* by the rule of 3.4 = {gs['primary']['label']}**; with the 0.3-point band (sensitivity i): {gs['band']['label']}.", ""]
    rb = gs["reported_bins"]
    if rb:
        L += ["Sensitivity iii: the same comparison on the reported-gap bins (all gaps and placements pooled):", "", "| reported gap bin | forced carve | BL w=0.75 | BL minus carve |", "|---|---|---|---|"]
        for b in rb:
            L.append(f"| {b['bin']} | {b['carve']:.2f} | {b['bl075']:.2f} | {b['bl075'] - b['carve']:+.2f} |")
        L.append("")
    if res.get("guard_real"):
        g = res["guard_real"]
        L += [f"The guard on E-real (docs/COV_GAP.md 0.5; mean absolute signed error over the {g['n_rows']} item rows of the real ablation, % of the weighed truth):", "",
              "| arm | mean absolute error (%) |", "|---|---|"]
        for k in ("stock", "carve", "plane", "bl075", "bl05"):
            L.append(f"| {ARM_LABEL['gate' if k == 'stock' else k]} | {g['mean_abs_error_pct'][k]:.2f} |")
        if "guarded_mean_abs_error_pct" in g:
            L.append(f"| guarded (BL w=0.75 up to G* = {g['gstar_label']}, else carve; {g['rows_on_blend']} rows on the blend) | {g['guarded_mean_abs_error_pct']:.2f} |")
        else:
            L.append(f"| guarded arm | not defined: G* = {g['gstar_label']} |")
        L.append("")
    L += ["## What the shipped gate did in rung B (the branch each stock run took)", "",
          "| gap G | sensor | rows | on the carve | plane: fewer than 8 views | plane: gap above 210 | plane: noise estimate outside its range |", "|" + "---|" * 7]
    for r in res["gate_paths"].itertuples(index=False):
        L.append(f"| {r.gap} | {r.sensor} | {r.rows} | {r[4]} | {r[5]} | {r[6]} | {r[7]} |")
    L += ["", "## The cells with 4 to 7 kept frames (the `<n> views < 8` branch; both sensors pooled, descriptive)", "",
          "| gap G | estimator | rows | kept frames min / max | median APE | median signed error |", "|---|---|---|---|---|---|"]
    for r in res["few_frames"].itertuples(index=False):
        L.append(f"| {r.gap} | {ARM_LABEL[r.arm]} | {r.n} | {r.kept_min} / {r.kept_max} | {_c(r.score, r.score_lo, r.score_hi)} | {_c(r.signed, r.signed_lo, r.signed_hi, 1, True)} |")
    L += ["", "## The reported and the actual gap as the axis (all gaps and placements of rung B pooled; docs/COV_GAP.md 3.3)"]
    L += axis_md(res["axis_reported"], "reported_gap_filled", "By the gap the pipeline reported (fallback: the actual gap where none is printed)")
    L += axis_md(res["axis_actual"], "actual_gap_deg", "By the actual gap of the kept frames")
    t = res["t0"]
    L += ["", "## The reported gaps of the T0 scans at gap 0 (the check of 0.6)", "",
          "| rows | rows without a printed gap | min | p25 | median | p75 | max | above 60 | above 90 | above 120 | above 150 | above 180 | above 210 |", "|" + "---|" * 13]
    for name in ("pooled", "ip", "v3b"):
        r = t["dist"][name]
        L.append(f"| {name} | {r['rows']} ({r['rows_without_reported_gap']} none) | {r['min']:.0f} | {r['p25']:.1f} | {r['median']:.1f} | {r['p75']:.1f} | {r['max']:.0f} | " + " | ".join(f"{r['above'][k]} ({100 * r['share_above'][k]:.0f} %)" for k in ("60", "90", "120", "150", "180", "210")) + " |")
    L += ["", f"Round-1 errors (gap 0, rung B) split at the median reported gap of the pooled rows, {t['median']:.1f} degrees:", "",
          "| half | estimator | n ip / v3b | median signed ip | median signed v3b | median APE ip | median APE v3b | worse-sensor score |", "|" + "---|" * 8]
    sp = t["split"]
    for half in ("at or below the median", "above the median"):
        for arm in ARMS:
            i, v, w = (_lookup(sp, half=half, arm=arm, sensor=s) for s in ("ip", "v3b", "worse"))
            if i is None or v is None or w is None:
                continue
            L.append(f"| {half} | {ARM_LABEL[arm]} | {int(i['n'])} / {int(v['n'])} | {_c(i['signed'], i['signed_lo'], i['signed_hi'], 1, True)} | {_c(v['signed'], v['signed_lo'], v['signed_hi'], 1, True)} | "
                     f"{_c(i['score'], i['score_lo'], i['score_hi'])} | {_c(v['score'], v['score_lo'], v['score_hi'])} | {_c(w['score'], w['score_lo'], w['score_hi'])} |")
    L += ["", "## The depth-noise estimate of the stock run by nominal gap (post hoc: not declared in docs/COV_GAP.md section 3, added after the tables were read; descriptive)", "",
          "Median of `sigma_mm` (mm) with the category-clustered interval; the estimate is made by the pipeline from the depth residuals of the views that remain.", "",
          "| rung | gap G | n ip / v3b | noise estimate ip (mm) | noise estimate v3b (mm) |", "|---|---|---|---|---|"]
    sg_ = res["sigma"]
    for rung, gaps in (("B", GAPS), ("NP", (0, 150))):
        for g in gaps:
            i, v = (_lookup(sg_, rung=rung, gap=g, sensor=s) for s in ("ip", "v3b"))
            if i is None or v is None:
                continue
            L.append(f"| {rung} | {g} | {int(i['n'])} / {int(v['n'])} | {_c(i['score'], i['score_lo'], i['score_hi'], 2)} | {_c(v['score'], v['score_lo'], v['score_hi'], 2)} |")
    L += ["", "## Rung NP (clean depth, ground-truth poses) at gap 0 and gap 150"] + gap_table_md(res["scores_NP"], res["changes_NP"], "NP", (0, 150))
    L += ["", f"The `ip` and `v3b` NP volumes of the same (scene, gap, placement) differ by at most {res['np_sensor_max_diff_ml']:.3g} mL over all arms.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------ driver
def ns_count_table(ns: pd.DataFrame, subsets: pd.DataFrame) -> list[dict]:
    """Not-scannable cells per rung, gap and sensor, with the number of cells of that rung, gap and sensor in the manifest."""
    sub = subsets.rename(columns={"gap_deg": "gap"})
    out = []
    for rung, gaps in (("B", (0, 60, 90, 120, 150, 180)), ("NP", (0, 150))):
        for g in gaps:
            for s in SENSORS:
                cells = int(((sub["sensor"] == s) & (sub["gap"] == g)).sum())
                out.append({"rung": rung, "gap": g, "sensor": s, "not_scannable": int(((ns["rung"] == rung) & (ns["gap"] == g) & (ns["sensor"] == s)).sum()), "cells": cells})
    return out


def run_tables(items: pd.DataFrame, subsets: pd.DataFrame, split_dev: pd.DataFrame, report: dict, real: pd.DataFrame | None, B: int = S.B_DEFAULT, seed: int = S.SEED, baseline: pd.DataFrame | None = None) -> dict:
    d, cnt = build_frame(items, subsets, split_dev)
    ns, ns_sum = not_scannable(report, subsets, d=d)
    ns_sum.update(cnt)
    cat_of = d.drop_duplicates("scene").set_index("scene")["category"].to_dict()
    boot = S.Boot(sorted(d["category"].unique()), B=B, seed=seed)
    nsc = ns_count_table(ns, subsets)
    nsd = {(r["rung"], r["sensor"], r["gap"]): r["not_scannable"] for r in nsc}
    res = {"B": B, "seed": seed, "n_categories": len(boot.cats), "not_scannable": ns, "not_scannable_counts": nsc, "not_scannable_summary": ns_sum, "frame": d}
    res["scores_B"] = gap_scores(d, boot, "B", GAPS, nsd)
    res["changes_B"] = gap_changes(d, boot, "B", GAPS)
    res["round1_identity"] = round1_identity(res["scores_B"], baseline) if baseline is not None else None
    res["worst_case_B"] = worst_case(d, ns, cat_of, boot, "B", (150, 180))
    res["gate_paths"] = gate_paths(d)
    res["sigma"] = sigma_scores(d, boot)
    res["few_frames"] = few_frames_scores(d, boot)
    res["scores_NP"] = gap_scores(d, boot, "NP", (0, 150), nsd)
    res["changes_NP"] = gap_changes(d, boot, "NP", (0, 150))
    res["axis_reported"] = axis_scores(d, boot, "reported_gap_filled")
    res["axis_actual"] = axis_scores(d, boot, "actual_gap_deg")
    w = res["scores_B"][res["scores_B"]["sensor"] == "worse"]
    s_carve = {int(g): float(w[(w["gap"] == g) & (w["arm"] == "carve")]["score"].iloc[0]) for g in GAPS}
    s_bl = {int(g): float(w[(w["gap"] == g) & (w["arm"] == "bl075")]["score"].iloc[0]) for g in GAPS}
    prim, band = not_worse_run(s_carve, s_bl), not_worse_run(s_carve, s_bl, band=BAND_PTS)
    rb = []
    ar = res["axis_reported"][res["axis_reported"]["sensor"] == "worse"]
    for b in BIN_LABELS:
        c, l = ar[(ar["bin"] == b) & (ar["arm"] == "carve")], ar[(ar["bin"] == b) & (ar["arm"] == "bl075")]
        if len(c) and len(l):
            rb.append({"bin": b, "carve": float(c["score"].iloc[0]), "bl075": float(l["score"].iloc[0]), "diff": float(l["score"].iloc[0]) - float(c["score"].iloc[0])})
    gstar = {"s_carve": {str(k): v for k, v in s_carve.items()}, "s_bl": {str(k): v for k, v in s_bl.items()}, "bl_minus_carve": {str(k): s_bl[k] - s_carve[k] for k in s_bl}, "primary": {**prim, "not_worse": {str(k): v for k, v in prim["not_worse"].items()}},
             "band": {**band, "not_worse": {str(k): v for k, v in band["not_worse"].items()}}, "loco": {str(g): loco_procedure(d, "B", g) for g in GAPS}, "reported_bins": rb}
    res["gstar"] = gstar
    res["guard_real"] = guard_on_real(real, prim["gstar"], prim["label"]) if real is not None else None
    dist = t0_gap_distribution(d)
    sp, med = split_at_median(d, boot)
    swc = sp[sp["sensor"] == "worse"]
    def half_score(half: str, arm: str) -> float:
        r = swc[(swc["half"] == half) & (swc["arm"] == arm)]
        return float(r["score"].iloc[0]) if len(r) else float("nan")
    split_diff = {a: half_score("above the median", a) - half_score("at or below the median", a) for a in ARMS}
    res["t0"] = {"dist": dist, "split": sp, "median": med, "split_diff": split_diff}
    npd = d[d["rung"] == "NP"]
    key = ["scene", "gap", "placement"]
    a, b = npd[npd["sensor"] == "ip"].set_index(key), npd[npd["sensor"] == "v3b"].set_index(key)
    j = a.index.intersection(b.index)
    res["np_sensor_max_diff_ml"] = float(max(np.nanmax(np.abs(a.loc[j, f"v_{x}"].to_numpy(float) - b.loc[j, f"v_{x}"].to_numpy(float))) for x in ARMS)) if len(j) else float("nan")
    return res


def write_outputs(res: dict, out: Path) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res["scores_B"].to_csv(out / "sim_gap_scores.csv", index=False)
    res["changes_B"].to_csv(out / "sim_gap_changes.csv", index=False)
    res["worst_case_B"].to_csv(out / "sim_worst_case.csv", index=False)
    res["gate_paths"].to_csv(out / "sim_gate_paths.csv", index=False)
    res["sigma"].to_csv(out / "sim_sigma.csv", index=False)
    res["few_frames"].to_csv(out / "sim_few_frames.csv", index=False)
    pd.concat([res["axis_reported"], res["axis_actual"]]).to_csv(out / "sim_axes.csv", index=False)
    pd.concat([res["scores_NP"].assign(kind="score"), res["changes_NP"].assign(kind="change")]).to_csv(out / "sim_np.csv", index=False)
    res["not_scannable"].to_csv(out / "sim_not_scannable.csv", index=False)
    t = res["t0"]
    t["split"].to_csv(out / "sim_t0_split.csv", index=False)
    (out / "sim_t0_gaps.json").write_text(json.dumps({"distribution": t["dist"], "median_reported_gap_pooled": t["median"], "worse_sensor_score_above_minus_at_or_below_median": t["split_diff"]}, indent=1))
    (out / "sim_gstar.json").write_text(json.dumps({**res["gstar"], "guard_real": res["guard_real"], "np_sensor_max_diff_ml": res["np_sensor_max_diff_ml"]}, indent=1))
    if res.get("round1_identity") is not None:
        (out / "sim_round1_check.json").write_text(json.dumps(res["round1_identity"], indent=1))
    (out / "sim_tables.md").write_text(to_markdown(res))
    import platform
    import scipy
    prov = {"env": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__}, "B": res["B"], "seed": res["seed"], "n_categories": res["n_categories"],
            "not_scannable_summary": res["not_scannable_summary"], "code_sha256": {f: CS.sha256_file(Path(__file__).with_name(f)) for f in ("covgap_subset.py", "covgap_sim_stats.py")},
            "inputs_sha256": {str(p): CS.sha256_file(p) for p in (SLIM, SUBSETS, REPORT, SPLIT, ROUND1, REAL) if Path(p).exists()}}
    (out / "provenance.json").write_text(json.dumps(prov, indent=1, default=str))


def load_results(out: Path = OUT, subsets: Path = SUBSETS) -> dict:
    """The `res` that `to_markdown` renders, rebuilt from the committed output files alone (no statistics are recomputed): used to show that sim_tables.md is exactly the rendering of the csv / json files."""
    out = Path(out)
    rd = lambda n: pd.read_csv(out / n, float_precision="round_trip")                    # noqa: E731
    prov = json.loads((out / "provenance.json").read_text())
    gst = json.loads((out / "sim_gstar.json").read_text())
    t0 = json.loads((out / "sim_t0_gaps.json").read_text())
    ax = rd("sim_axes.csv")
    npd = rd("sim_np.csv")
    ns = rd("sim_not_scannable.csv")
    sub = pd.read_csv(subsets, sep="\t")
    return {"B": prov["B"], "seed": prov["seed"], "not_scannable": ns, "not_scannable_counts": ns_count_table(ns, sub), "not_scannable_summary": prov["not_scannable_summary"],
            "scores_B": rd("sim_gap_scores.csv"), "changes_B": rd("sim_gap_changes.csv"), "worst_case_B": rd("sim_worst_case.csv"), "gate_paths": rd("sim_gate_paths.csv"), "few_frames": rd("sim_few_frames.csv"), "sigma": rd("sim_sigma.csv"),
            "scores_NP": npd[npd["kind"] == "score"].drop(columns=["kind"]).dropna(axis=1, how="all"), "changes_NP": npd[npd["kind"] == "change"].drop(columns=["kind"]).dropna(axis=1, how="all"),
            "axis_reported": ax[ax["axis"] == "reported_gap_filled"], "axis_actual": ax[ax["axis"] == "actual_gap_deg"],
            "gstar": {k: v for k, v in gst.items() if k not in ("guard_real", "np_sensor_max_diff_ml")}, "guard_real": gst["guard_real"], "np_sensor_max_diff_ml": gst["np_sensor_max_diff_ml"],
            "t0": {"dist": t0["distribution"], "median": t0["median_reported_gap_pooled"], "split": rd("sim_t0_split.csv"), "split_diff": t0["worse_sensor_score_above_minus_at_or_below_median"]}}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("export")
    e.add_argument("--full", type=Path, default=FULL)
    e.add_argument("--slim", type=Path, default=SLIM)
    t = sp.add_parser("tables")
    t.add_argument("--items", type=Path, default=SLIM)
    t.add_argument("--subsets", type=Path, default=SUBSETS)
    t.add_argument("--report", type=Path, default=REPORT)
    t.add_argument("--split", type=Path, default=SPLIT)
    t.add_argument("--real", type=Path, default=REAL)
    t.add_argument("--round1", type=Path, default=ROUND1)
    t.add_argument("--out", type=Path, default=OUT)
    t.add_argument("--B", type=int, default=S.B_DEFAULT)
    a = ap.parse_args(argv)
    if a.cmd == "export":
        print(export_slim(a.full, a.slim), "rows written to", a.slim)
        return
    res = run_tables(pd.read_csv(a.items), pd.read_csv(a.subsets, sep="\t"), load_split_dev(a.split), json.loads(a.report.read_text()), pd.read_csv(a.real) if a.real.exists() else None, B=a.B,
                     baseline=pd.read_csv(a.round1) if a.round1.exists() else None)
    write_outputs(res, a.out)
    g = res["gstar"]
    print("rows", res["not_scannable_summary"]["rows"], "error cells", res["not_scannable_summary"]["error_cells"], "G* =", g["primary"]["label"], "(0.3 band:", g["band"]["label"] + ")",
          "round-1 identity:", (res["round1_identity"] or {}).get("status"), (res["round1_identity"] or {}).get("max_abs_diff"))


if __name__ == "__main__":
    main()
