"""Features of the learned correction on the REAL `foodscan.run_meal` output (no ground truth, no harness).

Everything is computed from (a) the run_meal result dict (items + support block) and (b) optionally `<scan_dir>/lift.npz` that run_meal writes
(fused cloud, per-point item label, number of frame votes) for the neighbour-contact / view-coverage extras.  The same functions run at training
time (eval.runmeal_learned_run stores `extras` in the result JSON) and at apply time (synth_learn.apply), so there is no train / inference skew.

Label information (the ONLY name information used): the item `name` / `kind` that run_meal carries (in the benchmark these are the oracle food names
that were also the SAM 3 prompts; in a real scan they would be the namer / VLM output).  Columns that depend on it are listed in NAME_COLS and are
dropped by the `use_name=False` ablation (`feature_columns`).
"""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

KINDS = ["pieces", "pile", "single", "solid", "puree", "liquid", "topping", "leaf"]
FLOOR_ML = 1.0                                   # pipeline volume floor for the log ratio base
# item-dict keys never used as features (identifiers, strings handled elsewhere, mass / nutrition: derived from the volume and the name)
SKIP_PREFIX = ("density", "mass_g", "mass_rule", "mass_conf", "kcal", "protein", "carb", "fat_g", "nutrition", "fdc", "volume_ml_before")
NAME_DEP = {"envelope_ratio", "volume_solid_est_ml", "mass_volume_ml"}       # computed from the kind of the name
RESERVED = {"id", "name", "scene", "item_id"}
# Wall-clock columns (pose-refinement runtime: s_rf_timing_fit_solve_s / _check_s / _final_solve_s, s_rf_total_s). They differ between any two runs of the same scan (2x slower node), so a
# model must never see them: feature_columns drops them (training and agg_cols alike). The tables still carry them (the first checkpoint stack_sam.pkl was trained on them).
WALLCLOCK_RE = re.compile(r"timing|elapsed|seconds|wall_?clock|(^|_)total_s$|_solve_s$|_check_s$", re.I)


def is_wallclock(col: str) -> bool:
    return bool(WALLCLOCK_RE.search(col))


def _num(v):
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float, np.integer, np.floating)) and math.isfinite(float(v)):
        return float(v)
    return None


def flat_num(d, prefix: str = "", depth: int = 2) -> dict:
    """Scalar numeric / bool leaves of nested dicts as {prefix+key: float}; lists, strings, None are skipped."""
    out = {}
    if not isinstance(d, dict):
        return out
    for k, v in d.items():
        x = _num(v)
        if x is not None:
            out[f"{prefix}{k}"] = x
        elif isinstance(v, dict) and depth > 1:
            out.update(flat_num(v, f"{prefix}{k}_", depth - 1))
    return out


# Files that cannot change the geometry/volume features a checkpoint was trained on (naming, name->density/nutrition lookup, the opt-in dish model, the CLI wrapper):
# an edit there (other agents work on them) must not void a frozen checkpoint. dish_subtract is opt-in: a checkpoint trained without it must not be run with it.
FINGERPRINT_SKIP = frozenset({"main.py", "matching.py", "nutrition.py", "naming.py", "naming_variants.py", "naming_signals.py", "name_fusion.py", "test_specific_beats_vague.py", "dish_subtract.py",
                              "multisource.py", "name_hedge.py", "semantic_match.py",
                              "gpt_assist.py", "kcal_fallback.py"})   # gpt_assist.py: opt-in kcal/g helper, imported lazily by main.py / eval scripts only, not on the geometry path (never by run_meal or the geometry modules)
