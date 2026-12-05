"""voldial_r2b: the analysis of round 2b of the volume-dial study (docs/VOL_DIAL_F7.md section 0 = the worker's readings of amendment A5 of docs/VOL_DIAL.md): family F7 (silhouette-vote carving) measured on the DEV objects.

numpy / pandas only.  Everything here reads the collected items file of a batch run with `--hull` (`eval.voldial_collect`: one row per cell x item, the raw H volumes in the columns `h_<variant>_d<d>m<m>_ml`) and the long
component-budget table of the H volumes; nothing is chosen (the planner chooses): the functions evaluate candidate families and report, per (population, rung, capture, variant), the in-sample pick, the strict pick, the
leave-one-category-out (LOCO) score of the procedure with category-cluster intervals, paired differences to the shipped gate and to plane closing, grid robustness, edges, blends, convex against concave, SAM masks.

Families (per capture x rung x mask source x population; the constants of the rule are those of docs/VOL_DIAL_F7.md 0.3):
    HV[v]  the 15 settings (d, m) of variant v: raw H volumes (3 constants: estimator, d, m)
    BS[v]  log-space blend of H(v, d, m) with plane closing of the SAME scan, weight w on plane closing in {0, .25, .5, .75, 1} (w = 0 plain H, w = 1 plane closing alone: 1 constant, else 3 or 4)
    BT[v]  the same with plane closing of the T0 scan of the same object (same sensor and rung); captures T2 and T6 only
Rule: `eval.voldial_score.pick` (tolerance 0.3 points of the worse sensor's median APE, then fewest constants, then distance, then plan order = d descending, m descending, w descending) WITHOUT G1 / G2; the strict rule has tolerance 0.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import voldial_score as VS
from eval import voldial_stats as S

CAPTURES = ("T0", "T2", "T6")
SENSORS = ("ip", "v3b")
RUNGS = ("B", "P", "NP")
VARIANTS = ("on_carve", "only", "deep", "free")
D_GRID = (2.0, 4.0, 8.0)
M_GRID = (1, 2, 3, 5, 8)
W_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
GRID = tuple((d, m) for d in D_GRID for m in M_GRID)
CONVEX_CUT = 0.8411                                   # eval.size_policy_report.CONVEX_CUT = eval.frozen_score.CONVEX_CUT
SMALL_ML = 20.0
FLAGGED = ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")
KEY = ["sensor", "scene", "gt_id"]
TOL = VS.TOL
POPS = ("all", "ge20")
FAMS = ("HV", "BS", "BT")
EDGE_SHARE = 1.0 / 3.0
WITHIN = (0.3, 1.0, 2.0)


def skey(d: float, m: int) -> str:
    return f"d{d:g}m{int(m)}"


def hcol(var: str, d: float, m: int) -> str:
    return f"h_{var}_{skey(d, m)}_ml"


# ------------------------------------------------------------------------------------------------------------------------------ rows
def prepare(items: pd.DataFrame) -> pd.DataFrame:
    """DEV scored single-owner rows with a finite stock volume (`eval.voldial_score.prepare`), plus the convexity class and the flagged-scene marker."""
    d, _ = VS.prepare(items, "DEV")
    d = d.copy()
    conv = pd.to_numeric(d["gt_convexity"], errors="coerce").to_numpy(float) if "gt_convexity" in d.columns else np.full(len(d), np.nan)
    d["convex"] = np.where(~np.isfinite(conv), "unknown", np.where(conv >= CONVEX_CUT, "convex", "concave"))
    d["flagged"] = d["scene"].isin(FLAGGED)
    d["gt_id"] = d["gt_id"].astype(int) if "gt_id" in d.columns else d["item_id"].astype(int)
    return d


def context_frame(d: pd.DataFrame, capture: str, rung: str, masks: str = "gt", pop: str = "all") -> pd.DataFrame:
    """The rows of one capture x rung x mask source (stock knob set), keyed by (sensor, scene, gt_id); `pop` ge20 keeps the items of 20 mL and above."""
    g = d[(d["capture"] == capture) & (d["rung"] == rung) & (d["masks"] == masks) & (d["knob"] == "stock")]
    if pop == "ge20":
        g = g[g["true_vol_ml"].astype(float) >= SMALL_ML]
    elif pop != "all":
        raise ValueError(pop)
    g = g.set_index(KEY, drop=False)
    if g.index.has_duplicates:
        raise ValueError(f"duplicate (sensor, scene, item) rows in {capture} {rung} {masks}")
    return g


def log_blend(v_plane, v_other, w: float) -> np.ndarray:
    """log V = w log F(V_plane) + (1 - w) log F(V_other), F(v) = max(v, 1 mL) (A4 reading 3); w = 0 and w = 1 are the plain estimators, not floored."""
    a, b = np.asarray(v_plane, float), np.asarray(v_other, float)
    if w >= 1.0:
        return a
    if w <= 0.0:
        return b
    return np.exp(w * np.log(np.maximum(a, SP.FLOOR_ML)) + (1.0 - w) * np.log(np.maximum(b, SP.FLOOR_ML)))


def h_available(g: pd.DataFrame, variants) -> list[str]:
    return [v for v in variants if all(hcol(v, d, m) in g.columns for d, m in GRID)]


# ------------------------------------------------------------------------------------------------------------------------------ the matrix of configurations
class FMatrix:
    """Per-item errors of the configurations of one context on the same rows (rows: sensor, scene, item; columns: configurations).  Compatible with eval.voldial_score.pick."""

    def __init__(self, fr: pd.DataFrame, cfgs: list[dict], V: np.ndarray):
        self.meta = fr.reset_index(drop=True)
        self.cfgs = cfgs
        self.names = [c["name"] for c in cfgs]
        self.name_idx = {n: i for i, n in enumerate(self.names)}
        self.stock_idx = self.name_idx.get("ref|stock")
        self.V = np.asarray(V, float)
        self.true = self.meta["true_vol_ml"].to_numpy(float)
        self.cat = self.meta["category"].astype(str).to_numpy()
        self.sensor = self.meta["sensor"].astype(str).to_numpy()
        self.ape = 100.0 * np.abs(self.V - self.true[:, None]) / self.true[:, None]
        self.sg = 100.0 * (self.V - self.true[:, None]) / self.true[:, None]

    def sensors(self) -> list[str]:
        return [s for s in SENSORS if (self.sensor == s).any()]

    def subset(self, mask: np.ndarray) -> "FMatrix":
        m = object.__new__(FMatrix)
        m.cfgs, m.names, m.name_idx, m.stock_idx = self.cfgs, self.names, self.name_idx, self.stock_idx
        m.meta = self.meta[mask].reset_index(drop=True)
        m.true, m.cat, m.sensor = self.true[mask], self.cat[mask], self.sensor[mask]
        m.V, m.ape, m.sg = self.V[mask], self.ape[mask], self.sg[mask]
        return m

    def mask(self, fam: str, var: str | None = None) -> np.ndarray:
        return np.array([c["fam"] == fam and (var is None or c["var"] == var) for c in self.cfgs])


def _cfg(name, fam, var, d, m, w, changes, order_key):
    return {"name": name, "fam": fam, "var": var, "d": d, "m": m, "w": w, "changes": int(changes), "dist": 0.0, "order_key": order_key}


def build_matrix(fr: pd.DataFrame, variants=VARIANTS, plane0: pd.Series | None = None) -> tuple[FMatrix, dict]:
    """The configurations of one context.  fr: `context_frame` rows, already restricted to rows with all the H volumes of `variants` (and, for BT, with a T0 plane volume: `plane0`, a Series keyed like fr).
    Returns the matrix and a dict of what was imputed."""
    stock = fr["v_stock"].astype(float).to_numpy()
    carve = np.where(np.isfinite(fr["v_carve"].astype(float).to_numpy()), fr["v_carve"].astype(float).to_numpy(), stock)
    plane = np.where(np.isfinite(fr["v_plane"].astype(float).to_numpy()), fr["v_plane"].astype(float).to_numpy(), stock)
    info = {"n_carve_imputed": int((~np.isfinite(fr["v_carve"].astype(float).to_numpy())).sum()), "n_plane_imputed": int((~np.isfinite(fr["v_plane"].astype(float).to_numpy())).sum())}
    cfgs, cols = [], []

    def add(c, v):
        cfgs.append(c)
        cols.append(np.asarray(v, float))

    add(_cfg("ref|stock", "REF", "gate", None, None, None, 0, (0,)), stock)
    add(_cfg("ref|carve", "REF", "carve", None, None, None, 1, (0,)), carve)
    add(_cfg("ref|plane", "REF", "plane", None, None, None, 1, (0,)), plane)
    for col, nm, lab in (("h_carve_ml", "ref|raw_carve", "raw_carve"), ("h_cand_ml", "ref|cand", "cand")):
        if col in fr.columns and np.isfinite(fr[col].astype(float).to_numpy()).all():
            add(_cfg(nm, "REF", lab, None, None, None, 1, (0,)), fr[col].astype(float).to_numpy())
    p0 = None
    if plane0 is not None:
        p0 = plane0.reindex(fr.index).to_numpy(float)
        add(_cfg("ref|plane_T0", "REF", "plane_T0", None, None, None, 1, (0,)), p0)
    for vi, var in enumerate(variants):
        for d, m in GRID:
            h = fr[hcol(var, d, m)].astype(float).to_numpy()
            ok = (1 + vi, -d, -m, 0.0)
            add(_cfg(f"HV|{var}|{skey(d, m)}", "HV", var, d, m, None, 3, ok), h)
            for w in W_GRID:
                ch = 1 if w >= 1.0 else 3 if w <= 0.0 else 4
                add(_cfg(f"BS|{var}|{skey(d, m)}|w{w:g}", "BS", var, d, m, w, ch, (1 + vi, -d, -m, -w)), log_blend(plane, h, w))
                if p0 is not None:
                    add(_cfg(f"BT|{var}|{skey(d, m)}|w{w:g}", "BT", var, d, m, w, ch, (1 + vi, -d, -m, -w)), log_blend(p0, h, w))
    order = sorted(range(len(cfgs)), key=lambda i: (cfgs[i]["order_key"], i))
    for rank, i in enumerate(order):
        cfgs[i]["order"] = rank
    return FMatrix(fr, cfgs, np.column_stack(cols)), info


# ------------------------------------------------------------------------------------------------------------------------------ scores, rule, LOCO
def insample(M: FMatrix, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Score of every configuration on the given rows (worse sensor's median APE), the per-sensor median APE and signed median (sensors x configurations)."""
    sens = M.sensors()
    med = np.stack([np.median(M.ape[rows & (M.sensor == s)], axis=0) for s in sens])
    smed = np.stack([np.median(M.sg[rows & (M.sensor == s)], axis=0) for s in sens])
    return med.max(axis=0), med, smed


