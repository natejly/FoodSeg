"""Are two SAM dump directories identical in every frame / prompt mask and score? (used to check that a code change of the combiner does not alter a built hybrid dump)

    python -m eval.seg_upgrade.dump_diff DIR_A DIR_B   -> prints the number of differing scenes, exit 1 if any

A scene missing on either side, an extra file, a different prompt list, frame set, frame size or detection count, or any differing mask / score counts as a difference.
"""
import sys
from pathlib import Path

import numpy as np

from foodscan.sam_replay import ReplayBackend


def same(a: Path, b: Path) -> bool:
    x, y = ReplayBackend(a), ReplayBackend(b)
    if x.idx["prompts"] != y.idx["prompts"] or set(x.idx["frames"]) != set(y.idx["frames"]):
        return False
    for fi, fx in x.idx["frames"].items():
        fy = y.idx["frames"][fi]
        if fx["hw"] != fy["hw"] or fx["dets"] != fy["dets"]:
            return False
        for p in x.idx["prompts"]:
            (m1, s1), (m2, s2) = x.detect(int(fi), p), y.detect(int(fi), p)
            if m1.shape != m2.shape or not np.array_equal(m1, m2) or not np.array_equal(s1, s2):
                return False
    return True


def diff(A: Path, B: Path) -> list[str]:
    rel = lambda r: {f.relative_to(r) for f in r.rglob("*.npz") if ".tmp" not in f.name}   # noqa: E731
    ra, rb = rel(A), rel(B)
    bad = [f"only in A: {f}" for f in sorted(ra - rb)] + [f"only in B: {f}" for f in sorted(rb - ra)]
    bad += [f"differs: {f}" for f in sorted(ra & rb) if not same(A / f, B / f)]
    return bad


if __name__ == "__main__":
    bad = diff(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"{len(bad)} differences", bad[:5])
    sys.exit(1 if bad else 0)
