"""s3f_score: the scorer of the fitted-SAM-3D arms (docs/S3D_FIT.md 0.13 (g), (i)): the candidates of A2 item 5, the choice by the rule of 0.8 under leave-one-category-out, the verdict against C1 = blend|w0.75, the tables.

    python -m eval.s3f_score score --rows results/s3dfit/stage2 --out results/s3dfit/stage2 [--candidates candidates.json] [--B 10000]
    python -m eval.s3f_score check-stage1a --ceil results/s3dfit/ceil [--B 10000]        (I5: the scorer on the stage-1a rows reproduces the committed q1 / q2 tables)

Everything is computed from the rows (`fit_rows.csv`: one row per scene x sensor x masks x rung x arm, the format of `results/s3deasy/item_rows.csv`); the statistics are those of the earlier tracks (`eval.voldial_r2a`: `Cfgs`,
`Matrix2`, `Stats`, `score_summary`, `delta`, `loco`, `pooled`; `eval.voldial_score`: `scores`, `pick`; `eval.voldial_stats`: category-clustered percentile intervals, B = 10 000, seed 20261206, the same draws for every
configuration of a context).  Score of a configuration = the worse sensor's median absolute percentage error; "paired" = on the same rows with the same draws.

Candidates (A2 item 5, final after the pruning of A2 item 4; plan order = the order of that item, pure arms first, then the blends in the same order):
    E0i|V_close|MED, R7|V_mesh|MED, R7|V_mesh|SIL, R7|V_close|MED, [R7|V_sil|MED], R8|V_mesh|MED, R8|V_mesh|SIL, R8|V_close|MED, [R8|V_sil|MED]   and each with |w0.75 (log-blend with plane closing, weight 0.75 on plane closing)
Changed constants for the pick rule (the convention of `voldial_r2a.count_changes`): 1 for a pure arm, 2 for a blend; distance 0; the plan order breaks every tie.
The rule: `voldial_r2a.loco(M, candidates, use_guards=False)` (tolerance 0.3 points, fewest changed constants, guards off).  The verdict (0.8): d = score of the pooled held-out predictions minus the score of C1 on the same rows (GT
masks, rung B, T0, all 46 items); CANDIDATE if the interval excludes 0 on the improving side AND the signed median of the pooled predictions is within +-3 % under both sensors AND with the chain's masks the arm chosen on all GT
rows (guards off, fixed) is not worse than C1 by more than 1.0 point; WORSE if the interval excludes 0 on the other side; else NULL (an improvement with a failed side condition is labelled NULL and annotated).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_score as SC
from eval import s3dfit_ceil_score as CS
from eval import voldial_r2a as R
from eval import voldial_score as VS
from eval import voldial_stats as S

W_BLEND = 0.75
C1, C2 = "blend|w0.75", "plane|stock"
BIAS_ABS = 3.0                                                    # 0.8: the bias condition is +-3 % (not the +-2 % of the earlier track's guards)
CHAIN_LIMIT = 1.0
PLAN_FITS = ("R7", "R8")
PLAN_COMPS = (("V_mesh", "MED"), ("V_mesh", "SIL"), ("V_close", "MED"), ("V_sil", "MED"))
PRIMARY = ("gt", "B", "all46", "all")
CONTEXTS = (("gt", "B"), ("gt", "NP"), ("sam", "B"))


# ------------------------------------------------------------------------------------------------------------------------------ the candidate list
def pure_names(vsil_ok: bool) -> list[str]:
    out = ["E0i|V_close|MED"]
    for fit in PLAN_FITS:
        out += [f"{fit}|{c}|{a}" for c, a in PLAN_COMPS if vsil_ok or c != "V_sil"]
    return out


def blend_name(name: str, w: float = W_BLEND) -> str:
    return f"{name}|w{R.fmt(w)}"


def cand_names(vsil_ok: bool) -> list[str]:
    p = pure_names(vsil_ok)
    return p + [blend_name(n) for n in p]


def candidate_list(vsil_ok: bool) -> dict:
    names = cand_names(vsil_ok)
    cands = []
    for i, n in enumerate(names):
        pure = not n.endswith(f"|w{R.fmt(W_BLEND)}")
        base = n if pure else n.rsplit("|", 1)[0]
        fit, comp, agg = base.split("|")
        cands.append({"name": n, "pure": pure, "changes": 1 if pure else 2, "distance": 0.0, "plan_order": i, "fit": fit, "composition": comp, "aggregate": agg, "blend_weight": None if pure else W_BLEND})
    return {"vsil_is_candidate": bool(vsil_ok), "n_candidates": len(cands), "candidates": cands,
            "readouts": ["V_tight (pruned by its ceiling, A2 item 4)", "SIL for the other compositions", "BESTSIL (the single view with the highest S_sil)", "BESTRES (the view with the lowest fit residual)", "every oracle cell and every TRUE x FIT row", "E0 (the midterm's own step = S_ext)"]
            + ([] if vsil_ok else ["V_sil (pruned by its ceiling, A2 item 4)"])}


# ------------------------------------------------------------------------------------------------------------------------------ the matrix of a context
def kind_of(name: str, cand: set[str]) -> str:
    if name in cand:
        return "candidate"
    if name.startswith(("TRUE|", "SAM|", "SAMbest|", "SAM8|", "TRUEfit-")) or name in SC.ORACLES:
        return "oracle"
    if name.split("|")[0] in ("E0i", "E0", "R7", "R8"):
        return "readout"
    return "baseline" if name in SC.BASELINE_NAMES else "reference"


def context_matrix(rows: pd.DataFrame, masks: str, rung: str, need: list[str], drop_flagged: bool = False, extra: list[str] | None = None) -> tuple[R.Matrix2, dict]:
    """The matrix of a context on the items that have a finite value of every arm of `need` under every sensor (the numbers dropped are in the info).  Configurations: the baselines of `voldial_r2a` (stock|stock, carve|stock,
    plane|stock, the blends of the two), every arm of `need` and its blend with plane closing at weight 0.75, and every other arm with finite values on the kept rows (references, read-outs, oracles)."""
    meta, piv = SC.context_frames(rows, masks, rung, drop_flagged)
    keep, info = SC.paired_rows(meta, piv, list(need))
    T = meta[keep].reset_index(drop=True)
    piv = {a: v[keep] for a, v in piv.items()}
    cf = R.Cfgs()
    R.gen_f2(cf, T)
    R.gen_blend(cf, T)
    vp = cf.vols["plane|stock"]
    for a in need:
        cf.add(a, piv[a], "S", a, {})
        cf.add(blend_name(a), R.log_blend(vp, piv[a], W_BLEND), "SBL", a, {"w": W_BLEND})
    for a, v in piv.items():
        if a in cf.vols or a in need or not np.isfinite(v).all() or (extra is not None and a not in extra):
            continue
        cf.add(a, v, "ORACLE" if kind_of(a, set()) == "oracle" else "REF", a, {})
    M = R.Matrix2(T, cf)
    plan = {n: i for i, n in enumerate(list(need) + [blend_name(a) for a in need])}
    for j, c in enumerate(M.cfgs):
        c["order"] = plan.get(c["name"], 1000 + j)
    info["n_rows"] = int(len(M.meta))
    return M, info


def cand_mask(M: R.Matrix2, need: list[str]) -> np.ndarray:
    names = set(need) | {blend_name(a) for a in need}
    return np.array([c["name"] in names for c in M.cfgs])


# ------------------------------------------------------------------------------------------------------------------------------ the rule, the verdict
def verdict(diff: float, lo: float, hi: float, signed: dict[str, float], chain_diff: float | None, bias_abs: float = BIAS_ABS, chain_limit: float = CHAIN_LIMIT) -> dict:
    """The verdict of 0.8 against C1.  diff / lo / hi = the paired difference (procedure minus C1; negative = better) and its interval; signed = the signed medians (%) of the pooled predictions per sensor; chain_diff = the
    score of the chosen arm minus C1's on the chain's masks (point estimate; None = not evaluated).  Labels: CANDIDATE, WORSE, NULL (the letter of 0.8; an improvement with a failed side condition is NULL, annotated)."""
    if not all(map(math.isfinite, (diff, lo, hi))):
        return {"label": "UNDEFINED", "improves": False, "wrong_side": False, "bias_ok": False, "chain_ok": False, "improves_but_side_condition_failed": False, "failed": ["interval not finite"]}
    improves, wrong = hi < 0.0, lo > 0.0
    bias_ok = len(signed) > 0 and all(abs(v) <= bias_abs for v in signed.values())
    chain_ok = chain_diff is not None and math.isfinite(chain_diff) and chain_diff <= chain_limit
    failed = [n for n, ok in (("bias: signed median within +-3 % under both sensors", bias_ok), ("chain masks: chosen arm not worse than C1 by more than 1.0 point", chain_ok)) if not ok]
    if improves and bias_ok and chain_ok:
        label = "CANDIDATE"
    elif wrong:
        label = "WORSE"
    else:
        label = "NULL"
    return {"label": label, "improves": bool(improves), "wrong_side": bool(wrong), "bias_ok": bool(bias_ok), "chain_ok": bool(chain_ok), "improves_but_side_condition_failed": bool(improves and failed), "failed": failed if improves else [], "chain_diff": chain_diff}


def procedure(M: R.Matrix2, st: R.Stats, need: list[str], ref: str = C1) -> dict:
    """The leave-one-category-out procedure over the candidates (guards off): the pooled held-out predictions per sensor (medians, score, interval, signed medians, p90), the paired difference to `ref` on the same rows with its
    interval, the choice of every fold, and the in-sample choice on all rows (the arm that the chain-mask condition fixes)."""
    cand = cand_mask(M, need)
    lo = R.loco(M, cand, use_guards=False)
    pl, pr = R.pooled(M, lo), R.pooled(M, lo, M.name_idx[ref])
    med = {s: float(np.median(pl["ape"][s])) for s in pl["ape"]}
    rmed = {s: float(np.median(pr["ape"][s])) for s in pr["ape"]}
    rep, rrep = st.rep_pred(pl["ape"], pl["cat"]), st.rep_pred(pr["ape"], pr["cat"])
    score, rscore = max(med.values()), max(rmed.values())
    d_lo, d_hi = S.interval(rep - rrep)
    s_lo, s_hi = S.interval(rep)
    sc, sg, catmed = VS.scores(M, np.ones(len(M.true), bool))
    j = VS.pick(sc, M, cand)
    return {"median": med, "score": score, "score_lo": s_lo, "score_hi": s_hi, "signed": {s: float(np.median(pl["sg"][s])) for s in pl["sg"]}, "p90": {s: S.pct(pl["ape"][s], 90) for s in pl["ape"]},
            "ref": ref, "ref_score": rscore, "diff": score - rscore, "diff_lo": d_lo, "diff_hi": d_hi, "chosen_per_fold": {c: M.names[k] for c, k in lo["chosen"].items()}, "insample_choice": None if j is None else M.names[j],
            "insample_score": None if j is None else float(sc[j]), "n": {s: int(len(pl["ape"][s])) for s in pl["ape"]}}


def fixed_vs(M: R.Matrix2, st: R.Stats, name: str | None, ref: str = C1) -> dict | None:
    """A fixed configuration against `ref` on the rows of a context: score, interval, signed medians, paired difference and its interval."""
    if name is None or name not in M.name_idx or ref not in M.name_idx:
        return None
    j, rj = M.name_idx[name], M.name_idx[ref]
    r = R.score_summary(M, st, j)
    d, lo, hi = R.delta(st, j, rj)
    return {"config": name, "score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"], "signed": {s: r[f"signed_{s}"] for s in M.sensors()}, "diff": d, "diff_lo": lo, "diff_hi": hi,
            "ref": ref, "ref_score": R.score_summary(M, st, rj)["score"]}


def table(M: R.Matrix2, st: R.Stats, cand: set[str], label: str = "plain") -> pd.DataFrame:
    c1, c2 = M.name_idx[C1], M.name_idx[C2]
    out = []
    for j, c in enumerate(M.cfgs):
        r = {"table": label, "config": c["name"], "kind": kind_of(c["name"], cand), "changes": c["changes"], **R.score_summary(M, st, j)}
        r["d_plane"], r["d_plane_lo"], r["d_plane_hi"] = R.delta(st, j, c2)
        r["d_c1"], r["d_c1_lo"], r["d_c1_hi"] = R.delta(st, j, c1)
        out.append(r)
    return pd.DataFrame(out)


CALIBRATED = "calibrated (read-out)"


def calibrated_matrix(M: R.Matrix2) -> tuple[R.Matrix2, dict]:
    """A3 item 6, a READ-OUT for ALL arms alike (every configuration of the matrix: the fitted arms, E0i, C1, C2, R0 = stock|stock, the read-outs, pure and blended): the leave-one-category-out multiplicative calibration.
    For an item of the held-out category the arm's volume is divided by b = the median, over the items of the OTHER categories, of that arm's V / V_true, taken per sensor (a matrix is one mask source and one rung).
    Returns a NEW matrix (the plain one is not touched) and the factor of every arm per sensor over all items (what a proposal would freeze).  No verdict, never a candidate."""
    ratio = M.V / M.true[:, None]
    Vc = M.V.copy()
    allb = {}
    for s in M.sensors():
        ms = M.sensor == s
        for c in sorted(set(M.cat)):
            held, train = ms & (M.cat == c), ms & (M.cat != c)
            if held.any() and train.any():
                Vc[held] = M.V[held] / np.median(ratio[train], axis=0)
        allb[s] = np.median(ratio[ms], axis=0)
    cf = R.Cfgs()
    for j, c in enumerate(M.cfgs):
        cf.add(c["name"], Vc[:, j], c["primary"], c["est"], {k: v for k, v in c["params"].items() if k != "est"})
    Mc = R.Matrix2(M.meta, cf)
    return Mc, {"factors_all_items": {s: {M.names[j]: float(b[j]) for j in range(len(M.names))} for s, b in allb.items()}}


def calibrated_table(M: R.Matrix2, B: int, cand: set[str]) -> pd.DataFrame:
    """The table headed "calibrated (read-out)": the plain arms' columns on the calibrated volumes (paired differences to the calibrated C1 and C2, the same draws), and the factor of each arm per sensor over all items."""
    Mc, info = calibrated_matrix(M)
    t = table(Mc, R.Stats(Mc, B), cand, CALIBRATED)
    for s in M.sensors():
        t[f"b_{s}"] = t["config"].map(info["factors_all_items"][s])
    return t