def pick(M: FMatrix, sc: np.ndarray, cand: np.ndarray, tol: float) -> int:
    j = VS.pick(sc, M, cand, tol)
    if j is None:
        raise ValueError("no candidate")
    return int(j)


def loco(M: FMatrix, cand: np.ndarray, tol: float = TOL) -> dict:
    """Leave-one-category-out: for every held-out category the rule (tolerance `tol`) is applied to the other categories over the candidates `cand`, the winner is applied to the held-out rows."""
    rows, cfg, chosen = [], [], {}
    for c in sorted(set(M.cat)):
        train = M.cat != c
        if not train.any():
            raise ValueError("a single category: no leave-one-category-out")
        sc, _, _ = insample(M, train)
        j = pick(M, sc, cand, tol)
        chosen[c] = j
        r = np.flatnonzero(M.cat == c)
        rows.append(r)
        cfg.append(np.full(len(r), j))
    return {"rows": np.concatenate(rows), "cfg": np.concatenate(cfg), "chosen": chosen, "tol": tol}


def pooled(M: FMatrix, lo: dict | None = None, ref: int | None = None) -> dict:
    """Per sensor: the pooled held-out APE / signed errors / categories of a LOCO result (or of the fixed configuration `ref` on all rows when `lo` is None, or on the rows of `lo` when both are given)."""
    out = {"ape": {}, "sg": {}, "cat": {}, "rows": {}}
    for s in M.sensors():
        if lo is None:
            rows = np.flatnonzero(M.sensor == s)
            j = np.full(len(rows), ref)
        else:
            m = M.sensor[lo["rows"]] == s
            rows = lo["rows"][m]
            j = lo["cfg"][m] if ref is None else np.full(len(rows), ref)
        out["rows"][s] = rows
        out["ape"][s], out["sg"][s], out["cat"][s] = M.ape[rows, j], M.sg[rows, j], M.cat[rows]
    return out


