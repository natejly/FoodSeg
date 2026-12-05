"""The leave-one-family-out study of docs/SIZE_POLICY.md sections 0.6 to 0.8 with amendments A1 to A4: fit, scores, bootstrap intervals, selection, success condition, guards, failure, HOLD scoring.  numpy / pandas only.

Rows = a DataFrame of the collected items joined with the metadata (eval.szp_collect + eval.szp_meta) with at least
    set (A B C D), capture (T0 T2 R2 R3), sensor (ip v3b), scene, family (the family UNIT), hold (1 = item of a HOLD family, in ANY set, A4 (3)), scored, n_gt, true_vol_ml,
    geom_vol_ml (the stock volume Vs), dual_v_carve (the forced-carve volume Vc), dual_v_plane (Vp), height_med_mm.
Roles (0.3 / 0.4, A4 (3)): HOLD = the items of the HOLD families (any set); FIT = set B and set A outside HOLD; CHECK = sets C and D outside HOLD.  Only scored items (one GT owner, true volume above
1 mL) with a finite stock volume enter any table.  Policies and their per-set fit: eval.size_policy.

    scene_family_map(rows)             {family: scenes that hold any item of it}, from ALL collected rows before any usability filter (A4 (4))
    lofo_outputs(fit, scene_map, ...)  out-of-fold policy outputs of every FIT row; fold = one FIT family, the rows of the left-out family and of every scene in the map for it are not fitted on
    scores(fit, outputs)               selection score per policy = the larger of its median APE on the T2 / iphone_v2 rows and on the T2 / lidar_v3b rows
    select(scores)                     the fewest-parameters policy among those within 0.5 points of the best (inclusive, tolerance 1e-9; ties: the earlier in the list)
    selection_context(...)             everything the decision needs, computed once: scores, band-balanced errors (A2 (2), A4 (2)), the guards of EVERY policy (A2 (3)), the paired differences
                                       with family- and scene-clustered intervals
    decide(context)                    the procedure of A4 (1): selection, P0 ends it, guards (a failing policy is removed and the selection re-applied), the first policy that passes
                                       every guard is the candidate, P2 as candidate ends it, otherwise (a) and (b) of A2 / A4 (2) are evaluated ONCE on the candidate
    hold_scoring(...)                  the one scoring of the HOLD items after the decision: P0, P2 and the candidate only (A4 (3))
Intervals: 95 % percentile bootstrap, B = 10 000, clusters resampled with replacement with all their rows, the same cluster draws for every policy and both sensor tables of a replicate (paired).
Comparisons at a limit (a score within 0.5 points of the best, a guard limit) are inclusive with a tolerance of 1e-9 (A4 (7)); the interval conditions "upper end below 0" are strict.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from eval import size_policy as SP

B_DEFAULT = 10000
SEED_FAMILY, SEED_SCENE = 20261204, 20261205
TOL_SELECT = 0.5                      # points
TOL = SP.TIE_PP                       # 1e-9, A4 (7): every comparison at a limit is inclusive with this tolerance
GUARD_BIG_PP, GUARD_VAL_PP, GUARD_REAL_PP, GUARD_SIGNED_PCT = 1.0, 1.0, 2.0, 5.0
BIG_ML = 80.0
BB_DROP_MAX_PCT = 10                  # A4 (2): more than 10 % of the replicates dropped = the first branch of (b) is not evaluable
SCORE_TABLES = (("T2", "ip"), ("T2", "v3b"))
SUCCESS_ELIGIBLE = ("P1", "P3", "P4", "P5", "P6")                         # the size rules: a candidate outside this list (P0, P2) ends the procedure
GUARDS = ("big", "validation", "real", "signed")
BAND_EDGES = (10.0, 20.0, 40.0, 80.0)                                     # A1 (2): closed on the left, open on the right, by TRUE volume
BAND_LABELS = ("<10", "10-20", "20-40", "40-80", ">=80")
N_BANDS = len(BAND_LABELS)


# ------------------------------------------------------------------ rows
def usable(df: pd.DataFrame) -> pd.DataFrame:
    """The scored items (exactly one GT owner: `n_gt` = 1) with a finite stock volume and a true volume above 1 mL (the population of every table); the index is reset.  `n_gt` must be present."""
    if "n_gt" not in df:
        raise KeyError("the rows have no n_gt column: exactly one GT owner is part of the population (0.2, A1 (1)); the collector always writes it")
    ok = (df["scored"].astype(bool) & np.isfinite(df["geom_vol_ml"].astype(float)) & np.isfinite(df["true_vol_ml"].astype(float)) & (df["true_vol_ml"].astype(float) > 1.0)
          & (pd.to_numeric(df["n_gt"], errors="coerce") == 1))
    return df[ok].reset_index(drop=True)


def role_of(df: pd.DataFrame) -> pd.Series:
    """HOLD for the items of a HOLD family in ANY set (A4 (3)); otherwise FIT for the sets A and B and CHECK for the others."""
    s, h = df["set"].astype(str), df["hold"].astype(int)
    return pd.Series(np.where(h == 1, "HOLD", np.where(s.isin(["A", "B"]), "FIT", "CHECK")), index=df.index)


def scene_family_map(df: pd.DataFrame) -> dict:
    """{family unit: set of scenes that hold any item of it}, over EVERY row given: call it on all collected rows, before any usability filter (A4 (4)).  Rows without a family (an unscored row
    that has no metadata) give nothing."""
    fam = df["family"]
    ok = fam.notna() & (fam.astype(str).str.len() > 0) & (fam.astype(str) != "nan")
    d = df[ok]
    return {str(f): set(map(str, g["scene"])) for f, g in d.groupby(d["family"].astype(str))}


def inputs(df: pd.DataFrame):
    """(vs, vc, vp, hmed, vt) arrays of the rows."""
    return (df["geom_vol_ml"].to_numpy(float), df["dual_v_carve"].to_numpy(float), df["dual_v_plane"].to_numpy(float),
            df["height_med_mm"].to_numpy(float) if "height_med_mm" in df else None, df["true_vol_ml"].to_numpy(float))


def table_mask(df: pd.DataFrame, capture: str, sensor: str) -> np.ndarray:
    return ((df["capture"].astype(str) == capture) & (df["sensor"].astype(str) == sensor)).to_numpy()


def band_index(v) -> np.ndarray:
    """Size band of a volume in mL: [0, 10) -> 0, [10, 20) -> 1, [20, 40) -> 2, [40, 80) -> 3, [80, inf) -> 4 (closed on the left, A1 (2))."""
    return np.searchsorted(np.asarray(BAND_EDGES, float), np.asarray(v, float), side="right")


# ------------------------------------------------------------------ fit and out-of-fold outputs
def fit_params(fit: pd.DataFrame, policies=SP.POLICIES) -> dict:
    """{policy: params} fitted on all the given rows (the policy that would be deployed, 0.6)."""
    vs, vc, vp, h, vt = inputs(fit)
    return {p: SP.fit(p, vs, vc, vp, h, vt) for p in policies}


def outputs(df: pd.DataFrame, params: dict) -> dict:
    vs, vc, vp, h, _ = inputs(df)
    return {p: SP.apply(p, q, vs, vc, vp, h) for p, q in params.items()}


def lofo_outputs(fit: pd.DataFrame, scene_map: dict, policies=SP.POLICIES, record: list | None = None) -> dict:
    """{policy: out-of-fold output (mL) per FIT row}.  Fold = one family; the training rows are the FIT rows of the other families from scenes that hold NO item of the left-out family, where the
    scenes of a family are those of `scene_map` = `scene_family_map` of ALL collected rows, decided before any usability filter (0.6, A4 (4)).  `record` (a list) receives (family, n_train, n_test)
    per fold.  A fold family that is not in the map is an error (a map built from the wrong rows would silently weaken the leakage rule)."""
    fit = fit.reset_index(drop=True)
    out = {p: np.full(len(fit), np.nan) for p in policies}
    fam = fit["family"].astype(str).to_numpy()
    scene = fit["scene"].astype(str).to_numpy()
    for f in sorted(set(fam)):
        if f not in scene_map:
            raise ValueError(f"family {f} is not in the scene map: the map must be built from all collected rows (A4 (4))")
        te = fam == f
        gone = sorted(set(scene_map[f]) | set(scene[te]))
        train = ~te & ~np.isin(scene, gone)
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
    """Among the policies whose score is within `tol` points of the best (inclusive, with the 1e-9 tolerance of A4 (7)), the one with the fewest parameters; ties go to the earlier in `order`."""
    cand = [p for p in order if p in sc]
    best = min(sc[p] for p in cand)
    near = [p for p in cand if sc[p] <= best + tol + TOL]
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
        row_index = np.asarray(row_index, int)
        out = np.empty(self.B)
        for b in range(self.B):
            w = np.bincount(self.picks[b], minlength=self.n)[row_index]
            v = np.repeat(values, w)
            out[b] = np.median(v) if len(v) else np.nan
        return out


def interval(dist) -> tuple[float, float]:
    """The 2.5 and 97.5 percentiles of the finite replicates ((nan, nan) when there is none)."""
    d = np.asarray(dist, float)
    d = d[np.isfinite(d)]
    if not len(d):
        return float("nan"), float("nan")
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired_median_diff(err_a, err_b, row_index, draws: Draws) -> dict:
    """Median APE of a minus median APE of b on the same rows: point value and the percentile interval over the shared cluster draws."""
    err_a, err_b = np.asarray(err_a, float), np.asarray(err_b, float)
    d = draws.medians(err_a, row_index) - draws.medians(err_b, row_index)
    lo, hi = interval(d)
    return {"diff": float(np.median(err_a) - np.median(err_b)), "lo": lo, "hi": hi}


def median_ci(err, row_index, draws: Draws) -> dict:
    """The median APE of `err` and its percentile interval over the cluster draws."""
    err = np.asarray(err, float)
    lo, hi = interval(draws.medians(err, row_index))
    return {"median": float(np.median(err)), "lo": lo, "hi": hi}


class TableBoot:
    """Replicate medians of the APE of every policy on the (capture, sensor) tables of one row set for ONE kind of cluster.  The same draws serve every policy and both tables of a replicate, so
    the selection score of a policy in a replicate = the larger of its two table medians in that replicate, and every difference of scores is paired."""

    def __init__(self, fit: pd.DataFrame, outs: dict, draws: Draws, cluster: str, tables=SCORE_TABLES, policies=None):
        self.tables, self.draws = tuple(tables), draws
        vt = fit["true_vol_ml"].to_numpy(float)
        idx = draws.index(fit[cluster].astype(str))
        self.pt, self.rep = {}, {}
        for p in (policies or list(outs)):
            for cap, sen in self.tables:
                m = table_mask(fit, cap, sen)
                e = SP.ape(outs[p][m], vt[m])
                self.pt[(p, cap, sen)] = float(np.median(e))
                self.rep[(p, cap, sen)] = draws.medians(e, idx[m])

    def score(self, p: str) -> float:
        return max(self.pt[(p, c, s)] for c, s in self.tables)

    def score_rep(self, p: str) -> np.ndarray:
        return np.maximum.reduce([self.rep[(p, c, s)] for c, s in self.tables])

    def score_ci(self, p: str) -> dict:
        lo, hi = interval(self.score_rep(p))
        return {"score": self.score(p), "lo": lo, "hi": hi}

    def table_ci(self, p: str, cap: str, sen: str) -> dict:
        lo, hi = interval(self.rep[(p, cap, sen)])
        return {"median": self.pt[(p, cap, sen)], "lo": lo, "hi": hi}

    def score_diff(self, a: str, b: str) -> dict:
        lo, hi = interval(self.score_rep(a) - self.score_rep(b))
        return {"diff": self.score(a) - self.score(b), "lo": lo, "hi": hi}


def paired_score_diff(fit: pd.DataFrame, outs: dict, a: str, b: str, draws: Draws, cluster: str, tables=SCORE_TABLES) -> dict:
    """Selection score of a minus selection score of b (each the larger of the medians of its tables), with the interval over the shared cluster draws (the same draw serves both tables)."""
    return TableBoot(fit, outs, draws, cluster, tables, policies=[a, b]).score_diff(a, b)


# ------------------------------------------------------------------ band-balanced error (A2 (2), A4 (2))
def band_balanced_point(err, vt) -> tuple[float, np.ndarray, np.ndarray]:
    """(band-balanced error, median APE of every band (NaN where the band holds no row), number of rows per band): the unweighted mean of the five band medians; NaN (not evaluable) when a band
    holds no row."""
    err, vt = np.asarray(err, float), np.asarray(vt, float)
    band = band_index(vt)
    meds = np.array([np.median(err[band == k]) if (band == k).any() else np.nan for k in range(N_BANDS)])
    return float(meds.mean()), meds, np.bincount(band, minlength=N_BANDS)


def band_medians_draws(err, vt, row_index, draws: Draws) -> np.ndarray:
    """(N_BANDS, B) array: the median APE of every band in every replicate (NaN where the band holds no row, or no drawn row in that replicate)."""
    err, vt, row_index = np.asarray(err, float), np.asarray(vt, float), np.asarray(row_index, int)
    band = band_index(vt)
    return np.vstack([draws.medians(err[band == k], row_index[band == k]) if (band == k).any() else np.full(draws.B, np.nan) for k in range(N_BANDS)])


def band_balanced_table(fit: pd.DataFrame, outs: dict, draws: Draws, cluster: str = "family", tables=SCORE_TABLES, policies=None) -> dict:
    """The band-balanced error of every policy on the out-of-fold rows of the given tables (default the T2 tables of both sensor models), with the percentile interval over the cluster draws.

    A4 (2): the error of a replicate = the mean over the FIVE band medians; a replicate in which a band has no drawn row (in either table; the rows are the same for every policy) is dropped from
    EVERY interval (per table, larger of the two, differences: one set of kept replicates), and `replicates` reports the number dropped; more than 10 % dropped = the first branch of (b) is not evaluable (`evaluable` False).  The error of a policy for (b) is, in
    every replicate, the larger of its two tables' errors ("worse"), and a difference of two policies is taken replicate by replicate.
    Result: {"tables": {policy: {"cap/sen": {bb, lo, hi, bands: [median APE per band], n: [rows per band]}}}, "worse": {policy: {bb, lo, hi}},
             "diff": {policy: {ref: {"cap/sen": {diff, lo, hi}, "worse": {diff, lo, hi}}}} for the references P0 and P2, "replicates": {B, dropped, valid, evaluable}}."""
    policies = list(policies or outs)
    vt = fit["true_vol_ml"].to_numpy(float)
    idx = draws.index(fit[cluster].astype(str))
    pt, per = {}, {}
    for p in policies:
        for cap, sen in tables:
            m = table_mask(fit, cap, sen)
            e = SP.ape(outs[p][m], vt[m])
            pt[(p, cap, sen)] = band_balanced_point(e, vt[m])
            per[(p, cap, sen)] = band_medians_draws(e, vt[m], idx[m], draws)
    valid = np.ones(draws.B, bool)
    for a in per.values():
        valid &= np.isfinite(a).all(axis=0)
    dropped = int((~valid).sum())
    rep = {k: np.where(valid, a.mean(axis=0), np.nan) for k, a in per.items()}             # NaN in a dropped replicate (a band without a drawn row in EITHER table): every interval ignores it
    worse = {p: np.maximum.reduce([rep[(p, c, s)] for c, s in tables]) for p in policies}
    res = {"tables": {}, "worse": {}, "diff": {}, "replicates": {"B": int(draws.B), "dropped": dropped, "valid": int(draws.B - dropped), "evaluable": bool(100 * dropped <= BB_DROP_MAX_PCT * draws.B)}}
    for p in policies:
        res["tables"][p] = {}
        for cap, sen in tables:
            v, meds, n = pt[(p, cap, sen)]
            lo, hi = interval(rep[(p, cap, sen)])
            res["tables"][p][f"{cap}/{sen}"] = {"bb": v, "lo": lo, "hi": hi, "bands": [float(x) for x in meds], "n": [int(x) for x in n]}
        lo, hi = interval(worse[p])
        res["worse"][p] = {"bb": float(np.max([pt[(p, c, s)][0] for c, s in tables])), "lo": lo, "hi": hi}
    for p in policies:
        res["diff"][p] = {}
        for ref in ("P0", "P2"):
            if ref not in policies:
                continue
            d = {}
            for cap, sen in tables:
                lo, hi = interval(rep[(p, cap, sen)] - rep[(ref, cap, sen)])
                d[f"{cap}/{sen}"] = {"diff": pt[(p, cap, sen)][0] - pt[(ref, cap, sen)][0], "lo": lo, "hi": hi}
            lo, hi = interval(worse[p] - worse[ref])
            d["worse"] = {"diff": res["worse"][p]["bb"] - res["worse"][ref]["bb"], "lo": lo, "hi": hi}
            res["diff"][p][ref] = d
    return res


# ------------------------------------------------------------------ guards (evaluated for EVERY policy, A2 (3); limits inclusive with the 1e-9 tolerance, A4 (7))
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
        rows[f"{cap}/{sen}"] = {"n": int(m.sum()), "diff": d, "ok": bool(d <= limit + TOL)}
        ok = ok and d <= limit + TOL
    return {"ok": ok, "tables": rows}


def guard_validation(val: pd.DataFrame, params: dict, policy: str, limit: float = GUARD_VAL_PP) -> dict:
    """Guard 2: the validation plates (T2), the policy fitted on all FIT rows: median APE not worse than P0's by more than `limit` points."""
    o = outputs(val, {"P0": params["P0"], policy: params[policy]})
    vt = val["true_vol_ml"].to_numpy(float)
    d = median_ape(o[policy], vt) - median_ape(o["P0"], vt)
    return {"ok": bool(d <= limit + TOL), "diff": d, "n": int(len(val))}


