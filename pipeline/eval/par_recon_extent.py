"""par_recon_extent: stage 1 of track PAR/recon (docs/RECON_EXTENT.md; its section 0 is the declaration this module implements).

Arithmetic on MAIN's committed DEV rows (branch worktree-state-of-work-and-fixes, commit 505ec6de): no shape is fitted, nothing is run.  numpy and the standard library
only; nothing of MAIN's code is imported.  What is re-implemented from MAIN's scorer (read at the pinned commit: eval/voldial_stats.py, eval/voldial_r2a.py): the
category-cluster bootstrap (draws = default_rng(20261206).integers(0, C, (B, C)), C = the categories of the scored rows, the same draws for every configuration),
the weighted median that reproduces numpy's median of the resampled sample, the log-blend with a 1 mL floor, score = the worse sensor's median.

Lengths are in mm inside this module (the committed rows are in metres).  A context is (capture, mask source, rung).  Constants are fitted inside one context and one
sensor, by leave-one-category-out: the scored category takes no part.  Run: `python -m eval.par_recon_extent --inputs <dir> --out <dir>`.
"""
from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

SEED = 20261206
B_DEFAULT = 10_000
CHUNK = 250
FLOOR_ML = 1.0
SMALL_ML = 20.0
MM = 1000.0
SENSORS = ("ip", "v3b")
EXTENTS = ("h", "L", "W")
EST_ALL = ("E0", "EL", "ELW", "E3", "Eh", "Eh_c", "Eh_r")
HFIT = {"Eh": "line", "Eh_c": "const", "Eh_r": "ratio"}
CONTEXTS = (("T0", "gt", "B"), ("T0", "gt", "NP"), ("T0", "sam", "B"), ("T6", "gt", "B"), ("T6", "gt", "NP"))
S_CTX = (("gt", "B"), ("gt", "NP"), ("sam", "B"))
MAIN_CTX = ("T0", "gt", "B")
SETS = ("all46", "without6")
POPS = ("all", "ge20")
QC_REPS = ("E0", "Eh", "Eh_c", "Eh_r")          # repairs that act on the scan side only (the mesh side cancels)
INPUT_FILES = {"extent_rows": "extent_rows.csv", "s3deasy_item_rows": "s3deasy_item_rows.csv", "ceil_item_rows": "ceil_item_rows.csv", "doc_extent": "doc_extent.csv",
               "q2_tables": "q2_tables.csv", "placement_rows": "placement_rows.csv", "align_rows": "align_rows.csv"}
NAN = float("nan")


# ------------------------------------------------------------------------------------------------ loading
def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _S(rows, c):
    return np.array([r[c] for r in rows], dtype=str)


def _F(rows, c):
    return np.array([float(r[c]) if r[c] not in ("", None) else NAN for r in rows], float)


def _flag(rows, c):
    return np.array([r[c] == "True" for r in rows], bool)


def pick(d, idx):
    return {k: v[idx] for k, v in d.items()}


EXT_COLS = ("capture", "celltag", "scene", "sensor", "masks", "rung", "category", "true_vol_ml", "flagged", "gt_convexity", "hP", "hM", "LP", "LM", "WP", "WM", "r_h", "r_L", "r_W",
            "s_ext", "s_ext_cubed", "cover_2mm", "az_gap_deg", "n_cams", "n_P", "n_Pall", "register_resid_mm")


class Ext:
    """extent_rows.csv: per (capture, sensor, mask source, rung, scene) the extents of the item's scan points (P) and of the true shape (M), lengths in mm."""

    def __init__(self, rows):
        if not rows:
            raise ValueError("extent_rows: no rows")
        miss = [c for c in EXT_COLS if c not in rows[0]]
        if miss:
            raise ValueError(f"extent_rows: missing columns {miss}")
        self.n = len(rows)
        for c in ("capture", "celltag", "scene", "sensor", "masks", "rung", "category"):
            setattr(self, c, _S(rows, c))
        self.vol = _F(rows, "true_vol_ml")
        self.flagged = _flag(rows, "flagged")
        self.conv = _F(rows, "gt_convexity")
        self.P = {q: _F(rows, q + "P") * MM for q in EXTENTS}
        self.M = {q: _F(rows, q + "M") * MM for q in EXTENTS}
        self.file_ratio = {q: _F(rows, "r_" + q) for q in EXTENTS}
        self.s_ext = _F(rows, "s_ext")
        self.s_ext_cubed = _F(rows, "s_ext_cubed")
        self.cover = _F(rows, "cover_2mm")
        self.az = _F(rows, "az_gap_deg")
        self.n_cams = _F(rows, "n_cams")
        self.n_P = _F(rows, "n_P")
        self.n_Pall = _F(rows, "n_Pall")
        self.resid = _F(rows, "register_resid_mm")
        self._check()

    def _check(self):
        keys = list(zip(self.capture, self.sensor, self.masks, self.rung, self.scene))
        if len(set(keys)) != len(keys):
            raise ValueError("extent_rows: duplicate (capture, sensor, masks, rung, scene)")
        for q in EXTENTS:
            for arr in (self.P[q], self.M[q]):
                if not np.all(np.isfinite(arr) & (arr > 0)):
                    raise ValueError(f"extent_rows: non-positive or non-finite extent {q}")
            if np.abs(self.file_ratio[q] / (self.P[q] / self.M[q]) - 1).max() > 1e-9:
                raise ValueError(f"extent_rows: r_{q} is not P / M")
        s = np.sqrt(self.file_ratio["h"] * self.file_ratio["L"])
        if np.abs(self.s_ext / s - 1).max() > 1e-9 or np.abs(self.s_ext_cubed / self.s_ext ** 3 - 1).max() > 1e-9:
            raise ValueError("extent_rows: s_ext is not sqrt(r_h r_L) or s_ext_cubed is not its cube")
        one = {}
        for sc, cat, v in zip(self.scene, self.category, self.vol):
            if one.setdefault(sc, (cat, v)) != (cat, v):
                raise ValueError(f"extent_rows: scene {sc} has two categories or true volumes")


def ctx_index(ext, capture, masks, rung, sensor):
    m = (ext.capture == capture) & (ext.masks == masks) & (ext.rung == rung) & (ext.sensor == sensor)
    idx = np.where(m)[0]
    return idx[np.argsort(ext.scene[idx], kind="stable")]


ITEM_COLS = ("scene", "category", "sensor", "masks", "rung", "arm", "volume_ml", "true_vol_ml", "n_meshes", "flagged", "gt_convexity", "v_stock", "v_carve", "v_plane")


class Items:
    """MAIN's per-item rows (one row per scene, sensor, mask source, rung, arm)."""

    def __init__(self, rows):
        if not rows:
            raise ValueError("item rows: no rows")
        miss = [c for c in ITEM_COLS if c not in rows[0]]
        if miss:
            raise ValueError(f"item rows: missing columns {miss}")
        self.vol, self.nm, self.meta = {}, {}, {}
        for r in rows:
            cell = (r["scene"], r["sensor"], r["masks"], r["rung"])
            key = cell + (r["arm"],)
            if key in self.vol:
                raise ValueError(f"item rows: duplicate {key}")
            self.vol[key] = float(r["volume_ml"])
            self.nm[key] = float(r["n_meshes"]) if r["n_meshes"] not in ("", None) else NAN
            meta = dict(category=r["category"], true=float(r["true_vol_ml"]), flagged=r["flagged"] == "True", conv=float(r["gt_convexity"]),
                        v_stock=float(r["v_stock"]), v_carve=float(r["v_carve"]), v_plane=float(r["v_plane"]))
            if self.meta.setdefault(cell, meta) != meta:
                raise ValueError(f"item rows: inconsistent meta columns in cell {cell}")

    def arm(self, arm, masks, rung, sensor, scenes):
        """Volumes of one arm for the given scenes; None when any is missing."""
        out = [self.vol.get((sc, sensor, masks, rung, arm)) for sc in scenes]
        return None if any(v is None for v in out) else np.array(out, float)

    def has(self, arm, masks, rung):
        return any(k[4] == arm and k[2] == masks and k[3] == rung for k in self.vol)