# kcal_fallback.py: name -> per-100 g nutrition only (LLM ingredient breakdown for names the table cannot price); imported lazily by main.py and eval scripts, by no geometry or mass module
# multisource.py (opt-in extra density sources, mass only), name_hedge.py / semantic_match.py (eval-only name arms; imported by nothing in foodscan) are new files the frozen plated checkpoint
# never saw: skipping them restores the tree they were absent from. Checked bit-identical, results/plated_volume/ADOPTED_STACK.md.
# density_table.py cannot be skipped (the checkpoint's hash includes its old bytes); its one edit (a branch gated on matching.ext_sources(), empty at the default level, mass only) is
# accepted instead through FINGERPRINT_ALIASES: checkpoint fingerprint -> {fingerprint of a later tree whose geometry code is verified identical: why}. A new edit to any other file refuses again.
HEAD_C1A97DAB_FP = "ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb"
HEAD_C1A97DAB_WHY = ("c1a97dab: foodscan/gpt_assist.py added (a8b737cf, a4c78edd; now skipped) and calibrate.py, depth_upsample.py, underside.py deleted by 28a5d322 (imported by no remaining foodscan module). "
                     "Replay of the stored SAM 3 dumps of the 120 v7h scenes with a git-archive of c1a97dab (Bouchet, 2026-12-02, headrun_c1a97dab): predicted volumes identical to the stored 8764833e run "
                     "for all items (A0 246/246, A1 464/464, max abs diff 0, all 120 dish totals identical); strict per-item scores of both checkpoints reproduced (v1 31.96, v2 31.84); results/plated_volume/ADOPTED_STACK.md")
PLATED_STACK_V2_FP = "3987048bfb2fcfe8ba0f42550d6e99b1eb8b83f335fea6cc43edf82365e6d6a2"   # meta["pipeline_version"] of results/plated_volume/frozen/stack_sam_v2.pkl (the adopted checkpoint); a numpy-2 test checks it against the pickle
FINGERPRINT_ALIASES = {"ab7f57618149e1c5e6cdc796c086734dd60e01ce404fd2e6d925c2ae37f72698": {
    "e1e47703432cb2ab00ba362e4da1ccee090b9a506571ce7a42a4961684e2aefa": "density_table.lookup multisource branch (mass only); feature vectors bit-identical on 22 pool scenes, results/plated_volume/ADOPTED_STACK.md",
    "3987048bfb2fcfe8ba0f42550d6e99b1eb8b83f335fea6cc43edf82365e6d6a2": "7124680a run_meal.py plated_gate hook: default None; when set, only picks merge/generic_prompt/learned_correction from the names before segmentation, no change to geometry, carve or feature code (git diff 7124680a~1 7124680a -- pipeline/foodscan; main.py is skipped)",
    HEAD_C1A97DAB_FP: HEAD_C1A97DAB_WHY},
    # stack_sam_v2.pkl (the checkpoint main.PLATED_STACK_CKPT points at; its own fingerprint is PLATED_STACK_V2_FP)
    PLATED_STACK_V2_FP: {HEAD_C1A97DAB_FP: HEAD_C1A97DAB_WHY}}


def pipeline_fingerprint(foodscan_dir: str | Path | None = None) -> str:
    """sha256 over the (sorted) source of the foodscan package in use, less FINGERPRINT_SKIP: the 'pipeline version' a checkpoint was trained against."""
    if foodscan_dir is None:
        import importlib.util
        spec = importlib.util.find_spec("foodscan")
        if spec is None or not spec.submodule_search_locations:
            return "unavailable"
        foodscan_dir = list(spec.submodule_search_locations)[0]
    h = hashlib.sha256()
    for p in sorted(Path(foodscan_dir).glob("*.py")):
        if p.name in FINGERPRINT_SKIP:
            continue
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------ contact / coverage extras from lift.npz
def _merge_map(result: dict) -> dict:
    return {int(k): int(v) for k, v in (((result.get("support") or {}).get("merge") or {}).get("merged") or {}).items()}


