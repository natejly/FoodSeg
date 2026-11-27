"""Feature-based in-plane drift correction on v3 synthetic scans: cond FC[:key=val,...] = D + plane correction + SIFT bundle adjustment.

    python -m eval.drift_feature_synth COND SCENE_DIR [...] --out ROOT --rows rows.json [--pose-only]

--pose-only: pose errors vs GT for D / PC / FC only (seconds per scene, for tuning). Otherwise also fuse + lift + carve (drift_correct_synth.build
path) and per-item rows (auto_gate_whatif.one_scene). kwargs: feature_correct args (offsets given as 1-2-3-6).
"""
import argparse, json, time, traceback
from pathlib import Path

import numpy as np

from eval.drift_feature_correct import _val
from eval.sam3d_synth_drift import gt_poses, load_rows, pose_err, setup, write_frames


def build(cond: str, sd: Path, root: Path, pose_only: bool, min_conf: int = 1):
    from eval.drift_plane_correct import _FLIP, correct_poses
    from eval.drift_feature_correct import feature_correct
    from foodscan.loader import Scan
    name = cond.replace(":", "_").replace(",", "_").replace("=", "")
    cl = root / name / "scans" / sd.name
    setup(sd, cl, root / "_masks")
    rows = load_rows(sd)
    exp = [np.array(r["transform"]) for r in rows]
    gt = gt_poses(sd, rows)
    kw = {k: _val(v) for k, v in (p.split("=") for p in cond.partition(":")[2].split(",") if p)}
    write_frames(cl, rows, exp)
    sc = Scan(cl, poses="arkit")
    t0 = time.time()
    P, pinfo = correct_poses(sc)
    t1 = time.time()
    for f in sc.frames:
        f.T_cw = P[f.index]
    Q, finfo = feature_correct(sc, P, **kw)
    t2 = time.time()
    to_exp = lambda PP: [PP[r["index"]] @ _FLIP if r["index"] in PP else b for r, b in zip(rows, exp)]
    pc_poses, fc_poses = to_exp(P), to_exp(Q)
    meta = dict(cond=cond, scene=sd.name, plane_secs=t1 - t0, feat_secs=t2 - t1, finfo=finfo,
                err_D=pose_err(exp, gt), err_PC=pose_err(pc_poses, gt), err=pose_err(fc_poses, gt))
    if not pose_only:
        from eval.sam3d_synth_prep import gt_run
        write_frames(cl, rows, fc_poses)
        res = gt_run(cl, sd, 1, min_conf, True, 0.004, "stock", True)
        (cl / "result.json").write_text(json.dumps(res, indent=1))
        meta["plane_off_mm"] = res.get("plane_off_mm"); meta["plane_tilt_deg"] = res.get("plane_tilt_deg")
    return root / name, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cond"); ap.add_argument("scenes", nargs="+", type=Path); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rows", type=Path, required=True); ap.add_argument("--pose-only", action="store_true")
    a = ap.parse_args()
    from eval.auto_gate_whatif import one_scene
    rows, metas = [], {}
    for sd in a.scenes:
        try:
            r, meta = build(a.cond, sd, a.out, a.pose_only)
            metas[sd.name] = meta
            if not a.pose_only:
                rr = one_scene(sd.name, sd.parent.parent.name, sd.parent.parent.parent, r)
                for x in rr:
                    x["cond"] = a.cond
                rows += rr
            m = np.mean
            print("ok", a.cond, sd.name, f"alT D/PC/FC {m(meta['err_D']['al_t_mm']):.1f}/{m(meta['err_PC']['al_t_mm']):.1f}/{m(meta['err']['al_t_mm']):.1f} "
                  f"alR {m(meta['err_D']['al_r_deg']):.2f}/{m(meta['err_PC']['al_r_deg']):.2f}/{m(meta['err']['al_r_deg']):.2f} "
                  f"{meta['finfo'].get('n_matches')} matches {meta['finfo'].get('skipped', '')}", flush=True)
        except Exception:
            print("FAIL", a.cond, sd.name, flush=True); traceback.print_exc()
    a.rows.write_text(json.dumps(dict(rows=rows, meta=metas), default=float))


if __name__ == "__main__":
    main()
