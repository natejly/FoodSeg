"""Volume ladder + component budget of the low-ring arms (docs/LOW_RING.md): a thin adapter around `eval.surfbias_run` (used as is, not edited).

    python -m eval.lowring_run --list LIST --out ROOT --tag ARM --rungs B,P,NP [--shard i --nshards n] [--limit N]    (all other surfbias_run options pass through)
    python -m eval.lowring_run --check SCAN_DIR [SCAN_DIR ...]                                                         (GT-pose gate, no run)
    python -m eval.lowring_run ... --vote-frac 0                                                                         (exploratory: carve min_votes = 2 whatever the number of frames)

What it changes: the P / NP rungs of `eval.volseg_run.setup` take their GT camera poses from `eval.sam3d_synth_drift.gt_poses`, which regenerates the drift random walk for `len(rows)` frames and is exact only
for a full scan of the generator's own frame list.  A low-ring scan IS a full scan of the generator's own (longer / changed) frame list, but the study must not rely on that: the adapter swaps in the spec-based
GT (`eval.gsr_common.spec_gt_poses`: world_to_arkit @ the generator spec's true c2w, exact for any frame set; the spec is `<scans root>/../specs/<scene>/spec.json`), and refuses to run a scan whose spec
GT differs from the harness reconstruction by more than 1e-6 m / 1e-6 deg (`check_scan`).  Rung B (shipped, drifting poses) and everything else are untouched.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

POSE_TOL_M, POSE_TOL_DEG = 1e-6, 1e-6


def _rot_err_deg(A: np.ndarray, B: np.ndarray) -> float:
    R = A[:3, :3].T @ B[:3, :3]
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2     # atan2 form: exact for tiny angles (arccos of the trace is limited to ~1e-6 deg)
    return float(np.degrees(np.arctan2(np.linalg.norm(v), (np.trace(R) - 1) / 2)))


def check_scan(sd: Path) -> dict:
    """GT-pose gate of one scan: spec-based GT vs the harness reconstruction (max translation m / rotation deg over the frames), plus the exported-minus-GT drift (QA)."""
    from eval import sam3d_synth_drift as D
    from eval.gsr_common import spec_gt_poses
    sd = Path(sd)
    rows = D.load_rows(sd)
    G = spec_gt_poses(sd)
    if G is None:
        raise FileNotFoundError(f"{sd}: generator spec not found (<root>/specs/<scene>/spec.json next to scans/)")
    hfn = getattr(D, "gt_poses_harness", D.gt_poses)                                   # the harness reconstruction (the original, also after install_spec_gt)
    gtj = json.loads((sd / "gt.json").read_text())
    vs = gtj.get("views_subset")
    if vs and vs.get("from") and gtj.get("gt_frame_map"):
        # a frame subset of a parent scan (T6s): the harness reconstruction is only exact for the PARENT's full frame list (the known gt_poses bug); check the subset against the parent's
        # reconstruction at the kept frames, and the subset's own exported poses against the parent's rows
        par = Path(vs["from"])
        prow = D.load_rows(par)
        Hp = np.array(hfn(par, prow), float)
        H = Hp[np.array(vs["indices"])]
        Ep = np.array([r["transform"] for r in prow], float)[np.array(vs["indices"])]
        if np.abs(Ep - np.array([r["transform"] for r in rows], float)).max() > 1e-12:
            raise RuntimeError(f"{sd}: exported poses of the subset differ from the parent's")
    else:
        H = np.array(hfn(sd, rows), float)
    E = np.array([r["transform"] for r in rows], float)
    if len(G) != len(rows) or len(H) != len(rows):
        raise RuntimeError(f"{sd}: {len(rows)} frames but spec GT has {len(G)}")
    dt = np.linalg.norm(G[:, :3, 3] - H[:, :3, 3], axis=1)
    dr = np.array([_rot_err_deg(g, h) for g, h in zip(G, H)])
    drift_t = np.linalg.norm(G[:, :3, 3] - E[:, :3, 3], axis=1) * 1e3
    drift_r = np.array([_rot_err_deg(g, e) for g, e in zip(G, E)])
    return {"scan": sd.name, "n_frames": len(rows), "max_t_err_m": float(dt.max()), "max_rot_err_deg": float(dr.max()), "ok": bool(dt.max() < POSE_TOL_M and dr.max() < POSE_TOL_DEG),
            "drift_t_mm_med": float(np.median(drift_t)), "drift_t_mm_max": float(drift_t.max()), "drift_rot_deg_med": float(np.median(drift_r)), "drift_rot_deg_max": float(drift_r.max())}


def install_spec_gt() -> None:
    """Make volseg_run.setup (P / NP rungs) read the spec-based GT; verified per scan against the harness reconstruction before the run."""
    from eval import sam3d_synth_drift as D
    from eval.gsr_common import spec_gt_poses
    if getattr(D, "_lowring_patched", False):
        return
    orig = D.gt_poses
    checked: dict = {}

    def gt_poses(sd, rows):
        sd = Path(sd)
        if str(sd) not in checked:
            checked[str(sd)] = check_scan(sd)
            if not checked[str(sd)]["ok"]:
                raise RuntimeError(f"GT-pose gate failed: {checked[str(sd)]}")
        G = spec_gt_poses(sd)
        return [np.array(T) for T in G]
    D.gt_poses_harness = orig
    D.gt_poses = gt_poses
    D._lowring_patched = True


def install_vote_frac(frac: float) -> None:
    """Exploratory estimator variant (docs/LOW_RING.md amendment on the carve vote threshold): `foodscan.volume.CARVE_VOTE_FRAC` (shipped 0.05: a voxel is carved after max(2, ceil(0.05 x n_views)) votes, i.e. 2 for 24
    / 32 frames, 3 for 48, 4 for 64, 5 for 96) is overridden at run time (module global read at call time; no file is edited, the pipeline fingerprint is unchanged).  frac 0 -> min_votes 2 for every scan length."""
    import foodscan.volume as V
    V.CARVE_VOTE_FRAC = float(frac)


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--vote-frac" in argv:
        k = argv.index("--vote-frac")
        install_vote_frac(float(argv[k + 1]))
        del argv[k:k + 2]
    if argv and argv[0] == "--check":
        res = [check_scan(Path(p)) for p in argv[1:]]
        print(json.dumps(res, indent=1))
        sys.exit(0 if all(r["ok"] for r in res) else 1)
    install_spec_gt()
    from eval import surfbias_run
    surfbias_run.main(argv)


if __name__ == "__main__":
    main()