# ------------------------------------------------------------------------------------------------ estimators
def theil_sen(x, y):
    """(a, b) of y = a + b x: b = median of the pairwise slopes (pairs with equal x skipped), a = median(y - b x)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2:
        raise ValueError("Theil-Sen needs two points")
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]
    ok = dx != 0
    if not ok.any():
        raise ValueError("Theil-Sen: all x equal")
    b = float(np.median((y[j] - y[i])[ok] / dx[ok]))
    return float(np.median(y - b * x)), b


def fit_height(kind, M, P):
    """(a, b) of P = a + b M: 'line' Theil-Sen; 'const' b = 1, a = median(P - M); 'ratio' a = 0, b = median(P / M)."""
    M, P = np.asarray(M, float), np.asarray(P, float)
    if kind == "line":
        return theil_sen(M, P)
    if kind == "const":
        return float(np.median(P - M)), 1.0
    if kind == "ratio":
        return 0.0, float(np.median(P / M))
    raise ValueError(kind)


def scale(est, P, M, fit=None):
    """Closed-form scale of 0.5.  P, M: dicts of arrays with keys h, L, W (the scan's and the shape's extents, one unit)."""
    rL = P["L"] / M["L"]
    if est == "E0":
        return np.sqrt((P["h"] / M["h"]) * rL)
    if est == "EL":
        return rL
    if est == "ELW":
        return np.sqrt(rL * (P["W"] / M["W"]))
    if est == "E3":
        return np.cbrt((P["h"] / M["h"]) * rL * (P["W"] / M["W"]))
    if est in HFIT:
        a, b = fit
        hp = (P["h"] - a) / b
        if not np.all(hp > 0):
            raise ValueError(f"{est}: repaired height not positive")
        return np.sqrt((hp / M["h"]) * rL)
    raise ValueError(est)


def loco_fit(est, P, M, cats):
    """Leave-one-category-out for one context and sensor.  Per row: s3 (the scale cubed of the true shape through the estimator), m (calibration constant = median of
    s3 over the TRAINING rows), a, b (the height line used, NaN when the estimator has none).  The rows of the scored category take no part in any constant."""
    cats = np.asarray(cats).astype(str)
    n = len(cats)
    s3, mcal = np.empty(n), np.empty(n)
    a, b = np.full(n, NAN), np.full(n, NAN)
    for c in sorted(set(cats.tolist())):
        te = cats == c
        tr = ~te
        if not tr.any():
            raise ValueError("one category only: nothing to fit on")
        fit = fit_height(HFIT[est], M["h"][tr], P["h"][tr]) if est in HFIT else None
        mcal[te] = float(np.median(scale(est, pick(P, tr), pick(M, tr), fit) ** 3))
        s3[te] = scale(est, pick(P, te), pick(M, te), fit) ** 3
        if fit is not None:
            a[te], b[te] = fit
    return {"s3": s3, "m": mcal, "a": a, "b": b}


def loco_predict(kind, M, P, cats):
    """LOCO prediction of the scan extent P from the shape extent M by one of the three models (QA)."""
    cats = np.asarray(cats).astype(str)
    pred = np.empty(len(cats))
    for c in sorted(set(cats.tolist())):
        te = cats == c
        a, b = fit_height(kind, M[~te], P[~te])
        pred[te] = a + b * M[te]
    return pred


# ------------------------------------------------------------------------------------------------ bootstrap and scoring (MAIN's conventions, re-implemented)
class Boot:
    """Category-cluster draws: a replicate is a vector of multiplicities per category."""

    def __init__(self, cats, B=B_DEFAULT, seed=SEED):
        self.cats = sorted({str(c) for c in cats})
        self.pos = {c: i for i, c in enumerate(self.cats)}
        self.B, self.seed = int(B), int(seed)
        C = len(self.cats)
        if C == 0:
            raise ValueError("no categories")
        rng = np.random.default_rng(self.seed)
        draws = rng.integers(0, C, size=(self.B, C))
        M = np.zeros((self.B, C), dtype=np.int32)
        np.add.at(M, (np.arange(self.B)[:, None], draws), 1)
        self.M = M

    def index(self, labels):
        return np.array([self.pos[str(c)] for c in labels], dtype=np.int64)

    def median(self, x, ci):
        """Median of x in every replicate: the weighted order statistic that equals numpy's median of the pooled resampled sample."""
        x = np.asarray(x, float)
        order = np.argsort(x, kind="stable")
        xs, cs = x[order], np.asarray(ci)[order]
        out = np.full(self.B, np.nan)
        for s in range(0, self.B, CHUNK):
            W = self.M[s:s + CHUNK][:, cs]
            cum = np.cumsum(W, axis=1)
            tot = cum[:, -1]
            k1, k2 = (tot + 1) // 2, tot // 2 + 1
            i1 = (cum >= k1[:, None]).argmax(axis=1)
            i2 = (cum >= k2[:, None]).argmax(axis=1)
            r = (xs[i1] + xs[i2]) / 2.0
            r[tot == 0] = np.nan
            out[s:s + CHUNK] = r
        return out

    def sums(self, ci, *cols):
        return [np.bincount(ci, weights=np.asarray(c, float), minlength=len(self.cats)) for c in cols]


@functools.lru_cache(maxsize=64)
def get_boot(cats: tuple, B: int = B_DEFAULT) -> Boot:
    return Boot(cats, B)


def boot_for(cats, B):
    cats = [str(c) for c in cats]
    return get_boot(tuple(sorted(set(cats))), int(B))


def interval(reps, level=0.95):
    r = np.asarray(reps, float)
    r = r[np.isfinite(r)]
    if len(r) < 10:
        return NAN, NAN
    a = (1 - level) / 2 * 100
    lo, hi = np.percentile(r, [a, 100 - a])
    return float(lo), float(hi)


def median_ci(x, cats, B):
    """(median, lo, hi) of x with the category-cluster interval."""
    bt = boot_for(cats, B)
    x = np.asarray(x, float)
    return (float(np.median(x)), *interval(bt.median(x, bt.index(cats))))


def log_blend(va, vb, w):
    """exp(w log F(va) + (1 - w) log F(vb)), F = max(., 1 mL); w = the weight on va (plane closing)."""
    if w >= 1.0:
        return np.asarray(va, float)
    if w <= 0.0:
        return np.asarray(vb, float)
    return np.exp(w * np.log(np.maximum(np.asarray(va, float), FLOOR_ML)) + (1.0 - w) * np.log(np.maximum(np.asarray(vb, float), FLOOR_ML)))


class Scorer:
    """The configurations of one scored set of rows (sensor, category, true volume): per-sensor median APE with intervals, signed median, p90, score = the worse
    sensor's median with its interval, paired score differences on the same draws."""

    def __init__(self, sensor, cat, true, B=B_DEFAULT):
        self.sensor = np.asarray(sensor).astype(str)
        self.cat = np.asarray(cat).astype(str)
        self.true = np.asarray(true, float)
        self.boot = boot_for(self.cat, B)
        self.ci = self.boot.index(self.cat)
        self.sensors = [s for s in SENSORS if (self.sensor == s).any()]
        self.vols, self._ape, self._sg, self._rep = {}, {}, {}, {}

    def add(self, name, vol):
        vol = np.asarray(vol, float)
        if vol.shape != self.true.shape or not np.all(np.isfinite(vol)):
            raise ValueError(f"bad volumes for {name}")
        self.vols[name] = vol
        self._ape[name] = 100.0 * np.abs(vol - self.true) / self.true
        self._sg[name] = 100.0 * (vol - self.true) / self.true

    def rep(self, name, sensor):
        key = (name, sensor)
        if key not in self._rep:
            m = self.sensor == sensor
            self._rep[key] = self.boot.median(self._ape[name][m], self.ci[m])
        return self._rep[key]

    def rep_score(self, name):
        return np.max(np.stack([self.rep(name, s) for s in self.sensors]), axis=0)

    def summary(self, name):
        r = {}
        for s in self.sensors:
            m = self.sensor == s
            a = self._ape[name][m]
            lo, hi = interval(self.rep(name, s))
            r[f"n_{s}"], r[f"median_{s}"], r[f"lo_{s}"], r[f"hi_{s}"] = int(m.sum()), float(np.median(a)), lo, hi
            r[f"signed_{s}"] = float(np.median(self._sg[name][m]))
            r[f"p90_{s}"] = float(np.percentile(a, 90))
        r["score"] = max(r[f"median_{s}"] for s in self.sensors)
        r["score_lo"], r["score_hi"] = interval(self.rep_score(name))
        return r

    def delta(self, name, ref):
        """Paired difference of the scores (name - ref) on the same draws: (difference, lo, hi)."""
        base = (max(float(np.median(self._ape[name][self.sensor == s])) for s in self.sensors)
                - max(float(np.median(self._ape[ref][self.sensor == s])) for s in self.sensors))
        lo, hi = interval(self.rep_score(name) - self.rep_score(ref))
        return base, lo, hi


def f1(x, nd=1):
    if x is None or not math.isfinite(x):
        return "n/a"
    if abs(x) < 0.5 * 10 ** (-nd):
        x = 0.0
    return f"{x:.{nd}f}"


def fci(x, lo, hi, nd=1):
    return f"{f1(x, nd)} [{f1(lo, nd)}, {f1(hi, nd)}]"


# ------------------------------------------------------------------------------------------------ QB / QC: one context
def qc_name(arm, rep, var, blend=False):
    return f"{arm}[{rep}|{var}]" + ("/w0.75" if blend else "")


REF_ARMS = ("plane|stock", "blend|w0.75", "stock|stock", "S_raw", "S_ext", "S_fuse", "S_mid", "S_hid", "O_ext")
REF_ARMS_CEIL = ("SAM|aligned", "SAMbest|aligned", "SAM8|aligned")


