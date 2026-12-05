"""s3deasy_score: the scorer of docs/S3D_EASY.md: the metrics of 0.5 for every arm, the blends of 0.4, the choice by the rule of 0.7 under leave-one-category-out, the verdict of 0.6, the read-outs of 0.7.

    python -m eval.s3deasy_score --rows results/s3deasy/item_rows.csv --out results/s3deasy/score [--B 10000]

Everything is computed from the item rows (`eval.s3deasy_rows`); the statistics are those of the volume-dial study (`eval.voldial_r2a`: `Cfgs`, `Matrix2`, `Stats`, `score_summary`, `delta`, `loco`, `pooled`; `eval.voldial_score`:
`scores`, `guard_g1_g2`, `pick`; `eval.voldial_stats`: category-clustered percentile intervals, B = 10 000, seed 20261206, the same draws for every configuration of a context).  Error of an item = |V - V_true| / V_true; the score
of a configuration = the WORSE sensor's median APE; "paired" = on the same rows with the same draws.

Configurations of a context (items present for every candidate and baseline in both sensors; a row without a SAM 3D value of an arm leaves the item out of the context, and is counted):
    baselines         plane|stock, blend|w0.75, blend|w0.5, blend|w0.25 (plane closing and the forced carve), stock|stock (the shipped gate), carve|stock
    candidates (16)   S_ext, S_fuse, S_mid, S_hid, and their blends with plane closing  S|w0.75, S|w0.5, S|w0.25  (`voldial_r2a.log_blend(plane, S, w)`, w on plane closing, 1 mL floor); changed constants 1 for a pure arm, 2 for
                      a blend, distance 0, plan order = the order just given with the blends w = 0.75, 0.5, 0.25 (0.9.10)
    references        S_raw and f, and the three blends of f with plane closing (never candidates; no blend of S_raw is formed, 0.9.5)
    oracles           O_ext (A2), O_hid1, O_hid2, O_plane, O_hid1c, O_hid2c (they use the truth and select nothing)
The rule: `voldial_r2a.loco(M, candidates, use_guards=True)` = for every held-out category the rule of 0.7 (`voldial_score.pick`, tolerance 0.3 points, fewest changed constants; guards G1 and G2 on the training rows,
`stock|stock` the reference of G2) picks one candidate on the other categories and applies it to the held-out items; a fold in which no candidate passes the guards takes `stock|stock` (the committed procedure).  The number of
such folds and the same procedure with the guards off are printed next to it (the second is a labelled read-out, not the rule).

Verdict (0.6; `verdict()`): d = score of the LOCO-pooled predictions minus the score of plane|stock on the same rows (GT masks, rung B, T0, all 46 items), interval from the same draws.
  CANDIDATE   the interval excludes 0 on the improving side (upper end < 0) AND the signed median of the pooled predictions is within +-2 % under both sensors AND with the chain's masks the arm chosen on the GT masks
              (the rule applied to all GT rows, guards on; its candidate and weight fixed) scores at most 1.0 point worse than plane|stock on the same rows (point estimate)
  NULL        the interval includes 0 (lower end <= 0 <= upper end)
  WORSE       the interval excludes 0 on the wrong side (lower end > 0)
  The text of 0.6 does not name the case "the interval excludes 0 on the improving side but a side condition fails": it is printed as IMPROVES, NOT A CANDIDATE with the failed conditions (a reading, 0.10 of the doc).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_ceiling as C
from eval import voldial_r2a as R
from eval import voldial_score as VS
from eval import voldial_stats as S

CAND_PURE = ("S_ext", "S_fuse", "S_mid", "S_hid")
REF_PURE = ("S_raw", "f")
WEIGHTS = (0.75, 0.5, 0.25)
ORACLES = ("O_ext", "O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c")
BASELINE_NAMES = ("plane|stock", "blend|w0.75", "blend|w0.5", "blend|w0.25", "stock|stock", "carve|stock")
CONVEX_CUT = 0.8411
G1_ABS = VS.G1_ABS
CHAIN_LIMIT = 1.0
FLAGGED = C.FLAGGED
KEY = R.KEY
PRIMARY = ("gt", "B", "all46", "all")


def blend_name(arm: str, w: float) -> str:
    return f"{arm}|w{R.fmt(w)}"


def cand_names() -> list[str]:
    """The 16 candidates in plan order."""
    return list(CAND_PURE) + [blend_name(a, w) for w in WEIGHTS for a in CAND_PURE]


PLAN = {n: i for i, n in enumerate(cand_names())}


# ------------------------------------------------------------------------------------------------------------------------------ one context
def context_frames(rows: pd.DataFrame, masks: str, rung: str, drop_flagged: bool = False) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """The meta / term frame of a context (one row per sensor x scene x true item, sorted by KEY) and the volumes of every arm aligned with it (NaN where there is none)."""
    d = rows[(rows["masks"] == masks) & (rows["rung"] == rung)]
    if drop_flagged:
        d = d[~d["flagged"].astype(str).str.lower().isin(["true", "1", "1.0"])]
    meta = d[d["arm"] == "stock|stock"].drop_duplicates(KEY).sort_values(KEY).reset_index(drop=True)
    idx = pd.MultiIndex.from_frame(meta[KEY])
    piv = {}
    for arm, g in d[d["arm"] != "stock|stock"].groupby("arm"):
        s = g.drop_duplicates(KEY).set_index(KEY)["volume_ml"].astype(float)
        piv[arm] = s.reindex(idx).to_numpy()
    meta["convex"] = np.where(~np.isfinite(pd.to_numeric(meta["gt_convexity"], errors="coerce")), "unknown", np.where(pd.to_numeric(meta["gt_convexity"], errors="coerce") >= CONVEX_CUT, "convex", "concave"))
    return meta, piv


def paired_rows(meta: pd.DataFrame, piv: dict[str, np.ndarray], arms) -> tuple[np.ndarray, dict]:
    """Rows of the items that have a finite volume of every arm in `arms` under EVERY sensor of the context (the comparisons are paired on the items every compared arm has)."""
    ok = np.ones(len(meta), bool)
    for a in arms:
        ok &= np.isfinite(piv[a]) if a in piv else False
    key = meta["scene"].astype(str) + "/" + meta["gt_id"].astype(str)
    item_ok = pd.Series(ok).groupby(key.to_numpy()).transform("all").to_numpy()
    n_items = key.nunique()
    return item_ok, {"items": int(n_items), "items_kept": int(key[item_ok].nunique()), "rows_dropped": int((~item_ok).sum())}


def build_cfgs(T: pd.DataFrame, piv: dict[str, np.ndarray]) -> R.Cfgs:
    C_ = R.Cfgs()
    R.gen_f2(C_, T)
    R.gen_blend(C_, T)
    vp = C_.vols["plane|stock"]
    for a in CAND_PURE + REF_PURE:
        if a in piv and np.isfinite(piv[a]).all():
            C_.add(a, piv[a], "S" if a in CAND_PURE else "REF", a, {})
            for w in (WEIGHTS if a != "S_raw" else ()):                                      # 0.9.5: no blend of S_raw is formed; f has its three blends as reference rows (0.9.7)
                C_.add(blend_name(a, w), R.log_blend(vp, piv[a], w), "SBL" if a in CAND_PURE else "REFBL", a, {"w": w})
    for o in ORACLES:
        if o in piv and np.isfinite(piv[o]).all():
            C_.add(o, piv[o], "ORACLE", "oracle", {})
    return C_


def build_matrix(rows: pd.DataFrame, masks: str, rung: str, drop_flagged: bool = False, need=CAND_PURE) -> tuple[R.Matrix2, dict]:
    """The matrix of a context; `need` = the arms every kept item must have (the four candidates; () for the baselines and oracles alone)."""
    meta, piv = context_frames(rows, masks, rung, drop_flagged)
    keep, info = paired_rows(meta, piv, list(need))
    T = meta[keep].reset_index(drop=True)
    piv = {a: v[keep] for a, v in piv.items()}
    M = R.Matrix2(T, build_cfgs(T, piv))
    for j, c in enumerate(M.cfgs):                                          # the plan order of 0.9.10 for the last tie-break of the rule
        c["order"] = PLAN.get(c["name"], 1000 + j)
    return M, info


def cand_mask(M: R.Matrix2) -> np.ndarray:
    return np.array([c["name"] in PLAN for c in M.cfgs])


def kind_of(name: str) -> str:
    if name in PLAN:
        return "candidate"
    if name in ORACLES:
        return "oracle"
    if name.split("|")[0] in REF_PURE:
        return "reference"
    return "baseline"


def table(M: R.Matrix2, st: R.Stats) -> pd.DataFrame:
    plane, b75 = M.name_idx["plane|stock"], M.name_idx["blend|w0.75"]
    out = []
    for j, c in enumerate(M.cfgs):
        r = {"config": c["name"], "kind": kind_of(c["name"]), "changes": c["changes"], **R.score_summary(M, st, j)}
        r["d_plane"], r["d_plane_lo"], r["d_plane_hi"] = R.delta(st, j, plane)
        r["d_bl75"], r["d_bl75_lo"], r["d_bl75_hi"] = R.delta(st, j, b75)
        out.append(r)
    df = pd.DataFrame(out)
    order = {n: i for i, n in enumerate(list(BASELINE_NAMES) + cand_names() + [f"{a}" for a in REF_PURE] + [blend_name("f", w) for w in WEIGHTS] + list(ORACLES))}
    return df.sort_values("config", key=lambda s: s.map(lambda n: order.get(n, 999))).reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------------------------------ the rule and its predictions
def loco_summary(M: R.Matrix2, st: R.Stats, lo: dict) -> dict:
    """The held-out predictions of the procedure pooled: per-sensor medians, score and interval, signed medians, the paired difference to plane|stock on the same rows (same draws), the guards on the pooled
    predictions, the folds' choices and the number of folds in which no candidate passed the guards (the shipped gate was applied)."""
    plane = M.name_idx["plane|stock"]
    pl, pr = R.pooled(M, lo), R.pooled(M, lo, plane)
    med = {s: float(np.median(pl["ape"][s])) for s in pl["ape"]}
    ref = {s: float(np.median(pr["ape"][s])) for s in pr["ape"]}
    rep = st.rep_pred(pl["ape"], pl["cat"])
    rep_ref = st.rep_pred(pr["ape"], pr["cat"])
    score, ref_score = max(med.values()), max(ref.values())
    d_lo, d_hi = S.interval(rep - rep_ref)
    s_lo, s_hi = S.interval(rep)
    g = R.guards_pooled(M, pl)
    chosen = {c: M.names[j] for c, j in lo["chosen"].items()}
    return {"median": med, "score": score, "score_lo": s_lo, "score_hi": s_hi, "signed": {s: float(np.median(pl["sg"][s])) for s in pl["sg"]}, "p90": {s: S.pct(pl["ape"][s], 90) for s in pl["ape"]},
            "plane_score": ref_score, "diff": score - ref_score, "diff_lo": d_lo, "diff_hi": d_hi, "g1": g["g1"], "g2": g["g2"], "folds": len(chosen), "folds_no_candidate": int(sum(1 for j in lo["chosen"].values() if j == M.stock_idx)),
            "chosen": chosen, "n": {s: int(len(pl["ape"][s])) for s in pl["ape"]}}