def contact_extras(result: dict, lift_path, radius: float = 0.003, cap: int = 3000, k: int = 16) -> dict:
    """{item id: {...}} neighbour contact, view coverage and position of every kept item, from lift.npz (labels after run_meal's merge map)."""
    from scipy.spatial import cKDTree
    z = np.load(lift_path)
    xyz = z["xyz"].astype(float)
    lab = z["lift_label"].astype(int)
    nv = z["lift_nvotes"].astype(int)
    mp = _merge_map(result)
    if mp:
        lab0 = lab.copy()
        for s_, d_ in mp.items():
            lab[lab0 == s_] = d_
    items = result.get("items", [])
    ids = [int(it["id"]) for it in items]
    food = (lab > 0) & (lab < 252)
    n_up = np.array(result.get("plane_normal", [0.0, 1.0, 0.0]), float)
    n_up /= max(np.linalg.norm(n_up), 1e-9)
    if food.any() and (xyz[food] @ n_up).mean() < np.percentile(xyz @ n_up, 5):
        n_up = -n_up
    e1 = np.cross(n_up, [1.0, 0.0, 0.0] if abs(n_up[0]) < 0.9 else [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n_up, e1)
    fx, flab = xyz[food], lab[food]
    tree = cKDTree(fx) if len(fx) else None
    uv_all = np.c_[fx @ e1, fx @ e2] if len(fx) else np.zeros((0, 2))
    centre = uv_all.mean(0) if len(uv_all) else np.zeros(2)
    by_id = {int(it["id"]): it for it in items}
    rng = np.random.default_rng(0)
    out = {}
    for i in ids:
        m = np.flatnonzero(lab == i)
        e = {"lift_pts": float(len(m)), "nv_mean": float(nv[m].mean()) if len(m) else float("nan"),
             "nv_ge3_frac": float((nv[m] >= 3).mean()) if len(m) else float("nan"), "contact_frac": 0.0, "n_nbr": 0.0, "nbr_vol_ml": 0.0,
             "nbr_height_max_mm": 0.0, "h_minus_nbr_mm": float("nan"), "ctr_dist_mm": float("nan"), "ext_mm": float("nan")}
        if len(m) and tree is not None:
            sub = m if len(m) <= cap else rng.choice(m, cap, replace=False)
            d, j = tree.query(xyz[sub], k=max(2, min(k, len(fx))), distance_upper_bound=radius)
            ok = np.isfinite(d) & (j < len(fx))
            jl = np.where(ok, flab[np.minimum(j, len(fx) - 1)], -1)
            other = ok & (jl != i)
            e["contact_frac"] = float(other.any(1).mean())
            nbrs = sorted({int(x) for x in jl[other] if int(x) in by_id})
            e["n_nbr"] = float(len(nbrs))
            if nbrs:
                e["nbr_vol_ml"] = float(sum(by_id[x].get("volume_ml") or 0.0 for x in nbrs))
                hn = max((by_id[x].get("height_max_mm") or 0.0) for x in nbrs)
                e["nbr_height_max_mm"] = float(hn)
                e["h_minus_nbr_mm"] = float((by_id[i].get("height_max_mm") or 0.0) - hn)
            uv = np.c_[xyz[m] @ e1, xyz[m] @ e2]
            e["ctr_dist_mm"] = float(1e3 * np.linalg.norm(uv.mean(0) - centre))
            e["ext_mm"] = float(1e3 * np.sqrt(max(np.ptp(uv[:, 0]) * np.ptp(uv[:, 1]), 0.0)))
        out[i] = e
    return out


# ------------------------------------------------------------------ tables
def scene_features(result: dict) -> dict:
    s = result.get("support") or {}
    f = {"s_frames": float(result.get("frames") or 0), "s_n_dropped": float(len(result.get("dropped_items") or [])),
         "s_n_items": float(len(result.get("items") or [])), "s_n_merge_src": float(len(_merge_map(result)))}
    f.update(flat_num(s.get("carve"), "s_carve_", 1))
    f.update(flat_num(s.get("views"), "s_view_", 1))
    f.update(flat_num(s.get("plane"), "s_plane_", 1))
    rf = (s.get("pose_correct") or {}).get("refine") or {}
    f.update(flat_num(rf, "s_rf_", 2))
    f["s_rf_accepted"] = float(rf.get("mode") == "refine") if rf else float("nan")
    ds = s.get("dish_surface") or {}
    f.update(flat_num(ds, "s_ds_", 2))
    st = str(ds.get("status", "")) if ds else ""
    f.update(s_ds_present=float(bool(ds)), s_ds_ok=float(st == "ok"), s_ds_rev=float(st.startswith("rev") or bool(ds.get("curved"))), s_ds_fallback=float(st.startswith("fallback")))
    f.update(flat_num(s.get("lift"), "s_lift_", 1))
    f.update(flat_num(s.get("mask_evidence"), "s_mev_", 1))
    f.update(flat_num(s.get("merge"), "s_merge_", 1))
    return f


def item_table(result: dict, extras: dict | None = None, scene: str | None = None) -> pd.DataFrame:
    """One row per kept run_meal item: `v_pipe` (reported volume_ml), name, kind, item + scene + contact features.  No ground truth."""
    sc = scene or result.get("scan") or result.get("scene") or ""
    sf = scene_features(result)
    items = result.get("items", [])
    tot = float(sum(max(it.get("volume_ml") or 0.0, 0.0) for it in items))
    mpm = {}
    for src, dst in _merge_map(result).items():
        mpm[dst] = mpm.get(dst, 0) + 1
    rows = []
    for it in items:
        r = {"scene": sc, "item_id": int(it["id"]), "name": str(it.get("name", "")), "kind": str(it.get("kind", "pile")), "v_pipe": float(it.get("volume_ml") or 0.0)}
        for key, v in it.items():
            if key in RESERVED or key.startswith(SKIP_PREFIX):
                continue
            x = _num(v)
            if x is not None:
                r[key] = x
            elif isinstance(v, dict) and key in ("hull_feat", "support_local", "partition"):
                r.update(flat_num(v, {"hull_feat": "hf_", "support_local": "sl_", "partition": "pt_"}[key], 1))
        r.update(sf)
        if extras and int(it["id"]) in extras:
            r.update({f"x_{k}": v for k, v in extras[int(it["id"])].items()})
        r["x_n_merged_into"] = float(mpm.get(int(it["id"]), 0))
        r["x_scene_vol_ml"] = tot
        r["x_vol_share"] = r["v_pipe"] / tot if tot > 0 else float("nan")
        rows.append(r)
    df = pd.DataFrame(rows)
    if len(df):
        df["x_vol_rank"] = df["v_pipe"].rank(ascending=False, method="min")
        df["x_n_same_name"] = df.groupby("name")["v_pipe"].transform("size").astype(float)
        c, h, e, env = (df.get(k) for k in ("carve_model_ml", "hidden_ml", "volume_carved_ml", "volume_envelope_ml"))
        d = lambda a, b: np.where(np.asarray(b, float) > 1e-6, np.asarray(a, float) / np.maximum(np.asarray(b, float), 1e-6), np.nan)
        if c is not None and h is not None:
            df["d_hidden_frac"] = d(h.fillna(0), c)
        if e is not None and env is not None:
            df["d_carve_over_env"] = d(e, env)
        if "footprint_cm2" in df and "height_mm" in df:
            df["d_fill"] = d(df["v_pipe"] * 10.0, df["footprint_cm2"] * df["height_mm"])
            df["d_mean_h_mm"] = d(df["v_pipe"] * 10.0, df["footprint_cm2"])
        if "height_max_mm" in df and "height_mm" in df:
            df["d_peak_ratio"] = d(df["height_max_mm"], df["height_mm"])
        df["log_v_pipe"] = np.log(np.maximum(df["v_pipe"], FLOOR_ML))
        for k in KINDS:
            df[f"kind_{k}"] = (df["kind"] == k).astype(float)
    return df


NAME_COLS = {"kind", "name", "envelope_ratio", "volume_solid_est_ml", "mass_volume_ml"} | {f"kind_{k}" for k in KINDS}


def feature_columns(cols, use_name: bool = True) -> list[str]:
    """Numeric feature columns of an item table: everything except identifiers / targets / strings, minus NAME_COLS when use_name is False."""
    drop = RESERVED | {"v_pipe", "kind", "name", "scene", "item_id", "target_ml", "n_gt", "orphan", "asset", "gt_source", "stacked", "container", "set", "cond", "size", "touch"}
    out = [c for c in cols if c not in drop and not c.startswith(("gt_", "lbl_")) and not is_wallclock(c)]
    if not use_name:
        out = [c for c in out if c not in NAME_COLS]
    return out


def agg_scene(df_items: pd.DataFrame) -> pd.DataFrame:
    """Scene-level features: sums / counts / extremes of the item rows + the (broadcast) scene columns.  One row per scene."""
    g = df_items.groupby("scene")
    base = {"v_sum": g["v_pipe"].sum(), "n_items": g.size().astype(float), "v_max": g["v_pipe"].max(), "v_min": g["v_pipe"].min()}
    for c, nm in (("volume_envelope_ml", "env"), ("volume_carved_ml", "carved"), ("carve_model_ml", "cmodel"), ("hidden_ml", "hidden"), ("footprint_cm2", "fp"), ("carve_interface_cm2", "iface"),
                  ("x_contact_frac", "contact"), ("height_max_mm", "hmax"), ("x_n_nbr", "nnbr")):
        if c in df_items:
            base[f"{nm}_sum" if nm in ("env", "carved", "cmodel", "hidden", "fp", "iface") else f"{nm}_mean"] = g[c].sum() if nm in ("env", "carved", "cmodel", "hidden", "fp", "iface") else g[c].mean()
    for k in KINDS:
        base[f"frac_kind_{k}"] = g[f"kind_{k}"].mean() if f"kind_{k}" in df_items else np.nan
    base["n_merged"] = g["x_n_merged_into"].sum() if "x_n_merged_into" in df_items else np.nan
    out = pd.DataFrame(base)
    out["v_top_share"] = out["v_max"] / out["v_sum"].clip(lower=1e-6)
    out["log_v_sum"] = np.log(out["v_sum"].clip(lower=FLOOR_ML))
    scols = [c for c in df_items.columns if c.startswith("s_")]
    if scols:
        out = out.join(g[scols].first())
    return out.reset_index().rename(columns={"index": "scene"})


def agg_class(df_items: pd.DataFrame) -> pd.DataFrame:
    """Class-on-dish features: one row per (scene, name): sums over the same-name items + the scene aggregates."""
    sc = agg_scene(df_items).set_index("scene").add_prefix("sc_")
    g = df_items.groupby(["scene", "name"])
    out = pd.DataFrame({"v_sum": g["v_pipe"].sum(), "n_items": g.size().astype(float), "v_max": g["v_pipe"].max()})
    for c, nm in (("volume_envelope_ml", "env"), ("volume_carved_ml", "carved"), ("hidden_ml", "hidden"), ("footprint_cm2", "fp")):
        if c in df_items:
            out[f"{nm}_sum"] = g[c].sum()
    for c, nm in (("x_contact_frac", "contact"), ("height_max_mm", "hmax"), ("x_n_nbr", "nnbr"), ("d_fill", "fill"), ("x_n_merged_into", "merged")):
        if c in df_items:
            out[f"{nm}_mean"] = g[c].mean()
    out["kind"] = g["kind"].first()
    for k in KINDS:
        out[f"kind_{k}"] = (out["kind"] == k).astype(float)
    out = out.reset_index()
    out = out.join(sc, on="scene")
    out["log_v_sum"] = np.log(out["v_sum"].clip(lower=FLOOR_ML))
    out["share"] = out["v_sum"] / out["sc_v_sum"].clip(lower=1e-6)
    return out
