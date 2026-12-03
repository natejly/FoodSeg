"""bayesfuse capture: run the shipped geometry stage (eval.surfbias_run machinery, GT masks, oracle names, learned correction OFF) and store, per scene and rung, everything the occupancy
belief needs (docs/BAYES_FUSION.md): the candidate grid of every item (the stock carve grid), the stock survivors, the owner filter, the TRUE occupancy fraction of every candidate voxel (exact
solid of eval.surfbias_truth, same registration as the budget), the carve views as the pipeline used them (poses after the shipped refinement at B; GT poses at P / NP), and the stock budget rows.

    python -m eval.bayes_capture --list LIST --out ROOT --rungs B,P,NP [--tag T] [--spec-gt] [--shard i --nshards n] [--limit N]

Outputs ROOT/<tag>/<rung>/<set>/<scene>.json   (the surfbias_run result: budget rows incl. hidden / far per item)
        ROOT/<tag>/<rung>/<set>/<scene>.bay.npz (per item: cap arrays, owner_ok, f; views: T, K, times, kind)
        ROOT/<tag>/depth/<scene>_<noisy|clean>.npz (masked depth stack of the carve views + confidence; P shares the noisy stack of B)
Nothing in foodscan is edited: carve_item_volume / depth_views / surfbias_budget.item_budget are wrapped at runtime, as eval.surfbias_run does.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np


def _install(rec: dict):
    """Wrap run_meal.depth_views and run_meal.carve_item_volume (outer layer over surfbias_run's); returns (restore, install_budget): the surfbias_budget.item_budget wrapper is installed only for scoring."""
    import foodscan.run_meal as RM

    from eval import bayes_belief as BB
    from eval import surfbias_budget as B0
    from eval import surfbias_truth as T
    orig_dv, orig_cv, orig_ib = RM.depth_views, RM.carve_item_volume, B0.item_budget

    def dv(scan, stride=1, min_conf=2, max_depth=0.8):
        views = orig_dv(scan, stride=stride, min_conf=min_conf, max_depth=max_depth)
        fr = scan.good_frames(stride)
        rec["views_all"] = views
        rec["view_t"] = np.array([f.timestamp for f in fr], float)
        rec["view_idx"] = np.array([f.index for f in fr], int)
        rec["view_conf"] = [f.confidence() for f in fr]
        rec["view_min_conf"] = int(min_conf)
        return views

    def cv(item_pts, plane, views, owner=None, item_id=None, **kw):
        n0 = len(rec["caps"])
        out = orig_cv(item_pts, plane, views, owner, item_id, **kw)
        if len(rec["caps"]) > n0:
            cap = rec["caps"][-1]
            ok = np.ones(int(cap["cand"].sum()), bool)
            if owner is not None and item_id is not None:
                X, _, _, _ = BB.voxels_from_cap(cap)
                _, nn = owner[0].query(X)
                ok = owner[1][nn] == item_id
            cap["owner_ok"] = ok
        return out

    def ib(cap, truth, others, own_id, to_gt, from_gt, dish_rel, scalars, **kw):
        row = orig_ib(cap, truth, others, own_id, to_gt, from_gt, dish_rel, scalars, **kw)
        X, _, _, _ = BB.voxels_from_cap(cap)
        offs = T.sub_offsets(cap["vox"], 3, cap["u"], cap["v"], cap["n"])
        f = T.fractions(truth, X, offs, to_gt)
        rec.setdefault("items_bayes", {})[int(own_id)] = {"cap": cap, "f": f.astype(np.float16), "path": "carve" if cap.get("id", -1) != -1 else "plane"}
        return row

    RM.depth_views, RM.carve_item_volume = dv, cv

    def restore():
        RM.depth_views, RM.carve_item_volume = orig_dv, orig_cv

    def install_budget():       # active only while surfbias_run.score_scene runs
        B0.item_budget = ib

        def restore_budget():
            B0.item_budget = orig_ib
        return restore_budget
    return restore, install_budget


def _flat(prefix: str, cap: dict, f: np.ndarray, path: str) -> dict:
    out = {}
    for k in ("ii", "jj", "nh", "uv0", "vox", "cand", "keep", "u", "v", "n", "d", "m", "shape", "owner_ok", "carve_min_votes", "n_pts", "v_ml"):
        if k in cap and cap[k] is not None:
            out[f"{prefix}__{k}"] = np.asarray(cap[k])
    if cap.get("floor_big") is not None:
        out[f"{prefix}__floor_big"] = np.asarray(cap["floor_big"], np.float32)
    for k in ("cam_az", "cam_el"):
        if k in cap:
            out[f"{prefix}__{k}"] = np.asarray(cap[k], np.float32)
    out[f"{prefix}__f"] = f
    out[f"{prefix}__path"] = np.array(path)
    return out


def env_voxels(pts: np.ndarray, labels: np.ndarray, plane, cell: float = 0.003, radius: float = 0.22, min_h: float = 0.0015) -> dict:
    """Fused cloud (food + dish + clutter) as a 3 mm voxel set around the food (occluders for the information-gain ray casting): centres (M, 3) float32 and the majority label (M,) int16."""
    pts = np.asarray(pts, float)
    lab = np.asarray(labels).astype(np.int64)
    h = plane.height(pts)
    food = lab > 0
    c = np.median(pts[food], 0) if food.any() else np.median(pts, 0)
    uv = plane.project_2d(pts)
    c2 = plane.project_2d(c[None])[0]
    ok = (h > min_h) & (np.hypot(uv[:, 0] - c2[0], uv[:, 1] - c2[1]) < radius)
    q = np.floor(pts[ok] / cell).astype(np.int64)
    key = (q[:, 0] - q[:, 0].min()) * 1_000_003 + (q[:, 1] - q[:, 1].min()) * 1_009 + (q[:, 2] - q[:, 2].min())
    order = np.lexsort((lab[ok], key))
    key, qs, ls = key[order], q[order], lab[ok][order]
    first = np.r_[True, key[1:] != key[:-1]]
    return {"env_xyz": ((qs[first] + 0.5) * cell).astype(np.float32), "env_lab": ls[first].astype(np.int16), "env_cell": np.array(cell)}


def load_items(path: Path) -> tuple[dict, dict]:
    """-> (meta dict, {gid: cap dict with 'f', 'path'}) from a .bay.npz"""
    z = np.load(path, allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    ids = sorted({int(k.split("__")[0]) for k in z.files if "__" in k})
    items = {}
    for g in ids:
        c = {k.split("__", 1)[1]: z[k] for k in z.files if k.startswith(f"{g}__")}
        for k in ("nh", "m", "carve_min_votes", "n_pts"):
            if k in c:
                c[k] = int(c[k])
        c["shape"] = tuple(int(x) for x in c["shape"])
        c["vox"], c["d"] = float(c["vox"]), float(c["d"])
        c["floor_big"] = c.get("floor_big")
        c["path"] = str(c["path"])
        c["id"] = g
        items[g] = c
    meta["T"], meta["K"], meta["times"], meta["view_idx"] = z["T"], z["K"], z["times"], z["view_idx"]
    if "env_xyz" in z.files:
        meta["env_xyz"], meta["env_lab"], meta["env_cell"] = z["env_xyz"], z["env_lab"], float(z["env_cell"])
    return meta, items


def run_scene_bayes(sd: Path, sset: str, rung: str, out_root: Path, tag: str, kw: dict, jit: dict, lite: bool = False) -> dict:
    from eval import surfbias_run as SR
    from eval import volseg_run as V
    SR.install_rungs(jit)
    rec: dict = {}
    restore0 = SR.install_capture(rec)
    restore1, install_budget = _install(rec)
    try:
        res = V.run_one(sd, sset, rung, "gt", None, out_root, tag, dict(kw), None, None, "sam", 3.0)
    finally:
        restore1()
        restore0()
    t0 = time.time()
    restore2 = install_budget()
    try:
        sc = SR.score_scene(sd, rung, res, rec)
    finally:
        restore2()
    carve = (res.get("support") or {}).get("carve") or res.get("carve") or {}
    summary = {"seconds": res.get("seconds"), "score_seconds": round(time.time() - t0, 1), "pipeline_version": res.get("pipeline_version"), "carve": carve,
               "items_run": [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_pipeline_ml", "carve_raw_ml", "carve_model_ml", "hidden_ml", "footprint_cm2", "height_mm", "n_points")} for it in res["items"]]}
    views = rec.get("views_all")
    p = out_root / tag / rung / sset
    p.mkdir(parents=True, exist_ok=True)
    if views and not lite:
        kind = "clean" if "N" in rung else "noisy"
        dp = out_root / tag / "depth" / f"{sd.name}_{kind}.npz"
        dp.parent.mkdir(parents=True, exist_ok=True)
        if not dp.exists():
            conf = [c if c is not None else np.full(views[0][2].shape, 2, np.uint8) for c in rec["view_conf"]]
            tmp = dp.with_name(dp.stem + ".tmp.npz")
            np.savez_compressed(tmp, depth=np.stack([v[2] for v in views]).astype(np.float32), conf=np.stack(conf).astype(np.uint8))
            os.replace(tmp, dp)
        flat = {"meta": np.array(json.dumps({"scene": sd.name, "rung": rung, "kind": kind, "sigma_mm": carve.get("sigma_mm"), "margin_mm": carve.get("margin_mm"),
                                              "gate_used": carve.get("used"), "min_conf": rec.get("view_min_conf"), "n_views": len(views)})),
                "T": np.stack([v[1] for v in views]).astype(np.float64), "K": np.stack([v[0] for v in views]).astype(np.float64),
                "times": rec["view_t"], "view_idx": rec["view_idx"]}
        for gid, d in rec.get("items_bayes", {}).items():
            flat.update(_flat(str(gid), d["cap"], d["f"], d["path"]))
        if rec.get("cloud") is not None:
            flat.update(env_voxels(*rec["cloud"]))
        tmp = p / f"{sd.name}.tmp.npz"
        np.savez_compressed(tmp, **flat)
        os.replace(tmp, p / f"{sd.name}.bay.npz")
    return {"scene": sd.name, "set": sset, "rung": rung, "tag": tag, "kw": kw, **sc, "run": summary}


def patch_spec_gt() -> None:
    """Use the generator-spec ground-truth poses (exact for any frame subset; eval.gsr_common.gt_poses) in volseg_run.setup instead of the harness reconstruction (wrong for subsets)."""
    from eval import gsr_common as G
    from eval import sam3d_synth_drift as S
    S.gt_poses = lambda sd, rows: G.gt_poses(sd)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--tag", default="bay")
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--spec-gt", action="store_true")
    ap.add_argument("--lite", action="store_true", help="stock rows only: no .bay.npz / depth stacks (frame-subset runs of the selection experiments)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    kw = json.loads(a.kw)
    jit = {"lat_mm": 1.3, "rot_deg": 0.4, "vert_mm": 0.2}
    if a.spec_gt:
        patch_spec_gt()
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        for rung in a.rungs.split(","):
            f = a.out / a.tag / rung / sset / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()) and (a.lite or f.with_suffix(".bay.npz").exists()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = run_scene_bayes(sd, sset, rung, a.out, a.tag, kw, jit, a.lite)
            except Exception as e:                                                             # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "rung": rung, "tag": a.tag, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(res, default=float))
            os.replace(tmp, f)
            print(sset, sd.name, a.tag, rung, "ERROR " + res["error"] if "error" in res else f"ok items={len(res['items'])} skipped={len(res['skipped'])}", flush=True)


if __name__ == "__main__":
    main()