def selection(M: R.Matrix2, st: R.Stats) -> dict:
    """The in-sample choice (the rule on all rows, guards on and off) and the leave-one-category-out procedure (guards on = the rule; guards off = a read-out)."""
    cand = cand_mask(M)
    all_rows = np.ones(len(M.true), bool)
    sc, sg, catmed = VS.scores(M, all_rows)
    g12 = VS.guard_g1_g2(M, sg, catmed)
    jg, jf = VS.pick(sc, M, cand & g12), VS.pick(sc, M, cand)
    adm = [M.names[j] for j in np.nonzero(cand & g12)[0]]
    best = int(np.argmin(np.where(cand, sc, np.inf)))
    out = {"insample_guarded": None if jg is None else M.names[jg], "insample_unguarded": None if jf is None else M.names[jf], "n_admissible": len(adm), "admissible": adm,
           "best_score_candidate": M.names[best], "best_score": float(sc[best]), "signed_best": {s: float(v[best]) for s, v in sg.items()}}
    out["loco"] = loco_summary(M, st, R.loco(M, cand, use_guards=True))
    out["loco_unguarded"] = loco_summary(M, st, R.loco(M, cand, use_guards=False))
    return out


def fixed_vs_plane(M: R.Matrix2, st: R.Stats, name: str | None) -> dict | None:
    """A fixed configuration against plane|stock on the rows of the context: score, interval, signed medians and the paired difference with its interval."""
    if name is None or name not in M.name_idx:
        return None
    j, plane = M.name_idx[name], M.name_idx["plane|stock"]
    r = R.score_summary(M, st, j)
    d, lo, hi = R.delta(st, j, plane)
    return {"config": name, "score": r["score"], "score_lo": r["score_lo"], "score_hi": r["score_hi"], "signed": {s: r[f"signed_{s}"] for s in M.sensors()}, "diff": d, "diff_lo": lo, "diff_hi": hi,
            "plane_score": R.score_summary(M, st, plane)["score"]}