class FStats:
    """Category-cluster bootstrap replicates for a matrix: the same draws for everything (eval.voldial_stats.Boot over the categories of the matrix)."""

    def __init__(self, M: FMatrix, B: int = S.B_DEFAULT):
        self.M = M
        self.boot = S.Boot(sorted(set(M.cat)), B=B)
        self.ci = self.boot.index(M.cat)
        self._cache: dict = {}

    def rep_pooled(self, pl: dict) -> np.ndarray:
        """Replicates of the score (worse sensor) of pooled predictions."""
        return np.max(np.stack([self.boot.median(pl["ape"][s], self.boot.index(pl["cat"][s])) for s in pl["ape"]]), axis=0)

    def rep_cfg(self, j: int) -> np.ndarray:
        if j not in self._cache:
            self._cache[j] = self.rep_pooled(pooled(self.M, None, j))
        return self._cache[j]


def summary(pl: dict, st: FStats | None = None) -> dict:
    """Score (worse sensor's median APE), per-sensor median / signed median / 90th percentile / mean APE of pooled predictions; with `st` the 95 % interval of the score."""
    sens = list(pl["ape"])
    out: dict = {}
    for s in sens:
        a, g = pl["ape"][s], pl["sg"][s]
        out[f"median_{s}"], out[f"signed_{s}"], out[f"p90_{s}"], out[f"mean_{s}"], out[f"n_{s}"] = S.median(a), S.median(g), S.pct(a, 90), float(a.mean()) if len(a) else float("nan"), int(len(a))
    out["score"] = max(out[f"median_{s}"] for s in sens)
    if st is not None:
        out["lo"], out["hi"] = S.interval(st.rep_pooled(pl))
    return out


