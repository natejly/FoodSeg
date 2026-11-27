"""Locate the nondeterminism of foodscan.pose_refine seen in tests/test_pose_refine.py::test_deterministic (verification helper).

    cd pipeline && OMP_NUM_THREADS=1 python eval/verify_det.py [N]
Runs pose_refine on the test fixture N times in one process, records the plane returned by fit_support_plane_info and the refine info, and reports
which stage first differs (plane vs solver).  No pipeline code is modified (the plane fit is wrapped in-process).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import foodscan.pose_refine as pr  # noqa: E402
from test_pose_refine import make_scan  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
planes = []
orig = pr.fit_support_plane_info


def wrapped(pts, *a, **k):
    pl, info = orig(pts, *a, **k)
    planes.append((np.array([*pl.normal, pl.d]), len(pts), float(np.sum(pts[:, 0])), float(np.sum(pts[:, 1])), float(np.sum(pts[:, 2]))))
    return pl, info


pr.fit_support_plane_info = wrapped
_, scan = make_scan(2, 10.0)
res = []
for i in range(N):
    planes.clear()
    out, info = pr.pose_refine(scan)
    res.append((out, info, list(planes)))
base = res[0]
for i, (out, info, pl) in enumerate(res):
    same_in = all(np.array_equal(a[0][:1] if False else a[1:], b[1:]) for a, b in zip(base[2], pl))     # point count and coordinate sums identical (pool the same)
    same_plane = all(np.array_equal(a[0], b[0]) for a, b in zip(base[2], pl))
    dmax = max(float(np.abs(out[k] - base[0][k]).max()) for k in out)
    print(f"run {i}: pool identical {same_in}, plane identical {same_plane}, max |pose diff| vs run0 {dmax:.3e}, mode {info['mode']}, gain_all {info.get('gain_all')}, n planes fits {len(pl)}")
    if not same_plane:
        print("   plane run0", base[2][0][0], "this", pl[0][0], "diff", np.abs(base[2][0][0] - pl[0][0]).max())