def verdict(diff: float, lo: float, hi: float, signed: dict[str, float], chain_diff: float | None, g1_abs: float = G1_ABS, chain_limit: float = CHAIN_LIMIT) -> dict:
    """The verdict of 0.6.  diff / lo / hi = the paired difference (arm minus plane|stock, negative = better) and its interval; signed = the signed medians (%) of the arm under each sensor; chain_diff = the score of the
    chosen arm minus the score of plane|stock on the chain's masks (point estimate; None = not evaluated)."""
    if not all(map(math.isfinite, (diff, lo, hi))):
        return {"label": "UNDEFINED", "improves": False, "wrong_side": False, "c1": False, "c2": False, "c3": False, "failed": ["interval not finite"]}
    improves, wrong = hi < 0.0, lo > 0.0
    c2 = all(abs(v) <= g1_abs for v in signed.values()) and len(signed) > 0
    c3 = chain_diff is not None and math.isfinite(chain_diff) and chain_diff <= chain_limit
    failed = [n for n, ok in (("signed median within +-2 % under both sensors", c2), ("chain masks not worse than plane closing by more than 1.0 point", c3)) if not ok]
    if improves and c2 and c3:
        label = "CANDIDATE"
    elif wrong:
        label = "WORSE"
    elif improves:
        label = "IMPROVES, NOT A CANDIDATE"
    else:
        label = "NULL"
    return {"label": label, "improves": bool(improves), "wrong_side": bool(wrong), "c1": bool(improves), "c2": bool(c2), "c3": bool(c3), "failed": failed if improves else [], "chain_diff": chain_diff}


