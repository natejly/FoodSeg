"""Instance-aware merge (opt-in run_meal merge="instance"): labels.pair_evidence / make_keep_apart / merge_contiguous(keep_apart=).

    python tests/test_instance_merge.py        (or pytest)
"""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np                                    # noqa: E402

from foodscan import labels as L                      # noqa: E402
from foodscan.labels import make_keep_apart, merge_contiguous, pair_evidence   # noqa: E402


def blob(x0, n=10):
    g = np.arange(n) * 0.002
    return np.stack(np.meshgrid(g + x0, g, g, indexing="ij"), -1).reshape(-1, 3)


def _scene(monkeypatch, joint_frames, split_frames):
    """Two touching 2 cm blobs (labels 1, 2) seen by fake frames whose mask is 1 everywhere (joint) or 1 | 2 split at the seam (x = 0.02)."""
    P = [blob(0), blob(0.020, n=4)]       # the small one is wrapped against the big one (contact 1.0 of the smaller)
    pts = np.concatenate(P)
    lab = np.concatenate([np.full(len(p), l) for p, l in zip(P, (1, 2))]).astype(np.int32)
    masks = {}
    for i in range(joint_frames + split_frames):
        m = np.ones((1, 60), np.uint8)
        if i >= joint_frames:
            m[0, 20:] = 2
        masks[i] = m
    scan = types.SimpleNamespace(frames=[types.SimpleNamespace(index=i) for i in masks])

    def fake_visible(frame, points, mask_shape, **kw):   # every point visible; mask pixel = x in mm
        return np.arange(len(points)), np.floor(points[:, 0] * 1000).astype(int), np.zeros(len(points), int), np.ones(len(points))
    monkeypatch.setattr(L, "visible_indices", fake_visible)
    return scan, masks, pts, lab


def test_pair_evidence_counts_frames_where_one_mask_covers_both(monkeypatch):
    scan, masks, pts, lab = _scene(monkeypatch, joint_frames=2, split_frames=6)
    ev = pair_evidence(scan, masks, pts, lab, 1, 2)
    assert ev["frames"] == 8 and ev["joint"] == 2 and abs(ev["co_frac"] - 0.25) < 1e-9
    assert pair_evidence(scan, masks, pts, lab, 1, 2, remap={2: 1})["co_frac"] == 1.0     # a repaired id counts as the same id


def test_instance_merge_keeps_touching_instances_apart_and_merges_fragments(monkeypatch):
    names = {1: "grape", 2: "grape"}
    scan, masks, pts, lab = _scene(monkeypatch, joint_frames=0, split_frames=8)           # two masks in every frame: two instances
    log = []
    _, _, remap = merge_contiguous(pts, lab, names)
    assert remap == {2: 1}                                                                 # default unchanged: name only
    _, _, remap = merge_contiguous(pts, lab, names, keep_apart=make_keep_apart(scan, masks, pts, lab, {}, log=log))
    assert remap == {} and log[0]["keep_apart"] and log[0]["frames"] == 8
    scan, masks, pts, lab = _scene(monkeypatch, joint_frames=3, split_frames=5)           # one mask covers both in 3 of 8 frames: fragments
    _, _, remap = merge_contiguous(pts, lab, names, keep_apart=make_keep_apart(scan, masks, pts, lab, {}))
    assert remap == {2: 1}
    scan, masks, pts, lab = _scene(monkeypatch, joint_frames=0, split_frames=2)           # fewer than MERGE_MIN_FRAMES frames see both: no evidence, merges
    _, _, remap = merge_contiguous(pts, lab, names, keep_apart=make_keep_apart(scan, masks, pts, lab, {}))
    assert remap == {2: 1}


def test_apart_generic_blocks_generic_to_named_merge():
    g = np.mgrid[0:6, 0:6, 0:6].reshape(3, -1).T * 0.004
    pts = np.vstack([g, g + [0.024, 0, 0]])                 # two touching blocks
    lab = np.r_[np.full(len(g), 1), np.full(len(g), 2)].astype(np.int32)
    names = {1: "rice", 2: "food"}
    assert merge_contiguous(pts, lab, names)[2] == {2: 1}                                          # default: generic joins the named neighbour
    assert merge_contiguous(pts, lab, names, keep_apart=lambda a, b: True)[2] == {2: 1}            # keep_apart alone leaves the generic rule
    assert merge_contiguous(pts, lab, names, keep_apart=lambda a, b: True, apart_generic=True)[2] == {}
