"""Volume of the unchanged pipeline (run_meal, C1 kw, GT masks or SAM replay) on scan variants built from the SfM / MVS products of eval.mvsgeo_sfm.

    python -m eval.mvsgeo_run --list LIST --sfm SFM_ROOT --out RUNS --arm ARM [--cond gt|sam --dump DUMP] [--limit N] [--shard I --nshards N]

LIST lines `<set>\t<scan dir>` (as eval.mvsgeo_sfm).  RUNS/<arm>_<variant>/<set>/<scene>.json in the eval.tdsim_run layout (read by eval.tdsim_score), plus `final_poses`
(ARKit c2w of the poses the fusion used, frames.jsonl order; NaN = frame dropped) and `arm_info`.  ARMS (declared in docs/VOLE_MVS.md before any scoring; `variant` = parent dir name):
  base                       exported poses, LiDAR depth, shipped pose refinement ON  (what ships)
  gt_pose                    GT poses, LiDAR depth, refinement off (oracle)
  sfm_prior / sfm_prior_lsl  poses of the prior-triangulation BA model (centres / lidar-scale + level), LiDAR depth, refinement off
  sfm / sfm_ls / sfm_lsl     poses of the free SfM model aligned by centres / LiDAR scale / LiDAR scale + level-table prior, LiDAR depth, refinement off
  sfm_icp                    sfm poses with the shipped refinement ON on top
  lidarhr                    sfm_lsl poses, LiDAR resampled to the RGB grid (control: the depth_hr code path with no MVS information)
  mvs / mvs_fill / mvs_ivw   free-SfM centres poses, MVS depth (and the two LiDAR fusions) through depth_hr
  mvs_lsl / mvs_fill_lsl / mvs_ivw_lsl   the same on the lsl poses, MVS depth rescaled by lidar scale / centres scale
  mvsgt / mvsgt_fill         GT poses with MVS computed from GT poses (oracle for the MVS part)
Unregistered frames (NaN pose) are dropped from the scan variant.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
from pathlib import Path

import numpy as np

from eval import mvsgeo_geom as G

ARMS = {
    "base": dict(poses="exported", depth="lidar", refine=True),
    "gt_pose": dict(poses="gt", depth="lidar", refine=False),
    "sfm_prior": dict(poses="prior_centres", depth="lidar", refine=False),
    "sfm_prior_lsl": dict(poses="prior_lsl", depth="lidar", refine=False),
    "sfm": dict(poses="free_centres", depth="lidar", refine=False),
    "sfm_ls": dict(poses="free_ls", depth="lidar", refine=False),
    "sfm_lsl": dict(poses="free_lsl", depth="lidar", refine=False),
    "sfm_icp": dict(poses="free_centres", depth="lidar", refine=True),
    "lidarhr": dict(poses="free_lsl", depth="lidar_hr", refine=False),
    "mvs": dict(poses="free_centres", depth="mvs", model="free", refine=False),
    "mvs_fill": dict(poses="free_centres", depth="mvs_fill", model="free", refine=False),
    "mvs_ivw": dict(poses="free_centres", depth="mvs_ivw", model="free", refine=False),
    "mvs_lsl": dict(poses="free_lsl", depth="mvs", model="free", refine=False, dscale="ls"),
    "mvs_fill_lsl": dict(poses="free_lsl", depth="mvs_fill", model="free", refine=False, dscale="ls"),
    "mvs_ivw_lsl": dict(poses="free_lsl", depth="mvs_ivw", model="free", refine=False, dscale="ls"),
    "mvsgt": dict(poses="gt", depth="mvs", model="gt", refine=False),
    "mvsgt_fill": dict(poses="gt", depth="mvs_fill", model="gt", refine=False),
}


def lidar_valid(sd: Path, i: int, h: int, w: int) -> np.ndarray:
    d = np.fromfile(sd / "depth" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
    cp = sd / "conf" / f"{i:06d}.u8"
    if cp.exists():
        c = np.fromfile(cp, dtype=np.uint8).reshape(h, w)
        d = np.where(c >= 2, d, 0)
    d[~np.isfinite(d)] = 0
    return d


def hr_depth_dir(sd: Path, sfm: Path, depth: str, model: str | None, out: Path, dscale: float = 1.0) -> dict:
    """Write out/NNNNNN.f32 (RGB grid, metres, 0 = hole) for depth in lidar_hr | mvs | mvs_fill | mvs_ivw (MVS of `model` = free | prior | gt, times dscale; the fusions with the resampled LiDAR)."""
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    r0 = rows[0]
    size = (int(r0["imageWidth"]), int(r0["imageHeight"]))
    lh, lw = int(r0["depthHeight"]), int(r0["depthWidth"])
    out.mkdir(parents=True, exist_ok=True)
    cov = []
    rule = {"mvs_fill": "mvs_fill", "mvs_ivw": "ivw"}.get(depth)
    for r in rows:
        i = int(r["index"])
        lid = G.lidar_to_hr(lidar_valid(sd, i, lh, lw), size)
        if depth == "lidar_hr":
            d = lid
        else:
            mvs = G.read_depth_f32(sfm / f"depth_mvs_{model}" / f"{i:06d}.f32", size) * np.float32(dscale)
            d = mvs if depth == "mvs" else G.fuse_mvs_lidar(mvs, lid, rule)
        G.write_depth_f32(out / f"{i:06d}.f32", d)
        cov.append(float((d > 0).mean()))
    return {"valid_frac_mean": float(np.mean(cov))}


def build_variant(sd: Path, sfm: Path, arm: str, vdir: Path) -> tuple[Path, dict]:
    """Scan variant directory for the arm: symlinks, frames.jsonl with the arm's poses (NaN frames dropped), poses_refined.json, depth_hr when the arm uses one."""
    from eval.mvsgeo_sfm import gt_poses
    spec = ARMS[arm]
    shutil.rmtree(vdir, ignore_errors=True)
    vdir.mkdir(parents=True)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    E = np.array([r["transform"] for r in rows], float)
    if spec["poses"] == "exported":
        P = E
    elif spec["poses"] == "gt":
        P = gt_poses(sd)
    else:
        P = np.load(sfm / f"poses_{spec['poses']}.npy")
    ok = np.isfinite(P[:, 0, 0])
    info = {"n_frames": len(rows), "n_used": int(ok.sum()), "poses": spec["poses"], "depth": spec["depth"], "refine": spec["refine"]}
    for sub in ("rgb", "gt", "depth", "conf", "smooth_depth"):
        if (sd / sub).exists() and not (spec["depth"] != "lidar" and sub in ("conf",)):
            (vdir / sub).symlink_to((sd / sub).resolve())
    for f in ("meta.json", "gt.json"):
        (vdir / f).write_bytes((sd / f).read_bytes())
    new_rows = []
    for r, T, k in zip(rows, P, ok):
        if k:
            new_rows.append(dict(r, transform=np.asarray(T, float).tolist()))
    (vdir / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in new_rows))
    if spec["poses"] != "exported":
        (vdir / "poses_refined.json").write_text(json.dumps({str(int(r["index"])): np.asarray(T, float).tolist() for r, T, k in zip(rows, P, ok) if k}))
    if spec["depth"] != "lidar":
        dscale = 1.0
        if spec.get("dscale") == "ls":
            al = json.loads((sfm / "result.json").read_text())["align"]
            tg = spec["model"]
            dscale = al[f"{tg}_lidar_ratio"]["scale_to_metric"] / al[f"{tg}_centres"]["scale"]
            info["dscale"] = dscale
        info["depth_hr"] = hr_depth_dir(sd, sfm, spec["depth"], spec.get("model"), vdir / "depth_hr", dscale)
        # frames without a pose are dropped from frames.jsonl; their depth files are simply never read
    (vdir / "variant_meta.json").write_text(json.dumps(info))
    return vdir, info


