"""voldial_r2b_run: the driver of round 2b (docs/VOL_DIAL_F7.md): checks, tables and the SAM analysis of family F7.  numpy / pandas only (local, nothing of foodscan runs).

    python -m tools.voldial_r2b_run check  --items NEW_items.csv --r1-items results/voldial/round1/r1_items.csv --roots OUT [OUT ...] --hullbudget NEW_hullbudget.csv --sanity results/voldial/f7/sanity_items.csv --out checks.json [--masks gt]
    python -m tools.voldial_r2b_run tables --items NEW_items.csv --hullbudget NEW_hullbudget.csv --out-dir results/voldial/round2b/tables [--B 10000]
    python -m tools.voldial_r2b_run sam    --items-gt GT_items.csv --items-sam SAM_items.csv --shortlist results/voldial/round2b/shortlist.json --out-dir results/voldial/round2b/tables_sam [--B 10000]

`check` = the gate of docs/VOL_DIAL_F7.md 0.8 (identity to round 1 within 1e-6 mL, wiring of the F7 entries, closure of the H component budgets, agreement with the three-scene wiring check);
`tables` writes one csv per table and `shortlist.json` (0.7) from the ground-truth rows; `sam` reads ONLY the short-listed settings (plus the references) of the SAM-mask rows.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_hull_identity as HI
from eval import voldial_r2b as R
from eval import voldial_score as VS
from eval import voldial_stats as S

WALL_CLOCK = HI.WALL_CLOCK
KEYC = ["celltag", "scene", "item_id"]
COMPS = VS.COMPONENTS


# ------------------------------------------------------------------------------------------------------------------------------ the checks of 0.8
def compare_tol(a: pd.DataFrame, b: pd.DataFrame, atol: float = 1e-6, ignore: str = WALL_CLOCK) -> dict:
    """Every column that `a` and `b` share, except h_* and the wall-clock readings, per (cell, item): numeric within `atol`, NaN equal NaN, strings equal."""
    ka, kb = a.set_index(KEYC).sort_index(), b.set_index(KEYC).sort_index()
    common = ka.index.intersection(kb.index)
    out = {"rows_a": int(len(ka)), "rows_b": int(len(kb)), "n_rows_only_a": int(len(ka.index.difference(kb.index))), "n_rows_only_b": int(len(kb.index.difference(ka.index))),
           "duplicate_keys_a": int(ka.index.duplicated().sum()), "duplicate_keys_b": int(kb.index.duplicated().sum()), "n_rows_compared": int(len(common)), "atol": atol}
    ka, kb = ka.loc[common], kb.loc[common]
    cols = [c for c in ka.columns if c in set(kb.columns) and not c.startswith("h_") and not re.search(ignore, c)]
    out["n_shared_columns"] = len(cols)
    out["columns_only_a"] = [c for c in ka.columns if c not in set(kb.columns) and not c.startswith("h_")]
    out["columns_only_b"] = [c for c in kb.columns if c not in set(ka.columns)]
    bad, worst = {}, 0.0
    for c in cols:
        x, y = ka[c], kb[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            xv, yv = x.to_numpy(float), y.to_numpy(float)
            both_nan = np.isnan(xv) & np.isnan(yv)
            diff = np.abs(xv - yv)
            diff[both_nan] = 0.0
            diff[np.isnan(diff)] = np.inf
            worst = max(worst, float(np.max(diff[np.isfinite(diff)])) if np.isfinite(diff).any() else 0.0)
            if (diff > atol).any():
                bad[c] = {"n_different": int((diff > atol).sum()), "max_abs_diff": float(np.max(diff[diff > atol]))}
        else:
            ne = x.astype(str).to_numpy() != y.astype(str).to_numpy()
            if ne.any():
                bad[c] = {"n_different": int(ne.sum()), "example": [str(x[ne].iloc[0]), str(y[ne].iloc[0])]}
    out["different_columns"] = bad
    out["largest_difference_in_shared_numeric_columns"] = worst
    out["pass"] = bool(not bad and out["n_rows_compared"] > 0 and not out["n_rows_only_a"] and not out["n_rows_only_b"] and not out["duplicate_keys_a"] and not out["duplicate_keys_b"])
    return out


def budget_closure(hb: pd.DataFrame, items: pd.DataFrame, tol: float = 1e-6) -> dict:
    """Per H component-budget row: the components close (|check_sum| <= tol), the row's total is V_H - V_true, its true volume is the item's, and its volume is the item's own H column."""
    d = hb.merge(items[KEYC + ["true_vol_ml"] + [c for c in items.columns if c.startswith("h_") and c.endswith("_ml")]], on=KEYC, how="left", validate="many_to_one")
    miss = d["true_vol_ml"].isna()
    own = np.full(len(d), np.nan)
    for (var, st), idx in d.groupby(["variant", "setting"]).groups.items():
        col = f"h_{var}_{st}_ml"
        if col in d.columns:
            own[d.index.get_indexer(idx)] = d.loc[idx, col].to_numpy(float)
    closure = np.abs(d["check_sum"].to_numpy(float))
    tot = np.abs(d["total_ml"].to_numpy(float) - (d["v_final_ml"].to_numpy(float) - d["true_vol_ml"].to_numpy(float)))
    truth = np.abs(d["gt_ml"].to_numpy(float) - d["true_vol_ml"].to_numpy(float))
    vol = np.abs(d["v_final_ml"].to_numpy(float) - own)
    return {"rows": int(len(d)), "rows_unmatched": int(miss.sum()), "max_abs_check_sum": float(np.nanmax(closure)) if len(d) else None, "max_abs_total_vs_volume_error": float(np.nanmax(tot)) if len(d) else None,
            "max_abs_gt_vs_true": float(np.nanmax(truth)) if len(d) else None, "max_abs_volume_vs_h_column": float(np.nanmax(vol)) if len(d) else None, "n_own_volume_missing": int(np.isnan(own).sum()),
            "pass": bool(len(d) and not miss.any() and np.nanmax(closure) <= tol and np.nanmax(tot) <= tol and np.nanmax(truth) <= tol and np.nanmax(vol) <= tol and not np.isnan(own).any())}


