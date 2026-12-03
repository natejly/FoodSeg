"""Pose and depth error of the SfM / MVS products against the generator's truth (docs/VOLE_MVS.md).

    python -m eval.mvsgeo_eval pose  --list LIST --sfm SFM --out OUT [--runs RUNS] [--shard I --nshards N]
    python -m eval.mvsgeo_eval depth --list LIST --sfm SFM --out OUT [--max-frames 12]

pose : per scan and pose set (exported, prior_centres, prior_rotations, free_centres, and the shipped ICP refinement when RUNS has the `base_<variant>` run with final_poses):
       rigid / raw translation (mm) and rotation (deg) medians against GT, the global up-direction error of the pose set (angle between the true table normal expressed in the pose frame
       and the frame's own +y: the best chordal rotation of the poses onto GT applied to y), and the pipeline's own support plane on the TSDF fused with those poses
       (eval.posefix_resid.pipeline_plane: tilt to the true plane, height offset at the dish centre, whether the gravity fallback fired).
depth: per scan and depth source (lidar_hr = LiDAR nearest-resampled to the RGB grid, mvs_<model>, mvs_<model>_fill, mvs_<model>_ivw for model in free / prior / gt), error against the render-resolution truth depth
       (raw/frame_NNNNNN.npz of the generator): over pixels valid in both, median |err| and signed median (mm), p90, and completeness = valid fraction of the truth-valid pixels,
       split by region (food items / container / table) and at depth edges.  Frames: up to --max-frames evenly spaced.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval import mvsgeo_geom as G
from eval import posefix_poseerr as PE
from eval.mvsgeo_sfm import gt_poses


def up_err_deg(P: np.ndarray, Gp: np.ndarray, normal=(0.0, 1.0, 0.0)) -> float:
    """Angle between the true table normal as seen in the frame of the pose set P and that frame's +y (the gravity direction the pipeline assumes)."""
    R = PE.chordal_rotation(P[:, :3, :3], Gp[:, :3, :3])           # P-frame -> GT-frame rotation
    n = np.asarray(normal, float)
    nP = R.T @ n
    return float(np.degrees(np.arccos(np.clip(nP @ np.array([0.0, 1.0, 0.0]), -1, 1))))


def pose_sets(sd: Path, sfm: Path, runs: Path | None) -> dict[str, np.ndarray]:
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    out = {"exported": np.array([r["transform"] for r in rows], float)}
    for f in sorted(sfm.glob("poses_*.npy")):
        out[f.stem[len("poses_"):]] = np.load(f)
    if runs is not None:
        f = runs / f"base_{sd.parent.name}" / "tdsim" / f"{sd.name}.json"
        if f.exists():
            j = json.loads(f.read_text())
            fp = j.get("final_poses")
            if fp:
                P = np.array(out["exported"])
                for k, T in fp.items():
                    P[int(k)] = np.array(T)
                out["icp_shipped"] = P
    return out


def pose_eval(sd: Path, sfm: Path, runs: Path | None, plane: bool = True) -> dict:
    from eval.posefix_resid import pipeline_plane
    Gp = gt_poses(sd)
    gt = json.loads((sd / "gt.json").read_text())
    nrm = gt["table_plane_arkit"]["normal"]
    res: dict = {"scene": sd.name, "variant": sd.parent.name, "n_frames": len(Gp)}
    for name, P in pose_sets(sd, sfm, runs).items():
        ok = np.isfinite(P[:, 0, 0])
        r: dict = {"n_registered": int(ok.sum())}
        if ok.sum() >= 4:
            s = PE.summarize(P[ok], Gp[ok])
            r.update({k: s[k] for k in ("rigid_t_med", "rigid_t_p90", "rigid_r_med", "rigid_r_p90", "raw_t_med", "raw_r_med", "rotonly_r_med")})
            r["up_err_pose_deg"] = up_err_deg(P[ok], Gp[ok], nrm)
            r["scale_vs_gt"] = float(G.umeyama_sim3(P[ok][:, :3, 3], Gp[ok][:, :3, 3])[0])       # similarity scale of the pose centres onto GT: 1 = metric
            if plane and ok.all():
                try:
                    pp = pipeline_plane(sd, P, gt)
                    r["plane"] = {k: pp[k] for k in ("tilt_to_true_deg", "offset_mm", "gravity_fallback", "fit_tilt_vs_gravity_deg")}
                except Exception as e:                                                         # noqa: BLE001
                    r["plane_error"] = repr(e)
        res[name] = r
    res["gt_up_err_pose_deg"] = {"exported": up_err_deg(np.array([json.loads(ln)["transform"] for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]), Gp, nrm)}
    return res