def context_matrix(ext, items, ceil, cap, masks, rung):
    """All rows (sensor, scene) of one context and every configuration on them.  QB configs 'est|raw' / 'est|cal' (true volume x s^3 under the LOCO constants); for
    capture T0 also the reference lines 'ref:arm' (MAIN's rows, unchanged) and the QC configs 'S_ext[rep|var]' / 'S_fuse[...]' (+ '/w0.75' = log-blend with plane
    closing at weight 0.75 on plane closing).  Returns a dict: meta arrays, vols {config: (table, array)}, constants rows, QC factor rows, identity diagnostics."""
    sens, scene, cat, true, flagged, conv = [], [], [], [], [], []
    per = {}
    for sensor in SENSORS:
        idx = ctx_index(ext, cap, masks, rung, sensor)
        if len(idx) == 0:
            raise ValueError(f"no rows for {(cap, masks, rung, sensor)}")
        per[sensor] = idx
        n = len(idx)
        sens += [sensor] * n
        scene += list(ext.scene[idx])
        cat += list(ext.category[idx])
        true += list(ext.vol[idx])
        flagged += list(ext.flagged[idx])
        conv += list(ext.conv[idx])
    out = dict(capture=cap, masks=masks, rung=rung, sensor=np.array(sens), scene=np.array(scene), cat=np.array(cat), true=np.array(true), flagged=np.array(flagged),
               conv=np.array(conv), vols={}, consts=[], factors=[], ident={})
    loco = {sensor: {} for sensor in SENSORS}
    for sensor in SENSORS:
        idx = per[sensor]
        P, M, cats = pick(ext.P, idx), pick(ext.M, idx), ext.category[idx]
        for est in EST_ALL:
            lf = loco[sensor][est] = loco_fit(est, P, M, cats)
            for k, sc in enumerate(ext.scene[idx]):
                out["consts"].append(dict(capture=cap, masks=masks, rung=rung, sensor=sensor, scene=sc, category=cats[k], est=est, a_mm=lf["a"][k], b=lf["b"][k], m_cal=lf["m"][k],
                                          s_cubed=lf["s3"][k]))
    for est in EST_ALL:
        s3 = np.concatenate([loco[s][est]["s3"] for s in SENSORS])
        m = np.concatenate([loco[s][est]["m"] for s in SENSORS])
        out["vols"][f"{est}|raw"] = ("QB", out["true"] * s3)
        out["vols"][f"{est}|cal"] = ("QB", out["true"] * s3 / m)
    if cap != "T0":
        return out
    scenes_by = {s: list(ext.scene[per[s]]) for s in SENSORS}
    refs = {}
    for arm in REF_ARMS + REF_ARMS_CEIL:
        src = ceil if arm in REF_ARMS_CEIL else items
        parts = [src.arm(arm, masks, rung, s, scenes_by[s]) for s in SENSORS]
        if any(p is None for p in parts):
            continue
        refs[arm] = np.concatenate(parts)
    v_plane = np.concatenate([np.array([items.meta[(sc, s, masks, rung)]["v_plane"] for sc in scenes_by[s]]) for s in SENSORS])
    if "plane|stock" in refs and np.abs(refs["plane|stock"] / v_plane - 1).max() > 1e-12:
        raise ValueError("plane|stock differs from v_plane")
    refs["plane|stock"] = v_plane
    for arm, v in refs.items():
        out["vols"]["ref:" + arm] = ("REF", v)
    ident = 0.0
    for arm in ("S_ext", "S_fuse"):
        base = refs[arm]
        for rep in QC_REPS:
            fr, fc = [], []
            for sensor in SENSORS:
                idx = per[sensor]
                lf, l0 = loco[sensor][rep], loco[sensor]["E0"]
                hP = ext.P["h"][idx]
                raw = np.ones(len(idx)) if rep == "E0" else ((hP - lf["a"]) / lf["b"] / hP) ** 1.5
                if rep != "E0":
                    ident = max(ident, float(np.abs(raw / (lf["s3"] / l0["s3"]) - 1).max()))
                fr.append(raw)
                fc.append(raw / lf["m"])
                if arm == "S_ext":
                    for k, sc in enumerate(ext.scene[idx]):
                        out["factors"].append(dict(capture=cap, masks=masks, rung=rung, sensor=sensor, scene=sc, category=ext.category[idx][k], rep=rep, a_mm=lf["a"][k], b=lf["b"][k],
                                                   m_cal=lf["m"][k], factor_raw=raw[k], factor_cal=raw[k] / lf["m"][k]))
            for var, fac in (("raw", np.concatenate(fr)), ("cal", np.concatenate(fc))):
                new = base * fac
                out["vols"][qc_name(arm, rep, var)] = ("QC", new)
                out["vols"][qc_name(arm, rep, var, True)] = ("QC", log_blend(v_plane, new, 0.75))
    out["ident"]["qc_factor_identity_max_rel"] = ident
    return out


def cells_for_context(ctx, B):
    """Score every configuration of a context in the four (set, population) subsets; paired against plane closing and the owner's blend when MAIN's rows exist."""
    rows = []
    n = len(ctx["true"])
    for st in SETS:
        for pop in POPS:
            m = np.ones(n, bool)
            if st == "without6":
                m &= ~ctx["flagged"]
            if pop == "ge20":
                m &= ctx["true"] >= SMALL_ML
            sc = Scorer(ctx["sensor"][m], ctx["cat"][m], ctx["true"][m], B)
            for name, (_, vol) in ctx["vols"].items():
                sc.add(name, vol[m])
            for name, (table, _) in ctx["vols"].items():
                r = dict(table=table, capture=ctx["capture"], masks=ctx["masks"], rung=ctx["rung"], set=st, pop=pop, config=name)
                r.update(sc.summary(name))
                for key, ref in (("d_plane", "ref:plane|stock"), ("d_bl", "ref:blend|w0.75"), ("d_vs_ext", name.replace("S_fuse[", "S_ext[", 1) if name.startswith("S_fuse[") else "-")):
                    d = sc.delta(name, ref) if ref in sc.vols else (NAN, NAN, NAN)
                    r[key], r[key + "_lo"], r[key + "_hi"] = d
                rows.append(r)
    return rows


CELL_COLS = ("table", "capture", "masks", "rung", "set", "pop", "config", "n_ip", "n_v3b", "median_ip", "lo_ip", "hi_ip", "signed_ip", "p90_ip", "median_v3b", "lo_v3b", "hi_v3b",
             "signed_v3b", "p90_v3b", "score", "score_lo", "score_hi", "d_plane", "d_plane_lo", "d_plane_hi", "d_bl", "d_bl_lo", "d_bl_hi", "d_vs_ext", "d_vs_ext_lo", "d_vs_ext_hi")


def write_csv(path, rows, cols):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([_cell(r.get(c, "")) for c in cols])


def _cell(v):
    if isinstance(v, (float, np.floating)):
        return "" if not math.isfinite(v) else repr(float(v))
    if isinstance(v, (np.bool_, bool)):
        return str(bool(v))
    if isinstance(v, (np.integer,)):
        return int(v)
    return v


def items_long_rows(ctx):
    rows = []
    for name, (table, vol) in ctx["vols"].items():
        for k in range(len(vol)):
            rows.append(dict(table=table, capture=ctx["capture"], masks=ctx["masks"], rung=ctx["rung"], sensor=ctx["sensor"][k], scene=ctx["scene"][k], category=ctx["cat"][k],
                             true_vol_ml=ctx["true"][k], flagged=ctx["flagged"][k], config=name, volume_ml=vol[k]))
    return rows


ITEM_LONG_COLS = ("table", "capture", "masks", "rung", "sensor", "scene", "category", "true_vol_ml", "flagged", "config", "volume_ml")


