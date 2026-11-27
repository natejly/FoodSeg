"""Drift-correction experiment on v3 synthetic scans: cond G (GT poses), D (exported drifted poses), PC* (D + plane correction).

    python -m eval.drift_correct_synth COND SCENE_DIR [...] --out ROOT [--rows rows.json]

Reuses eval.sam3d_synth_drift (setup / pose_err / gt_poses) and prep.gt_run (fuse + stock lift on GT masks + plane + carve), then
eval.auto_gate_whatif.one_scene for per-item rows (plane_ml, forced_k*_ml carve volumes, sigma_hat, gate parts, GT). COND: G, D, PC
or PC:key=val,key=val (correct_poses kwargs, e.g. PC:iters=1,band=0.015).
"""
import argparse, json, time, traceback
from pathlib import Path

import numpy as np

from eval.sam3d_synth_drift import gt_poses, load_rows, pose_err, setup, write_frames


def build(cond: str, sd: Path, root: Path, min_conf: int = 1) -> tuple[Path, dict]:
    from eval.sam3d_synth_prep import gt_run
    name = cond.replace(":", "_").replace(",", "_").replace("=", "")
    cl = root / name / "scans" / sd.name
    setup(sd, cl, root / "_masks")
    rows = load_rows(sd)
    exp = [np.array(r["transform"]) for r in rows]
    gt = gt_poses(sd, rows)
    meta = dict(cond=cond, scene=sd.name)
    kind, _, kv = cond.partition(":")
    if kind == "G":
        poses = gt
    elif kind == "D":
        poses = exp
    else:
        from eval.drift_plane_correct import correct_poses
        from foodscan.loader import Scan
        kw = {k: (int(v) if v.isdigit() else (v == "True" if v in ("True", "False") else float(v))) for k, v in (p.split("=") for p in kv.split(",") if p)}
        write_frames(cl, rows, exp)
        t0 = time.time()
        P, info = correct_poses(Scan(cl, poses="arkit"), **kw)
        from eval.drift_plane_correct import _FLIP
        poses = [P[r["index"]] @ _FLIP if r["index"] in P else b for r, b in zip(rows, exp)]
        meta.update(secs=time.time() - t0, n_corrected=info["n_corrected"], n_skipped=info["n_skipped"],
                    tilt_deg=[v["tilt"] for v in info["per_view"].values()], shift_mm=[v["shift_mm"] for v in info["per_view"].values()])
        meta["base_err"] = pose_err(exp, gt)
    write_frames(cl, rows, poses)
    meta["err"] = pose_err(poses, gt)
    res = gt_run(cl, sd, 1, min_conf, True, 0.004, "stock", True)
    (cl / "result.json").write_text(json.dumps(res, indent=1))
    (cl / "pose_meta.json").write_text(json.dumps(meta, default=float))
    meta["plane_off_mm"] = res.get("plane_off_mm"); meta["plane_tilt_deg"] = res.get("plane_tilt_deg")
    return root / name, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cond"); ap.add_argument("scenes", nargs="+", type=Path); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rows", type=Path, required=True)
    a = ap.parse_args()
    from eval.auto_gate_whatif import one_scene
    rows, metas = [], {}
    for sd in a.scenes:
        try:
            r, meta = build(a.cond, sd, a.out)
            split, gtr = sd.parent.parent.name, sd.parent.parent.parent
            rr = one_scene(sd.name, split, gtr, r)
            for x in rr:
                x["cond"] = a.cond
            rows += rr; metas[sd.name] = meta
            print("ok", a.cond, sd.name, len(rr), flush=True)
        except Exception:
            print("FAIL", a.cond, sd.name, flush=True); traceback.print_exc()
    a.rows.write_text(json.dumps(dict(rows=rows, meta=metas), default=float))


if __name__ == "__main__":
    main()
