"""Pose-drift experiment on the synthetic pilot: how much volume error is pose drift, and does software pose refinement recover it?

    cd $REPO/pipeline; python -m eval.sam3d_synth_drift COND SCENE_DIR [SCENE_DIR ...] --out ROOT

Per scene writes ROOT/COND/scans/<scene>/ exactly like eval.sam3d_synth_prep (stock lift, --carve, no SAM views) but with the
frames.jsonl of the condition, then runs prep.gt_run (fuse + stock lift + plane + carve + envelope), so eval.sam3d_synth_eval
(--no-sam) and sam3d_synth_drift_diag read it unchanged. Poses are software only (GT = synthetic render poses; no markers).

COND:  G   GT poses            D   exported (drifted, 'hard' preset) poses = the v2 B1 input
       T   GT poses re-perturbed with the typical-drift params (TYPICAL below)
       R_<m>  / RT_<m>   D / T poses refined by foodscan.depth_odometry.refine_scan, m in
              geo  point-to-plane ICP, frame-to-model (window 5), table kept     [= the cheap Open3D alternative]
              geod same, RANSAC table plane dropped from ICP
              feat SIFT+depth PnP, polished by colored ICP, table dropped        [= Scan(poses="auto") default on runaway scans]
              col  multi-scale colored ICP
       RC  / RCT  COLMAP (foodscan.refine_poses) on D / T poses
GT camera poses are not stored in the scene: exported = W2A @ D @ c2w (synth/finalize.py), D = perturb_poses(identity list, same rng
and PoseNoiseParams from gt.json), so GT = W2A D^-1 W2A^-1 exported.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

TYPICAL = dict(trans_step_m=0.0010, rot_step_deg=0.07, jump_p=0.02)          # momentum / jump_m: PoseNoiseParams defaults
# name -> refine_scan kwargs (+ conf = min LiDAR confidence of the ICP depth, default of the repo is 2 = high)
METHODS = {"geo": dict(method="geometric", table="keep"), "geod": dict(method="geometric", table="drop"),
           "feat": dict(method="features", table="drop"), "col": dict(method="colored", table="keep"),
           "geo1": dict(method="geometric", table="keep", window=12, conf=1), "geod1": dict(method="geometric", table="drop", window=12, conf=1),
           "geo1a": dict(method="geometric", table="keep", window=12, conf=1, rot="arkit"),
           "geod1a": dict(method="geometric", table="drop", window=12, conf=1, rot="arkit"),
           "geoa": dict(method="geometric", table="keep", rot="arkit"),
           "geoa12": dict(method="geometric", table="keep", rot="arkit", window=12)}


def load_rows(d: Path):
    return [json.loads(l) for l in (d / "frames.jsonl").read_text().splitlines() if l.strip()]


def gt_poses(sd: Path, rows):
    from pipeline.synth.lidar import PoseNoiseParams, perturb_poses
    g = json.loads((sd / "gt.json").read_text())
    pn = dict(g["pose_noise"]); pn["jump_m"] = tuple(pn["jump_m"])
    scene_idx = int(g["scene_id"].lstrip("s") or 0)
    Ds = perturb_poses([np.eye(4)] * len(rows), np.random.default_rng([g["provenance"]["seed"], scene_idx, 7]), PoseNoiseParams(**pn))
    A = np.array(g["world_to_arkit"])
    return [A @ np.linalg.inv(D) @ np.linalg.inv(A) @ np.array(r["transform"]) for D, r in zip(Ds, rows)]


def typical_poses(sd: Path, rows, gt):
    from pipeline.synth.lidar import PoseNoiseParams, perturb_poses
    g = json.loads((sd / "gt.json").read_text())
    A = np.array(g["world_to_arkit"]); Ai = np.linalg.inv(A)
    rng = np.random.default_rng([g["provenance"]["seed"], int(g["scene_id"].lstrip("s") or 0), 11])
    out = perturb_poses([Ai @ T for T in gt], rng, PoseNoiseParams(**TYPICAL))          # D @ c2w in the spec frame, as finalize does
    return [A @ T for T in out]


def pose_err(P, G):
    """Per-frame translation (mm) / rotation (deg) error of P vs G: raw (frame-0 anchored) and after the best rigid alignment of the camera centres."""
    P, G = np.array(P), np.array(G)
    ang = lambda Ra, Rb: np.degrees(np.arccos(np.clip((np.trace(Ra.T @ Rb) - 1) / 2, -1, 1)))      # noqa: E731
    raw_t = np.linalg.norm(P[:, :3, 3] - G[:, :3, 3], axis=1) * 1e3
    raw_r = np.array([ang(p[:3, :3], g[:3, :3]) for p, g in zip(P, G)])
    a, b = P[:, :3, 3], G[:, :3, 3]
    ma, mb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
    R = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    al_t = np.linalg.norm((a - ma) @ R.T + mb - b, axis=1) * 1e3
    al_r = np.array([ang(R @ p[:3, :3], g[:3, :3]) for p, g in zip(P, G)])
    return dict(raw_t_mm=raw_t.tolist(), raw_r_deg=raw_r.tolist(), al_t_mm=al_t.tolist(), al_r_deg=al_r.tolist())


def write_frames(cl: Path, rows, poses):
    with open(cl / "frames.jsonl", "w") as f:
        for r, T in zip(rows, poses):
            r = dict(r); r["transform"] = np.asarray(T).tolist(); f.write(json.dumps(r) + "\n")


def setup(sd: Path, cl: Path, masks_root: Path):
    (cl).mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    md = masks_root / sd.name                                                      # GT masks at 960x720 (like prep), shared across conditions
    if not (md / "instances.json").exists():
        md.mkdir(parents=True, exist_ok=True)
        for p in (sd / "gt/masks").glob("*.png"):
            Image.open(p).resize((960, 720), Image.NEAREST).save(md / p.name)
        (md / "instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    if not (cl / "masks").exists():
        (cl / "masks").symlink_to(md.resolve())


def build(cond: str, sd: Path, root: Path, min_conf: int, stride: int):
    from eval.sam3d_synth_prep import gt_run
    cl = root / cond / "scans" / sd.name
    setup(sd, cl, root / "_masks")
    rows = load_rows(sd)
    exp = [np.array(r["transform"]) for r in rows]
    gt = gt_poses(sd, rows)
    meta = dict(cond=cond, scene=sd.name, secs=0.0)
    if cond == "G":
        poses = gt
    elif cond == "D":
        poses = exp
    elif cond == "T":
        poses = typical_poses(sd, rows, gt)
    else:
        base = typical_poses(sd, rows, gt) if cond.split("_")[0] in ("RT", "RCT") else exp
        write_frames(cl, rows, base)
        t0 = time.time()
        if cond in ("RC", "RCT"):
            from foodscan.loader import Scan
            from foodscan.refine_poses import refine
            res = refine(Scan(cl, poses="arkit"), cl / "colmap")
            poses = [res.get(r["index"], b) for r, b in zip(rows, base)]
            meta["n_registered"] = int(sum(r["index"] in res for r in rows))
        else:
            from foodscan import loader
            from foodscan.depth_odometry import refine_scan
            kw = dict(METHODS[cond.split("_", 1)[1]]); conf = kw.pop("conf", None)
            orig = loader.Frame.masked_depth
            if conf is not None:      # ICP depth at conf >= conf (the synth LiDAR gives conf 2 on a small share of pixels)
                loader.Frame.masked_depth = lambda self, min_conf=conf, smoothed=False, max_depth=None: orig(self, min_conf, smoothed, max_depth)
            try:
                poses, bad, fit, rmse, why = refine_scan(cl, **kw)
            finally:
                loader.Frame.masked_depth = orig
            meta["why"] = why
            meta.update(n_bad=int(bad.sum()), bad_frames=np.nonzero(bad)[0].tolist(), fitness=np.round(fit, 3).tolist(), rmse_mm=np.round(rmse * 1e3, 2).tolist())
        meta["secs"] = time.time() - t0
        meta["base_err"] = pose_err(base, gt)
    write_frames(cl, rows, poses)
    meta["err"] = pose_err(poses, gt)
    t0 = time.time()
    res = gt_run(cl, sd, stride, min_conf, True, 0.004, "stock", True)
    meta["fuse_secs"] = time.time() - t0
    (cl / "result.json").write_text(json.dumps(res, indent=1))
    from scipy.spatial import cKDTree
    z = np.load(sd / "gt/points.npz"); X = np.load(cl / "lift.npz")["xyz"]; R0, t0_ = np.array(res["reg_R"]), np.array(res["reg_t"])
    G = z["xyz"].astype(float)[(z["label"] > 0)]
    meta["fused_nn_mm"] = float(1e3 * np.median(cKDTree(G).query((X @ R0.T + t0_)[::7])[0]))          # fused cloud (after the scene ICP) to GT food/container surface
    meta["reg_shift_mm"] = float(1e3 * np.linalg.norm(t0_))
    (cl / "pose_meta.json").write_text(json.dumps(meta))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cond")
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--min-conf", type=int, default=1)
    a = ap.parse_args()
    for sd in a.scenes:
        try:
            build(a.cond, sd, a.out, a.min_conf, a.stride)
            print("ok", a.cond, sd.name, flush=True)
        except Exception:                                                              # noqa: BLE001
            print("FAIL", a.cond, sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
