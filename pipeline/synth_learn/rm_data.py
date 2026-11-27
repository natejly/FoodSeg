"""Training / evaluation tables from the stored run_meal results (eval.runmeal_learned_run JSONs).

    items, scenes, classes, gts = build(load_results(ROOT, cond, sets))

items   one row per kept pipeline item: features (rm_features.item_table incl. contact extras) + target columns
          set, cond, scene (= '<set>:<scene id>'), target_ml (sum of the GT items it covers), n_gt (how many), orphan (n_gt == 0), asset, gt_source, touch / stacked, container (bowl / plate)
scenes  one row per scene (also scenes without a kept item): gt_total_ml (all scored GT items), n_gt_scored, n_items, v_sum (sum of every pipeline item volume), container, status
classes one row per (scene, name) present in the pipeline: class aggregates + gt_ml (sum of the scored GT items of that name; NaN when the GT has no such class)
gts     one row per scored GT item: status (matched / dropped / no lifted points / other), owner, volume, name, touch, source, container
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from synth_learn import rm_features as F

STACK_TOUCH = 0.02          # GT 'stacked / touching': > 2 % of the item's surface points within 3 mm of another item


def load_results(root, cond: str, sets=None) -> tuple[list[dict], list[str]]:
    """-> (results without error, names of errored scenes)."""
    out, bad = [], []
    for d in sorted((Path(root) / cond).glob("*")):
        if not d.is_dir() or (sets is not None and d.name not in sets):
            continue
        for f in sorted(d.glob("*.json")):
            r = json.loads(f.read_text())
            if "error" in r:
                bad.append(f"{d.name}:{r.get('scene', f.stem)}")
            else:
                out.append(r)
    return out, bad


def build(results: list[dict]):
    irows, srows, grows, parts = [], [], [], []
    for r in results:
        sc = f"{r['set']}:{r['scene']}"
        ex = {int(k): v for k, v in (r.get("extras") or {}).items()}
        m = r.get("gt_match") or {"items": {}, "gt_items": [], "scored_total_ml": float("nan"), "container": None}
        it = F.item_table(r, ex, scene=sc)
        if len(it):
            mi = {int(k): v for k, v in m["items"].items()}
            for col, key, dflt in (("n_gt", "n_gt", 0), ("target_ml", "target_ml", np.nan), ("asset", "asset", ""), ("gt_source", "gt_source", ""), ("touch", "touch", 0.0)):
                it[col] = [mi.get(int(i), {}).get(key, dflt) for i in it["item_id"]]
            it["orphan"] = it["n_gt"] == 0
            it["stacked"] = it["touch"] > STACK_TOUCH
            it["container"] = "bowl" if m.get("container") == "bowl" else "plate"
            it["set"], it["cond"] = r["set"], r["cond"]
            irows.append(it)
        srows.append({"scene": sc, "set": r["set"], "cond": r["cond"], "gt_total_ml": m["scored_total_ml"], "n_gt_scored": sum(g["scored"] for g in m["gt_items"]),
                      "n_items": len(r["items"]), "v_sum": float(sum(max(i.get("volume_ml") or 0.0, 0.0) for i in r["items"])), "container": "bowl" if m.get("container") == "bowl" else "plate",
                      "status": r.get("status"), "seconds": r.get("seconds"), "pipeline_version": r.get("pipeline_version")})
        for g in m["gt_items"]:
            if g["scored"]:
                grows.append({"scene": sc, "set": r["set"], "cond": r["cond"], "gt_id": g["id"], "name": g["name"], "gt_ml": g["volume_ml"], "status": g["status"], "owner": g["owner"],
                              "touch": g["touch"], "stacked": g["touch"] > STACK_TOUCH, "source": g["source"], "asset": g["asset"], "container": "bowl" if m.get("container") == "bowl" else "plate"})
    items = pd.concat(irows, ignore_index=True) if irows else pd.DataFrame()
    scenes, gts = pd.DataFrame(srows), pd.DataFrame(grows)
    classes = pd.DataFrame()
    if len(items):
        sagg = F.agg_scene(items)
        scenes = scenes.merge(sagg.drop(columns=[c for c in ("v_sum", "n_items") if c in sagg]), on="scene", how="left")
        classes = F.agg_class(items)
        gcl = gts.groupby(["scene", "name"]).agg(gt_ml=("gt_ml", "sum"), n_gt=("gt_id", "size")).reset_index()
        classes = classes.merge(gcl, on=["scene", "name"], how="left")
        cm = scenes.set_index("scene")[["set", "cond", "container"]]
        classes = classes.join(cm, on="scene")
    return items, scenes, classes, gts


def scored_items(items: pd.DataFrame) -> pd.DataFrame:
    """Rows with a GT target (covering at least one scored GT item, target > 1 mL)."""
    return items[(items["n_gt"] >= 1) & (items["target_ml"] > 1.0)].reset_index(drop=True)


def scene_folds(df: pd.DataFrame, k: int = 5, seed: int = 0, mode: str = "strict"):
    """Folds of an item table (scene, asset columns) - mode 'strict': disjoint in scenes AND mesh assets (synth_learn.data.make_folds); 'scene': disjoint in scenes."""
    from synth_learn.data import make_folds
    return make_folds(df, k, seed, mode)


def group_folds(scenes, k: int = 5, seed: int = 0):
    """Scene-grouped folds for scene / class level tables (list of (train_idx, test_idx)); assets cannot be separated at scene level, stated in the report."""
    scenes = np.asarray(scenes)
    us = np.unique(scenes)
    f = dict(zip(us, np.random.default_rng(seed).permutation(len(us)) % k))
    fi = np.array([f[s] for s in scenes])
    return [(np.flatnonzero(fi != i), np.flatnonzero(fi == i)) for i in range(k)]