def paired(st: FStats, pl_a: dict, pl_b: dict) -> tuple[float, float, float]:
    """Score(a) - score(b) on the same rows with the same draws: (difference, lo, hi)."""
    d = max(S.median(pl_a["ape"][s]) for s in pl_a["ape"]) - max(S.median(pl_b["ape"][s]) for s in pl_b["ape"])
    lo, hi = S.interval(st.rep_pooled(pl_a) - st.rep_pooled(pl_b))
    return float(d), lo, hi


def g1g2(M: FMatrix, pl: dict) -> dict:
    """G1 (signed median within +-2 % under both sensors) and G2 (no category whose stock-gate median APE is below 10 % ends above 15 %) of pooled predictions (reported, not enforced)."""
    sg = {s: S.median(pl["sg"][s]) for s in pl["sg"]}
    viol = 0
    if M.stock_idx is not None:
        for s in pl["ape"]:
            for c in sorted(set(pl["cat"][s])):
                base = float(np.median(M.ape[(M.sensor == s) & (M.cat == c), M.stock_idx]))
                got = float(np.median(pl["ape"][s][pl["cat"][s] == c]))
                if base < VS.G2_LOW and got > VS.G2_HIGH:
                    viol += 1
    return {"g1": bool(all(abs(v) <= VS.G1_ABS for v in sg.values())), "g2_violations": int(viol)}


def scatter(M: FMatrix, j: int) -> dict:
    """In-sample read-out: the median APE per sensor after the sensor's signed median is removed from every item (one constant fitted on the same items; a scatter measure, not an estimator)."""
    out = {}
    for s in M.sensors():
        g = M.sg[M.sensor == s, j]
        out[f"scatter_{s}"] = float(np.median(np.abs(g - np.median(g))))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ edges and the grid
