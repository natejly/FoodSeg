"""The leave-one-family-out study of docs/SIZE_POLICY.md sections 0.6 to 0.8: fit, scores, bootstrap intervals, selection, success condition, guards, failure, HOLD scoring.  numpy / pandas only.

Rows = a DataFrame of the collected items joined with the metadata (eval.szp_collect + eval.szp_meta) with at least
    set (A B C D), capture (T0 T2 R2 R3), sensor (ip v3b), scene, family, hold (1 = HOLD family of set A), scored, true_vol_ml,
    geom_vol_ml (the stock volume Vs), dual_v_carve (the forced-carve volume Vc), dual_v_plane (Vp), height_med_mm.
Roles (0.3 / 0.4): FIT = set B and the items of set A outside the HOLD families; HOLD = the HOLD items of set A; CHECK = sets C and D.  Only scored items (one GT owner, true volume above 1 mL) with a
finite stock volume enter any table.  Policies and their per-set fit: eval.size_policy.

    lofo_outputs(fit, policies)        out-of-fold policy outputs of every FIT row; fold = one FIT family, the rows of the left-out family and of every scene that holds one of its items are not fitted on
    scores(fit, outputs)               selection score per policy = the larger of its median APE on the T2 / iphone_v2 rows and on the T2 / lidar_v3b rows
    select(scores)                     the fewest-parameters policy among those within 0.5 points of the best (ties: the earlier in the list)
    run_selection(...)                 the whole procedure of 0.8: success condition against P2 (family-clustered interval of the score difference), the four guards, the next candidate on a failure
    hold_scoring(...)                  the one scoring of the HOLD items after the selection
Intervals: 95 % percentile bootstrap, B = 10 000, clusters resampled with replacement with all their rows, the same cluster draws for every policy and both sensor tables of a replicate (paired).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from eval import size_policy as SP

B_DEFAULT = 10000
SEED_FAMILY, SEED_SCENE = 20261204, 20261205
TOL_SELECT = 0.5                      # points
GUARD_BIG_PP, GUARD_VAL_PP, GUARD_REAL_PP, GUARD_SIGNED_PCT = 1.0, 1.0, 2.0, 5.0
BIG_ML = 80.0
SCORE_TABLES = (("T2", "ip"), ("T2", "v3b"))
SUCCESS_ELIGIBLE = ("P1", "P3", "P4", "P5", "P6")


# ------------------------------------------------------------------ rows
def usable(df: pd.DataFrame) -> pd.DataFrame:
    """The scored items (exactly one GT owner when `n_gt` is present) with a finite stock volume and a true volume above 1 mL (the population of every table); the index is reset."""
    ok = (df["scored"].astype(bool) & np.isfinite(df["geom_vol_ml"].astype(float)) & np.isfinite(df["true_vol_ml"].astype(float)) & (df["true_vol_ml"].astype(float) > 1.0))
    if "n_gt" in df:                                                          # exactly one GT owner (the published scorer's scored items; PAR's `eligible` filter)
        ok = ok & (pd.to_numeric(df["n_gt"], errors="coerce") == 1)
    return df[ok].reset_index(drop=True)


def role_of(df: pd.DataFrame) -> pd.Series:
    s, h = df["set"].astype(str), df["hold"].astype(int)
    return pd.Series(np.where((s == "B") | ((s == "A") & (h == 0)), "FIT", np.where((s == "A") & (h == 1), "HOLD", "CHECK")), index=df.index)


def inputs(df: pd.DataFrame):
    """(vs, vc, vp, hmed, vt) arrays of the rows."""
    return (df["geom_vol_ml"].to_numpy(float), df["dual_v_carve"].to_numpy(float), df["dual_v_plane"].to_numpy(float),
            df["height_med_mm"].to_numpy(float) if "height_med_mm" in df else None, df["true_vol_ml"].to_numpy(float))


def table_mask(df: pd.DataFrame, capture: str, sensor: str) -> np.ndarray:
    return ((df["capture"].astype(str) == capture) & (df["sensor"].astype(str) == sensor)).to_numpy()


# ------------------------------------------------------------------ fit and out-of-fold outputs
def fit_params(fit: pd.DataFrame, policies=SP.POLICIES) -> dict:
    """{policy: params} fitted on all the given rows (the policy that would be deployed, 0.6)."""
    vs, vc, vp, h, vt = inputs(fit)
    return {p: SP.fit(p, vs, vc, vp, h, vt) for p in policies}


def outputs(df: pd.DataFrame, params: dict) -> dict:
    vs, vc, vp, h, _ = inputs(df)
    return {p: SP.apply(p, q, vs, vc, vp, h) for p, q in params.items()}


def lofo_outputs(fit: pd.DataFrame, policies=SP.POLICIES, record: list | None = None) -> dict:
    """{policy: out-of-fold output (mL) per FIT row}.  Fold = one family; training rows = every FIT row of another family from a scene that holds no item of the left-out family (0.6).
    `record` (a list) receives (family, n_train, n_test) per fold."""
    fit = fit.reset_index(drop=True)
    out = {p: np.full(len(fit), np.nan) for p in policies}
    fam = fit["family"].astype(str).to_numpy()
    scene = fit["scene"].astype(str).to_numpy()
    for f in sorted(set(fam)):
        te = fam == f
        train = ~te & ~np.isin(scene, np.unique(scene[te]))
        if not train.any():
            raise ValueError(f"family {f}: no training row left after the leakage rule")
        params = fit_params(fit[train], policies)
        o = outputs(fit[te], params)
        for p in policies:
            out[p][te] = o[p]
        if record is not None:
            record.append((f, int(train.sum()), int(te.sum())))
    return out


# ------------------------------------------------------------------ medians, scores, selection
def median_ape(out, vt) -> float:
    return float(np.median(SP.ape(out, vt)))


def scores(fit: pd.DataFrame, outs: dict, tables=SCORE_TABLES) -> dict:
    """{policy: selection score}: the larger of the median APEs of the out-of-fold outputs on the given (capture, sensor) tables of the FIT rows (default T2 / ip and T2 / v3b)."""
    vt = fit["true_vol_ml"].to_numpy(float)
    res = {}
    for p, o in outs.items():
        meds = []
        for cap, sen in tables:
            m = table_mask(fit, cap, sen)
            if not m.any():
                raise ValueError(f"no FIT row in table {cap} / {sen}")
            meds.append(median_ape(o[m], vt[m]))
        res[p] = max(meds)
    return res


def table_medians(fit: pd.DataFrame, outs: dict, tables=SCORE_TABLES) -> dict:
    vt = fit["true_vol_ml"].to_numpy(float)
    return {p: {f"{c}/{s}": median_ape(o[table_mask(fit, c, s)], vt[table_mask(fit, c, s)]) for c, s in tables} for p, o in outs.items()}


def select(sc: dict, tol: float = TOL_SELECT, order=SP.POLICIES) -> str:
    """Among the policies whose score is within `tol` points of the best, the one with the fewest parameters; ties go to the earlier in `order`."""
    cand = [p for p in order if p in sc]
    best = min(sc[p] for p in cand)
    near = [p for p in cand if sc[p] <= best + tol]
    return min(near, key=lambda p: (SP.N_PARAMS[p], order.index(p)))


# ------------------------------------------------------------------ cluster bootstrap (paired)
class Draws:
    """Cluster draws shared by every statistic of one interval kind: `labels` = the sorted distinct cluster labels over ALL rows that take part, picks[b] = indices of the clusters of replicate b."""

    def __init__(self, labels, B: int = B_DEFAULT, seed: int = 0):
        self.labels = np.array(sorted(set(map(str, labels))))
        self.n = len(self.labels)
        self.B = B
        self.picks = np.random.default_rng(seed).integers(0, self.n, (B, self.n))

    def index(self, row_labels) -> np.ndarray:
        pos = {l: i for i, l in enumerate(self.labels)}
        return np.array([pos[str(l)] for l in row_labels], int)

    def medians(self, values, row_index) -> np.ndarray:
        """Median of `values` in every replicate (rows weighted by how often their cluster is drawn); NaN when no row is drawn."""
        values = np.asarray(values, float)
        out = np.empty(self.B)
        for b in range(self.B):
            w = np.bincount(self.picks[b], minlength=self.n)[row_index]
            v = np.repeat(values, w)
            out[b] = np.median(v) if len(v) else np.nan
        return out


def interval(dist) -> tuple[float, float]:
    d = np.asarray(dist, float)
    d = d[np.isfinite(d)]
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired_median_diff(err_a, err_b, row_index, draws: Draws) -> dict:
    """Median APE of a minus median APE of b on the same rows: point value and the percentile interval over the shared cluster draws."""
    err_a, err_b = np.asarray(err_a, float), np.asarray(err_b, float)
    d = draws.medians(err_a, row_index) - draws.medians(err_b, row_index)
    lo, hi = interval(d)
    return {"diff": float(np.median(err_a) - np.median(err_b)), "lo": lo, "hi": hi}


def paired_score_diff(fit: pd.DataFrame, outs: dict, a: str, b: str, draws: Draws, cluster: str, tables=SCORE_TABLES) -> dict:
    """Selection score of a minus selection score of b (each the larger of the medians of its tables), with the interval over the shared cluster draws (the same draw serves both tables)."""
    vt = fit["true_vol_ml"].to_numpy(float)
    idx_all = draws.index(fit[cluster].astype(str))
    da, db, pa, pb = [], [], [], []
    for cap, sen in tables:
        m = table_mask(fit, cap, sen)
        ea, eb = SP.ape(outs[a][m], vt[m]), SP.ape(outs[b][m], vt[m])
        da.append(draws.medians(ea, idx_all[m]))
        db.append(draws.medians(eb, idx_all[m]))
        pa.append(float(np.median(ea)))
        pb.append(float(np.median(eb)))
    d = np.maximum.reduce(da) - np.maximum.reduce(db)
    lo, hi = interval(d)
    return {"diff": max(pa) - max(pb), "lo": lo, "hi": hi}


# ------------------------------------------------------------------ guards
def guard_big(fit: pd.DataFrame, outs: dict, policy: str, tables=SCORE_TABLES, big: float = BIG_ML, limit: float = GUARD_BIG_PP) -> dict:
    """Guard 1: items with a true volume of `big` mL and above, out-of-fold, T2 rows: median APE of the policy not worse than P0's by more than `limit` points under either sensor model."""
    vt = fit["true_vol_ml"].to_numpy(float)
    rows = {}
    ok = True
    for cap, sen in tables:
        m = table_mask(fit, cap, sen) & (vt >= big)
        if not m.any():
            rows[f"{cap}/{sen}"] = {"n": 0, "diff": float("nan"), "ok": False, "note": "no item at or above the limit"}
            ok = False
            continue
        d = median_ape(outs[policy][m], vt[m]) - median_ape(outs["P0"][m], vt[m])
        rows[f"{cap}/{sen}"] = {"n": int(m.sum()), "diff": d, "ok": bool(d <= limit)}
        ok = ok and d <= limit
    return {"ok": ok, "tables": rows}