# ------------------------------------------------------------------------------------------------ QA (mechanism)
def theil_sen_boot(x, y, ci, boot):
    """Category-cluster bootstrap of the Theil-Sen line: replicate r holds row i with multiplicity boot.M[r, ci[i]].  The slope is the weighted median of the pair slopes
    (weight m_i m_j, pairs with equal x skipped), the intercept the weighted median of y - b x (weight m_i).  Returns the replicate slopes and intercepts."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.triu_indices(len(x), 1)
    dx = x[j] - x[i]
    ok = dx != 0
    i, j = i[ok], j[ok]
    sl = (y[j] - y[i]) / (x[j] - x[i])
    o = np.argsort(sl, kind="stable")
    sl, i, j = sl[o], i[o], j[o]
    slopes, inter = np.empty(boot.B), np.empty(boot.B)
    for s in range(0, boot.B, CHUNK):
        Mr = boot.M[s:s + CHUNK][:, ci]
        W = Mr[:, i].astype(np.int64) * Mr[:, j]
        cum = np.cumsum(W, axis=1)
        tot = cum[:, -1]
        k1, k2 = (tot + 1) // 2, tot // 2 + 1
        b = (sl[(cum >= k1[:, None]).argmax(axis=1)] + sl[(cum >= k2[:, None]).argmax(axis=1)]) / 2.0
        R = y[None, :] - b[:, None] * x[None, :]
        oo = np.argsort(R, axis=1, kind="stable")
        Rs, Ws = np.take_along_axis(R, oo, axis=1), np.take_along_axis(Mr, oo, axis=1)
        cw = np.cumsum(Ws, axis=1)
        t = cw[:, -1]
        j1, j2 = (cw >= ((t + 1) // 2)[:, None]).argmax(axis=1), (cw >= (t // 2 + 1)[:, None]).argmax(axis=1)
        rr = np.arange(len(b))
        slopes[s:s + CHUNK], inter[s:s + CHUNK] = b, (Rs[rr, j1] + Rs[rr, j2]) / 2.0
    return slopes, inter


def rank_avg(x):
    x = np.asarray(x, float)
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    last = np.cumsum(cnt)
    return (last - (cnt - 1) / 2.0)[inv]


def spearman_boot(u, v, ci, boot):
    """Spearman rho (average ranks); interval from the category-cluster bootstrap of the weighted Pearson correlation of the FIXED full-sample ranks."""
    ru, rv = rank_avg(u), rank_avg(v)
    if np.ptp(ru) == 0 or np.ptp(rv) == 0:
        return NAN, NAN, NAN
    rho = float(np.corrcoef(ru, rv)[0, 1])
    N, Su, Sv, Suu, Svv, Suv = (boot.M @ s for s in boot.sums(ci, np.ones(len(ru)), ru, rv, ru * ru, rv * rv, ru * rv))
    with np.errstate(invalid="ignore", divide="ignore"):
        reps = (Suv / N - (Su / N) * (Sv / N)) / np.sqrt((Suu / N - (Su / N) ** 2) * (Svv / N - (Sv / N) ** 2))
    return (rho, *interval(reps))


def thirds(x):
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    g = np.empty(len(x), int)
    g[order] = (np.arange(len(x)) * 3) // len(x)
    return g


COVARS = (("hM_mm", lambda e, i: e.M["h"][i]), ("true_vol_ml", lambda e, i: e.vol[i]), ("convexity", lambda e, i: e.conv[i]), ("cover_2mm", lambda e, i: e.cover[i]),
          ("n_P", lambda e, i: e.n_P[i]), ("az_gap_deg", lambda e, i: e.az[i]))


def qa_analysis(ext, B):
    """QA: per context and sensor and extent: the Theil-Sen line P = a + b M with intervals, the LOCO spread of three descriptions (constant offset, ratio, line), the
    deficit against covariates (h), thirds, and the paired contrasts (rung NP against B, capture T6 against T0, chain's masks against true masks)."""
    lines, cov, terc, paired = [], [], [], []
    for (cap, masks, rung) in CONTEXTS:
        for sensor in SENSORS:
            idx = ctx_index(ext, cap, masks, rung, sensor)
            cats = ext.category[idx]
            bt = boot_for(cats, B)
            ci = bt.index(cats)
            for q in EXTENTS:
                M, P = ext.M[q][idx], ext.P[q][idx]
                a, b = theil_sen(M, P)
                sl, ic = theil_sen_boot(M, P, ci, bt)
                row = dict(capture=cap, masks=masks, rung=rung, sensor=sensor, extent=q, n=len(idx), med_M_mm=float(np.median(M)), med_deficit_mm=float(np.median(M - P)),
                           med_ratio=float(np.median(P / M)), a_mm=a, a_lo=interval(ic)[0], a_hi=interval(ic)[1], b=b, b_lo=interval(sl)[0], b_hi=interval(sl)[1])
                rel = {}
                for kind in ("const", "ratio", "line"):
                    res = P - loco_predict(kind, M, P, cats)
                    rel[kind] = np.abs(res / M) * 100.0
                    row[f"loco_abs_mm_{kind}"] = float(np.median(np.abs(res)))
                    row[f"loco_rel_pct_{kind}"] = float(np.median(rel[kind]))
                for nm, (x, y) in (("const_minus_ratio", ("const", "ratio")), ("line_minus_const", ("line", "const")), ("line_minus_ratio", ("line", "ratio"))):
                    d, lo, hi = median_ci(rel[x] - rel[y], cats, B)
                    row[f"d_{nm}"], row[f"d_{nm}_lo"], row[f"d_{nm}_hi"] = d, lo, hi
                row["better"] = min(("const", "ratio", "line"), key=lambda k: row[f"loco_rel_pct_{k}"])
                lines.append(row)
            M, P = ext.M["h"][idx], ext.P["h"][idx]
            d, r = M - P, P / M
            for name, fn in COVARS:
                x = fn(ext, idx)
                rd, rd_lo, rd_hi = spearman_boot(d, x, ci, bt)
                rr, rr_lo, rr_hi = spearman_boot(r, x, ci, bt)
                cov.append(dict(capture=cap, masks=masks, rung=rung, sensor=sensor, covariate=name, rho_deficit=rd, rho_deficit_lo=rd_lo, rho_deficit_hi=rd_hi, rho_ratio=rr,
                                rho_ratio_lo=rr_lo, rho_ratio_hi=rr_hi))
            for name in ("hM_mm", "convexity", "cover_2mm"):
                x = dict(COVARS)[name](ext, idx)
                g = thirds(x)
                for k in range(3):
                    m = g == k
                    terc.append(dict(capture=cap, masks=masks, rung=rung, sensor=sensor, covariate=name, third=("low", "mid", "high")[k], n=int(m.sum()), x_min=float(x[m].min()),
                                     x_max=float(x[m].max()), med_deficit_mm=float(np.median(d[m])), med_ratio=float(np.median(r[m]))))
    pairs = [("NP_vs_B", dict(capture=c, masks="gt"), dict(rung="NP"), dict(rung="B")) for c in ("T0", "T6")]
    pairs += [("T6_vs_T0", dict(masks="gt", rung=rg), dict(capture="T6"), dict(capture="T0")) for rg in ("B", "NP")]
    pairs += [("sam_vs_gt_masks", dict(capture="T0", rung="B"), dict(masks="sam"), dict(masks="gt"))]
    for name, common, A, Bk in pairs:
        for sensor in SENSORS:
            ka = dict(common, **A)
            kb = dict(common, **Bk)
            ia = ctx_index(ext, ka.get("capture", "T0"), ka.get("masks", "gt"), ka.get("rung", "B"), sensor)
            ib = ctx_index(ext, kb.get("capture", "T0"), kb.get("masks", "gt"), kb.get("rung", "B"), sensor)
            if list(ext.scene[ia]) != list(ext.scene[ib]):
                raise ValueError(f"{name}: scenes differ between the two sides")
            cats = ext.category[ia]
            for q in EXTENTS:
                da, db = ext.M[q][ia] - ext.P[q][ia], ext.M[q][ib] - ext.P[q][ib]
                ra, rb = ext.P[q][ia] / ext.M[q][ia], ext.P[q][ib] / ext.M[q][ib]
                row = dict(contrast=name, side_a=json.dumps(A, sort_keys=True), side_b=json.dumps(Bk, sort_keys=True), common=json.dumps(common, sort_keys=True), sensor=sensor, extent=q, n=len(ia),
                           med_deficit_mm_a=float(np.median(da)), med_deficit_mm_b=float(np.median(db)), med_ratio_a=float(np.median(ra)), med_ratio_b=float(np.median(rb)))
                for nm, v in (("deficit_mm_a_minus_b", da - db), ("ratio_a_minus_b", ra - rb)):
                    row[nm], row[nm + "_lo"], row[nm + "_hi"] = median_ci(v, cats, B)
                paired.append(row)
    return lines, cov, terc, paired


# ------------------------------------------------------------------------------------------------ QC2 and QD
def quant(x, qs=(10, 25, 50, 75, 90)):
    return [float(np.percentile(x, q)) for q in qs]


def qc2_analysis(ext, plc_rows, B):
    """Per SAM 3D mesh (placement 'e0', the midterm placement): s_o / s_m = oracle similarity scale over extent-step scale; ext_scale_rel = the extent step's own scale
    relative to SAM 3D's pose scale (= scale_ratio_pose / scale_ratio).  Per item: medians over the item's meshes, set against the true shape through the same step
    (s_ext of extent_rows, capture T0, rung B): q = (s_o / s_m) x s_ext_true is the factor the mesh side adds (1 = the scan side explains the whole gap); mu =
    ext_scale_rel / s_ext_true is the mesh side of the extent step."""
    rows = [r for r in plc_rows if r["placement"] == "e0"]
    if not rows:
        raise ValueError("no e0 placement rows")
    meshes, items, cells = [], [], []
    for masks in ("gt", "sam"):
        for sensor in SENSORS:
            sel = [r for r in rows if r["masks"] == masks and r["sensor"] == sensor]
            ratio = np.array([float(r["scale_ratio"]) for r in sel])
            pose = np.array([float(r["scale_ratio_pose"]) for r in sel])
            esr = pose / ratio
            idx = ctx_index(ext, "T0", masks, "B", sensor)
            s_true = dict(zip(ext.scene[idx], ext.s_ext[idx]))
            cat_of = dict(zip(ext.scene[idx], ext.category[idx]))
            by = {}
            for r, a, e in zip(sel, ratio, esr):
                by.setdefault(r["scene"], []).append((a, e))
                meshes.append(dict(masks=masks, sensor=sensor, scene=r["scene"], frame=r["frame"], category=r["category"], scale_ratio=a, ext_scale_rel=e, s_ext_true=s_true[r["scene"]]))
            sc_list = sorted(by)
            it_ratio = np.array([np.median([a for a, _ in by[s]]) for s in sc_list])
            it_esr = np.array([np.median([e for _, e in by[s]]) for s in sc_list])
            st = np.array([s_true[s] for s in sc_list])
            cats = [cat_of[s] for s in sc_list]
            for s, a, e, t, c, nmesh in zip(sc_list, it_ratio, it_esr, st, cats, [len(by[s]) for s in sc_list]):
                items.append(dict(masks=masks, sensor=sensor, scene=s, category=c, n_meshes=nmesh, ratio_oracle_over_extent=a, ext_scale_rel=e, s_ext_true=t, inv_s_ext_true=1.0 / t,
                                  q_mesh_side=a * t, mu_ext_over_true=e / t))
            quantities = (("oracle_over_extent", it_ratio), ("inv_s_ext_true", 1.0 / st), ("q_mesh_side", it_ratio * st), ("mu_ext_over_true", it_esr / st))
            cell = dict(masks=masks, sensor=sensor, n_meshes=len(sel), n_items=len(sc_list), mesh_p10=quant(ratio)[0], mesh_p25=quant(ratio)[1], mesh_p50=quant(ratio)[2],
                        mesh_p75=quant(ratio)[3], mesh_p90=quant(ratio)[4], mesh_cube_median_pct=100 * (float(np.median(ratio)) ** 3 - 1))
            for nm, v in quantities:
                m, lo, hi = median_ci(v, cats, B)
                cell[nm + "_median"], cell[nm + "_lo"], cell[nm + "_hi"] = m, lo, hi
                cell[nm + "_p25"], cell[nm + "_p75"] = float(np.percentile(v, 25)), float(np.percentile(v, 75))
                cell[nm + "_cube_pct"] = 100 * (m ** 3 - 1)
            cells.append(cell)
    return meshes, items, cells


def qd_analysis(ext, items, B):
    """QD: S_fuse / S_ext per item, by thirds of convexity and by number of meshes."""
    rows, cells = [], []
    for (masks, rung) in S_CTX:
        for sensor in SENSORS:
            idx = ctx_index(ext, "T0", masks, rung, sensor)
            scenes = list(ext.scene[idx])
            fu, ex = items.arm("S_fuse", masks, rung, sensor, scenes), items.arm("S_ext", masks, rung, sensor, scenes)
            ratio = fu / ex
            nm = np.array([items.nm[(sc, sensor, masks, rung, "S_fuse")] for sc in scenes])
            cats = ext.category[idx]
            conv = ext.conv[idx]
            g = thirds(conv)
            for k, sc in enumerate(scenes):
                rows.append(dict(masks=masks, rung=rung, sensor=sensor, scene=sc, category=cats[k], convexity=conv[k], n_meshes=nm[k], S_ext=ex[k], S_fuse=fu[k], ratio=ratio[k]))

            def cell(label, m):
                med, lo, hi = median_ci(ratio[m], cats[m], B) if m.sum() >= 3 else (float(np.median(ratio[m])), NAN, NAN)
                return dict(masks=masks, rung=rung, sensor=sensor, group=label, n=int(m.sum()), median=med, lo=lo, hi=hi, p10=float(np.percentile(ratio[m], 10)),
                            p90=float(np.percentile(ratio[m], 90)), share_above_1=float((ratio[m] > 1).mean()))
            cells.append(cell("all", np.ones(len(ratio), bool)))
            for k, nmz in enumerate(("low", "mid", "high")):
                cells.append(cell(f"convexity_{nmz}", g == k))
            for lab, m in (("n_meshes_12", nm == 12), ("n_meshes_below_12", nm < 12)):
                if m.any():
                    cells.append(cell(lab, m))
    return rows, cells


# ------------------------------------------------------------------------------------------------ the rule of 0.8
def rule_of_08(cells):
    main = [c for c in cells if (c["capture"], c["masks"], c["rung"]) == MAIN_CTX and c["set"] == "all46" and c["pop"] == "all"]
    plane = next(c for c in main if c["config"] == "ref:plane|stock")["score"]
    qb = [c for c in main if c["table"] == "QB"]
    qc = [c for c in main if c["table"] == "QC" and not c["config"].startswith(("S_ext[E0|raw", "S_fuse[E0|raw"))]
    ci = [(c["config"], c["score"], c["score_lo"], c["score_hi"]) for c in qb if c["score"] <= 5.0]
    cii = [(c["config"], c["score"], c["score"] - plane, c["d_plane_lo"], c["d_plane_hi"]) for c in qc if c["score"] - plane <= 1.0]
    best_qb = min(qb, key=lambda c: c["score"])
    best_qc = min(qc, key=lambda c: c["score"])
    alone = [c for c in qc if not c["config"].endswith("/w0.75")]
    best_alone = min(alone, key=lambda c: c["score"])
    unrep = {c["config"]: c["score"] for c in main if c["config"] in ("S_ext[E0|raw]", "S_fuse[E0|raw]", "S_ext[E0|raw]/w0.75", "S_fuse[E0|raw]/w0.75")}
    owner = next(c for c in main if c["config"] == "ref:blend|w0.75")["score"]
    return dict(plane_score=plane, owner_blend_score=owner, threshold_i=5.0, threshold_ii_points_above_plane=1.0, n_candidates_qb=len(qb), n_candidates_qc=len(qc),
                n_candidates_qc_alone=len(alone), n_qc_alone_within_threshold_ii=sum(1 for c in alone if c["score"] - plane <= 1.0), unrepaired_arms=unrep,
                best_qc_alone=dict(config=best_alone["config"], score=best_alone["score"], lo=best_alone["score_lo"], hi=best_alone["score_hi"], minus_plane=best_alone["score"] - plane,
                                   minus_plane_lo=best_alone["d_plane_lo"], minus_plane_hi=best_alone["d_plane_hi"]),
                condition_i_met=bool(ci), condition_i_configs=ci, condition_ii_met=bool(cii), condition_ii_configs=cii, stage2_opened=bool(ci or cii),
                stage2_opened_by=("i" if ci else "") + ("ii" if cii else ""),
                best_qb=dict(config=best_qb["config"], score=best_qb["score"], lo=best_qb["score_lo"], hi=best_qb["score_hi"]),
                best_qc=dict(config=best_qc["config"], score=best_qc["score"], lo=best_qc["score_lo"], hi=best_qc["score_hi"], minus_plane=best_qc["score"] - plane,
                             minus_plane_lo=best_qc["d_plane_lo"], minus_plane_hi=best_qc["d_plane_hi"]))


# ------------------------------------------------------------------------------------------------ gates
def parse_main_table(text):
    """The rows of the table under '### 3.3' of docs/S3D_EASY.md: {label: dict of printed strings}."""
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("### 3.3"))
    i = next(k for k in range(start, len(lines)) if lines[k].startswith("| config |")) + 2
    out = {}
    ci_re = re.compile(r"(-?\d+\.\d)\s*\[(-?\d+\.\d),\s*(-?\d+\.\d)\]")
    two_re = re.compile(r"(-?\d+\.\d)\s*/\s*(-?\d+\.\d)")
    while i < len(lines) and lines[i].startswith("|"):
        c = [x.strip() for x in lines[i].strip().strip("|").split("|")]
        i += 1
        if len(c) < 9:
            continue
        try:
            out[c[0]] = dict(kind=c[1], ip=ci_re.fullmatch(c[2]).groups(), v3b=ci_re.fullmatch(c[3]).groups(), score=ci_re.fullmatch(c[4]).groups(), signed=two_re.fullmatch(c[5]).groups(),
                             p90=two_re.fullmatch(c[6]).groups(), d_plane=ci_re.fullmatch(c[7]).groups(), d_bl=ci_re.fullmatch(c[8]).groups())
        except AttributeError:
            continue
    return out