# ------------------------------------------------------------------------------------------------------------------------------ the whole analysis
POPS = ("all", "ge20")
SETS = ("all46", "without6")


def analyse_context(rows: pd.DataFrame, masks: str, rung: str, set_name: str, pop: str, B: int) -> dict:
    M, info = build_matrix(rows, masks, rung, drop_flagged=(set_name == "without6"))
    Mp = R.population(M, pop)
    st = R.Stats(Mp, B=B)
    return {"masks": masks, "rung": rung, "set": set_name, "pop": pop, "M": Mp, "st": st, "table": table(Mp, st), "selection": selection(Mp, st), "info": info,
            "n_ip": int((Mp.sensor == "ip").sum()), "n_v3b": int((Mp.sensor == "v3b").sum()), "n_scenes": int(Mp.meta["scene"].nunique()), "n_categories": int(len(set(Mp.cat)))}


def class_tables(ctx: dict, B: int) -> dict:
    """The convex / concave split of round 2b on the primary context: the fixed configurations and the all-items rule procedure's held-out predictions, per class (gt_convexity >= 0.8411), paired with plane|stock."""
    M, sel = ctx["M"], ctx["selection"]
    lo = R.loco(M, cand_mask(M), use_guards=True)
    out = {}
    plane = M.name_idx["plane|stock"]
    for cls in ("convex", "concave"):
        m = (M.meta["convex"] == cls).to_numpy()
        if m.sum() == 0:
            continue
        Mc = M.subset(m)
        stc = R.Stats(Mc, B=B)
        names = [n for n in list(BASELINE_NAMES) + list(CAND_PURE) + list(REF_PURE) + list(ORACLES) if n in Mc.name_idx]
        if sel["insample_guarded"] and sel["insample_guarded"] not in names:
            names.append(sel["insample_guarded"])
        t = []
        for n in names:
            j = Mc.name_idx[n]
            r = R.score_summary(Mc, stc, j)
            r["d_plane"], r["d_plane_lo"], r["d_plane_hi"] = R.delta(stc, j, Mc.name_idx["plane|stock"])
            t.append({"config": n, **r})
        rows = {}
        for s in M.sensors():
            ms = lo["sensor"] == s
            sel_rows = lo["rows"][ms]
            keep = m[sel_rows]
            rows[s] = (lo["ape"][ms][keep], lo["sg"][ms][keep], M.cat[sel_rows][keep])
        ape = {s: v[0] for s, v in rows.items()}
        cats = {s: v[2] for s, v in rows.items()}
        rep = stc.rep_pred(ape, cats)
        rep_plane = stc.rep_score(Mc.name_idx["plane|stock"])
        score = max(float(np.median(v)) for v in ape.values())
        base = R.score_summary(Mc, stc, Mc.name_idx["plane|stock"])["score"]
        d_lo, d_hi = S.interval(rep - rep_plane)
        s_lo, s_hi = S.interval(rep)
        t.append({"config": "rule procedure (LOCO, all items)", "score": score, "score_lo": s_lo, "score_hi": s_hi, "d_plane": score - base, "d_plane_lo": d_lo, "d_plane_hi": d_hi,
                  **{f"signed_{s}": float(np.median(rows[s][1])) for s in rows}})
        out[cls] = {"n_items": int(len(set(zip(Mc.meta["scene"], Mc.meta["gt_id"])))), "n_categories": int(len(set(Mc.cat))), "table": pd.DataFrame(t)}
    return out