def guard_validation(val: pd.DataFrame, params: dict, policy: str, limit: float = GUARD_VAL_PP) -> dict:
    """Guard 2: the validation plates (T2), the policy fitted on all FIT rows: median APE not worse than P0's by more than `limit` points."""
    o = outputs(val, {"P0": params["P0"], policy: params[policy]})
    vt = val["true_vol_ml"].to_numpy(float)
    d = median_ape(o[policy], vt) - median_ape(o["P0"], vt)
    return {"ok": bool(d <= limit), "diff": d, "n": int(len(val))}


def guard_real(cells: pd.DataFrame, params: dict, policy: str, limit: float = GUARD_REAL_PP) -> dict:
    """Guard 3: the real cells (columns vs, vc, vp, hmed, truth_ml): the absolute percentage error of the policy not worse than P0's by more than `limit` points on ANY cell."""
    o = {p: SP.apply(p, params[p], cells["vs"], cells["vc"], cells["vp"], cells["hmed"]) for p in ("P0", policy)}
    t = cells["truth_ml"].to_numpy(float)
    e = {p: SP.ape(o[p], t) for p in o}
    diff = e[policy] - e["P0"]
    return {"ok": bool((diff <= limit).all()), "per_cell_diff": [float(x) for x in diff], "max_diff": float(diff.max())}


