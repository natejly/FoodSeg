"""Data layer of the learned volume model study (docs/VOLUME_MODEL.md): item tables, group folds, strict scoring, bootstraps.  Pure numpy / pandas.

Record = one kept run_meal item with its pipeline features (synth_learn.rm_features.item_table), the optional new height-field features (eval.volmodel_pts) and
the ground-truth target (sum of the scored GT volumes the item owns, synth_learn.rm_match).  No ground truth is ever a feature (columns target_ml, n_gt, asset, touch ... are
excluded by `model_columns`).  Gate = the frozen stack's gate: scenes with >= 2 kept items; every model leaves single-item scenes at the geometric volume.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import rm_data
from synth_learn import rm_features as F

GATE_MIN_ITEMS = 2
BOOT, SEED = 10000, 0


def load_flat_dir(d, label: str) -> pd.DataFrame:
    """d/<scene>.json run_meal results (as eval.samlift_run writes) -> item table with group keys; `label` replaces the JSON's own set name.  scene = '<label>:<scene>'."""
    rs = [json.loads(f.read_text()) for f in sorted(Path(d).glob("*.json"))]
    rs = [r for r in rs if "error" not in r]
    for r in rs:
        r["set"] = label
    items, scenes, _, gts = rm_data.build(rs)
    return _decorate(items, scenes, gts)


def load_pool(root, cond: str) -> pd.DataFrame:
    """root/<cond>/<set>/<scene>.json (the stack's 820-scene training pool, cond sam | gt)."""
    res, _ = rm_data.load_results(root, cond)
    items, scenes, _, gts = rm_data.build(res)
    return _decorate(items, scenes, gts)


def _decorate(items, scenes, gts):
    it = items.copy()
    it["group_asset"] = np.where(it["asset"].astype(str) != "", it["asset"].astype(str), "proc:" + it["name"].astype(str))
    it["group_food"] = it["name"].astype(str).str.lower().str.replace(r"[^a-z]+", " ", regex=True).str.strip()
    it["n_kept"] = it.groupby("scene")["item_id"].transform("size")
    it["gate"] = it["n_kept"] >= GATE_MIN_ITEMS
    it["scored"] = (it["n_gt"] >= 1) & (it["target_ml"] > 1.0)
    unm = gts[gts["status"] != "matched"].groupby("scene").size()
    it.attrs["unmatched_per_scene"] = unm.to_dict()
    it.attrs["gt_total"] = scenes.set_index("scene")["gt_total_ml"].to_dict()
    it.attrs["n_gt_scored_per_scene"] = scenes.set_index("scene")["n_gt_scored"].to_dict()
    return it


def attach_pts(items: pd.DataFrame, npz_paths) -> tuple[pd.DataFrame, np.ndarray]:
    """Left-join the volmodel_pts features; returns (items with p_* columns, pts array aligned with the rows; zeros where missing)."""
    keys, feats, pts, names = [], [], [], None
    for p in npz_paths:
        z = np.load(p, allow_pickle=False)
        if not len(z["keys"]):
            continue
        names = list(z["feat_names"])
        keys += list(z["keys"])
        feats.append(z["feat"])
        pts.append(z["pts"])
    if not keys:
        return items, np.zeros((len(items), 1, 8), np.float16)
    feats, pts = np.concatenate(feats), np.concatenate(pts)
    pos = {}
    for i, k in enumerate(keys):
        s, sc, iid = k.split("|")
        pos[(f"{s}:{sc}", int(iid))] = i
    j = np.array([pos.get((s, int(i)), -1) for s, i in zip(items["scene"], items["item_id"])])
    ok = j >= 0
    out = items.copy()
    for c, n in enumerate(names):
        out[n] = np.where(ok, feats[np.maximum(j, 0), c], np.nan)
    P = np.zeros((len(items),) + pts.shape[1:], np.float16)
    P[ok] = pts[j[ok]]
    out["has_pts"] = ok
    return out, P


# ------------------------------------------------------------------ columns
VOLUME_LIKE = ("volume", "_ml", "mass", "v_pipe", "log_v", "d_fill", "d_mean_h", "x_vol", "x_scene_vol", "x_nbr_vol", "carve_model", "carve_raw", "hidden", "fill_ratio",
               "d_hidden", "d_carve_over", "envelope", "p_hf_vol", "p_hull_vol", "p_hfvol", "p_fill", "x_vol_rank")


def model_columns(df: pd.DataFrame, use_name: bool = True, volume_free: bool = False, extra: bool = True) -> list[str]:
    cols = F.feature_columns(df.columns, use_name=use_name)
    drop = {"group_asset", "group_food", "n_kept", "gate", "scored", "has_pts"}
    cols = [c for c in cols if c not in drop and pd.api.types.is_numeric_dtype(df[c])]
    if not extra:
        cols = [c for c in cols if not c.startswith("p_")]
    if volume_free:
        cols = [c for c in cols if not any(t in c for t in VOLUME_LIKE)]
    return cols


