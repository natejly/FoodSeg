#!/usr/bin/env python3
"""fullplates_indep2_compare: the compare step of the independent re-derivation of stage 2 (docs/FULL_PLATES_CHAIN.md).

Written and run AFTER the commits 9cd31f8a (own numbers) and 38f7562b (own HOLD numbers); it is the first code that opens the committed result files of
stage 2 (results/fullplates/stage2/*) and it reads them as DATA only.  It compares number by number with

  * my committed files results/fullplates/indep_stage2/own_* (src = "own_file"), and
  * quantities that the own files do not hold (confidence intervals of single arms and strata, mean signed errors, counts of scenes / families, signed plate totals, the
    volume of the extras per arm, ...), computed here from my committed item tables with the functions of fullplates_indep2.py under the declared definitions (src = "compare_time").

Every compared value is one row of results/fullplates/indep_stage2/compare_numbers.csv.gz; the counts are in compare_summary.json.
Classes of a numeric pair: equal_1e-9 (|a - b| <= 1e-9 max(1, |a|, |b|)), equal_1e-6, equal_1e-3, different.  Text and flags: equal / different.  A pair that is empty on both sides
is counted apart (both_empty).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline" / "tools"))
import fullplates_indep2 as F  # noqa: E402  (my own tool: the same definitions; no code of the first worker)

S2 = REPO / "results/fullplates/stage2"
OWN = REPO / "results/fullplates/indep_stage2"
ARM_MAP = {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "BL25": "B25", "BL50": "B50"}
ARM_BACK = {v: k for k, v in ARM_MAP.items()}
ROOT_MAP = {"val": "val", "main": "main", "v3b_nom": "v3b"}
UNIT_ROOT = {"FIT_main": ("main", True), "FIT_v3b_nom": ("v3b", True), "VAL": ("val", None), "HOLD_main": ("main", False), "HOLD_v3b_nom": ("v3b", False)}
BAND_MAP = {"<10": (0.0, 10.0), "10-20": (10.0, 20.0), "20-40": (20.0, 40.0), "40-80": (40.0, 80.0), ">=80": (80.0, math.inf)}

REC: list[dict] = []


def isnull(x) -> bool:
    return x is None or (isinstance(x, (float, np.floating)) and math.isnan(x)) or (isinstance(x, str) and x == "nan")


def put(file: str, key: str, theirs, mine, src: str = "own_file") -> None:
    REC.append(dict(file=file, key=key, theirs=theirs, mine=mine, src=src))


def classify(t, m) -> tuple[str, float]:
    if isnull(t) and isnull(m):
        return "both_empty", 0.0
    if isnull(t) or isnull(m):
        return "different", float("nan")
    if isinstance(t, (bool, np.bool_)) or isinstance(m, (bool, np.bool_)):
        return ("equal" if bool(t) == bool(m) else "different"), (0.0 if bool(t) == bool(m) else 1.0)
    if isinstance(t, str) or isinstance(m, str):
        try:
            t, m = float(t), float(m)
        except (TypeError, ValueError):
            return ("equal" if str(t) == str(m) else "different"), (0.0 if str(t) == str(m) else 1.0)
    d = abs(float(t) - float(m))
    sc = max(1.0, abs(float(t)), abs(float(m)))
    if d <= 1e-9 * sc:
        return "equal_1e-9", d
    if d <= 1e-6 * sc:
        return "equal_1e-6", d
    if d <= 1e-3 * sc:
        return "equal_1e-3", d
    return "different", d


# ------------------------------------------------------------------------------------------------------------------------ my item tables (committed files)
def load_items() -> dict:
    parts = {}
    for root, files in (("val", ["own_joined_val.csv"]), ("main", ["own_joined_fit_main.csv", "own_hold_items_main.csv"]), ("v3b", ["own_joined_fit_v3b.csv", "own_hold_items_v3b.csv"])):
        dfs = []
        for f in files:
            d = pd.read_csv(OWN / f)
            d["hold"] = f.startswith("own_hold")
            dfs.append(d)
        d = pd.concat(dfs, ignore_index=True)
        d["cl_scene"] = d["scene"]
        d["cl_family"] = d["family"]
        for a in F.ARMS:
            d["sgn_" + a] = np.where(d["found"] == 1, 100 * (d["V_" + a] / d["V_g"] - 1), np.nan)
        parts[root] = d
    return parts


def unit_df(items: dict, unit: str) -> pd.DataFrame:
    root, fit = UNIT_ROOT[unit]
    d = items[root]
    if fit is None:
        return d
    return d[~d["hold"]] if fit else d[d["hold"]]


def stats_of(df: pd.DataFrame, arm: str) -> dict:
    ape = df["ape_" + arm].values
    f = df["found"].values == 1
    sg = 100 * (df["V_" + arm].values[f] / df["V_g"].values[f] - 1)
    return dict(n=len(df), n_found=int(f.sum()), n_missed=int((~f).sum()), median_ape=float(np.median(ape)), median_signed=float(np.median(sg)) if f.any() else float("nan"),
                mean_ape=float(ape.mean()), mean_signed=float(sg.mean()) if f.any() else float("nan"), mean_signed_missed_neg100=float(np.where(f, 100 * (df["V_" + arm].values / df["V_g"].values - 1), -100.0).mean()),
                p90_ape=float(np.percentile(ape, 90)), share_ape_le_10=float(np.mean(ape <= 10.0)), n_scenes=int(df["scene"].nunique()), n_families=int(df["family"].nunique()))


def boot_ci(df_unit: pd.DataFrame, df: pd.DataFrame, arm: str, ref: str | None, cluster: str, mode: str = "B", B: int = 10000) -> tuple[float, float]:
    """Percentile interval of the median APE of `arm` (minus that of `ref`) of the items `df` over resamples of clusters, the declared draws (default_rng(seed).integers(0, K, (B, K)),
    sorted labels).  mode "B": the clusters are those of the unit `df_unit` that `df` is a stratum of (K of the unit, the same draws for every stratum and arm; items outside the
    stratum are absent); mode "A": only the clusters present in `df` (my first reading at compare time)."""
    col = "cl_scene" if cluster == "scene" else "cl_family"
    seed = F.SEED_SCENE if cluster == "scene" else F.SEED_FAM
    bt = F.Boot(list(df_unit[col] if mode == "B" else df[col]), seed, B, True)
    W = bt.weights(df[col].values)
    x = F.Boot.wmedian(W, df["ape_" + arm].values)
    if ref is not None:
        x = x - F.Boot.wmedian(W, df["ape_" + ref].values)
    lo, hi = np.percentile(x[~np.isnan(x)], [2.5, 97.5])
    return float(lo), float(hi)


_CI_CACHE: dict = {}
OPEN: list[dict] = []          # the same interval ends under my first reading (mode A), kept apart from the main counts


def ci_cached(unit_key, df_unit, df, arm, ref, cluster, mode="B"):
    k = (unit_key, arm, ref, cluster, mode)
    if k not in _CI_CACHE:
        _CI_CACHE[k] = boot_ci(df_unit, df, arm, ref, cluster, mode)
    return _CI_CACHE[k]


# ------------------------------------------------------------------------------------------------------------------------ the sections
def sec_identity(OI: dict, O_nums: dict, items: dict, raw: F.Raw) -> None:
    J = json.load(open(S2 / "identity2.json"))
    f = "identity2.json"
    a1rows = pd.read_csv(OWN / "own_a1_rows.csv")
    for tr, mr in ROOT_MAP.items():
        t = J["roots"][tr]
        o = OI["roots"][mr]
        k = lambda s: f"{tr}.{s}"  # noqa: E731
        put(f, k("plates"), t["plates"], o["n_plates_published"])
        put(f, k("plates_left_out"), t["plates_left_out"], o["n_left_out"])
        put(f, k("left_out_share"), t["left_out_share"], o["share_left_out"])
        put(f, k("point1.found_items"), t["point1"]["found_items"], o["point1_found_on_stay"])
        put(f, k("point1.chain_row_passes"), t["point1"]["chain_row_passes"], o["point1_pass_on_stay"])
        put(f, k("point1.v_stock_equals_v_hat"), t["point1"]["v_stock_equals_v_hat"], o["point1_pass_on_stay"])
        put(f, k("point1.max_rel_diff"), t["point1"]["max_rel_diff"], o["point1_max_rel_diff_vstock_vhat"])
        put(f, k("point1.passed"), t["point1"]["passed"], o["point1_holds"])
        put(f, k("point2.joined.median_ape"), t["point2"]["joined"]["median_ape"], o["point2_median_ape_mine"])
        put(f, k("point2.joined.median_signed"), t["point2"]["joined"]["median_signed"], o["point2_signed_median_mine"])
        put(f, k("point2.published.median_ape"), t["point2"]["published"]["median_ape"], o["point2_median_ape_published"])
        put(f, k("point2.published.median_signed"), t["point2"]["published"]["median_signed"], o["point2_signed_median_published"])
        put(f, k("point2.joined.plate_total_median"), t["point2"]["joined"]["plate_total_median"], o["median_plate_total_mine"])
        put(f, k("point2.published.plate_total_median"), t["point2"]["published"]["plate_total_median"], o["median_plate_total_published"])
        put(f, k("point2.passed"), t["point2"]["passed"], o["point2_holds_1e9"])
        put(f, k("point3.plates"), t["point3"]["plates"], o["point3_n_plates"])
        put(f, k("point3.max_rel_diff"), t["point3"]["max_rel_diff"], o["point3_max_rel_diff"])
        put(f, k("point3.passed"), t["point3"]["passed"], o["point3_holds_1e6"])
        put(f, k("informational.absorbed_total"), t["informational"]["absorbed_total"], o["absorbed_total"])
        put(f, k("informational.extras_total"), t["informational"]["extras_total"], o["extras_total"])
        put(f, k("informational.extra_vol_share_max_abs_diff"), t["informational"]["extra_vol_share_max_abs_diff"], o["extra_share_R0_max_abs_diff_vs_published"])
        put(f, k("a1.rows"), t["a1"]["rows"], o["n_a1_rows"])
        put(f, k("a1.pass"), t["a1"]["pass"], o["n_a1_rows_pass"])
        put(f, k("a1.plates"), ",".join(t["a1"]["plates"]), ",".join(o["a1_plates"]), "own_file")
        x = a1rows[a1rows["root"] == mr]
        put(f, k("a1.plane_path"), t["a1"]["plane_path"], int((x["gate_path"] == "plane").sum()))
        put(f, k("a1.carve_path"), t["a1"]["carve_path"], int((x["gate_path"] == "carve").sum()))
        rows = set()
        for _, r in items[mr].iterrows():
            if r["found"] == 1:
                rows.add((r["scene"], int(r["row_item_i"])))
        put(f, k("a1.that_are_rows"), t["a1"]["that_are_rows"], int(sum((s, int(c)) in rows for s, c in zip(x["scene"], x["chain_item_id"]))))
        # statistics of the joined rows that the own files do not hold: missed share, share within 10, p90 (every item of the root)
        d = items[mr]
        put(f, k("point2.joined.missed_pct"), t["point2"]["joined"]["missed_pct"], 100.0 * float((d["found"] == 0).mean()), "compare_time")
        put(f, k("point2.joined.share_le_10_pct"), t["point2"]["joined"]["share_le_10_pct"], 100.0 * float((d["ape_R0"] <= 10.0).mean()), "compare_time")
        put(f, k("point2.joined.p90_ape"), t["point2"]["joined"]["p90_ape"], float(np.percentile(d["ape_R0"], 90)), "compare_time")
    put(f, "passed", J["passed"], not OI["stop_roots"])


def sec_rows_chain(items: dict, raw: F.Raw) -> None:
    f = "rows_chain.csv.gz"
    T = pd.read_csv(S2 / "rows_chain.csv.gz")
    slim = {r: raw.slim[raw.slim["celltag"] == F.ROOTS[r]["cell"]].set_index(["scene", "item_id"]) for r in F.ROOTS}
    put(f, "n_rows", len(T), sum(len(v) for v in items.values()))
    for tr, mr in ROOT_MAP.items():
        t = T[T["root"] == tr].set_index(["scene", "gid"])
        m = items[mr].set_index(["scene", "gid"])
        put(f, f"{tr}.n_rows", len(t), len(m))
        put(f, f"{tr}.same_keys", bool(set(t.index) == set(m.index)), True)
        common = t.index.intersection(m.index)
        t, m = t.loc[common], m.loc[common]
        sl = slim[mr]
        # per-column comparisons (one record per value)
        def col(name, theirs, mine, src="own_file"):
            for key, a, b in zip(common, theirs, mine):
                put(f, f"{tr}.{key[0]}.{key[1]}.{name}", a, b, src)
        col("found", t["found"].astype(int).values, m["found"].astype(int).values)
        tr_row = t["row_item"].fillna(-1).astype(int).values
        col("row_item", tr_row, m["row_item_i"].astype(int).values)
        col("V_g", t["V_g"].values, m["V_g"].values)
        col("family", t["family"].astype(str).values, m["family"].astype(str).values)
        col("hold", t["hold"].astype(int).values, (m["hold"].astype(int).values if mr != "val" else np.zeros(len(m), int)))
        col("in_slim", t["in_slim"].astype(int).values, m["has_stage1"].astype(int).values)
        bands = []
        for v in m["V_g"].values:
            for nm, (lo, hi) in BAND_MAP.items():
                if lo <= v < hi:
                    bands.append(nm)
                    break
        col("band", t["band"].astype(str).values, bands, "compare_time")
        fnd = m["found"].values == 1
        for nm_t, nm_m in (("v_stock", "V_R0"), ("v_carve", "V_CV"), ("v_plane", "V_C2")):
            tv_ = t[nm_t].values.astype(float)
            for key, a, b, ok in zip(common, tv_, m[nm_m].values, fnd):
                if ok:
                    put(f, f"{tr}.{key[0]}.{key[1]}.{nm_t}", a, b)
                else:
                    put(f, f"{tr}.{key[0]}.{key[1]}.{nm_t}_missed_is_empty", bool(isnull(a)), True)
        col("gate_path", t["gate_path"].astype(str).values, m["path"].astype(str).values)
        # true-mask columns: the stage-1 row of the item (cell of the root)
        for key in common:
            r_t = t.loc[key]
            if key in sl.index:
                s_ = sl.loc[key]
                put(f, f"{tr}.{key[0]}.{key[1]}.tm_true_vol_ml", r_t["tm_true_vol_ml"], float(s_["true_vol_ml"]), "compare_time")
                put(f, f"{tr}.{key[0]}.{key[1]}.tm_v_stock", r_t["tm_v_stock"], float(s_["dual_v_stock"]), "compare_time")
                put(f, f"{tr}.{key[0]}.{key[1]}.tm_v_carve", r_t["tm_v_carve"], float(s_["dual_v_carve"]), "compare_time")
                put(f, f"{tr}.{key[0]}.{key[1]}.tm_v_plane", r_t["tm_v_plane"], float(s_["dual_v_plane"]), "compare_time")
            else:
                put(f, f"{tr}.{key[0]}.{key[1]}.tm_true_vol_ml_empty_without_stage1_row", bool(isnull(r_t["tm_true_vol_ml"])), True, "compare_time")


def nonrow_frame(raw: F.Raw, items: dict) -> pd.DataFrame:
    rd = dict(F.DECLARED)
    out = []
    for r in F.ROOTS:
        tvv = F.tv_with_vols(raw.tv[r], rd)
        d = items[r]
        rows = set((s, int(c)) for s, c, ok in zip(d["scene"], d["row_item_i"], d["found"]) if ok == 1)
        nr = tvv[[(s, int(c)) not in rows for s, c in zip(tvv["scene"], tvv["chain_item_id"])]].copy()
        nr["root"] = r
        out.append(nr)
    return pd.concat(out, ignore_index=True)


def sec_nonrow(raw: F.Raw, items: dict) -> pd.DataFrame:
    f = "rows_chain_nonrow.csv.gz"
    T = pd.read_csv(S2 / f)
    M = nonrow_frame(raw, items)
    put(f, "n_rows", len(T), len(M), "compare_time")
    for tr, mr in ROOT_MAP.items():
        t = T[T["root"] == tr].set_index(["scene", "chain_item_id"])
        m = M[M["root"] == mr].set_index(["scene", "chain_item_id"])
        put(f, f"{tr}.n_rows", len(t), len(m), "compare_time")
        put(f, f"{tr}.same_keys", bool(set(t.index) == set(m.index)), True, "compare_time")
        common = t.index.intersection(m.index)
        for key in common:
            a, b = t.loc[key], m.loc[key]
            for nt, nm in (("v_stock", "V_R0"), ("v_carve", "V_CV"), ("v_plane", "V_C2")):
                put(f, f"{tr}.{key[0]}.{key[1]}.{nt}", a[nt], b[nm], "compare_time")
            put(f, f"{tr}.{key[0]}.{key[1]}.v_env", a["v_env"], b["v_env"], "compare_time")
            put(f, f"{tr}.{key[0]}.{key[1]}.a1", int(a["a1"]), int(b["a1"]), "compare_time")
            put(f, f"{tr}.{key[0]}.{key[1]}.gate_path", str(a["gate_path"]), str(b["gate_path"]), "compare_time")
    return M


def compare_stat_table(fname: str, T: pd.DataFrame, items: dict, stratum_col: str | None, unit_col: str = "unit", with_ci: bool = True, extra_filter=None) -> None:
    """One of cells2 / strata2_* / hold2_cells / hold2_band / hold2_path: statistics per unit (stratum) and arm."""
    for _, r in T.iterrows():
        unit = r[unit_col]
        arm = ARM_MAP[r["arm"]]
        df = unit_df(items, unit)
        key = f"{unit}"
        if stratum_col == "band":
            lo, hi = BAND_MAP[r["band"]]
            df = df[(df["V_g"] >= lo) & (df["V_g"] < hi)]
            key += f".band {r['band']}"
        elif stratum_col == "path":
            df = df[df["path"] == r["path"]]
            key += f".path {r['path']}"
        elif stratum_col == "missed":
            pm = unit_df(items, unit).groupby("scene")["found"].apply(lambda x: bool((x == 0).any()))
            flag = df["scene"].map(pm).fillna(False)
            want = r["plate_missed"] == "plate with a missed item"
            df = df[flag == want]
            key += f".{r['plate_missed']}"
        key += f".{r['arm']}"
        s = stats_of(df, arm)
        src = "compare_time"
        for c in ("n", "n_found", "n_missed", "n_scenes", "n_families", "median_ape", "median_signed", "mean_ape", "mean_signed", "p90_ape", "share_ape_le_10"):
            put(fname, f"{key}.{c}", r[c], s[c], src)
        ref = stats_of(df, "R0")
        put(fname, f"{key}.d_median_vs_R0", r["d_median_vs_R0"], s["median_ape"] - ref["median_ape"], src)
        if not with_ci:
            continue
        sval = {"band": r.get("band"), "path": r.get("path"), "missed": r.get("plate_missed")}.get(stratum_col) if stratum_col else None
        uk = (fname, unit, stratum_col, sval)
        dU = unit_df(items, unit)
        for cl, sfx in (("scene", "scn"), ("family", "fam")):
            specs = []
            if not isnull(r[f"ape_{sfx}_lo"]):
                specs.append(("ape_" + sfx, None))
            for refname, col in (("R0", "d_R0"), ("C2", "d_C2")):
                if not isnull(r[f"{col}_{sfx}_lo"]):
                    specs.append((f"{col}_{sfx}", ARM_MAP[refname]))
            for name, ref_arm in specs:
                lo, hi = ci_cached(uk, dU, df, arm, ref_arm, cl, "B")
                put(fname, f"{key}.{name}_lo", r[f"{name}_lo"], lo, src)
                put(fname, f"{key}.{name}_hi", r[f"{name}_hi"], hi, src)
                loA, hiA = ci_cached(uk, dU, df, arm, ref_arm, cl, "A")
                OPEN.append(dict(file=fname, key=f"{key}.{name}_lo", theirs=r[f"{name}_lo"], mine_reading_A=loA, mine_reading_B=lo))
                OPEN.append(dict(file=fname, key=f"{key}.{name}_hi", theirs=r[f"{name}_hi"], mine_reading_A=hiA, mine_reading_B=hi))
        for refname, col in (("R0", "d_R0"), ("C2", "d_C2")):
            if not isnull(r[col]):
                refs = stats_of(df, ARM_MAP[refname])
                put(fname, f"{key}.{col}", r[col], s["median_ape"] - refs["median_ape"], src)


def plate_frame(raw: F.Raw, items: dict, root: str) -> pd.DataFrame:
    """Per-plate totals of every arm over every kept item, recomputed from my committed item tables and the tv rows (signed totals and the volume of the extras added)."""
    rd = dict(F.DECLARED)
    tvv = F.tv_with_vols(raw.tv[root], rd)
    d = items[root]
    rows = set((s, int(c)) for s, c, ok in zip(d["scene"], d["row_item_i"], d["found"]) if ok == 1)
    tvv["is_row"] = [(s, int(c)) in rows for s, c in zip(tvv["scene"], tvv["chain_item_id"])]
    g = d.groupby("scene")
    out = pd.DataFrame({"vt_sum": g["V_g"].sum(), "n_scored": g.size(), "n_missed": g["found"].apply(lambda x: int((x == 0).sum()))})
    out["n_extras"] = tvv[~tvv["is_row"]].groupby("scene").size().reindex(out.index).fillna(0).astype(int)
    out["path"] = tvv.groupby("scene")["gate_path"].first()
    for a in F.ARMS:
        out[a + "_v"] = tvv.groupby("scene")["V_" + a].sum().reindex(out.index)
        out[a + "_extra_v"] = tvv[~tvv["is_row"]].groupby("scene")["V_" + a].sum().reindex(out.index).fillna(0.0)
        out[a + "_ape"] = 100 * np.abs(out[a + "_v"] / out["vt_sum"] - 1)
        out[a + "_signed"] = 100 * (out[a + "_v"] / out["vt_sum"] - 1)
    return out.reset_index()


def plate_ci(P: pd.DataFrame, grp: pd.DataFrame, arm: str, ref: str | None, mode: str = "B", B: int = 10000) -> tuple[float, float]:
    """Scene-cluster interval of the median per-plate total of `arm` (minus `ref`) over the plates of `grp`; mode "B": the draws of all plates of the unit `P`, mode "A": of the plates of `grp`."""
    bt = F.Boot(list(P["scene"] if mode == "B" else grp["scene"]), F.SEED_SCENE, B, True)
    W = bt.weights(grp["scene"].values)
    x = F.Boot.wmedian(W, grp[arm + "_ape"].values)
    if ref is not None:
        x = x - F.Boot.wmedian(W, grp[ref + "_ape"].values)
    lo, hi = np.percentile(x[~np.isnan(x)], [2.5, 97.5])
    return float(lo), float(hi)


def put_plate_cis(fname: str, key: str, r, P: pd.DataFrame, grp: pd.DataFrame, arm: str) -> None:
    specs = []
    if not isnull(r["ape_scn_lo"]):
        specs.append(("ape_scn", None))
    for refname, col in (("R0", "d_R0"), ("C2", "d_C2")):
        if not isnull(r[col]):
            specs.append((f"{col}_scn", ARM_MAP[refname]))
    for name, ref in specs:
        lo, hi = plate_ci(P, grp, arm, ref, "B")
        loA, hiA = plate_ci(P, grp, arm, ref, "A")
        put(fname, f"{key}.{name}_lo", r[f"{name}_lo"], lo, "compare_time")
        put(fname, f"{key}.{name}_hi", r[f"{name}_hi"], hi, "compare_time")
        OPEN.append(dict(file=fname, key=f"{key}.{name}_lo", theirs=r[f"{name}_lo"], mine_reading_A=loA, mine_reading_B=lo))
        OPEN.append(dict(file=fname, key=f"{key}.{name}_hi", theirs=r[f"{name}_hi"], mine_reading_A=hiA, mine_reading_B=hi))


def sec_plates(raw: F.Raw, items: dict, PF: dict) -> None:
    # plates2_val.csv (groups all / carve plates / plane plates; scene-cluster intervals over the plates of the group)
    f = "plates2_val.csv"
    T = pd.read_csv(S2 / f)
    P = PF["val"]
    for _, r in T.iterrows():
        arm = ARM_MAP[r["arm"]]
        grp = P if r["group"] == "all" else P[P["path"] == ("carve" if r["group"].startswith("carve") else "plane")]
        key = f"{r['group']}.{r['arm']}"
        ape = grp[arm + "_ape"].values
        put(f, key + ".n_plates", r["n_plates"], len(grp), "own_file" if r["group"] == "all" else "compare_time")
        put(f, key + ".median_ape", r["median_ape"], float(np.median(ape)), "own_file" if r["group"] == "all" else "compare_time")
        put(f, key + ".median_signed", r["median_signed"], float(np.median(grp[arm + "_signed"].values)), "compare_time")
        put(f, key + ".mean_ape", r["mean_ape"], float(np.mean(ape)), "compare_time")
        put_plate_cis(f, key, r, P, grp, arm)
        for refname, col in (("R0", "d_R0"), ("C2", "d_C2")):
            if not isnull(r[col]):
                rf = ARM_MAP[refname]
                put(f, key + f".{col}", r[col], float(np.median(ape) - np.median(grp[rf + "_ape"].values)), "compare_time")
    # the committed own per-plate file against my recomputation (a check of the compare-time code itself)
    own = pd.read_csv(OWN / "own_plates_val.csv").set_index("scene")
    Pv = P.set_index("scene")
    for a in F.ARMS:
        for sc_ in own.index:
            put("own_plates_val.csv (self-check of compare-time code)", f"{sc_}.{a}.tot", own.loc[sc_, "tot_" + a], Pv.loc[sc_, a + "_ape"], "compare_time")
    # extras2_val.csv
    f = "extras2_val.csv"
    T = pd.read_csv(S2 / f)
    own = pd.read_csv(OWN / "own_readouts_extras_val.csv").iloc[0]
    for _, r in T.iterrows():
        a = ARM_MAP[r["arm"]]
        key = r["arm"]
        put(f, key + ".plates", r["plates"], own["plates"])
        put(f, key + ".scored_items", r["scored_items"], own["scored"])
        put(f, key + ".missed_items", r["missed_items"], own["missed"])
        put(f, key + ".missed_share_pct", r["missed_share_pct"], 100 * own["missed_share"])
        put(f, key + ".extras", r["extras"], own["extras"])
        put(f, key + ".extras_per_plate", r["extras_per_plate"], own["extras_per_plate"])
        put(f, key + ".plates_with_an_extra", r["plates_with_an_extra"], own["plates_with_extras"])
        put(f, key + ".extra_vol_share_mean_pct", r["extra_vol_share_mean_pct"], 100 * own["extra_share_mean_" + a])
        put(f, key + ".extra_vol_share_pooled_pct", r["extra_vol_share_pooled_pct"], 100 * own["extra_share_pooled_" + a])
        put(f, key + ".plates_with_positive_total", r["plates_with_positive_total"], int((PF["val"][a + "_v"] > 0).sum()), "compare_time")


def sec_seeds() -> None:
    S = pd.read_csv(OWN / "own_seeds.csv")
    R = json.load(open(OWN / "own_rule.json"))
    for cl in ("family", "scene"):
        f = f"seeds2_{cl}.csv"
        T = pd.read_csv(S2 / f)
        for _, r in T.iterrows():
            m = S[(S["clusters"] == r["cluster"]) & (S["seed"] == r["seed"]) & (S["arm"] == r["arm"])].iloc[0]
            key = f"{r['seed']}.{r['arm']}"
            put(f, key + ".lo", r["lo"], m["lo"])
            put(f, key + ".hi", r["hi"], m["hi"])
            put(f, key + ".upper_below_0", bool(r["upper_below_0"]), bool(m["upper_below0"]))
            put(f, key + ".excludes_0", bool(r["excludes_0"]), bool(m["excludes0"]))
            put(f, key + ".lower_above_0", bool(r["lower_above_0"]), bool(m["lo"] > 0))
            # the point estimate of the difference: the same for every seed
            put(f, key + ".diff", r["diff"], R["cond1"][r["arm"]]["point"])


def sec_score(OI: dict, items: dict) -> None:
    f = "score2.json"
    J = json.load(open(S2 / f))
    N = pd.read_csv(OWN / "own_numbers.csv").set_index("key")["value"]
    I = pd.read_csv(OWN / "own_intervals.csv")
    nf = lambda k: float(N[k])  # noqa: E731
    c = J["counts"]
    put(f, "counts.plates_left_out", sum(c["plates_left_out"].values()), sum(OI["roots"][r]["n_left_out"] for r in OI["roots"]))
    put(f, "counts.hold_items.main", c["hold_items"]["main"], int(items["main"]["hold"].sum()), "compare_time")
    put(f, "counts.hold_items.v3b_nom", c["hold_items"]["v3b_nom"], int(items["v3b"]["hold"].sum()), "compare_time")
    put(f, "counts.fit_items.main", c["fit_items"]["main"], len(items["main"][~items["main"]["hold"]]), "compare_time")
    put(f, "counts.fit_items.v3b_nom", c["fit_items"]["v3b_nom"], len(items["v3b"][~items["v3b"]["hold"]]), "compare_time")
    put(f, "counts.val_items", c["val_items"], len(items["val"]), "compare_time")
    put(f, "counts.fit_plates.main", c["fit_plates"]["main"], items["main"][~items["main"]["hold"]]["scene"].nunique(), "compare_time")
    put(f, "counts.fit_families", c["fit_families"], items["main"][~items["main"]["hold"]]["family"].nunique(), "compare_time")
    put(f, "counts.val_plates", c["val_plates"], items["val"]["scene"].nunique(), "compare_time")
    put(f, "counts.val_families", c["val_families"], items["val"]["family"].nunique(), "compare_time")
    put(f, "counts.nonrow_val", c["nonrow_val"], int(OI["roots"]["val"]["extras_total"]))
    put(f, "counts.rows_all", c["rows_all"], sum(len(v) for v in items.values()), "compare_time")
    put(f, "counts.hold_families", ",".join(sorted(c["hold_families"])), ",".join(OI["hold_families"]))
    sensor_key = {"T2/ip": "main", "T2/v3b": "v3b"}
    for arm_t, arm_m in ARM_MAP.items():
        for tb, s in sensor_key.items():
            put(f, f"score.table_medians.{arm_t}.{tb}", J["score"]["table_medians"][arm_t][tb], nf(f"pe.{arm_m}.med_{s}"))
        put(f, f"score.score.{arm_t}", J["score"]["score"][arm_t], nf(f"pe.{arm_m}.score"))
    fit = {"main": items["main"][~items["main"]["hold"]], "v3b": items["v3b"][~items["v3b"]["hold"]]}
    # intervals of the scores and per-table medians (compare_time) and of the differences (own_intervals.csv where it holds the pair)
    for cl in ("family", "scene"):
        col = "cl_family" if cl == "family" else "cl_scene"
        seed = F.SEED_FAM if cl == "family" else F.SEED_SCENE
        labs = [x for s in F.SENSORS for x in fit[s][col]]
        bt = F.Boot(labs, seed, 10000, True)
        W = {s: bt.weights(fit[s][col].values) for s in F.SENSORS}
        bm = {a: {s: F.Boot.wmedian(W[s], fit[s]["ape_" + a].values) for s in F.SENSORS} for a in F.ARMS}
        sc = {a: np.maximum(bm[a]["main"], bm[a]["v3b"]) for a in F.ARMS}
        for arm_t, a in ARM_MAP.items():
            lo, hi = np.percentile(sc[a], [2.5, 97.5])
            put(f, f"score.score_ci.{cl}.{arm_t}.score", J["score"]["score_ci"][cl][arm_t]["score"], nf(f"pe.{a}.score"))
            put(f, f"score.score_ci.{cl}.{arm_t}.lo", J["score"]["score_ci"][cl][arm_t]["lo"], float(lo), "compare_time")
            put(f, f"score.score_ci.{cl}.{arm_t}.hi", J["score"]["score_ci"][cl][arm_t]["hi"], float(hi), "compare_time")
            for tb, s in sensor_key.items():
                lo, hi = np.percentile(bm[a][s], [2.5, 97.5])
                t_ = J["score"]["table_ci"][cl][arm_t][tb]
                put(f, f"score.table_ci.{cl}.{arm_t}.{tb}.median", t_["median"], nf(f"pe.{a}.med_{s}"))
                put(f, f"score.table_ci.{cl}.{arm_t}.{tb}.lo", t_["lo"], float(lo), "compare_time")
                put(f, f"score.table_ci.{cl}.{arm_t}.{tb}.hi", t_["hi"], float(hi), "compare_time")
        for pair, d_ in J["score"]["diff"][cl].items():
            a, b = [ARM_MAP[x] for x in pair.split("-")]
            x = sc[a] - sc[b]
            lo, hi = np.percentile(x, [2.5, 97.5])
            pe_a, pe_b = nf(f"pe.{a}.score"), nf(f"pe.{b}.score")
            put(f, f"score.diff.{cl}.{pair}.diff", d_["diff"], pe_a - pe_b)
            put(f, f"score.diff.{cl}.{pair}.lo", d_["lo"], float(lo), "compare_time")
            put(f, f"score.diff.{cl}.{pair}.hi", d_["hi"], float(hi), "compare_time")
            # where my committed interval table holds the pair (or its negative), compare with it too
            row = I[(I["clusters"] == cl) & (I["stat"] == "score") & (I["arm"] == a) & (I["ref"] == b)]
            if len(row):
                put(f, f"score.diff.{cl}.{pair}.lo[own_intervals]", d_["lo"], row["lo"].iloc[0])
                put(f, f"score.diff.{cl}.{pair}.hi[own_intervals]", d_["hi"], row["hi"].iloc[0])
            else:
                row = I[(I["clusters"] == cl) & (I["stat"] == "score") & (I["arm"] == b) & (I["ref"] == a)]
                if len(row):
                    put(f, f"score.diff.{cl}.{pair}.lo[own_intervals, negated]", d_["lo"], -row["hi"].iloc[0])
                    put(f, f"score.diff.{cl}.{pair}.hi[own_intervals, negated]", d_["hi"], -row["lo"].iloc[0])
    # roots
    for tr, s_ in (("main", "main"), ("v3b_nom", "v3b")):
        t = J["roots"][tr]
        df = fit[s_]
        put(f, f"roots.{tr}.n", t["n"], len(df), "compare_time")
        put(f, f"roots.{tr}.n_found", t["n_found"], int((df["found"] == 1).sum()), "compare_time")
        put(f, f"roots.{tr}.n_missed", t["n_missed"], int((df["found"] == 0).sum()), "compare_time")
        put(f, f"roots.{tr}.plates", t["plates"], df["scene"].nunique(), "compare_time")
        put(f, f"roots.{tr}.families", t["families"], df["family"].nunique(), "compare_time")
        big = df[df["V_g"] >= 80]
        small = df[df["V_g"] < 10]
        put(f, f"roots.{tr}.big.n", t["big"]["n"], len(big), "compare_time")
        put(f, f"roots.{tr}.small.n", t["small"]["n"], len(small), "compare_time")
        for arm_t, a in ARM_MAP.items():
            put(f, f"roots.{tr}.median_ape.{arm_t}", t["median_ape"][arm_t], nf(f"pe.{a}.med_{s_}"))
            put(f, f"roots.{tr}.median_signed.{arm_t}", t["median_signed"][arm_t], nf(f"pe.{a}.sgn_{s_}"))
            put(f, f"roots.{tr}.big.{arm_t}", t["big"][arm_t], nf(f"pe.{a}.med80_{s_}"))
            put(f, f"roots.{tr}.small.{arm_t}", t["small"][arm_t], float(np.median(small["ape_" + a])), "compare_time")
    # validation
    v = items["val"]
    for arm_t, a in ARM_MAP.items():
        st = J["val"]["stats"][arm_t]
        s = stats_of(v, a)
        for k, mk in (("n", "n"), ("n_found", "n_found"), ("median_ape", "median_ape"), ("median_signed", "median_signed"), ("mean_ape", "mean_ape"), ("p90_ape", "p90_ape"), ("share_ape_le_10", "share_ape_le_10")):
            put(f, f"val.stats.{arm_t}.{k}", st[k], s[mk], "compare_time")
        put(f, f"val.stats.{arm_t}.median_ape[own_numbers]", st["median_ape"], nf(f"val.all.{a}.median_ape"))
        put(f, f"val.plate.{arm_t}.median_ape", J["val"]["plate"][arm_t]["median_ape"], nf(f"val.plate_total.{a}.median"))
    P = PF_GLOBAL["val"]
    for arm_t, a in ARM_MAP.items():
        put(f, f"val.plate.{arm_t}.median_signed", J["val"]["plate"][arm_t]["median_signed"], float(np.median(P[a + "_signed"])), "compare_time")
        put(f, f"val.plate.{arm_t}.mean_ape", J["val"]["plate"][arm_t]["mean_ape"], float(np.mean(P[a + "_ape"])), "compare_time")
    # validation without the plate of amendment A1 (s992241)
    w = J["val"]["without_a1_plate"]
    v2 = v[v["scene"] != "s992241"]
    P2 = P[P["scene"] != "s992241"]
    put(f, "val.without_a1_plate.n_items", w["n_items"], len(v2), "compare_time")
    put(f, "val.without_a1_plate.plates", w["plates"], v2["scene"].nunique(), "compare_time")
    for arm_t, a in ARM_MAP.items():
        s = stats_of(v2, a)
        for k, mk in (("n", "n"), ("median_ape", "median_ape"), ("median_signed", "median_signed"), ("mean_ape", "mean_ape"), ("p90_ape", "p90_ape"), ("share_ape_le_10", "share_ape_le_10")):
            put(f, f"val.without_a1_plate.stats.{arm_t}.{k}", w["stats"][arm_t][k], s[mk], "compare_time")
        put(f, f"val.without_a1_plate.plate_median_ape.{arm_t}", w["plate_median_ape"][arm_t], float(np.median(P2[a + "_ape"])), "compare_time")
    # b: chain against true masks on the FIT items (every item with a stage-1 row, missed = 100), validation all
    cp2 = pd.read_csv(OWN / "own_hold_cost_fit_p2.csv")
    for tr, mr in (("val", "val"), ("main", "main"), ("v3b_nom", "v3b")):
        for arm_t in ("R0", "CV", "C2", "C1"):
            a = ARM_MAP[arm_t]
            x = cp2[(cp2["root"] == mr) & (cp2["stratum"] == "all") & (cp2["arm"] == a)].iloc[0]
            b = J["b"][tr][arm_t]
            put(f, f"b.{tr}.{arm_t}.n", b["n"], x["n"])
            put(f, f"b.{tr}.{arm_t}.chain", b["chain"], x["median_chain"])
            put(f, f"b.{tr}.{arm_t}.true", b["true"], x["median_true"])
            put(f, f"b.{tr}.{arm_t}.diff", b["diff"], x["diff_of_medians"])


def sec_cost() -> None:
    for fname, own, hold_pop in (("cost2.csv", "own_cost_fit.csv", None),):
        T = pd.read_csv(S2 / fname)
        BM = {"<10": "band 0-10", "10-20": "band 10-20", "20-40": "band 20-40", "40-80": "band 40-80", ">=80": "band 80-inf", "all": "all"}
        if own:
            M = pd.read_csv(OWN / own)
        else:
            M = None
        for _, r in T.iterrows():
            a = ARM_MAP[r["arm"]]
            key = f"{r['root']}.{r['band']}.{r['arm']}"
            mr = ROOT_MAP[r["root"]]
            if M is not None:
                x = M[(M["root"] == mr) & (M["stratum"] == BM[r["band"]]) & (M["arm"] == a)]
            else:
                x = None
            if x is not None and len(x):
                x = x.iloc[0]
                put(fname, key + ".n", r["n"], x["n"])
                put(fname, key + ".median_ape_chain", r["median_ape_chain"], x["median_chain"])
                put(fname, key + ".median_ape_true", r["median_ape_true"], x["median_true"])
                put(fname, key + ".diff_of_medians", r["diff_of_medians"], x["diff_of_medians"])
                put(fname, key + ".median_of_paired_diffs", r["median_of_paired_diffs"], x["median_of_diffs"])
            else:
                put(fname, key + ".has_counterpart_in_own_file", False, True)


def sec_cost_hold(items: dict, raw: F.Raw) -> None:
    """hold2_cost.csv: chain against true masks on the found HOLD items that have a stage-1 row (my table for it is computed here from the committed HOLD item file)."""
    fname = "hold2_cost.csv"
    T = pd.read_csv(S2 / fname)
    BMAP = {"<10": (0.0, 10.0), "10-20": (10.0, 20.0), "20-40": (20.0, 40.0), "40-80": (40.0, 80.0), ">=80": (80.0, math.inf), "all": (0.0, math.inf)}
    for root in ("main", "v3b"):
        tm = F.true_mask_frame(raw, root)
        d = items[root]
        d = d[d["hold"] & (d["found"] == 1) & d["has_stage1"]].merge(tm, on=["scene", "gid"], how="inner")
        for _, r in T[T["root"] == ("main" if root == "main" else "v3b_nom")].iterrows():
            a = ARM_MAP[r["arm"]]
            lo, hi = BMAP[r["band"]]
            s = d[(d["V_g"] >= lo) & (d["V_g"] < hi)]
            key = f"{r['root']}.{r['band']}.{r['arm']}"
            put(fname, key + ".n", r["n"], len(s), "compare_time")
            put(fname, key + ".median_ape_chain", r["median_ape_chain"], float(np.median(s["ape_" + a])), "compare_time")
            put(fname, key + ".median_ape_true", r["median_ape_true"], float(np.median(s["tm_ape_" + a])), "compare_time")
            put(fname, key + ".diff_of_medians", r["diff_of_medians"], float(np.median(s["ape_" + a]) - np.median(s["tm_ape_" + a])), "compare_time")
            put(fname, key + ".median_of_paired_diffs", r["median_of_paired_diffs"], float(np.median(s["ape_" + a] - s["tm_ape_" + a])), "compare_time")
            put(fname, key + ".share_chain_worse", r["share_chain_worse"], float(np.mean((s["ape_" + a] - s["tm_ape_" + a]) > 1e-9)), "compare_time")


def sec_cost_extra_cols(items: dict, raw: F.Raw) -> None:
    """cost2.csv columns that my cost table does not hold: share_chain_worse (APE of the chain larger than the true-mask APE by more than 1e-9) and the intervals of the difference of
    medians (scene / family clusters of the root's cell of FIT found items with a stage-1 row; mode B = the unit's draws, mode A = the clusters present in the band)."""
    fname = "cost2.csv"
    T = pd.read_csv(S2 / fname)
    BMAP = {"<10": (0.0, 10.0), "10-20": (10.0, 20.0), "20-40": (20.0, 40.0), "40-80": (40.0, 80.0), ">=80": (80.0, math.inf), "all": (0.0, math.inf)}
    for root in ("val", "main", "v3b"):
        tm = F.true_mask_frame(raw, root)
        d0 = items[root]
        d0 = d0[(~d0["hold"]) & (d0["found"] == 1) & d0["has_stage1"]].merge(tm, on=["scene", "gid"], how="inner")
        for _, r in T[T["root"] == ("v3b_nom" if root == "v3b" else root)].iterrows():
            a = ARM_MAP[r["arm"]]
            lo, hi = BMAP[r["band"]]
            s = d0[(d0["V_g"] >= lo) & (d0["V_g"] < hi)]
            key = f"{r['root']}.{r['band']}.{r['arm']}"
            put(fname, key + ".share_chain_worse", r["share_chain_worse"], float(np.mean((s["ape_" + a] - s["tm_ape_" + a]) > 1e-9)), "compare_time")
            for cl, sfx in (("scene", "scn"), ("family", "fam")):
                col = "cl_scene" if cl == "scene" else "cl_family"
                seed = F.SEED_SCENE if cl == "scene" else F.SEED_FAM
                if len(s) == 0:
                    continue
                res = {}
                for mode in ("B", "A"):
                    bt = F.Boot(list(d0[col] if mode == "B" else s[col]), seed, 10000, True)
                    W = bt.weights(s[col].values)
                    x = F.Boot.wmedian(W, s["ape_" + a].values) - F.Boot.wmedian(W, s["tm_ape_" + a].values)
                    res[mode] = np.percentile(x[~np.isnan(x)], [2.5, 97.5])
                put(fname, f"{key}.diff_{sfx}_lo", r[f"diff_{sfx}_lo"], float(res["B"][0]), "compare_time")
                put(fname, f"{key}.diff_{sfx}_hi", r[f"diff_{sfx}_hi"], float(res["B"][1]), "compare_time")
                OPEN.append(dict(file=fname, key=f"{key}.diff_{sfx}_lo", theirs=r[f"diff_{sfx}_lo"], mine_reading_A=float(res["A"][0]), mine_reading_B=float(res["B"][0])))
                OPEN.append(dict(file=fname, key=f"{key}.diff_{sfx}_hi", theirs=r[f"diff_{sfx}_hi"], mine_reading_A=float(res["A"][1]), mine_reading_B=float(res["B"][1])))


def sec_decision(OI: dict) -> None:
    f = "decision2.json"
    J = json.load(open(S2 / f))
    R = json.load(open(OWN / "own_rule.json"))
    E = json.load(open(OWN / "own_expectations.json"))
    Eb = json.load(open(OWN / "own_hold_expectation_b_variants.json"))
    S = pd.read_csv(OWN / "own_seeds.csv")
    for a in ("C1", "C2"):
        t, m = J["rules"][a], R["rule"][a]
        put(f, f"{a}.cond1.diff", t["cond1"]["diff"], m["c1"]["value"])
        put(f, f"{a}.cond1.lo", t["cond1"]["lo"], m["c1"]["lo"])
        put(f, f"{a}.cond1.hi", t["cond1"]["hi"], m["c1"]["hi"])
        put(f, f"{a}.cond1.margin", t["cond1"]["margin"], m["c1"]["margin"])
        put(f, f"{a}.cond1.pass", t["cond1"]["pass"], m["c1"]["passed"])
        put(f, f"{a}.cond2.diff", t["cond2"]["diff"], m["c2"]["value"])
        put(f, f"{a}.cond2.margin", t["cond2"]["margin"], m["c2"]["margin"])
        put(f, f"{a}.cond2.pass", t["cond2"]["pass"], m["c2"]["passed"])
        pe = R["point_estimates"]
        put(f, f"{a}.cond2.x", t["cond2"]["x"], pe[a]["val_med"])
        put(f, f"{a}.cond2.r0", t["cond2"]["r0"], pe["R0"]["val_med"])
        for tr, s in (("main", "main"), ("v3b_nom", "v3b")):
            put(f, f"{a}.cond3.{tr}.diff", t["cond3"][tr]["diff"], m["c3"]["value"][s])
            put(f, f"{a}.cond3.{tr}.x", t["cond3"][tr]["x"], pe[a]["med80_" + s])
            put(f, f"{a}.cond3.{tr}.r0", t["cond3"][tr]["r0"], pe["R0"]["med80_" + s])
            put(f, f"{a}.cond3.{tr}.margin", t["cond3"][tr]["margin"], 1.0 - m["c3"]["value"][s])
            put(f, f"{a}.cond3.{tr}.pass", t["cond3"][tr]["pass"], bool(m["c3"]["value"][s] <= 1.0 + 1e-9))
            put(f, f"{a}.cond4.{tr}.signed_x", t["cond4"][tr]["signed_x"], pe[a]["sgn_" + s])
            put(f, f"{a}.cond4.{tr}.signed_r0", t["cond4"][tr]["signed_r0"], pe["R0"]["sgn_" + s])
            put(f, f"{a}.cond4.{tr}.margin", t["cond4"][tr]["margin"], abs(pe["R0"]["sgn_" + s]) - abs(pe[a]["sgn_" + s]))
            put(f, f"{a}.cond4.{tr}.pass", t["cond4"][tr]["pass"], m["c4"]["per_sensor_pass"][s])
        put(f, f"{a}.cond3.margin", t["cond3"]["margin"], m["c3"]["margin"])
        put(f, f"{a}.cond3.pass", t["cond3"]["pass"], m["c3"]["passed"])
        put(f, f"{a}.cond4.margin", t["cond4"]["margin"], m["c4"]["margin"])
        put(f, f"{a}.cond4.pass", t["cond4"]["pass"], m["c4"]["passed"])
        put(f, f"{a}.cond5.diff", t["cond5"]["diff"], m["c5"]["value"])
        put(f, f"{a}.cond5.x", t["cond5"]["x"], pe[a]["val_plate_stat"])
        put(f, f"{a}.cond5.r0", t["cond5"]["r0"], pe["R0"]["val_plate_stat"])
        put(f, f"{a}.cond5.margin", t["cond5"]["margin"], m["c5"]["margin"])
        put(f, f"{a}.cond5.pass", t["cond5"]["pass"], m["c5"]["passed"])
        put(f, f"{a}.holds", t["holds"], m["holds"])
        put(f, f"{a}.failing", ",".join(str(x) for x in t["failing"]), ",".join(k[1] for k in m["fail"]))
    for cl in ("family", "scene"):
        for a in ("C1", "C2"):
            t = J["seeds_100"][cl][a]
            g = S[(S["clusters"] == cl) & (S["arm"] == a)]
            put(f, f"seeds_100.{cl}.{a}.n_seeds", t["n_seeds"], len(g))
            put(f, f"seeds_100.{cl}.{a}.upper_below_0", t["upper_below_0"], int(g["upper_below0"].sum()))
            put(f, f"seeds_100.{cl}.{a}.lower_above_0", t["lower_above_0"], int((g["lo"] > 0).sum()))
            put(f, f"seeds_100.{cl}.{a}.excludes_0", t["excludes_0"], int(g["excludes0"].sum()))
            put(f, f"seeds_100.{cl}.{a}.straddles_0", t["straddles_0"], int((~g["excludes0"]).sum()))
            put(f, f"seeds_100.{cl}.{a}.hi_min", t["hi_min"], float(g["hi"].min()))
            put(f, f"seeds_100.{cl}.{a}.hi_max", t["hi_max"], float(g["hi"].max()))
            put(f, f"seeds_100.{cl}.{a}.lo_min", t["lo_min"], float(g["lo"].min()))
            put(f, f"seeds_100.{cl}.{a}.lo_max", t["lo_max"], float(g["lo"].max()))
    # expectations
    mine = {"a": E["a"]["passes"], "b": Eb["p2_fit"]["passes"], "c": E["c"]["passes"], "d": E["d"]["passes"], "e": E["e"]["passes"]}
    for e in J["expectations"]:
        put(f, f"expectation.{e['id']}.held", bool(e["held"]), bool(mine[e["id"]]), "own_file" if e["id"] != "b" else "own_file (b: the FIT population with missed = 100, own_hold_expectation_b_variants.json p2_fit)")


def sec_hold(items: dict, raw: F.Raw, PF: dict) -> None:
    HJ = json.load(open(S2 / "hold2.json"))
    f = "hold2.json"
    N = pd.read_csv(OWN / "own_hold_numbers.csv").set_index("key")["value"]
    nf = lambda k: float(N[k])  # noqa: E731
    put(f, "n_hold_items.main", HJ["n_hold_items"]["main"], int(items["main"]["hold"].sum()), "compare_time")
    put(f, "n_hold_items.v3b_nom", HJ["n_hold_items"]["v3b_nom"], int(items["v3b"]["hold"].sum()), "compare_time")
    put(f, "n_hold_found.main", HJ["n_hold_found"]["main"], int(nf("hold_main.all.R0.n_found")))
    put(f, "n_hold_found.v3b_nom", HJ["n_hold_found"]["v3b_nom"], int(nf("hold_v3b.all.R0.n_found")))
    put(f, "sealed_plates.main", HJ["sealed_plates"]["main"], len(PF["main"]), "compare_time")
    put(f, "sealed_plates.v3b_nom", HJ["sealed_plates"]["v3b_nom"], len(PF["v3b"]), "compare_time")
    sensor_key = {"T2/ip": "main", "T2/v3b": "v3b"}
    for arm_t, a in ARM_MAP.items():
        for tb, s in sensor_key.items():
            put(f, f"score.table_medians.{arm_t}.{tb}", HJ["score"]["table_medians"][arm_t][tb], nf(f"hold_{s}.all.{a}.median_ape"))
        put(f, f"score.score.{arm_t}", HJ["score"]["score"][arm_t], max(nf(f"hold_main.all.{a}.median_ape"), nf(f"hold_v3b.all.{a}.median_ape")))
        for tr, s in (("main", "main"), ("v3b_nom", "v3b")):
            put(f, f"roots.{tr}.median_ape.{arm_t}", HJ["roots"][tr]["median_ape"][arm_t], nf(f"hold_{s}.all.{a}.median_ape"))
            put(f, f"roots.{tr}.median_signed.{arm_t}", HJ["roots"][tr]["median_signed"][arm_t], nf(f"hold_{s}.all.{a}.signed_median"))
    # intervals of the HOLD scores and differences (compare_time)
    hold = {"main": items["main"][items["main"]["hold"]], "v3b": items["v3b"][items["v3b"]["hold"]]}
    for cl in ("family", "scene"):
        col = "cl_family" if cl == "family" else "cl_scene"
        seed = F.SEED_FAM if cl == "family" else F.SEED_SCENE
        labs = [x for s in F.SENSORS for x in hold[s][col]]
        bt = F.Boot(labs, seed, 10000, True)
        W = {s: bt.weights(hold[s][col].values) for s in F.SENSORS}
        bm = {a: {s: F.Boot.wmedian(W[s], hold[s]["ape_" + a].values) for s in F.SENSORS} for a in F.ARMS}
        sc = {a: np.maximum(bm[a]["main"], bm[a]["v3b"]) for a in F.ARMS}
        for arm_t, a in ARM_MAP.items():
            lo, hi = np.percentile(sc[a], [2.5, 97.5])
            put(f, f"score.score_ci.{cl}.{arm_t}.lo", HJ["score"]["score_ci"][cl][arm_t]["lo"], float(lo), "compare_time")
            put(f, f"score.score_ci.{cl}.{arm_t}.hi", HJ["score"]["score_ci"][cl][arm_t]["hi"], float(hi), "compare_time")
            for tb, s in sensor_key.items():
                lo, hi = np.percentile(bm[a][s], [2.5, 97.5])
                put(f, f"score.table_ci.{cl}.{arm_t}.{tb}.lo", HJ["score"]["table_ci"][cl][arm_t][tb]["lo"], float(lo), "compare_time")
                put(f, f"score.table_ci.{cl}.{arm_t}.{tb}.hi", HJ["score"]["table_ci"][cl][arm_t][tb]["hi"], float(hi), "compare_time")
        for pair, d_ in HJ["score"]["diff"][cl].items():
            a, b = [ARM_MAP[x] for x in pair.split("-")]
            x = sc[a] - sc[b]
            lo, hi = np.percentile(x, [2.5, 97.5])
            pt = max(nf(f"hold_main.all.{a}.median_ape"), nf(f"hold_v3b.all.{a}.median_ape")) - max(nf(f"hold_main.all.{b}.median_ape"), nf(f"hold_v3b.all.{b}.median_ape"))
            put(f, f"score.diff.{cl}.{pair}.diff", d_["diff"], pt)
            put(f, f"score.diff.{cl}.{pair}.lo", d_["lo"], float(lo), "compare_time")
            put(f, f"score.diff.{cl}.{pair}.hi", d_["hi"], float(hi), "compare_time")
    # hold2_cells / hold2_band / hold2_path (statistics + intervals)
    compare_stat_table("hold2_cells.csv", pd.read_csv(S2 / "hold2_cells.csv"), items, None)
    compare_stat_table("hold2_band.csv", pd.read_csv(S2 / "hold2_band.csv"), items, "band")
    compare_stat_table("hold2_path.csv", pd.read_csv(S2 / "hold2_path.csv"), items, "path")
    # hold2_plate_totals.csv: per plate of the first sealed set, every arm
    f = "hold2_plate_totals.csv"
    T = pd.read_csv(S2 / f)
    for tr, mr in (("main", "main"), ("v3b_nom", "v3b")):
        t = T[T["root"] == tr].set_index("scene")
        m = PF[mr].set_index("scene")
        own = pd.read_csv(OWN / f"own_hold_plates_{mr}.csv").set_index("scene")
        put(f, f"{tr}.n_plates", len(t), len(m), "own_file")
        for sc_ in t.index:
            put(f, f"{tr}.{sc_}.path", str(t.loc[sc_, "path"]), str(own.loc[sc_, "path"]))
            put(f, f"{tr}.{sc_}.n_scored", t.loc[sc_, "n_scored"], own.loc[sc_, "n_scored"])
            put(f, f"{tr}.{sc_}.n_missed", t.loc[sc_, "n_missed"], own.loc[sc_, "n_missed"])
            put(f, f"{tr}.{sc_}.n_extras", t.loc[sc_, "n_extras"], own.loc[sc_, "n_nonrow"])
            put(f, f"{tr}.{sc_}.vt_sum", t.loc[sc_, "vt_sum"], own.loc[sc_, "sum_Vg"])
            for arm_t, a in ARM_MAP.items():
                put(f, f"{tr}.{sc_}.{arm_t}_v", t.loc[sc_, f"{arm_t}_v"], own.loc[sc_, "sum_" + a])
                put(f, f"{tr}.{sc_}.{arm_t}_ape", t.loc[sc_, f"{arm_t}_ape"], own.loc[sc_, "tot_" + a])
                put(f, f"{tr}.{sc_}.{arm_t}_signed", t.loc[sc_, f"{arm_t}_signed"], m.loc[sc_, a + "_signed"], "compare_time")
                put(f, f"{tr}.{sc_}.{arm_t}_extra_v", t.loc[sc_, f"{arm_t}_extra_v"], m.loc[sc_, a + "_extra_v"], "compare_time")
    # hold2_plates.csv (groups all / carve / plane per root; the median of the per-plate totals and its scene interval)
    f = "hold2_plates.csv"
    T = pd.read_csv(S2 / f)
    for _, r in T.iterrows():
        mr = ROOT_MAP["main" if r["unit"] == "main" else "v3b_nom"]
        P = PF[mr]
        a = ARM_MAP[r["arm"]]
        grp = P if r["group"] == "all" else P[P["path"] == ("carve" if r["group"].startswith("carve") else "plane")]
        key = f"{r['unit']}.{r['group']}.{r['arm']}"
        ape = grp[a + "_ape"].values
        put(f, key + ".n_plates", r["n_plates"], len(grp), "compare_time")
        put(f, key + ".median_ape", r["median_ape"], float(np.median(ape)), "own_file" if r["group"] == "all" else "compare_time")
        put(f, key + ".median_signed", r["median_signed"], float(np.median(grp[a + "_signed"])), "compare_time")
        put(f, key + ".mean_ape", r["mean_ape"], float(np.mean(ape)), "compare_time")
        put_plate_cis(f, key, r, P, grp, a)
        for refname, col in (("R0", "d_R0"), ("C2", "d_C2")):
            if not isnull(r[col]):
                rf = ARM_MAP[refname]
                put(f, key + f".{col}", r[col], float(np.median(ape) - np.median(grp[rf + "_ape"].values)), "compare_time")
    # hold2_extras.csv
    f = "hold2_extras.csv"
    T = pd.read_csv(S2 / f)
    own = pd.read_csv(OWN / "own_hold_extras.csv").set_index("root")
    for _, r in T.iterrows():
        mr = "main" if r["unit"] == "main" else "v3b"
        a = ARM_MAP[r["arm"]]
        o = own.loc[mr]
        key = f"{r['unit']}.{r['arm']}"
        put(f, key + ".plates", r["plates"], o["plates"])
        put(f, key + ".scored_items", r["scored_items"], o["scored"])
        put(f, key + ".missed_items", r["missed_items"], o["missed"])
        put(f, key + ".missed_share_pct", r["missed_share_pct"], 100 * o["missed_share"])
        put(f, key + ".extras", r["extras"], o["extras"])
        put(f, key + ".extras_per_plate", r["extras_per_plate"], o["extras_per_plate"])
        put(f, key + ".plates_with_an_extra", r["plates_with_an_extra"], o["plates_with_extras"])
        put(f, key + ".extra_vol_share_mean_pct", r["extra_vol_share_mean_pct"], 100 * o["extra_share_mean_" + a])
        put(f, key + ".extra_vol_share_pooled_pct", r["extra_vol_share_pooled_pct"], 100 * o["extra_share_pooled_" + a])


PF_GLOBAL: dict = {}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="compare step of the independent re-derivation of stage 2")
    ap.add_argument("--out", type=Path, default=OWN)
    OUTD = ap.parse_args(argv).out
    OUTD.mkdir(parents=True, exist_ok=True)
    raw = F.Raw()
    items = load_items()
    OI = json.load(open(OWN / "own_identity.json"))
    PF = {r: plate_frame(raw, items, r) for r in F.ROOTS}
    PF_GLOBAL.update(PF)
    # self-check of the compare-time statistics against my committed metrics (the committed own_metrics.csv and own_hold_metrics.csv)
    om = pd.concat([pd.read_csv(OWN / "own_metrics.csv"), pd.read_csv(OWN / "own_hold_metrics.csv")])
    for _, r in om[om["stratum"] == "all"].iterrows():
        unit = {"fit_main": "FIT_main", "fit_v3b": "FIT_v3b_nom", "val": "VAL", "hold_main": "HOLD_main", "hold_v3b": "HOLD_v3b_nom"}[r["pop"]]
        s = stats_of(unit_df(items, unit), r["arm"])
        for k, mk in (("median_ape", "median_ape"), ("signed_median", "median_signed"), ("mean_ape", "mean_ape"), ("p90", "p90_ape"), ("within10", "share_ape_le_10")):
            put("own_metrics.csv + own_hold_metrics.csv (self-check of compare-time code)", f"{unit}.{r['arm']}.{k}", r[k], s[mk], "compare_time")
    sec_identity(OI, None, items, raw)
    sec_rows_chain(items, raw)
    sec_nonrow(raw, items)
    compare_stat_table("cells2.csv", pd.read_csv(S2 / "cells2.csv"), items, None)
    compare_stat_table("strata2_band.csv", pd.read_csv(S2 / "strata2_band.csv"), items, "band")
    compare_stat_table("strata2_path.csv", pd.read_csv(S2 / "strata2_path.csv"), items, "path")
    compare_stat_table("strata2_missed.csv", pd.read_csv(S2 / "strata2_missed.csv"), items, "missed")
    sec_plates(raw, items, PF)
    sec_seeds()
    sec_score(OI, items)
    sec_cost()
    sec_cost_extra_cols(items, raw)
    sec_decision(OI)
    sec_hold(items, raw, PF)
    sec_cost_hold(items, raw)
    # classify
    rows = []
    for r in REC:
        cls, d = classify(r["theirs"], r["mine"])
        rows.append(dict(file=r["file"], key=r["key"], theirs=r["theirs"], mine=r["mine"], src=r["src"], cls=cls, abs_diff=d))
    df = pd.DataFrame(rows)
    df.to_csv(OUTD / "compare_numbers.csv.gz", index=False, float_format="%.15g", lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    summ = {"total_pairs": int(len(df)), "by_class": df["cls"].value_counts().to_dict(), "by_file": {}, "by_src": df["src"].value_counts().to_dict()}
    for fl, g in df.groupby("file"):
        summ["by_file"][fl] = g["cls"].value_counts().to_dict()
    dn = df[df["cls"].isin(["equal_1e-9", "equal_1e-6", "equal_1e-3", "different"])]
    summ["numeric_pairs"] = int(len(dn))
    summ["max_abs_diff_equal_1e-9_class"] = float(df.loc[df["cls"] == "equal_1e-9", "abs_diff"].max()) if (df["cls"] == "equal_1e-9").any() else None
    summ["not_equal_1e-9"] = df[~df["cls"].isin(["equal_1e-9", "equal", "both_empty"])][["file", "key", "theirs", "mine", "cls", "abs_diff"]].head(200).to_dict(orient="records")
    (OUTD / "compare_summary.json").write_text(json.dumps(F.jsonable(summ), indent=1, sort_keys=True) + "\n")
    od = pd.DataFrame(OPEN)
    for c_ in ("mine_reading_A", "mine_reading_B"):
        od["equal_" + c_[-1]] = (od["theirs"] - od[c_]).abs() <= 1e-9 * np.maximum(1.0, od["theirs"].abs())
    od.to_csv(OUTD / "compare_open_readings.csv", index=False, float_format="%.15g", lineterminator="\n")
    summ_open = {"interval_ends_compared": int(len(od)), "reading_A_equal_1e-9": int(od["equal_A"].sum()), "reading_B_equal_1e-9": int(od["equal_B"].sum()),
                 "by_file": {fl: dict(n=int(len(g)), A_equal=int(g["equal_A"].sum()), B_equal=int(g["equal_B"].sum())) for fl, g in od.groupby("file")}}
    (OUTD / "compare_open_readings_summary.json").write_text(json.dumps(summ_open, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: summ[k] for k in ("total_pairs", "by_class", "numeric_pairs", "max_abs_diff_equal_1e-9_class")}, indent=1))
    print("interval ends under the two compare-time readings:", json.dumps(summ_open))
    print("by file:")
    for fl, v in summ["by_file"].items():
        print(f"  {fl}: {v}")
    print("not equal at 1e-9 (first 30):")
    for r in summ["not_equal_1e-9"][:30]:
        print("  ", r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