def height_readout(truefit: pd.DataFrame, meta: pd.DataFrame, B: int = 10_000) -> pd.DataFrame:
    """A3 item 4 (the check of the prediction of the inherited height loss): per mask source, rung, sensor and fit, the fitted height of the TRUE shape against its true height (TRUE x FIT rows; the item value is the median over the
    three seeds): the true height and the fitted height in mm, the difference in mm and in per cent of the true height; median over items with a category-clustered interval, 10th and 90th percentile."""
    d = truefit[np.isfinite(truefit["h_ratio"].astype(float))].copy()
    d["h_fit_mm"] = d["h_ratio"] * d["h_true_mm"]
    it = d.groupby(["masks", "rung", "sensor", "fit", "scene"], as_index=False).agg(h_true_mm=("h_true_mm", "first"), h_fit_mm=("h_fit_mm", "median"), ratio=("h_ratio", "median"), n_seeds=("seed", "nunique"))
    it["diff_mm"] = it["h_fit_mm"] - it["h_true_mm"]
    it["diff_pct"] = 100.0 * (it["ratio"] - 1.0)
    it = it.merge(meta.drop_duplicates("scene")[["scene", "category"]], on="scene", how="left")
    out = []
    for (masks, rung, sensor, fit), g in it.groupby(["masks", "rung", "sensor", "fit"]):
        g = g.dropna(subset=["category"])
        boot = S.Boot(sorted(set(g["category"].astype(str))), B=B)
        ci = boot.index(g["category"].astype(str).to_numpy())
        for q in ("h_true_mm", "h_fit_mm", "diff_mm", "diff_pct"):
            x = g[q].to_numpy(float)
            lo, hi = S.interval(boot.median(x, ci))
            out.append({"masks": masks, "rung": rung, "sensor": sensor, "fit": fit, "quantity": q, "n": int(len(g)), "median": float(np.median(x)), "median_lo": lo, "median_hi": hi, "p10": float(np.percentile(x, 10)), "p90": float(np.percentile(x, 90))})
    return pd.DataFrame(out)


