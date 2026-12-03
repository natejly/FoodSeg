"""splatfuse: the 2 real scans as splat inputs.  A 48-frame subset of each scan (evenly spaced, as `eval.realcheck_run`'s n = 48 phase 0) with the stored SAM 3 masks, and the SHIPPED pose refinement of
that subset (`eval.realcheck_posearms.compute_r0`: the pose_refine call run_meal makes, with the food masks), written as the refit cache `<work>.npz` that `eval.splat_core.shipped_poses` reads.

    python -m eval.splat_real_prep --scans SCAN_DIR [SCAN_DIR ...] --masks-from DIR --out ROOT [--n 48]

Output ROOT/work/<scan>__n<N>/ (scan-like dir, symlinks) and ROOT/refit/<scan>__n<N>.npz.  The splat then uses 24 of the 48 frames (every second) as train and 4 of the in-between ones as held-out
(`splat_core.split_positions`).  No GT exists for real scans.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, nargs="+", required=True)
    ap.add_argument("--masks-from", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=48)
    a = ap.parse_args(argv)
    from eval.realcheck_posearms import compute_r0
    from eval.realcheck_run import make_work, subset_positions
    refit = a.out / "refit"
    for sc in a.scans:
        N = sum(1 for ln in (sc / "frames.jsonl").read_text().splitlines() if ln.strip())
        pos = subset_positions(N, a.n, 0, 4)
        work = a.out / "work" / f"{sc.name}__n{a.n}"
        msrc = a.masks_from / sc.name
        msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
        idx = make_work(sc, msrc, work, pos)
        E, R0, info = compute_r0(work, refit)
        print(sc.name, "frames", len(idx), "refine mode", info.get("mode"), flush=True)
        (a.out / f"{work.name}.json").write_text(json.dumps({"scan": sc.name, "positions": pos, "frame_indices": idx, "refine_info": {k: v for k, v in info.items() if isinstance(v, (int, float, str, bool, type(None)))}}))


if __name__ == "__main__":
    main()
