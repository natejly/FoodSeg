"""Tests of the shards of the cluster arrays (docs/S3D_FIT.md A3.1): `eval.s3f_core.take_shard` and the `--shard i/n` option of the four runners (fit runner, V_sil cells, Q6, smoke / gate tool): every unit goes to
exactly one task of an array, in the fixed order, and a malformed shard stops the run.  The synthetic mirror of tests/s3f_testkit.py, the work replaced by a recorder; no data file is read and nothing is computed."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import s3f_testkit as TK  # noqa: E402

from eval import s3f_core as K  # noqa: E402
from eval import s3f_fitrun as FR  # noqa: E402
from eval import s3f_q6 as Q6  # noqa: E402
from eval import s3f_vsil as V  # noqa: E402
from tools import s3f_smoke as SM  # noqa: E402


def test_take_shard_partitions_a_list_in_its_order_and_validates_the_spec():
    items = list(range(11))
    parts = [K.take_shard(items, f"{i}/4") for i in range(4)]
    assert parts[0] == [0, 4, 8] and parts[1] == [1, 5, 9] and parts[2] == [2, 6, 10] and parts[3] == [3, 7]
    assert sorted(sum(parts, [])) == items and K.take_shard(items, None) == items and K.take_shard(items, "0/1") == items and K.take_shard([], "2/5") == []
    for bad in ("4/4", "-1/3", "1/0", "x", "1/2/3"):
        with pytest.raises(ValueError):
            K.take_shard(items, bad)


@pytest.fixture(scope="module")
def mk(tmp_path_factory):
    return TK.make_mirror(tmp_path_factory.mktemp("shard"))


def test_every_runner_gives_each_unit_to_exactly_one_shard(mk, monkeypatch, tmp_path):
    seen = []

    def recorder(units, work, workers, log_path, nice=10):
        seen.append([name for name, _ in units])
        return len(units), 0
    monkeypatch.setattr(K, "run_units", recorder)
    base = ["--cells", str(mk["cells"]), "--root", str(mk["mirror"])]
    none = ["--committed", str(tmp_path / "none.csv"), "--extent-rows", str(tmp_path / "none2.csv"), "--align", str(tmp_path / "none3")]
    runners = {"fitrun": lambda sh: FR.main(["run", *base, "--out", str(tmp_path / "f"), "--workers", "1", "--shard", sh]),
               "vsil": lambda sh: V.main(["run", *base, "--out", str(tmp_path / "v"), "--workers", "1", "--shard", sh]),
               "q6": lambda sh: Q6.main(["run", *base, "--out", str(tmp_path / "q"), "--workers", "1", "--shard", sh]),
               "smoke": lambda sh: SM.main([*base, "--out", str(tmp_path / "s"), "--workers", "1", "--shard", sh, *none])}
    for name, run in runners.items():
        seen.clear()
        run("0/1")
        whole = seen[-1]
        parts = []
        for i in range(2):
            run(f"{i}/2")
            parts.append(seen[-1])
        assert sorted(sum(parts, [])) == sorted(whole) and len(set(sum(parts, []))) == len(whole), name                # every unit in exactly one shard
        assert len(whole) == (1 if name == "q6" else 2) and parts[0] == whole[0::2] and parts[1] == whole[1::2], (name, whole, parts)
        with pytest.raises(ValueError):
            run("2/2")
    assert (tmp_path / "s" / "smoke_summary.json").exists() and (tmp_path / "s" / "smoke_summary_0of2.json").exists() and (tmp_path / "s" / "smoke_summary_1of2.json").exists()     # one summary file per shard: tasks of an array never overwrite each other
