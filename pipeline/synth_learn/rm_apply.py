"""Apply a frozen run_meal-learned checkpoint to item tables (shared by synth_learn.apply, the scoring stage and the tests).

predict_tables(models, meta, items) -> (items_out, classes_out, scenes_out) with the corrected volumes, calibrated 80 % intervals and the uncertainty flag at item,
food-class-on-dish and dish-total level.  Gate: a scene is corrected only when run_meal kept TWO OR MORE items (`gate_min_items`); every other row keeps its
pipeline volume (v_learned == v_pipe, applied False), so single-item scans are bit-identical.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from synth_learn import rm_features as F
from synth_learn import rm_model as M

KEEP_DEFAULT = "0.8"


def _flag_thr(meta: dict, level: str, keep: str = KEEP_DEFAULT):
    return (meta.get("width_thr", {}).get(level) or {}).get(keep)


def _apply_level(b: M.Bundle, df: pd.DataFrame, gate: np.ndarray, base: str, thr, prefix: str) -> dict:
    n = len(df)
    out = {f"{prefix}": df[base].to_numpy(float).copy(), f"{prefix}_q10": np.full(n, np.nan), f"{prefix}_q90": np.full(n, np.nan), f"{prefix}_width": np.full(n, np.nan),
           f"{prefix}_flag": np.zeros(n, bool), f"{prefix}_applied": gate.copy()}
    if gate.any():
        p = b.predict(df[gate])
        out[prefix][gate] = p["vol"]
        out[f"{prefix}_q10"][gate], out[f"{prefix}_q90"][gate], out[f"{prefix}_width"][gate] = p["q10"], p["q90"], p["width"]
        if thr is not None:
            out[f"{prefix}_flag"][gate] = p["width"] > thr
    return out


def predict_tables(models: dict, meta: dict, items: pd.DataFrame):
    gmin = int(meta.get("gate_min_items", 2))
    it = items.copy()
    gate = (it["s_n_items"].to_numpy(float) >= gmin) if "s_n_items" in it else np.zeros(len(it), bool)
    for key, pre in (("item", "v_learned"), ("item_noname", "v_noname")):
        if key in models:
            for k, v in _apply_level(models[key], it, gate, "v_pipe", _flag_thr(meta, key), pre).items():
                it[k] = v
    cl = F.agg_class(it) if len(it) else pd.DataFrame()
    sc = F.agg_scene(it) if len(it) else pd.DataFrame()
    if len(it):
        add = it.groupby(["scene", "name"])[[c for c in ("v_learned", "v_noname") if c in it]].sum().rename(columns={"v_learned": "v_item_sum", "v_noname": "v_noname_item_sum"}).reset_index()
        cl = cl.merge(add, on=["scene", "name"], how="left")
        sadd = it.groupby("scene")[[c for c in ("v_learned", "v_noname") if c in it]].sum().rename(columns={"v_learned": "v_item_sum", "v_noname": "v_noname_item_sum"}).reset_index()
        sc = sc.merge(sadd, on="scene", how="left")
        for df_, lvl, base, ngate in ((cl, "class", "v_sum", "sc_n_items"), (sc, "scene", "v_sum", "n_items")):
            g = df_[ngate].to_numpy(float) >= gmin
            for key, pre in ((lvl, f"v_{lvl}_model"), (f"{lvl}_noname", f"v_{lvl}_noname")):
                if key in models:
                    for k, v in _apply_level(models[key], df_, g, base, _flag_thr(meta, key), pre).items():
                        df_[k] = v
    return it, cl, sc