def sanity_agreement(items: pd.DataFrame, sanity: pd.DataFrame, atol: float = 1e-6) -> dict:
    """The H volumes of the cells that the three-scene wiring check (results/voldial/f7/sanity_items.csv) shares with this batch, for the settings both runs have."""
    h_new = [c for c in items.columns if re.fullmatch(r"h_(on_carve|only|deep)_d\d+m\d+_ml", c)]
    h_old = [c for c in sanity.columns if re.fullmatch(r"h_(on_carve|only|deep)_d\d+m\d+_ml", c)]
    cols = [c for c in h_old if c in set(h_new)]
    a = items.set_index(KEYC)[cols]
    b = sanity.set_index(KEYC)[cols]
    common = a.index.intersection(b.index)
    if not len(common):
        return {"pass": False, "n_rows_compared": 0, "note": "no shared rows"}
    diff = np.abs(a.loc[common].to_numpy(float) - b.loc[common].to_numpy(float))
    return {"n_rows_compared": int(len(common)), "n_settings_compared": len(cols), "max_abs_diff_ml": float(np.nanmax(diff)), "n_nan_pairs": int(np.isnan(diff).sum()), "pass": bool(np.nanmax(diff) <= atol and not np.isnan(diff).any())}


def run_checks(items_csv, r1_csv, roots, hb_csv, sanity_csv, masks: str = "gt") -> dict:
    new = pd.read_csv(items_csv, low_memory=False)
    r1 = pd.read_csv(r1_csv, low_memory=False)
    new_m, r1_m = new[new["masks"] == masks], r1[r1["masks"] == masks]
    out: dict = {"masks": masks, "items": str(items_csv)}
    out["identity_vs_round1"] = compare_tol(new_m, r1_m)
    out["wiring"] = HI.wiring([Path(r) for r in roots])
    w = out["wiring"]
    out["wiring"]["pass"] = bool(w["cell_errors"] == 0 and w["f7_error_rows"] == 0 and w["hull_run_errors"] == 0 and w["mismatch_rows"] == 0 and w["budget_errors"] == 0 and w["rows_with_f7"] > 0)
    out["n_item_rows"] = int(len(new_m))
    h_cols = [c for c in new_m.columns if re.fullmatch(r"h_(on_carve|only|deep|free)_d\d+m\d+_ml", c)]
    out["n_h_columns"] = len(h_cols)
    out["rows_without_any_h_value"] = int((~np.isfinite(new_m[h_cols].astype(float).to_numpy()).any(axis=1)).sum()) if h_cols else int(len(new_m))
    out["rows_with_some_h_nan"] = int((~np.isfinite(new_m[h_cols].astype(float).to_numpy()).all(axis=1)).sum()) if h_cols else int(len(new_m))
    if hb_csv:
        out["budget_closure"] = budget_closure(pd.read_csv(hb_csv, low_memory=False), new_m)
    if sanity_csv and masks == "gt":                                   # the three-scene wiring check was run with ground-truth masks: not applicable to SAM rows
        out["sanity_agreement"] = sanity_agreement(new_m, pd.read_csv(sanity_csv, low_memory=False))
    elif sanity_csv:
        out["sanity_agreement"] = {"pass": True, "not_applicable": f"the wiring check used ground-truth masks, this batch is {masks}"}
    out["pass"] = bool(out["identity_vs_round1"]["pass"] and out["wiring"]["pass"] and out.get("budget_closure", {"pass": True})["pass"] and out.get("sanity_agreement", {"pass": True})["pass"])
    return out


