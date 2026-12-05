"""voldial_r2a_run: the driver of the offline analysis of round 2a (docs/VOL_DIAL.md A4 and its readings).  numpy / pandas only; DEV rows only.

    python -m tools.voldial_r2a_run analyse --items1 results/voldial/round1/r1_items.csv --out results/voldial/round2a/tables
        [--items2 R2A_ITEMS.csv] [--f9 2=F9K2_ITEMS.csv,0.5=F9K05_ITEMS.csv,0.75=F9K075_ITEMS.csv] [--real-dir DIR/real] [--real-cells results/corrfit_real/real_cells.csv]
        [--sam-items2 SAM_R2A_ITEMS.csv] [--boot 10000] [--extended]

--items1  the round-1 rows (GT and SAM masks, stock knob set); --items2 the collected rows of batch r2a (the F5 knob sets and the verification sample); --f9 the collected wrapper batches (F9 re-runs, scale = value);
--real-dir the real-cell runs of batch r2a (G3); --sam-items2 the collected SAM-mask rows of the F5 knob sets the short list needs.  Everything not given is skipped and said so in the report.
Writes into --out: identity.json, families_best.csv (per masks x context x population x family), ranked.csv, grids.csv (every configuration of every family), by_sensor.csv, shortlist.csv, sam_shortlist.csv, union_loco.csv,
g3.csv, zero_carve_rows.csv (the rows whose carve removed the whole item), g3_f5_sets.csv (G3 of every F5 knob set: gate and forced carve under the set), ranked_all.csv (ONE ranked list: the best setting of every family and the references per context and population, LOCO score, paired differences, guards, SAM-mask score), extended_f34.csv (--extended: a wider F3 x F4 grid, descriptive only, NOT part of A4), meta.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_r2a as R
from eval import voldial_r2a_io as IO
from eval import voldial_score as VS
from eval import voldial_stats as S

POPS = ("all", "ge20")
SINGLE_FAMS = ("F2", "F9", "BL", "F34", "P3", "P5", "F5", "F5F34")


def read_f9(spec: str | None) -> dict[float, pd.DataFrame]:
    out = {}
    for part in (spec or "").split(","):
        if part.strip():
            k, p = part.split("=", 1)
            out[float(k)] = pd.read_csv(p, low_memory=False)
    return out


def read_items(paths) -> pd.DataFrame | None:
    """Collected item rows of one or more batches, concatenated; the same (scene, item, capture, sensor, rung, masks, knob) row may not occur twice (a cell belongs to one batch)."""
    if not paths:
        return None
    d = pd.concat([pd.read_csv(p, low_memory=False) for p in paths], ignore_index=True)
    if (d["split"] == "TEST").any():
        raise SystemExit("TEST rows in an items file")
    key = [c for c in ("scene", "item_id", "capture", "sensor", "rung", "masks", "knob") if c in d.columns]
    if d.duplicated(key).any():
        raise SystemExit(f"duplicated rows over {key} across the items files: {int(d.duplicated(key).sum())}")
    return d


def f5_offline_identity(items2: pd.DataFrame) -> tuple[dict, bool]:
    """The hidden x shell grid on top of an F5 knob set is computed from that set's own stored carve terms: at hidden scale = shell scale = 1 the formula must give the set's own stored forced-carve volume and its
    own shipped-gate volume (<= 1e-6 mL per row), for every F5 knob set and capture present (ground-truth masks, rung B)."""
    out = {}
    for mk, vf in IO.F5_SETS:
        name = IO.f5_name(mk, vf)
        for cap in ("T2", "T6"):
            if not ((items2["knob"] == name) & (items2["capture"] == cap) & (items2["masks"] == "gt")).any():
                continue
            Tk = R.term_frame(items2, cap, "gt", name)
            vc = R.carve_f34(Tk, 1.0, 1.0)
            out[f"{name}|{cap}"] = {"rows": int(len(Tk)), "n_nonfinite": int((~np.isfinite(vc)).sum()), "n_zero_carve_rows_without_terms": int((~np.isfinite(Tk["b2_carve_raw_ml"].to_numpy(float)) & (Tk["v_carve"].to_numpy(float) <= 0.0)).sum()),
                                    "n_rows_without_terms": int((~np.isfinite(Tk["b2_carve_raw_ml"].to_numpy(float))).sum()), "carve_f34_at_1_1_vs_v_carve_max_abs": float(np.nanmax(np.abs(vc - Tk["v_carve"].to_numpy(float)))),
                                    "gate_with_carve_vs_v_stock_max_abs": float(np.nanmax(np.abs(R.gate_with(Tk, vc) - Tk["v_stock"].to_numpy(float))))}
    ok = bool(out) and all(v["carve_f34_at_1_1_vs_v_carve_max_abs"] <= 1e-6 and v["gate_with_carve_vs_v_stock_max_abs"] <= 1e-6 and v["n_nonfinite"] == 0 and v["n_rows_without_terms"] == v["n_zero_carve_rows_without_terms"]
                    for v in out.values())
    return out, ok


def compare_tables(dir_a: Path, dir_b: Path) -> dict:
    """The part-(a) rows (every family but F5 and F5 x F3 x F4) of `families_best.csv` in two table directories, row by row: the largest absolute difference per numeric column and the string columns that differ.  Used to
    show that the final tables reproduce the committed offline tables of part (a) (same code, same seed, same B)."""
    key = ["masks", "context", "pop", "family"]
    fa, fb = (pd.read_csv(d / "families_best.csv") for d in (dir_a, dir_b))
    fa, fb = (f[~f["family"].isin(["F5", "F5F34"])] for f in (fa, fb))
    m = fa.merge(fb, on=key, suffixes=("_a", "_b"))
    out = {"rows_a": int(len(fa)), "rows_b": int(len(fb)), "rows_matched": int(len(m)), "numeric_max_abs_diff": {}, "string_columns_that_differ": {}}
    for c in fa.columns:
        if c in key or f"{c}_b" not in m.columns:
            continue
        a, b = m[f"{c}_a"], m[f"{c}_b"]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            both = a.notna() & b.notna()
            d = float(np.abs(a[both].astype(float) - b[both].astype(float)).max()) if both.any() else 0.0
            out["numeric_max_abs_diff"][c] = d
            if int((a.isna() != b.isna()).sum()):
                out["string_columns_that_differ"][c + " (nan pattern)"] = int((a.isna() != b.isna()).sum())
        else:
            n = int((a.fillna("").astype(str) != b.fillna("").astype(str)).sum())
            if n:
                out["string_columns_that_differ"][c] = n
    out["numeric_max_abs_diff_overall"] = max(out["numeric_max_abs_diff"].values()) if out["numeric_max_abs_diff"] else 0.0
    return out


def t2_vote0_vs_stock_vote(items1: pd.DataFrame, items2: pd.DataFrame) -> dict:
    """A3 item 3: the vote fraction 0 gives min_votes = max(2, ceil(0 x n_views)) = 2, and the shipped 0.05 gives 2 at 24 and 32 frames: at T2 the cells at vote fraction 0 are repeats of the stock-vote cells.  The largest
    absolute difference of the stock-gate and forced-carve volumes between them, per margin factor (the stock margin from the round-1 rows)."""
    out = {}
    for mk in R.MK_GRID:
        n0, n1 = IO.f5_name(mk, 0.0), (IO.f5_name(mk, R.VOTE_STOCK) if mk != 1.0 else "stock")
        a = R.term_frame(items2, "T2", "gt", n0)
        b = R.term_frame(items1 if mk == 1.0 else items2, "T2", "gt", n1)
        m = a.merge(b, on=R.KEY, suffixes=("_0", "_s"))
        out[f"margin {mk:g}: {n0} vs {n1}"] = {"rows": int(len(m)), "max_abs_v_stock": float(np.abs(m["v_stock_0"] - m["v_stock_s"]).max()), "max_abs_v_carve": float(np.abs(m["v_carve_0"] - m["v_carve_s"]).max())}
    return out


def check_dropped(meta: dict, allow: bool = False) -> dict:
    """Rows dropped by the alignment of the stock frame with the F5 knob-set frames (a cell missing in one knob set, or rows that differ between the sets) are an error unless allowed: with the collection gate
    clean (0 missing cells) no row may be dropped.  Returns {context: rows dropped}."""
    bad = {k: int(v["dropped"]) for k, v in meta.items() if v.get("dropped")}
    if bad and not allow:
        raise SystemExit(f"rows dropped by the alignment of the F5 knob-set frames {bad}: cells are missing or the knob sets differ in their rows; fix the batch, or pass --allow-dropped")
    return bad


def contexts(items1: pd.DataFrame, items2: pd.DataFrame | None, f9: dict[float, pd.DataFrame], masks: str, sam_items2: pd.DataFrame | None = None) -> tuple[dict, dict]:
    """{context: (Matrix2 over all items, Cfgs, extra info)} for the three captures and the three two-scan pairs under one mask source; the F5 knob sets need their rows (GT: items2, SAM: sam_items2)."""
    src2 = items2 if masks == "gt" else sam_items2
    out, meta = {}, {}
    T = {c: R.term_frame(items1, c, masks) for c in R.CAPTURES}
    for cap in R.CAPTURES:
        f5, info5 = None, {}
        Tc = T[cap]
        if src2 is not None and cap in ("T2", "T6"):
            Tc, f5, info5 = IO.f5_frames(src2, cap, T[cap], masks)
            f5 = f5 or None
        rr = IO.f9_reruns(f9, cap) if (f9 and masks == "gt") else None
        C, info = R.build_single(Tc, f5, rr)
        M = R.Matrix2(Tc, C)
        out[cap] = (M, C)
        meta[cap] = {**info, **info5, "rows": len(Tc)}
    for a, b, x in R.PAIRS:
        C, A = R.build_pair(T[a], T[b], x)
        name = R.pair_name(a, b, x)
        out[name] = (R.Matrix2(A, C), C)
        meta[name] = {"rows": len(A), "a": a, "b": b, "x": x}
    return out, meta


def refs_for(ctx: str, M: R.Matrix2) -> dict[str, int]:
    if "+" in ctx:
        a, b = ctx.split("+")[0][:2], ctx.split("+")[1][:2]
        refs = {"gate": M.stock_idx, "plane_first": M.name_idx[f"{a}plane|ref"], "plane_later": M.name_idx[f"{b}plane|ref"]}
        return refs
    return R.references(M)


def families_of(ctx: str) -> tuple[str, ...]:
    return ("TS",) if "+" in ctx else SINGLE_FAMS


def run_pop(masks: str, ctx: str, M0: R.Matrix2, pop: str, B: int, want_grid: bool) -> dict:
    M = R.population(M0, pop)
    st = R.Stats(M, B)
    refs = refs_for(ctx, M)
    res = {"matrix": M, "stats": st, "refs": refs, "fam": [], "grid": [], "rank": None}
    for fam in families_of(ctx):
        if int(M.family_mask(fam).sum()) <= 1:
            continue
        r = R.family_result(M, st, fam, refs)
        res["fam"].append({"masks": masks, "context": ctx, "pop": pop, "n_items": int(len(M.true) // len(M.sensors())), "n_cats": len(set(M.cat)), **r})
        if want_grid:
            g = R.grid_table(M, st, fam)
            g.insert(0, "family", fam)
            g.insert(0, "pop", pop)
            g.insert(0, "context", ctx)
            g.insert(0, "masks", masks)
            res["grid"].append(g)
    rk = R.rank_table(M, st, refs, top=12)
    for c, v in (("pop", pop), ("context", ctx), ("masks", masks)):
        rk.insert(0, c, v)
    res["rank"] = rk
    return res


def union_loco(M: R.Matrix2, st: R.Stats, refs: dict) -> dict:
    """The leave-one-category-out score of the PROCEDURE over every configuration of the matrix, with and without G1 / G2 as admissibility (information for the planner, not a selection)."""
    out = {}
    allc = M.candidate_mask()
    for tag, guards in (("unguarded", False), ("guarded", True)):
        lo = R.loco(M, allc, use_guards=guards)
        pl = R.pooled(M, lo)
        out[f"{tag}_score"] = max(float(np.median(pl["ape"][s])) for s in pl["ape"])
        rep = st.rep_pred(pl["ape"], pl["cat"])
        out[f"{tag}_lo"], out[f"{tag}_hi"] = S.interval(rep)
        for rn, ri in refs.items():
            pr = R.pooled(M, lo, ri)
            d = out[f"{tag}_score"] - max(float(np.median(pr["ape"][s])) for s in pr["ape"])
            lo2, hi2 = S.interval(rep - st.rep_pred(pr["ape"], pr["cat"]))
            out[f"{tag}_d_{rn}"], out[f"{tag}_d_{rn}_lo"], out[f"{tag}_d_{rn}_hi"] = d, lo2, hi2
        gp = R.guards_pooled(M, pl)
        out[f"{tag}_g1"], out[f"{tag}_g2"] = gp["g1"], gp["g2"]
        names = pd.Series([M.names[j] for j in lo["chosen"].values()]).value_counts()
        out[f"{tag}_folds_stock"] = int(names.get(R.STOCK_NAME, 0))
        out[f"{tag}_folds_top"] = "; ".join(f"{n} x{c}" for n, c in names.head(4).items())
        out[f"{tag}_folds_not_stock"] = int(len(lo["chosen"]) - names.get(R.STOCK_NAME, 0))
    return out


def _sam_columns(sam_res: dict, key: tuple, config: str) -> dict:
    """The same configuration scored with the chain's SAM masks (the SAM matrix of the same context and population): score, interval, per-sensor medians and signed medians, paired differences to the references.
    Empty if the SAM rows of the configuration do not exist (an F5 knob set without SAM cells, or no SAM rows)."""
    if key not in sam_res:
        return {}
    Ms, sts, refs = sam_res[key]["matrix"], sam_res[key]["stats"], sam_res[key]["refs"]
    if config not in Ms.name_idx:
        return {"sam_note": "no SAM-mask rows for this configuration"}
    j = Ms.name_idx[config]
    ss = R.score_summary(Ms, sts, j)
    out = {"sam_score": ss["score"], "sam_lo": ss["score_lo"], "sam_hi": ss["score_hi"], "sam_median_ip": ss["median_ip"], "sam_median_v3b": ss["median_v3b"], "sam_signed_ip": ss["signed_ip"], "sam_signed_v3b": ss["signed_v3b"]}
    for rn, ri in refs.items():
        if rn in ("gate", "plane", "plane_first", "plane_later"):
            d, lo, hi = R.delta(sts, j, ri)
            out[f"sam_d_{rn}"], out[f"sam_d_{rn}_lo"], out[f"sam_d_{rn}_hi"] = d, lo, hi
    return out


def ranked_all(gt_res: dict, sam_res: dict, g3_rows: list[dict]) -> pd.DataFrame:
    """ONE ranked list of everything round 2a measured (the planner's request): per population and context, one row per family (the best setting of the family by the rule of 0.7 in-sample, its leave-one-category-out
    score with interval, the signed LOCO medians, the paired LOCO difference to plain plane closing at the same capture (a two-scan blend: to the first and to the later capture's plane closing) and to the shipped gate,
    the changed constants of that setting, G1 / G2 in-sample and on the LOCO predictions, G3 on the four real cells, the grid edges, the same configuration with the chain's SAM masks), plus the references (shipped gate,
    plain plane closing, forced carve, of the single captures; a fixed configuration has no fitted constant: its LOCO score is its score).  Ranked within a population by the LOCO score."""
    g3m = {r["config"]: r.get("g3") for r in g3_rows}
    rows = []
    for (ctx, pop), res in gt_res.items():
        M, st, refs = res["matrix"], res["stats"], res["refs"]
        key = (ctx, pop)
        for fr in res["fam"]:
            r = {"masks": "gt", "context": ctx, "pop": pop, "kind": "family best", "family": fr["family"], "config": fr["best"], "changes": fr["changes"], "n_items": fr["n_items"], "n_cats": fr["n_cats"],
                 "loco_score": fr["loco_score"], "loco_lo": fr["loco_lo"], "loco_hi": fr["loco_hi"], "loco_median_ip": fr["loco_median_ip"], "loco_median_v3b": fr["loco_median_v3b"], "loco_signed_ip": fr["loco_signed_ip"],
                 "loco_signed_v3b": fr["loco_signed_v3b"], "insample_score": fr["score"], "insample_lo": fr["score_lo"], "insample_hi": fr["score_hi"], "insample_signed_ip": fr["signed_ip"], "insample_signed_v3b": fr["signed_v3b"],
                 "g1_loco": fr["loco_g1"], "g2_loco": fr["loco_g2"], "g1_insample": fr["g1"], "g2_insample": fr["g2"], "g3_real": g3m.get(fr["best"]), "edges_best": fr["edges"], "edges_folds": fr["fold_edges"],
                 "folds_stock": fr["folds_stock"], "folds": fr["folds"]}
            for rn in ("gate", "plane", "plane_first", "plane_later"):
                if f"loco_d_{rn}" in fr:
                    r[f"d_{rn}"], r[f"d_{rn}_lo"], r[f"d_{rn}_hi"] = fr[f"loco_d_{rn}"], fr[f"loco_d_{rn}_lo"], fr[f"loco_d_{rn}_hi"]
            r.update(_sam_columns(sam_res, key, fr["best"]))
            rows.append(r)
        ref_idx = {} if "+" in ctx else dict(refs)             # the references of a two-scan context are the single-capture estimators, listed under their own capture
        if "+" not in ctx and "carve|stock" in M.name_idx:
            ref_idx["carve"] = M.name_idx["carve|stock"]
        for rn, j in ref_idx.items():
            ss = R.score_summary(M, st, j)
            gi = R.guards_in_sample(M, j)
            name = M.names[j]
            r = {"masks": "gt", "context": ctx, "pop": pop, "kind": "reference", "family": rn, "config": name, "changes": M.cfgs[j]["changes"], "n_items": int(len(M.true) // len(M.sensors())), "n_cats": len(set(M.cat)),
                 "loco_score": ss["score"], "loco_lo": ss["score_lo"], "loco_hi": ss["score_hi"], "loco_median_ip": ss["median_ip"], "loco_median_v3b": ss["median_v3b"], "loco_signed_ip": ss["signed_ip"], "loco_signed_v3b": ss["signed_v3b"],
                 "insample_score": ss["score"], "insample_lo": ss["score_lo"], "insample_hi": ss["score_hi"], "insample_signed_ip": ss["signed_ip"], "insample_signed_v3b": ss["signed_v3b"],
                 "g1_loco": gi["g1"], "g2_loco": gi["g2"], "g1_insample": gi["g1"], "g2_insample": gi["g2"], "g3_real": g3m.get(name), "edges_best": "", "edges_folds": "", "folds_stock": np.nan, "folds": np.nan}
            for pn in ("gate", "plane", "plane_first", "plane_later"):
                if pn in refs:
                    d, lo, hi = R.delta(st, j, refs[pn])
                    r[f"d_{pn}"], r[f"d_{pn}_lo"], r[f"d_{pn}_hi"] = d, lo, hi
            r.update(_sam_columns(sam_res, key, name))
            rows.append(r)
    df = pd.DataFrame(rows)
    df["rank"] = df.groupby("pop")["loco_score"].rank(method="first").astype(int)
    return df.sort_values(["pop", "rank"], kind="stable").reset_index(drop=True)


def shortlist_names(M: R.Matrix2, n: int = 3) -> list[dict]:
    """The first n candidates of the rule of 0.7 in-sample with G1 / G2 as admissibility and the first n without the guards (A4 readings item 9), without duplicates."""
    rows = np.ones(len(M.true), bool)
    out, seen = [], set()
    for tag, guards in (("guarded", True), ("unguarded", False)):
        for i, c in enumerate(VS.rank_candidates(M, rows, n, use_guards=guards, subset=M.candidate_mask())):
            if c["config"] not in seen:
                seen.add(c["config"])
                out.append({"config": c["config"], "rule": f"{tag} #{i + 1}", "score": c["score"], "changes": c["changes"]})
    if R.STOCK_NAME not in seen:
        out.append({"config": R.STOCK_NAME, "rule": "reference", "score": float("nan"), "changes": 0})
    return out


def needed_f5(name: str, C: R.Cfgs) -> list[str]:
    p = C.info[name]["params"]
    mk, vf = p.get("mk"), p.get("vf")
    if (mk is not None and abs(mk - 1.0) > 1e-12) or (vf is not None and abs(vf - R.VOTE_STOCK) > 1e-12):
        return [R.knob_label(mk=mk, vf=vf)]
    return []


def extended_f34(M0: R.Matrix2, pop: str) -> list[dict]:
    """Descriptive only (not A4): the in-sample best (h, s) over a wider grid, to say how far beyond the A4 grid a constant at its edge would go."""
    hs = np.arange(0.0, 4.01, 0.25)
    ss = np.arange(0.0, 4.01, 0.25)
    rows = []
    mask = (M0.true >= R.SMALL_ML) if pop == "ge20" else np.ones(len(M0.true), bool)
    Tm = M0.meta[mask].reset_index(drop=True)
    best = {}
    for est in ("carve", "stock"):
        res = []
        for h in hs:
            for s in ss:
                v = R.carve_f34(Tm, h, s)
                v = v if est == "carve" else R.gate_with(Tm, v)
                tr = Tm["true_vol_ml"].to_numpy(float)
                a = 100 * np.abs(v - tr) / tr
                sens = Tm["sensor"].to_numpy()
                med = {sn: float(np.median(a[sens == sn])) for sn in R.SENSORS}
                sg = {sn: float(np.median(100 * (v - tr)[sens == sn] / tr[sens == sn])) for sn in R.SENSORS}
                res.append((max(med.values()), h, s, med, sg))
        res.sort(key=lambda r: (r[0], r[1] + r[2]))
        sc, h, s, med, sg = res[0]
        rows.append({"est": est, "best_h": float(h), "best_s": float(s), "score": sc, "median_ip": med["ip"], "median_v3b": med["v3b"], "signed_ip": sg["ip"], "signed_v3b": sg["v3b"], "grid": "h 0..4, s 0..4 step 0.25"})
    return rows


def margin_floor_share(items1: pd.DataFrame) -> pd.DataFrame:
    """Per capture x sensor (ground-truth masks, rung B, round-1 stock rows, one row per scan): the share of scans whose margin k x sigma_hat is below the 1 mm floor (the margin factor is inert there), for the three F5 margin factors."""
    g = items1[(items1["masks"] == "gt") & (items1["rung"] == "B") & (items1["knob"] == "stock") & (items1["split"] == "DEV") & items1["scored"].astype(bool) & (items1["n_gt"] == 1)].drop_duplicates(["scene", "capture", "sensor"])
    rows = []
    for (cap, sen), x in g.groupby(["capture", "sensor"]):
        sg = x["sigma_mm"].astype(float).to_numpy()
        for k in R.MK_GRID:
            rows.append({"capture": cap, "sensor": sen, "margin_factor": k, "scans": len(x), "share_below_floor": float((k * sg <= 1.0).mean()), "sigma_hat_median_mm": float(np.median(sg)), "sigma_hat_min_mm": float(sg.min()), "sigma_hat_max_mm": float(sg.max())})
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a_ = sp.add_parser("analyse")
    a_.add_argument("--items1", type=Path, required=True)
    a_.add_argument("--items2", type=Path, nargs="+", default=None, help="collected rows of batch r2a (and of r2a_mk25, amendment A6): one or more files, concatenated")
    a_.add_argument("--sam-items2", type=Path, nargs="+", default=None, help="collected SAM-mask rows of the F5 knob sets (one or more files, concatenated)")
    a_.add_argument("--f9", default=None)
    a_.add_argument("--real-dir", type=Path, default=None)
    a_.add_argument("--real-cells", type=Path, default=Path("results/corrfit_real/real_cells.csv"))
    a_.add_argument("--out", type=Path, required=True)
    a_.add_argument("--boot", type=int, default=S.B_DEFAULT)
    a_.add_argument("--extended", action="store_true")
    a_.add_argument("--allow-dropped", action="store_true", help="do not stop when the F5 knob-set frames lose rows in the alignment (cells missing)")
    c_ = sp.add_parser("compare", help="compare the part-(a) rows of two table directories (families_best.csv)")
    c_.add_argument("--a", type=Path, required=True)
    c_.add_argument("--b", type=Path, required=True)
    c_.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "compare":
        res = compare_tables(a.a, a.b)
        a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "numeric_max_abs_diff"}))
        return
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    items1 = pd.read_csv(a.items1, low_memory=False)
    if (items1["split"] == "TEST").any():
        raise SystemExit("TEST rows in the items file")
    items2 = read_items(a.items2)
    sam2 = read_items(a.sam_items2)
    f9 = read_f9(a.f9)
    meta: dict = {"items1": str(a.items1), "items2": [str(p) for p in a.items2] if a.items2 else None, "sam_items2": [str(p) for p in a.sam_items2] if a.sam_items2 else None, "f9": sorted(f9), "boot": a.boot}

    # ---------------------------------------------------------------- identity and verification
    ident: dict = {}
    if items2 is not None:
        ident["stock_identity_r2a_vs_round1"] = IO.verify_stock_identity(items2, items1)
        ident["f5_plane_unchanged"] = IO.verify_f5_plane(items2, items1)
        ident["f5_offline_identity_at_each_knob_set"], ident["f5_offline_identity_ok"] = f5_offline_identity(items2)
        ident["t2_vote_fraction_0_vs_stock_vote"] = t2_vote0_vs_stock_vote(items1, items2)
        ver = []
        for knob, hs_, ss_, mk_, vf_, base in (("hs0_ss2", 0.0, 2.0, None, None, None), ("hs1.5_ss0", 1.5, 0.0, None, None, None), ("hs0.5_ss1.5", 0.5, 1.5, None, None, None), ("hs0.25_ss0.5", 0.25, 0.5, None, None, None),
                                               ("hs0.5_ss1.5_mk0.75_vf0", 0.5, 1.5, 0.75, 0.0, "mk0.75_vf0")):
            if (items2["knob"] == knob).any():
                ver.append(IO.verify_f34(items2, items1, knob, hs_, ss_, mk_, vf_, base))
        ident["f34_offline_vs_rerun"] = ver
    ident["f9_offline_vs_rerun"] = [IO.verify_f9(d, items1, k) for k, d in sorted(f9.items())]
    # offline identity at stock on every row (the 1e-6 mL gate of A4)
    chk = {}
    for masks in ("gt", "sam"):
        for cap in R.CAPTURES:
            T = R.term_frame(items1, cap, masks)
            chk[f"{masks}_{cap}"] = {"f34_at_1_1_vs_v_carve_max_abs": float(np.abs(R.carve_f34(T, 1.0, 1.0) - T["v_carve"]).max()), "f9_at_1_vs_v_plane_max_abs": float(np.abs(R.plane_k(T, 1.0) - T["v_plane"]).max()),
                                     "rows": len(T), "floored_plane_rows": int(R.floored_rows(T).sum())}
    ident["offline_identity_at_stock"] = chk
    ident["offline_identity_ok"] = bool(all(v["f34_at_1_1_vs_v_carve_max_abs"] <= 1e-6 and v["f9_at_1_vs_v_plane_max_abs"] <= 1e-6 for v in chk.values()))
    (out / "identity.json").write_text(json.dumps(ident, indent=1, default=float))
    if items2 is not None:                       # carves that removed the whole item (volume 0, no budget row): listed, they are part of the F5 result
        z = items2[(items2["masks"] == "gt") & (items2["rung"] == "B") & items2["b2_carve_raw_ml"].isna() & (items2["v_carve"].astype(float) <= 0.0)]
        keep = [c for c in ("knob", "capture", "sensor", "scene", "category", "object", "true_vol_ml", "gate_used", "v_stock", "v_carve", "v_plane", "v_env") if c in z.columns]
        z[keep].sort_values(["knob", "capture", "sensor", "scene"]).to_csv(out / "zero_carve_rows.csv", index=False)

    # ---------------------------------------------------------------- contexts, families, ranks
    fam_rows, rank_rows, grid_rows, union_rows, short_rows, sam_short_rows, sens_rows, ext_rows = [], [], [], [], [], [], [], []
    ctx_gt, meta_gt = contexts(items1, items2, f9, "gt", None)
    meta["contexts_gt"] = meta_gt
    meta["dropped_gt"] = check_dropped(meta_gt, a.allow_dropped)
    gt_res: dict = {}
    for ctx, (M0, C) in ctx_gt.items():
        for pop in POPS:
            r = run_pop("gt", ctx, M0, pop, a.boot, True)
            gt_res[(ctx, pop)] = r
            fam_rows += r["fam"]
            grid_rows += r["grid"]
            rank_rows.append(r["rank"])
            u = union_loco(r["matrix"], r["stats"], r["refs"])
            union_rows.append({"masks": "gt", "context": ctx, "pop": pop, "configs": len(r["matrix"].cfgs), **u})
            for fr in r["fam"]:
                for s in R.SENSORS:
                    sens_rows.append({"context": ctx, "pop": pop, "family": fr["family"], "sensor": s, "best_for_sensor": fr[f"best_{s}"], "median": fr[f"best_{s}_median"], "family_best_overall": fr["best"]})
            if ctx in R.CAPTURES and a.extended:
                for e in extended_f34(M0, pop):
                    ext_rows.append({"context": ctx, "pop": pop, **e})
            for sh in shortlist_names(r["matrix"]):
                sh = {"context": ctx, "pop": pop, **sh, "needs_f5_knob": ";".join(needed_f5(sh["config"], C)) if sh["config"] in C.info else ""}
                short_rows.append(sh)
    meta["contexts_sam"] = {}
    sam_res: dict = {}
    if (items1["masks"] == "sam").any():
        ctx_sam, meta_sam = contexts(items1, items2, {}, "sam", sam2)
        meta["contexts_sam"] = meta_sam
        meta["dropped_sam"] = check_dropped(meta_sam, a.allow_dropped)
        for ctx, (M0, C) in ctx_sam.items():
            for pop in POPS:
                r = run_pop("sam", ctx, M0, pop, a.boot, False)
                sam_res[(ctx, pop)] = r
                fam_rows += r["fam"]
                rank_rows.append(r["rank"])
        for sh in short_rows:
            key = (sh["context"], sh["pop"])
            if key not in sam_res:
                continue
            Ms, sts, refs = sam_res[key]["matrix"], sam_res[key]["stats"], sam_res[key]["refs"]
            if sh["config"] not in Ms.name_idx:
                sam_short_rows.append({"context": sh["context"], "pop": sh["pop"], "config": sh["config"], "rule": sh["rule"], "note": "needs SAM-mask cells of the F5 knob set (not run yet)" if sh["needs_f5_knob"] else "not computable"})
                continue
            j = Ms.name_idx[sh["config"]]
            row = {"context": sh["context"], "pop": sh["pop"], "config": sh["config"], "rule": sh["rule"], "changes": Ms.cfgs[j]["changes"], **R.score_summary(Ms, sts, j)}
            for rn, ri in refs.items():
                d, lo, hi = R.delta(sts, j, ri)
                row[f"d_{rn}"], row[f"d_{rn}_lo"], row[f"d_{rn}_hi"] = d, lo, hi
                row[f"ref_{rn}_score"] = float(max(np.median(Ms.ape[Ms.sensor == s, ri]) for s in Ms.sensors()))
            gt_row = gt_res[key]["matrix"]
            if sh["config"] in gt_row.name_idx:
                jg = gt_row.name_idx[sh["config"]]
                row["gt_masks_score"] = float(max(np.median(gt_row.ape[gt_row.sensor == s, jg]) for s in gt_row.sensors()))
            gi = R.guards_in_sample(Ms, j)
            row.update(g1=gi["g1"], g2=gi["g2"])
            sam_short_rows.append(row)

    # ---------------------------------------------------------------- G3 on the four real cells
    g3_rows, g3_f5 = [], None
    if a.real_dir is not None and Path(a.real_dir).exists():
        truth = IO.real_truth(a.real_cells)
        knobs_have = ["stock"] + [IO.f5_name(m, v) for m, v in IO.F5_SETS]
        frames = {}
        for kn in knobs_have:
            fr = IO.real_frame(a.real_dir, truth, kn)
            if fr is not None:
                frames[kn] = fr
        meta["real_knobs_found"] = sorted(frames)
        if "stock" in frames:
            Cr = IO.real_configs(frames)
            Tr = frames["stock"]
            ident["real_stock_vs_published"] = {"max_abs_stock": float(np.abs(Tr["v_stock"].to_numpy(float) - truth["stock_ml"].to_numpy(float)).max()), "max_abs_carve": float(np.abs(Tr["v_carve"].to_numpy(float) - truth["carve_ml"].to_numpy(float)).max()),
                                                "max_abs_plane": float(np.abs(Tr["v_plane"].to_numpy(float) - truth["plane_ml"].to_numpy(float)).max())}
            (out / "identity.json").write_text(json.dumps(ident, indent=1, default=float))
            names = sorted({r["best"] for r in fam_rows if r["masks"] == "gt"} | {s["config"] for s in short_rows})
            g3 = IO.g3_table(Cr, Tr, names)
            g3_rows = g3.to_dict("records")
            f5n = [f"{est}|{IO.f5_name(mk_, vf_)}" for mk_, vf_ in IO.F5_SETS for est in ("stock", "carve")]
            g3_f5 = IO.g3_table(Cr, Tr, [n for n in f5n if n in Cr.vols])        # the real-cell guard of every F5 knob set itself (hidden = shell = 1): the shipped gate and the forced carve under the set
    # ---------------------------------------------------------------- write
    pd.DataFrame(fam_rows).to_csv(out / "families_best.csv", index=False)
    pd.concat(rank_rows, ignore_index=True).to_csv(out / "ranked.csv", index=False)
    pd.concat(grid_rows, ignore_index=True).to_csv(out / "grids.csv", index=False)
    pd.DataFrame(union_rows).to_csv(out / "union_loco.csv", index=False)
    pd.DataFrame(short_rows).to_csv(out / "shortlist.csv", index=False)
    pd.DataFrame(sam_short_rows).to_csv(out / "sam_shortlist.csv", index=False)
    pd.DataFrame(sens_rows).to_csv(out / "by_sensor.csv", index=False)
    pd.DataFrame(g3_rows).to_csv(out / "g3.csv", index=False)
    if g3_f5 is not None:
        g3_f5.to_csv(out / "g3_f5_sets.csv", index=False)
    ranked_all(gt_res, sam_res, g3_rows).to_csv(out / "ranked_all.csv", index=False)
    if ext_rows:
        pd.DataFrame(ext_rows).to_csv(out / "extended_f34.csv", index=False)
    margin_floor_share(items1).to_csv(out / "margin_floor.csv", index=False)
    (out / "meta.json").write_text(json.dumps(meta, indent=1, default=float))
    print(json.dumps({"families": len(fam_rows), "ranked": int(sum(len(r) for r in rank_rows)), "grid_rows": int(sum(len(g) for g in grid_rows)), "short": len(short_rows), "sam_short": len(sam_short_rows), "g3": len(g3_rows),
                      "offline_identity_ok": ident["offline_identity_ok"]}))


if __name__ == "__main__":
    main()