def category_table(M: R.Matrix2) -> pd.DataFrame:
    """Per category: items and the worse sensor's median APE of the baselines, the pure arms and f (no interval: one to three items per category)."""
    names = [n for n in ("plane|stock", "blend|w0.75", "stock|stock", "carve|stock") + CAND_PURE + REF_PURE + ("O_ext",) if n in M.name_idx]
    rows = []
    for c in sorted(set(M.cat)):
        m = M.cat == c
        r = {"category": c, "items": int(len({(a, b) for a, b in zip(M.meta["scene"][m], M.meta["gt_id"][m])}))}
        for n in names:
            r[n] = max(float(np.median(M.ape[m & (M.sensor == s), M.name_idx[n]])) for s in M.sensors())
        rows.append(r)
    return pd.DataFrame(rows)


def run(rows: pd.DataFrame, B: int = 10_000) -> dict:
    ctxs, errors = {}, {}
    plan = [("gt", "B"), ("sam", "B"), ("gt", "P"), ("gt", "NP")]
    for masks, rung in plan:
        if not ((rows["masks"] == masks) & (rows["rung"] == rung)).any():
            continue
        for set_name in SETS:
            for pop in POPS:
                key = (masks, rung, set_name, pop)
                try:
                    ctxs[key] = analyse_context(rows, masks, rung, set_name, pop, B)
                except Exception as e:                                                          # noqa: BLE001  a read-out context may fail; the primary one may not
                    if key == PRIMARY:
                        raise
                    errors["/".join(key)] = repr(e)[:300]
    res: dict = {"contexts": ctxs, "B": B, "errors": errors}
    prim = ctxs.get(PRIMARY)
    if prim is None:
        return res
    sel = prim["selection"]
    chosen = sel["insample_guarded"]
    chain = ctxs.get(("sam", "B", "all46", "all"))
    chain_fixed = fixed_vs_plane(chain["M"], chain["st"], chosen) if chain is not None else None
    lo = sel["loco"]
    res["verdict"] = {"context": f"GT masks, rung B, T0, {prim['n_ip']} DEV items per sensor, population all", **verdict(lo["diff"], lo["diff_lo"], lo["diff_hi"], lo["signed"], None if chain_fixed is None else chain_fixed["diff"]),
                      "diff": lo["diff"], "diff_lo": lo["diff_lo"], "diff_hi": lo["diff_hi"], "signed": lo["signed"], "score": lo["score"], "plane_score": lo["plane_score"], "chosen_on_gt": chosen, "chain": chain_fixed,
                      "folds_no_candidate": lo["folds_no_candidate"], "folds": lo["folds"]}
    # the same three conditions on the other populations and sets, as read-outs (they decide nothing)
    res["verdict_readouts"] = {}
    for (masks, rung, set_name, pop), c in ctxs.items():
        if masks != "gt" or rung != "B" or (set_name, pop) == PRIMARY[2:]:
            continue
        lo2 = c["selection"]["loco"]
        res["verdict_readouts"][f"{set_name}/{pop}"] = {**verdict(lo2["diff"], lo2["diff_lo"], lo2["diff_hi"], lo2["signed"], None), "diff": lo2["diff"], "diff_lo": lo2["diff_lo"], "diff_hi": lo2["diff_hi"],
                                                         "score": lo2["score"], "plane_score": lo2["plane_score"], "chosen_insample": c["selection"]["insample_guarded"], "n_ip": c["n_ip"]}
    # the arm chosen on the GT masks at rung B, applied at the other rungs and on the other mask source (fixed configuration)
    res["fixed_arm"] = {}
    for key, c in ctxs.items():
        if key[2:] == PRIMARY[2:]:
            res["fixed_arm"][f"{key[0]}/{key[1]}"] = fixed_vs_plane(c["M"], c["st"], chosen)
    res["class_tables"] = class_tables(prim, B)
    res["category_table"] = category_table(prim["M"])
    return res


