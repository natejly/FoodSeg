"""realcheck 3(c): the frozen / leading pose + depth arms of docs/POSE_DEPTH_REFINE.md on the REAL scans (no GT: multi-view consistency before / after, volume change, weighed items).

    python -m eval.realcheck_posearms --scans DIR [...] --masks-from ROOT --out OUT --n 48 --arms a_icp,e_dn,g1 [--ckpt CKPT] [--phase 0 --phases 4]

Per scan: a subset work copy (eval.realcheck_run.make_work: the n evenly spaced frames, oracle-named stored masks), R0 = the shipped in-run refinement run explicitly (pose_refine with
run_meal's default kwargs and the food masks; written as the 'refit' npz the harness arms read, mode 'refine' when its own gate accepted else the exported poses E), then every arm of the posefix
harness registry (pose arms a_icp, b_pg, c_col, depth arm e_dn, ...) builds its variant from R0, and the g1 level arm (posefix_arm_level, table-ring up estimate; the GT-needing g3 is not available
on real scans) is applied here without the GT lookup of the registered arm.  For E, R0 and every variant: the label-free multi-view consistency record (eval.posefix_consist.consistency, 24 frames: leave-one-out
ICP correction translation / rotation, residual, table-plane normal spread and height spread) and the pipeline volume (run_meal with poses="refined", in-run refinement OFF, learned correction ON and OFF
from one run).  ARM variants are written under OUT/work and deleted.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

CV = np.diag([1.0, -1.0, -1.0, 1.0])


def patch_harness(refit_dir: Path):
    from eval import posefix_harness as H

    def scene_poses(sd):
        rows = [json.loads(ln) for ln in (Path(sd) / "frames.jsonl").read_text().splitlines() if ln.strip()]
        E = np.array([r["transform"] for r in rows], float)
        return {"rows": rows, "E": E, "G": E}            # no GT on real scans: G aliases E (only the GT-needing g3 reads it; not used here)
    H.scene_poses = scene_poses
    H.REFIT_DIR = str(refit_dir)
    return H


def compute_r0(work: Path, refit_dir: Path):
    from foodscan.loader import Scan
    from foodscan.pose_refine import food_masks, pose_refine
    from foodscan.run_meal import POSE_REFINE_DEFAULT_KW
    scan = Scan(work, poses="arkit")
    kw = dict(POSE_REFINE_DEFAULT_KW)
    kw.pop("use_masks")
    P, info = pose_refine(scan, up_hint=(0.0, 1.0, 0.0), masks=food_masks(work / "masks", scan.frames), **kw)
    refined = np.array([np.asarray(P[f.index], float) @ CV for f in scan.frames])      # OpenCV c2w -> ARKit c2w, frames.jsonl order
    E = np.array([json.loads(ln)["transform"] for ln in (work / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
    refit_dir.mkdir(parents=True, exist_ok=True)
    np.savez(refit_dir / f"{work.name}.npz", refined=refined, info=json.dumps({k: v for k, v in info.items() if isinstance(v, (int, float, str, bool, type(None)))}))
    return E, (refined if info.get("mode") == "refine" else E), info


def consist(vdir: Path, poses, nsub: int):
    from eval import posefix_consist as C
    rows = C.load_rows(vdir)
    frames = [C.read_frame(vdir, r) for r in rows]
    rec = C.consistency(frames, np.asarray(poses, float), nsub)
    return {"summary": rec["summary"], "plane": rec["plane"], "steps": rec["steps"]}


def volume(vdir: Path, ckpt, poses_mode="refined"):
    from foodscan.run_meal import run
    r = run(vdir, masks_dir=vdir / "masks", nutrition=False, poses=poses_mode, merge="name", volume="auto", pose_refine=False,
            **({"learned_correction": ckpt} if ckpt else {}))
    return r


def g1_level(work: Path, R0, out_dir: Path):
    from eval import posefix_arm_level as L
    from eval import posefix_harness as H
    pts = L.fused_cloud(work, R0)
    est = L.estimate_up(pts, "g1")
    P1, M, info = L.level_poses(R0, est)
    info.update(variant="g1", coarse_tilt_deg=est["coarse_tilt_deg"], rim_note="no GT on real scans")
    return H.ArmOut(H.make_variant(work, out_dir, poses=P1, sync_frames=False, meta={"g_level": "g1"}), pose_refine=False, info=info), P1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=48)
    ap.add_argument("--phase", type=int, default=0)
    ap.add_argument("--phases", type=int, default=4)
    ap.add_argument("--arms", default="a_icp,e_dn,g1")
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--nsub", type=int, default=24)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    from eval.realcheck_run import make_work, subset_positions
    refit = a.out / "refit"
    H = patch_harness(refit)
    import eval.posefix_arm_icp, eval.posefix_arm_level  # noqa: F401  (register arms)
    for m in ("posefix_arm_dn", "posefix_arm_pg", "posefix_arm_col", "posefix_arm_bias"):
        try:
            __import__(f"eval.{m}")
        except Exception as e:  # noqa: BLE001
            print("arm module", m, "not importable:", repr(e))
    print("registered arms:", sorted(H.ARMS))
    a.out.mkdir(parents=True, exist_ok=True)
    for sc in a.scans[a.shard::a.nshards]:
        N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
        pos = subset_positions(N, a.n, a.phase, a.phases)
        work = a.out / "work" / f"{sc.name}__n{a.n}_p{a.phase}"
        msrc = a.masks_from / sc.name
        msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
        idx = make_work(sc, msrc, work, pos)
        outf = a.out / f"{sc.name}__n{a.n}_p{a.phase}.json"
        res = json.loads(outf.read_text()) if outf.exists() else {"scan": sc.name, "n": a.n, "phase": a.phase, "frame_indices": idx, "arms": {}}
        t0 = time.time()
        if "E" not in res["arms"]:
            E, R0, info = compute_r0(work, refit)
            res["r0_info"] = {k: v for k, v in info.items() if isinstance(v, (int, float, str, bool, type(None)))}
            res["r0_refine_seconds"] = round(time.time() - t0, 1)
        else:
            z = np.load(refit / f"{work.name}.npz")
            E = np.array([json.loads(ln)["transform"] for ln in (work / "frames.jsonl").read_text().splitlines() if ln.strip()], float)
            R0 = z["refined"] if json.loads(str(z["info"])).get("mode") == "refine" else E
        todo = [("E", None, E), ("R0", None, R0)] + [(n, n, None) for n in a.arms.split(",")]
        for name, arm, poses in todo:
            if name in res["arms"] and "error" not in res["arms"][name]:
                continue
            t1 = time.time()
            rec: dict = {}
            try:
                vdir = a.out / "work" / f"{work.name}__{name}"
                if name == "E":
                    vd = work                                                       # exported poses, in-run refinement OFF, ARKit poses
                    rec["consist"] = consist(work, E, a.nsub)
                    from foodscan.run_meal import run
                    r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume="auto", pose_refine=False, **({"learned_correction": a.ckpt} if a.ckpt else {}))
                elif name == "R0":
                    from eval import posefix_harness as _H
                    vd = _H.make_variant(work, vdir, poses=R0, sync_frames=False)
                    (vd / "masks").symlink_to(work / "masks")
                    rec["consist"] = consist(work, R0, a.nsub)
                    r = volume(vd, a.ckpt)
                elif name == "g1":
                    out, P1 = g1_level(work, R0, vdir)
                    vd = out.variant_dir
                    (vd / "masks").symlink_to(work / "masks")
                    rec["arm_info"] = out.info
                    rec["consist"] = consist(work, P1, a.nsub)
                    r = volume(vd, a.ckpt)
                else:
                    out = H.ARMS[arm](work, vdir, {"scene": work.name, "set": "real", "source": str(work)})
                    vd = out.variant_dir
                    (vd / "masks").symlink_to(work / "masks")
                    rec["arm_info"] = json.loads(json.dumps(out.info, default=str))
                    P = H.variant_input_poses(vd)
                    rec["consist"] = consist(vd, P, a.nsub)
                    r = volume(vd, a.ckpt) if out.pose_refine is False else volume(vd, a.ckpt)
                rec["items"] = [{k: it.get(k) for k in ("name", "volume_ml", "volume_pipeline_ml", "volume_envelope_ml", "mass_g", "height_mm", "footprint_cm2", "learned_applied")} for it in r["items"]]
                rec["support"] = {"plane": (r.get("support") or {}).get("plane"), "dish_surface": (r.get("support") or {}).get("dish_surface")}
                rec["seconds"] = round(time.time() - t1, 1)
            except Exception as e:  # noqa: BLE001
                rec = {"error": repr(e), "trace": traceback.format_exc()[-1200:]}
                print(name, "ERROR", repr(e), flush=True)
            res["arms"][name] = rec
            outf.write_text(json.dumps(res, indent=1, default=float))
            print(sc.name, name, [(i["name"], round(i["volume_ml"], 1)) for i in rec.get("items", [])], rec.get("seconds"), flush=True)
            if name not in ("E",) and "vd" in dir() and Path(vdir).exists():
                shutil.rmtree(vdir, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
