"""run_meal (the adopted plated-stack segmentation arm C1: "single food item" prompt, merge none; oracle names) on scans that differ only in the depth sensor.

    python -m eval.tdsim_run --list LIST --out RUNS --variant NAME [--cond sam|gt] [--dump DUMP] [--poses arkit|auto] [--kw JSON]

LIST lines `<set>\t<scan dir>` (one list per variant; the scan dirs come from eval.tdsim_make). cond sam: SAM 3 detections replayed from DUMP/<set>/<scene>.npz (one dump per
scene, taken on the shared RGB, so every depth variant gets the SAME 2D masks); cond gt: the GT instance masks (no dump). Writes RUNS/<variant>/<set>/<scene>.json in the
layout synth_learn.rm_data.load_results / eval.honest_metric read (same fields as eval.samlift_run), plus "pose_eval" for poses=auto on a poseSource none scan.
poses=auto: Scan(poses="auto") -> depth odometry on a poseSource none scan (identity poses); the fused cloud is registered to the GT frame with the Umeyama fit of the
estimated camera centres to the true ones before the GT match (pose error is reported after that rigid alignment, as eval of odometry always must).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval.errbudget_synth_runmeal import setup
from eval.runmeal_learned_run import claim

C1_KW = {"seg_mode": "image", "linker": "covote", "merge": "none", "partition": "columns"}   # eval.seg_upgrade.arms C1 kw


def umeyama(src: np.ndarray, dst: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rigid (no scale) R, t with dst ~ R src + t."""
    ms, md = src.mean(0), dst.mean(0)
    U, _, Vt = np.linalg.svd((dst - md).T @ (src - ms))
    S = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ S @ Vt
    return R, md - R @ ms


def gt_cameras(sd: Path) -> tuple[np.ndarray, np.ndarray]:
    """True camera-to-world poses (ARKit frame, ARKit axes) of the frames in this scan, (n, 4, 4)."""
    g = json.loads((sd / "gt.json").read_text())
    src = Path(g["depth_sensor"]["source_scan"]) if g.get("depth_sensor") else sd
    sid = g["scene_id"]
    spec = json.loads((src.parent.parent / "specs" / sid / "spec.json").read_text())
    W2A = np.array(g["world_to_arkit"])
    idx = g.get("gt_frame_map") or list(range(len(spec["camera"]["c2w"])))
    return np.stack([W2A @ np.array(spec["camera"]["c2w"][i]) for i in idx]), W2A


def pose_eval(cl: Path, sd: Path) -> tuple[dict, np.ndarray, np.ndarray]:
    rows = [json.loads(l) for l in (cl / "frames_refined_features_drop.jsonl").read_text().splitlines() if l.strip()]
    T = np.stack([np.array(r["transform"]) for r in rows])
    bad = np.array([bool(r.get("refined_bad")) for r in rows])
    G, _ = gt_cameras(sd)
    ce, cg = T[:, :3, 3], G[:, :3, 3]
    R, t = umeyama(ce, cg)
    err = np.linalg.norm(ce @ R.T + t - cg, axis=1)
    Rg = np.einsum("ij,njk->nik", R, T[:, :3, :3])
    cosang = np.clip((np.einsum("nij,nij->n", Rg, G[:, :3, :3]) - 1) / 2, -1, 1)
    rot = np.degrees(np.arccos(cosang))
    return {"n_frames": int(len(rows)), "n_bad": int(bad.sum()), "trans_rmse_mm": float(1e3 * np.sqrt((err ** 2).mean())), "trans_max_mm": float(1e3 * err.max()),
            "rot_mean_deg": float(rot.mean()), "rot_max_deg": float(rot.max()),
            "path_len_m": float(np.linalg.norm(np.diff(cg, axis=0), axis=1).sum())}, R, t


class _PoseCapture:
    """Read-only hooks on foodscan.pose_correct / pose_refine (no foodscan edit): remember the poses the pipeline finally uses ({frame index: T_cw OpenCV})."""
    def __init__(self):
        self.P = None
        self._orig = []

    def __enter__(self):
        import foodscan.pose_correct as pc
        import foodscan.pose_refine as pr
        for mod, name in ((pc, "pose_correct"), (pr, "pose_refine")):
            f = getattr(mod, name)

            def w(*a, _f=f, **k):
                out = _f(*a, **k)
                if isinstance(out, tuple) and isinstance(out[0], dict) and out[0]:
                    self.P = out[0]
                return out
            setattr(mod, name, w)
            self._orig.append((mod, name, f))
        return self

    def __exit__(self, *e):
        for mod, name, f in self._orig:
            setattr(mod, name, f)


def _centre_err(ce: np.ndarray, cg: np.ndarray, Rg=None, Rest=None) -> dict:
    R, t = umeyama(ce, cg)
    err = np.linalg.norm(ce @ R.T + t - cg, axis=1)
    out = {"trans_rmse_mm": float(1e3 * np.sqrt((err ** 2).mean())), "trans_max_mm": float(1e3 * err.max())}
    if Rg is not None:
        Rr = np.einsum("ij,njk->nik", R, Rest)
        cosang = np.clip((np.einsum("nij,nij->n", Rr, Rg) - 1) / 2, -1, 1)
        out["rot_mean_deg"] = float(np.degrees(np.arccos(cosang)).mean())
    return out