def analyse(rows: pd.DataFrame, vsil_ok: bool, B: int = 10_000, tables: bool = True) -> dict:
    """The whole analysis: the primary context (GT masks, rung B, all 46 items, population all) with the procedure and its verdict, the chain-mask condition, and the read-out contexts (rung NP, the chain's masks; 20 mL and
    above; without the six flagged scenes) with the same quantities against C1 and C2 (they decide nothing)."""
    need = pure_names(vsil_ok)
    cand = set(cand_names(vsil_ok))
    res: dict = {"vsil_ok": bool(vsil_ok), "n_candidates": len(cand), "contexts": {}, "tables": {}, "tables_calibrated": {}}
    chain_M = chain_st = None
    for masks, rung in CONTEXTS:
        for set_ in ("all46", "without6"):
            for pop in ("all", "ge20"):
                key = (masks, rung, set_, pop)
                try:
                    M, info = context_matrix(rows, masks, rung, need, drop_flagged=(set_ == "without6"))
                    M = R.population(M, pop)
                    if len(M.meta) == 0:
                        continue
                    st = R.Stats(M, B)
                    ctx = {"info": info, "procedure": procedure(M, st, need), "n_scenes": int(M.meta["scene"].nunique()), "n_categories": int(len(set(M.cat)))}
                    if tables:
                        res["tables"]["/".join(key)] = table(M, st, cand)
                        res["tables_calibrated"]["/".join(key)] = calibrated_table(M, B, cand)                  # A3 item 6: a read-out for all arms, no verdict
                    res["contexts"]["/".join(key)] = ctx
                    if key == ("sam", "B", "all46", "all"):
                        chain_M, chain_st = M, st
                except Exception as e:                                                                    # noqa: BLE001  a read-out context may fail; the primary one may not
                    if key == PRIMARY:
                        raise
                    res.setdefault("errors", {})["/".join(key)] = repr(e)[:300]
    prim = res["contexts"]["/".join(PRIMARY)]["procedure"]
    chosen = prim["insample_choice"]
    chain = fixed_vs(chain_M, chain_st, chosen) if chain_M is not None else None
    v = verdict(prim["diff"], prim["diff_lo"], prim["diff_hi"], prim["signed"], None if chain is None else chain["diff"])
    res["verdict"] = {**v, "context": "GT masks, rung B, T0, all 46 items, population all", "diff": prim["diff"], "diff_lo": prim["diff_lo"], "diff_hi": prim["diff_hi"], "score": prim["score"], "c1_score": prim["ref_score"],
                      "signed": prim["signed"], "chosen_on_gt": chosen, "chain": chain}
    return res