def _same1(x, printed):
    s = f1(x)
    return s == printed.replace("-0.0", "0.0") or abs(float(printed) - x) <= 0.05 + 1e-9


def gate1(ext, items):
    """E0 with the true shape reproduces MAIN's O_ext on every T0 cell (relative difference below 1e-6)."""
    worst, n = 0.0, 0
    for k in range(ext.n):
        if ext.capture[k] != "T0":
            continue
        s = float(scale("E0", {q: ext.P[q][k:k + 1] for q in EXTENTS}, {q: ext.M[q][k:k + 1] for q in EXTENTS})[0])
        o = items.vol[(ext.scene[k], ext.sensor[k], ext.masks[k], ext.rung[k], "O_ext")]
        worst = max(worst, abs(ext.vol[k] * s ** 3 / o - 1))
        n += 1
    return dict(gate="1 E0 with the true shape = O_ext", n_cells=n, max_rel_diff=worst, threshold=1e-6, passed=bool(worst < 1e-6 and n == 276))


def gate2(ext, doc_rows):
    """Medians of r_h, r_L, r_W, s_ext per context reproduce doc_extent.csv (declared); the other columns of that file are read-outs."""
    worst, n, extra = 0.0, 0, {}
    for d in doc_rows:
        m = (ext.capture == d["capture"]) & (ext.masks == d["masks"]) & (ext.rung == d["rung"]) & (ext.sensor == d["sensor"])
        if m.sum() != int(float(d["n_items"])):
            return dict(gate="2 medians of r_h, r_L, r_W, s_ext = doc_extent.csv", passed=False, reason=f"n_items {m.sum()} vs {d['n_items']} for {d['capture']} {d['masks']} {d['rung']} {d['sensor']}")
        for col, arr in (("r_h", ext.file_ratio["h"]), ("r_L", ext.file_ratio["L"]), ("r_W", ext.file_ratio["W"]), ("s_ext", ext.s_ext)):
            worst = max(worst, abs(float(np.median(arr[m])) / float(d[col]) - 1))
            n += 1
        reads = {"s_ext_cubed": float(np.median(ext.s_ext_cubed[m])), "signed_cube_pct": float(np.median(100 * (ext.s_ext_cubed[m] - 1))),
                 "height_cube_pct": float(np.median(100 * (ext.file_ratio["h"][m] ** 1.5 - 1))), "long_cube_pct": float(np.median(100 * (ext.file_ratio["L"][m] ** 1.5 - 1))),
                 "width_cube_pct": float(np.median(100 * (ext.file_ratio["W"][m] ** 1.5 - 1))), "cover_2mm_median": float(np.median(ext.cover[m])), "cover_2mm_mean": float(np.mean(ext.cover[m])),
                 "az_gap_deg_median": float(np.median(ext.az[m])), "az_gap_deg_mean": float(np.mean(ext.az[m]))}
        for col in ("s_ext_cubed", "signed_cube_pct", "height_cube_pct", "long_cube_pct", "width_cube_pct"):
            extra[col] = max(extra.get(col, 0.0), abs(reads[col] / float(d[col]) - 1))
        for col, key_med, key_mean in (("cover_2mm", "cover_2mm_median", "cover_2mm_mean"), ("az_gap_deg", "az_gap_deg_median", "az_gap_deg_mean")):
            extra[col + "_as_median"] = max(extra.get(col + "_as_median", 0.0), abs(reads[key_med] / float(d[col]) - 1))
            extra[col + "_as_mean"] = max(extra.get(col + "_as_mean", 0.0), abs(reads[key_mean] / float(d[col]) - 1))
    return dict(gate="2 medians of r_h, r_L, r_W, s_ext = doc_extent.csv", n_contexts=len(doc_rows), n_comparisons=n, max_rel_diff=worst, threshold=1e-9, passed=bool(worst < 1e-9 and len(doc_rows) == 10),
                read_outs_max_rel_diff=extra)


