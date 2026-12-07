"""s3f_score_readouts: the three read-outs that docs/S3D_FIT.md A4.2 item 2 adds to the scoring event, and the mechanical judgement of the planner's expectations (A4.2 items 2 and 3).  A SEPARATE module: the frozen scorer
`eval.s3f_score`, `candidates.json`, `fit_specs.json`, the row files and the fit library are only imported and read, never edited.

    PYTHONPATH=pipeline:. python3 -m eval.s3f_score_readouts score --rows DIR --out DIR [--candidates FILE] [--B 10000]        (the frozen scorer's own `main`, see `score_main`)
    PYTHONPATH=pipeline:. python3 -m eval.s3f_score_readouts precheck --rows DIR --cells DIR [--run2-readouts results/s3dfit/stage2/run2_readouts.json] [--out FILE]
    PYTHONPATH=pipeline:. python3 -m eval.s3f_score_readouts run --rows DIR --scored DIR --run1-rows DIR --cells DIR --out DIR [--B 10000] [--workers 1] [--run2-readouts ...] [--cells-csv ...]

DIR of --rows / --run1-rows holds `fit_rows.csv` (and `candidates.json` for --rows): the scorer's own input folders.  --scored = the scorer's output folder of the candidates' run (`fit_table_*.csv`, `fit_verdict.json`,
`fit_height_readout.csv`).  --cells = the cell files of run 2 (`<celltag>/<scene>.json` below `cells/`).

What it computes (all with the scorer's own functions, the same B = 10 000 and seed 20261206, the same draws; the volumes come from the committed rows, truth enters only through the rows' `true_vol_ml` that the scorer reads):
  2a  the tables of the candidates' run (plain, calibrated, procedures) for two groups of items: the five categories that hold most of the inflating views (green bean, yeast bread, asparagus, melons, edamame) and the others.
      The scorer's `analyse` is called on the rows of each group; the labels of the item sets say "in group".
  2b  the GUARDED arms of R7 and R8: every composition and aggregate, with every view whose placed solid exceeds 3 times E0's placed solid on that view (strictly) replaced by E0i's value on that view (its value of the same
      composition, its S_sil and residual) BEFORE the aggregate is taken.  The replacement and the aggregates are the rows module's own `effective(..., "e0i")` and `aggregates` with the trigger swapped (the rule's flag is
      overwritten by the guard's indicator on a shallow copy of the cell record).  The same placed solid stands under both placements, so the ratio of placed solids is |det A_fit| / |det A_E0| (the convention of
      tools.s3f_run2_readouts, which counted 230 / 207 such views in run 2).  Tables with the arms pure and blended (weight 0.75 on plane closing) next to the candidates, labelled "guarded (read-out; defined after run 2's
      truth-free read-out)"; no candidate.  Before anything is scored the unguarded recomputation from the cell files is compared with every committed row (it must reproduce them) and the guard's count with the stage-2e count.
  2c  E0i on the two shape inputs: run 2's E0i rows and run 1's (arms `<arm>|run1`) side by side with the paired difference of the score (run 2 minus run 1, the same draws), and per cell the two errors next to the
      truth-free ratios of run2_vs_run1_cells.csv (A4.1 item 1).
  judge  the mechanical judgement (HELD / FAILED) of the expectations of A4.2 item 3 and of the three read-outs, from the scorer's output tables; the rules are the constants and the code of `judge` below, fixed before
      the event.  Primary context = GT masks, rung B, all items, population all; score = the worse sensor's median absolute percentage error; "above" and "worse than" are strict, "within" is inclusive.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3f_core as K
from eval import s3f_rows as RW
from eval import s3f_score as S3
from eval import voldial_r2a as R

INFLATING = ("green bean", "yeast bread", "asparagus", "melons", "edamame")          # A4.2 item 2a (the truth-free count of stage 2e)
GROUPS = {"inflating5": "the five categories with most inflating views", "others": "all other categories"}
SET_LABEL = {"all46": "all_in_group", "without6": "without6_in_group"}
GUARD_FACTOR = 3.0                                                                  # A4.2 item 2b: strictly more than 3 times E0's placed solid
GUARD_FITS = ("R7", "R8")
ALL_FITS = ("E0i", "R7", "R8")
COMPS, AGGS = RW.COMPS, RW.AGGS
GUARD_TAG = "guarded"
GUARD_LABEL = "guarded (read-out; defined after run 2's truth-free read-out)"
RUN1_TAG = "run1"
SEALED_PARTS = ("voldial/test", "s3deasy/test_", "mirror_test_sealed", "seal2", "confirm2cap")
PRIMARY = "gt/B/all46/all"

# thresholds of the planner's expectations (A4.2 item 3), fixed here before the event
E2_ABOVE = 15.0          # the pure V_mesh arms score above 15 %
E3_WITHIN = 1.5          # the pure V_close arms land within 1.5 points of the blend (either side)
E4_WITHIN = 1.0          # the blended candidates land within 1 point of plane closing
E5_GAIN = 2.0            # the guard improves the pure V_mesh arms by more than 2 points
E6_WITHIN = 0.5          # the guard leaves the pure V_close arms within 0.5 points
TRUEFIT_BELOW = 5.0      # 0.10: R1 (= R7) with the true shape below 5 % at rung B


# ------------------------------------------------------------------------------------------------------------------------------ guards on what may be opened
def refuse_sealed(*paths) -> None:
    for p in paths:
        s = str(p)
        for part in SEALED_PARTS:
            if part in s:
                raise PermissionError(f"{s}: a path of sealed material ({part}) is never opened by this track")


def check_scenes(rows: pd.DataFrame) -> None:
    for s in sorted(set(rows["scene"].astype(str))):
        if K.scene_number(s) in K.FORBIDDEN:
            raise PermissionError(f"scene {s} belongs to the sealed block s996000-s997999")


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rows(folder, truth: bool = True) -> pd.DataFrame:
    p = Path(folder) / "fit_rows.csv"
    refuse_sealed(p)
    rows = pd.read_csv(p, low_memory=False, usecols=None if truth else (lambda c: c != "true_vol_ml"))
    check_scenes(rows)
    return rows


def load_cells(folder) -> dict:
    """{(celltag, scene): the cell file's dict} of a run's folder (`cells/<celltag>/<scene>.json`)."""
    refuse_sealed(folder)
    out = {}
    for p in sorted(Path(folder, "cells").glob("*/*.json")):
        d = json.loads(p.read_text())
        if K.scene_number(d["scene"]) in K.FORBIDDEN:
            raise PermissionError(f"scene {d['scene']} belongs to the sealed block")
        out[(d["celltag"], d["scene"])] = d
    return out


# ------------------------------------------------------------------------------------------------------------------------------ 2a: the two groups of categories
def group_of(category: str) -> str:
    return "inflating5" if str(category) in INFLATING else "others"


def split_rows(rows: pd.DataFrame, group: str) -> pd.DataFrame:
    inside = rows["category"].astype(str).isin(INFLATING)
    if group == "inflating5":
        return rows[inside]
    if group == "others":
        return rows[~inside]
    raise ValueError(group)


def check_groups(rows: pd.DataFrame) -> dict:
    cats = set(rows["category"].astype(str))
    missing = [c for c in INFLATING if c not in cats]
    if missing:
        raise ValueError(f"categories of the group not in the rows: {missing}")
    sc = rows.drop_duplicates("scene")
    return {"inflating5": {"categories": sorted(INFLATING), "scenes": int(sc["category"].astype(str).isin(INFLATING).sum())},
            "others": {"categories": sorted(cats - set(INFLATING)), "scenes": int((~sc["category"].astype(str).isin(INFLATING)).sum())}}


def relabel_key(key: str) -> tuple[str, str, str, str]:
    masks, rung, set_, pop = key.split("/")
    return masks, rung, SET_LABEL.get(set_, set_), pop


def run_group(args) -> dict:
    rows, group, vsil_ok, B = args
    res = S3.analyse(split_rows(rows, group), vsil_ok, B, tables=True)
    plain, cal = [], []
    for k, t in res["tables"].items():
        masks, rung, set_, pop = relabel_key(k)
        plain.append(t.assign(group=group, masks=masks, rung=rung, set=set_, pop=pop))
    for k, t in res["tables_calibrated"].items():
        masks, rung, set_, pop = relabel_key(k)
        cal.append(t.assign(group=group, masks=masks, rung=rung, set=set_, pop=pop))
    proc = S3.flat_procedures(res)
    proc["set"] = proc["set"].map(lambda s: SET_LABEL.get(s, s))
    proc.insert(0, "group", group)
    return {"group": group, "plain": pd.concat(plain, ignore_index=True), "calibrated": pd.concat(cal, ignore_index=True), "procedures": proc, "errors": res.get("errors", {}),
            "n_scenes": int(split_rows(rows, group)["scene"].nunique())}


# ------------------------------------------------------------------------------------------------------------------------------ 2b: the guard against inflation
def good(r) -> bool:
    return isinstance(r, dict) and "A" in r


def det_abs(r) -> float:
    return abs(float(np.linalg.det(np.asarray(r["A"], float))))


def inflates(v: dict, fit: str, factor: float = GUARD_FACTOR) -> bool:
    """The guard's trigger on one view: the placed solid of `fit` exceeds `factor` times E0's placed solid (strictly).  The same cached solid stands under both placements, so the ratio is |det A_fit| / |det A_E0|."""
    f, e0 = (v.get(fit) if isinstance(v, dict) else None), (v.get("E0") if isinstance(v, dict) else None)
    if not (good(f) and good(e0)):
        return False
    d0 = det_abs(e0)
    return bool(d0 > 0 and det_abs(f) / d0 > factor)


def with_guard_flags(rec: dict, fit: str, factor: float = GUARD_FACTOR) -> dict:
    """A shallow copy of a cell record in which the `dnh` of `fit` on every view is the guard's indicator (all other fields untouched): the rows module's e0i fallback then replaces exactly the guarded views."""
    views = {}
    for fid, v in rec["views"].items():
        if isinstance(v, dict) and good(v.get(fit)):
            v = {**v, fit: {**v[fit], "dnh": inflates(v, fit, factor)}}
        views[fid] = v
    return {**rec, "views": views}


def plain_aggregates(rec: dict, fit: str, comp: str) -> tuple[dict, dict]:
    e = RW.effective(rec, fit, comp, "none", None)
    return e, RW.aggregates(e, None)


def guarded_aggregates(rec: dict, fit: str, comp: str, factor: float = GUARD_FACTOR) -> tuple[dict, dict]:
    e = RW.effective(with_guard_flags(rec, fit, factor), fit, comp, "e0i", None)
    return e, RW.aggregates(e, None)


def row_index(rows: pd.DataFrame, arms) -> dict:
    d = rows[rows["arm"].isin(list(arms))]
    out: dict = {}
    for i, r in zip(d.index, d.to_dict("records")):
        k = (r["celltag"], r["scene"], r["arm"])
        if k in out:
            raise ValueError(f"two rows for {k}: one item per cell is expected")
        out[k] = (i, r)
    return out


def reconstruction_check(rows: pd.DataFrame, recs: dict, fits=ALL_FITS) -> dict:
    """Every plain arm `<fit>|<comp>|<agg>` of the rows recomputed from the cell files with the rows module's own functions and compared with the committed `volume_ml` (the rows were built with the fallback `none`)."""
    arms = [f"{f}|{c}|{a}" for f in fits for c in COMPS for a in AGGS]
    idx = row_index(rows, arms)
    n = bad = 0
    worst = 0.0
    seen: set = set()
    examples = []
    for (celltag, scene), rec in sorted(recs.items()):
        for fit in fits:
            for comp in COMPS:
                e, ag = plain_aggregates(rec, fit, comp)
                for agg in AGGS:
                    k = (celltag, scene, f"{fit}|{comp}|{agg}")
                    seen.add(k)
                    row = idx.get(k)
                    got = ag.get(agg, (None, None))[0]
                    if row is None and got is None:
                        continue
                    n += 1
                    want = None if row is None else float(row[1]["volume_ml"])
                    if row is None or got is None or not np.isfinite(want):
                        bad += 1
                        if len(examples) < 10:
                            examples.append({"cell": f"{celltag}/{scene}", "arm": k[2], "row": want, "recomputed": got})
                        continue
                    d = abs(float(got) - want) / max(abs(want), 1e-300)
                    worst = max(worst, d)
                    if d > 1e-9:
                        bad += 1
                        if len(examples) < 10:
                            examples.append({"cell": f"{celltag}/{scene}", "arm": k[2], "row": want, "recomputed": float(got)})
    unmatched = sorted(k for k in idx if k not in seen)
    return {"arms_compared": n, "mismatches": bad, "largest_relative_difference": worst, "rows_without_a_cell_value": len(unmatched), "examples": examples, "ok": bool(bad == 0 and not unmatched)}


def guard_counts(recs: dict, cats: dict, factor: float = GUARD_FACTOR) -> dict:
    """How many views of each fit the guard replaces (usable views, triggered, triggered without an E0i value), per category and per cell."""
    out: dict = {}
    for fit in GUARD_FITS:
        tot = trig = noe0i = 0
        by_cat: dict = {}
        by_cell: dict = {}
        for (celltag, scene), rec in sorted(recs.items()):
            for fid, v in rec["views"].items():
                if not (isinstance(v, dict) and good(v.get(fit)) and "E0" in v):
                    continue
                tot += 1
                if inflates(v, fit, factor):
                    trig += 1
                    e0i = v.get("E0i")
                    noe0i += int(not good(e0i))
                    c = cats.get(scene, "?")
                    by_cat[c] = by_cat.get(c, 0) + 1
                    by_cell[f"{celltag}/{scene}"] = by_cell.get(f"{celltag}/{scene}", 0) + 1
        out[fit] = {"usable_views": tot, "views_replaced": trig, "replaced_without_e0i": noe0i, "by_category": dict(sorted(by_cat.items())), "cells_with_a_replaced_view": len(by_cell)}
    return out


def guarded_rows(rows: pd.DataFrame, recs: dict, factor: float = GUARD_FACTOR, fits=GUARD_FITS) -> tuple[pd.DataFrame, list, list]:
    """The item rows of the guarded arms `<fit>|<comp>|<agg>|guarded` for every cell that has the plain arm: a copy of the plain row with the guarded value; `n_meshes` = the views left, `n_guarded` = the views replaced."""
    idx = row_index(rows, [f"{f}|{c}|{a}" for f in fits for c in COMPS for a in AGGS])
    out, missing, dropped = [], [], []
    for (celltag, scene), rec in sorted(recs.items()):
        for fit in fits:
            for comp in COMPS:
                e, ag = guarded_aggregates(rec, fit, comp, factor)
                if len(e["values"]) < e["n_usable"]:
                    dropped.append({"cell": f"{celltag}/{scene}", "fit": fit, "comp": comp, "usable": e["n_usable"], "left": len(e["values"])})
                for agg in AGGS:
                    plain = idx.get((celltag, scene, f"{fit}|{comp}|{agg}"))
                    if plain is None:
                        continue
                    if agg not in ag:
                        missing.append(f"{celltag}/{scene}/{fit}|{comp}|{agg}")
                        continue
                    val, frm = ag[agg]
                    r = dict(plain[1])
                    r.update(arm=f"{fit}|{comp}|{agg}|{GUARD_TAG}", kind="S", volume_ml=float(val), n_meshes=len(e["values"]), n_guarded=e["n_flagged"], note=GUARD_LABEL, best_frame=frm if agg.startswith("BEST") else None)
                    out.append(r)
    return pd.DataFrame(out), missing, dropped


def guard_pure_names(vsil_ok: bool = True) -> list[str]:
    """The guarded counterparts of the candidates' R7 / R8 pure arms (E0i has none: the guard replaces by E0i)."""
    return [f"{n}|{GUARD_TAG}" for n in S3.pure_names(vsil_ok) if n.split("|")[0] in GUARD_FITS]


def all_guard_arms() -> list[str]:
    return [f"{f}|{c}|{a}|{GUARD_TAG}" for f in GUARD_FITS for c in COMPS for a in AGGS]


def contexts():
    for masks, rung in S3.CONTEXTS:
        for set_ in ("all46", "without6"):
            for pop in ("all", "ge20"):
                yield masks, rung, set_, pop


def run_guard_context(args) -> dict:
    rows_plus, ctx, need, vsil_ok, B = args
    masks, rung, set_, pop = ctx
    cand = set(S3.cand_names(vsil_ok))
    try:
        M, info = S3.context_matrix(rows_plus, masks, rung, need, drop_flagged=(set_ == "without6"))
        M = R.population(M, pop)
        if len(M.meta) == 0:
            return {"ctx": ctx, "table": None, "info": info, "error": "no rows"}
        st = R.Stats(M, B)
        t = S3.table(M, st, cand)
        t["label"] = np.where(t["config"].str.contains(f"\\|{GUARD_TAG}"), GUARD_LABEL, "")
        t = t.assign(masks=masks, rung=rung, set=set_, pop=pop)
        return {"ctx": ctx, "table": t, "info": info, "error": None}
    except Exception as e:                                                          # noqa: BLE001  a read-out context may fail; recorded
        return {"ctx": ctx, "table": None, "info": {}, "error": repr(e)[:300]}


def compare_with_scored(guard_plain: pd.DataFrame, scored_dir, tol: float = 1e-9) -> dict:
    """Every row of the scorer's own plain tables (the candidates' run) against the same row of the guard run's table (the same configuration in the same context): the guard run must reproduce them."""
    worst, n, bad, missing = 0.0, 0, [], 0
    for ctx in contexts():
        masks, rung, set_, pop = ctx
        p = Path(scored_dir) / f"fit_table_{masks}_{rung}_{set_}_{pop}.csv"
        if not p.exists():
            continue
        ref = pd.read_csv(p).set_index("config")
        mine = guard_plain[(guard_plain["masks"] == masks) & (guard_plain["rung"] == rung) & (guard_plain["set"] == set_) & (guard_plain["pop"] == pop)].set_index("config")
        num = [c for c in ref.columns if pd.api.types.is_numeric_dtype(ref[c]) and c in mine.columns]
        for cfg in ref.index:
            if cfg not in mine.index:
                missing += 1
                bad.append(f"{p.name}: {cfg} missing")
                continue
            d = float(np.nanmax(np.abs(ref.loc[cfg, num].to_numpy(float) - mine.loc[cfg, num].to_numpy(float)))) if num else 0.0
            n += 1
            worst = max(worst, d)
            if not d <= tol:
                bad.append(f"{p.name}: {cfg} differs by {d}")
    return {"rows_compared": n, "largest_absolute_difference": worst, "missing_rows": missing, "mismatches": bad[:20], "ok": bool(not bad and n > 0)}


# ------------------------------------------------------------------------------------------------------------------------------ 2c: E0i on the two shape inputs
def e0i_arms() -> list[str]:
    return [f"E0i|{c}|{a}" for c in COMPS for a in AGGS]


def run_e0i_context(args) -> dict:
    rows_both, ctx, B = args
    masks, rung, set_, pop = ctx
    try:
        M, info = S3.context_matrix(rows_both, masks, rung, ["E0i|V_close|MED", f"E0i|V_close|MED|{RUN1_TAG}"], drop_flagged=(set_ == "without6"))
        M = R.population(M, pop)
        if len(M.meta) == 0:
            return {"ctx": ctx, "rows": [], "info": info, "error": "no rows"}
        st = R.Stats(M, B)
        out, absent = [], []
        for base in e0i_arms():
            a1 = f"{base}|{RUN1_TAG}"
            if base not in M.name_idx or a1 not in M.name_idx:
                absent.append(base)
                continue
            j2, j1 = M.name_idx[base], M.name_idx[a1]
            s2, s1 = R.score_summary(M, st, j2), R.score_summary(M, st, j1)
            d, lo, hi = R.delta(st, j2, j1)
            r = {"masks": masks, "rung": rung, "set": set_, "pop": pop, "arm": base, "n_rows": int(len(M.meta))}
            for tag, summ in (("run2", s2), ("run1", s1)):                                                              # the scorer's keys, the interval ends named `<point>_lo` / `<point>_hi` (what the number check reads as an interval)
                for k, v in summ.items():
                    name = f"median_{k[3:]}_lo" if k.startswith("lo_") else f"median_{k[3:]}_hi" if k.startswith("hi_") else k
                    r[f"{tag}_{name}"] = v
            r.update(d_run2_minus_run1=d, d_run2_minus_run1_lo=lo, d_run2_minus_run1_hi=hi)
            out.append(r)
        return {"ctx": ctx, "rows": out, "info": info, "absent": absent, "error": None}
    except Exception as e:                                                          # noqa: BLE001
        return {"ctx": ctx, "rows": [], "info": {}, "error": repr(e)[:300]}


def e0i_both(rows2: pd.DataFrame, rows1: pd.DataFrame) -> pd.DataFrame:
    """Run 2's rows with run 1's E0i rows appended under the arm names `<arm>|run1` (nothing else of run 1)."""
    r1 = rows1[rows1["arm"].astype(str).str.startswith("E0i|")].copy()
    r1["arm"] = r1["arm"].astype(str) + f"|{RUN1_TAG}"
    return pd.concat([rows2, r1], ignore_index=True)


def e0i_per_cell(rows2: pd.DataFrame, rows1: pd.DataFrame, cells_csv, arm: str = "E0i|V_close|MED") -> pd.DataFrame:
    """Per cell: the two errors of E0i's V_close (absolute percentage error against the rows' true volume) next to the truth-free per-cell ratios of run2_vs_run1_cells.csv (A4.1 item 1)."""
    def ape(rows):
        d = rows[rows["arm"] == arm][["celltag", "scene", "volume_ml", "true_vol_ml"]].copy()
        d["ape"] = 100.0 * (d["volume_ml"] - d["true_vol_ml"]).abs() / d["true_vol_ml"]
        d["signed"] = 100.0 * (d["volume_ml"] - d["true_vol_ml"]) / d["true_vol_ml"]
        return d.set_index(["celltag", "scene"])
    a2, a1 = ape(rows2), ape(rows1)
    out = a2[["volume_ml", "ape", "signed"]].join(a1[["volume_ml", "ape", "signed"]], lsuffix="_run2", rsuffix="_run1", how="inner").reset_index()
    out["ape_run2_minus_run1"] = out["ape_run2"] - out["ape_run1"]
    cells = pd.read_csv(cells_csv)
    keep = [c for c in cells.columns if c in ("celltag", "scene", "category") or c.startswith("E0i_")]
    return out.merge(cells[keep], on=["celltag", "scene"], how="left")


# ------------------------------------------------------------------------------------------------------------------------------ the judgement of the expectations
def score_of(t: pd.DataFrame, config: str) -> float:
    r = t[t["config"] == config]
    if len(r) != 1:
        raise KeyError(f"{config}: {len(r)} rows in the table")
    return float(r.iloc[0]["score"])


def judge(plain: pd.DataFrame, verdict: dict, guard: pd.DataFrame | None, group_plain: pd.DataFrame | None, height: pd.DataFrame | None = None, vsil_ok: bool = True) -> dict:
    """The expectations of A4.2 (items 2b, 2a, 3) and of 0.10 against the tables of the PRIMARY context (`plain` = the scorer's fit_table_gt_B_all46_all, `guard` = the guard run's table of the same context, `group_plain` =
    the plain table of the group `inflating5`, same context), HELD or FAILED by the rules below (written before the event):
      E1  the verdict is NULL or WORSE and the procedure does not beat the blend with an interval that excludes 0 (verdict.improves False)
      E2  every pure V_mesh arm of R7 and R8 (MED and SIL) scores above 15 %
      E3  every pure V_close arm (E0i, R7, R8; MED) is within 1.5 points of the blend C1 (score difference, either side, inclusive)
      E4  every blended candidate is within 1 point of plane closing C2 (inclusive)
      E5  the guard improves every pure V_mesh arm of R7 and R8 (MED and SIL) by more than 2 points (score unguarded minus score guarded, strict)
      E6  the guard leaves the pure V_close arms of R7 and R8 (MED) within 0.5 points (inclusive)
      E7  in the five categories every pure candidate (the nine pure arms of the list) scores strictly above plane closing in that group's table
      T1  (0.10) TRUE x FIT with R1 = R7 and the true shape's own volume, `TRUEfit-R7|V_mesh`, scores below 5 % at rung B (GT masks, all items); the other TRUE x FIT arms are listed"""
    pure = S3.pure_names(vsil_ok)
    c1, c2 = score_of(plain, S3.C1), score_of(plain, S3.C2)
    out: dict = {"context": "GT masks, rung B, T0, all items, population all", "c1_score": c1, "c2_score": c2}

    def line(name, held, **kw):
        out[name] = {"verdict": "HELD" if held else "FAILED", **kw}

    line("E1_verdict_null_or_worse", verdict["label"] in ("NULL", "WORSE") and not verdict["improves"], label=verdict["label"], improves=bool(verdict["improves"]), diff=verdict.get("diff"), diff_lo=verdict.get("diff_lo"), diff_hi=verdict.get("diff_hi"),
         picked=verdict.get("chosen_on_gt"), score=verdict.get("score"))
    vm = [f"{f}|V_mesh|{a}" for f in GUARD_FITS for a in ("MED", "SIL")]
    sc = {n: score_of(plain, n) for n in vm}
    line("E2_pure_v_mesh_above_15", all(v > E2_ABOVE for v in sc.values()), scores=sc, threshold=E2_ABOVE)
    vc = [f"{f}|V_close|MED" for f in ("E0i", *GUARD_FITS)]
    sc = {n: score_of(plain, n) for n in vc}
    line("E3_pure_v_close_within_1_5_of_the_blend", all(abs(v - c1) <= E3_WITHIN for v in sc.values()), scores=sc, differences_to_c1={n: v - c1 for n, v in sc.items()}, limit=E3_WITHIN)
    bl = [S3.blend_name(n) for n in pure]
    sc = {n: score_of(plain, n) for n in bl}
    line("E4_blended_within_1_of_plane_closing", all(abs(v - c2) <= E4_WITHIN for v in sc.values()), scores=sc, differences_to_c2={n: v - c2 for n, v in sc.items()}, limit=E4_WITHIN)
    if guard is not None:
        gain = {n: score_of(plain, n) - score_of(guard, f"{n}|{GUARD_TAG}") for n in vm}
        line("E5_guard_improves_v_mesh_by_more_than_2", all(v > E5_GAIN for v in gain.values()), gains=gain, threshold=E5_GAIN,
             guarded_scores={n: score_of(guard, f"{n}|{GUARD_TAG}") for n in vm}, unguarded_scores={n: score_of(plain, n) for n in vm})
        d = {n: score_of(guard, f"{n}|{GUARD_TAG}") - score_of(plain, n) for n in ("R7|V_close|MED", "R8|V_close|MED")}
        line("E6_guard_leaves_v_close_within_0_5", all(abs(v) <= E6_WITHIN for v in d.values()), differences=d, limit=E6_WITHIN)
        out["guard_all_pure_candidates"] = {n: {"unguarded": score_of(plain, n), "guarded": score_of(guard, f"{n}|{GUARD_TAG}"), "blended_unguarded": score_of(plain, S3.blend_name(n)), "blended_guarded": score_of(guard, S3.blend_name(f"{n}|{GUARD_TAG}"))}
                                            for n in pure if n.split("|")[0] in GUARD_FITS}
    if group_plain is not None:
        gc2 = score_of(group_plain, S3.C2)
        sc = {n: score_of(group_plain, n) for n in pure}
        line("E7_five_categories_every_pure_arm_worse_than_plane_closing", all(v > gc2 for v in sc.values()), plane_closing=gc2, scores=sc, not_worse=[n for n, v in sc.items() if not v > gc2],
             r7_r8_only_all_worse=bool(all(v > gc2 for n, v in sc.items() if n.split("|")[0] in GUARD_FITS)))
    tf = {n: score_of(plain, n) for n in plain["config"] if str(n).startswith("TRUEfit-")}
    if f"TRUEfit-R7|V_mesh" in tf:
        line("T1_true_x_fit_r7_v_mesh_below_5", tf["TRUEfit-R7|V_mesh"] < TRUEFIT_BELOW, score=tf["TRUEfit-R7|V_mesh"], threshold=TRUEFIT_BELOW, all_true_x_fit_scores=tf)
    if height is not None:
        out["height_readout"] = judge_height(height)
    return out


HEIGHT_PREDICTION = {("R8", "ip"): (-0.8, -2.0), ("R8", "v3b"): (-2.4, -6.0)}               # A3 item 4: about 0.8 mm / 2 % under iphone_v2 and 2.4 mm / 6 % under lidar_v3b lost by the 8-parameter fit


def judge_height(h: pd.DataFrame) -> dict:
    """A3 item 4 against `fit_height_readout.csv` (GT masks, rung B): the 8-parameter fit loses height under both sensors, more under lidar_v3b than under iphone_v2, and the 7-parameter fit loses less than the 8-parameter fit under
    each sensor; the predicted size (-0.8 mm / -2 % and -2.4 mm / -6 %) HELD iff it lies inside the interval of the measured median (mm and per cent separately)."""
    d = h[(h["masks"] == "gt") & (h["rung"] == "B")]

    def med(sensor, fit, q):
        r = d[(d["sensor"] == sensor) & (d["fit"] == fit) & (d["quantity"] == q)]
        return None if r.empty else r.iloc[0]
    out: dict = {"rule": "direction and order: R8 negative under both sensors, v3b below ip, R7 above R8 (loses less) under each sensor; size: the prediction inside [median_lo, median_hi]"}
    ok_dir = True
    for fit in ("R7", "R8"):
        for sensor in ("ip", "v3b"):
            for q in ("diff_mm", "diff_pct"):
                r = med(sensor, fit, q)
                out[f"{fit}_{sensor}_{q}"] = None if r is None else {"median": float(r["median"]), "lo": float(r["median_lo"]), "hi": float(r["median_hi"])}
    r8 = {s: med(s, "R8", "diff_mm") for s in ("ip", "v3b")}
    r7 = {s: med(s, "R7", "diff_mm") for s in ("ip", "v3b")}
    if any(v is None for v in (*r8.values(), *r7.values())):
        return {**out, "verdict": "NOT COMPUTABLE"}
    ok_dir = bool(r8["ip"]["median"] < 0 and r8["v3b"]["median"] < 0 and r8["v3b"]["median"] < r8["ip"]["median"] and r7["ip"]["median"] > r8["ip"]["median"] and r7["v3b"]["median"] > r8["v3b"]["median"])
    size = {}
    for (fit, sensor), (mm, pct) in HEIGHT_PREDICTION.items():
        a, b = med(sensor, fit, "diff_mm"), med(sensor, fit, "diff_pct")
        size[f"{fit}_{sensor}"] = {"predicted_mm": mm, "measured_mm": float(a["median"]), "inside_mm": bool(a["median_lo"] <= mm <= a["median_hi"]), "predicted_pct": pct, "measured_pct": float(b["median"]), "inside_pct": bool(b["median_lo"] <= pct <= b["median_hi"])}
    ok_size = all(v["inside_mm"] and v["inside_pct"] for v in size.values())
    return {**out, "direction_and_order": "HELD" if ok_dir else "FAILED", "size": size, "size_verdict": "HELD" if ok_size else "FAILED", "verdict": "HELD" if ok_dir and ok_size else "FAILED"}


# ------------------------------------------------------------------------------------------------------------------------------ the scorer's own main, with its last step made serialisable
def drop_frames(obj):
    """`obj` without the entries that are dicts of DataFrames (the scorer's `tables_calibrated`, already written as CSV files)."""
    if isinstance(obj, dict):
        return {k: drop_frames(v) for k, v in obj.items() if not (isinstance(v, dict) and v and all(isinstance(x, pd.DataFrame) for x in v.values()))}
    return obj


class JsonShim:
    """`eval.s3f_score.main` writes `fit_verdict.json` from `res` minus ("tables", "contexts"), but `res["tables_calibrated"]` (a dict of DataFrames, already written as `fit_table_calibrated_*.csv`) stays in it and
    `json.dumps(..., default=float)` raises TypeError at that last step, after every table is written (found on synthetic rows before the event: tests/test_s3f_score_readouts.py).  The scorer is frozen and not edited:
    its `main` is called with this stand-in for its `json` name, whose `dumps` drops the entries that are dicts of DataFrames and does nothing else."""

    def __getattr__(self, name):
        return getattr(json, name)

    @staticmethod
    def dumps(obj, **kw):
        return json.dumps(drop_frames(obj), **kw)


def score_main(argv) -> int:
    """The scorer's own `main(["score", ...])`, unchanged, with `json` of its module namespace replaced by `JsonShim` for the duration of the call."""
    S3.json = JsonShim()
    try:
        return S3.main(["score", *argv])
    finally:
        S3.json = json


# ------------------------------------------------------------------------------------------------------------------------------ the run
def pmap(fn, jobs, workers: int):
    if workers <= 1:
        return [fn(j) for j in jobs]
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, jobs))