# ------------------------------------------------------------------ depth
def edge_mask(d: np.ndarray, thr: float = 0.010, grow: int = 2) -> np.ndarray:
    """Pixels within `grow` px of a depth step larger than `thr` metres between valid neighbours."""
    from scipy import ndimage
    v = d > 0
    e = np.zeros(d.shape, bool)
    m = (np.abs(d[1:] - d[:-1]) > thr) & v[1:] & v[:-1]
    e[1:] |= m
    e[:-1] |= m
    m = (np.abs(d[:, 1:] - d[:, :-1]) > thr) & v[:, 1:] & v[:, :-1]
    e[:, 1:] |= m
    e[:, :-1] |= m
    return ndimage.binary_dilation(e, iterations=grow)


def depth_stats(est: np.ndarray, gt: np.ndarray, regions: dict[str, np.ndarray]) -> dict:
    out = {}
    gv = gt > 0
    for name, reg in regions.items():
        sel = gv & reg
        both = sel & (est > 0)
        n = int(sel.sum())
        if n < 50:
            continue
        e = (est[both].astype(np.float64) - gt[both]) * 1e3
        out[name] = {"completeness": float(both.sum() / n), "n_gt": n, "med_abs_mm": float(np.median(np.abs(e))) if len(e) else float("nan"), "bias_mm": float(np.median(e)) if len(e) else float("nan"),
                     "p90_abs_mm": float(np.percentile(np.abs(e), 90)) if len(e) else float("nan"), "mae_mm": float(np.mean(np.abs(e))) if len(e) else float("nan")}
    return out


def depth_eval(sd: Path, sfm: Path, max_frames: int = 12) -> dict:
    from eval.mvsgeo_run import lidar_valid
    gt = json.loads((sd / "gt.json").read_text())
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    r0 = rows[0]
    size = (int(r0["imageWidth"]), int(r0["imageHeight"]))
    lh, lw = int(r0["depthHeight"]), int(r0["depthWidth"])
    src = Path(gt["views_subset"]["from"])
    raw = src.parent.parent / "raw" / sd.name
    fmap = gt["gt_frame_map"]
    sel = np.unique(np.linspace(0, len(rows) - 1, min(max_frames, len(rows))).round().astype(int))
    tags = [t for t in ("free", "prior", "gt") if (sfm / f"depth_mvs_{t}").exists()]
    acc: dict = {k: {} for k in ["lidar_hr"] + [f"mvs_{t}" for t in tags] + [f"mvs_{t}_{r}" for t in tags for r in ("fill", "ivw")]}
    for k in sel:
        i = int(rows[k]["index"])
        gtd = np.load(raw / f"frame_{int(fmap[k]):06d}.npz")["depth"].astype(np.float32)
        gtd[~np.isfinite(gtd)] = 0
        m = np.array(Image.open(sd / "gt" / "masks" / f"{i:06d}.png"))
        c = np.array(Image.open(sd / "gt" / "container" / f"{i:06d}.png"))
        item = (m > 0) & (m < 252)
        cont = (c > 0) & ~item
        regions = {"all": np.ones_like(item), "item": item, "container": cont, "table": ~item & ~cont, "edge": edge_mask(gtd)}
        lid = G.lidar_to_hr(lidar_valid(sd, i, lh, lw), size)
        est = {"lidar_hr": lid}
        for tag in tags:
            est[f"mvs_{tag}"] = G.read_depth_f32(sfm / f"depth_mvs_{tag}" / f"{i:06d}.f32", size)
            est[f"mvs_{tag}_fill"] = G.fuse_mvs_lidar(est[f"mvs_{tag}"], lid, "mvs_fill")
            est[f"mvs_{tag}_ivw"] = G.fuse_mvs_lidar(est[f"mvs_{tag}"], lid, "ivw")
        for kname, d in est.items():
            for reg, st in depth_stats(d, gtd, regions).items():
                acc[kname].setdefault(reg, []).append(st)
    res: dict = {"scene": sd.name, "variant": sd.parent.name, "n_frames_scored": int(len(sel))}
    for kname, regs in acc.items():
        if not regs:
            continue
        res[kname] = {reg: {f: float(np.nanmedian([s[f] for s in lst])) for f in ("completeness", "med_abs_mm", "bias_mm", "p90_abs_mm", "mae_mm")} for reg, lst in regs.items()}
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["pose", "depth"])
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sfm", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runs", type=Path, default=None)
    ap.add_argument("--max-frames", type=int, default=12)
    ap.add_argument("--no-plane", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for sset, d in [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]:
        sd = Path(d)
        sfm = a.sfm / sd.parent.name / sd.name
        f = a.out / f"{a.what}_{sd.parent.name}_{sd.name}.json"
        if f.exists() or not (sfm / "result.json").exists():
            continue
        t = time.time()
        try:
            r = pose_eval(sd, sfm, a.runs, plane=not a.no_plane) if a.what == "pose" else depth_eval(sd, sfm, a.max_frames)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(r, default=float))
            os.replace(tmp, f)
            print(a.what, sd.parent.name, sd.name, f"ok {time.time() - t:.0f}s", flush=True)
        except Exception as e:                                                                  # noqa: BLE001
            print(a.what, sd.parent.name, sd.name, "ERROR", repr(e), traceback.format_exc()[-900:], flush=True)


if __name__ == "__main__":
    main()
