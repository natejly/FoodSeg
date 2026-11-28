"""Are two SAM dump directories identical in every frame / prompt mask and score? (used to check that a code change of the combiner does not alter a built hybrid dump)

    python -m eval.seg_upgrade.dump_diff DIR_A DIR_B   -> prints the number of differing scenes, exit 1 if any
"""
import sys
from pathlib import Path

import numpy as np

from foodscan.sam_replay import ReplayBackend


def same(a: Path, b: Path) -> bool:
    x, y = ReplayBackend(a), ReplayBackend(b)
    if x.idx["prompts"] != y.idx["prompts"] or set(x.idx["frames"]) != set(y.idx["frames"]):
        return False
    for fi in x.idx["frames"]:
        for p in x.idx["prompts"]:
            (m1, s1), (m2, s2) = x.detect(int(fi), p), y.detect(int(fi), p)
            if m1.shape != m2.shape or not np.array_equal(m1, m2) or not np.array_equal(s1, s2):
                return False
    return True


if __name__ == "__main__":
    A, B = Path(sys.argv[1]), Path(sys.argv[2])
    fs = sorted(A.rglob("*.npz"))
    bad = [f for f in fs if not same(f, B / f.relative_to(A))]
    print(f"{len(fs)} scenes compared, {len(bad)} differ", [str(f) for f in bad[:5]])
    sys.exit(1 if bad else 0)
