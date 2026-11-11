"""Shared loaders / stats for the synth error budget (local, numpy only)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RAW = Path("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/synth/raw")
SOFT = json.load(open("/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/sam3d_synth/v3/soft_items.json"))


def gtjson(scene: str) -> dict:
    for p in RAW.glob(f"synth/*/*/scans/{scene}/gt.json"):
        return json.loads(p.read_text())
    raise KeyError(scene)


def load_root(name: str) -> dict:
    """{(scene, id): item dict + scene fields} for RAW/name/scans/*/result.json (items with a gt volume row)."""
    out = {}
    for p in sorted((RAW / name / "scans").glob("*/result.json")):
        r = json.loads(p.read_text())
        sc = p.parent.name
        g = gtjson(sc)
        gti = {int(i["id"]): i for i in g["items"]}
        for it in r["items"]:
            d = dict(it)
            gi = gti.get(it["id"], {})
            for k, kk in (("gt_ml", "volume_ml"), ("off_container", "off_container"), ("source", "source")):
                d.setdefault(k, gi.get(kk))
            d["gt_env_ml"] = gi.get("volume_envelope_ml")
            d["vsf"], d["csf"] = gi.get("visible_surface_frac"), gi.get("contact_surface_frac")
            d["scene"], d["ds"] = sc, ("v4" if sc >= "s001000" else "v3")
            d["container"] = g["container"]["kind"]
            d["sigma_hat"] = it.get("ship_sigma_mm")
            d["sigma_true"] = r.get("sigma_true_mm")
            d["native_auto"] = it["auto"]["1.0"]["ml"] if "auto" in it else None
            d["pose_err"] = r.get("pose_err")
            d["pose_correct"] = r.get("pose_correct")
            out[(sc, it["id"])] = d
    return out


def ape(est, gt):
    return 100 * np.abs(np.asarray(est, float) / np.asarray(gt, float) - 1)


def sgn(est, gt):
    return 100 * (np.asarray(est, float) / np.asarray(gt, float) - 1)


def boot_diff(a, b, scenes, n=10000, seed=0):
    """Scene-clustered paired bootstrap of median(a) - median(b) (a, b: per-item APE arrays on the same items)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    sc = np.asarray(scenes)
    us = np.unique(sc)
    idx = {s: np.nonzero(sc == s)[0] for s in us}
    rng = np.random.default_rng(seed)
    d = np.empty(n)
    for k in range(n):
        pick = rng.integers(0, len(us), len(us))
        ii = np.concatenate([idx[us[j]] for j in pick])
        d[k] = np.median(a[ii]) - np.median(b[ii])
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
