"""Tests of the cluster side of the synthetic sweep (track MAIN/s3dfit, stage 1e; docs/S3D_FIT_METHODS.md 3.8): the task lists of the two arrays are exactly the scenes of the plan's blocks, and the committed lists are the ones
the code writes now.  Plan only; no part is read."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_task_lists_are_exactly_the_scenes_of_the_blocks():
    from eval import s3dfit_synth as SY
    from tools import s3dfit_synth_tasks as T
    both = []
    for block in ("A", "B"):
        sc = T.task_scenes(block)
        assert len(sc) == 70 and len(set(sc)) == 70
        assert set(sc) == set(SY.plan_scenes(block=block))
        assert all(SY.block_of(f, s) == block for f, s in sc)
        ranks = [SY.volume_rank(f, s) for f, s in sc]
        assert ranks == sorted(ranks, reverse=True)                       # the largest volume first: the costly scenes start first
        assert {f: sum(1 for g, _ in sc if g == f) for f in SY.FAMILIES} == {f: 10 for f in SY.FAMILIES}
        both += sc
    assert len(set(both)) == 140 and set(both) == set(SY.plan_scenes(block="AB"))


def test_committed_task_files_are_what_the_code_writes():
    from tools import s3dfit_synth_tasks as T
    for block in ("A", "B"):
        path = ROOT / "results" / "s3dfit" / "synth" / f"cluster_tasks_{block}.tsv"
        assert path.exists(), path
        text = path.read_text()
        assert text == T.task_text(block)
        lines = text.splitlines()
        assert len(lines) == 70 and all(len(ln.split("\t")) == 2 for ln in lines)


def test_cluster_scripts_parse():
    for name in ("s3f_syn.sbatch", "s3f_syn_deploy.sh", "s3f_syn_submit.sh"):
        r = subprocess.run(["bash", "-n", str(ROOT / "scripts" / "bouchet" / name)], capture_output=True, text=True)
        assert r.returncode == 0, (name, r.stderr)