def arkit_pose_eval(cap: _PoseCapture, cl: Path, sd: Path) -> dict:
    """Exported (drifting ARKit) and final (after the pipeline's own correction / refinement) camera poses vs GT, after a rigid alignment of each."""
    G, _ = gt_cameras(sd)
    rows = [json.loads(l) for l in (cl / "frames.jsonl").read_text().splitlines() if l.strip()]
    T = np.stack([np.array(r["transform"]) for r in rows])
    out = {"exported": _centre_err(T[:, :3, 3], G[:, :3, 3], G[:, :3, :3], T[:, :3, :3])}
    if cap.P:
        A = np.diag([1.0, -1.0, -1.0, 1.0])
        Tf = np.stack([cap.P[k] @ A for k in sorted(cap.P)])         # OpenCV T_cw -> ARKit axes
        out["refined"] = _centre_err(Tf[:, :3, 3], G[:, :3, 3], G[:, :3, :3], Tf[:, :3, :3])
    return out


def run_one(sd: Path, dump: Path | None, root: Path, variant: str, sset: str, cond: str, poses: str, kw: dict) -> dict:
    from foodscan.run_meal import run
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl = root / "work" / variant / f"{sset}_{sd.name}"
    shutil.rmtree(cl, ignore_errors=True)
    setup(sd, cl)
    t = time.time()
    cap = _PoseCapture()
    cap.__enter__()
    try:
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        if cond == "sam":
            res = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses=poses, volume="auto", segment=True, sam_replay=dump, **kw)
            from eval.samlift_run import dump_meta, replay_commit
            res.update(dump_meta(dump))
            res["replay_commit"] = replay_commit()
        else:
            res = run(cl, masks_dir=cl / "masks", nutrition=False, poses=poses, volume="auto", **kw)
        res["pipeline_version"] = pipeline_fingerprint()
        import resource
        res["max_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0        # process peak (use one scene per process for a per-scene number)
        res["n_frames"] = sum(1 for _ in open(cl / "frames.jsonl"))
        if poses == "arkit":
            try:
                res["pose_eval_arkit"] = arkit_pose_eval(cap, cl, sd)
            except Exception as e:      # noqa: BLE001
                res["pose_eval_arkit"] = {"error": repr(e)}
        res.update(cond=cond, variant=variant, kw=kw, set=sset, scene_dir=str(sd), seconds=round(time.time() - t, 1), scene=sd.name, poses=poses)
        lp = cl / "lift.npz"
        if lp.exists():
            if poses != "arkit":      # odometry frame: register to the GT frame with the camera-centre fit before matching
                pe, R, tt = pose_eval(cl, sd)
                res["pose_eval"] = pe
                z = np.load(lp)
                lp2 = cl / "lift_aligned.npz"
                np.savez_compressed(lp2, **{**{k: z[k] for k in z.files}, "xyz": (z["xyz"].astype(float) @ R.T + tt).astype(np.float32)})
                lp_use = lp2
            else:
                lp_use = lp
            res["extras"] = {str(k): v for k, v in contact_extras(res, lp_use).items()}
            res["gt_match"] = match_scene(res, lp_use, sd, identity=(cond == "gt"))
            res["gt_match"]["items"] = {str(k): v for k, v in res["gt_match"]["items"].items()}
        else:
            res["extras"], res["gt_match"] = {}, None
    except Exception as e:                                                                       # noqa: BLE001
        res = {"scene": sd.name, "set": sset, "cond": cond, "variant": variant, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
    finally:
        cap.__exit__()
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        try:
            (cl / sub).unlink()
        except OSError:
            pass
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variant", required=True)
    ap.add_argument("--cond", choices=["sam", "gt"], default="sam")
    ap.add_argument("--dump", type=Path, default=None)
    ap.add_argument("--poses", default="arkit")
    ap.add_argument("--kw", default="{}", help="JSON merged over the C1 kw")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    kw = {**C1_KW, **json.loads(a.kw)}
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(lines)
    t0, n = time.time(), 0
    for sset, d in lines:
        sd = Path(d)
        f = a.out / a.variant / sset / f"{sd.name}.json"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if a.limit is not None and n >= a.limit:
            break
        dump = (a.dump / sset / f"{sd.name}.npz") if a.cond == "sam" else None
        if dump is not None and not dump.exists():
            print("no dump yet", sset, sd.name, flush=True)
            continue
        if not claim(a.out, a.variant, f"{sset}_{sd.name}"):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        res = run_one(sd, dump, a.out, a.variant, sset, a.cond, a.poses, kw)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        n += 1
        print(sset, sd.name, a.variant, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)
        shutil.rmtree(a.out / ".claim" / a.variant / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
