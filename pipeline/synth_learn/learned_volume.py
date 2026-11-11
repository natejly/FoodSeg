"""Opt-in learned per-item volume: apply a FROZEN checkpoint (model.pkl from `synthlearn_train fit` / `synth_learn.final.freeze`) to feature rows.

Pure table -> table (no foodscan import), so it can be unit-tested and reused by eval.synthlearn_run_meal, which produces the rows with the harness path.

    out = apply(df, "model.pkl", contact_cm2=None, kinds=None, flag_width=None, flag_keep=None)

Gate (which items get the learned volume; every other item keeps the geometric default `fallback_col`, default v_geo_ml, else v_r2_ml):
    default            apply to all items
    contact_cm2 = c    only items whose observed contact with another item, `contact_total_cm2` (features.context_features), is > c  (c = 0: any touching item)
    kinds = {..}       only items whose `kind` is listed (density_table.infer_kind of the name)
    both given         both must hold.  A missing contact / kind value counts as isolated / not listed.
Uncertainty flag: flag_uncertain = (log q90/q10 band width of the quantile models) > threshold.  Threshold = flag_width, or the OOF threshold that keeps the
fraction `flag_keep` of items (FROZEN.json next to the checkpoint, models[<ckpt stem>].width_thr, written by synth_learn.final.freeze); neither -> never flagged.
Columns returned (same index as df): learned_ml (applied ? model volume : fallback), model_ml (always the model's volume), fallback_ml, applied, flag_uncertain,
width, q10, q50, q90 (volumes, mL; NaN if the checkpoint has no quantile models), gate (reason string).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn.model import load_bundle

FALLBACKS = ("v_geo_ml", "v_r2_ml")


def flag_threshold(ckpt, flag_width=None, flag_keep=None):
    """-> width threshold (log q90/q10) or None."""
    if flag_width is not None:
        return float(flag_width)
    if flag_keep is None:
        return None
    ckpt = Path(ckpt)
    fz = ckpt.parent / "FROZEN.json"
    if not fz.exists():
        raise FileNotFoundError(f"flag_keep needs {fz} (written by synth_learn.final.freeze); pass flag_width instead")
    thr = json.loads(fz.read_text())["models"][ckpt.stem]["width_thr"]
    key = str(float(flag_keep))
    if key not in thr:
        raise KeyError(f"flag_keep {flag_keep} not in {sorted(thr)}")
    return float(thr[key])


def gate(df: pd.DataFrame, contact_cm2=None, kinds=None) -> tuple[np.ndarray, np.ndarray]:
    """-> (apply bool array, reason array)."""
    ok = np.ones(len(df), bool)
    why = np.full(len(df), "all", object)
    if contact_cm2 is not None:
        c = df["contact_total_cm2"].to_numpy(float) if "contact_total_cm2" in df else np.zeros(len(df))
        m = np.nan_to_num(c, nan=0.0) > contact_cm2
        why = np.where(ok & ~m, "isolated", why)
        ok &= m
    if kinds is not None:
        k = df["kind"].astype(str).isin(set(kinds)).to_numpy() if "kind" in df else np.zeros(len(df), bool)
        why = np.where(ok & ~k, "kind", why)
        ok &= k
    return ok, why


def apply(df: pd.DataFrame, ckpt, contact_cm2=None, kinds=None, flag_width=None, flag_keep=None, fallback_col: str | None = None) -> pd.DataFrame:
    b = load_bundle(str(ckpt))
    p = b.predict(df)
    fb_col = fallback_col or next((c for c in FALLBACKS if c in df), None)
    if fb_col is None:
        raise KeyError(f"no fallback column among {FALLBACKS} in the feature rows")
    fb = df[fb_col].to_numpy(float)
    if fallback_col is None and "v_r2_ml" in df:                     # v_geo_ml absent / NaN for an item -> shell-model carve
        fb = np.where(np.isfinite(fb), fb, df["v_r2_ml"].to_numpy(float))
    ok, why = gate(df, contact_cm2, kinds)
    thr = flag_threshold(ckpt, flag_width, flag_keep)
    width = p.get("width", np.full(len(df), np.nan))
    out = pd.DataFrame({"model_ml": p["vol"], "fallback_ml": fb, "applied": ok, "gate": why}, index=df.index)
    out["learned_ml"] = np.where(ok, out["model_ml"], out["fallback_ml"])
    out["width"] = width
    out["flag_uncertain"] = (width > thr) if thr is not None else np.zeros(len(df), bool)
    for q in ("q10", "q50", "q90"):
        out[q] = p.get(q, np.full(len(df), np.nan))
    for c in ("scene_id", "item_id"):
        if c in df:
            out.insert(0, c, df[c])
    out.attrs.update(flag_width_thr=thr, fallback_col=fb_col, ckpt=str(ckpt))
    return out