def at_edge(c: dict) -> list[str]:
    e = []
    if c.get("d") is not None and c["d"] in (D_GRID[0], D_GRID[-1]):
        e.append(f"d={c['d']:g}")
    if c.get("m") is not None and c["m"] in (M_GRID[0], M_GRID[-1]):
        e.append(f"m={c['m']}")
    if c.get("w") is not None and c["w"] in (W_GRID[0], W_GRID[-1]):
        e.append(f"w={c['w']:g}")
    return e


def fold_edges(M: FMatrix, chosen: dict) -> dict:
    """Constants that at least a third of the folds chose at the first or last level of their grid."""
    n = max(len(chosen), 1)
    cnt: dict = {}
    for j in chosen.values():
        for e in at_edge(M.cfgs[j]):
            cnt[e] = cnt.get(e, 0) + 1
    return {k: v / n for k, v in cnt.items() if v / n >= EDGE_SHARE}


def fold_tally(M: FMatrix, chosen: dict, top: int = 3) -> tuple[str, int]:
    """'name:count; ...' of the most chosen configurations and the number of distinct choices."""
    cnt: dict = {}
    for j in chosen.values():
        cnt[M.cfgs[j]["name"]] = cnt.get(M.cfgs[j]["name"], 0) + 1
    ranked = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    return "; ".join(f"{k.split('|', 1)[1]}:{v}" for k, v in ranked[:top]), len(cnt)


def grid_robustness(M: FMatrix, sc: np.ndarray, var: str) -> dict:
    """How sharply the in-sample score of HV[var] depends on (d, m): the best, the number of settings within 0.3 / 1 / 2 points of it, the spread and the worst one-step neighbour of the best setting."""
    idx = [j for j, c in enumerate(M.cfgs) if c["fam"] == "HV" and c["var"] == var]
    s = np.array([sc[j] for j in idx])
    best = float(s.min())
    out = {"best": best, "worst": float(s.max()), "spread": float(s.max() - best)}
    for t in WITHIN:
        out[f"n_within_{t:g}"] = int((s <= best + t + 1e-12).sum())
    jb = idx[int(np.argmin(s))]
    cb = M.cfgs[jb]
    di, mi = D_GRID.index(cb["d"]), M_GRID.index(cb["m"])
    nb = []
    for a, b in ((di - 1, mi), (di + 1, mi), (di, mi - 1), (di, mi + 1)):
        if 0 <= a < len(D_GRID) and 0 <= b < len(M_GRID):
            nb.append(sc[M.name_idx[f"HV|{var}|{skey(D_GRID[a], M_GRID[b])}"]] - best)
    out["worst_neighbour_excess"] = float(max(nb)) if nb else float("nan")
    out["best_setting"] = skey(cb["d"], cb["m"])
    return out


# ------------------------------------------------------------------------------------------------------------------------------ one family of one variant in one context
def label(c: dict) -> str:
    out = skey(c["d"], c["m"])
    return out if c.get("w") is None else f"{out}|w{c['w']:g}"