def category_map(rows: pd.DataFrame) -> dict:
    d = rows.drop_duplicates("scene")
    return dict(zip(d["scene"].astype(str), d["category"].astype(str)))


def precheck(rows: pd.DataFrame, recs: dict, run2_readouts=None) -> dict:
    """The truth-free preconditions: the unguarded recomputation reproduces the committed rows; the guard's views are those stage 2e counted; every guarded view has an E0i; the groups exist."""
    out = {"reconstruction": reconstruction_check(rows, recs), "guard_counts": guard_counts(recs, category_map(rows)), "groups": check_groups(rows)}
    if run2_readouts is not None:
        ref = json.loads(Path(run2_readouts).read_text())["inflation"]
        exp = {fit: ref[fit]["inflating_above_3"]["all_views_run2"] for fit in GUARD_FITS}
        out["stage_2e_counts"] = {fit: {"expected": exp[fit], "here": out["guard_counts"][fit]["views_replaced"], "equal": exp[fit] == out["guard_counts"][fit]["views_replaced"]} for fit in GUARD_FITS}
        out["stage_2e_counts"]["run2_readouts_sha256"] = sha256_of(run2_readouts)
    out["ok"] = bool(out["reconstruction"]["ok"] and all(v["replaced_without_e0i"] == 0 for v in out["guard_counts"].values())
                     and all(v["equal"] for k, v in out.get("stage_2e_counts", {}).items() if k != "run2_readouts_sha256"))
    return out


