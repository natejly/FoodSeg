"""Load feature dirs (features.csv + grids.npz as written by eval.synthlearn_extract --merge), item filter, scene / asset folds."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MIN_GT_ML = 1.0


def load(dirs, min_gt: float = MIN_GT_ML):
    """-> (df, grids): harness items with GT > min_gt mL from every dir; df['scene'] = '<dirname>:<scene_id>' (unique across dirs),
    df['asset'] = lbl_asset_id or '' (procedural items); grids[i] belongs to df row i."""
    frames, gs = [], []
    for d in map(Path, dirs):
        df = pd.read_csv(d / "features.csv")
        z = np.load(d / "grids.npz")
        h = df[df["harness_ok"] == 1].reset_index(drop=True).copy()
        pos = {(s, int(i)): k for k, (s, i) in enumerate(zip(z["scene_id"], z["item_id"]))}
        gi = np.array([pos[(s, int(i))] for s, i in zip(h["scene_id"], h["item_id"])])
        h["scene"] = d.name + ":" + h["scene_id"].astype(str)
        h["src_dir"] = d.name
        keep = (h["lbl_gt_ml"] > min_gt).to_numpy()
        frames.append(h[keep].reset_index(drop=True))
        gs.append(z["grids"][gi[keep]])
    df = pd.concat(frames, ignore_index=True).copy()
    df["asset"] = df["lbl_asset_id"].fillna("").astype(str)
    return df, np.concatenate(gs)


def make_folds(df: pd.DataFrame, k: int = 5, seed: int = 0, mode: str = "strict"):
    """List of (train_idx, test_idx), every item in exactly one test fold.
    mode='scene' : scenes assigned to folds at random (GroupKFold-like; the same mesh asset may sit in train and test).
    mode='strict': mesh-asset items go to the fold of their asset (greedy balanced), procedural items to the fold of their scene; train = the other
                   folds' items whose scene holds no test item, so train and test are disjoint in scenes AND mesh assets (~60 % of items train)."""
    rng = np.random.default_rng(seed)
    scene = df["scene"].to_numpy()
    us = np.unique(scene)
    sf = dict(zip(us, rng.permutation(len(us)) % k))
    if mode == "scene":
        f = np.array([sf[s] for s in scene])
        return [(np.flatnonzero(f != i), np.flatnonzero(f == i)) for i in range(k)]
    asset = df["asset"].to_numpy()
    ua, cnt = np.unique(asset[asset != ""], return_counts=True)
    load_, af = np.zeros(k), {}
    for j in np.argsort(-cnt, kind="stable"):                      # greedy: biggest asset to the lightest fold
        i = int(np.argmin(load_))
        af[ua[j]] = i
        load_[i] += cnt[j]
    f = np.array([af[a] if a != "" else sf[s] for a, s in zip(asset, scene)])
    out = []
    for i in range(k):
        bad = np.unique(scene[f == i])
        out.append((np.flatnonzero((f != i) & ~np.isin(scene, bad)), np.flatnonzero(f == i)))
    return out