def family_row(M: FMatrix, st: FStats, fam: str, var: str, refs: dict) -> dict:
    """The row of one (family, variant) of one context: in-sample rule and strict picks, LOCO (rule and strict) with intervals, the paired differences to the references (`refs`: label -> configuration index) and the diagnostics."""
    cand = M.mask(fam, var)
    allrows = np.ones(len(M.cat), bool)
    sc, med, smed = insample(M, allrows)
    jr, js = pick(M, sc, cand, TOL), pick(M, sc, cand, 0.0)
    row: dict = {"family": fam, "variant": var, "n_rows": int(len(M.cat)), "n_items": int((M.sensor == M.sensors()[0]).sum()), "n_cat": int(len(set(M.cat))), "candidates": int(cand.sum())}
    for tag, j in (("pick", jr), ("strict", js)):
        c = M.cfgs[j]
        pl = pooled(M, None, j)
        sm = summary(pl, st)
        row[f"{tag}_setting"] = label(c)
        row[f"{tag}_score"], row[f"{tag}_lo"], row[f"{tag}_hi"] = sm["score"], sm["lo"], sm["hi"]
        if tag == "pick":
            for s in M.sensors():
                row[f"pick_signed_{s}"], row[f"pick_p90_{s}"], row[f"pick_median_{s}"] = sm[f"signed_{s}"], sm[f"p90_{s}"], sm[f"median_{s}"]
            row["pick_edge"] = ",".join(at_edge(c))
            row.update({f"pick_{k}": v for k, v in scatter(M, j).items()})
            row.update({f"pick_{k}": v for k, v in g1g2(M, pl).items()})
    for tag, tol in (("loco", TOL), ("loco_strict", 0.0)):
        lo = loco(M, cand, tol)
        pl = pooled(M, lo)
        sm = summary(pl, st)
        row[f"{tag}_score"], row[f"{tag}_lo"], row[f"{tag}_hi"] = sm["score"], sm["lo"], sm["hi"]
        for s in M.sensors():
            row[f"{tag}_signed_{s}"], row[f"{tag}_p90_{s}"], row[f"{tag}_median_{s}"] = sm[f"signed_{s}"], sm[f"p90_{s}"], sm[f"median_{s}"]
        tally, ndist = fold_tally(M, lo["chosen"])
        row[f"{tag}_folds"], row[f"{tag}_n_distinct"] = tally, ndist
        row[f"{tag}_fold_edges"] = ",".join(f"{k}:{v:.2f}" for k, v in sorted(fold_edges(M, lo["chosen"]).items()))
        if tag == "loco":
            row.update({f"loco_{k}": v for k, v in g1g2(M, pl).items()})
            top = sorted(((sum(1 for j in lo["chosen"].values() if j == jj), jj) for jj in set(lo["chosen"].values())), key=lambda t: (-t[0], M.cfgs[t[1]]["order"]))
            row["loco_top_setting"] = label(M.cfgs[top[0][1]])
            row["loco_top_setting_folds"] = int(top[0][0])
            lo_main = lo
            pl_main = pl
        for rn, rj in refs.items():
            plr = pooled(M, None, rj)
            d, dlo, dhi = paired(st, pl, plr)
            row[f"{tag}_minus_{rn}"], row[f"{tag}_minus_{rn}_lo"], row[f"{tag}_minus_{rn}_hi"] = d, dlo, dhi
    for rn, rj in refs.items():
        sm = summary(pooled(M, None, rj), st)
        row[f"ref_{rn}_score"], row[f"ref_{rn}_lo"], row[f"ref_{rn}_hi"] = sm["score"], sm["lo"], sm["hi"]
        for s in M.sensors():
            row[f"ref_{rn}_signed_{s}"], row[f"ref_{rn}_p90_{s}"] = sm[f"signed_{s}"], sm[f"p90_{s}"]
    row["_loco"], row["_pl"] = lo_main, pl_main
    row["_jr"], row["_js"] = jr, js
    return row


def context_refs(M: FMatrix, two_scan: bool) -> dict:
    refs = {"gate": M.name_idx["ref|stock"], "plane": M.name_idx["ref|plane"]}
    if two_scan:
        refs["plane_T0"] = M.name_idx["ref|plane_T0"]
    return refs


def excludes_zero(lo: float, hi: float) -> str:
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return ""
    return "below" if hi < 0 else "above" if lo > 0 else ""