# ------------------------------------------------------------------------------------------------------------------------------ markdown
f1, ci = C.f1, C.ci


def table_md(d: pd.DataFrame) -> str:
    L = ["| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |", "|---|---|---|---|---|---|---|---|---|"]
    for r in d.itertuples():
        L.append(f"| {r.config.replace('|', '/')} | {r.kind} | {ci(r.median_ip, r.lo_ip, r.hi_ip)} | {ci(r.median_v3b, r.lo_v3b, r.hi_v3b)} | {ci(r.score, r.score_lo, r.score_hi)} | {f1(r.signed_ip)} / {f1(r.signed_v3b)} | "
                 f"{f1(r.p90_ip)} / {f1(r.p90_v3b)} | {ci(r.d_plane, r.d_plane_lo, r.d_plane_hi)} | {ci(r.d_bl75, r.d_bl75_lo, r.d_bl75_hi)} |")
    return "\n".join(L)


def loco_line(name: str, s: dict) -> str:
    return (f"* {name}: score {ci(s['score'], s['score_lo'], s['score_hi'])}, plane|stock on the same rows {f1(s['plane_score'])}, difference {ci(s['diff'], s['diff_lo'], s['diff_hi'])}; signed median "
            f"{', '.join(f'{k} {f1(v)}' for k, v in s['signed'].items())}; guards on the pooled predictions: G1 {s['g1']}, G2 {s['g2']}; folds without an admissible candidate (the shipped gate was applied): "
            f"{s['folds_no_candidate']} of {s['folds']}.")


