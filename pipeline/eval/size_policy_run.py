"""The size-policy study run exactly as declared in docs/SIZE_POLICY.md (section 0, amendments A1 to A4), in stages so that the order the rules demand is visible on disk.

    python -m eval.size_policy_run select  [--items ...]   FIT rows -> LOFO outputs -> scores, band-balanced errors, guards of every policy, the decision under reading R2 (primary) and R1;
                                                          writes rows_summary.json, lofo_folds.csv, selection.json, scores.csv, band_balanced.csv, guards.csv, deployed_params.json, decision.txt
    python -m eval.size_policy_run tables                  the reports of 0.9 on the FIT rows (out-of-fold) and on the check sets (validation, older plates, three-capture median, real cells), A3 split
    python -m eval.size_policy_run hold                    the ONE scoring of the HOLD items (after `select`, with the policy `select` ended with)
    python -m eval.size_policy_run par --par-dir DIR       the other session's matched-pose rows (A1 (3), A3 (2)): the C0 cross-check, then RF and G
    python -m eval.size_policy_run md                      RESULT_TABLES.md from the files above

`select` refuses to run unless every FIT cell is present (A_T0_ip, A_T2_ip, A_T2_v3b and the four train cells B_*): section 0 fits on all FIT rows or on none.  Run from the repo root with PYTHONPATH=pipeline:.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import size_policy_report as RP
from eval import size_policy_study as SS
from eval.szp_meta import hold_list, join_meta, load_meta

REPO = Path(__file__).resolve().parents[2]
DATA = Path("/home/nate/data/foodseg_main/sizepolicy")
FIT_CELLS = ("A_T0_ip", "A_T2_ip", "A_T2_v3b", "B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b")
POLICIES = SP.POLICIES


# ------------------------------------------------------------------ the rows
class World:
    """The usable rows with their groups and the role of every row; `fit`, `hold`, `val` (C_T2_ip), `rep` (C, every capture), `older` (D), `real` (the four real cells)."""

    def __init__(self, df: pd.DataFrame, summary: dict, real: pd.DataFrame | None):
        self.df, self.summary, self.real = df, summary, real
        role = SS.role_of(df)
        self.fit = df[role == "FIT"].reset_index(drop=True)
        self.hold = df[role == "HOLD"].reset_index(drop=True)
        c = df[df["set"] == "C"]
        self.val = c[(c["capture"] == "T2") & (c["sensor"] == "ip")].reset_index(drop=True)
        self.rep = c.reset_index(drop=True)
        self.older = df[df["set"] == "D"].reset_index(drop=True)


def build_world(joined: pd.DataFrame, real: pd.DataFrame | None, n_collected: int | None = None) -> World:
    """Rows already joined with the metadata -> the usable rows (A1 (1)), their groups, the summary counts and the World."""
    use = SS.usable(joined)
    if (use.groupby("scene")["set"].nunique() > 1).any():
        raise ValueError("a scene id occurs in two sets")
    if use.duplicated(["celltag", "scene", "item_id"]).any():
        raise ValueError("duplicate (cell, scene, item) rows")
    if use["recipe"].isna().any() or use["family"].isna().any():
        raise ValueError("rows without recipe or family after the join")
    df = RP.add_groups(use)
    role = SS.role_of(df)
    n0 = len(joined) if n_collected is None else n_collected
    summary = {"rows_collected": int(n0), "rows_usable": int(len(df)), "rows_dropped": int(n0 - len(df)),
               "cells": {k: int(v) for k, v in df.groupby("celltag").size().items()},
               "plates": {s: int(g["scene"].nunique()) for s, g in df.groupby("set")},
               "plates_by_recipe": {f"{s}:{r}": int(g["scene"].nunique()) for (s, r), g in df.groupby(["set", "recipe"])},
               "roles": {r: int((role == r).sum()) for r in ("FIT", "HOLD", "CHECK")},
               "families": {"FIT": int(df[role == "FIT"]["family"].nunique()), "HOLD": int(df[role == "HOLD"]["family"].nunique())},
               "hold_items_set_A_T0_ip": int(((df["set"] == "A") & (df["capture"] == "T0") & (df["sensor"] == "ip") & (df["hold"] == 1)).sum()),
               "items_set_A_T0_ip": int(((df["set"] == "A") & (df["capture"] == "T0") & (df["sensor"] == "ip")).sum())}
    return World(df, summary, real)


def load_world(items_paths, train_summary, real_runs=None, real_cells=None, repo: Path = REPO, require_fit: bool = True) -> World:
    items = pd.concat([pd.read_csv(p, low_memory=False) for p in items_paths], ignore_index=True)
    have = set(items["celltag"].astype(str))
    if require_fit and not set(FIT_CELLS) <= have:
        raise SystemExit(f"the FIT rows are incomplete (missing cells {sorted(set(FIT_CELLS) - have)}): section 0 fits on all FIT rows or on none")
    joined = join_meta(items, load_meta(repo, Path(train_summary) if train_summary else None), hold_list(repo))
    real = None
    if real_runs is not None:
        from eval.szp_real import real_cells as _rc
        real = _rc(Path(real_runs), Path(real_cells) if real_cells else repo / "results/corrfit_real/real_cells.csv")
    return build_world(joined, real, len(items))


def _jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dump(obj, path: Path) -> None:
    Path(path).write_text(json.dumps(obj, indent=1, default=_jsonable, allow_nan=True))


def _load(path: Path):
    return json.loads(Path(path).read_text())


# ------------------------------------------------------------------ stage select
def stage_select(w: World, out: Path, B: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    folds = []
    outs = SS.lofo_outputs(w.fit, record=folds)
    pd.DataFrame(folds, columns=["family", "n_train_rows", "n_test_rows"]).to_csv(out / "lofo_folds.csv", index=False)
    ctx = SS.selection_context(w.fit, outs, w.val, w.real, B)
    r2, r1 = SS.decide(ctx, True), SS.decide(ctx, False)
    dump(w.summary, out / "rows_summary.json")
    dump({"B": B, "seeds": ctx["seeds"], "context": ctx, "decisions": {"R2": r2, "R1": r1}, "primary_reading": "R2"}, out / "selection.json")
    dump(ctx["deployed_params"], out / "deployed_params.json")
    RP.scores_table(ctx).to_csv(out / "scores.csv", index=False)
    RP.bb_table(ctx).to_csv(out / "band_balanced.csv", index=False)
    RP.guards_table(ctx).to_csv(out / "guards.csv", index=False)
    text = RP.decision_text(r2) + "\n\n" + RP.decision_text(r1)
    (out / "decision.txt").write_text(text + "\n")
    print(text)
    print(f"select done in {time.time() - t0:.0f} s")
    return {"ctx": ctx, "R2": r2, "R1": r1}


# ------------------------------------------------------------------ stage tables
def _focus(sel: dict) -> tuple:
    f = ["P0", "P2", sel["decisions"]["R2"]["hold_policy"], sel["decisions"]["R1"]["hold_policy"]]
    return tuple(dict.fromkeys(f))


def stage_tables(w: World, out: Path, B: int, plates3: list | None = None) -> None:
    sel = _load(out / "selection.json")
    params = sel["context"]["deployed_params"]
    focus = _focus(sel)
    outs = SS.lofo_outputs(w.fit)
    fit = w.fit
    scn = SS.Draws(fit["scene"].astype(str), B, SS.SEED_SCENE)

    def fit_table(name, by, df=None, o=None, pooled=True):
        df = fit if df is None else df
        o = outs if o is None else o
        if pooled:
            d2, o2 = RP.with_all(df, "recipe"), RP.tile_outs(o)
            by = list(by)
        else:
            d2, o2 = df, o
        draws = scn if df is fit else SS.Draws(df["scene"].astype(str), B, SS.SEED_SCENE)
        st = RP.error_stats(d2, o2, POLICIES, by)
        st = RP.add_intervals(st, d2, o2, by, focus, draws, "scene")
        st.to_csv(out / f"{name}.csv", index=False)
        return st

    # FIT rows, out-of-fold outputs (A3: pooled and by recipe)
    fit_table("fit_by_band", ["recipe", "capture", "sensor", "band_true"])
    fit_table("fit_by_band_s", ["recipe", "capture", "sensor", "band_s"])
    fit_table("fit_by_path", ["recipe", "capture", "sensor", "path"])
    fit_table("fit_by_capture", ["recipe", "capture", "sensor"])
    fit_table("fit_by_convexity", ["capture", "sensor", "convex"], pooled=False)
    fam = RP.error_stats(fit, outs, POLICIES, ["family"])
    fam.to_csv(out / "fit_by_family.csv", index=False)
    fam_t2 = fit[(fit["capture"] == "T2") & (fit["sensor"] == "ip")].reset_index(drop=True)
    RP.error_stats(fam_t2, {p: o[((fit["capture"] == "T2") & (fit["sensor"] == "ip")).to_numpy()] for p, o in outs.items()}, POLICIES, ["family"]).to_csv(out / "fit_by_family_T2_ip.csv", index=False)

    # check sets: parameters fitted on all FIT rows
    for name, df in (("validation", w.val), ("older", w.older)):
        o = SS.outputs(df, {p: params[p] for p in POLICIES})
        dd = RP.with_all(df, "recipe")
        oo = RP.tile_outs(o)
        draws = SS.Draws(df["scene"].astype(str), B, SS.SEED_SCENE)
        for tag, by in (("by_band", ["recipe", "capture", "sensor", "band_true"]), ("by_path", ["recipe", "capture", "sensor", "path"]), ("overall", ["recipe", "capture", "sensor"])):
            st = RP.add_intervals(RP.error_stats(dd, oo, POLICIES, by), dd, oo, by, focus, draws, "scene")
            st.to_csv(out / f"{name}_{tag}.csv", index=False)
    if plates3 is None:
        plates3 = [ln.strip() for ln in (REPO / "results/valrep/val_plates_3valid.txt").read_text().split() if ln.strip()]
    RP.three_capture(w.rep, params, POLICIES, plates3).to_csv(out / "validation_three_capture.csv", index=False)
    if w.real is not None:
        RP.real_table(w.real, params, POLICIES).to_csv(out / "real_cells.csv", index=False)
    print("tables written")


# ------------------------------------------------------------------ stage hold
def stage_hold(w: World, out: Path, B: int) -> None:
    sel = _load(out / "selection.json")
    pols = list(dict.fromkeys([sel["decisions"]["R2"]["hold_policy"], sel["decisions"]["R1"]["hold_policy"]]))
    res = {"labels": {"R2": [sel["decisions"]["R2"]["hold_policy"], sel["decisions"]["R2"]["hold_label"]], "R1": [sel["decisions"]["R1"]["hold_policy"], sel["decisions"]["R1"]["hold_label"]]},
           "scoring": {p: SS.hold_scoring(w.fit, w.hold, p, B) for p in pols}}
    dump(res, out / "hold.json")
    params = sel["context"]["deployed_params"]
    o = SS.outputs(w.hold, {p: params[p] for p in POLICIES})
    draws = SS.Draws(w.hold["scene"].astype(str), B, SS.SEED_SCENE)
    for tag, by in (("by_band", ["capture", "sensor", "band_true"]), ("by_family", ["family"]), ("by_path", ["capture", "sensor", "path"]), ("overall", ["capture", "sensor"])):
        st = RP.add_intervals(RP.error_stats(w.hold, o, POLICIES, by), w.hold, o, by, _focus(sel), draws, "scene")
        st.to_csv(out / f"hold_{tag}.csv", index=False)
    print("hold scored:", {p: {t: v["median_ape"] for t, v in r["tables"].items()} for p, r in res["scoring"].items()})


# ------------------------------------------------------------------ main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["select", "tables", "hold", "par", "md"])
    ap.add_argument("--items", nargs="+", type=Path, default=[DATA / "collect/ACD_items.csv", DATA / "collect/B_items.csv"])
    ap.add_argument("--train-summary", type=Path, default=DATA / "traincap_summary.json")
    ap.add_argument("--real-runs", type=Path, default=DATA / "real")
    ap.add_argument("--real-cells", type=Path, default=REPO / "results/corrfit_real/real_cells.csv")
    ap.add_argument("--out", type=Path, default=REPO / "results/sizepolicy")
    ap.add_argument("--B", type=int, default=SS.B_DEFAULT)
    ap.add_argument("--par-dir", type=Path, default=None)
    return ap


def main(argv=None) -> None:
    a = build_parser().parse_args(argv)
    if a.stage == "md":
        from eval.size_policy_md import write_md
        write_md(a.out)
        return
    w = load_world(a.items, a.train_summary, a.real_runs, a.real_cells)
    if a.stage == "select":
        stage_select(w, a.out, a.B)
    elif a.stage == "tables":
        stage_tables(w, a.out, a.B)
    elif a.stage == "hold":
        stage_hold(w, a.out, a.B)
    elif a.stage == "par":
        from eval.size_policy_par import stage_par
        stage_par(w, a.out, a.B, a.par_dir)


if __name__ == "__main__":
    main(sys.argv[1:])