def run_arm(sd: Path, sfm: Path, arm: str, out: Path, tag: str, sset: str, cond: str, dump: Path | None) -> dict:
    from eval import tdsim_run as TR
    spec = ARMS[arm]
    work = out / "var" / tag
    vdir, info = build_variant(sd, sfm, arm, work / sd.name)
    kw = dict(TR.C1_KW)
    kw["pose_refine"] = bool(spec["refine"])
    if spec["depth"] != "lidar":
        kw["depth"] = "depth_hr"
    poses = "arkit"        # the arm's poses are in the variant's frames.jsonl: the pipeline reads them as ARKit poses (tdsim_run treats any other mode as odometry)
    setup0 = TR.setup

    def setup(sd_, cl):
        setup0(sd_, cl)
        for extra in ("poses_refined.json",):
            if (Path(sd_) / extra).exists():
                shutil.copy(Path(sd_) / extra, Path(cl) / extra)
        if (Path(sd_) / "depth_hr").exists() and not (Path(cl) / "depth_hr").exists():
            (Path(cl) / "depth_hr").symlink_to(Path(sd_) / "depth_hr")
        if not (Path(sd_) / "conf").exists():                     # setup0 linked a dangling conf: remove so the loader sees none
            try:
                (Path(cl) / "conf").unlink()
            except OSError:
                pass

    cap = TR._PoseCapture()
    cap.__enter__()
    TR.setup = setup
    try:
        res = TR.run_one(vdir, dump if cond == "sam" else None, out, tag, sset, cond, poses, kw)
    finally:
        TR.setup = setup0
        cap.__exit__()
    rows = [json.loads(ln) for ln in (vdir / "frames.jsonl").read_text().splitlines() if ln.strip()]
    if cap.P:
        A = np.diag([1.0, -1.0, -1.0, 1.0])
        res["final_poses"] = {str(k): (np.asarray(v) @ A).tolist() for k, v in cap.P.items()}
    res["arm"], res["arm_info"] = arm, info
    shutil.rmtree(vdir, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sfm", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arm", required=True, choices=list(ARMS))
    ap.add_argument("--cond", choices=["gt", "sam"], default="gt")
    ap.add_argument("--dump", type=Path, default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]
    n = 0
    for sset, d in lines:
        sd = Path(d)
        variant = sd.parent.name
        tag = f"{a.arm}_{variant}"
        f = a.out / tag / sset / f"{sd.name}.json"
        sfm = a.sfm / variant / sd.name
        if f.exists() or (a.limit is not None and n >= a.limit):
            continue
        if ARMS[a.arm]["poses"] not in ("exported", "gt") and not (sfm / f"poses_{ARMS[a.arm]['poses']}.npy").exists():
            print("no SfM poses yet", variant, sd.name, flush=True)
            continue
        if ARMS[a.arm]["depth"].startswith("mvs") and not (sfm / f"depth_mvs_{ARMS[a.arm]['model']}" / "000000.f32").exists():
            print("no MVS yet", variant, sd.name, flush=True)
            continue
        t = time.time()
        res = run_arm(sd, sfm, a.arm, a.out, tag, sset, a.cond, a.dump)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        n += 1
        print(sset, sd.name, tag, "ERROR " + res["error"] if "error" in res else f"ok {time.time() - t:.0f}s items={len(res.get('items', []))}", flush=True)


if __name__ == "__main__":
    main()
