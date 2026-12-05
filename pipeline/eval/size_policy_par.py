"""The other session's matched-pose rows (PAR/posereal, branch par-tracks, results/par_posereal/size/items_<set>.csv) joined to this study's rows: docs/SIZE_POLICY.md A1 (3), A3 (2), A4 (3), A4 (5).

Order (A3 (2)): (i) the cross-check of PAR's C0 rows (the simulator's own pose law, 16 pinned sealed plates) against this study's own rows of the same items: per item the stock, forced-carve and plane-closing
volume, the gate path and the true volume; written and printed BEFORE any RF or G row is used; (ii) the RF rows (the matched pose model; recipe-v1 plates only, asserted) and the G rows (true poses, a
bound; all plates).  The cross-check uses the HOLD items in its pass / fail counts and lists none (A4 (3)); every other table of this module leaves the HOLD items out.
The policy, P0 and P2 are applied with the DEPLOYED parameters (fitted on all FIT rows of this study, `selection.json`), nothing is refitted; PAR's volumes are raw (no floor, no imputation) and the
floor and missing-value rules of 0.2 are applied here.  PAR's item table carries no median height, so P5 is "not evaluable" on it (A4 (5): more than 5 % of the rows lack the height): its outputs are
left out and its flag stays undecided; with 5 % or fewer rows lacking the height section 0.5 applies (the stock volume).
"Simulator poses only" (A1 (3)): decided on the RF rows of the sealed plates outside the HOLD families, T2 capture, all scored items: raised unless the scene-clustered paired interval of (candidate
minus P0) in the median APE lies wholly below 0.  It stays undecided when the cross-check did not pass (the tables are then labelled "cross-check failed, not used for the flag"), when there are no
C0 rows, and for a candidate whose input is not evaluable.  The v1 and v2 plates of this study's own rows (A_T2_ip) are printed next to it with the same deployed parameters: the sealed items outside
HOLD are FIT rows, so these outputs are in-sample, not out-of-fold.

Input columns (PAR's item table of A6 item 10): set (S285 / V95 / D21), capture (T0 / T2), condition (RF / G / C0), scene, item_id, true_vol_ml, v_stock_ml, v_carve_ml, v_plane_ml, gate_path, n_gt, scored,
eligible (and height_med_mm when it exists).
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
TOL_ML = 1e-6                                                                       # tier 1: equal (0.10)
TOL_REL = 1e-3                                                                      # tier 2: max(1e-6 mL, 0.1 % of the value) = drift (0.10)
HEIGHT_LACK_MAX_PCT = 5                                                             # A4 (5)
LABEL_FAILED = "cross-check failed, not used for the flag"
ITEM_COLS = ["capture", "column", "scene", "item_id", "par", "mine", "abs_diff_ml"]
SUMMARY_COLS = ["capture", "column", "n_compared", "n_only_par", "n_only_mine", "nonfinite_mismatch", "max_abs_ml", "max_rel", "n_over_tier1", "n_over_tier2"]


def load_par(par_dir: Path) -> pd.DataFrame | None:
    """All items_<set>.csv under `par_dir` (None when there are none): PAR's own population (eligible = scored, one GT owner, true volume above 1 mL); `.attrs["dropped"]` counts the rows left out."""
    files = sorted(Path(par_dir).glob("items_*.csv")) if par_dir and Path(par_dir).is_dir() else []
    if not files:
        return None
    df = pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True)
    miss = [c for c in NEEDED if c not in df.columns]
    if miss:
        raise ValueError(f"PAR's item table lacks columns {miss}")
    for c in ("true_vol_ml", "v_stock_ml", "v_carve_ml", "v_plane_ml") + (("height_med_mm",) if "height_med_mm" in df else ()):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["item_id"] = df["item_id"].astype(int)
    keep = (pd.to_numeric(df["eligible"], errors="coerce") == 1) & (pd.to_numeric(df["n_gt"], errors="coerce") == 1)
    out = df[keep].reset_index(drop=True)
    out.attrs["dropped"] = {"rows": int(len(df)), "not_eligible_or_n_gt_not_1": int((~keep).sum())}
    return out