# ------------------------------------------------------------------------------------------------------------------------------ components
def component_frame(d: pd.DataFrame, hb: pd.DataFrame, picks: list[tuple]) -> pd.DataFrame:
    """Item rows with the b_* columns of the chosen H settings (knob = 'H_<variant>|<setting>') plus the stock gate's own budget (knob 'gate (stock)') and the forced carve's (knob 'forced carve'), for the GT rows of rung B / P / NP.
    picks: (capture, rung, variant, setting)."""
    base = d[(d["masks"] == "gt") & (d["knob"] == "stock")]
    frames = []
    cols = list(COMPS) + ["total_ml", "area_cm2"]
    for cap, rung in sorted({(p[0], p[1]) for p in picks}):
        g = base[(base["capture"] == cap) & (base["rung"] == rung)]
        for knob, pre in (("gate (stock)", "b_"), ("forced carve", "b2_")):
            if f"{pre}total_ml" in g.columns:
                h = g.copy()
                h["knob"] = knob
                if pre != "b_":
                    for c in cols:
                        if f"{pre}{c}" in h.columns:
                            h[f"b_{c}"] = h[f"{pre}{c}"]
                frames.append(h)
    for cap, rung, var, st in sorted(set(picks)):
        g = base[(base["capture"] == cap) & (base["rung"] == rung)]
        sel = hb[(hb["variant"] == var) & (hb["setting"] == st)]
        h = g.merge(sel[KEYC + cols], on=KEYC, how="inner", suffixes=("_items", ""))
        for c in cols:
            h[f"b_{c}"] = h[c]
        h["knob"] = f"H_{var}|{st}"
        frames.append(h)
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return out


def component_tables(d: pd.DataFrame, hb: pd.DataFrame, picks: list[tuple], B: int) -> dict[str, pd.DataFrame]:
    """eval.voldial_score.budget_table over the picks, for all scenes and without the flagged scenes (their truth solid has interior surfaces: the volume is exact, the split into components is not)."""
    cf = component_frame(d, hb, picks)
    out = {}
    if not len(cf):
        return out
    for name, sub in (("all", cf), ("without_flagged", cf[~cf["scene"].isin(R.FLAGGED)])):
        boot = S.Boot(sorted(set(sub["category"].astype(str))), B=B)
        t = VS.budget_table(sub, boot)
        keys = ["masks", "rung", "capture", "sensor", "knob"]
        nf = sub.assign(_f=sub["scene"].isin(R.FLAGGED)).groupby(keys).agg(n_scenes=("scene", "nunique"), n_flagged_scenes=("_f", "sum")).reset_index()
        t = t.merge(nf, on=keys, how="left")
        t["scenes_set"] = name
        out[name] = t
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the tables
def ranked_rows(ctx: dict) -> list[dict]:
    """The candidates of one context ranked by LOCO score next to the round-1 baselines (no fitted constant: their score is their plain median)."""
    M, st, refs, rows = ctx["M"], ctx["st"], ctx["refs"], ctx["rows"]
    base = {"population": ctx["drops"]["population"], "rung": ctx["drops"]["rung"], "capture": ctx["drops"]["capture"], "masks": ctx["drops"]["masks"]}
    out = []
    plane_pl = R.pooled(M, None, refs["plane"])
    for lab, nm in (("shipped gate", "ref|stock"), ("forced carve", "ref|carve"), ("plane closing", "ref|plane")):
        pl = R.pooled(M, None, M.name_idx[nm])
        sm = R.summary(pl, st)
        dp, lo, hi = R.paired(st, pl, plane_pl)
        out.append({**base, "entry": lab, "kind": "round-1 baseline", "score": sm["score"], "lo": sm["lo"], "hi": sm["hi"], "signed_ip": sm.get("signed_ip"), "signed_v3b": sm.get("signed_v3b"), "minus_plane": dp, "minus_plane_lo": lo,
                    "minus_plane_hi": hi, "excl0": R.excludes_zero(lo, hi), "constants": 0 if nm == "ref|stock" else 1})
    if "plane_T0" in refs:
        pl = R.pooled(M, None, refs["plane_T0"])
        sm = R.summary(pl, st)
        dp, lo, hi = R.paired(st, pl, plane_pl)
        out.append({**base, "entry": "plane closing at T0 (single scan)", "kind": "round-1 baseline", "score": sm["score"], "lo": sm["lo"], "hi": sm["hi"], "signed_ip": sm.get("signed_ip"), "signed_v3b": sm.get("signed_v3b"),
                    "minus_plane": dp, "minus_plane_lo": lo, "minus_plane_hi": hi, "excl0": R.excludes_zero(lo, hi), "constants": 1})
    for r in rows:
        fam = {"HV": "H", "BS": "H + plane (same scan)", "BT": "H + plane (T0 scan)"}[r["family"]]
        for tag, nm in (("loco", "rule"), ("loco_strict", "strict")):
            out.append({**base, "entry": f"{fam}: {r['variant']} [{nm}]", "kind": "F7 LOCO", "score": r[f"{tag}_score"], "lo": r[f"{tag}_lo"], "hi": r[f"{tag}_hi"], "signed_ip": r.get(f"{tag}_signed_ip"), "signed_v3b": r.get(f"{tag}_signed_v3b"),
                        "minus_plane": r[f"{tag}_minus_plane"], "minus_plane_lo": r[f"{tag}_minus_plane_lo"], "minus_plane_hi": r[f"{tag}_minus_plane_hi"],
                        "excl0": R.excludes_zero(r[f"{tag}_minus_plane_lo"], r[f"{tag}_minus_plane_hi"]), "folds": r[f"{tag}_folds"], "constants": None})
    out.sort(key=lambda o: o["score"])
    for i, o in enumerate(out, 1):
        o["rank"] = i
    return out


