"""s3deasy_ceiling: the oracle ceilings of docs/S3D_EASY.md (Q2, 0.9.11), computed offline from the round-1 item rows and their component budgets.  numpy / pandas only; no GPU, no scan, no SAM 3D.

Per item (GT masks, stock knob set, the scored DEV rows, both sensors, a capture and a rung) with the component budget of the FORCED-CARVE run (columns b2_*, in mL; for rows where the stock gate chose the carve,
b2 is run 1) the budget identity holds exactly:

    v_carve - V_true = support + top + side + bottom_vis + hidden + neighbour + far + deep + shell + mesh_closing + hidden_model + residual        (b2_total_ml)

The unseen volume is U = hidden + far (docs/SURFACE_BIAS.md 0.8, the group "unseen" of eval.voldial_score.GROUPS); the hidden-volume model subtracts hidden_ml = -hidden_model.  The ceilings:

    O_hid1   = v_carve - hidden_model - U                          the hidden-volume model replaced by the TRUE unseen volume (no clip)
    O_hid2   = O_hid1 - shell - (top + side + bottom_vis)           the shell term also replaced by its true value (the net offset of the carved surface on the seen faces)
    O_hid1c, O_hid2c                                                the same with U clipped to [0, 0.5 x survivors] (the clip of S_hid's X, docs/SPLAT_FUSION.md C.3)
    O_plane  = v_env - true_prism_waste                             plane closing with its underside correction replaced by the true volume under the height field (the prism waste of the budget rows)

and their errors are exactly the remaining components (checked per item in `check_identity`).  The baselines are the committed estimators of eval.voldial_r2a (gen_f2, gen_blend); the statistics are
eval.voldial_r2a's Matrix2 / Stats / score_summary / delta (B = 10 000 category-clustered bootstrap draws, seed 20261206, the same draws for every configuration).

    python -m eval.s3deasy_ceiling --items results/voldial/round1/r1_items.csv --grids results/voldial/round2a/tables/grids.csv --out results/s3deasy/ceiling
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_r2a as R
from eval import voldial_score as VS

FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")
CAPTURES = ("T0", "T2", "T6")
RUNGS = ("B", "NP")
POPS = ("all", "ge20")
SETS = ("all46", "without6")
BASELINES = ("plane|stock", "blend|w0.75", "stock|stock", "carve|stock")
CEILINGS = ("O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c")
BUDGET_COLS = ("b2_hidden", "b2_far", "b2_top", "b2_side", "b2_bottom_vis", "b2_shell", "b2_hidden_model", "b2_survivors_ml", "b2_true_prism_waste_ml", "b2_support", "b2_neighbour", "b2_deep",
               "b2_mesh_closing", "b2_residual", "b2_total_ml", "b2_v_final_ml", "b2_gt_ml", "b2_check_sum")
STAT_COLS = ("median_ip", "lo_ip", "hi_ip", "signed_ip", "p90_ip", "median_v3b", "lo_v3b", "hi_v3b", "signed_v3b", "p90_v3b", "score", "score_lo", "score_hi")


# ------------------------------------------------------------------------------------------------------------------------------ rows
def term_frame(items: pd.DataFrame, capture: str, rung: str = "B", masks: str = "gt", knob: str = "stock") -> pd.DataFrame:
    """The scored single-owner DEV rows of one capture and rung (as voldial_r2a.term_frame, which is fixed to rung B) with the term columns of voldial_r2a and the budget columns of the forced-carve run."""
    d = items[(items["masks"] == masks) & (items["rung"] == rung) & (items["knob"] == knob) & (items["capture"] == capture)]
    d, _ = VS.prepare(d, "DEV")
    cols = list(R.TERM_COLS) + [c for c in BUDGET_COLS if c not in R.TERM_COLS]
    d = d[cols].copy()
    d["gate_used"] = d["gate_used"].astype(bool)
    d["gt_id"] = d["gt_id"].astype(float).astype(int)
    if d.duplicated(R.KEY).any():
        raise ValueError(f"duplicate rows for {capture} {rung} {masks} {knob}")
    return d.sort_values(R.KEY).reset_index(drop=True)


def ceilings(T: pd.DataFrame) -> dict[str, np.ndarray]:
    """The oracle volumes (mL) of the rows of T; see the module docstring."""
    g = lambda c: T[c].to_numpy(float)                                                      # noqa: E731
    vc, hm, shell = g("v_carve"), g("b2_hidden_model"), g("b2_shell")
    U = g("b2_hidden") + g("b2_far")
    vis = g("b2_top") + g("b2_side") + g("b2_bottom_vis")
    Uc = np.clip(U, 0.0, 0.5 * g("b2_survivors_ml"))
    o1 = vc - hm - U
    o1c = vc - hm - Uc
    return {"O_hid1": o1, "O_hid2": o1 - shell - vis, "O_hid1c": o1c, "O_hid2c": o1c - shell - vis, "O_plane": g("v_env") - g("b2_true_prism_waste_ml")}


def check_identity(T: pd.DataFrame, tol: float = 1e-6) -> dict:
    """The exactness checks of the ceilings against the budget identity (max abs deviation in mL over the rows): the forced-carve run's final volume equals v_carve, its truth equals true_vol_ml, the components
    add up, and the error of O_hid1 / O_hid2 is exactly the sum of the remaining components."""
    g = lambda c: T[c].to_numpy(float)                                                      # noqa: E731
    O = ceilings(T)
    true = g("true_vol_ml")
    rest1 = g("b2_support") + g("b2_top") + g("b2_side") + g("b2_bottom_vis") + g("b2_neighbour") + g("b2_deep") + g("b2_shell") + g("b2_mesh_closing") + g("b2_residual")
    rest2 = g("b2_support") + g("b2_neighbour") + g("b2_deep") + g("b2_mesh_closing") + g("b2_residual")
    out = {"n": int(len(T)),
           "v_carve_vs_b2_v_final": float(np.max(np.abs(g("v_carve") - g("b2_v_final_ml")))),
           "truth_vs_b2_gt": float(np.max(np.abs(true - g("b2_gt_ml")))),
           "budget_check_sum": float(np.max(np.abs(g("b2_check_sum")))),
           "O_hid1_error_vs_rest": float(np.max(np.abs((O["O_hid1"] - true) - rest1))),
           "O_hid2_error_vs_rest": float(np.max(np.abs((O["O_hid2"] - true) - rest2)))}
    out["ok"] = bool(all(v <= tol for k, v in out.items() if k not in ("n", "ok")))
    return out


def build(T: pd.DataFrame, with_oracles: bool = True) -> R.Cfgs:
    C = R.Cfgs()
    R.gen_f2(C, T)
    R.gen_blend(C, T)
    if with_oracles:
        for name, vol in ceilings(T).items():
            C.add(name, vol, "CEIL", "oracle", {})
    return C


# ------------------------------------------------------------------------------------------------------------------------------ tables
def context_rows(T: pd.DataFrame, capture: str, rung: str, set_name: str, B: int) -> tuple[list[dict], dict]:
    """The rows (one per configuration x population) of one context; returns (rows, identity check)."""
    chk = check_identity(T)
    M = R.Matrix2(T, build(T))
    rows = []
    for pop in POPS:
        Mp = R.population(M, pop)
        st = R.Stats(Mp, B=B)
        ref_p, ref_b = Mp.name_idx["plane|stock"], Mp.name_idx["blend|w0.75"]
        for name in list(BASELINES) + [c for c in CEILINGS if c in Mp.name_idx] + [n for n in ("blend|w0.25", "blend|w0.5") if n in Mp.name_idx]:
            j = Mp.name_idx[name]
            r = {"capture": capture, "rung": rung, "set": set_name, "pop": pop, "config": name, "n_ip": int((Mp.sensor == "ip").sum()), "n_v3b": int((Mp.sensor == "v3b").sum()),
                 "n_scenes": int(Mp.meta["scene"].nunique()), "n_categories": int(len(set(Mp.cat)))}
            r.update(R.score_summary(Mp, st, j))
            r["d_plane"], r["d_plane_lo"], r["d_plane_hi"] = R.delta(st, j, ref_p)
            r["d_bl75"], r["d_bl75_lo"], r["d_bl75_hi"] = R.delta(st, j, ref_b)
            rows.append(r)
    return rows, chk


def run(items_csv: Path, B: int = 10_000, captures=CAPTURES, rungs=RUNGS) -> tuple[pd.DataFrame, list[dict]]:
    items = pd.read_csv(items_csv, low_memory=False)
    out, checks = [], []
    for rung in rungs:
        for capture in captures:
            T_all = term_frame(items, capture, rung)
            for set_name in SETS:
                T = T_all if set_name == "all46" else T_all[~T_all["scene"].isin(FLAGGED)].reset_index(drop=True)
                rows, chk = context_rows(T, capture, rung, set_name, B)
                out += rows
                checks.append({"capture": capture, "rung": rung, "set": set_name, **chk})
    return pd.DataFrame(out), checks


def reproduce(df: pd.DataFrame, grids_csv: Path, atol: float = 1e-9) -> dict:
    """The T0 / rung B / all-46 rows of the four baselines against the committed `grids.csv` (masks gt, context T0): max abs difference per population; ok iff <= atol."""
    g = pd.read_csv(grids_csv)
    g = g[(g["masks"] == "gt") & (g["context"] == "T0")]
    res, worst = {}, 0.0
    for pop, gp in (("all", "all"), ("ge20", "ge20")):
        for name in BASELINES:
            a = df[(df["capture"] == "T0") & (df["rung"] == "B") & (df["set"] == "all46") & (df["pop"] == pop) & (df["config"] == name)]
            b = g[(g["pop"] == gp) & (g["config"] == name)].drop_duplicates("config")
            if len(a) != 1 or len(b) != 1:
                raise ValueError(f"cannot compare {pop} {name}: {len(a)} / {len(b)} rows")
            d = {c: float(abs(float(a[c].iloc[0]) - float(b[c].iloc[0]))) for c in STAT_COLS}
            res[f"{pop}:{name}"] = max(d.values())
            worst = max(worst, res[f"{pop}:{name}"])
    return {"max_abs_diff": worst, "per_row": res, "atol": atol, "ok": bool(worst <= atol)}


# ------------------------------------------------------------------------------------------------------------------------------ markdown
def f1(x: float) -> str:
    return "nan" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1f}"


def ci(m, lo, hi) -> str:
    return f"{f1(m)} [{f1(lo)}, {f1(hi)}]"


def table_md(d: pd.DataFrame) -> str:
    """One context x population: configurations down, per-sensor medians with intervals, score with interval, signed medians, p90, the paired change against plane|stock and against blend|w0.75."""
    L = ["| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |", "|---|---|---|---|---|---|---|---|"]
    for r in d.itertuples():
        nm = r.config.replace("|", "/")
        L.append(f"| {nm} | {ci(r.median_ip, r.lo_ip, r.hi_ip)} | {ci(r.median_v3b, r.lo_v3b, r.hi_v3b)} | {ci(r.score, r.score_lo, r.score_hi)} | {f1(r.signed_ip)} / {f1(r.signed_v3b)} | "
                 f"{f1(r.p90_ip)} / {f1(r.p90_v3b)} | {ci(r.d_plane, r.d_plane_lo, r.d_plane_hi)} | {ci(r.d_bl75, r.d_bl75_lo, r.d_bl75_hi)} |")
    return "\n".join(L)


def markdown(df: pd.DataFrame, checks: list[dict], repro: dict) -> str:
    L = ["# s3deasy ceiling (docs/S3D_EASY.md Q2, 0.9.11)", "",
         "Per item, GT masks, stock knob set, the scored DEV rows of `results/voldial/round1/r1_items.csv`, both sensors; median APE in % (95 % category-clustered percentile interval, B = 10 000, seed 20261206), the score = the worse "
         "sensor's median, signed medians and 90th percentiles in %, `score minus X` = the paired difference of the scores (same draws). `all46` = the 46 DEV scenes, `without6` = without s998000, s998025, s998048, s998057, "
         "s998059, s998061 (their truth solids have interior surfaces: the volume is exact, the split of the error into components is not). Populations: `all` and `ge20` (true volume of 20 mL and above).", "",
         "Definitions (`pipeline/eval/s3deasy_ceiling.py`, committed reading `docs/S3D_EASY.md` 0.9.11): U = hidden + far of the forced-carve budget; "
         "O_hid1 = v_carve - hidden_model - U; O_hid2 = O_hid1 - shell - (top + side + bottom_vis); O_hid1c / O_hid2c = the same with U clipped to [0, 0.5 x survivors]; O_plane = v_env - true prism waste.", "",
         f"Reproduction of the committed baseline medians (`results/voldial/round2a/tables/grids.csv`, T0, rung B, all46, populations all and ge20, {len(BASELINES)} baselines x 13 columns): max abs difference "
         f"{repro['max_abs_diff']:.3g} (tolerance {repro['atol']:g}), ok = {repro['ok']}.", "",
         f"Budget identity checks per context (max abs deviation in mL): all ok = {all(c['ok'] for c in checks)}; worst O_hid1 error vs the remaining components {max(c['O_hid1_error_vs_rest'] for c in checks):.3g}, "
         f"O_hid2 {max(c['O_hid2_error_vs_rest'] for c in checks):.3g}, v_carve vs the budget's final volume {max(c['v_carve_vs_b2_v_final'] for c in checks):.3g}.", ""]
    for rung in RUNGS:
        for set_name in SETS:
            for cap in CAPTURES:
                for pop in POPS:
                    d = df[(df["rung"] == rung) & (df["set"] == set_name) & (df["capture"] == cap) & (df["pop"] == pop)]
                    if not len(d):
                        continue
                    r0 = d.iloc[0]
                    L += [f"## rung {rung}, {set_name}, {cap}, population {pop}: {int(r0.n_ip)} items ip, {int(r0.n_v3b)} items v3b, {int(r0.n_scenes)} scenes, {int(r0.n_categories)} categories", "", table_md(d), ""]
    return "\n".join(L) + "\n"


def _row(df: pd.DataFrame, rung: str, set_name: str, cap: str, pop: str, config: str):
    d = df[(df["rung"] == rung) & (df["set"] == set_name) & (df["capture"] == cap) & (df["pop"] == pop) & (df["config"] == config)]
    if len(d) != 1:
        raise KeyError((rung, set_name, cap, pop, config, len(d)))
    return d.iloc[0]


def doc_md(df: pd.DataFrame, checks: list[dict], repro: dict) -> str:
    """The text of section 1 of docs/S3D_EASY.md, generated from the rows (every number comes from ceiling.csv)."""
    names = [c for c in list(BASELINES) + ["O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c"]]
    L = ["## 1. The ceiling (Q2; written by the stage-1 worker, numbers only, no verdict)", "",
         "Files: `results/s3deasy/ceiling/ceiling.md` (every table: rungs B and NP, T0 / T2 / T6, the 46 DEV scenes and without the six flagged scenes, populations all and 20 mL and above), `ceiling.csv` (the rows behind it), `checks.json` "
         "(the exactness checks); code `pipeline/eval/s3deasy_ceiling.py` (reuses `eval.voldial_r2a` and `eval.voldial_stats`: category-clustered percentile intervals, B = 10 000, seed 20261206, the same draws for every "
         "configuration), tests `pipeline/tests/test_s3deasy_ceiling.py`. The definitions are those of 0.9.11 (committed before the numbers were computed). Median APE in %, [95 % interval], the score = the worse sensor's "
         "median, signed medians in %, `diff` = the paired difference of the scores against plane|stock with its interval. Rows: the scored DEV items of `results/voldial/round1/r1_items.csv`, GT masks, stock knob set.", "",
         f"Checks: the four baselines at T0, rung B, all46, populations all and ge20 reproduce the committed `results/voldial/round2a/tables/grids.csv` (13 columns each) with a maximum absolute difference of {repro['max_abs_diff']:.2g}; "
         f"the budget identity holds in every context (maximum deviation of the error of O_hid1 / O_hid2 from the remaining components {max(c['O_hid1_error_vs_rest'] for c in checks):.2g} / "
         f"{max(c['O_hid2_error_vs_rest'] for c in checks):.2g} mL; of the forced-carve run's final volume from `v_carve` {max(c['v_carve_vs_b2_v_final'] for c in checks):.2g} mL).", ""]
    L += ["### 1.1 T0 (the standard capture), rung B", ""]
    for set_name in SETS:
        for pop in POPS:
            r0 = _row(df, "B", set_name, "T0", pop, "plane|stock")
            L += [f"**{set_name}, population {pop}: {int(r0.n_ip)} items per sensor (ip, v3b), {int(r0.n_scenes)} scenes, {int(r0.n_categories)} categories.**", "",
                  table_md(df[(df["rung"] == "B") & (df["set"] == set_name) & (df["capture"] == "T0") & (df["pop"] == pop) & df["config"].isin(names)].set_index("config").loc[names].reset_index()), ""]
    L += ["### 1.2 Score [95 %] of every configuration at every capture and rung (population all)", ""]
    for set_name in SETS:
        r0 = _row(df, "B", set_name, "T0", "all", "plane|stock")
        L += [f"**{set_name}: {int(r0.n_ip)} items per sensor.** The rows O_* use the truth of the budget rows; rung NP has the same depth for both sensors.", "",
              "| config | B T0 | B T2 | B T6 | NP T0 | NP T2 | NP T6 |", "|---|---|---|---|---|---|---|"]
        for n in names:
            cells = [ci(*(_row(df, rg, set_name, cp, "all", n)[k] for k in ("score", "score_lo", "score_hi"))) for rg in RUNGS for cp in CAPTURES]
            L.append(f"| {n.replace('|', '/')} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["### 1.3 What the numbers are (read off the tables above; no verdict)", ""]
    for set_name in SETS:
        for pop in POPS:
            b = {n: _row(df, "B", set_name, "T0", pop, n) for n in ("plane|stock", "blend|w0.75", "carve|stock", "O_hid1", "O_hid2", "O_plane")}
            npr = {n: _row(df, "NP", set_name, "T0", pop, n) for n in ("plane|stock", "O_hid1", "O_hid2")}
            L.append(f"* {set_name}, {pop}, T0: at rung B plane|stock scores {ci(b['plane|stock'].score, b['plane|stock'].score_lo, b['plane|stock'].score_hi)}, blend|w0.75 {ci(b['blend|w0.75'].score, b['blend|w0.75'].score_lo, b['blend|w0.75'].score_hi)}, "
                     f"carve|stock {ci(b['carve|stock'].score, b['carve|stock'].score_lo, b['carve|stock'].score_hi)}; O_hid1 {ci(b['O_hid1'].score, b['O_hid1'].score_lo, b['O_hid1'].score_hi)} "
                     f"(diff {ci(b['O_hid1'].d_plane, b['O_hid1'].d_plane_lo, b['O_hid1'].d_plane_hi)}), O_hid2 {ci(b['O_hid2'].score, b['O_hid2'].score_lo, b['O_hid2'].score_hi)} "
                     f"(diff {ci(b['O_hid2'].d_plane, b['O_hid2'].d_plane_lo, b['O_hid2'].d_plane_hi)}), O_plane {ci(b['O_plane'].score, b['O_plane'].score_lo, b['O_plane'].score_hi)} "
                     f"(diff {ci(b['O_plane'].d_plane, b['O_plane'].d_plane_lo, b['O_plane'].d_plane_hi)}); at rung NP plane|stock {ci(npr['plane|stock'].score, npr['plane|stock'].score_lo, npr['plane|stock'].score_hi)}, "
                     f"O_hid1 {ci(npr['O_hid1'].score, npr['O_hid1'].score_lo, npr['O_hid1'].score_hi)} (diff {ci(npr['O_hid1'].d_plane, npr['O_hid1'].d_plane_lo, npr['O_hid1'].d_plane_hi)}), "
                     f"O_hid2 {ci(npr['O_hid2'].score, npr['O_hid2'].score_lo, npr['O_hid2'].score_hi)} (diff {ci(npr['O_hid2'].d_plane, npr['O_hid2'].d_plane_lo, npr['O_hid2'].d_plane_hi)}); "
                     f"n = {int(b['plane|stock'].n_ip)} items per sensor.")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", type=Path, default=Path("results/voldial/round1/r1_items.csv"))
    ap.add_argument("--grids", type=Path, default=Path("results/voldial/round2a/tables/grids.csv"))
    ap.add_argument("--out", type=Path, default=Path("results/s3deasy/ceiling"))
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    df, checks = run(a.items, a.B)
    repro = reproduce(df, a.grids) if a.B == 10_000 else {"max_abs_diff": float("nan"), "per_row": {}, "atol": 1e-9, "ok": False, "note": "B != 10000: intervals not comparable"}
    a.out.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out / "ceiling.csv", index=False, float_format="%.10g")
    (a.out / "ceiling.md").write_text(markdown(df, checks, repro))
    (a.out / "section1.md").write_text(doc_md(df, checks, repro))
    (a.out / "checks.json").write_text(json.dumps({"identity": checks, "reproduction": repro}, indent=1))
    print("rows", len(df), "identity ok", all(c["ok"] for c in checks), "reproduction max abs diff", repro["max_abs_diff"], "ok", repro["ok"])
    return 0 if repro["ok"] and all(c["ok"] for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