def flat_procedures(res: dict) -> pd.DataFrame:
    out = []
    for k, c in res["contexts"].items():
        p = c["procedure"]
        masks, rung, set_, pop = k.split("/")
        out.append({"masks": masks, "rung": rung, "set": set_, "pop": pop, "n_scenes": c["n_scenes"], "score": p["score"], "score_lo": p["score_lo"], "score_hi": p["score_hi"], "ref_score": p["ref_score"], "diff_c1": p["diff"], "diff_c1_lo": p["diff_lo"],
                    "diff_c1_hi": p["diff_hi"], **{f"signed_{s}": v for s, v in p["signed"].items()}, "insample_choice": p["insample_choice"], "folds": len(p["chosen_per_fold"])})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ the stage-1a identity (I5)
RECOMPUTED = ("plane|stock", "blend|w0.75")                                                   # arms the matrix forms from v_plane / v_carve / the stock volume (the rows hold them to 10 significant digits)
TOL_RECOMPUTED = 1e-6                                                                             # percentage points; the same per-arm rule as `test_the_context_matrix_reproduces_the_committed_q1_rows` (observed 9.1e-9 on blend|w0.75, 7.1e-15 on every other arm)


def check_stage1a(ceil: Path, B: int = 10_000) -> dict:
    """I5: the scorer run on the stage-1a rows reproduces the committed `q1_tables.csv` / `q2_tables.csv` rows for the configurations both hold: through `s3dfit_ceil_score.table` (the same call) and through this module's
    `context_matrix` (the per-sensor medians, signed medians and p90 of the primary context)."""
    ceil = Path(ceil)
    rows = pd.read_csv(ceil / "item_rows.csv", low_memory=False)
    out = {"tables": {}, "context_matrix": {}}
    for q, arms in (("Q1", CS.Q1_ARMS), ("Q2", CS.Q2_ARMS)):
        new = CS.table(rows, q, arms, B)
        old = pd.read_csv(ceil / f"{q.lower()}_tables.csv", low_memory=False)
        num = [c for c in new.columns if pd.api.types.is_numeric_dtype(new[c]) and c in old.columns]
        merged = new.merge(old, on=["q", "masks", "rung", "set", "pop", "config"], suffixes=("_new", "_old"))
        diff = max(float(np.nanmax(np.abs(merged[f"{c}_new"].astype(float) - merged[f"{c}_old"].astype(float)))) for c in num if c not in ("q", "masks", "rung", "set", "pop", "config"))
        out["tables"][q] = {"rows_new": int(len(new)), "rows_old": int(len(old)), "rows_matched": int(len(merged)), "max_abs_difference": diff}
    old = pd.read_csv(ceil / "q1_tables.csv", low_memory=False)
    old = old[(old["masks"] == "gt") & (old["rung"] == "B") & (old["set"] == "all46") & (old["pop"] == "all")].set_index("config")
    arms = [a for a in CS.Q1_ARMS if a in set(rows["arm"])]
    M, info = context_matrix(rows, "gt", "B", [], extra=arms)
    st = R.Stats(M, 200)
    worst = worst_recomputed = 0.0                                                               # the arms of the rows file as they are / the two arms the matrix recomputes (see RECOMPUTED)
    for a in arms:
        if a not in M.name_idx or a not in old.index:
            continue
        r = R.score_summary(M, st, M.name_idx[a])
        for k in ("median_ip", "median_v3b", "signed_ip", "signed_v3b", "p90_ip", "p90_v3b", "score"):
            d = abs(float(r[k]) - float(old.loc[a, k]))
            if a in RECOMPUTED:
                worst_recomputed = max(worst_recomputed, d)
            else:
                worst = max(worst, d)
    out["context_matrix"] = {"configs": [a for a in arms if a in M.name_idx and a in old.index], "max_abs_difference": worst, "max_abs_difference_recomputed_arms": worst_recomputed, "recomputed_arms": list(RECOMPUTED), "n_rows": info["n_rows"]}
    out["ok"] = bool(all(v["max_abs_difference"] <= 1e-9 and v["rows_matched"] == v["rows_old"] for v in out["tables"].values()) and worst <= 1e-9 and worst_recomputed <= TOL_RECOMPUTED)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("score", "check-stage1a"))
    ap.add_argument("--rows", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--ceil", type=Path, default=Path("results/s3dfit/ceil"))
    ap.add_argument("--candidates", type=Path, default=None, help="candidates.json written by `eval.s3f_vsil prune` (default <rows>/candidates.json)")
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    if a.mode == "check-stage1a":
        r = check_stage1a(a.ceil, a.B)
        print(json.dumps(r))
        return 0 if r["ok"] else 1
    cand = json.loads((a.candidates or a.rows / "candidates.json").read_text())
    rows = pd.read_csv(a.rows / "fit_rows.csv", low_memory=False)
    res = analyse(rows, bool(cand["vsil_is_candidate"]), a.B)
    a.out.mkdir(parents=True, exist_ok=True)
    for k, t in res["tables"].items():
        t.to_csv(a.out / f"fit_table_{k.replace('/', '_')}.csv", index=False)
    for k, t in res["tables_calibrated"].items():
        t.to_csv(a.out / f"fit_table_calibrated_{k.replace('/', '_')}.csv", index=False)
    if (a.rows / "truefit_rows.csv").exists():
        height_readout(pd.read_csv(a.rows / "truefit_rows.csv", low_memory=False), rows[["scene", "category"]], a.B).to_csv(a.out / "fit_height_readout.csv", index=False)
    flat_procedures(res).to_csv(a.out / "fit_procedures.csv", index=False)
    (a.out / "fit_verdict.json").write_text(json.dumps({k: v for k, v in res.items() if k not in ("tables", "contexts")} | {"procedure_primary": res["contexts"]["/".join(PRIMARY)]["procedure"]}, indent=1, default=float))
    print(json.dumps(res["verdict"], default=float)[:900])
    return 0


if __name__ == "__main__":
    sys.exit(main())