def crosscheck_c0(par: pd.DataFrame, mine: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """PAR's C0 rows against this study's rows (`mine`: ALL usable rows, HOLD items included, with the `hold` column) of the same (set, scene, item, capture): per capture and per column (stock,
    carve, plane, true volume) the number of items compared, the number only on one side, the number whose finiteness differs, the largest absolute and relative difference (over the NON-HOLD
    items: a maximum is not a count) and the number of items over the tolerance of tier 1 (1e-6 mL) and of tier 2 (max(1e-6 mL, 0.1 % of the value)); the gate path.  Status: PASS (everything within tier 1, same items, same gate path, same finiteness),
    PASS_DRIFT (volumes within tier 2), FAILED otherwise (a non-finite mismatch, a true volume off by more than tier 1, a gate path mismatch, an item on one side only, a volume over tier 2),
    NO_C0_ROWS.  The differing items are listed WITHOUT the HOLD items (their number is in the record).  Returns (summary, differing items, record)."""
    c0 = par[par["condition"] == "C0"].copy()
    rec = {"scenes": int(c0["scene"].nunique()), "rows": int(len(c0)), "status": None, "tolerance": {"tier1_ml": TOL_ML, "tier2_rel": TOL_REL}, "n_hold_items_compared": 0, "n_hold_items_differing": 0}
    if not len(c0):
        rec["status"] = "NO_C0_ROWS"
        return pd.DataFrame(columns=SUMMARY_COLS), pd.DataFrame(columns=ITEM_COLS), rec
    c0["set"] = c0["set"].map(SET_OF)
    m = mine[mine["sensor"] == "ip"]
    summ, items = [], []
    fail, drift = [], []
    hold_cmp, hold_diff = set(), set()
    for cap in sorted(c0["capture"].unique()):
        a = c0[c0["capture"] == cap].set_index(["set", "scene", "item_id"])
        b = m[m["capture"] == cap].set_index(["set", "scene", "item_id"])
        b = b[b.index.droplevel(2).isin(set(a.index.droplevel(2)))]
        both = a.index.intersection(b.index)
        only_par, only_mine = a.index.difference(b.index), b.index.difference(a.index)
        if len(only_par) or len(only_mine):
            fail.append(f"{cap}: items on one side only (PAR {len(only_par)}, mine {len(only_mine)})")
        is_hold = b.loc[both, "hold"].astype(int).to_numpy() == 1 if "hold" in b else np.zeros(len(both), bool)
        hold_cmp |= {(cap, k) for k, h in zip(both, is_hold) if h}
        for col, (pc, mc) in {"stock": ("v_stock_ml", "geom_vol_ml"), "carve": ("v_carve_ml", "dual_v_carve"), "plane": ("v_plane_ml", "dual_v_plane"), "true": ("true_vol_ml", "true_vol_ml")}.items():
            x, y = a.loc[both, pc].to_numpy(float), b.loc[both, mc].to_numpy(float)
            fin = np.isfinite(x) & np.isfinite(y)
            nonfin = np.isfinite(x) != np.isfinite(y)
            diff = np.where(fin, np.abs(x - y), 0.0)
            over1 = fin & (diff > TOL_ML)
            over2 = fin & (diff > np.maximum(TOL_ML, TOL_REL * np.abs(y)))
            rel = np.where(fin, diff / np.maximum(np.abs(y), 1e-12), 0.0)
            summ.append({"capture": cap, "column": col, "n_compared": int(fin.sum()), "n_only_par": int(len(only_par)), "n_only_mine": int(len(only_mine)), "nonfinite_mismatch": int(nonfin.sum()),
                         "max_abs_ml": float(diff[fin & ~is_hold].max()) if (fin & ~is_hold).any() else float("nan"),
                         "max_rel": float(rel[fin & ~is_hold].max()) if (fin & ~is_hold).any() else float("nan"),
                         "n_over_tier1": int(over1.sum()), "n_over_tier2": int(over2.sum())})
            if nonfin.any():
                fail.append(f"{cap}/{col}: {int(nonfin.sum())} items finite on one side only")
            if col == "true" and over1.any():
                fail.append(f"{cap}/true: {int(over1.sum())} true volumes differ by more than {TOL_ML} mL")
            if col != "true" and over2.any():
                fail.append(f"{cap}/{col}: {int(over2.sum())} items over tier 2")
            elif col != "true" and over1.any():
                drift.append(f"{cap}/{col}: {int(over1.sum())} items over tier 1")
            hold_diff |= {(cap, k) for k, h, o in zip(both, is_hold, over1 | nonfin) if h and o}
            for k in np.where(over1 & ~is_hold)[0]:
                items.append({"capture": cap, "column": col, "scene": both[k][1], "item_id": both[k][2], "par": float(x[k]), "mine": float(y[k]), "abs_diff_ml": float(diff[k])})
        gp = a.loc[both, "gate_path"].astype(str).to_numpy()
        mp = b.loc[both, "path"].astype(str).to_numpy() if "path" in b else np.where(b.loc[both, "gate_used"].astype(bool), "carve", "plane")
        bad = gp != mp
        summ.append({"capture": cap, "column": "gate_path", "n_compared": int(len(both)), "n_only_par": int(len(only_par)), "n_only_mine": int(len(only_mine)), "nonfinite_mismatch": 0,
                     "max_abs_ml": float("nan"), "max_rel": float("nan"), "n_over_tier1": int(bad.sum()), "n_over_tier2": int(bad.sum())})
        if bad.any():
            fail.append(f"{cap}/gate_path: {int(bad.sum())} items differ")
            hold_diff |= {(cap, k) for k, h, o in zip(both, is_hold, bad) if h and o}
    s = pd.DataFrame(summ)
    rec["max_abs_ml"] = float(s["max_abs_ml"].max()) if s["max_abs_ml"].notna().any() else float("nan")
    rec["n_items_differing"] = int(s[s["column"].isin(["stock", "carve", "plane"])]["n_over_tier1"].sum())
    rec["n_hold_items_compared"], rec["n_hold_items_differing"] = len(hold_cmp), len(hold_diff)
    rec["failures"], rec["drift"] = fail, drift
    rec["status"] = "FAILED" if fail else ("PASS_DRIFT" if drift else "PASS")
    return s, pd.DataFrame(items, columns=ITEM_COLS), rec


def par_frame(par: pd.DataFrame, cond: str, mine_all: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """PAR's rows of one condition in the layout the study code reads (geom_vol_ml = stock, dual_v_carve, dual_v_plane, height_med_mm from their column or NaN), with family / hold / recipe /
    convexity joined from this study's rows (`mine_all`, HOLD items included) by (scene, item_id); the items of a HOLD family are dropped (A4 (3)); RF rows must lie on recipe-v1 plates.
    Returns (frame, counts of the rows dropped: hold, unmatched, not usable)."""
    d = par[par["condition"] == cond].copy()
    if "recipe" in d:                                                                   # PAR's own recipe field must agree with this study's metadata join (A3: the recipe of the join counts)
        d = d.rename(columns={"recipe": "recipe_par"})
    cnt = {"rows": int(len(d)), "hold_excluded": 0, "unmatched": 0, "not_usable": 0}
    meta = mine_all.drop_duplicates(["scene", "item_id"])[[c for c in ("scene", "item_id", "family", "hold", "recipe", "gt_convexity", "category") if c in mine_all.columns]]
    d = d.merge(meta, on=["scene", "item_id"], how="left")
    cnt["unmatched"] = int(d["family"].isna().sum())
    d = d[d["family"].notna()].copy()
    cnt["hold_excluded"] = int((d["hold"].astype(int) == 1).sum())
    d = d[d["hold"].astype(int) == 0].copy()
    if "recipe_par" in d and len(d):
        bad = d["recipe_par"].notna() & (d["recipe_par"].astype(str) != d["recipe"].astype(str))
        if bad.any():
            raise ValueError(f"{int(bad.sum())} {cond} rows carry a recipe that differs from this study's metadata join, e.g. scene {d[bad]['scene'].iloc[0]}: {d[bad]['recipe_par'].iloc[0]} against {d[bad]['recipe'].iloc[0]}")
    if len(d) and not d["recipe"].isin(["v1", "v2"]).all():
        raise ValueError(f"{cond} rows on plates whose recipe is not v1 / v2: {sorted(set(d['recipe'].astype(str)) - {'v1', 'v2'})}")
    if cond == "RF" and len(d) and (d["recipe"] != "v1").any():
        raise ValueError("RF (the matched pose model) exists for the recipe-v1 plates only (A3 (2)), but a row lies on a v2 plate")
    d["geom_vol_ml"], d["dual_v_carve"], d["dual_v_plane"] = d["v_stock_ml"], d["v_carve_ml"], d["v_plane_ml"]
    d["height_med_mm"] = pd.to_numeric(d["height_med_mm"], errors="coerce") if "height_med_mm" in d else np.nan
    d["set"] = d["set"].map(SET_OF)
    d["sensor"] = "ip"
    d["celltag"] = d["condition"] + "_" + d["capture"]
    d["gate_used"] = d["gate_path"].astype(str) == "carve"
    d["hold"] = 0
    d["scored"] = True
    n_before = len(d)
    d = SS.usable(d)
    cnt["not_usable"] = int(n_before - len(d))
    return RP.add_groups(d), cnt


def p5_evaluable(df: pd.DataFrame) -> tuple[bool, float]:
    """(evaluable, share of rows without a finite median height): A4 (5): more than 5 % of the rows lacking the height = not evaluable (integer arithmetic)."""
    if "height_med_mm" not in df or not len(df):
        return False, 1.0
    lack = int((~np.isfinite(df["height_med_mm"].to_numpy(float))).sum())
    return bool(100 * lack <= HEIGHT_LACK_MAX_PCT * len(df)), lack / len(df)


def par_outputs(df: pd.DataFrame, params: dict, policies=SP.POLICIES) -> tuple[dict, dict]:
    """Policy outputs of PAR's rows with the parameters fitted on this study's FIT rows; P5 is NaN when the height is not evaluable (A4 (5)).  Returns (outputs, {evaluable, lack_share})."""
    ok, lack = p5_evaluable(df)
    o = SS.outputs(df, {p: params[p] for p in policies if p != "P5" or ok})
    if "P5" in policies and not ok:
        o["P5"] = np.full(len(df), np.nan)
    return {p: o[p] for p in policies}, {"p5_evaluable": ok, "height_lack_share": lack}


def stage_par(w, out: Path, B: int, par_dir: Path | None, verify: bool = True, allow_dirty: bool = False) -> None:
    out = Path(out)
    note = out / "matched_poses.md"
    par = load_par(par_dir) if par_dir else None
    if par is None:
        note.write_text("# Matched poses\n\nThe other session's rows (results/par_posereal/size/items_*.csv on branch par-tracks) were not available when this was run; the flag \"simulator poses only\" is undecided.\n")
        print("no PAR rows: matched-pose report not produced")
        return
    sel = json.loads((out / "selection.json").read_text())
    if verify:
        from eval.size_policy_run import verify_selection
        verify_selection(sel, w, B, allow_dirty=allow_dirty)
    params = sel["context"]["deployed_params"]
    dec = sel["decision"]
    pol = dec["candidate"] if dec["candidate"] in SS.SUCCESS_ELIGIBLE else None
    mine_all = pd.concat([w.df] + ([w.hold] if w.hold is not None else []), ignore_index=True)
    summ, items, rec = crosscheck_c0(par, mine_all)
    summ.to_csv(out / "par_crosscheck.csv", index=False)
    items.to_csv(out / "par_crosscheck_items.csv", index=False)
    (out / "par_crosscheck.json").write_text(json.dumps(rec, indent=1))
    print("C0 cross-check:", {k: v for k, v in rec.items() if k not in ("failures", "drift")})
    if rec["status"] == "NO_C0_ROWS":
        note.write_text("# Matched poses\n\nThe other session's rows have no C0 rows: the cross-check of A3 (2) (i) cannot be made, so the RF and G rows are not used and the flag \"simulator poses only\" is undecided.\n")
        (out / "par_flag.json").write_text(json.dumps({"crosscheck": rec, "flag": {"simulator_poses_only": None, "note": "no C0 rows: cross-check not made"}}, indent=1))
        print("no C0 rows: RF and G rows are not used before the cross-check")
        return
    label = "" if rec["status"] in ("PASS", "PASS_DRIFT") else LABEL_FAILED
    focus = tuple(dict.fromkeys(["P0", "P2"] + ([pol] if pol else [])))
    tables, drawn, counts, p5, empty = [], {}, {}, {}, []
    for cond in ("RF", "G"):
        d, cnt = par_frame(par, cond, mine_all)
        counts[cond] = cnt
        if not len(d):
            continue
        o, p5[cond] = par_outputs(d, params)
        pols = [p for p in SP.POLICIES if np.isfinite(o[p]).all()]
        for part, mask in (("all", np.ones(len(d), bool)), ("v1", (d["recipe"] == "v1").to_numpy()), ("v2", (d["recipe"] == "v2").to_numpy())):
            if not mask.any():
                empty.append(f"{cond}/{part}")
                continue
            dd = d[mask].reset_index(drop=True)
            oo = {p: v[mask] for p, v in o.items()}
            scn = SS.Draws(dd["scene"].astype(str), B, SS.SEED_SCENE)
            st = RP.add_intervals(RP.error_stats(dd, oo, pols, ["set", "condition", "capture"]), dd, oo, ["set", "condition", "capture"], focus, scn, "scene")
            st.insert(0, "plates_of", part)
            st["label"] = label
            tables.append(st)
            drawn[(cond, part)] = (dd, oo)
    if tables:
        pd.concat(tables, ignore_index=True).to_csv(out / "par_matched_tables.csv", index=False)
    flag: dict = {"simulator_poses_only": None}
    if label:
        flag["note"] = LABEL_FAILED
    elif pol is None:
        flag["note"] = "no size-rule candidate (the decision ended with P0 or P2): nothing to flag"
    elif ("RF", "all") in drawn:
        dd, oo = drawn[("RF", "all")]
        m = ((dd["set"] == "A") & (dd["capture"] == "T2")).to_numpy()                    # A1 (3): the sealed plates outside the HOLD families (HOLD items are not in `dd`), T2
        if not np.isfinite(oo[pol]).all():
            flag.update(policy=pol, note=f"{pol} is not evaluable on the other session's rows (more than {HEIGHT_LACK_MAX_PCT} % of them lack the median height): the flag stays undecided")
        elif m.any():
            d2, o2 = dd[m].reset_index(drop=True), {p: v[m] for p, v in oo.items()}
            draws = SS.Draws(d2["scene"].astype(str), B, SS.SEED_SCENE)
            vt = d2["true_vol_ml"].to_numpy(float)
            idx = draws.index(d2["scene"].astype(str))
            diff = SS.paired_median_diff(SP.ape(o2[pol], vt), SP.ape(o2["P0"], vt), idx, draws)
            flag = {"policy": pol, "accepted": bool(dec["result"]), "rows": int(m.sum()), "plates": int(d2["scene"].nunique()), "diff_vs_P0": diff, "simulator_poses_only": bool(not (diff["hi"] < 0))}
    else:
        flag["note"] = "no RF rows"
    # this study's own rows next to them: A_T2_ip outside HOLD, v1 and v2, deployed parameters (in-sample for these FIT rows)
    own = w.df[(w.df["set"] == "A") & (w.df["celltag"] == "A_T2_ip")].reset_index(drop=True)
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
                dif = SS.paired_median_diff(e, SP.ape(oo_dep["P0"][mm], vt), idx, draws)
                r.update(d_P0=dif["diff"], d_P0_lo=dif["lo"], d_P0_hi=dif["hi"])
            rows.append(r)
    pd.DataFrame(rows).to_csv(out / "par_own_rows_T2_ip.csv", index=False)
    (out / "par_flag.json").write_text(json.dumps({"crosscheck": rec, "flag": flag, "label": label, "rows_dropped": {"par_file": par.attrs.get("dropped", {}), "by_condition": counts}, "p5": p5, "empty_parts": empty},
                                                  indent=1, default=float))
    print("flag:", flag)