def guard_real(cells: pd.DataFrame, params: dict, policy: str, limit: float = GUARD_REAL_PP) -> dict:
    """Guard 3: the real cells (columns vs, vc, vp, hmed, truth_ml): the absolute percentage error of the policy not worse than P0's by more than `limit` points on ANY cell."""
    o = {p: SP.apply(p, params[p], cells["vs"], cells["vc"], cells["vp"], cells["hmed"]) for p in ("P0", policy)}
    t = cells["truth_ml"].to_numpy(float)
    e = {p: SP.ape(o[p], t) for p in o}
    diff = e[policy] - e["P0"]
    return {"ok": bool((diff <= limit + TOL).all()), "per_cell_diff": [float(x) for x in diff], "max_diff": float(diff.max())}


def guard_signed(fit: pd.DataFrame, outs: dict, policy: str, tables=SCORE_TABLES, limit: float = GUARD_SIGNED_PCT) -> dict:
    """Guard 4: the signed median of the policy on the out-of-fold T2 FIT rows within +-`limit` % under either sensor model."""
    vt = fit["true_vol_ml"].to_numpy(float)
    rows, ok = {}, True
    for cap, sen in tables:
        m = table_mask(fit, cap, sen)
        s = float(np.median(SP.signed(outs[policy][m], vt[m])))
        rows[f"{cap}/{sen}"] = s
        ok = ok and abs(s) <= limit + TOL
    return {"ok": bool(ok), "signed_median": rows}