def shortlist_from(ctxs: dict) -> dict:
    """docs/VOL_DIAL_F7.md 0.7: per variant and capture (rung B, all items, ground-truth masks) the in-sample rule pick, the strict pick and the setting chosen by the most LOCO folds (at most 3, no duplicates), and the rule's pick of
    BS and BT.  Written before any SAM-mask number exists."""
    out: dict = {"rung": "B", "population": "all", "masks_source_of_selection": "gt", "entries": []}
    for cap in R.CAPTURES:
        ctx = ctxs.get(("B", cap, "all"))
        if not ctx or "rows" not in ctx:
            continue
        M = ctx["M"]
        for r in ctx["rows"]:
            names = []
            if r["family"] == "HV":
                top = r["loco_top_setting"]
                for lab, nm in (("rule pick", M.cfgs[r["_jr"]]["name"]), ("strict pick", M.cfgs[r["_js"]]["name"]), ("most LOCO folds", f"HV|{r['variant']}|{top}")):
                    if nm not in [x[1] for x in names]:
                        names.append((lab, nm))
            else:
                names.append(("rule pick", M.cfgs[r["_jr"]]["name"]))
            for lab, nm in names:
                out["entries"].append({"capture": cap, "family": r["family"], "variant": r["variant"], "why": lab, "config": nm})
    return out


