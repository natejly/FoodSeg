"""VERBATIM copy of pipeline/eval/sam3d_real/improve/baseline.py at git 28a5d322^ (baseline_row: SAM 3D pose + extent scale), only the import of `common` changed."""
"""Baseline = analyze_real.py's pm/mono x raw/extent_matched/aligned volumes, through common.evaluate.
    python baseline.py [base|more] [out_name]
raw = scale^3 V with SAM 3D's own layout scale (pm: metric via LiDAR pointmap; mono: arbitrary scale).
extent_matched = scale additionally multiplied by sqrt(h_lidar/h_mesh * L_lidar/L_mesh) (height above table, long horizontal axis).
aligned = the ICP variant; ICP is rigid, so its volume is (s_fix*scale)^3 V with s_fix = 1 for pm and the extent scale for mono.
=> pm/aligned == pm/raw and mono/aligned == mono/extent_matched; ICP only changes the pose (diagnostic residual not computed here).
"""
import sys
import numpy as np
from eval.splat_s3d.s3d_common import evaluate, MODES


def baseline_row(f, item, mode):
    """Per-frame diagnostics + the three volumes (mL) for one mode, or None if SAM 3D output is missing."""
    s = f.sam(mode)
    if s is None:
        return None
    P, n, d = item.P, item.n, item.d
    import trimesh
    Q = trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0]
    conv = f.best_conv(s, Q, P)
    Qw = f.sam_to_world(Q, s, conv)
    if mode == "mono":                                   # no metric info: start centred on the points
        Qw = Qw - np.median(Qw, 0) + np.median(P, 0)
    hP = float(np.percentile(P @ n + d, 99))
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)
    xy = np.stack([P @ u2, P @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    hM = float(np.ptp(Qw @ n)); LM = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ax))
    s_ext = float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0
    s_fix = 1.0 if mode == "pm" else s_ext
    V = s.local_vol * 1e6
    return dict(raw=(s.scale ** 3) * V, extent_matched=(s_ext * s.scale) ** 3 * V, aligned=(s_fix * s.scale) ** 3 * V,
                pose_scale=s.scale, ext_scale_rel=s_ext, lidar_h_cm=hP * 100, lidar_len_cm=LP * 100,
                mesh_h_cm=hM * 100, mesh_len_cm=LM * 100, conv=conv)


def baseline(item):
    out = {}
    for mode in MODES:
        for f in item.frames:
            r = baseline_row(f, item, mode)
            if r:
                for k in ("raw", "extent_matched", "aligned"):
                    out.setdefault(f"{mode}/{k}", {})[f.id] = r[k]
                print(f"  {item.key} f{f.id} {mode}: " + " ".join(f"{k}={v:.1f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()), flush=True)
    return out


if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "base"
    evaluate(baseline, sys.argv[2] if len(sys.argv) > 2 else f"baseline_{ds}", dataset=ds)
