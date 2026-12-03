"""corraudit: shared helpers for the independent audit of the corrfit study (docs/CORRECTION_REFIT_AUDIT.md).

Nothing here fits a model.  Cluster bootstrap (resample clusters = scenes / categories / families / meshes with replacement) of per-item APE
statistics, paired between models on the same draws; per-group tables.  APE = |pred / true - 1| in percent, pred = geom_vol_ml * exp(yhat)
(the definition of eval.corrfit_fit).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EVAL = Path(__file__).resolve().parent
if str(EVAL) not in sys.path:
    sys.path.insert(0, str(EVAL))
if str(EVAL.parent) not in sys.path:
    sys.path.insert(0, str(EVAL.parent))

import corrfit_fit as C  # noqa: E402

REPO = EVAL.parent.parent
ITEMS = REPO / "results" / "corrfit" / "main_items.csv"
OUT = REPO / "results" / "corrfit_audit"
B_DEF, SEED_DEF = 2000, 0


def load(path=ITEMS) -> pd.DataFrame:
    """The corrfit items table through corrfit_fit.load_items (same filtering as the study), plus a `fam` column (SPLIT.json family; == category when unmerged)."""
    df = C.load_items(path)
    df["fam"] = df["family"].astype(str) if "family" in df.columns else df["category"].astype(str)
    return df


def ape(df: pd.DataFrame, yhat) -> np.ndarray:
    pred = df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(yhat, float))
    return 100.0 * np.abs(pred / df["true_vol_ml"].to_numpy(float) - 1.0)


def signed(df: pd.DataFrame, yhat) -> np.ndarray:
    pred = df["geom_vol_ml"].to_numpy(float) * np.exp(np.asarray(yhat, float))
    return 100.0 * (pred / df["true_vol_ml"].to_numpy(float) - 1.0)


def _pct(v):
    v = np.asarray(v, float)
    return [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]


def cluster_boot(apes: dict, clusters, B: int = B_DEF, seed: int = SEED_DEF, refs=("none", "bias_global"), macro_by=None) -> dict:
    """apes: {model: per-item APE array (same rows)}; clusters: per-item cluster label.  Resample clusters with replacement (B draws, shared by all models).
    Per model: mean and median per-item APE (point + 95 % percentile CI) and, when macro_by is given, the macro mean (mean over groups of the group-mean APE,
    groups = macro_by labels of the drawn rows).  Paired deltas (model - ref) for each ref present, with CI and share of draws where the model is better."""
    cl = np.asarray(clusters).astype(str)
    ids = np.unique(cl)
    idx = [np.flatnonzero(cl == c) for c in ids]
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(ids), (B, len(ids)))
    mb = None if macro_by is None else np.asarray(macro_by).astype(str)
    stats = {m: {"mean": np.empty(B), "median": np.empty(B), "macro": np.empty(B)} for m in apes}
    for b in range(B):
        rows = np.concatenate([idx[i] for i in picks[b]])
        for m, a in apes.items():
            v = a[rows]
            stats[m]["mean"][b] = v.mean()
            stats[m]["median"][b] = np.median(v)
            if mb is not None:
                stats[m]["macro"][b] = pd.Series(v).groupby(mb[rows]).mean().mean()
    out = {"n_clusters": int(len(ids)), "n_items": int(len(cl)), "B": B}
    for m, a in apes.items():
        r = {"mean": float(np.mean(a)), "mean_ci": _pct(stats[m]["mean"]), "median": float(np.median(a)), "median_ci": _pct(stats[m]["median"])}
        if mb is not None:
            r["macro"] = float(pd.Series(a).groupby(mb).mean().mean())
            r["macro_ci"] = _pct(stats[m]["macro"])
        for ref in refs:
            if ref not in apes or ref == m:
                continue
            for s in ("mean", "median") + (("macro",) if mb is not None else ()):
                dd = stats[m][s] - stats[ref][s]
                pt = r[s] - (float(np.mean(apes[ref])) if s == "mean" else float(np.median(apes[ref])) if s == "median"
                             else float(pd.Series(apes[ref]).groupby(mb).mean().mean()))
                r[f"d_{s}_vs_{ref}"] = [pt] + _pct(dd) + [float(np.mean(dd < 0))]
        out[m] = r
    return out


def group_table(df: pd.DataFrame, apes: dict, sg: dict, by: str) -> pd.DataFrame:
    """Per value of `by`: n items, scenes, mean / median APE and mean signed error per model."""
    rows = []
    for g, ix in df.groupby(by).indices.items():
        r = {by: g, "n_items": int(len(ix)), "n_scenes": int(df["scene"].iloc[ix].nunique())}
        for m, a in apes.items():
            r[f"{m}_mean"] = float(np.mean(a[ix]))
            r[f"{m}_median"] = float(np.median(a[ix]))
            r[f"{m}_signed"] = float(np.mean(sg[m][ix]))
        rows.append(r)
    return pd.DataFrame(rows).sort_values("n_items", ascending=False).reset_index(drop=True)


def md_table(t: pd.DataFrame, digits: int = 1) -> str:
    """DataFrame -> markdown table (no tabulate dependency)."""
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "nan" if not np.isfinite(v) else f"{v:.{digits}f}"
        return str(v)
    L = ["| " + " | ".join(map(str, t.columns)) + " |", "|" + "---|" * len(t.columns)]
    L += ["| " + " | ".join(cell(v) for v in row) + " |" for row in t.itertuples(index=False)]
    return "\n".join(L)


def fmt_ci(e: dict, s: str = "mean") -> str:
    return f"{e[s]:.1f} [{e[s + '_ci'][0]:.1f}, {e[s + '_ci'][1]:.1f}]"


def fmt_d(e: dict, key: str) -> str:
    if key not in e:
        return ""
    d = e[key]
    return f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"


def jdump(obj, path) -> None:
    def conv(o):
        if isinstance(o, dict):
            return {str(k): conv(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [conv(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return None if not np.isfinite(o) else float(o)
        if isinstance(o, np.integer):
            return int(o)
        return o
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(conv(obj), indent=1))