def diagnostics(d: pd.DataFrame) -> pd.DataFrame:
    """Harness / simulator read-outs per capture x rung x sensor (ground-truth masks, all scored items): the alignment diagnostic, the share of views with a mask, the signed error of the candidate set and of the pipeline's raw carve
    (the starting points of the H volumes) and, for two H settings, the median signed error and the share of items eroded by more than 20 %."""
    rows = []
    g0 = d[(d["masks"] == "gt") & (d["knob"] == "stock")]
    for (cap, rung, sensor), g in g0.groupby(["capture", "rung", "sensor"]):
        t = g["true_vol_ml"].astype(float).to_numpy()
        row = {"capture": cap, "rung": rung, "sensor": sensor, "items": int(len(g))}
        if "h_pts_outside_frac" in g.columns:
            row["pts_outside_frac_median"] = float(g["h_pts_outside_frac"].astype(float).median())
            row["pts_outside_frac_p90"] = float(g["h_pts_outside_frac"].astype(float).quantile(0.9))
        if "h_n_views_used" in g.columns:
            row["views_used_share_median"] = float((g["h_n_views_used"].astype(float) / g["h_n_views"].astype(float)).median())
        for col, nm in (("h_cand_ml", "candidate_set"), ("h_carve_ml", "raw_carve")):
            if col in g.columns:
                row[f"{nm}_signed_median"] = float(np.median(S.signed(g[col].astype(float).to_numpy(), t)))
        for var, key in (("only", "d2m1"), ("only", "d8m8"), ("on_carve", "d2m1"), ("deep", "d2m1"), ("free", "d2m1")):
            col = f"h_{var}_{key}_ml"
            if col in g.columns:
                sg = S.signed(g[col].astype(float).to_numpy(), t)
                row[f"{var}_{key}_signed_median"] = float(np.median(sg))
                row[f"{var}_{key}_share_below_-20pct"] = float((sg < -20.0).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def _pooled_keys(M: R.FMatrix, j: int, keys: pd.MultiIndex) -> dict:
    """The fixed configuration j on the rows `keys` (sensor, scene, item), per sensor, as pooled arrays."""
    pos = pd.MultiIndex.from_frame(M.meta[R.KEY]).get_indexer(keys)
    sens = keys.get_level_values("sensor").to_numpy()
    out = {"ape": {}, "sg": {}, "cat": {}}
    for s in M.sensors():
        sel = pos[(sens == s) & (pos >= 0)]
        out["ape"][s], out["sg"][s], out["cat"][s] = M.ape[sel, j], M.sg[sel, j], M.cat[sel]
    return out


def rung_gap_rows(ctxs: dict, pops=R.POPS) -> pd.DataFrame:
    """The cost of the pose error (B minus P) and of the depth noise (P minus NP) in points of the score, for the setting the rule picks at B (all items), for plane closing and for the shipped gate, on the items present at all three
    rungs, paired (same draws), category-cluster intervals.  Negative gaps mean that the rung with true poses / clean depth is worse."""
    rows = []
    for pop in pops:
        for cap in R.CAPTURES:
            cs = {r: ctxs.get((r, cap, pop)) for r in R.RUNGS}
            if any(c is None or "M" not in c for c in cs.values()):
                continue
            keys = cs["B"]["frame"].index
            for r in ("P", "NP"):
                keys = keys.intersection(cs[r]["frame"].index)
            if len(keys) < 4:
                continue
            Mb = cs["B"]["M"]
            pos = pd.MultiIndex.from_frame(Mb.meta[R.KEY]).get_indexer(keys)
            mask = np.zeros(len(Mb.cat), bool)
            mask[pos[pos >= 0]] = True
            st = R.FStats(Mb.subset(mask))
            for r in cs["B"]["rows"]:
                if r["family"] != "HV":
                    continue
                name = Mb.cfgs[r["_jr"]]["name"]
                for lab, nm in ((f"H {r['variant']} {name.split('|', 2)[2]}", name), ("plane closing", "ref|plane"), ("shipped gate", "ref|stock")):
                    pls = {rg: _pooled_keys(cs[rg]["M"], cs[rg]["M"].name_idx[nm], keys) for rg in R.RUNGS}
                    sc = {rg: max(S.median(pls[rg]["ape"][sn]) for sn in pls[rg]["ape"]) for rg in R.RUNGS}
                    row = {"population": pop, "capture": cap, "variant": r["variant"], "estimator": lab, "n_items": int(len(keys) // 2) if len(R.SENSORS) == 2 else int(len(keys)), **{f"score_{rg}": sc[rg] for rg in R.RUNGS}}
                    for tag, a, b in (("B_minus_P", "B", "P"), ("P_minus_NP", "P", "NP"), ("B_minus_NP", "B", "NP")):
                        dlt, lo, hi = R.paired(st, pls[a], pls[b])
                        row[tag], row[f"{tag}_lo"], row[f"{tag}_hi"], row[f"{tag}_excl0"] = dlt, lo, hi, R.excludes_zero(lo, hi)
                    rows.append(row)
    return pd.DataFrame(rows)


def run_tables(items_csv, hb_csv, out_dir, B: int = S.B_DEFAULT, rungs=R.RUNGS, pops=R.POPS, variants=R.VARIANTS, drop_scenes=()) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    d = R.prepare(pd.read_csv(items_csv, low_memory=False))
    if drop_scenes:
        d = d[~d["scene"].isin(drop_scenes)]
    ctxs: dict = {}
    fam_rows, grid, rob, conv, ranked, drops, cats = [], [], [], [], [], [], []
    for pop in pops:
        for rung in rungs:
            for cap in R.CAPTURES:
                ctx = R.analyse_context(d, cap, rung, "gt", pop, variants, B)
                ctxs[(rung, cap, pop)] = ctx
                drops.append(ctx["drops"])
                if "rows" not in ctx:
                    continue
                fam_rows += ctx["rows"]
                grid.append(ctx["grid"])
                rob.append(ctx["robust"])
                if pop == "all":
                    conv.append(R.convexity_rows(ctx, ctx["variants"]))
                    if rung == "B":
                        cats.append(R.category_rows(ctx))
                ranked += ranked_rows(ctx)
    pub = R.public_rows(fam_rows)
    for fam, name in (("HV", "hv"), ("BS", "bs"), ("BT", "bt")):
        pub[pub["family"] == fam].to_csv(out_dir / f"f7_{name}_best.csv", index=False)
    pd.concat(grid, ignore_index=True).to_csv(out_dir / "f7_grid.csv", index=False)
    pd.concat(rob, ignore_index=True).to_csv(out_dir / "f7_robustness.csv", index=False)
    if conv:
        pd.concat(conv, ignore_index=True).to_csv(out_dir / "f7_convexity.csv", index=False)
    if cats:
        pd.concat(cats, ignore_index=True).to_csv(out_dir / "f7_categories.csv", index=False)
    pd.DataFrame(ranked).to_csv(out_dir / "f7_ranked.csv", index=False)
    pd.DataFrame(drops).to_csv(out_dir / "f7_drops.csv", index=False)
    # the rule's pick at B evaluated at P and NP (fixed setting), per population
    fixed = []
    for pop in pops:
        for cap in R.CAPTURES:
            cb = ctxs.get(("B", cap, pop))
            if not cb or "rows" not in cb:
                continue
            for r in cb["rows"]:
                if r["family"] != "HV":
                    continue
                name = cb["M"].cfgs[r["_jr"]]["name"]
                for rung in rungs:
                    c2 = ctxs.get((rung, cap, pop))
                    if not c2 or "M" not in c2 or name not in c2["M"].name_idx:
                        continue
                    fixed.append({"population": pop, "capture": cap, "variant": r["variant"], "setting_chosen_at_B": name.split("|", 2)[2], "rung": rung, **R.fixed_row(c2["M"], c2["st"], name)})
    pd.DataFrame(fixed).to_csv(out_dir / "f7_fixed_at_rungs.csv", index=False)
    diagnostics(d).to_csv(out_dir / "f7_diagnostics.csv", index=False)
    rung_gap_rows(ctxs, pops).to_csv(out_dir / "f7_rung_gaps.csv", index=False)
    sl = shortlist_from(ctxs)
    if not drop_scenes:
        (out_dir.parent / "shortlist.json").write_text(json.dumps(sl, indent=1))
    # components of the picks (in-sample rule pick of HV per variant, capture and rung, all items), H_free has no budget
    if hb_csv and Path(hb_csv).exists() and not drop_scenes:
        hb = pd.read_csv(hb_csv, low_memory=False)
        picks = []
        for (rung, cap, pop), ctx in ctxs.items():
            if pop != "all" or "rows" not in ctx:
                continue
            for r in ctx["rows"]:
                if r["family"] == "HV" and r["variant"] != "free":
                    picks.append((cap, rung, r["variant"], r["pick_setting"]))
        for nm, t in component_tables(d, hb, picks, B).items():
            t.to_csv(out_dir / f"f7_components_{nm}.csv", index=False)
    return {"contexts": len(ctxs), "family_rows": len(fam_rows), "shortlist_entries": len(sl["entries"])}


# ------------------------------------------------------------------------------------------------------------------------------ SAM masks
def run_sam(items_gt_csv, items_sam_csv, shortlist_json, out_dir, B: int = S.B_DEFAULT) -> dict:
    """Rung B, the short-listed settings only: each with the chain's SAM masks and with the ground-truth masks on the SAME items (the cost of the masks, paired), the references likewise."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sl = json.loads(Path(shortlist_json).read_text())
    dg = R.prepare(pd.read_csv(items_gt_csv, low_memory=False))
    ds = R.prepare(pd.read_csv(items_sam_csv, low_memory=False))
    rows, refrows, usage = [], [], []
    for cap in R.CAPTURES:
        ent = [e for e in sl["entries"] if e["capture"] == cap]
        if not ent:
            continue
        variants = sorted({e["variant"] for e in ent})
        fg, fs = R.context_frame(dg, cap, "B", "gt"), R.context_frame(ds, cap, "B", "sam")
        keys = fg.index.intersection(fs.index)
        two = any(e["family"] == "BT" for e in ent)
        planes = {}
        if two:
            for tag, dd, mm in (("gt", dg, "gt"), ("sam", ds, "sam")):
                t0 = R.context_frame(dd, "T0", "B", mm)
                planes[tag] = pd.Series(np.where(np.isfinite(t0["v_plane"].astype(float).to_numpy()), t0["v_plane"].astype(float).to_numpy(), t0["v_stock"].astype(float).to_numpy()), index=t0.index)
            keys = keys.intersection(planes["gt"].index).intersection(planes["sam"].index)
        cols = [R.hcol(v, dd, mm) for v in variants for dd, mm in R.GRID]
        okg = np.isfinite(fg.loc[keys, cols].astype(float).to_numpy()).all(axis=1)
        oks = np.isfinite(fs.loc[keys, cols].astype(float).to_numpy()).all(axis=1)
        keys = keys[okg & oks]
        fg, fs = fg.loc[keys].sort_index(), fs.loc[keys].sort_index()
        if not len(keys):
            continue
        Mg, _ = R.build_matrix(fg, variants, planes.get("gt"))
        Ms, _ = R.build_matrix(fs, variants, planes.get("sam"))
        st = R.FStats(Ms, B)
        usage.append({"capture": cap, "rows_common": int(len(keys)), "rows_gt": int(len(R.context_frame(dg, cap, "B", "gt"))), "rows_sam": int(len(R.context_frame(ds, cap, "B", "sam"))),
                      "views_used_share_sam": float((fs["h_n_views_used"].astype(float) / fs["h_n_views"].astype(float)).median()) if "h_n_views_used" in fs.columns else None,
                      "views_used_share_gt": float((fg["h_n_views_used"].astype(float) / fg["h_n_views"].astype(float)).median()) if "h_n_views_used" in fg.columns else None,
                      "pts_outside_frac_median_sam": float(fs["h_pts_outside_frac"].astype(float).median()) if "h_pts_outside_frac" in fs.columns else None,
                      "pts_outside_frac_median_gt": float(fg["h_pts_outside_frac"].astype(float).median()) if "h_pts_outside_frac" in fg.columns else None})
        plane_s = R.pooled(Ms, None, Ms.name_idx["ref|plane"])
        names = [("reference", "gate", "ref|stock"), ("reference", "carve", "ref|carve"), ("reference", "plane", "ref|plane")]
        if two:
            names.append(("reference", "plane_T0", "ref|plane_T0"))
        for e in ent:
            names.append((e["why"], e["variant"], e["config"]))
        for why, var, nm in names:
            js, jg = Ms.name_idx[nm], Mg.name_idx[nm]
            pls, plg = R.pooled(Ms, None, js), R.pooled(Mg, None, jg)
            sm_s, sm_g = R.summary(pls, st), R.summary(plg, st)
            cost, clo, chi = R.paired(st, pls, plg)
            dpl, plo, phi = R.paired(st, pls, plane_s)
            row = {"capture": cap, "why": why, "variant": var, "config": nm, "n_items": int(len(keys)), "sam_score": sm_s["score"], "sam_lo": sm_s["lo"], "sam_hi": sm_s["hi"], "gt_score": sm_g["score"], "gt_lo": sm_g["lo"], "gt_hi": sm_g["hi"],
                   "mask_cost": cost, "mask_cost_lo": clo, "mask_cost_hi": chi, "mask_cost_excl0": R.excludes_zero(clo, chi), "sam_minus_plane_sam": dpl, "sam_minus_plane_lo": plo, "sam_minus_plane_hi": phi,
                   "sam_minus_plane_excl0": R.excludes_zero(plo, phi)}
            for s in Ms.sensors():
                row[f"sam_signed_{s}"], row[f"sam_p90_{s}"], row[f"gt_signed_{s}"], row[f"gt_p90_{s}"] = sm_s[f"signed_{s}"], sm_s[f"p90_{s}"], sm_g[f"signed_{s}"], sm_g[f"p90_{s}"]
            rows.append(row)
    pd.DataFrame(rows).to_csv(out_dir / "f7_sam.csv", index=False)
    pd.DataFrame(usage).to_csv(out_dir / "f7_sam_usage.csv", index=False)
    # item recall of the SAM cells (ground-truth foods found), counted, not scored
    rec = ds.groupby(["capture", "sensor"]).size().rename("scored_items_sam").reset_index()
    rec.to_csv(out_dir / "f7_sam_items.csv", index=False)
    return {"rows": len(rows)}


def cost_summary(roots, sacct_path=None) -> dict:
    """What the batch cost, from the cell JSONs (`seconds` = the cell's wall time, `hull_info` = seconds of the F7 part and of the extra budget rows per carve run) and, when given, the raw `sacct -P` lines of the array
    (Elapsed of the tasks, MaxRSS of the batch steps)."""
    import glob
    cells, f7s, bs, by = [], [], [], {}
    for r in roots:
        for f in sorted(glob.glob(str(Path(r) / "*" / "s*.json"))):
            j = json.loads(Path(f).read_text())
            if "error" in j or "seconds" not in j:
                continue
            cells.append(float(j["seconds"]))
            by.setdefault(f"{j.get('rung')}|{j.get('capture')}", []).append(float(j["seconds"]))
            hi = j.get("hull_info") or {}
            f7s += [hi[k] for k in ("seconds_run1", "seconds_run2") if hi.get(k) is not None]
            bs += [hi[k] for k in ("budget_seconds_run1", "budget_seconds_run2") if hi.get(k) is not None and hi.get(k.replace("budget_", "")) is not None]

    def q(v):
        return None if not v else {"n": len(v), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "max": float(max(v)), "sum": float(sum(v))}
    out = {"cell_seconds": q(cells), "f7_seconds_per_carve_run": q(f7s), "budget_seconds_per_carve_run": q(bs), "cell_seconds_by_rung_capture": {k: q(v) for k, v in sorted(by.items())}}
    if sacct_path and Path(sacct_path).exists():
        def secs(t):
            t = t.strip()
            d, _, hms = t.partition("-") if "-" in t else ("0", "", t)
            h, m, s_ = (hms.split(":") + ["0", "0"])[:3] if hms.count(":") == 2 else ("0", *hms.split(":"))
            return int(d) * 86400 + int(h) * 3600 + int(m) * 60 + float(s_)

        def kb(t):
            t = t.strip()
            return float(t[:-1]) / 1024.0 if t.endswith("K") else float(t[:-1]) if t.endswith("M") else float(t[:-1]) * 1024.0 if t.endswith("G") else float("nan")
        el, rss = [], []
        for ln in Path(sacct_path).read_text().splitlines()[1:]:
            p = ln.split("|")
            if len(p) < 4 or p[3] != "COMPLETED":
                continue
            if "." not in p[0] and p[1]:
                el.append(secs(p[1]))
            if p[0].endswith(".batch") and p[2]:
                rss.append(kb(p[2]))
        out["task_elapsed_seconds"] = q(el)
        out["batch_maxrss_mb"] = q([x for x in rss if np.isfinite(x)])
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("check")
    c.add_argument("--items", type=Path, required=True)
    c.add_argument("--r1-items", type=Path, required=True)
    c.add_argument("--roots", nargs="+", type=Path, required=True)
    c.add_argument("--hullbudget", type=Path, default=None)
    c.add_argument("--sanity", type=Path, default=None)
    c.add_argument("--masks", default="gt")
    c.add_argument("--out", type=Path, required=True)
    t = sp.add_parser("tables")
    t.add_argument("--items", type=Path, required=True)
    t.add_argument("--hullbudget", type=Path, default=None)
    t.add_argument("--out-dir", type=Path, required=True)
    t.add_argument("--B", type=int, default=S.B_DEFAULT)
    t.add_argument("--without-flagged", action="store_true", help="drop the six flagged scenes (A5) from every context: a sensitivity run, writes no short list and no component tables")
    k = sp.add_parser("cost")
    k.add_argument("--roots", nargs="+", type=Path, required=True)
    k.add_argument("--sacct", type=Path, default=None)
    k.add_argument("--out", type=Path, required=True)
    s = sp.add_parser("sam")
    s.add_argument("--items-gt", type=Path, required=True)
    s.add_argument("--items-sam", type=Path, required=True)
    s.add_argument("--shortlist", type=Path, required=True)
    s.add_argument("--out-dir", type=Path, required=True)
    s.add_argument("--B", type=int, default=S.B_DEFAULT)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        res = run_checks(a.items, a.r1_items, a.roots, a.hullbudget, a.sanity, a.masks)
        a.out.write_text(json.dumps(res, indent=1, default=str))
        print(json.dumps({k: (v.get("pass") if isinstance(v, dict) else v) for k, v in res.items() if k in ("identity_vs_round1", "wiring", "budget_closure", "sanity_agreement", "pass")}))
        raise SystemExit(0 if res["pass"] else 1)
    if a.cmd == "cost":
        res = cost_summary(a.roots, a.sacct)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps({k: (v if k != "cell_seconds_by_rung_capture" else "...") for k, v in res.items()})[:600])
        return
    if a.cmd == "tables":
        print(json.dumps(run_tables(a.items, a.hullbudget, a.out_dir, a.B, drop_scenes=R.FLAGGED if a.without_flagged else ())))
    else:
        print(json.dumps(run_sam(a.items_gt, a.items_sam, a.shortlist, a.out_dir, a.B)))


if __name__ == "__main__":
    main()