def guard_signed(fit: pd.DataFrame, outs: dict, policy: str, tables=SCORE_TABLES, limit: float = GUARD_SIGNED_PCT) -> dict:
    """Guard 4: the signed median of the policy on the out-of-fold T2 FIT rows within +-`limit` % under either sensor model."""
    vt = fit["true_vol_ml"].to_numpy(float)
    rows, ok = {}, True
    for cap, sen in tables:
        m = table_mask(fit, cap, sen)
        s = float(np.median(SP.signed(outs[policy][m], vt[m])))
        rows[f"{cap}/{sen}"] = s
        ok = ok and abs(s) <= limit
    return {"ok": bool(ok), "signed_median": rows}


# ------------------------------------------------------------------ the procedure of 0.8
def run_selection(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, real: pd.DataFrame | None, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """Score every policy, select, test the success condition against P2 (family-clustered interval of the score difference, upper end below 0), apply the four guards, move on to the next
    candidate when the selected one fails (the selection rule is applied again to the remaining policies).  Returns the full record: scores, per-table medians, every examined candidate with its
    success condition and guards, and `result` = the policy FROZEN-2 would use or None (the stock gate stays).  `outs` = lofo_outputs(fit); `val` = the validation rows (CHECK, T2 / ip);
    `real` = the four real cells or None (then guard 3 is not evaluable and no candidate can pass it)."""
    sc = scores(fit, outs)
    rec = {"scores": sc, "table_medians": table_medians(fit, outs), "examined": [], "result": None, "reason": None}
    fam_draws = Draws(fit["family"].astype(str), B, seeds[0])
    params = fit_params(fit)
    remaining = list(SP.POLICIES)
    while True:
        s = select({p: sc[p] for p in remaining})
        if s in ("P0", "P2"):
            rec["reason"] = f"the selection returned {s} (within {TOL_SELECT} points of the best with the fewest parameters): the stock gate stays"
            break
        diff = paired_score_diff(fit, outs, s, "P2", fam_draws, "family")
        cand = {"policy": s, "score": sc[s], "vs_P2": diff, "beats_P2": bool(diff["hi"] < 0)}
        cand["guards"] = {"big": guard_big(fit, outs, s), "validation": guard_validation(val, params, s),
                          "real": guard_real(real, params, s) if real is not None else {"ok": False, "note": "real cells not given"}, "signed": guard_signed(fit, outs, s)}
        cand["guards_ok"] = all(g["ok"] for g in cand["guards"].values())
        rec["examined"].append(cand)
        if cand["beats_P2"] and cand["guards_ok"]:
            rec["result"] = s
            break
        remaining.remove(s)
        if not any(p in SUCCESS_ELIGIBLE for p in remaining):
            rec["reason"] = "no candidate met the success condition and every guard: the stock gate stays"
            break
    rec["deployed_params"] = params
    return rec


def best_eligible(sc: dict) -> str:
    """The best-scoring policy among P1, P3-P6 (the one HOLD-scored, labelled 'not selected', when the procedure fails)."""
    return min((p for p in SUCCESS_ELIGIBLE if p in sc), key=lambda p: (sc[p], SP.POLICIES.index(p)))


def hold_scoring(fit: pd.DataFrame, hold: pd.DataFrame, policy: str, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """The one scoring of the HOLD items (0.8): the policy, P0 and P2 fitted on all FIT rows, applied to the HOLD items of every (capture, sensor) table; median APE, signed median, and the paired
    differences of the policy against P0 and against P2 with family- and scene-clustered intervals."""
    params = fit_params(fit, ("P0", "P2", policy))
    o = outputs(hold, params)
    vt = hold["true_vol_ml"].to_numpy(float)
    res = {"policy": policy, "params": params[policy], "tables": {}}
    for cluster, seed in (("family", seeds[0]), ("scene", seeds[1])):
        draws = Draws(hold[cluster].astype(str), B, seed)
        idx = draws.index(hold[cluster].astype(str))
        for (cap, sen), g in hold.groupby(["capture", "sensor"]):
            m = table_mask(hold, cap, sen)
            t = res["tables"].setdefault(f"{cap}/{sen}", {"n": int(m.sum())})
            err = {p: SP.ape(o[p][m], vt[m]) for p in o}
            t["median_ape"] = {p: float(np.median(e)) for p, e in err.items()}
            t["signed_median"] = {p: float(np.median(SP.signed(o[p][m], vt[m]))) for p in o}
            for ref in ("P0", "P2"):
                t[f"{cluster}_vs_{ref}"] = paired_median_diff(err[policy], err[ref], idx[m], draws)
    return res