def main_table_configs(items, scenes_by, masks="gt", rung="B"):
    """The configurations of table 3.3 that the rows give: label -> volumes."""
    g = lambda arm: np.concatenate([items.arm(arm, masks, rung, s, scenes_by[s]) for s in SENSORS])
    meta = lambda key: np.concatenate([np.array([items.meta[(sc, s, masks, rung)][key] for sc in scenes_by[s]]) for s in SENSORS])
    plane, carve = meta("v_plane"), meta("v_carve")
    cfg = {"plane/stock": plane, "blend/w0.75": g("blend|w0.75"), "blend/w0.5": log_blend(plane, carve, 0.5), "blend/w0.25": log_blend(plane, carve, 0.25), "stock/stock": g("stock|stock"),
           "carve/stock": g("carve|stock")}
    for a in ("S_ext", "S_fuse", "S_mid", "S_hid", "S_raw", "f", "O_ext", "O_hid1", "O_hid2", "O_plane"):
        if items.has(a, masks, rung):
            cfg[a] = g(a)
    for a, w in (("S_ext", 0.75), ("S_fuse", 0.75), ("S_mid", 0.75), ("S_hid", 0.25)):
        cfg[f"{a}/w{w}"] = log_blend(plane, cfg[a], w)
    return cfg


def gate3(items, ceil, q2_rows, doc_text, ext, B):
    """The reference lines reproduce table 3.3 of docs/S3D_EASY.md (printed digits) and the committed full-precision lines of q2_tables.csv (intervals included)."""
    scenes = {s: sorted(set(ext.scene)) for s in SENSORS}
    meta = {s: [items.meta[(sc, s, "gt", "B")] for sc in scenes[s]] for s in SENSORS}
    sens = np.concatenate([[s] * len(scenes[s]) for s in SENSORS])
    cat = np.concatenate([[m["category"] for m in meta[s]] for s in SENSORS])
    true = np.concatenate([[m["true"] for m in meta[s]] for s in SENSORS])
    cfg = main_table_configs(items, scenes)
    sc = Scorer(sens, cat, true, B)
    for k, v in cfg.items():
        sc.add(k, v)
    printed = parse_main_table(doc_text)
    detail, miss, bad_pt, bad_ci, n_pt, n_ci = [], [], 0, 0, 0, 0
    for label, p in printed.items():
        if label not in cfg:
            miss.append(label)
            continue
        s = sc.summary(label)
        dp, db = sc.delta(label, "plane/stock"), sc.delta(label, "blend/w0.75")
        pt = [(s["median_ip"], p["ip"][0]), (s["median_v3b"], p["v3b"][0]), (s["score"], p["score"][0]), (s["signed_ip"], p["signed"][0]), (s["signed_v3b"], p["signed"][1]),
              (s["p90_ip"], p["p90"][0]), (s["p90_v3b"], p["p90"][1]), (dp[0], p["d_plane"][0]), (db[0], p["d_bl"][0])]
        ci = [(s["lo_ip"], p["ip"][1]), (s["hi_ip"], p["ip"][2]), (s["lo_v3b"], p["v3b"][1]), (s["hi_v3b"], p["v3b"][2]), (s["score_lo"], p["score"][1]), (s["score_hi"], p["score"][2]),
              (dp[1], p["d_plane"][1]), (dp[2], p["d_plane"][2]), (db[1], p["d_bl"][1]), (db[2], p["d_bl"][2])]
        ok_pt = [_same1(x, y) for x, y in pt]
        ok_ci = [_same1(x, y) for x, y in ci]
        n_pt += len(pt)
        n_ci += len(ci)
        bad_pt += ok_pt.count(False)
        bad_ci += ok_ci.count(False)
        detail.append(dict(label=label, point_ok=all(ok_pt), interval_ok=all(ok_ci), n_point_bad=ok_pt.count(False), n_interval_bad=ok_ci.count(False),
                           mine=f"score {f1(s['score'])} ip {f1(s['median_ip'])} v3b {f1(s['median_v3b'])}", printed=f"score {p['score'][0]} ip {p['ip'][0]} v3b {p['v3b'][0]}"))
    # q2_tables.csv: full precision, every row the ceiling file lets us compute
    q2_detail, worst_pt, worst_ci, n_rows = [], 0.0, 0.0, 0
    keys = sorted({(r["masks"], r["rung"], r["set"], r["pop"]) for r in q2_rows})
    for (masks, rung, st, pop) in keys:
        scenes_all = sorted(set(ext.scene))
        ms = {s: [ceil.meta[(sc_, s, masks, rung)] for sc_ in scenes_all] for s in SENSORS}
        flag = np.concatenate([[m["flagged"] for m in ms[s]] for s in SENSORS])
        tr = np.concatenate([[m["true"] for m in ms[s]] for s in SENSORS])
        ct = np.concatenate([[m["category"] for m in ms[s]] for s in SENSORS])
        sn = np.concatenate([[s] * len(scenes_all) for s in SENSORS])
        mask = np.ones(len(tr), bool)
        if st == "without6":
            mask &= ~flag
        if pop == "ge20":
            mask &= tr >= SMALL_ML
        sc2 = Scorer(sn[mask], ct[mask], tr[mask], B)
        arms = sorted({r["config"] for r in q2_rows if (r["masks"], r["rung"], r["set"], r["pop"]) == (masks, rung, st, pop)})
        for arm in arms:
            parts = [ceil.arm(arm, masks, rung, s, scenes_all) for s in SENSORS]
            if any(p is None for p in parts):
                continue
            sc2.add(arm, np.concatenate(parts)[mask])
        for r in q2_rows:
            if (r["masks"], r["rung"], r["set"], r["pop"]) != (masks, rung, st, pop) or r["config"] not in sc2.vols:
                continue
            s = sc2.summary(r["config"])
            dp, db = sc2.delta(r["config"], "plane|stock"), sc2.delta(r["config"], "blend|w0.75")
            pts = [("median_ip", s["median_ip"]), ("signed_ip", s["signed_ip"]), ("p90_ip", s["p90_ip"]), ("median_v3b", s["median_v3b"]), ("signed_v3b", s["signed_v3b"]), ("p90_v3b", s["p90_v3b"]),
                   ("score", s["score"]), ("d_plane", dp[0]), ("d_bl75", db[0])]
            cis = [("lo_ip", s["lo_ip"]), ("hi_ip", s["hi_ip"]), ("lo_v3b", s["lo_v3b"]), ("hi_v3b", s["hi_v3b"]), ("score_lo", s["score_lo"]), ("score_hi", s["score_hi"]),
                   ("d_plane_lo", dp[1]), ("d_plane_hi", dp[2]), ("d_bl75_lo", db[1]), ("d_bl75_hi", db[2])]
            wp = max(abs(v - float(r[k])) for k, v in pts)
            wc = max(abs(v - float(r[k])) for k, v in cis)
            worst_pt, worst_ci, n_rows = max(worst_pt, wp), max(worst_ci, wc), n_rows + 1
            if int(r["n_items"]) != s["n_ip"] or int(r["n_items"]) != s["n_v3b"]:
                worst_pt = max(worst_pt, 1e9)
            q2_detail.append(dict(masks=masks, rung=rung, set=st, pop=pop, config=r["config"], max_abs_diff_points=wp, max_abs_diff_intervals=wc))
    passed_table = bad_pt == 0 and len(detail) > 0
    return dict(gate="3 the reference lines reproduce the printed table 3.3 and q2_tables.csv", table_3_3=dict(rows_compared=len(detail), rows_not_computed=miss, point_values_compared=n_pt,
                point_values_mismatching=bad_pt, interval_values_compared=n_ci, interval_values_mismatching=bad_ci),
                q2_tables=dict(rows_compared=n_rows, rows_in_file=len(q2_rows), max_abs_diff_points=worst_pt, max_abs_diff_intervals=worst_ci),
                passed=bool(passed_table and n_rows > 0 and worst_pt < 1e-6), intervals_reproduced=bool(bad_ci == 0 and worst_ci < 1e-6), detail=detail, q2_detail=q2_detail)


def gate4(ext):
    """Every constant applied to a scored item comes from the other categories: replacing the rows of a category by garbage changes none of the constants applied to
    its own rows (and does change the constants of other categories: the perturbation is seen).  All contexts, both sensors, the three height fits and E3 (calibration)."""
    n_checks, n_own, n_seen, no_teeth = 0, 0, 0, []
    for (cap, masks, rung) in CONTEXTS:
        for sensor in SENSORS:
            idx = ctx_index(ext, cap, masks, rung, sensor)
            P, M, cats = pick(ext.P, idx), pick(ext.M, idx), ext.category[idx]
            for est in ("Eh", "Eh_c", "Eh_r", "E3"):
                res = leak_probe(loco_fit, est, P, M, cats)
                n_checks += len(res)
                n_own += sum(1 for own, _ in res.values() if own)
                n_seen += sum(1 for _, seen in res.values() if seen)
                if not any(seen for _, seen in res.values()):
                    no_teeth.append(f"{cap} {masks} {rung} {sensor} {est}")
    return dict(gate="4 every fitted constant of a scored item comes from the other categories", n_checks=n_checks, n_constants_changed_by_own_category=n_own, n_perturbations_seen_elsewhere=n_seen,
                combinations_where_no_planted_effect_was_seen_elsewhere=no_teeth,
                note=("passes if no constant applied to a category depends on its own rows (0 changes) and the probe has teeth for every context, sensor and estimator (a planted effect reached the "
                      "other categories' constants at least once in each); a planted effect can fail to cross a median (a one-row category whose ratio is an outlier), so not every single one is seen; "
                      "the probe's power against a fit that does include the scored category is shown by a unit test"),
                passed=bool(n_own == 0 and not no_teeth))


PLANTS = (dict(Ph=3.0, Mh=1 / 3.0, PL=0.5, PW=2.0), dict(Ph=0.7, Mh=1.4, PL=2.0, PW=0.5))      # two planted category effects, in opposite directions


