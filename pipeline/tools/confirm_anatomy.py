#!/usr/bin/env python3
"""EXPLORATORY, POST HOC, NOT PRE-REGISTERED: anatomy of the sealed CONFIRM result (docs/CONFIRM_ANATOMY.md).

    python3 -I pipeline/tools/confirm_anatomy.py [--repo REPO] [--out results/confirm_anatomy] [--boot 10000]

Reads only committed tables (results/confirm/{main,v3b_nom,v3b_high}/rows_*.csv, results/frozen/{val,dev}/rows_*.csv and kcal_inputs.csv,
results/confirmcap/confirmcap_summary.json, results/valcap/scene_table.tsv, scripts/bouchet/segbench/plan.json) and writes ONLY under --out
(refused if --out is inside results/confirm/).  No model call, no image, no cluster.  numpy and the standard library only.

Every table written carries the column ``label`` = "exploratory, post hoc, not pre-registered"; nothing here is a verdict or a re-labelling of a
registered hypothesis.  Intervals: scene-clustered percentile bootstrap exactly as `eval.frozen_score.boot1 / boot2` (B = 10 000, default_rng(0)
afresh for each statistic, scenes drawn with replacement with all their items, 2.5 / 97.5 percentiles), vectorised: the draws of the scorer's
per-replicate loop and of one bulk call are the same stream (checked in pipeline/tests/test_confirm_anatomy.py, which also reproduces the published
intervals of results/confirm/main/summary.json).  Where a set is sliced, every cell with an interval is logged in slice_log.csv and counted.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

LABEL = "exploratory, post hoc, not pre-registered"
B_DEFAULT = 10000
CFG = {"B": B_DEFAULT}
SIZE_EDGES = (10.0, 20.0, 40.0, 80.0)
SIZE_LABELS = ("<10 mL", "10-20 mL", "20-40 mL", "40-80 mL", ">=80 mL")
SETKEYS = ("sealed", "val", "dev")
SET_ROOTS = {"sealed": "results/confirm/main", "val": "results/frozen/val", "dev": "results/frozen/dev"}
SLICE_LOG: list[dict] = []


# ------------------------------------------------------------------------------------------------------------------ bootstrap engine
def _b(B):
    return CFG["B"] if B is None else B


@lru_cache(maxsize=6)
def _counts(G: int, B: int) -> np.ndarray:
    """(B, G) multiplicities of the scene draws.  The scorer draws default_rng(0).integers(0, G, G) once per replicate; one bulk call is the same stream."""
    rng = np.random.default_rng(0)
    draws = rng.integers(0, G, size=(B, G))
    flat = (draws + (np.arange(B) * G)[:, None]).ravel()
    return np.bincount(flat, minlength=B * G).reshape(B, G).astype(np.int32)


def _group_index(labels) -> tuple[int, np.ndarray]:
    u, gi = np.unique(np.asarray(labels, dtype=object), return_inverse=True)
    return len(u), gi


def _median_counts(xs: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Median of the multiset (sorted values xs, integer multiplicities W[b]) = np.median of the concatenated sample, per replicate."""
    cum = np.cumsum(W, axis=1)
    tot = cum[:, -1]
    lo, hi = (tot - 1) // 2, tot // 2
    return 0.5 * (xs[(cum > lo[:, None]).argmax(axis=1)] + xs[(cum > hi[:, None]).argmax(axis=1)])


def _wmedian(xs: np.ndarray, Wf: np.ndarray) -> np.ndarray:
    """Weighted median, linear interpolation of the mid-point cumulative weight at 0.5 (equals np.median for equal weights without ties in the weights)."""
    cum = np.cumsum(Wf, axis=1)
    mid = (cum - 0.5 * Wf) / cum[:, -1:]
    idx = (mid >= 0.5).argmax(axis=1)
    rows = np.arange(len(idx))
    i0 = np.maximum(idx - 1, 0)
    m0, m1 = mid[rows, i0], mid[rows, idx]
    t = np.where(idx > 0, np.clip((0.5 - m0) / np.where(m1 > m0, m1 - m0, 1.0), 0.0, 1.0), 0.0)
    return xs[i0] + t * (xs[idx] - xs[i0])


def _draws(x, gi, G, stat, w=None, B=None):
    B = _b(B)
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    xs = x[order]
    W = _counts(G, B)[:, gi[order]]
    if w is None:
        if stat == "median":
            return float(np.median(x)), _median_counts(xs, W)
        return float(x.mean()), (W @ xs) / W.sum(axis=1)
    ws = np.asarray(w, float)[order]
    Wf = W * ws[None, :]
    if stat == "median":
        return float(_wmedian(xs, ws[None, :])[0]), _wmedian(xs, Wf)
    return float((ws * xs).sum() / ws.sum()), (Wf @ xs) / Wf.sum(axis=1)


def boot_ci(x, labels, stat="median", w=None, B=None) -> tuple[float, float, float]:
    """(point, 2.5 %, 97.5 %), scene-clustered (labels = the scene of each unit); w = fixed unit weights (re-weighted statistic)."""
    x = np.asarray(x, float)
    if not len(x):
        return (float("nan"),) * 3
    G, gi = _group_index(labels)
    pt, d = _draws(x, gi, G, stat, w, B)
    return pt, float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))


