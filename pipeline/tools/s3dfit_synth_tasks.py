"""The task lists of the two cluster arrays of the synthetic sweep (track MAIN/s3dfit, stage 1e; docs/S3D_FIT_METHODS.md 3.8).

    PYTHONPATH=pipeline python3 -m tools.s3dfit_synth_tasks [--out results/s3dfit/synth]

writes `cluster_tasks_A.tsv` and `cluster_tasks_B.tsv`: one line `family<TAB>seed` per scene of the block (70 lines each, no header), taken from the code's own plan (`eval.s3dfit_synth.plan_scenes(block=...)`) in
the order of `sweep --order lpt` (the largest volume first), so that the array index of a task is the line number minus 1 and the costly scenes start first.  The plan only (family, seed, volume rank): no part and no
result of any fit is read.  `scripts/bouchet/s3f_syn_submit.sh` submits one array task per line; `scripts/bouchet/s3f_syn.sbatch` reads line (index + 1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from eval import s3dfit_synth as SY


def task_scenes(block: str) -> list[tuple[str, int]]:
    """The (family, seed) of every scene of the block, the largest volume first (the order of `claim --order lpt`)."""
    if block not in ("A", "B"):
        raise ValueError(block)
    return SY.ordered_scenes(SY.plan_scenes(block=block), "lpt")


def task_text(block: str) -> str:
    return "".join(f"{f}\t{s}\n" for f, s in task_scenes(block))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/synth"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for block in ("A", "B"):
        path = a.out / f"cluster_tasks_{block}.tsv"
        path.write_text(task_text(block))
        print(f"{path}: {len(task_scenes(block))} lines")


if __name__ == "__main__":
    main()
