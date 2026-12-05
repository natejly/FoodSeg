"""Tests of pipeline/tools/agentdesign_val.py (design-study ladder and ceilings on the 95-scene validation table): reads saved rows only."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
sys.path.insert(0, str(ROOT / "pipeline"))

import agentdesign_val as AV  # noqa: E402


def test_selftest_reproduces_table_and_pricing():
    AV.selftest()


def test_fastboot_matches_boot_on_median_and_mean():
    rng = np.random.default_rng(1)
    v = rng.normal(size=40)
    ref = AV.AD.Boot(40, B=300).stat([np.array([x]) for x in v])
    assert np.allclose(ref, AV.FastBoot(40, B=300).plate(v))
    cl = np.repeat(np.arange(10), 4)
    per = [v[cl == i] for i in range(10)]
    assert np.allclose(AV.AD.Boot(10, B=300).stat(per), AV.FastBoot(10, B=300).item(v, cl))
    assert np.allclose(AV.AD.Boot(10, B=300).stat(per, np.mean), AV.FastBoot(10, B=300).item(v, cl, "mean"))


def test_lmdi_parts_add_up_and_populations():
    V = AV.load_val()
    assert len(V["pop55"]) == 55 and len(V["pop95"]) == 95
    for arm in ("FROZEN1", "BASE"):
        A = AV.arrays(V, arm, V["pop55"])
        parts = AV.lmdi_parts(A)
        assert np.allclose(parts["v"] + parts["d"] + parts["c"], A["kh"] - A["kt"], atol=1e-6)
