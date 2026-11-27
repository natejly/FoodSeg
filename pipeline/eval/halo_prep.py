"""Halo diagnosis step 0: raw and refined poses + support plane per real scan, cached in /tmp/halo/<scan>/prep.npz and
(refined, ARKit convention) /tmp/halo/work/<scan>_m+0/poses_refined.json so later carve runs can use `poses="refined"` with fixed poses.

  OMP_NUM_THREADS=1 python -m eval.halo_prep SCAN        (run from pipeline/)
Everything under /tmp; scan data and masks are only read (symlinks).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

os.environ.setdefault("EB_WORK", "/tmp/halo/work")
from eval import errbudget_real_run as R  # noqa: E402
from foodscan.fuse import fuse  # noqa: E402
from foodscan.loader import Scan  # noqa: E402
from foodscan.pose_refine import food_masks, pose_refine  # noqa: E402
from foodscan.volume import fit_support_plane_info  # noqa: E402

REFINE_KW = {"raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}
UP = np.array([0.0, 1.0, 0.0])
CV = np.diag([1.0, -1.0, -1.0, 1.0])


def plane_for(scan):
    mesh, pcd = fuse(scan, voxel=0.0015, stride=2)
    pl, info = fit_support_plane_info(np.asarray(pcd.points), up_hint=UP)
    return pl.normal, pl.d, info


if __name__ == "__main__":
    s = sys.argv[1]
    sd = R.scan_dir_for(s, 0)
    out = Path("/tmp/halo") / s
    out.mkdir(parents=True, exist_ok=True)
    sc = Scan(sd, poses="arkit")
    P_raw = {f.index: f.T_cw.copy() for f in sc.frames}
    n_raw, d_raw, _ = plane_for(sc)
    P_ref, info = pose_refine(sc, up_hint=UP, masks=food_masks(sd / "masks", sc.frames), **REFINE_KW)
    print("refine mode", info.get("mode"), flush=True)
    for f in sc.frames:
        f.T_cw = P_ref[f.index]
    n_ref, d_ref, _ = plane_for(sc)
    idx = np.array(sorted(P_raw))
    np.savez(out / "prep.npz", idx=idx, P_raw=np.array([P_raw[i] for i in idx]), P_ref=np.array([P_ref[i] for i in idx]),
             n_raw=n_raw, d_raw=d_raw, n_ref=n_ref, d_ref=d_ref)
    (sd / "poses_refined.json").write_text(json.dumps({str(i): (P_ref[i] @ CV).tolist() for i in idx}))   # ARKit convention (loader multiplies by CV)
    print(s, "raw plane d", d_raw, "ref plane d", d_ref, "mode", info.get("mode"))