def leak_probe(fit_fn, est, P, M, cats):
    """For every category c: replace its rows by planted garbage (both directions of PLANTS) and refit.  Returns {c: (own, seen)}: own = a constant applied to c's own rows
    moved (a leak), seen = a constant applied to another category moved (the probe sees the planted effect)."""
    cats = np.asarray(cats).astype(str)
    base = fit_fn(est, P, M, cats)
    out = {}
    for c in sorted(set(cats.tolist())):
        te = cats == c
        own, seen = False, False
        for pl in PLANTS:
            P2, M2 = {k: v.copy() for k, v in P.items()}, {k: v.copy() for k, v in M.items()}
            P2["h"][te] *= pl["Ph"]
            M2["h"][te] *= pl["Mh"]
            P2["L"][te] *= pl["PL"]
            P2["W"][te] *= pl["PW"]
            other = fit_fn(est, P2, M2, cats)
            own |= any(not np.array_equal(base[k][te], other[k][te], equal_nan=True) for k in ("m", "a", "b"))
            seen |= any(not np.array_equal(base[k][~te], other[k][~te], equal_nan=True) for k in ("m", "a", "b"))
        out[c] = (own, seen)
    return out


# ------------------------------------------------------------------------------------------------ markdown
MAIN_HEADER = ("| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |\n"
               "|---|---|---|---|---|---|---|---|")


def md_main_row(label, c):
    return (f"| {label} | {fci(c['median_ip'], c['lo_ip'], c['hi_ip'])} | {fci(c['median_v3b'], c['lo_v3b'], c['hi_v3b'])} | {fci(c['score'], c['score_lo'], c['score_hi'])} | "
            f"{f1(c['signed_ip'])} / {f1(c['signed_v3b'])} | {f1(c['p90_ip'])} / {f1(c['p90_v3b'])} | {fci(c['d_plane'], c['d_plane_lo'], c['d_plane_hi'])} | {fci(c['d_bl'], c['d_bl_lo'], c['d_bl_hi'])} |")


def pick_cells(cells, ctx, st="all46", pop="all"):
    return {c["config"]: c for c in cells if (c["capture"], c["masks"], c["rung"]) == tuple(ctx) and c["set"] == st and c["pop"] == pop}


def md_table(header, rows):
    return "| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n" + "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in rows)


REF_ORDER = ("ref:plane|stock", "ref:blend|w0.75", "ref:stock|stock", "ref:S_raw", "ref:S_ext", "ref:S_fuse", "ref:S_mid", "ref:S_hid", "ref:O_ext", "ref:SAM|aligned", "ref:SAMbest|aligned",
             "ref:SAM8|aligned")
QB_LABEL = {"E0": "E0 = sqrt(rh rL) (midterm)", "EL": "EL = rL", "ELW": "ELW = sqrt(rL rW)", "E3": "E3 = (rh rL rW)^(1/3)", "Eh": "Eh (Theil-Sen line)", "Eh_c": "Eh_c (constant offset)",
            "Eh_r": "Eh_r (ratio)"}


def md_qb(cells, ctx, st="all46", pop="all", refs=True):
    cs = pick_cells(cells, ctx, st, pop)
    rows = [md_main_row(r.replace("ref:", "ref "), cs[r]) for r in REF_ORDER if refs and r in cs and r in ("ref:plane|stock", "ref:blend|w0.75", "ref:stock|stock", "ref:S_ext", "ref:O_ext")]
    for e in EST_ALL:
        for v in ("raw", "cal"):
            rows.append(md_main_row(f"{QB_LABEL[e]} {v}", cs[f"{e}|{v}"]))
    return MAIN_HEADER + "\n" + "\n".join(rows)


def md_qc(cells, ctx, arm, st="all46", pop="all"):
    cs = pick_cells(cells, ctx, st, pop)
    rows = [md_main_row(r.replace("ref:", "ref "), cs[r]) for r in REF_ORDER if r in cs]
    tag = " (approximate)" if arm == "S_fuse" else ""
    for blend in (False, True):
        for rep in QC_REPS:
            for var in ("raw", "cal"):
                name = qc_name(arm, rep, var, blend)
                label = (f"{arm} unrepaired" if (rep, var) == ("E0", "raw") else f"{arm}_new[{rep} {var}]{tag}") + (" / w0.75" if blend else "")
                rows.append(md_main_row(label, cs[name]))
    return MAIN_HEADER + "\n" + "\n".join(rows)


# ------------------------------------------------------------------------------------------------ main
def load_inputs(inp):
    inp = Path(inp)
    for f in INPUT_FILES.values():
        if not (inp / f).exists():
            raise FileNotFoundError(inp / f)
    return {k: read_csv(inp / f) for k, f in INPUT_FILES.items()}


def inputs_record(inp, doc, out):
    rec = dict(source_commit="505ec6de7e247c18739272a5e4af80783d57dbc4", source_branch="worktree-state-of-work-and-fixes", files={})
    for k, f in INPUT_FILES.items():
        p = Path(inp) / f
        rec["files"][f] = dict(sha256=sha256_file(p), bytes=p.stat().st_size, rows=len(read_csv(p)))
    rec["doc_S3D_EASY_md"] = dict(path=str(doc), sha256=sha256_file(doc), note="the planner's export (618 lines) = lines 1 to 618 of docs/S3D_EASY.md at the pinned commit (a diff showed only the deletion of the later lines); only table 3.3 is parsed")
    Path(out, "inputs.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default="/home/nate/data/foodseg_par/recon/r1/in")
    ap.add_argument("--doc", default="/home/nate/data/foodseg_par/recon/main_docs/S3D_EASY.md")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "results" / "par_recon" / "r1"))
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    data = load_inputs(a.inputs)
    inputs_record(a.inputs, a.doc, out)
    ext = Ext(data["extent_rows"])
    items, ceil = Items(data["s3deasy_item_rows"]), Items(data["ceil_item_rows"])
    doc_text = Path(a.doc).read_text()
    g = [gate1(ext, items), gate2(ext, data["doc_extent"]), gate3(items, ceil, data["q2_tables"], doc_text, ext, a.B), gate4(ext)]
    allp = all(x["passed"] for x in g)
    (out / "gates.json").write_text(json.dumps(dict(all_pass=allp, B=a.B, seed=SEED, gates=g), indent=1, default=float) + "\n")
    write_csv(out / "reproduce_main.csv", g[2]["detail"], ("label", "point_ok", "interval_ok", "n_point_bad", "n_interval_bad", "mine", "printed"))
    write_csv(out / "reproduce_q2.csv", g[2]["q2_detail"], ("masks", "rung", "set", "pop", "config", "max_abs_diff_points", "max_abs_diff_intervals"))
    print("gates:", [(x["gate"][:2], x["passed"]) for x in g], flush=True)
    if not allp:
        print("A GATE FAILED: stopping before any table (gates.json holds the detail)", file=sys.stderr)
        return 2
    qa = qa_analysis(ext, a.B)
    write_csv(out / "qa_lines.csv", qa[0], list(qa[0][0]))
    write_csv(out / "qa_cov.csv", qa[1], list(qa[1][0]))
    write_csv(out / "qa_terc.csv", qa[2], list(qa[2][0]))
    write_csv(out / "qa_paired.csv", qa[3], list(qa[3][0]))
    cells, long_rows, consts, factors, ident = [], [], [], [], {}
    for (cap, masks, rung) in CONTEXTS:
        ctx = context_matrix(ext, items, ceil, cap, masks, rung)
        cells += cells_for_context(ctx, a.B)
        long_rows += items_long_rows(ctx)
        consts += ctx["consts"]
        factors += ctx["factors"]
        ident.update({f"{cap}|{masks}|{rung}|{k}": v for k, v in ctx["ident"].items()})
        print("context done", cap, masks, rung, flush=True)
    write_csv(out / "cells.csv", cells, CELL_COLS)
    write_csv(out / "items_long.csv", long_rows, ITEM_LONG_COLS)
    write_csv(out / "qb_constants.csv", consts, ("capture", "masks", "rung", "sensor", "scene", "category", "est", "a_mm", "b", "m_cal", "s_cubed"))
    write_csv(out / "qc_factors.csv", factors, ("capture", "masks", "rung", "sensor", "scene", "category", "rep", "a_mm", "b", "m_cal", "factor_raw", "factor_cal"))
    plc = read_csv(Path(a.inputs) / INPUT_FILES["placement_rows"])
    q2m, q2i, q2c = qc2_analysis(ext, plc, a.B)
    write_csv(out / "qc2_meshes.csv", q2m, list(q2m[0]))
    write_csv(out / "qc2_items.csv", q2i, list(q2i[0]))
    write_csv(out / "qc2_cells.csv", q2c, list(q2c[0]))
    qdr, qdc = qd_analysis(ext, items, a.B)
    write_csv(out / "qd_items.csv", qdr, list(qdr[0]))
    write_csv(out / "qd_cells.csv", qdc, list(qdc[0]))
    rule = rule_of_08(cells)
    rule["qc_factor_identity_max_rel"] = ident
    (out / "rule08.json").write_text(json.dumps(rule, indent=1, default=float) + "\n")
    (out / "tables.md").write_text(build_tables_md(cells, qa, q2c, q2i, qdc, rule, g, a.B))
    print("done; rule of 0.8: stage 2 opened =", rule["stage2_opened"], flush=True)
    return 0


