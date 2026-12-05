"""The other session's matched-pose rows (PAR/posereal, branch par-tracks, results/par_posereal/size/items_<set>.csv) joined to this study's rows: docs/SIZE_POLICY.md A1 (3) and A3 (2).

Order (A3 (2)): (i) the cross-check of PAR's C0 rows (the simulator's own pose law, 16 pinned sealed plates) against this study's own rows of the same items: per item the stock, forced-carve and plane-closing
volume, the gate path and the true volume; written and printed BEFORE any RF or G row is used; (ii) the RF rows (the matched pose model; recipe-v1 plates only) and the G rows (true poses, a bound; all plates).
The policy, P0 and P2 are applied with the parameters fitted on this study's FIT rows (`selection.json`, deployed_params), nothing is refitted; PAR's volumes are raw (no floor, no imputation) and the floor and
missing-value rules of 0.2 are applied here.  PAR's rows carry no median height, so P5 is not evaluable on them (its outputs are NaN).
"Simulator poses only" (A1 (3)): decided on the RF rows of the sealed plates outside the HOLD families, T2 capture, all scored items: raised unless the scene-clustered paired interval of (policy minus P0) in the
median APE lies wholly below 0.  The v1 and v2 plates of this study's own rows (A_T2_ip) are printed next to it, with the same parameters (and, for reference, their out-of-fold outputs).

Input columns (PAR's item table of A6 item 10): set (S285 / V95 / D21), capture (T0 / T2), condition (RF / G / C0), scene, item_id, true_vol_ml, v_stock_ml, v_carve_ml, v_plane_ml, gate_path, n_gt, scored, eligible.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import size_policy_report as RP
from eval import size_policy_study as SS

SET_OF = {"S285": "A", "V95": "C", "D21": "D"}
NEEDED = ["set", "capture", "condition", "scene", "item_id", "true_vol_ml", "v_stock_ml", "v_carve_ml", "v_plane_ml", "gate_path", "n_gt", "scored", "eligible"]
TOL_ML = 1e-6


def load_par(par_dir: Path) -> pd.DataFrame | None:
    """All items_<set>.csv under `par_dir` (None when there are none): PAR's own population (eligible = scored, one GT owner, true volume above 1 mL)."""
    files = sorted(Path(par_dir).glob("items_*.csv")) if par_dir and Path(par_dir).is_dir() else []
    if not files:
        return None
    df = pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True)
    miss = [c for c in NEEDED if c not in df.columns]
    if miss:
        raise ValueError(f"PAR's item table lacks columns {miss}")
    for c in ("true_vol_ml", "v_stock_ml", "v_carve_ml", "v_plane_ml"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["item_id"] = df["item_id"].astype(int)
    df = df[(pd.to_numeric(df["eligible"], errors="coerce") == 1) & (pd.to_numeric(df["n_gt"], errors="coerce") == 1)].reset_index(drop=True)
    return df


def crosscheck_c0(par: pd.DataFrame, mine: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """PAR's C0 rows against this study's rows of the same (scene, item, capture): per capture and per column (stock, carve, plane) the number of items compared, the number only on one side, the largest
    absolute and relative difference, the number of items that differ by more than 1e-6 mL; also the gate path and the true volume.  Returns (summary, differing items, record)."""
    c0 = par[par["condition"] == "C0"].copy()
    m = mine[(mine["set"] == "A") & (mine["sensor"] == "ip")]
    summ, items = [], []
    rec = {"scenes": int(c0["scene"].nunique()), "rows": int(len(c0)), "status": None}
    for cap in sorted(c0["capture"].unique()):
        a = c0[c0["capture"] == cap].set_index(["scene", "item_id"])
        b = m[m["capture"] == cap].set_index(["scene", "item_id"])
        b = b[b.index.get_level_values(0).isin(set(a.index.get_level_values(0)))]
        both = a.index.intersection(b.index)
        only_par, only_mine = a.index.difference(b.index), b.index.difference(a.index)
        for col, mc in (("stock", "geom_vol_ml"), ("carve", "dual_v_carve"), ("plane", "dual_v_plane"), ("true", "true_vol_ml")):
            pc = {"stock": "v_stock_ml", "carve": "v_carve_ml", "plane": "v_plane_ml", "true": "true_vol_ml"}[col]
            x, y = a.loc[both, pc].to_numpy(float), b.loc[both, mc].to_numpy(float)
            fin = np.isfinite(x) & np.isfinite(y)
            d = np.abs(x - y)[fin]
            rel = d / np.maximum(np.abs(y[fin]), 1e-12)
            nonfin = int((np.isfinite(x) != np.isfinite(y)).sum())
            summ.append({"capture": cap, "column": col, "n_compared": int(fin.sum()), "n_only_par": int(len(only_par)), "n_only_mine": int(len(only_mine)), "nonfinite_mismatch": nonfin,
                         "max_abs_ml": float(d.max()) if len(d) else float("nan"), "max_rel": float(rel.max()) if len(rel) else float("nan"), "n_over_1e-6_ml": int((d > TOL_ML).sum())})
            for k in np.where(fin & (np.abs(x - y) > TOL_ML))[0]:
                items.append({"capture": cap, "column": col, "scene": both[k][0], "item_id": both[k][1], "par": float(x[k]), "mine": float(y[k]), "abs_diff_ml": float(abs(x[k] - y[k]))})
        gp = a.loc[both, "gate_path"].astype(str).to_numpy()
        mp = b.loc[both, "path"].astype(str).to_numpy()
        summ.append({"capture": cap, "column": "gate_path", "n_compared": int(len(both)), "n_only_par": int(len(only_par)), "n_only_mine": int(len(only_mine)), "nonfinite_mismatch": 0,
                     "max_abs_ml": float("nan"), "max_rel": float("nan"), "n_over_1e-6_ml": int((gp != mp).sum())})
    s = pd.DataFrame(summ)
    worst = float(s["max_abs_ml"].max()) if len(s) and s["max_abs_ml"].notna().any() else float("nan")
    rec["max_abs_ml"] = worst
    rec["n_items_differing"] = int(s[s["column"].isin(["stock", "carve", "plane"])]["n_over_1e-6_ml"].sum())
    rec["status"] = "PASS" if (len(s) and rec["n_items_differing"] == 0 and int(s["n_only_par"].sum()) == 0 and int(s["n_only_mine"].sum()) == 0 and int(s[s["column"] == "gate_path"]["n_over_1e-6_ml"].sum()) == 0) else "DIFFERENCES"
    return s, pd.DataFrame(items), rec


def par_frame(par: pd.DataFrame, cond: str, mine: pd.DataFrame) -> pd.DataFrame:
    """PAR's rows of one condition in the layout the study code reads (geom_vol_ml = stock, dual_v_carve, dual_v_plane, height_med_mm NaN), with family / hold / recipe / convexity joined from this study's
    rows by (scene, item_id); rows without a match in this study are dropped and counted in `attrs`."""
    d = par[par["condition"] == cond].copy()
    meta = mine.drop_duplicates(["scene", "item_id"])[[c for c in ("scene", "item_id", "family", "hold", "recipe", "gt_convexity", "category") if c in mine.columns]]
    d = d.merge(meta, on=["scene", "item_id"], how="left")
    unmatched = int(d["family"].isna().sum())
    d = d[d["family"].notna()].copy()
    d["geom_vol_ml"], d["dual_v_carve"], d["dual_v_plane"] = d["v_stock_ml"], d["v_carve_ml"], d["v_plane_ml"]
    d["height_med_mm"] = np.nan
    d["set"] = d["set"].map(SET_OF)
    d["sensor"] = "ip"
    d["celltag"] = d["condition"] + "_" + d["capture"]
    d["gate_used"] = d["gate_path"].astype(str) == "carve"
    d["hold"] = d["hold"].astype(int)
    d["scored"] = True
    d = SS.usable(d)
    d = RP.add_groups(d)
    d.attrs["unmatched"] = unmatched
    return d


def par_outputs(df: pd.DataFrame, params: dict, policies=SP.POLICIES) -> dict:
    """Policy outputs of PAR's rows with the parameters fitted on this study's FIT rows; P5 is NaN (no median height)."""
    o = SS.outputs(df, {p: params[p] for p in policies if p != "P5"})
    if "P5" in policies:
        o["P5"] = np.full(len(df), np.nan)
    return {p: o[p] for p in policies}


def stage_par(w, out: Path, B: int, par_dir: Path | None) -> None:
    out = Path(out)
    note = out / "matched_poses.md"
    par = load_par(par_dir) if par_dir else None
    if par is None:
        note.write_text("# Matched poses\n\nThe other session's rows (results/par_posereal/size/items_*.csv on branch par-tracks) were not available when this was run; the flag \"simulator poses only\" is undecided.\n")
        print("no PAR rows: matched-pose report not produced")
        return
    sel = json.loads((out / "selection.json").read_text())
    params = sel["context"]["deployed_params"]
    pol = sel["decisions"]["R2"]["hold_policy"]
    label = sel["decisions"]["R2"]["hold_label"]
    mine = w.df
    summ, items, rec = crosscheck_c0(par, mine)
    summ.to_csv(out / "par_crosscheck.csv", index=False)
    items.to_csv(out / "par_crosscheck_items.csv", index=False)
    (out / "par_crosscheck.json").write_text(json.dumps(rec, indent=1))
    print("C0 cross-check:", rec)
    if rec["status"] != "PASS" and rec["rows"] == 0:
        print("no C0 rows yet: RF and G rows are not used before the cross-check")
        return
    draws_cache: dict = {}
    focus = tuple(dict.fromkeys(["P0", "P2", pol]))
    tables, flag = [], {}
    for cond in ("RF", "G"):
        d = par_frame(par, cond, mine)
        if not len(d):
            continue
        o = par_outputs(d, params)
        keep = (d["hold"] == 0).to_numpy()                                                  # A1 (3): the sealed plates outside the HOLD families
        d0 = d[keep].reset_index(drop=True)
        o0 = {p: v[keep] for p, v in o.items()}
        for part, mask in (("all", np.ones(len(d0), bool)), ("v1", (d0["recipe"] == "v1").to_numpy()), ("v2", (d0["recipe"] == "v2").to_numpy())):
            if not mask.any():
                continue
            dd = d0[mask].reset_index(drop=True)
            oo = {p: v[mask] for p, v in o0.items()}
            draws = SS.Draws(dd["scene"].astype(str), B, SS.SEED_SCENE)
            st = RP.error_stats(dd, oo, POLICIES_NO_P5, ["set", "condition", "capture"])
            st = RP.add_intervals(st, dd, oo, ["set", "condition", "capture"], focus, draws, "scene")
            st.insert(0, "plates_of", part)
            tables.append(st)
            draws_cache[(cond, part)] = (dd, oo)
    if tables:
        pd.concat(tables, ignore_index=True).to_csv(out / "par_matched_tables.csv", index=False)
    # the flag: RF rows, sealed plates outside HOLD, T2, all scored items
    if ("RF", "all") in draws_cache:
        dd, oo = draws_cache[("RF", "all")]
        m = ((dd["set"] == "A") & (dd["capture"] == "T2")).to_numpy()
        if m.any() and pol != "P5":
            d2, o2 = dd[m].reset_index(drop=True), {p: v[m] for p, v in oo.items()}
            draws = SS.Draws(d2["scene"].astype(str), B, SS.SEED_SCENE)
            vt = d2["true_vol_ml"].to_numpy(float)
            idx = draws.index(d2["scene"].astype(str))
            diff = SS.paired_median_diff(SP.ape(o2[pol], vt), SP.ape(o2["P0"], vt), idx, draws)
            flag = {"policy": pol, "label": label, "rows": int(m.sum()), "plates": int(d2["scene"].nunique()), "diff_vs_P0": diff, "simulator_poses_only": bool(not (diff["hi"] < 0))}
        elif pol == "P5":
            flag = {"policy": pol, "label": label, "note": "P5 needs the median height, which PAR's rows do not carry: not evaluable", "simulator_poses_only": None}
    # this study's own rows next to them: A_T2_ip outside HOLD, v1 and v2, deployed parameters and out-of-fold outputs
    own = mine[(mine["set"] == "A") & (mine["celltag"] == "A_T2_ip") & (mine["hold"] == 0)].reset_index(drop=True)
    oo_dep = SS.outputs(own, {p: params[p] for p in SP.POLICIES})
    rows = []
    for part in ("all", "v1", "v2"):
        mm = np.ones(len(own), bool) if part == "all" else (own["recipe"] == part).to_numpy()
        if not mm.any():
            continue
        dd = own[mm].reset_index(drop=True)
        vt = dd["true_vol_ml"].to_numpy(float)
        draws = SS.Draws(dd["scene"].astype(str), B, SS.SEED_SCENE)
        idx = draws.index(dd["scene"].astype(str))
        for p in focus:
            e = SP.ape(oo_dep[p][mm], vt)
            r = {"rows_of": part, "policy": p, "n": int(len(dd)), "plates": int(dd["scene"].nunique()), "median_ape": float(np.median(e)), "median_signed": float(np.median(SP.signed(oo_dep[p][mm], vt)))}
            if p != "P0":
                d = SS.paired_median_diff(e, SP.ape(oo_dep["P0"][mm], vt), idx, draws)
                r.update(d_P0=d["diff"], d_P0_lo=d["lo"], d_P0_hi=d["hi"])
            rows.append(r)
    pd.DataFrame(rows).to_csv(out / "par_own_rows_T2_ip.csv", index=False)
    (out / "par_flag.json").write_text(json.dumps({"crosscheck": rec, "flag": flag}, indent=1, default=float))
    print("flag:", flag)


POLICIES_NO_P5 = tuple(p for p in SP.POLICIES if p != "P5")