def markdown(res: dict) -> str:
    ctxs = res["contexts"]
    L = ["# s3deasy score (docs/S3D_EASY.md 0.5, 0.6, 0.7; scorer `pipeline/eval/s3deasy_score.py`)", "",
         f"Median APE in %, [95 % category-clustered percentile interval, B = {res['B']}, seed 20261206, the same draws for every configuration of a context], the score = the worse sensor's median, signed medians and 90th percentiles in %, "
         "`score minus X` = the paired difference of the scores (negative = better than X). The items of a context are the items that have a finite value of every candidate arm under both sensors. Oracle rows use the truth and select nothing.", ""]
    v = res.get("verdict")
    if v:
        c = v["chain"]
        L += ["## Verdict (0.6)", "", f"**{v['label']}**  (context: {v['context']})", "",
              f"* The arm or blend the rule picks, leave-one-category-out, pooled: score {f1(v['score'])}, plane|stock {f1(v['plane_score'])}, paired difference {ci(v['diff'], v['diff_lo'], v['diff_hi'])}. Condition 1 (the interval excludes 0 on the improving side): **{v['c1']}**.",
              f"* Condition 2 (signed median within +-2 % under both sensors, pooled predictions): {', '.join(f'{k} {f1(x)}' for k, x in v['signed'].items())}: **{v['c2']}**.",
              f"* Condition 3 (chain's masks: the arm chosen on the GT masks, `{v['chosen_on_gt']}`, not worse than plane closing by more than 1.0 point): "
              + ("not evaluated (no candidate passes the guards on the GT masks)" if c is None else f"score {f1(c['score'])} against plane|stock {f1(c['plane_score'])}, difference {ci(c['diff'], c['diff_lo'], c['diff_hi'])}") + f": **{v['c3']}**.",
              f"* Folds of the procedure in which no candidate passed the guards (the shipped gate was applied there): {v['folds_no_candidate']} of {v['folds']}.", ""]
        if v["failed"]:
            L += [f"Failed side conditions: {'; '.join(v['failed'])}.", ""]
        if res.get("verdict_readouts"):
            L += ["Read-outs of the same three quantities on other populations (they decide nothing):", ""]
            for k, x in res["verdict_readouts"].items():
                L.append(f"* {k} (GT masks, rung B): {x['label']}; difference {ci(x['diff'], x['diff_lo'], x['diff_hi'])}; rule's in-sample choice `{x['chosen_insample']}`; n = {x['n_ip']} items per sensor.")
            L.append("")
    if res.get("errors"):
        L += ["## Contexts that could not be analysed (read-outs only; the primary context is never skipped)", ""] + [f"* {k}: {v}" for k, v in res["errors"].items()] + [""]
    for (masks, rung, set_name, pop), c in ctxs.items():
        sel = c["selection"]
        L += [f"## masks {masks}, rung {rung}, {set_name}, population {pop}: {c['n_ip']} items ip, {c['n_v3b']} items v3b, {c['n_scenes']} scenes, {c['n_categories']} categories "
              f"({c['info']['items'] - c['info']['items_kept']} of {c['info']['items']} items without a value of every candidate)", "", table_md(c["table"]), "",
              f"Selection (rule of 0.7): in-sample, guards on: `{sel['insample_guarded']}` ({sel['n_admissible']} of 16 candidates pass G1 / G2 on all rows); in-sample, guards off: `{sel['insample_unguarded']}`; "
              f"lowest score among the candidates `{sel['best_score_candidate']}` {f1(sel['best_score'])}.", "",
              loco_line("rule procedure (LOCO, guards on)", sel["loco"]), loco_line("read-out: the same procedure with the guards off", sel["loco_unguarded"]), ""]
    if res.get("fixed_arm"):
        L += ["## The arm chosen on the GT masks at rung B, fixed, at the other rungs and with the chain's masks (T0, all46, population all)", ""]
        if not any(res["fixed_arm"].values()):
            L += ["No candidate passes the guards G1 / G2 on all GT rows at rung B, so the rule chooses no arm and there is nothing to fix (see the in-sample line of the primary context).", ""]
        else:
            L += ["| context | config | score [95 %] | signed ip / v3b | plane/stock | score minus plane/stock [95 %] |", "|---|---|---|---|---|---|"]
            for k, x in res["fixed_arm"].items():
                if x:
                    L.append(f"| {k} | {x['config']} | {ci(x['score'], x['score_lo'], x['score_hi'])} | {f1(x['signed'].get('ip'))} / {f1(x['signed'].get('v3b'))} | {f1(x['plane_score'])} | {ci(x['diff'], x['diff_lo'], x['diff_hi'])} |")
            L.append("")
    for cls, t in (res.get("class_tables") or {}).items():
        L += [f"## {cls} items (gt_convexity {'>=' if cls == 'convex' else '<'} {CONVEX_CUT}), GT masks, rung B, all46, population all: {t['n_items']} items in {t['n_categories']} categories", "",
              "| config | score [95 %] | signed ip / v3b | score minus plane/stock [95 %] |", "|---|---|---|---|"]
        for r in t["table"].itertuples():
            L.append(f"| {r.config.replace('|', '/')} | {ci(r.score, r.score_lo, r.score_hi)} | {f1(getattr(r, 'signed_ip', float('nan')))} / {f1(getattr(r, 'signed_v3b', float('nan')))} | {ci(r.d_plane, r.d_plane_lo, r.d_plane_hi)} |")
        L.append("")
    if res.get("category_table") is not None:
        ct = res["category_table"]
        L += ["## Per category (GT masks, rung B, T0, all46): worse sensor's median APE in %, items per category in the second column", "", "| " + " | ".join(ct.columns) + " |", "|" + "---|" * len(ct.columns)]
        for r in ct.itertuples(index=False):
            L.append("| " + " | ".join(str(x) if isinstance(x, (str, int, np.integer)) else f1(float(x)) for x in r) + " |")
        L.append("")
    return "\n".join(L) + "\n"


