"""Toy tests for the label hooks of eval.volseg_run (no run_meal)."""
import json
import sys
import types

import numpy as np

from eval import volseg_run as R


def test_joint_labels_merge_touching(tmp_path):
    a = np.stack([np.linspace(0, 0.02, 30), np.zeros(30), np.zeros(30)], 1)
    b = a + np.array([0.0215, 0, 0])            # 1.5 mm from a's end (spacing 0.7 mm): touching at 3 mm
    c = a + np.array([0.0, 0.2, 0])             # far
    pts = np.concatenate([a, b, c])
    lab = np.repeat([1, 2, 3], 30).astype(np.int32)
    lp = tmp_path / "lift.npz"
    np.savez(lp, lift_label=lab)
    info = {}
    out = R.joint_labels_fn(3.0, info)(str(lp), pts)
    assert len(set(out[:60].tolist())) == 1 and out[60] == 3
    assert sorted(map(sorted, info["joint_groups"].values())) == [[1, 2], [3]]


def test_seg_labels_exact_and_nn(tmp_path):
    xyz = np.random.default_rng(0).random((50, 3)).astype(np.float32)
    lab = np.arange(50, dtype=np.int32) % 3
    np.savez(tmp_path / "s.seg.npz", xyz=xyz, label=lab)
    (tmp_path / "s.seg.json").write_text(json.dumps({"instances": {"1": {"name": "a"}}}))
    info = {}
    fn = R.seg_labels_fn(tmp_path, "s", info)
    assert (fn("x", xyz.astype(np.float64)) == lab).all() and info["map"] == "exact"
    out = fn("x", xyz[::-1].astype(np.float64))
    assert (out == lab[::-1]).all() and info["map"].startswith("nn")


def test_hook_install_is_visible_to_run_meal_import():
    R.install_hook(lambda lp, pts: np.zeros(len(pts), np.int32))
    from pipeline.seg3d.eval import refine  # noqa: PLC0415
    assert refine("x", np.zeros((4, 3))).shape == (4,)
    assert isinstance(sys.modules["pipeline.seg3d.eval"], types.ModuleType)
