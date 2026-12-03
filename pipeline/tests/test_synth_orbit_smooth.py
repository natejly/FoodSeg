"""synth.spec.orbit_poses: the default (SYNTH_PATH_SMOOTH_S unset) is bit-identical to the pre-change generator; the smooth option correlates the hand-held jitter in time."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from synth import spec


def _old_spec():
    try:
        src = subprocess.run(["git", "show", "HEAD:pipeline/synth/spec.py"], cwd=Path(__file__).parent, capture_output=True, text=True, check=True, timeout=20).stdout
    except Exception:       # noqa: BLE001
        return None
    if "SYNTH_PATH_SMOOTH_S" in src:
        src = subprocess.run(["git", "show", "0c88be30:pipeline/synth/spec.py"], cwd=Path(__file__).parent, capture_output=True, text=True, check=True, timeout=20).stdout
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("synth._spec_ref", loader=None))
    m.__package__ = "synth"
    sys.modules["synth._spec_ref"] = m
    exec(compile(src, "spec_ref.py", "exec"), m.__dict__)
    return m


@pytest.mark.parametrize("dish_r", [None, 0.12])
def test_default_bit_identical(dish_r, monkeypatch):
    monkeypatch.delenv("SYNTH_PATH_SMOOTH_S", raising=False)
    ref = _old_spec()
    if ref is None:
        pytest.skip("no git history")
    for n in (24, 96):
        a = ref.orbit_poses(np.random.default_rng(4), n, np.array([0, 0, 0.02]), dish_r)
        b = spec.orbit_poses(np.random.default_rng(4), n, np.array([0, 0, 0.02]), dish_r)
        assert all(np.array_equal(x, y) for x, y in zip(a[0], b[0])) and a[1] == b[1]


def test_smooth_reduces_consecutive_rotation(monkeypatch):
    def step(env):
        if env:
            monkeypatch.setenv("SYNTH_PATH_SMOOTH_S", env)
        else:
            monkeypatch.delenv("SYNTH_PATH_SMOOTH_S", raising=False)
        P, _ = spec.orbit_poses(np.random.default_rng(4), 96, np.array([0, 0, 0.02]), 0.12)
        r = [np.degrees(np.arccos(np.clip((np.trace(P[i][:3, :3].T @ P[i + 1][:3, :3]) - 1) / 2, -1, 1))) for i in range(95)]
        return np.median(r)
    assert step("1.0") < 0.7 * step("")
