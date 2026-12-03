"""Regression test of the GT-pose bug found by gsrecon (docs/GS_RECON.md "GT poses for frame subsets"): eval.sam3d_synth_drift.gt_poses regenerates the pose-drift random walk for len(rows) frames
with gt.json's noise parameters, which equals the exported drift only for ALL frames of the generator's scan with unscaled parameters.  eval.gsr_common.spec_gt_poses / gt_poses take the truth
from the generator spec (world_to_arkit @ true c2w, picked with gt_frame_map) and must be exact for strided subsets and rescaled-drift variants.

Synthetic part: runs anywhere (numpy).  Real-data part: one dense 96-view scene (full / stride-4 subset / rescaled) and one 24-view DEV scene, skipped when the cluster paths are absent."""
import dataclasses
import json
import os
from pathlib import Path

import numpy as np
import pytest

from eval import gsr_common as C

try:
    from synth.lidar import PoseNoiseParams, perturb_poses
except ImportError:                                                  # pragma: no cover
    PoseNoiseParams = None


def _c2w(rng, n):
    out = []
    for i in range(n):
        a = 2 * np.pi * i / n
        z = -np.array([np.cos(a), -0.8, np.sin(a)])
        z /= np.linalg.norm(z)
        x = np.cross(z, [0, 1.0, 0])
        x /= np.linalg.norm(x)
        T = np.eye(4)
        T[:3, :3] = np.stack([x, np.cross(z, x), z], 1)
        T[:3, 3] = 0.3 * np.array([np.cos(a), 0.8, np.sin(a)]) + rng.normal(0, 1e-3, 3)
        out.append(T)
    return out


def _scene(tmp, n_full=96, step=4, scale=None):
    """Generator dir with spec + a frame-subset scan dir built the way eval.tdsim_views.make_subset does."""
    rng = np.random.default_rng(0)
    gen = Path(tmp) / "gen"
    sid = "s999001"
    (gen / "specs" / sid).mkdir(parents=True)
    (gen / "scans" / sid).mkdir(parents=True)
    true = _c2w(rng, n_full)
    (gen / "specs" / sid / "spec.json").write_text(json.dumps({"camera": {"c2w": [t.tolist() for t in true]}}))
    A = np.array([[1.0, 0, 0, 0.1], [0, 0, 1.0, 0.2], [0, -1.0, 0, 0.3], [0, 0, 0, 1.0]])
    pn = dataclasses.asdict(PoseNoiseParams())
    pn["jump_m"] = list(pn["jump_m"])
    seed = 7
    p = dict(pn, jump_m=tuple(pn["jump_m"]))
    if scale is not None:
        p = dict(p, trans_step_m=p["trans_step_m"] * scale, rot_step_deg=p["rot_step_deg"] * scale, jump_p=p["jump_p"] * scale ** 2)
    exp = [A @ T for T in perturb_poses(true, np.random.default_rng([seed, 999001, 7]), PoseNoiseParams(**p))]
    idx = list(range(0, n_full, step))
    sd = Path(tmp) / "variant" / sid
    sd.mkdir(parents=True)
    gt = {"scene_id": sid, "world_to_arkit": A.tolist(), "pose_noise": pn, "provenance": {"seed": seed}, "gt_frame_map": idx,
          "views_subset": {"n": len(idx), "step": step, "from": str(gen / "scans" / sid), "nopose": False}, "depth_sensor": {"source_scan": str(gen / "scans" / sid)}}
    (sd / "gt.json").write_text(json.dumps(gt))
    (sd / "frames.jsonl").write_text("".join(json.dumps({"index": k, "transform": exp[i].tolist()}) + "\n" for k, i in enumerate(idx)))
    return sd, np.array([A @ true[i] for i in idx]), A, true, exp


def _old_gt(sd):
    from eval.gsr_gtcheck import old_gt
    return old_gt(Path(sd))


@pytest.mark.skipif(PoseNoiseParams is None, reason="synth.lidar not importable")
@pytest.mark.parametrize("scale", [None, 0.5])
def test_subset_gt_from_spec_is_exact_and_harness_gt_is_not(tmp_path, scale):
    sd, want, A, true, exp = _scene(tmp_path, scale=scale)
    got = C.spec_gt_poses(sd)
    assert got.shape == want.shape and np.abs(got - want).max() < 1e-12
    assert np.abs(C.gt_poses(sd) - want).max() < 1e-12
    old = _old_gt(sd)
    d_mm = np.linalg.norm(old[:, :3, 3] - want[:, :3, 3], axis=1) * 1e3
    assert d_mm.max() > 1.0, "the harness reconstruction should be wrong for a strided subset"


