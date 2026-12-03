"""realcheck 3(c): COLMAP SfM (eval.mvsgeo_sfm) on REAL food frames: does it register, and how far are its poses from ARKit's (and from the shipped refinement R0)?

    MVSGEO_CPU=1 MVSGEO_COLMAP="apptainer exec --bind $S:$S $S/mvsgeo/containers/colmap.sif colmap" \
    python -m eval.realcheck_sfm --scans DIR [...] --masks-from ROOT --out OUT --n 48 [--ckpt CKPT] [--volume]

Per scan the n evenly spaced frames are linked into a work scan (rgb subset by file, depth / conf, frames.jsonl subset, and pseudo `gt/masks` + `gt/container` built from the STORED SAM 3 masks, which
the SfM stage's table-point filter reads: they are the pipeline's own masks, not ground truth).  Arms: `prior` (point_triangulator at the ARKit poses + bundle adjustment with the poses free, intrinsics
fixed) and `free` (mapper from scratch).  Poses are aligned back to the ARKit frame by `mvsgeo_geom.align_to_prior` (similarity of the camera centres; this alignment uses the ARKit centres, so the residual
cannot show a common drift).  Reported per variant (centres / rotations / ls / lsl): registered frames, camera-centre residual to ARKit (mm: median, p90), rotation disagreement to ARKit (deg median, p90),
the same against the shipped refinement R0 (read from the realcheck_posearms refit npz when present), scale (centres) over the LiDAR scale ratio, and with --volume the pipeline volume on those poses.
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
from PIL import Image


def build_work(sc: Path, msrc: Path, work: Path, positions: list[int]):
    rows = [ln for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip()]
    keep = [rows[p] for p in positions]
    shutil.rmtree(work, ignore_errors=True)
    (work / "rgb").mkdir(parents=True)
    (work / "gt/masks").mkdir(parents=True)
    (work / "gt/container").mkdir(parents=True)
    idx = [json.loads(r)["index"] for r in keep]
    for i in idx:
        os.symlink(sc / "rgb" / f"{i:06d}.jpg", work / "rgb" / f"{i:06d}.jpg")
        L = np.asarray(Image.open(msrc / f"{i:06d}.png"))
        Image.fromarray(((L > 0) & (L < 253)).astype(np.uint8)).save(work / "gt/masks" / f"{i:06d}.png")
        Image.fromarray((L == 254).astype(np.uint8)).save(work / "gt/container" / f"{i:06d}.png")
    for sub in ("depth", "conf", "smooth_depth"):
        if (sc / sub).exists():
            os.symlink(sc / sub, work / sub)
    (work / "frames.jsonl").write_text("\n".join(keep) + "\n")
    shutil.copy(sc / "meta.json", work / "meta.json")
    os.symlink(msrc, work / "masks_stored")
    return idx


def rot_deg(Ra, Rb):
    c = (np.trace(Ra @ Rb.T) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def compare(P, Q):
    """Per frame centre distance (mm) and rotation angle (deg) between pose arrays (n,4,4) (NaN rows skipped)."""
    ok = np.isfinite(P[:, 0, 0]) & np.isfinite(Q[:, 0, 0])
    d = 1e3 * np.linalg.norm(P[ok, :3, 3] - Q[ok, :3, 3], axis=1)
    r = np.array([rot_deg(P[i, :3, :3], Q[i, :3, :3]) for i in np.nonzero(ok)[0]])
    q = lambda a: None if not len(a) else {"median": float(np.median(a)), "p90": float(np.percentile(a, 90)), "max": float(a.max())}   # noqa: E731
    return {"n": int(ok.sum()), "centre_mm": q(d), "rot_deg": q(r)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--phase", type=int, default=0)
    ap.add_argument("--arms", default="prior,free")
    ap.add_argument("--volume", action="store_true")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--refit", type=Path, default=None, help="realcheck_posearms OUT/refit dir (R0 npz named <scan>__n<n>_p<phase>.npz)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    from eval import mvsgeo_sfm as M
    from eval.realcheck_run import subset_positions
    for sc in a.scans[a.shard::a.nshards]:
        N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
        pos = subset_positions(N, a.n, a.phase, 4)
        tag = f"{sc.name}__n{a.n}_p{a.phase}"
        work = a.out / "work" / tag
        msrc = a.masks_from / sc.name
        msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
        t0 = time.time()
        build_work(sc, msrc, work, pos)
        res = {"scan": sc.name, "n": a.n, "phase": a.phase, "variants": {}}
        try:
            r = M.process(work, a.out / "sfm" / tag, a.arms.split(","), "none", 960)
            res["colmap"] = {k: r.get(k) for k in ("db", "models", "align", "times")}
            E = np.array([json.loads(ln)["transform"] for ln in (work / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
            R0 = None
            if a.refit and (a.refit / f"{tag}.npz").exists():
                z = np.load(a.refit / f"{tag}.npz")
                R0 = np.asarray(z["refined"], float) if json.loads(str(z["info"])).get("mode") == "refine" else E
            for f in sorted((a.out / "sfm" / tag).glob("poses_*_*.npy")):
                P = np.load(f)
                v = {"vs_arkit": compare(P, E)}
                if R0 is not None:
                    v["vs_R0"] = compare(P, R0)
                if a.volume and np.isfinite(P[:, 0, 0]).all():
                    from eval import posefix_harness as H
                    from eval.realcheck_posearms import volume
                    vd = H.make_variant(work, a.out / "work" / f"{tag}__{f.stem}", poses=P, sync_frames=False)
                    (vd / "masks").symlink_to(msrc)
                    rr = volume(vd, a.ckpt)
                    v["items"] = [{k: it.get(k) for k in ("name", "volume_ml", "volume_pipeline_ml")} for it in rr["items"]]
                    v["plane"] = (rr.get("support") or {}).get("plane")
                    shutil.rmtree(vd, ignore_errors=True)
                res["variants"][f.stem.replace("poses_", "")] = v
        except Exception as e:  # noqa: BLE001
            res["error"] = repr(e)
            res["trace"] = traceback.format_exc()[-1500:]
        res["seconds"] = round(time.time() - t0, 1)
        (a.out / f"{tag}.json").write_text(json.dumps(res, indent=1, default=float))
        print(tag, "error" in res and res["error"], {k: (v["vs_arkit"]["centre_mm"], v["vs_arkit"]["rot_deg"]) for k, v in res["variants"].items()}, flush=True)


if __name__ == "__main__":
    main()