def boot_diff_ci(a, b, labels, stat="median", B=None) -> tuple[float, float, float]:
    """stat(a) - stat(b) over the same units, both resampled jointly by scene (the scorer's boot2 without its p-value: none is reported here)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a):
        return (float("nan"),) * 3
    G, gi = _group_index(labels)
    pa, da = _draws(a, gi, G, stat, None, B)
    pb, db = _draws(b, gi, G, stat, None, B)
    d = da - db
    return pa - pb, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_slope_ci(x, y, labels, B=None) -> tuple[float, float, float]:
    """OLS slope of y on x with the same scene-clustered resampling."""
    B = _b(B)
    x, y = np.asarray(x, float), np.asarray(y, float)
    G, gi = _group_index(labels)
    W = _counts(G, B)[:, gi].astype(float)
    sw = W.sum(axis=1)
    mx, my = (W @ x) / sw, (W @ y) / sw
    sl = ((W @ (x * y)) / sw - mx * my) / ((W @ (x * x)) / sw - mx * mx)
    px, py = x.mean(), y.mean()
    pt = float(((x * y).mean() - px * py) / ((x * x).mean() - px * px))
    return pt, float(np.percentile(sl, 2.5)), float(np.percentile(sl, 97.5))


# ------------------------------------------------------------------------------------------------------------------ loading
def read_csv(path: Path, delimiter: str = ",") -> list[dict]:
    csv.field_size_limit(10**9)
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter=delimiter))


def _num(x) -> float:
    return float("nan") if x in ("", None, "None", "nan") else float(x)


def _flag(x) -> float:
    if x in ("True", "1", 1, True):
        return 1.0
    if x in ("False", "0", 0, False):
        return 0.0
    return float("nan")


class RowSet:
    """Item and scene rows of one root as numpy arrays per arm, items sorted by (scene, gid) and scenes by scene as in `eval.frozen_score.Rows`."""

    def __init__(self, name: str, items: list[dict], scenes: list[dict]):
        self.name = name
        self.arms = sorted({r["arm"] for r in items})
        self.I: dict[str, dict] = {}
        self.S: dict[str, dict] = {}
        self.pi: dict[str, np.ndarray] = {}
        for arm in self.arms:
            ir = sorted((r for r in items if r["arm"] == arm), key=lambda r: (r["scene"], int(r["gid"])))
            sr = sorted((r for r in scenes if r["arm"] == arm), key=lambda r: r["scene"])
            col = lambda rows, k, f=_num: np.array([f(r.get(k, "")) for r in rows])          # noqa: E731
            sob = lambda rows, k: np.array([r.get(k) or "" for r in rows], dtype=object)       # noqa: E731
            self.I[arm] = {
                "scene": sob(ir, "scene"), "gid": col(ir, "gid", int), "name": sob(ir, "true_name"),
                "family": np.array([r["family"] or r["true_name"] for r in ir], dtype=object), "recipe": sob(ir, "recipe"), "vsrc": sob(ir, "volume_source"),
                "V_g": col(ir, "V_g"), "V_hat": col(ir, "V_hat"), "ape": col(ir, "ape"), "signed": col(ir, "signed"), "found": col(ir, "found", _flag),
                "exact": col(ir, "exact", _flag), "price": col(ir, "price", _flag), "true_kcal": col(ir, "true_kcal"), "pred_kcal": col(ir, "pred_kcal"),
                "convex": col(ir, "convex", _flag), "convexity": col(ir, "convexity"), "oldpool": col(ir, "mesh_in_old_pool", _flag), "fresh": col(ir, "family_fresh", _flag)}
            carve = col(sr, "carve_used", _flag)
            self.S[arm] = {
                "scene": sob(sr, "scene"), "n_scored": col(sr, "n_scored"), "extras": col(sr, "extras"), "extra_vol_share": col(sr, "extra_vol_share"),
                "missed_share": col(sr, "missed_share"), "tot_k_ape": col(sr, "tot_k_ape"), "tot_k_sgn": col(sr, "tot_k_sgn"), "kcal_pop": col(sr, "kcal_pop", _flag),
                "path": np.array(["" if np.isnan(c) else ("carve" if c > 0.5 else "plane") for c in carve], dtype=object),
                "refine": np.array([{"refine": "accepted", "refused": "refused"}.get(r.get("refine_mode") or "", "") for r in sr], dtype=object)}
            sidx = {s: i for i, s in enumerate(self.S[arm]["scene"])}
            self.pi[arm] = np.array([sidx[s] for s in self.I[arm]["scene"]])

    def aligned(self, other: "RowSet", a: str, b: str) -> None:
        for x, y in ((self.I[a], other.I[b]), (self.S[a], other.S[b])):
            assert np.array_equal(x["scene"], y["scene"]), "scenes differ"
        assert np.array_equal(self.I[a]["gid"], other.I[b]["gid"]) and np.allclose(self.I[a]["V_g"], other.I[b]["V_g"]), "items differ"


def load_rowset(repo: Path, rel: str, name: str) -> RowSet:
    return RowSet(name, read_csv(repo / rel / "rows_items.csv"), read_csv(repo / rel / "rows_scenes.csv"))


def load_meta(repo: Path) -> dict[str, dict]:
    meta: dict[str, dict] = {k: {} for k in SETKEYS}
    for sid, r in json.load(open(repo / "results/confirmcap/confirmcap_summary.json"))["scenes"].items():
        meta["sealed"][sid] = {"layout": r.get("layout"), "stratum": r.get("stratum")}
    for r in read_csv(repo / "results/valcap/scene_table.tsv", "\t"):
        meta["val"][r["scene"]] = {"layout": r.get("layout"), "stratum": r.get("stratum")}
    for sid, r in json.load(open(repo / "scripts/bouchet/segbench/plan.json"))["scenes"].items():
        meta["dev"][sid] = {"layout": None, "stratum": r.get("stratum")}
    return meta


# ------------------------------------------------------------------------------------------------------------------ table output
class Tables:
    def __init__(self, out: Path):
        self.out = out
        self.md: list[str] = [f"# Tables of the exploratory anatomy of the sealed CONFIRM result\n\nEvery table below is {LABEL}. "
                              "Intervals are 95 % scene-clustered percentile bootstraps (B = 10 000) as in the frozen scorer; `[a, b]` after a value is that interval.\n"]
        self.names: list[str] = []

    def add(self, name: str, caption: str, rows: list[dict], dec: dict | None = None) -> None:
        dec = dec or {}
        fields: list[str] = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        with open(self.out / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["label"] + fields)
            w.writeheader()
            for r in rows:
                w.writerow({"label": LABEL, **{k: ("" if (isinstance(v, float) and np.isnan(v)) else (round(v, 6) if isinstance(v, float) else v)) for k, v in r.items()}})
        base = [f for f in fields if not ((f.endswith("_lo") or f.endswith("_hi")) and f[:-3] in fields)]

        def fmt(v, k):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                return "n/a"
            return f"{v:.{dec.get(k, 1)}f}" if isinstance(v, (float, np.floating)) else str(v)

        def cell(r, k):
            if f"{k}_lo" in fields and f"{k}_hi" in fields and r.get(f"{k}_lo") is not None and not (isinstance(r.get(k), float) and np.isnan(r.get(k))):
                return f"{fmt(r.get(k), k)} [{fmt(r.get(k + '_lo'), k)}, {fmt(r.get(k + '_hi'), k)}]"
            return fmt(r.get(k), k)

        self.md += [f"\n## {name}\n", f"*{LABEL}.* {caption}\n", "| " + " | ".join(base) + " |", "|" + "---|" * len(base)]
        for r in rows:
            self.md.append("| " + " | ".join(cell(r, k) for k in base) + " |")
        self.names.append(name)

    def close(self) -> None:
        (self.out / "tables.md").write_text("\n".join(self.md) + "\n")


def log_slice(table: str, stratifier: str, level: str, n_items: int, n_scenes: int) -> None:
    SLICE_LOG.append({"label": LABEL, "table": table, "stratifier": stratifier, "level": level, "n_items": n_items, "n_scenes": n_scenes})


def put(r: dict, key: str, t: tuple) -> None:
    r[key], r[key + "_lo"], r[key + "_hi"] = t


# ------------------------------------------------------------------------------------------------------------------ labelers (one label per item)
def lab_all(rs, meta, arm):
    return np.array(["all items"] * len(rs.I[arm]["scene"]), dtype=object)


def lab_convex(rs, meta, arm):
    c = rs.I[arm]["convex"]
    return np.array(["" if np.isnan(x) else ("convex" if x > 0.5 else "concave") for x in c], dtype=object)


def size_index(v) -> np.ndarray:
    return np.searchsorted(np.array(SIZE_EDGES), np.asarray(v, float), side="right")


def lab_size(rs, meta, arm):
    return np.array([SIZE_LABELS[k] for k in size_index(rs.I[arm]["V_g"])], dtype=object)


def lab_recipe(rs, meta, arm):
    return rs.I[arm]["recipe"]


def lab_vsrc(rs, meta, arm):
    return np.array([{"mesh_repaired_meshfix": "repaired mesh", "mesh_weld": "welded mesh"}.get(x, "") for x in rs.I[arm]["vsrc"]], dtype=object)


def lab_oldpool(rs, meta, arm):
    return np.array(["" if np.isnan(x) else ("old-pool mesh" if x > 0.5 else "other mesh") for x in rs.I[arm]["oldpool"]], dtype=object)


def lab_fresh(rs, meta, arm):
    return np.array(["" if np.isnan(x) else ("fresh family" if x > 0.5 else "seen family") for x in rs.I[arm]["fresh"]], dtype=object)


def _scene_attr(rs, arm, vals) -> np.ndarray:
    return np.asarray(vals, dtype=object)[rs.pi[arm]]


def lab_layout(rs, meta, arm):
    m = meta[rs.name]
    return np.array([(m.get(s, {}).get("layout") or "") for s in rs.I[arm]["scene"]], dtype=object)


def lab_stratum(rs, meta, arm):
    m = meta[rs.name]
    return np.array([(m.get(s, {}).get("stratum") or "") for s in rs.I[arm]["scene"]], dtype=object)


def lab_nitems(rs, meta, arm):
    n = rs.S["BASE"]["n_scored"]
    return _scene_attr(rs, arm, ["2-3 items" if k <= 3 else ("4-5 items" if k <= 5 else "6-7 items") for k in n])


def lab_path(rs, meta, arm):
    return _scene_attr(rs, arm, rs.S[arm]["path"])


def lab_refine(rs, meta, arm):
    return _scene_attr(rs, arm, rs.S[arm]["refine"])


STRATS = [("all", lab_all), ("convexity", lab_convex), ("size (true volume)", lab_size), ("recipe", lab_recipe), ("mesh origin", lab_vsrc), ("old-pool mesh", lab_oldpool),
          ("family status", lab_fresh), ("layout", lab_layout), ("stratum", lab_stratum), ("items per plate", lab_nitems), ("estimator path of the arm", lab_path),
          ("pose refinement of the arm", lab_refine)]


# ------------------------------------------------------------------------------------------------------------------ Q1: three sets
def q1_composition(R: dict, meta: dict, tabs: Tables) -> None:
    rows: list[dict] = []

    def add(prop, level, f):
        r = {"property": prop, "level": level}
        for k in SETKEYS:
            v = f(R[k], meta, k)
            if v is None:
                r[f"{k}_n"] = r[f"{k}_share"] = r[f"{k}_value"] = None
            else:
                n, d, val = v
                r[f"{k}_n"], r[f"{k}_share"], r[f"{k}_value"] = n, (100.0 * n / d if (n is not None and d) else None), val
        rows.append(r)

    cnt = lambda rs, mask: (int(mask.sum()), len(mask), None)                       # noqa: E731
    add("plates", "n", lambda rs, m, k: (len(rs.S["BASE"]["scene"]), None, None))
    add("items", "n", lambda rs, m, k: (len(rs.I["BASE"]["scene"]), None, None))
    add("items per plate", "mean", lambda rs, m, k: (None, None, float(rs.S["BASE"]["n_scored"].mean())))
    for lo, hi in ((2, 3), (4, 5), (6, 7)):
        add("items per plate", f"{lo}-{hi} (share of plates)", lambda rs, m, k, lo=lo, hi=hi: cnt(rs, (rs.S["BASE"]["n_scored"] >= lo) & (rs.S["BASE"]["n_scored"] <= hi)))
    for q in (10, 25, 50, 75, 90):
        add("true volume mL", f"p{q}", lambda rs, m, k, q=q: (None, None, float(np.percentile(rs.I["BASE"]["V_g"], q))))
    for i, lab in enumerate(SIZE_LABELS):
        add("size bin (items)", lab, lambda rs, m, k, i=i: cnt(rs, size_index(rs.I["BASE"]["V_g"]) == i))
    add("convexity", "convex items", lambda rs, m, k: cnt(rs, rs.I["BASE"]["convex"] > 0.5))
    add("convexity", "median convexity", lambda rs, m, k: (None, None, float(np.nanmedian(rs.I["BASE"]["convexity"]))))
    for lev in ("v1", "v2"):
        add("recipe (items)", lev, lambda rs, m, k, lev=lev: cnt(rs, rs.I["BASE"]["recipe"] == lev))
    for lev, lab in (("mesh_repaired_meshfix", "repaired mesh"), ("mesh_weld", "welded mesh")):
        add("mesh origin (items)", lab, lambda rs, m, k, lev=lev: None if k == "dev" else cnt(rs, rs.I["BASE"]["vsrc"] == lev))
    add("mesh origin (items)", "old-pool mesh", lambda rs, m, k: None if k == "dev" else cnt(rs, rs.I["BASE"]["oldpool"] > 0.5))
    add("family status (items)", "fresh family", lambda rs, m, k: None if k == "dev" else cnt(rs, rs.I["BASE"]["fresh"] > 0.5))
    add("foods", "distinct food names", lambda rs, m, k: (len(set(rs.I["BASE"]["name"])), None, None))
    add("foods", "distinct families", lambda rs, m, k: (len(set(rs.I["BASE"]["family"])), None, None))
    plate_attr = lambda rs, m, k, key: np.array([(m[k].get(s, {}).get(key) or "") for s in rs.S["BASE"]["scene"]], dtype=object)      # noqa: E731
    for lev in ("crowded", "sparse"):
        add("layout (plates)", lev, lambda rs, m, k, lev=lev: None if k == "dev" else cnt(rs, plate_attr(rs, m, k, "layout") == lev))
    for lev in ("mixed", "duplicates", "lookalike", "sparse"):
        add("stratum (plates)", lev, lambda rs, m, k, lev=lev: cnt(rs, plate_attr(rs, m, k, "stratum") == lev))
    for arm in ("BASE", "FROZEN1"):
        add(f"{arm}: estimator path (plates)", "space carving", lambda rs, m, k, arm=arm: None if k == "dev" else cnt(rs, rs.S[arm]["path"] == "carve"))
        add(f"{arm}: pose refinement (plates)", "accepted", lambda rs, m, k, arm=arm: None if k == "dev" else cnt(rs, rs.S[arm]["refine"] == "accepted"))
        add(f"{arm}: missed items", "share of items", lambda rs, m, k, arm=arm: cnt(rs, rs.I[arm]["found"] < 0.5))
        add(f"{arm}: spurious items per plate", "mean", lambda rs, m, k, arm=arm: (None, None, float(rs.S[arm]["extras"].mean())))
        add(f"{arm}: extras' share of predicted volume %", "mean", lambda rs, m, k, arm=arm: None if k == "dev" else (None, None, float(100 * np.nanmean(rs.S[arm]["extra_vol_share"]))))
    names = {k: set(R[k].I["BASE"]["name"]) for k in SETKEYS}
    for a, b in (("sealed", "val"), ("sealed", "dev"), ("val", "dev")):
        rows.append({"property": "foods", "level": f"food names in both {a} and {b}", **{f"{k}_n": None for k in SETKEYS}, "sealed_value": float(len(names[a] & names[b]))})
    tabs.add("q1_composition", "What the three sets contain (rows of BASE; truth is the same in every arm). `_n` count, `_share` percent of the row's denominator (items or plates), `_value` a quantile or mean. "
             "The 21-plate set records no mesh origin, family status, layout or estimator path (blank in its rows).", rows, dec={"sealed_value": 2, "val_value": 2, "dev_value": 2})


def q1_error_slices(R: dict, meta: dict, tabs: Tables) -> dict:
    rows = []
    for sk in SETKEYS:
        rs = R[sk]
        for sname, fn in STRATS:
            for arm in ("BASE", "FROZEN1"):
                lab = fn(rs, meta, arm)
                if sname in ("estimator path of the arm", "pose refinement of the arm") and sk == "dev":
                    continue
                for level in sorted(set(lab.tolist()) - {""}):
                    m = lab == level
                    I = rs.I[arm]
                    sc = I["scene"][m]
                    fm = m & (I["found"] > 0.5)
                    r = {"set": sk, "stratifier": sname, "level": level, "arm": arm, "items": int(m.sum()), "plates": len(set(sc.tolist()))}
                    put(r, "median_ape", boot_ci(I["ape"][m], sc))
                    put(r, "median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
                    rows.append(r)
                    log_slice("q1_error_by_slice", sname, f"{sk}/{level}/{arm}", r["items"], r["plates"])
    tabs.add("q1_error_by_slice", "Median per-item volume APE and median signed error of found items (positive = over-estimate), by set, slice and arm.", rows)
    return {}


def _cells(rs: RowSet, arm: str, kind: str) -> np.ndarray:
    v = rs.I[arm]["V_g"]
    cv = rs.I[arm]["convex"]
    s = size_index(v)
    if kind == "size":
        return s.astype(object)
    if kind == "convexity":
        return np.where(cv > 0.5, 1, 0).astype(object)
    return np.array([f"{a}{int(b)}" for a, b in zip(s, cv > 0.5)], dtype=object)


def q1_standardise(R: dict, tabs: Tables) -> None:
    rows = []
    for arm in ("BASE", "FROZEN1"):
        for src, tgt in (("sealed", "val"), ("sealed", "dev"), ("val", "sealed"), ("dev", "sealed")):
            for kind in ("size", "convexity", "size x convexity"):
                cs, ct = _cells(R[src], arm, kind), _cells(R[tgt], arm, kind)
                ps, pt = Counter(cs.tolist()), Counter(ct.tolist())
                ns, nt = len(cs), len(ct)
                supported = {c for c in pt if ps.get(c, 0) > 0}
                unsupported = 100.0 * sum(pt[c] / nt for c in pt if c not in supported)
                w = np.array([(pt[c] / nt) / (ps[c] / ns) if c in supported else 0.0 for c in cs])
                I = R[src].I[arm]
                r = {"arm": arm, "source set": src, "target mix": tgt, "cells": kind, "n_cells_supported": len(supported), "target mix with no source items %": unsupported}
                put(r, "observed_median_ape", boot_ci(I["ape"], I["scene"]))
                put(r, "standardised_median_ape", boot_ci(I["ape"], I["scene"], w=w))
                tg = R[tgt].I[arm]
                r["target_observed_median_ape"] = float(np.median(tg["ape"]))
                gap = r["observed_median_ape"] - r["target_observed_median_ape"]
                r["share of gap closed %"] = 100.0 * (r["observed_median_ape"] - r["standardised_median_ape"]) / gap if abs(gap) > 1e-9 else None
                rows.append(r)
                log_slice("q1_standardisation", kind, f"{src}->{tgt}/{arm}", len(cs), len(set(I["scene"].tolist())))
    tabs.add("q1_standardisation", "Direct standardisation of the median APE: source items re-weighted so that the cell shares equal those of the target set (weighted median; weights fixed from the "
             "full samples, so the interval covers the source set's sampling only). Cells with no source item are dropped and the target mix renormalised (column 'target mix with no source items %'). "
             "'share of gap closed' = (observed - standardised) / (observed - target's own observed). Food names do not overlap between the sealed and the validation set, so food mix is represented "
             "by size and convexity only.", rows)


def q1_family_and_size(R: dict, tabs: Tables) -> None:
    rs = R["sealed"]
    fam_rows, size_rows = [], []
    I0 = rs.I["BASE"]
    fams = sorted(set(I0["family"]))
    tot = {}
    for arm in ("BASE", "FROZEN1"):
        I = rs.I[arm]
        tot[arm] = (float(np.minimum(I["ape"], 100).sum()), float(np.clip(I["signed"], -100, 100).sum()))
    for fam in fams:
        m = I0["family"] == fam
        r = {"family": fam.replace("_", " ").replace("+", " / "), "foods": ", ".join(sorted(set(I0["name"][m]))), "items": int(m.sum()), "plates": len(set(I0["scene"][m].tolist())),
             "item_share": 100.0 * m.mean(), "median_true_volume_mL": float(np.median(I0["V_g"][m])), "convex_share": 100.0 * float((I0["convex"][m] > 0.5).mean())}
        for arm in ("BASE", "FROZEN1"):
            I = rs.I[arm]
            fm = m & (I["found"] > 0.5)
            put(r, f"{arm}_median_ape", boot_ci(I["ape"][m], I["scene"][m]))
            put(r, f"{arm}_median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
            r[f"{arm}_share_of_sum_ape"] = 100.0 * float(np.minimum(I["ape"][m], 100).sum()) / tot[arm][0]
            r[f"{arm}_share_of_sum_signed"] = 100.0 * float(np.clip(I["signed"][m], -100, 100).sum()) / tot[arm][1]
            log_slice("q1_family_contribution", "family", f"{fam}/{arm}", int(m.sum()), r["plates"])
        fam_rows.append(r)
    fam_rows.sort(key=lambda r: -r["FROZEN1_share_of_sum_ape"])
    for i, r in enumerate(fam_rows):
        r["rank_by_FROZEN1_share_of_sum_ape"] = i + 1
        r["FROZEN1_cumulative_share_of_sum_ape"] = float(sum(x["FROZEN1_share_of_sum_ape"] for x in fam_rows[: i + 1]))
    tabs.add("q1_family_contribution", "Sealed set, by food family: median APE, median signed error of found items, and the family's share of the summed capped APE (min(APE, 100)) and of the summed signed error "
             "(clipped to +-100): shares add to 100 over families, so they are contributions, not medians. Sorted by FROZEN-1's share of the summed APE.", fam_rows)
    top5 = [r["family"] for r in fam_rows[:5]]
    inv = {f.replace("_", " ").replace("+", " / "): f for f in fams}
    top_mask = np.isin(I0["family"], [inv[x] for x in top5])
    rows5 = []
    for lab, m in (("the five families with the largest share of FROZEN-1's summed APE: " + "; ".join(top5), top_mask), ("the other families", ~top_mask), ("all items", np.ones(len(top_mask), bool))):
        r = {"group": lab, "families": len(set(I0["family"][m])), "items": int(m.sum()), "item_share": 100.0 * float(m.mean()), "convex_share": 100.0 * float((I0["convex"][m] > 0.5).mean()), "median_true_volume_mL": float(np.median(I0["V_g"][m]))}
        for arm in ("BASE", "FROZEN1"):
            I = rs.I[arm]
            fm = m & (I["found"] > 0.5)
            put(r, f"{arm}_median_ape", boot_ci(I["ape"][m], I["scene"][m]))
            put(r, f"{arm}_median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
            r[f"{arm}_share_of_sum_ape"] = 100.0 * float(np.minimum(I["ape"][m], 100).sum()) / tot[arm][0]
            r[f"{arm}_share_of_sum_signed"] = 100.0 * float(np.clip(I["signed"][m], -100, 100).sum()) / tot[arm][1]
            log_slice("q1_top5_vs_rest", "family group", f"{lab[:20]}/{arm}", int(m.sum()), len(set(I0["scene"][m].tolist())))
        rows5.append(r)
    tabs.add("q1_top5_vs_rest", "Sealed set: the five families that carry most of FROZEN-1's summed APE against all other families (the choice of the five uses the sealed rows themselves, so this is a description, not a test).", rows5)
    for i, lab in enumerate(SIZE_LABELS):
        m = size_index(I0["V_g"]) == i
        r = {"size bin (true volume)": lab, "items": int(m.sum()), "item_share": 100.0 * m.mean(), "plates": len(set(I0["scene"][m].tolist())), "convex_share": 100.0 * float((I0["convex"][m] > 0.5).mean())}
        for arm in ("BASE", "FROZEN1"):
            I = rs.I[arm]
            fm = m & (I["found"] > 0.5)
            put(r, f"{arm}_median_ape", boot_ci(I["ape"][m], I["scene"][m]))
            put(r, f"{arm}_median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
            r[f"{arm}_median_abs_error_mL"] = float(np.median(np.abs(I["V_hat"][fm] - I["V_g"][fm])))
            r[f"{arm}_share_of_sum_ape"] = 100.0 * float(np.minimum(I["ape"][m], 100).sum()) / tot[arm][0]
            r[f"{arm}_share_of_sum_signed"] = 100.0 * float(np.clip(I["signed"][m], -100, 100).sum()) / tot[arm][1]
            log_slice("q1_size_contribution", "size", f"{lab}/{arm}", int(m.sum()), r["plates"])
        size_rows.append(r)
    for arm in ("BASE", "FROZEN1"):
        I = rs.I[arm]
        fm = (I["found"] > 0.5) & (np.abs(I["V_hat"] - I["V_g"]) > 0)
        r = {"size bin (true volume)": f"{arm}: slope of log|V_hat - V_g| on log V_g (all found items)", "items": int(fm.sum())}
        put(r, "BASE_median_ape", boot_slope_ci(np.log(I["V_g"][fm]), np.log(np.abs(I["V_hat"][fm] - I["V_g"][fm])), I["scene"][fm]))
        size_rows.append(r)
    tabs.add("q1_size_contribution", "Sealed set, by true item volume: error, contribution to the summed APE and signed error, and the scaling of the absolute error in mL with item size "
             "(last two rows: the slope in the column BASE_median_ape is an OLS slope, 0 = constant mL error, 1 = proportional to volume, 2/3 = proportional to surface).", size_rows, dec={"BASE_median_abs_error_mL": 1, "FROZEN1_median_abs_error_mL": 1})


# ------------------------------------------------------------------------------------------------------------------ Q2 / Q3: estimator path
CELLS = ("carve>carve", "plane>plane", "carve>plane", "plane>carve")


def plate_classes(rs_a: RowSet, arm_a: str, rs_b: RowSet, arm_b: str) -> np.ndarray:
    pa, pb = rs_a.S[arm_a]["path"], rs_b.S[arm_b]["path"]
    return np.array([f"{a}>{b}" if (a and b) else "" for a, b in zip(pa, pb)], dtype=object)


def gain_rows(rs_a: RowSet, arm_a: str, rs_b: RowSet, arm_b: str, extra: dict, mask_fn=None, path_pair=None) -> list[dict]:
    """Paired comparison arm_b vs arm_a (b - a; negative APE = b better) per path cell and pooled."""
    rs_a.aligned(rs_b, arm_a, arm_b)
    cls = plate_classes(rs_a, arm_a, rs_b, arm_b) if path_pair is None else path_pair
    icls = cls[rs_a.pi[arm_a]]
    Ia, Ib = rs_a.I[arm_a], rs_b.I[arm_b]
    out = []
    groups = [(c, icls == c) for c in CELLS] + [("same path (both captures)", (icls == "carve>carve") | (icls == "plane>plane")),
                                                ("changed path", (icls == "carve>plane") | (icls == "plane>carve")), ("all plates", np.ones(len(icls), bool))]
    total = float((Ia["ape"] - Ib["ape"]).sum())
    for name, m in groups:
        if mask_fn is not None:
            m = m & mask_fn
        if not m.any():
            continue
        sc = Ia["scene"][m]
        r = {**extra, "cell": name, "plates": len(set(sc.tolist())), "items": int(m.sum())}
        put(r, "median_ape_arm_a", boot_ci(Ia["ape"][m], sc))
        put(r, "median_ape_arm_b", boot_ci(Ib["ape"][m], sc))
        put(r, "diff_of_medians_b_minus_a", boot_diff_ci(Ib["ape"][m], Ia["ape"][m], sc))
        put(r, "mean_paired_diff_b_minus_a", boot_diff_ci(Ib["ape"][m], Ia["ape"][m], sc, stat="mean"))
        r["share_of_total_gain_%"] = 100.0 * float((Ia["ape"][m] - Ib["ape"][m]).sum()) / total if abs(total) > 1e-9 else None
        out.append(r)
        log_slice("q2_path_gain", name, f"{extra.get('pair', '')}/{extra.get('sensor', '')}", int(m.sum()), r["plates"])
    return out


PAIRS = (("C2 CAP - BASE (capture only)", "BASE", "CAP"), ("C1 FROZEN1 - BASE", "BASE", "FROZEN1"), ("C5 FROZEN1 - SEG (capture only)", "SEG", "FROZEN1"),
         ("C6 GTM_T2 - GTM_T0 (GT masks, capture only)", "GTM_T0", "GTM_T2"))


def q2(R: dict, tabs: Tables) -> None:
    rs = R["sealed"]
    rows, tr = [], []
    for label, a, b in PAIRS:
        rows += gain_rows(rs, a, rs, b, {"pair": label, "set": "sealed"})
        cls = plate_classes(rs, a, rs, b)
        c = Counter(x for x in cls.tolist() if x)
        tr.append({"pair": label, "plates": len(cls), **{f"plates {k}": c.get(k, 0) for k in CELLS}, "plates changing path": c.get("carve>plane", 0) + c.get("plane>carve", 0),
                   "stock-side plates on space carving": int((rs.S[a]["path"] == "carve").sum()), "low-ring-side plates on space carving": int((rs.S[b]["path"] == "carve").sum())})
    tabs.add("q2_path_transitions", "Number of sealed plates by estimator path in the stock-side arm and in the low-ring-side arm (carve = space carving, plane = plane closing; the gate's choice recorded as carve_used).", tr)
    tabs.add("q2_path_gain", "Sealed set, 285 plates: arm b minus arm a (negative = b better), per path cell. diff_of_medians = the scorer's statistic (median APE of b minus median APE of a); "
             "mean_paired_diff and share_of_total_gain are additive (the share of the summed item-wise APE difference).", rows)
    # signed error and APE by path, per arm
    sg = []
    for arm in ("BASE", "CAP", "SEG", "FROZEN1", "GTM_T0", "GTM_T2"):
        I = rs.I[arm]
        pth = _scene_attr(rs, arm, rs.S[arm]["path"])
        for lev in ("carve", "plane"):
            m = pth == lev
            fm = m & (I["found"] > 0.5)
            r = {"arm": arm, "path": lev, "plates": int((rs.S[arm]["path"] == lev).sum()), "items": int(m.sum())}
            put(r, "median_ape", boot_ci(I["ape"][m], I["scene"][m]))
            put(r, "median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
            sg.append(r)
            log_slice("q2_by_path", "estimator path of the arm", f"{arm}/{lev}", int(m.sum()), r["plates"])
    tabs.add("q2_by_path", "Median APE and median signed error of found items by the estimator path the arm's own gate chose for the plate.", sg)
    ssp = []
    for arm in ("BASE", "FROZEN1"):
        I = rs.I[arm]
        pth = _scene_attr(rs, arm, rs.S[arm]["path"])
        sz = lab_size(rs, None, arm)
        for lev in SIZE_LABELS:
            for pp in ("carve", "plane"):
                m = (sz == lev) & (pth == pp)
                if m.sum() < 5:
                    continue
                fm = m & (I["found"] > 0.5)
                r = {"arm": arm, "size bin": lev, "path": pp, "items": int(m.sum()), "plates": len(set(I["scene"][m].tolist()))}
                put(r, "median_signed", boot_ci(I["signed"][fm], I["scene"][fm]))
                put(r, "median_ape", boot_ci(I["ape"][m], I["scene"][m]))
                ssp.append(r)
                log_slice("q2_signed_by_size_path", "size x estimator path", f"{arm}/{lev}/{pp}", int(m.sum()), r["plates"])
    tabs.add("q2_signed_by_size_path", "Median signed error and APE by true item volume and by the estimator path the arm's own gate chose (cells with fewer than 5 items omitted).", ssp)
    # gain by size / convexity / recipe / family, all plates and same-path plates only (pair C1)
    I = rs.I["BASE"]
    cls = plate_classes(rs, "BASE", rs, "FROZEN1")[rs.pi["BASE"]]
    same = (cls == "carve>carve") | (cls == "plane>plane")
    fams = sorted(set(I["family"]), key=lambda f: -float(np.minimum(rs.I["FROZEN1"]["ape"][I["family"] == f], 100).sum()))[:5]
    gr = []
    groups = [("size", lab_size(rs, None, "BASE")), ("convexity", lab_convex(rs, None, "BASE")), ("recipe", I["recipe"]),
              ("top-5 families by FROZEN-1 error", np.array([f.replace("_", " ").replace("+", " / ") if f in fams else "" for f in I["family"]], dtype=object))]
    for gname, lab in groups:
        for lev in [x for x in (SIZE_LABELS if gname == "size" else sorted(set(lab.tolist()) - {""}))]:
            for scope, sm in (("all plates", np.ones(len(lab), bool)), ("same-path plates", same)):
                m = (lab == lev) & sm
                if m.sum() < 3:
                    continue
                sc = I["scene"][m]
                r = {"group": gname, "level": lev, "scope": scope, "plates": len(set(sc.tolist())), "items": int(m.sum())}
                put(r, "median_ape_BASE", boot_ci(I["ape"][m], sc))
                put(r, "median_ape_FROZEN1", boot_ci(rs.I["FROZEN1"]["ape"][m], sc))
                put(r, "diff_of_medians_FROZEN1_minus_BASE", boot_diff_ci(rs.I["FROZEN1"]["ape"][m], I["ape"][m], sc))
                gr.append(r)
                log_slice("q2_gain_by_group", gname, f"{lev}/{scope}", int(m.sum()), r["plates"])
    tabs.add("q2_gain_by_group", "FROZEN-1 minus BASE (negative = FROZEN-1 better) by item group, on all sealed plates and on the plates where BASE and FROZEN-1 took the same estimator path.", gr)


def q3(R: dict, V: dict, tabs: Tables) -> None:
    conds = {"iphone_v2": R["sealed"], "v3b_nom": V["v3b_nom"], "v3b_high": V["v3b_high"]}
    base_rs = conds["iphone_v2"]
    for c, rs in conds.items():
        base_rs.aligned(rs, "BASE", "BASE")
        base_rs.aligned(rs, "FROZEN1", "FROZEN1")
    ov, gp, sh, loss = [], [], [], []
    for c, rs in conds.items():
        for arm in ("BASE", "FROZEN1"):
            I, S = rs.I[arm], rs.S[arm]
            fm = I["found"] > 0.5
            r = {"sensor": c, "arm": arm, "plates on space carving %": 100.0 * float((S["path"] == "carve").mean()), "plates with pose refinement accepted %": 100.0 * float((S["refine"] == "accepted").mean()),
                 "spurious items per plate": float(S["extras"].mean())}
            put(r, "median_ape", boot_ci(I["ape"], I["scene"]))
            put(r, "median_signed_found", boot_ci(I["signed"][fm], I["scene"][fm]))
            ov.append(r)
            log_slice("q3_overview", "sensor", f"{c}/{arm}", len(I["ape"]), len(S["scene"]))
        gp += gain_rows(rs, "BASE", rs, "FROZEN1", {"pair": "FROZEN1 - BASE", "sensor": c})
        pc = plate_classes(rs, "BASE", rs, "FROZEN1")
        cc = Counter(x for x in pc.tolist() if x)
        ov.append({"sensor": c, "arm": "BASE>FROZEN1 plate transitions", **{k: cc.get(k, 0) for k in CELLS}})
    tabs.add("q3_overview", "Per sensor model (iphone_v2 = the primary run, v3b_nom and v3b_high = the two sensitivity roots): estimator path share, refinement acceptance, spurious items, median APE and signed error "
             "(the estimator path of each plate is the gate's recorded choice; the depth-noise estimate behind it is NOT in the committed rows).", ov)
    tabs.add("q3_path_gain", "FROZEN-1 minus BASE per estimator path cell on each sensor model (cells as in q2_path_gain).", gp)
    # same item, same arm, sensor changed: which arm moved
    for c in ("v3b_nom", "v3b_high"):
        rs = conds[c]
        for arm in ("BASE", "FROZEN1"):
            a0, a1 = base_rs.I[arm], rs.I[arm]
            fm = (a0["found"] > 0.5) & (a1["found"] > 0.5)
            r = {"sensor shift": f"{c} minus iphone_v2", "arm": arm, "plates changing estimator path": int((base_rs.S[arm]["path"] != rs.S[arm]["path"]).sum()),
                 "plates on space carving: iphone_v2 / variant": f"{int((base_rs.S[arm]['path'] == 'carve').sum())} / {int((rs.S[arm]['path'] == 'carve').sum())}"}
            put(r, "median APE shift", boot_diff_ci(a1["ape"], a0["ape"], a0["scene"]))
            put(r, "median signed shift (found in both)", boot_diff_ci(a1["signed"][fm], a0["signed"][fm], a0["scene"][fm]))
            sh.append(r)
            log_slice("q3_sensor_shift", "sensor shift", f"{c}/{arm}", len(a0["ape"]), len(set(a0["scene"].tolist())))
    tabs.add("q3_sensor_shift", "The same items and the same arm on another sensor model (variant minus iphone_v2): positive APE shift = worse on the variant.", sh)
    # items that lose the gain
    I0b, I0f = base_rs.I["BASE"], base_rs.I["FROZEN1"]
    cls0 = plate_classes(base_rs, "BASE", base_rs, "FROZEN1")[base_rs.pi["BASE"]]
    groups = [("size", lab_size(base_rs, None, "BASE")), ("convexity", lab_convex(base_rs, None, "BASE")), ("iphone_v2 path cell", cls0)]
    for gname, lab in groups:
        for lev in [x for x in (SIZE_LABELS if gname == "size" else sorted(set(lab.tolist()) - {""}))]:
            m = lab == lev
            if m.sum() < 5:
                continue
            sc = I0b["scene"][m]
            r = {"group": gname, "level": lev, "plates": len(set(sc.tolist())), "items": int(m.sum())}
            for c, rs in conds.items():
                put(r, f"{c}: FROZEN1 - BASE", boot_diff_ci(rs.I["FROZEN1"]["ape"][m], rs.I["BASE"]["ape"][m], sc))
                r[f"{c}: share of items FROZEN1 better %"] = 100.0 * float((rs.I["FROZEN1"]["ape"][m] < rs.I["BASE"]["ape"][m]).mean())
            loss.append(r)
            log_slice("q3_items_losing_gain", gname, lev, int(m.sum()), r["plates"])
    for c in ("v3b_nom", "v3b_high"):
        rs = conds[c]
        imp0 = I0f["ape"] < I0b["ape"]
        imp1 = rs.I["FROZEN1"]["ape"] < rs.I["BASE"]["ape"]
        loss.append({"group": "items improved under iphone_v2", "level": f"{c}: share still improved %", "items": int(imp0.sum()), "plates": len(set(I0b["scene"][imp0].tolist())),
                     f"{c}: share of items FROZEN1 better %": 100.0 * float((imp0 & imp1).sum() / imp0.sum())})
    tabs.add("q3_items_losing_gain", "FROZEN-1 minus BASE (difference of medians, negative = FROZEN-1 better) per item group on each sensor model; groups are defined on the iphone_v2 run. "
             "Last rows: of the items that FROZEN-1 improved on iphone_v2, the share it still improves on the variant.", loss)


# ------------------------------------------------------------------------------------------------------------------ Q4: calories
def kcal_terms(rs: RowSet, arm: str) -> dict:
    """Exact additive decomposition of the per-plate signed kcal error on the kcal population (percent of the plate's true kcal):
    sum = V + R_exact + R_other + X + M + E, with, per scored item i of true kcal T_i, v_i = V_hat / V_g and r_i = (pred_kcal / V_hat) / (T_i / V_g):
    V = sum T_i (v_i - 1) / T, R = sum T_i (r_i - 1) / T (split by exact name / other), X = sum T_i (v_i - 1)(r_i - 1) / T, M = - missed true kcal / T,
    E = kcal of the predicted items that no truth item owns (extras and fragments) / T = (P - sum of found pred_kcal) / T with P from the scorer's tot_k_sgn."""
    np.seterr(all="ignore")
    I, S = rs.I[arm], rs.S[arm]
    pop = S["kcal_pop"] > 0.5
    n = len(S["scene"])
    pi = rs.pi[arm]
    T_i = I["true_kcal"]
    found = I["found"] > 0.5
    v = np.where(found, I["V_hat"] / I["V_g"], np.nan)
    r = np.where(found & (T_i > 0) & (v > 0), I["pred_kcal"] / (T_i * v), np.nan)
    assert not (found & ~np.isfinite(r) & pop[pi]).any(), "found kcal-population item without a defined kcal-per-volume ratio"
    ex = I["exact"] > 0.5
    z = lambda a: np.bincount(pi, weights=np.nan_to_num(a), minlength=n)             # noqa: E731
    T = z(T_i)
    tV = np.where(found, T_i * (v - 1), 0.0)
    tRe = np.where(found & ex, T_i * (r - 1), 0.0)
    tRo = np.where(found & ~ex, T_i * (r - 1), 0.0)
    tX = np.where(found, T_i * (v - 1) * (r - 1), 0.0)
    tM = np.where(~found, -T_i, 0.0)
    P = T * (1 + S["tot_k_sgn"] / 100.0)
    E = (P - z(np.where(found, I["pred_kcal"], 0.0))) / T
    out = {k: 100.0 * (z(a) / T)[pop] for k, a in (("V", tV), ("R_exact", tRe), ("R_other", tRo), ("X", tX), ("M", tM))}
    out["E"] = 100.0 * E[pop]
    out["e"] = S["tot_k_sgn"][pop]
    out["e_check"] = out["V"] + out["R_exact"] + out["R_other"] + out["X"] + out["M"] + out["E"]
    out["scene"] = S["scene"][pop]
    out["ape_scorer"] = S["tot_k_ape"][pop]
    out["P_over_T"] = (1 + S["tot_k_sgn"] / 100.0)[pop]
    out["found_item_r"] = r
    out["found_item_v"] = v
    out["pop_item"] = pop[pi] & found
    out["pop_item_all"] = pop[pi]
    return out


def q4(R: dict, repo: Path, tabs: Tables) -> dict:
    terms, summ, canc, fac = {}, [], [], []
    for sk in SETKEYS:
        for arm in ("BASE", "CAP", "SEG", "FROZEN1"):
            t = kcal_terms(R[sk], arm)
            terms[(sk, arm)] = t
            assert np.max(np.abs(t["e_check"] - t["e"])) < 1e-6, f"decomposition does not close for {sk}/{arm}"
            assert np.max(np.abs(np.abs(t["e"]) - t["ape_scorer"])) < 1e-6
            sc = t["scene"]
            R_ = t["R_exact"] + t["R_other"]
            r = {"set": sk, "arm": arm, "plates (kcal population)": len(sc)}
            put(r, "per-plate kcal APE", boot_ci(np.abs(t["e"]), sc))
            put(r, "median signed error e", boot_ci(t["e"], sc))
            for k, v_ in (("V volume", t["V"]), ("R kcal-per-mL: exact names", t["R_exact"]), ("R kcal-per-mL: other names", t["R_other"]), ("R total", R_), ("X cross", t["X"]), ("M missed", t["M"]), ("E spurious", t["E"])):
                put(r, f"median {k}", boot_ci(v_, sc))
            for k, v_ in (("V", t["V"]), ("R", R_), ("R: exact names", t["R_exact"]), ("R: other names", t["R_other"]), ("X", t["X"]), ("M+E", t["M"] + t["E"]), ("e", t["e"])):
                r[f"mean {k}"] = float(v_.mean())
            r["plates with M or E not zero"] = int(((np.abs(t["M"]) > 1e-9) | (np.abs(t["E"]) > 1e-9)).sum())
            summ.append(r)
            log_slice("q4_kcal_terms", "set/arm", f"{sk}/{arm}", len(sc), len(sc))
            e_V = t["M"] + R_ + t["E"]
            e_R = t["V"] + t["M"] + t["E"]
            e_VR = t["M"] + t["E"]
            c = {"set": sk, "arm": arm, "plates": len(sc)}
            put(c, "per-plate APE as published", boot_ci(np.abs(t["e"]), sc))
            put(c, "APE if volume were exact (oracle)", boot_ci(np.abs(e_V), sc))
            put(c, "APE if kcal per mL were exact (oracle)", boot_ci(np.abs(e_R), sc))
            put(c, "APE if both exact (missed + spurious only)", boot_ci(np.abs(e_VR), sc))
            c["median abs(V)"] = float(np.median(np.abs(t["V"])))
            c["median abs(R)"] = float(np.median(np.abs(R_)))
            c["plates with V > 0 and R < 0 %"] = 100.0 * float(((t["V"] > 0) & (R_ < 0)).mean())
            c["plates with abs(e) < max(abs(V), abs(R)) %"] = 100.0 * float((np.abs(t["e"]) < np.maximum(np.abs(t["V"]), np.abs(R_))).mean())
            canc.append(c)
            # item-level factors
            I = R[sk].I[arm]
            m = t["pop_item"]
            for grp, gm in (("all found items", m), ("exact name", m & (I["exact"] > 0.5)), ("other names", m & (I["exact"] < 0.5))):
                if gm.sum() == 0:
                    continue
                f = {"set": sk, "arm": arm, "items (found, kcal population)": int(gm.sum()), "group": grp}
                put(f, "median v = V_hat / V_g", boot_ci(t["found_item_v"][gm], I["scene"][gm]))
                put(f, "median r = (pred kcal / V_hat) / (true kcal / V_g)", boot_ci(t["found_item_r"][gm], I["scene"][gm]))
                fac.append(f)
    tabs.add("q4_kcal_terms", "Per-plate kcal error on the kcal population (sealed 98, validation 55 plates), exact additive decomposition in percent of the plate's true kcal "
             "(V volume, R kcal per mL = density x kcal per gram x names, X cross term, M missed items, E spurious items); the terms sum to the scorer's signed error (checked to 1e-6). "
             "Medians do not add; the means do.", summ)
    ct = []
    for a_, b_ in (("BASE", "SEG"), ("SEG", "FROZEN1"), ("BASE", "FROZEN1")):
        ta, tb = terms[("sealed", a_)], terms[("sealed", b_)]
        assert np.array_equal(ta["scene"], tb["scene"])
        r = {"contrast": f"{b_} minus {a_}", "plates": len(ta["scene"])}
        for k, va, vb in (("V volume", ta["V"], tb["V"]), ("R kcal per mL", ta["R_exact"] + ta["R_other"], tb["R_exact"] + tb["R_other"]), ("X cross", ta["X"], tb["X"]),
                          ("signed error e", ta["e"], tb["e"]), ("per-plate APE", np.abs(ta["e"]), np.abs(tb["e"]))):
            put(r, f"difference of medians: {k}", boot_diff_ci(vb, va, ta["scene"]))
        ct.append(r)
        log_slice("q4_arm_contrasts", "arm contrast", r["contrast"], len(ta["scene"]), len(ta["scene"]))
    tabs.add("q4_arm_contrasts", "Sealed kcal population (98 plates): paired difference of the plate medians of each term between arms (where the naming package and the capture act).", ct)
    ks = []
    for arm in ("SEG", "FROZEN1"):
        t = terms[("sealed", arm)]
        I = R["sealed"].I[arm]
        pa, pf = t["pop_item_all"], t["pop_item"]
        sz = size_index(I["V_g"])
        totT = float(I["true_kcal"][pa].sum())
        for i, lab in enumerate(SIZE_LABELS):
            m, mf = pa & (sz == i), pf & (sz == i)
            if mf.sum() < 3:
                continue
            r = {"arm": arm, "size bin": lab, "items in kcal-population plates": int(m.sum()), "share of true kcal %": 100.0 * float(I["true_kcal"][m].sum()) / totT}
            put(r, "median v", boot_ci(t["found_item_v"][mf], I["scene"][mf]))
            put(r, "median r", boot_ci(t["found_item_r"][mf], I["scene"][mf]))
            ks.append(r)
            log_slice("q4_kcal_by_size", "size", f"{arm}/{lab}", int(mf.sum()), len(set(I["scene"][mf].tolist())))
    tabs.add("q4_kcal_by_size", "Sealed kcal population: where the true calories sit by item size, and the item-level volume ratio v and kcal-per-mL ratio r there.", ks, dec={"median v": 3, "median r": 3})
    tabs.add("q4_item_factors", "Item level, found items of the kcal population: median volume ratio v and median kcal-per-mL ratio r (= density x kcal per gram x names), by name correctness.", fac)
    tabs.add("q4_cancellation", "Cancellation made explicit: the published per-plate APE, the APE if volume were exact, if kcal per mL were exact, and if both were (oracle what-ifs from the rows, not results).", canc)
    return {"terms": terms, "factor_rows": fac}


def dev_density_factors(repo: Path) -> dict:
    """Density ratio (predicted / true density) of found kcal-population items of each arm on the DEVELOPMENT sets (validation 95 plates + 21 older plates), from kcal_inputs.csv."""
    out = {}
    for lab, rel in (("val", "results/frozen/val/kcal_inputs.csv"), ("dev", "results/frozen/dev/kcal_inputs.csv")):
        rows = read_csv(repo / rel)
        for arm in ("SEG", "FROZEN1"):
            for r in rows:
                if r["arm"] != arm or r["role"] != "scored" or r["found"] != "1" or r["kcal_pop"] != "1":
                    continue
                d, t = _num(r["density_g_per_ml"]), _num(r["true_density_g_ml"])
                c1, c0 = _num(r["kcal_per_g_used"]), _num(r["true_kcal_per_g"])
                if np.isfinite(d / t) and np.isfinite(c1 / c0):
                    out.setdefault((lab, arm), []).append((d / t, c1 / c0, r["exact"] == "1", r["scene"], int(r["gid"])))
    return out


def q4_dev_and_whatif(R: dict, repo: Path, q4res: dict, tabs: Tables) -> dict:
    dd = dev_density_factors(repo)
    fr = []
    for (lab, arm), v in sorted(dd.items()):
        a = np.array([(x[0], x[1], x[2]) for x in v], float)
        sc = np.array([x[3] for x in v], dtype=object)
        for grp, m in (("all found items", np.ones(len(a), bool)), ("exact name", a[:, 2] > 0.5), ("other names", a[:, 2] < 0.5)):
            if m.sum() == 0:
                continue
            r = {"set": lab, "arm": arm, "group": grp, "items (found, kcal population)": int(m.sum())}
            put(r, "median density ratio (pred / true)", boot_ci(a[m, 0], sc[m]))
            put(r, "median kcal-per-gram ratio (pred / true)", boot_ci(a[m, 1], sc[m]))
            fr.append(r)
            log_slice("q4_dev_density", "set/arm/name", f"{lab}/{arm}/{grp}", int(m.sum()), len(set(sc[m].tolist())))
    tabs.add("q4_dev_density", "DEVELOPMENT sets only (kcal_inputs.csv): ratio of the pipeline's density, and of its kcal per gram, to the truth, for found items of the kcal population. These rows are the only place where "
             "density and kcal per gram can be separated; the sealed rows carry no mass.", fr, dec={})
    # what-if factors from the development sets
    wi = []
    for arm in ("SEG", "FROZEN1"):
        allv = dd[("val", arm)] + dd[("dev", arm)]
        variants = {"pooled val + 21 plates, median of all found items": (1.0 / float(np.median([x[0] for x in allv]))),
                    "pooled val + 21 plates, geometric mean": float(np.exp(-np.mean(np.log([x[0] for x in allv])))),
                    "pooled, exact-name items only (median)": 1.0 / float(np.median([x[0] for x in allv if x[2]])),
                    "validation only (median)": 1.0 / float(np.median([x[0] for x in dd[("val", arm)]])),
                    "21 older plates only (median)": 1.0 / float(np.median([x[0] for x in dd[("dev", arm)]]))}
        t = q4res["terms"][("sealed", arm)]
        sc = t["scene"]
        R_ = t["R_exact"] + t["R_other"]
        e_V = t["M"] + R_ + t["E"]
        pub = float(np.median(np.abs(t["e"])))
        for vname, f in [("no factor (as published)", 1.0)] + list(variants.items()):
            r = {"arm": arm, "factor source (development sets only)": vname, "factor f": f}
            put(r, "what-if per-plate kcal APE", boot_ci(np.abs(f * t["P_over_T"] - 1) * 100, sc))
            put(r, "what-if signed", boot_ci((f * t["P_over_T"] - 1) * 100, sc))
            put(r, "what-if with exact volume too (oracle)", boot_ci(np.abs(f * (1 + e_V / 100.0) - 1) * 100, sc))
            r["published APE"] = pub
            wi.append(r)
            log_slice("q4_whatif", "arm/factor", f"{arm}/{vname}", len(sc), len(sc))
    tabs.add("q4_whatif", "WHAT-IF, not a result: the sealed per-plate kcal error of the arm after multiplying every predicted plate's kcal by one global factor f = 1 / (development-set median density ratio), "
             "f estimated on the validation set and the 21 older plates only (never on the sealed rows); last column also removes the volume error by oracle.", wi, dec={"factor f": 3})
    return {"dd": dd}


# ------------------------------------------------------------------------------------------------------------------ main
def run(repo: Path, out: Path, boot: int = B_DEFAULT) -> dict:
    out = out.resolve()
    if (repo / "results/confirm").resolve() in [out, *out.parents]:
        raise SystemExit("refusing to write inside results/confirm/ (sealed run is read-only)")
    out.mkdir(parents=True, exist_ok=True)
    CFG["B"] = boot
    SLICE_LOG.clear()
    R = {k: load_rowset(repo, rel, k) for k, rel in SET_ROOTS.items()}
    V = {k: load_rowset(repo, f"results/confirm/{k}", k) for k in ("v3b_nom", "v3b_high")}
    meta = load_meta(repo)
    tabs = Tables(out)
    q1_composition(R, meta, tabs)
    q1_error_slices(R, meta, tabs)
    q1_standardise(R, tabs)
    q1_family_and_size(R, tabs)
    q2(R, tabs)
    q3(R, V, tabs)
    q4res = q4(R, repo, tabs)
    q4_dev_and_whatif(R, repo, q4res, tabs)
    tabs.close()
    with open(out / "slice_log.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["label", "table", "stratifier", "level", "n_items", "n_scenes"])
        w.writeheader()
        w.writerows(SLICE_LOG)
    per_table = Counter(r["table"] for r in SLICE_LOG)
    summary = {"label": LABEL, "boot": boot, "tables": tabs.names, "cells_with_intervals": len(SLICE_LOG), "cells_per_table": dict(per_table),
               "stratifiers": sorted({r["stratifier"] for r in SLICE_LOG})}
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    return summary


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--out", default=None)
    ap.add_argument("--boot", type=int, default=B_DEFAULT)
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    s = run(repo, Path(a.out) if a.out else repo / "results/confirm_anatomy", a.boot)
    print(json.dumps({k: s[k] for k in ("boot", "cells_with_intervals", "cells_per_table")}))


if __name__ == "__main__":
    main()