@pytest.mark.skipif(PoseNoiseParams is None, reason="synth.lidar not importable")
def test_full_unscaled_scan_harness_gt_is_exact(tmp_path):
    """The 24-view / full-scan case is unaffected: harness reconstruction == spec truth."""
    sd, want, *_ = _scene(tmp_path, n_full=24, step=1)
    assert np.abs(_old_gt(sd) - C.spec_gt_poses(sd)).max() < 1e-9
    d = json.loads((sd / "gt.json").read_text())
    d.pop("gt_frame_map"), d.pop("views_subset")
    (sd / "gt.json").write_text(json.dumps(d))
    assert np.abs(C.spec_gt_poses(sd) - want).max() < 1e-12


def test_subset_without_spec_raises(tmp_path):
    sd = Path(tmp_path) / "x" / "s1"
    sd.mkdir(parents=True)
    (sd / "gt.json").write_text(json.dumps({"scene_id": "s1", "world_to_arkit": np.eye(4).tolist(), "gt_frame_map": [0, 4], "views_subset": {"from": str(tmp_path / "nowhere" / "a" / "b")}}))
    assert C.spec_gt_poses(sd) is None
    with pytest.raises(FileNotFoundError):
        C.gt_poses(sd)


DENSE = Path(os.environ.get("GSR_TEST_DENSE", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/tdsim/views96s/lidar_n24_orig/s903924"))
DENSE_FULL = Path(os.environ.get("GSR_TEST_DENSE_FULL", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/tdsim/gen96s/scans/s903924"))
STD = Path(os.environ.get("GSR_TEST_STD", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3dplate/pilot_v2/scans/s901000"))


@pytest.mark.skipif(not (DENSE.exists() and DENSE_FULL.exists() and PoseNoiseParams is not None), reason="cluster dense scene")
def test_real_dense_scene_stored_exported_poses_are_spec_truth_times_drift():
    """Stored per-frame data vs spec: every exported pose of the stride-4 subset is world_to_arkit @ D_idx @ true_idx with D the drift of the FULL 96-frame walk (regenerated), i.e. the spec
    truth picked with gt_frame_map is the true pose of the stored frame; and the harness GT is off by centimetres on the subset."""
    G = C.spec_gt_poses(DENSE)
    gt = json.loads((DENSE / "gt.json").read_text())
    rows = [json.loads(ln) for ln in (DENSE / "frames.jsonl").read_text().splitlines() if ln.strip()]
    full = json.loads((DENSE_FULL / "gt.json").read_text())
    pn = dict(full["pose_noise"])
    pn["jump_m"] = tuple(pn["jump_m"])
    spec = json.loads((DENSE_FULL.parent.parent / "specs" / full["scene_id"] / "spec.json").read_text())
    true = [np.array(c) for c in spec["camera"]["c2w"]]
    W2A = np.array(full["world_to_arkit"])
    exp = [W2A @ t for t in perturb_poses(true, np.random.default_rng([int(full["provenance"]["seed"]), int(full["scene_id"].lstrip("s")), 7]), PoseNoiseParams(**pn))]
    for k, i in enumerate(gt["gt_frame_map"]):
        assert np.abs(np.array(rows[k]["transform"]) - exp[i]).max() < 1e-9
    assert np.abs(G - np.array([W2A @ true[i] for i in gt["gt_frame_map"]])).max() < 1e-12
    assert np.linalg.norm(_old_gt(DENSE)[:, :3, 3] - G[:, :3, 3], axis=1).max() > 0.005
    try:                                                              # the tdsim / mvsgeo GT function agrees with ours
        from eval.tdsim_run import gt_cameras
    except Exception:                                                 # noqa: BLE001  (heavy imports not available)
        return
    assert np.abs(np.asarray(gt_cameras(DENSE)[0]) - G).max() < 1e-12


@pytest.mark.skipif(not (STD.exists() and PoseNoiseParams is not None), reason="cluster 24-view scene")
def test_real_24_view_scene_harness_gt_equals_spec():
    G = C.spec_gt_poses(STD)
    assert G is not None and len(G) == 24
    assert np.abs(_old_gt(STD) - G).max() < 1e-9
