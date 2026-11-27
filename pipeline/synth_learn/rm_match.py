"""Match run_meal items to GT items on a synthetic scene (evaluation / training targets only; never an input feature).

Rule (inverse of eval.final_synth_run.gt_ids, which maps item -> GT by majority label of the item's points): every lift point (labels after run_meal's
merge map) is assigned the GT instance of the nearest GT surface point within 4 mm (gt/points.npz).  A scored GT item g (volume > 1 mL, on the dish) is OWNED
by the pipeline label with the highest IoU between its lift points and g's (both counted on the lift points within 4 mm of the GT surface).  For a kept pipeline item i:
    target_ml = sum of the shipped volume_ml of the scored GT items it owns   (a merged item covers several: n_gt = how many)
    n_gt = 0                                                                  -> orphan (a fragment / false positive; no target)
With GT masks this is exact (lift label = GT id; merged same-name instances are owned by the survivor).  GT items owned by a label that is not a kept
item are unmatched, with status 'dropped' (fewer than min_item_points above the support), 'no lifted points', or 'other'.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SCORED_MIN_ML = 1.0
TOUCH_MM = 3.0
MIN_OWN_PTS = 20
MATCH_MM = 5.0


def gt_items(gt: dict) -> list[dict]:
    out = []
    for it in gt["items"]:
        out.append({"id": int(it["id"]), "name": it["name"], "source": it.get("source"), "asset": it.get("asset_id") or "", "volume_ml": float(it["volume_ml"]),
                    "env_ml": float(it.get("volume_envelope_ml") or it["volume_ml"]), "off_container": bool(it.get("off_container")),
                    "scored": bool(float(it["volume_ml"]) > SCORED_MIN_ML and not it.get("off_container"))})
    return out


def gt_touch(points_npz, ids) -> dict:
    """{GT item id: fraction of its surface points within 3 mm of another item's points} (GT 'stacked / touching' flag, evaluation subsets only)."""
    from scipy.spatial import cKDTree
    z = np.load(points_npz)
    xyz, lab = z["xyz"].astype(float), z["label"].astype(int)
    m = (lab > 0) & (lab < 252)
    xyz, lab = xyz[m], lab[m]
    tree = cKDTree(xyz)
    rng = np.random.default_rng(0)
    out = {}
    for g in ids:
        idx = np.flatnonzero(lab == g)
        if not len(idx):
            out[g] = 0.0
            continue
        sub = idx if len(idx) <= 1500 else rng.choice(idx, 1500, replace=False)
        d, j = tree.query(xyz[sub], k=12, distance_upper_bound=TOUCH_MM * 1e-3)
        ok = np.isfinite(d) & (j < len(xyz))
        other = ok & (lab[np.minimum(j, len(xyz) - 1)] != g)
        out[g] = float(other.any(1).mean())
    return out


def reg_icp(src, dst, iters: int = 30, trim: float = 0.8):
    """Rigid trimmed ICP src -> dst, (R, t) with x' = x R^T + t (same as eval.sam3d_synth_prep.reg_icp): the fused cloud is up to 1-2 cm off the GT frame (pose drift)."""
    from scipy.spatial import cKDTree
    R, t, tree = np.eye(3), np.zeros(3), cKDTree(dst)
    for _ in range(iters):
        s_ = src @ R.T + t
        d, j = tree.query(s_)
        k = d <= np.quantile(d, trim)
        a, b = s_[k], dst[j[k]]
        ma, mb = a.mean(0), b.mean(0)
        u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
        Ri = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
        R, t = Ri @ R, Ri @ t + (mb - Ri @ ma)
    return R, t


def match_scene(result: dict, lift_path, scene_dir, identity: bool = False) -> dict:
    """-> {gt_items: [...], items: {item id: {...target...}}, unmatched: [...], scored_total_ml, container}. scene_dir has gt.json and gt/points.npz."""
    from scipy.spatial import cKDTree
    sd = Path(scene_dir)
    gt = json.loads((sd / "gt.json").read_text())
    G = gt_items(gt)
    by_gt = {g["id"]: g for g in G}
    z = np.load(lift_path)
    xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
    mp = {int(k): int(v) for k, v in (((result.get("support") or {}).get("merge") or {}).get("merged") or {}).items()}
    if mp:
        lab0 = lab.copy()
        for s_, d_ in mp.items():
            lab[lab0 == s_] = d_
    pz = np.load(sd / "gt/points.npz")
    gxyz, glab = pz["xyz"].astype(float), pz["label"].astype(int)
    kept = {int(it["id"]) for it in result.get("items", [])}
    dropped = {int(d["id"]) for d in (result.get("dropped_items") or [])}
    keep = np.flatnonzero((lab > 0) & (lab < 252))
    owner = {}
    if identity:     # GT instance masks: the lift label IS the GT id (after run_meal's same-name merge), exact
        present = set(np.unique(lab[keep]).tolist())
        for g in by_gt:
            owner[g] = mp.get(g, g) if (g in present or g in mp) else None
    else:            # SAM masks: register the fused food points to the GT frame (rigid trimmed ICP), nearest GT point within 5 mm, owner = highest-IoU pipeline label
        gfood = np.flatnonzero((glab > 0) & (glab < 252))
        rng = np.random.default_rng(0)
        if len(keep) >= 50 and len(gfood) >= 50:
            sk = rng.choice(keep, min(len(keep), 8000), replace=False)
            sg = rng.choice(gfood, min(len(gfood), 8000), replace=False)
            R, t = reg_icp(xyz[sk], gxyz[sg])
            tree = cKDTree(gxyz[gfood])
            d, j = tree.query(xyz[keep] @ R.T + t, distance_upper_bound=MATCH_MM * 1e-3)
            ok = np.isfinite(d) & (j < len(gfood))
            gl = np.where(ok, glab[gfood][np.minimum(j, len(gfood) - 1)], -1)
        else:
            ok, gl = np.zeros(len(keep), bool), np.full(len(keep), -1)
        cnt: dict = {}
        for L, g in zip(lab[keep][ok], gl[ok]):
            cnt[(int(g), int(L))] = cnt.get((int(g), int(L)), 0) + 1
        n_g, n_l = {}, {}
        for (g, L), n in cnt.items():
            n_g[g] = n_g.get(g, 0) + n
            n_l[L] = n_l.get(L, 0) + n
        for g in by_gt:   # owner = the label with the highest IoU of the two point sets (a big item covering a small one does not steal it); >= MIN_OWN_PTS shared points
            c = {L: n / (n_g[g] + n_l[L] - n) for (gg, L), n in cnt.items() if gg == g and n >= MIN_OWN_PTS}
            owner[g] = max(c, key=c.get) if c else None
    touch = gt_touch(sd / "gt/points.npz", [g["id"] for g in G])
    for g in G:
        g["touch"] = touch.get(g["id"], 0.0)
        o = owner[g["id"]]
        g["owner"] = o
        g["status"] = ("matched" if o in kept else "dropped" if o in dropped else "no lifted points" if o is None else "other")
    items = {}
    for i in kept:
        own = [g for g in G if g["owner"] == i and g["scored"]]
        items[i] = {"n_gt": len(own), "gt_ids": [g["id"] for g in own], "target_ml": float(sum(g["volume_ml"] for g in own)),
                    "target_env_ml": float(sum(g["env_ml"] for g in own)), "asset": own[0]["asset"] if own else "",
                    "gt_source": own[0]["source"] if own else "", "gt_names": [g["name"] for g in own],
                    "touch": float(max((g["touch"] for g in own), default=0.0))}
    return {"gt_items": G, "items": items, "container": gt["container"].get("kind"), "scored_total_ml": float(sum(g["volume_ml"] for g in G if g["scored"])),
            "unmatched": [g["id"] for g in G if g["scored"] and g["status"] != "matched"]}