def guards_of(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, real: pd.DataFrame | None, params: dict, policy: str) -> dict:
    """The four guards of one policy and `ok` (all four pass; guard 3 cannot pass when the real cells are not given)."""
    g = {"big": guard_big(fit, outs, policy), "validation": guard_validation(val, params, policy),
         "real": guard_real(real, params, policy) if real is not None else {"ok": False, "note": "real cells not given"}, "signed": guard_signed(fit, outs, policy)}
    g["ok"] = all(g[k]["ok"] for k in GUARDS)
    return g


def guards_all(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, real: pd.DataFrame | None, params: dict, policies=SP.POLICIES) -> dict:
    """{policy: guards_of(...)} for every policy, P0, P1 and P2 included (A2 (3))."""
    return {p: guards_of(fit, outs, val, real, params, p) for p in policies}


# ------------------------------------------------------------------ the procedure of A4 (1) and (2)
def selection_context(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, real: pd.DataFrame | None, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """Everything the decision uses, computed once (the decision and the report read the same numbers): the scores and their intervals under both cluster kinds, the paired differences of the
    selection scores to P0 and P2, the band-balanced errors (A2 (2), A4 (2); pooled and, when the rows carry a `recipe` column, for the recipes v1 and v2 with the same family draws, A3), the
    guards of every policy (A2 (3)) and the parameters fitted on all FIT rows."""
    fam = Draws(fit["family"].astype(str), B, seeds[0])
    scn = Draws(fit["scene"].astype(str), B, seeds[1])
    boot = {"family": TableBoot(fit, outs, fam, "family"), "scene": TableBoot(fit, outs, scn, "scene")}
    params = fit_params(fit)
    ctx = {"scores": scores(fit, outs), "table_medians": table_medians(fit, outs), "deployed_params": params, "B": B, "seeds": list(seeds),
           "score_ci": {k: {p: boot[k].score_ci(p) for p in outs} for k in boot},
           "table_ci": {k: {p: {f"{c}/{s}": boot[k].table_ci(p, c, s) for c, s in SCORE_TABLES} for p in outs} for k in boot},
           "score_diff": {k: {p: {ref: boot[k].score_diff(p, ref) for ref in ("P0", "P2")} for p in outs} for k in boot},
           "bb": band_balanced_table(fit, outs, fam, "family"),
           "guards": guards_all(fit, outs, val, real, params, [p for p in SP.POLICIES if p in outs])}
    if "recipe" in fit:
        rec = fit["recipe"].astype(str).to_numpy()
        ctx["bb_recipe"] = {r: band_balanced_table(fit[rec == r].reset_index(drop=True), {p: o[rec == r] for p, o in outs.items()}, fam, "family") for r in ("v1", "v2") if (rec == r).any()}
    return ctx


def decide(ctx: dict) -> dict:
    """The procedure of A4 (1) and (2) on the numbers of `selection_context`; one reading only.

    (i) the selection rule picks a policy among the remaining ones; (ii) P0: the stock gate stays and the procedure ends; (iii) otherwise the guards are applied to it: a policy that breaks one is
    recorded as "selected, guard failed", removed, and the selection rule is applied again (P1 and P2 like any other policy); (iv) the first policy that passes every guard is the CANDIDATE; if it
    is P2 the stock gate stays (one global bias does as well as a size rule); (v) otherwise the success condition of A2 is evaluated ONCE, on the candidate, and a failure means the stock gate
    stays, no further policy examined: (a) its selection score beats P0's with a family-clustered interval of the paired difference whose upper end is below 0; (b) either its band-balanced error
    (the larger of the two sensor models, replicate by replicate; replicates with an empty band dropped, the first branch not evaluable when more than 10 % are dropped) beats P2's with a
    family-clustered interval whose upper end is below 0, or P2 fails a guard that the candidate passes.
    Record: examined (every policy the selection rule returned, with its outcome), candidate (None when P0 ended the procedure), result (the candidate when (a) and (b) hold, else None), reason,
    note, hold_policies (P0, P2 and the candidate when it is a size rule: the only policies the HOLD stage scores, A4 (3))."""
    sc, gd = ctx["scores"], ctx["guards"]
    rec = {"examined": [], "candidate": None, "result": None, "reason": None, "note": None}
    remaining = list(SP.POLICIES)
    while True:
        s = select({p: sc[p] for p in remaining})
        cand = {"policy": s, "score": sc[s], "guards_ok": gd[s]["ok"], "guards": {k: gd[s][k]["ok"] for k in GUARDS}}
        rec["examined"].append(cand)
        if s == "P0":
            cand["outcome"] = "the selection returned P0: the procedure ends"
            rec["reason"] = f"the selection returned P0 (no other policy is better than the stock gate by more than {TOL_SELECT} points): the stock gate stays"
            break
        if not gd[s]["ok"]:
            cand["outcome"] = "selected, guard failed: " + ", ".join(k for k in GUARDS if not gd[s][k]["ok"]) + "; removed, the selection rule is applied again to the remaining policies"
            remaining.remove(s)
            continue
        rec["candidate"] = s
        if s == "P2":
            cand["outcome"] = "candidate (passes every guard)"
            rec["reason"] = "the candidate is P2: the stock gate stays"
            rec["note"] = "one global bias does as well as a size rule"
            break
        d0, bb, rep = ctx["score_diff"]["family"][s]["P0"], ctx["bb"]["diff"][s]["P2"], ctx["bb"]["replicates"]
        p2_failed = [k for k in GUARDS if not gd["P2"][k]["ok"]]
        cand["vs_P0"] = d0
        cand["beats_P0"] = bool(d0["hi"] < 0)
        cand["bb_vs_P2"] = bb["worse"]
        cand["bb_per_sensor"] = {k: v for k, v in bb.items() if k != "worse"}
        cand["bb_replicates"] = dict(rep)
        cand["bb_beats_P2"] = bool(rep["evaluable"] and bb["worse"]["hi"] < 0)
        cand["bb_beats_P2_per_sensor"] = {k: bool(v["hi"] < 0) for k, v in cand["bb_per_sensor"].items()}
        cand["p2_fails_guard_passed_by_candidate"] = [k for k in p2_failed if gd[s][k]["ok"]]
        cand["success_condition"] = bool(cand["beats_P0"] and (cand["bb_beats_P2"] or cand["p2_fails_guard_passed_by_candidate"]))
        cand["accepted"] = cand["success_condition"]
        if cand["accepted"]:
            cand["outcome"] = "candidate: the success condition (a) and (b) holds"
            rec["result"] = s
            break
        why = []
        if not cand["beats_P0"]:
            why.append("(a) fails: does not beat P0 on the selection score (the interval does not lie below 0)")
        if not (cand["bb_beats_P2"] or cand["p2_fails_guard_passed_by_candidate"]):
            why.append("(b) fails: " + ("the band-balanced error is not evaluable" if not rep["evaluable"] else "does not beat P2 on the band-balanced error") + " and P2 fails no guard that the candidate passes")
        cand["outcome"] = "candidate, not accepted: " + "; ".join(why)
        rec["reason"] = "the success condition failed on the candidate (evaluated once): the stock gate stays"
        break
    c = rec["candidate"]
    rec["hold_policies"] = ["P0", "P2"] + ([c] if c in SUCCESS_ELIGIBLE else [])
    return rec


def run_selection(fit: pd.DataFrame, outs: dict, val: pd.DataFrame, real: pd.DataFrame | None, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """selection_context + decide in one call; the record holds the context numbers next to the decision."""
    ctx = selection_context(fit, outs, val, real, B, seeds)
    rec = decide(ctx)
    rec["context"] = ctx
    rec["scores"], rec["table_medians"], rec["deployed_params"] = ctx["scores"], ctx["table_medians"], ctx["deployed_params"]
    return rec


def hold_scoring(fit: pd.DataFrame, hold: pd.DataFrame, policies, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:
    """The one scoring of the HOLD items (0.8, A4 (3)): `policies` (P0, P2 and the candidate, nothing else) fitted on all FIT rows and applied to the HOLD items of every set and of every
    (capture, sensor) table: median APE, signed median, and for every policy the paired differences against P0 and against P2 with family- and scene-clustered intervals; for every set that has
    both T2 tables also the selection score (the larger of the two T2 medians) and the band-balanced error of A2 (2), paired the same way."""
    policies = list(dict.fromkeys(policies))
    params = fit_params(fit, tuple(policies))
    o = outputs(hold, params)
    vt = hold["true_vol_ml"].to_numpy(float)
    res = {"policies": policies, "params": {p: params[p] for p in policies}, "tables": {}, "score": {}, "bb": {}}
    draws = {c: Draws(hold[c].astype(str), B, s) for c, s in (("family", seeds[0]), ("scene", seeds[1]))}
    idx = {c: draws[c].index(hold[c].astype(str)) for c in draws}
    sets = hold["set"].astype(str).to_numpy()
    for (st, cap, sen), _ in hold.groupby(["set", "capture", "sensor"]):
        m = (sets == st) & table_mask(hold, cap, sen)
        t = res["tables"].setdefault(f"{st}/{cap}/{sen}", {"n": int(m.sum())})
        err = {p: SP.ape(o[p][m], vt[m]) for p in policies}
        t["median_ape"] = {p: float(np.median(e)) for p, e in err.items()}
        t["signed_median"] = {p: float(np.median(SP.signed(o[p][m], vt[m]))) for p in policies}
        for cluster in draws:
            for ref in ("P0", "P2"):
                if ref in policies:
                    t[f"{cluster}_vs_{ref}"] = {p: paired_median_diff(err[p], err[ref], idx[cluster][m], draws[cluster]) for p in policies if p != ref}
    for st in sorted(set(sets)):
        hs = hold[sets == st].reset_index(drop=True)
        if not all(table_mask(hs, c, s).any() for c, s in SCORE_TABLES):
            continue
        os_ = {p: o[p][sets == st] for p in policies}
        sc = {"scores": scores(hs, os_), "ci": {}, "diff": {}}
        for cluster, d in draws.items():
            dd = Draws(hs[cluster].astype(str), B, seeds[0] if cluster == "family" else seeds[1])
            tb = TableBoot(hs, os_, dd, cluster, policies=policies)
            sc["ci"][cluster] = {p: tb.score_ci(p) for p in policies}
            sc["diff"][cluster] = {p: {ref: tb.score_diff(p, ref) for ref in ("P0", "P2") if ref in policies and ref != p} for p in policies}
        res["score"][st] = sc
        res["bb"][st] = band_balanced_table(hs, os_, Draws(hs["family"].astype(str), B, seeds[0]), "family", policies=policies)
    return res