def analyse_context(d: pd.DataFrame, capture: str, rung: str, masks: str, pop: str, variants=VARIANTS, B: int = S.B_DEFAULT, with_blends: bool = True) -> dict:
    """All the rows of one context (capture x rung x mask source x population): the HV, BS and BT family rows per variant, the grid scores, the robustness rows, the drops.  Returns DataFrames and the objects the
    other tables need (matrix, stats, per-row results)."""
    fr0 = context_frame(d, capture, rung, masks, pop)
    have = h_available(fr0, variants)
    cols = [hcol(v, dd, mm) for v in have for dd, mm in GRID]
    ok = np.isfinite(fr0[cols].astype(float).to_numpy()).all(axis=1) if cols else np.zeros(len(fr0), bool)
    fr = fr0[ok]
    drops = {"population": pop, "rung": rung, "capture": capture, "masks": masks, "rows_before": int(len(fr0)), "rows_without_h": int((~ok).sum())}
    plane0 = None
    two = False
    if with_blends and capture != "T0":
        t0 = context_frame(d, "T0", rung, masks, pop)
        plane0 = pd.Series(np.where(np.isfinite(t0["v_plane"].astype(float).to_numpy()), t0["v_plane"].astype(float).to_numpy(), t0["v_stock"].astype(float).to_numpy()), index=t0.index)
        has0 = fr.index.isin(plane0.index)
        drops["rows_without_t0_pair"] = int((~has0).sum())
        fr = fr[has0]
        two = True
    out: dict = {"drops": drops, "frame": fr, "variants": have}
    if not len(fr) or not have:
        return out
    M, info = build_matrix(fr, have, plane0)
    drops.update(info)
    st = FStats(M, B)
    refs = context_refs(M, two)
    rows, grid, rob = [], [], []
    insample_sc, med, smed = insample(M, np.ones(len(M.cat), bool))
    for var in have:
        for fam in FAMS:
            if fam == "BT" and not two:
                continue
            if not with_blends and fam != "HV":
                continue
            rf = refs if fam in ("BT", "HV") else {k: v for k, v in refs.items() if k != "plane_T0"}      # HV at T2 / T6 is also compared with plane closing of the T0 scan (single scan)
            nosil = {"on_carve": "ref|raw_carve", "only": "ref|cand"}.get(var)
            if fam == "HV" and nosil in M.name_idx:
                rf = {**rf, "nosil": M.name_idx[nosil]}                    # the same volume with the silhouette test off (the pipeline's raw carve / the candidate set): what the silhouette adds
            r = family_row(M, st, fam, var, rf)
            r.update({"population": pop, "rung": rung, "capture": capture, "masks": masks})
            rows.append(r)
        rob.append({"population": pop, "rung": rung, "capture": capture, "masks": masks, "variant": var, **grid_robustness(M, insample_sc, var)})
        for dd, mm in GRID:
            j = M.name_idx[f"HV|{var}|{skey(dd, mm)}"]
            g = {"population": pop, "rung": rung, "capture": capture, "masks": masks, "variant": var, "d": dd, "m": mm, "score": float(insample_sc[j])}
            for k, s in enumerate(M.sensors()):
                g[f"median_{s}"], g[f"signed_{s}"] = float(med[k, j]), float(smed[k, j])
                g[f"p90_{s}"] = S.pct(M.ape[M.sensor == s, j], 90)
            grid.append(g)
    out.update({"M": M, "st": st, "refs": refs, "rows": rows, "grid": pd.DataFrame(grid), "robust": pd.DataFrame(rob)})
    return out


def public_rows(rows: list[dict]) -> pd.DataFrame:
    """The family rows without the private objects (keys starting with '_'), with the 'excludes zero' flags next to every paired difference."""
    out = []
    for r in rows:
        o = {k: v for k, v in r.items() if not k.startswith("_")}
        for k in list(o):
            if k.endswith("_lo") and "_minus_" in k:
                base = k[:-3]
                o[base + "_excl0"] = excludes_zero(o[k], o[base + "_hi"])
        out.append(o)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ convex against concave