def build_tables_md(cells, qa, q2c, q2i, qdc, rule, gates, B):
    lines, cov, terc, paired = qa
    L = [f"<!-- generated by pipeline/eval/par_recon_extent.py; B = {B}, seed {SEED}; every number below is computed from the committed rows of MAIN's commit 505ec6de -->", ""]
    ctxname = lambda r: f"{r['capture']} {r['masks']} {r['rung']} {r['sensor']}"
    for q, nm in (("h", "height"), ("L", "long extent"), ("W", "short extent")):
        L += [f"### QA1-{q}: the {nm}: scan extent P against true-shape extent M, line P = a + b M (Theil-Sen, mm), the deficit, and three descriptions compared by leave-one-category-out", ""]
        rows = []
        for r in lines:
            if r["extent"] != q:
                continue
            rows.append([ctxname(r), r["n"], f1(r["med_M_mm"]), f1(r["med_deficit_mm"], 2), f1(r["med_ratio"], 3), fci(r["a_mm"], r["a_lo"], r["a_hi"], 2), fci(r["b"], r["b_lo"], r["b_hi"], 3),
                         f"{f1(r['loco_rel_pct_const'], 2)} / {f1(r['loco_rel_pct_ratio'], 2)} / {f1(r['loco_rel_pct_line'], 2)}", r["better"],
                         fci(r["d_const_minus_ratio"], r["d_const_minus_ratio_lo"], r["d_const_minus_ratio_hi"], 2)])
        L += [md_table(["context", "n", "median M (mm)", "median M - P (mm)", "median P / M", "a (mm) [95 %]", "b [95 %]", "LOCO median abs residual / M, % (const / ratio / line)", "lowest", "const minus ratio (points) [95 %]"], rows), ""]
    L += ["### QA2: rank correlation (Spearman) of the height ratio P / M (and of the deficit M - P in mm) with item covariates, interval from the category bootstrap of the fixed ranks", ""]
    names = [n for n, _ in COVARS]
    for key, ttl in (("rho_ratio", "ratio P / M"), ("rho_deficit", "deficit M - P (mm)")):
        rows = []
        for ctx in sorted({(r["capture"], r["masks"], r["rung"], r["sensor"]) for r in cov}):
            cs = {r["covariate"]: r for r in cov if (r["capture"], r["masks"], r["rung"], r["sensor"]) == ctx}
            rows.append([" ".join(ctx)] + [fci(cs[n][key], cs[n][key + "_lo"], cs[n][key + "_hi"], 2) for n in names])
        L += [f"Outcome: {ttl}", "", md_table(["context"] + names, rows), ""]
    L += ["### QA3: thirds of the 46 items (equal counts) by hM, convexity and coverage: median deficit (mm) and ratio, capture T0, true masks, rung B", ""]
    rows = []
    for r in terc:
        if (r["capture"], r["masks"], r["rung"]) == MAIN_CTX:
            rows.append([r["sensor"], r["covariate"], r["third"], r["n"], f"{f1(r['x_min'], 2)} to {f1(r['x_max'], 2)}", f1(r["med_deficit_mm"], 2), f1(r["med_ratio"], 3)])
    L += [md_table(["sensor", "covariate", "third", "n", "range of covariate", "median M - P (mm)", "median P / M"], rows), ""]
    L += ["### QA4: paired contrasts (per item; median of the paired difference with the category interval); side a minus side b", ""]
    rows = []
    for r in paired:
        rows.append([r["contrast"], f"{r['side_a']} vs {r['side_b']} ({r['common']})", r["sensor"], r["extent"], r["n"], f"{f1(r['med_deficit_mm_a'], 2)} / {f1(r['med_deficit_mm_b'], 2)}",
                     fci(r["deficit_mm_a_minus_b"], r["deficit_mm_a_minus_b_lo"], r["deficit_mm_a_minus_b_hi"], 2), f"{f1(r['med_ratio_a'], 3)} / {f1(r['med_ratio_b'], 3)}",
                     fci(r["ratio_a_minus_b"], r["ratio_a_minus_b_lo"], r["ratio_a_minus_b_hi"], 3)])
    L += [md_table(["contrast", "sides", "sensor", "extent", "n", "median deficit mm a / b", "paired difference of deficit, mm [95 %]", "median ratio a / b", "paired difference of ratio [95 %]"], rows), ""]
    L += ["### QB1: the true shape through each closed-form scale, volume = true volume x s^3, all LOCO (capture T0, true masks, rung B, all 46 items)", "", md_qb(cells, MAIN_CTX), ""]
    L += ["### QB2: the same, the 37 items of 20 mL and above", "", md_qb(cells, MAIN_CTX, pop="ge20"), ""]
    L += ["### QB3: the same without the six flagged scenes (read-out)", "", md_qb(cells, MAIN_CTX, st="without6"), ""]
    for ctx in (("T0", "gt", "NP"), ("T0", "sam", "B"), ("T6", "gt", "B"), ("T6", "gt", "NP")):
        L += [f"### QB4: context {' '.join(ctx)}, all 46 items" + (" (no MAIN reference rows at capture T6: no paired differences)" if ctx[0] == "T6" else ""), "", md_qb(cells, ctx), ""]
    for arm in ("S_ext", "S_fuse"):
        L += [f"### QC1-{arm}: {arm} under the scan-side repairs, alone and blended at 0.75 with plane closing (capture T0, true masks, rung B, all 46 items)" +
              ("; S_fuse_new is APPROXIMATE (the fusion grid is not rescaled)" if arm == "S_fuse" else ""), "", md_qc(cells, MAIN_CTX, arm), ""]
    for ctx in (("T0", "gt", "NP"), ("T0", "sam", "B")):
        for arm in ("S_ext", "S_fuse"):
            L += [f"### QC3: {arm}, context {' '.join(ctx)}, all 46 items", "", md_qc(cells, ctx, arm), ""]
    for pop in ("ge20",):
        for arm in ("S_ext", "S_fuse"):
            L += [f"### QC4: {arm}, true masks, rung B, the 37 items of 20 mL and above", "", md_qc(cells, MAIN_CTX, arm, pop=pop), ""]
    rows = []
    for c in q2c:
        rows.append([c["masks"], c["sensor"], c["n_meshes"], c["n_items"], f"{f1(c['mesh_p10'], 3)} / {f1(c['mesh_p25'], 3)} / {f1(c['mesh_p50'], 3)} / {f1(c['mesh_p75'], 3)} / {f1(c['mesh_p90'], 3)}",
                     f1(c["mesh_cube_median_pct"]), fci(c["oracle_over_extent_median"], c["oracle_over_extent_lo"], c["oracle_over_extent_hi"], 3),
                     fci(c["inv_s_ext_true_median"], c["inv_s_ext_true_lo"], c["inv_s_ext_true_hi"], 3), fci(c["q_mesh_side_median"], c["q_mesh_side_lo"], c["q_mesh_side_hi"], 3),
                     f"{f1(c['q_mesh_side_p25'], 3)} to {f1(c['q_mesh_side_p75'], 3)}", fci(c["mu_ext_over_true_median"], c["mu_ext_over_true_lo"], c["mu_ext_over_true_hi"], 3)])
    L += ["### QC2: per SAM 3D mesh (midterm placement e0): oracle similarity scale / extent-step scale; per item against the true shape through the same step", "",
          md_table(["masks", "sensor", "meshes", "items", "mesh level p10 / p25 / p50 / p75 / p90 of s_o / s_m", "cube of the median, %", "item medians: s_o / s_m [95 %]", "1 / s_ext of the true shape [95 %]",
                    "q = (s_o / s_m) x s_ext_true [95 %]", "q: p25 to p75 over items", "mu = ext_scale_rel / s_ext_true [95 %]"], rows), ""]
    rows = []
    for c in qdc:
        rows.append([c["masks"] + " " + c["rung"], c["sensor"], c["group"], c["n"], fci(c["median"], c["lo"], c["hi"], 3), f"{f1(c['p10'], 3)} to {f1(c['p90'], 3)}", f1(c["share_above_1"], 2)])
    L += ["### QD1: S_fuse / S_ext per item", "", md_table(["context", "sensor", "group", "n", "median ratio [95 %]", "p10 to p90", "share of items above 1"], rows), ""]
    rows = []
    cs = pick_cells(cells, MAIN_CTX)
    for rep in QC_REPS:
        for var in ("raw", "cal"):
            e, f = cs[qc_name("S_ext", rep, var)], cs[qc_name("S_fuse", rep, var)]
            eb, fb = cs[qc_name("S_ext", rep, var, True)], cs[qc_name("S_fuse", rep, var, True)]
            rows.append([f"{rep} {var}", fci(e["score"], e["score_lo"], e["score_hi"]), fci(f["score"], f["score_lo"], f["score_hi"]), fci(f["d_vs_ext"], f["d_vs_ext_lo"], f["d_vs_ext_hi"]),
                         f"{f1(e['signed_ip'])} / {f1(e['signed_v3b'])}", f"{f1(f['signed_ip'])} / {f1(f['signed_v3b'])}", fci(eb["score"], eb["score_lo"], eb["score_hi"]),
                         fci(fb["score"], fb["score_lo"], fb["score_hi"]), fci(fb["d_vs_ext"], fb["d_vs_ext_lo"], fb["d_vs_ext_hi"])])
    L += ["### QD2: scores of S_ext and S_fuse before (E0 raw) and after the same repair (capture T0, true masks, rung B; S_fuse_new approximate); S_fuse minus S_ext paired on the same draws", "",
          md_table(["repair", "S_ext score [95 %]", "S_fuse score [95 %]", "S_fuse minus S_ext [95 %]", "S_ext signed ip / v3b", "S_fuse signed ip / v3b", "S_ext / w0.75 [95 %]", "S_fuse / w0.75 [95 %]",
                    "blend of S_fuse minus blend of S_ext [95 %]"], rows), ""]
    L += ["### The rule of 0.8", "", "```", json.dumps(rule, indent=1, default=float), "```", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