def flat(res: dict) -> pd.DataFrame:
    out = []
    for (masks, rung, set_name, pop), c in res["contexts"].items():
        t = c["table"].copy()
        t.insert(0, "pop", pop), t.insert(0, "set", set_name), t.insert(0, "rung", rung), t.insert(0, "masks", masks)
        t["n_ip"], t["n_v3b"], t["n_scenes"], t["n_categories"] = c["n_ip"], c["n_v3b"], c["n_scenes"], c["n_categories"]
        out.append(t)
    return pd.concat(out, ignore_index=True)


def summary_json(res: dict) -> dict:
    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(x) for x in o]
        if isinstance(o, (np.floating, float)):
            return None if not math.isfinite(float(o)) else float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        return o
    sel = {f"{m}/{r}/{s}/{p}": {k: v for k, v in c["selection"].items()} for (m, r, s, p), c in res["contexts"].items()}
    return clean({"B": res["B"], "errors": res.get("errors"), "verdict": res.get("verdict"), "verdict_readouts": res.get("verdict_readouts"), "fixed_arm": res.get("fixed_arm"), "selection": sel,
                  "n": {f"{m}/{r}/{s}/{p}": {"n_ip": c["n_ip"], "n_v3b": c["n_v3b"], "scenes": c["n_scenes"], "categories": c["n_categories"], "items": c["info"]} for (m, r, s, p), c in res["contexts"].items()}})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    rows = pd.read_csv(a.rows, low_memory=False)
    res = run(rows, a.B)
    a.out.mkdir(parents=True, exist_ok=True)
    flat(res).to_csv(a.out / "tables.csv", index=False, float_format="%.10g")
    (a.out / "report.md").write_text(markdown(res))
    (a.out / "summary.json").write_text(json.dumps(summary_json(res), indent=1))
    v = res.get("verdict")
    print("VERDICT:", v["label"] if v else "n/a (no primary context)", "|", json.dumps({k: v[k] for k in ("diff", "diff_lo", "diff_hi", "signed", "chosen_on_gt")}, default=float) if v else "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