def run(a) -> int:
    out = Path(a.out)
    refuse_sealed(a.rows, a.scored, a.run1_rows, a.cells, out)
    out.mkdir(parents=True, exist_ok=True)
    cand = json.loads((Path(a.rows) / "candidates.json").read_text())
    vsil_ok = bool(cand["vsil_is_candidate"])
    rows2, rows1 = load_rows(a.rows), load_rows(a.run1_rows)
    recs = load_cells(a.cells)
    pre = precheck(rows2, recs, a.run2_readouts)
    if not pre["ok"]:
        (out / "readouts_a42_precheck_FAILED.json").write_text(json.dumps(pre, indent=1, default=float))
        print("precheck failed: nothing computed")
        return 3
    res: dict = {"precheck": pre, "B": a.B}
    # 2b
    grows, missing, dropped = guarded_rows(rows2, recs)
    if missing:
        (out / "readouts_a42_precheck_FAILED.json").write_text(json.dumps({"guarded_arm_missing": missing[:50], "n": len(missing)}, indent=1))
        print("a guarded arm is missing for an item that has the plain arm: nothing computed")
        return 3
    grows.to_csv(out / "guarded_rows.csv", index=False)
    rows_plus = pd.concat([rows2, grows], ignore_index=True)
    need = S3.pure_names(vsil_ok) + all_guard_arms()
    jobs = [(rows_plus, ctx, need, vsil_ok, a.B) for ctx in contexts()]
    gres = pmap(run_guard_context, jobs, a.workers)
    gt = pd.concat([r["table"] for r in gres if r["table"] is not None], ignore_index=True)
    gt.to_csv(out / "guard_tables.csv", index=False)
    res["guard"] = {"views_dropped_for_lack_of_e0i": dropped, "contexts_failed": {"/".join(r["ctx"]): r["error"] for r in gres if r["error"]}, "info": {"/".join(r["ctx"]): r["info"] for r in gres},
                    "reproduces_the_scorers_tables": compare_with_scored(gt, a.scored)}
    counts = pre["guard_counts"]
    pd.DataFrame([{"fit": f, "category": c, "views_replaced": n} for f, d in counts.items() for c, n in d["by_category"].items()]).to_csv(out / "guard_counts_by_category.csv", index=False)
    # 2a
    gr = pmap(run_group, [(rows2, g, vsil_ok, a.B) for g in GROUPS], a.workers)
    pd.concat([r["plain"] for r in gr], ignore_index=True).to_csv(out / "group_tables_plain.csv", index=False)
    pd.concat([r["calibrated"] for r in gr], ignore_index=True).to_csv(out / "group_tables_calibrated.csv", index=False)
    pd.concat([r["procedures"] for r in gr], ignore_index=True).to_csv(out / "group_procedures.csv", index=False)
    res["groups"] = {r["group"]: {"scenes": r["n_scenes"], "contexts_failed": r["errors"]} for r in gr}
    # 2c
    both = e0i_both(rows2, rows1)
    er = pmap(run_e0i_context, [(both, ctx, a.B) for ctx in contexts()], a.workers)
    pd.DataFrame([x for r in er for x in r["rows"]]).to_csv(out / "e0i_two_inputs.csv", index=False)
    res["e0i"] = {"contexts_failed": {"/".join(r["ctx"]): r["error"] for r in er if r["error"]}, "arms_absent_from_a_matrix": {"/".join(r["ctx"]): r.get("absent", []) for r in er}}
    if a.cells_csv:
        e0i_per_cell(rows2, rows1, a.cells_csv).to_csv(out / "e0i_per_cell.csv", index=False)
    # the judgement
    scored = Path(a.scored)
    plain = pd.read_csv(scored / "fit_table_gt_B_all46_all.csv")
    verdict = json.loads((scored / "fit_verdict.json").read_text())["verdict"]
    gprim = pd.concat([r["plain"] for r in gr if r["group"] == "inflating5"])
    gprim = gprim[(gprim["masks"] == "gt") & (gprim["rung"] == "B") & (gprim["set"] == "all_in_group") & (gprim["pop"] == "all")]
    guard_prim = gt[(gt["masks"] == "gt") & (gt["rung"] == "B") & (gt["set"] == "all46") & (gt["pop"] == "all")]
    height = pd.read_csv(scored / "fit_height_readout.csv") if (scored / "fit_height_readout.csv").exists() else None
    res["expectations"] = judge(plain, verdict, guard_prim, gprim, height, vsil_ok)
    res["inputs"] = {"rows": str(a.rows), "rows_sha256": sha256_of(Path(a.rows) / "fit_rows.csv"), "candidates_sha256": sha256_of(Path(a.rows) / "candidates.json"), "run1_rows_sha256": sha256_of(Path(a.run1_rows) / "fit_rows.csv"),
                     "scored": str(a.scored), "module": Path(__file__).name, "module_sha256": sha256_of(__file__), "scorer_sha256": sha256_of(Path(S3.__file__)), "guard_label": GUARD_LABEL, "guard_factor": GUARD_FACTOR,
                     "inflating_categories": list(INFLATING), "primary_context": PRIMARY}
    (out / "readouts_a42.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({k: v["verdict"] for k, v in res["expectations"].items() if isinstance(v, dict) and "verdict" in v}))
    return 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv and argv[0] == "score":
        return score_main(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=("precheck", "run"))
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--cells", type=Path, required=True)
    ap.add_argument("--scored", type=Path, default=None)
    ap.add_argument("--run1-rows", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--B", type=int, default=10_000)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--run2-readouts", type=Path, default=None)
    ap.add_argument("--cells-csv", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.mode == "precheck":
        refuse_sealed(a.rows, a.cells)
        pre = precheck(load_rows(a.rows, truth=False), load_cells(a.cells), a.run2_readouts)
        if a.out:
            Path(a.out).write_text(json.dumps(pre, indent=1, default=float) + "\n")
        print(json.dumps({"ok": pre["ok"], "reconstruction": {k: v for k, v in pre["reconstruction"].items() if k != "examples"}, "guard_counts": {f: {k: v for k, v in d.items() if k != "by_category"} for f, d in pre["guard_counts"].items()},
                          "stage_2e_counts": pre.get("stage_2e_counts")}, default=float))
        return 0 if pre["ok"] else 1
    for k in ("scored", "run1_rows", "out"):
        if getattr(a, k) is None:
            ap.error(f"--{k.replace('_', '-')} is required for run")
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
