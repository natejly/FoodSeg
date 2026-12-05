"""The per-item volume policies of the size-policy study (docs/SIZE_POLICY.md section 0.5) as callables, and the fit of their parameters (section 0.6).  numpy only.

    apply(policy, params, vs, vc, vp, hmed=None) -> volumes in mL      (policy in P0 .. P6; vectors over items)
    fit(policy, vs, vc, vp, hmed, vt)            -> params dict         (the grid / bias fit of 0.6 on one set of training items)

Inputs per item: vs = the stock volume (the stock gate's choice), vc = the FORCED-carve volume (the stock volume when the gate chose carving), vp = the plane-closing volume with the underside
correction, hmed = the median height of the item's points above the support in mm (P5 only), vt = the true volume (fit only).  Nothing else enters a policy; no generator label.
Rules of 0.2 applied here: every volume that enters a logarithm and every output is floored at 1 mL (F); a non-finite vc is replaced by vs, a non-finite vp by vs; s = F(vc) is the size the
switches and the blend read (A4 (6): the forced-carve volume floored at 1 mL, in P3, P4 and P6 alike).
    P0 F(vs)                                      P1 F(vp)                                    P2 F(vs) exp(b)
    P3(tau)  F(vp) if s < tau else F(vs)          P4(tau, k)  log V = w log F(vp) + (1 - w) log F(vc), w = 1 / (1 + (s / tau)^k)
    P5(h)    F(vp) if hmed < h else F(vs)         P6(tau, k, b)  P4 plus the global log-bias b
Fit (0.6, A4 (7)): grid parameters minimise the median APE over the training items, ties (the earliest grid point within 1e-9 points of the minimum) go to the earlier grid point (tau ascending, then k ascending; h ascending); a log-bias b is
the median over the training items of log(vt / V) with V the policy output without the bias (P2: F(vs); P6: the P4 output, for every (tau, k) grid point before the grid point is judged).
"""
from __future__ import annotations

import numpy as np

FLOOR_ML = 1.0
TAUS = (10.0, 15.0, 20.0, 30.0, 40.0, 60.0, 80.0)
KS = (1, 2, 4, 8)
HS = (4.0, 6.0, 8.0, 10.0, 15.0, 20.0)
POLICIES = ("P0", "P1", "P2", "P3", "P4", "P5", "P6")
N_PARAMS = {"P0": 0, "P1": 0, "P2": 1, "P3": 1, "P4": 2, "P5": 1, "P6": 3}
TIE_PP = 1e-9


def floor(v):
    return np.maximum(np.asarray(v, float), FLOOR_ML)


def prepare(vs, vc, vp):
    """(F(vs), F(vc), F(vp)) with the missing-value rule: a non-finite vc or vp is replaced by vs; a non-finite vs stays NaN (such an item is dropped from the tables)."""
    vs, vc, vp = (np.asarray(x, float) for x in (vs, vc, vp))
    vc = np.where(np.isfinite(vc), vc, vs)
    vp = np.where(np.isfinite(vp), vp, vs)
    return floor(vs), floor(vc), floor(vp)


def _p4(Vc, Vp, tau: float, k: float):
    s = Vc
    w = 1.0 / (1.0 + (s / tau) ** k)
    return np.exp(w * np.log(Vp) + (1.0 - w) * np.log(Vc))


def apply(policy: str, params: dict, vs, vc, vp, hmed=None):
    """The policy's output volumes (mL, floored at 1 mL) for the items; params as returned by fit() (empty for P0 / P1)."""
    Vs, Vc, Vp = prepare(vs, vc, vp)
    if policy == "P0":
        out = Vs
    elif policy == "P1":
        out = Vp
    elif policy == "P2":
        out = Vs * np.exp(params["b"])
    elif policy == "P3":
        out = np.where(Vc < params["tau"], Vp, Vs)
    elif policy == "P4":
        out = _p4(Vc, Vp, params["tau"], params["k"])
    elif policy == "P5":
        if hmed is None:
            raise ValueError("P5 needs hmed (median height above the support, mm)")
        h = np.asarray(hmed, float)
        out = np.where(np.isfinite(h) & (h < params["h"]), Vp, Vs)               # a non-finite height keeps the stock volume
    elif policy == "P6":
        out = _p4(Vc, Vp, params["tau"], params["k"]) * np.exp(params["b"])
    else:
        raise ValueError(f"unknown policy {policy!r}")
    return floor(out)


def ape(v, vt):
    vt = np.asarray(vt, float)
    return 100.0 * np.abs(np.asarray(v, float) - vt) / vt


def signed(v, vt):
    vt = np.asarray(vt, float)
    return 100.0 * (np.asarray(v, float) - vt) / vt


def _median_ape(v, vt) -> float:
    return float(np.median(ape(v, vt)))


def _pick(candidates):
    """candidates = [(objective, params)] in grid order -> the EARLIEST grid point whose objective is within TIE_PP of the minimum (A4 (7): inclusive limit, not a chain of comparisons with the
    running best, which would let objectives 10, 10 - 6e-10, 10 - 1.2e-9 pick the third)."""
    cands = list(candidates)
    low = min(obj for obj, _ in cands)
    for obj, p in cands:
        if obj <= low + TIE_PP:
            return obj, p


def fit(policy: str, vs, vc, vp, hmed, vt) -> dict:
    """Parameters of `policy` fitted on the training items (arrays over items with a finite stock volume and vt > 0); {} for P0 / P1.  The result also holds `objective` (the training median
    APE of the fitted policy) and `n` (items) for the record; `apply` ignores them."""
    vt = np.asarray(vt, float)
    keep = np.isfinite(np.asarray(vs, float)) & np.isfinite(vt) & (vt > 0)
    if not keep.any():
        raise ValueError("no training item")
    vs, vc, vp = (np.asarray(x, float)[keep] for x in (vs, vc, vp))
    h = None if hmed is None else np.asarray(hmed, float)[keep]
    vt = vt[keep]
    Vs, Vc, Vp = prepare(vs, vc, vp)
    n = int(keep.sum())
    if policy in ("P0", "P1"):
        return {"n": n, "objective": _median_ape(apply(policy, {}, vs, vc, vp), vt)}
    if policy == "P2":
        b = float(np.median(np.log(vt / Vs)))
        return {"b": b, "n": n, "objective": _median_ape(apply("P2", {"b": b}, vs, vc, vp), vt)}
    if policy == "P3":
        obj, p = _pick((_median_ape(apply("P3", {"tau": t}, vs, vc, vp), vt), {"tau": t}) for t in TAUS)
    elif policy == "P4":
        obj, p = _pick((_median_ape(apply("P4", {"tau": t, "k": k}, vs, vc, vp), vt), {"tau": t, "k": k}) for t in TAUS for k in KS)
    elif policy == "P5":
        if h is None:
            raise ValueError("P5 needs hmed")
        obj, p = _pick((_median_ape(apply("P5", {"h": hh}, vs, vc, vp, h), vt), {"h": hh}) for hh in HS)
    elif policy == "P6":
        cands = []
        for t in TAUS:
            for k in KS:
                base = _p4(Vc, Vp, t, k)
                b = float(np.median(np.log(vt / base)))
                q = {"tau": t, "k": k, "b": b}
                cands.append((_median_ape(apply("P6", q, vs, vc, vp), vt), q))
        obj, p = _pick(cands)
    else:
        raise ValueError(f"unknown policy {policy!r}")
    return {**p, "n": n, "objective": obj}