def convexity_rows(ctx: dict, variants) -> pd.DataFrame:
    """For the HV rows of an all-items context: the held-out predictions of the rule's LOCO procedure split by the convexity class, with class-own intervals, the references on the same items and the class-specific
    procedure (LOCO within the class) as a read-out."""
    M, rows = ctx["M"], ctx["rows"]
    out = []
    for r in rows:
        if r["family"] != "HV":
            continue
        for cls in ("convex", "concave"):
            m_cls = (M.meta["convex"].to_numpy() == cls)
            if m_cls.sum() < 2 or len(set(M.cat[m_cls])) < 2:
                continue
            Mc = M.subset(m_cls)
            stc = FStats(Mc)
            sel = np.isin(r["_loco"]["rows"], np.flatnonzero(m_cls))
            remap = {int(old): new for new, old in enumerate(np.flatnonzero(m_cls))}
            lo = {"rows": np.array([remap[int(x)] for x in r["_loco"]["rows"][sel]], dtype=int), "cfg": r["_loco"]["cfg"][sel], "chosen": r["_loco"]["chosen"]}
            pl = pooled(Mc, lo)
            sm = summary(pl, stc)
            row = {"population": ctx["drops"]["population"], "rung": ctx["drops"]["rung"], "capture": ctx["drops"]["capture"], "variant": r["variant"], "class": cls, "n_items": int((Mc.sensor == Mc.sensors()[0]).sum()), "n_cat": int(len(set(Mc.cat))),
                   "loco_score": sm["score"], "loco_lo": sm["lo"], "loco_hi": sm["hi"], **{f"loco_{k}": sm[k] for k in sm if k.startswith(("signed_", "p90_"))}}
            for rn, rj in (("gate", Mc.name_idx["ref|stock"]), ("plane", Mc.name_idx["ref|plane"])):
                plr = pooled(Mc, None, rj)
                smr = summary(plr, stc)
                row[f"ref_{rn}_score"], row[f"ref_{rn}_lo"], row[f"ref_{rn}_hi"] = smr["score"], smr["lo"], smr["hi"]
                d, dlo, dhi = paired(stc, pl, plr)
                row[f"loco_minus_{rn}"], row[f"loco_minus_{rn}_lo"], row[f"loco_minus_{rn}_hi"] = d, dlo, dhi
                row[f"loco_minus_{rn}_excl0"] = excludes_zero(dlo, dhi)
            cand = Mc.mask("HV", r["variant"])
            try:
                lc = loco(Mc, cand)
                plc = pooled(Mc, lc)
                smc = summary(plc, stc)
                row["class_specific_loco_score"], row["class_specific_lo"], row["class_specific_hi"] = smc["score"], smc["lo"], smc["hi"]
                row["class_specific_folds"] = fold_tally(Mc, lc["chosen"])[0]
            except ValueError:
                pass
            out.append(row)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------------ B-chosen setting at P and NP
def fixed_row(M: FMatrix, st: FStats, name: str, plane_name: str = "ref|plane", gate_name: str = "ref|stock") -> dict:
    """In-sample score of one fixed configuration with its interval, per-sensor signed median and 90th percentile, and the paired difference to plane closing and to the gate of the same context."""
    j = M.name_idx[name]
    pl = pooled(M, None, j)
    sm = summary(pl, st)
    row = {"score": sm["score"], "lo": sm["lo"], "hi": sm["hi"], **{k: sm[k] for k in sm if k.startswith(("signed_", "p90_", "median_"))}}
    for rn, rj in (("plane", M.name_idx[plane_name]), ("gate", M.name_idx[gate_name])):
        d, lo, hi = paired(st, pl, pooled(M, None, rj))
        row[f"minus_{rn}"], row[f"minus_{rn}_lo"], row[f"minus_{rn}_hi"], row[f"minus_{rn}_excl0"] = d, lo, hi, excludes_zero(lo, hi)
    return row


# ------------------------------------------------------------------------------------------------------------------------------ where it loses: per category
def category_rows(ctx: dict) -> pd.DataFrame:
    """For every HV row of a context: per category the worse sensor's median APE of the in-sample rule pick, of plane closing and of the shipped gate, the items and the share of concave items (reporting only)."""
    M = ctx["M"]
    out = []
    conv = M.meta["convex"].to_numpy()
    for r in ctx["rows"]:
        if r["family"] != "HV":
            continue
        jp = r["_jr"]
        for c in sorted(set(M.cat)):
            m = M.cat == c
            row = {"population": ctx["drops"]["population"], "rung": ctx["drops"]["rung"], "capture": ctx["drops"]["capture"], "variant": r["variant"], "setting": label(M.cfgs[jp]), "category": c,
                   "items": int((m & (M.sensor == M.sensors()[0])).sum()), "share_concave": float((conv[m] == "concave").mean())}
            for tag, j in (("pick", jp), ("plane", M.name_idx["ref|plane"]), ("gate", M.name_idx["ref|stock"])):
                row[f"{tag}_median_ape"] = max(float(np.median(M.ape[m & (M.sensor == s), j])) for s in M.sensors())
            out.append(row)
    return pd.DataFrame(out)