# ------------------------------------------------------------------ folds
def group_folds(df: pd.DataFrame, key: str = "group_asset", k: int = 5, seed: int = 0):
    """(train_idx, test_idx) per fold over the rows of df.  Groups (mesh asset / procedural name, or food name) go to folds greedily balanced by item count; the training side
    keeps only rows whose group is outside the test fold AND whose scene holds no test-fold item (disjoint in group AND scene)."""
    rng = np.random.default_rng(seed)
    g = df[key].to_numpy()
    ug, cnt = np.unique(g, return_counts=True)
    order = np.argsort(-cnt + rng.random(len(ug)) * 0.5, kind="stable")
    load, fold = np.zeros(k), {}
    for j in order:
        i = int(np.argmin(load))
        fold[ug[j]] = i
        load[i] += cnt[j]
    f = np.array([fold[x] for x in g])
    scene = df["scene"].to_numpy()
    out = []
    for i in range(k):
        bad = np.unique(scene[f == i])
        out.append((np.flatnonzero((f != i) & ~np.isin(scene, bad)), np.flatnonzero(f == i)))
    return out


# ------------------------------------------------------------------ scoring
def strict_rows(df: pd.DataFrame, est: np.ndarray, name: str, extra_unmatched: bool = True) -> pd.DataFrame:
    """Per-item rows (scored, gated items): scene, ape, signed, plus one 100 % row per unmatched scored GT item of those scenes (strict convention)."""
    m = (df["scored"] & df["gate"]).to_numpy()
    d = df[m]
    e = np.asarray(est, float)[m]
    t = d["target_ml"].to_numpy(float)
    rel = e / t - 1
    rows = pd.DataFrame({"scene": d["scene"].to_numpy(), "ape": np.abs(rel), "signed": rel, "target": t, "touch": d["touch"].to_numpy(), "n_kept": d["n_kept"].to_numpy(),
                         "container": d["container"].to_numpy(), "unmatched": False})
    if extra_unmatched:
        un = df.attrs.get("unmatched_per_scene", {})
        sc = set(d["scene"])
        add = [{"scene": s, "ape": 1.0, "signed": -1.0, "target": np.nan, "touch": np.nan, "n_kept": np.nan, "container": "", "unmatched": True} for s in sc for _ in range(int(un.get(s, 0)))]
        if add:
            rows = pd.concat([rows, pd.DataFrame(add)], ignore_index=True)
    rows["model"] = name
    return rows


def boot_median(rows: pd.DataFrame, col: str = "ape", B: int = BOOT, seed: int = SEED, mask=None):
    """Scene-clustered bootstrap CI of the median; returns (point, lo, hi, n)."""
    r = rows if mask is None else rows[mask]
    if not len(r):
        return (np.nan,) * 3 + (0,)
    sc, inv = np.unique(r["scene"].to_numpy(), return_inverse=True)
    v = r[col].to_numpy(float)
    ix = [np.flatnonzero(inv == i) for i in range(len(sc))]
    rng = np.random.default_rng(seed)
    st = np.empty(B)
    for b in range(B):
        st[b] = np.nanmedian(v[np.concatenate([ix[i] for i in rng.integers(0, len(sc), len(sc))])])
    return float(np.nanmedian(v)), float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5)), int(len(v))


def paired_delta(a: pd.DataFrame, b: pd.DataFrame, col: str = "ape", B: int = BOOT, seed: int = SEED):
    """median(a) - median(b) over the same rows (same order), paired scene-clustered bootstrap.  Negative = a better."""
    assert len(a) == len(b)
    sc, inv = np.unique(a["scene"].to_numpy(), return_inverse=True)
    va, vb = a[col].to_numpy(float), b[col].to_numpy(float)
    ix = [np.flatnonzero(inv == i) for i in range(len(sc))]
    rng = np.random.default_rng(seed)
    st = np.empty(B)
    for k in range(B):
        j = np.concatenate([ix[i] for i in rng.integers(0, len(sc), len(sc))])
        st[k] = np.nanmedian(va[j]) - np.nanmedian(vb[j])
    return float(np.nanmedian(va) - np.nanmedian(vb)), float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5))


def scan_total_ape(df: pd.DataFrame, est: np.ndarray) -> pd.DataFrame:
    """Per scene: |sum of the kept items' (gated) predicted volumes / GT scored total - 1|.  Scenes below the gate keep the geometric volume (est is given for every row)."""
    g = df.attrs.get("gt_total", {})
    d = pd.DataFrame({"scene": df["scene"].to_numpy(), "est": np.asarray(est, float)})
    s = d.groupby("scene")["est"].sum()
    rows = [{"scene": sc, "ape": abs(v / g[sc] - 1) if g.get(sc, 0) > 0 else np.nan, "signed": v / g[sc] - 1 if g.get(sc, 0) > 0 else np.nan} for sc, v in s.items()]
    return pd.DataFrame(rows).dropna()


def tertile_labels(x: np.ndarray) -> np.ndarray:
    q = np.nanquantile(x, [1 / 3, 2 / 3])
    return np.where(x <= q[0], "small", np.where(x <= q[1], "mid", "large"))
