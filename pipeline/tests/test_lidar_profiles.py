"""LiDAR noise profiles: legacy must stay bit-identical, iphone_v1 must look like the real iPad statistics."""
import numpy as np
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from eval.lidar_validate import H, K_HR, W, lookat, render, sim_stats
from synth.lidar import LidarParams, simulate


def test_legacy_unchanged_golden():
    # golden values taken from the pre-profile lidar.py (HEAD 56096043): sum of depth, confidence histogram
    c2w = lookat(0.45 * np.array([np.cos(0.8), 0, np.sin(0.8)]))
    dep, seg = render(c2w)
    rng = np.random.default_rng(0)
    p = LidarParams.for_profile("legacy", rng)
    s = simulate(dep, np.full((H, W, 3), 128, np.uint8), K_HR, rng, p, c2w=c2w, seg=seg, translucent=[1])
    assert float(s["depth"].astype(np.float64).sum()) == pytest.approx(24625.366928070784, rel=1e-9)
    assert np.bincount(s["conf"].ravel()).tolist() == [7635, 6409, 35108]
    assert "profile" not in p.record() and "lo_sigma_m" not in p.record()      # gt.json layout of old sets


def test_unknown_profile():
    with pytest.raises(ValueError):
        LidarParams.for_profile("nope", np.random.default_rng(0))


def test_iphone_v1_matches_real_ranges():
    st = sim_stats(LidarParams.iphone_v1(), 0, n_az=6)
    assert 1.2 < st["sigma_mad_mm"] < 3.5                      # real 1.5-3.2 (median 1.8)
    assert st["sigma_hp_mm"] < 0.6                             # real 0.24: noise is smooth, not per-pixel white
    assert 0.9 < st["autocorr_h"][1] and st["autocorr_h"][8] > 0.5
    assert st["conf_hist"][2] > 0.9                            # real 0.95
    assert st["bridged_frac_raw"] > 0.6                        # real 0.83: edges are ramps
    assert st["edge_conf2_share"][-1] > 0.8                    # confidence does not flag the bleed (real 1.0)
    assert 0.1 < st["bleed_px"] < 0.8                          # real 0.25-0.4 px of object smeared outward


def _sim(profile, seed=0):
    c2w = lookat(0.45 * np.array([np.cos(0.8), 0, np.sin(0.8)]))
    dep, seg = render(c2w)
    rng = np.random.default_rng(seed)
    p = LidarParams.for_profile(profile, rng)
    return p, simulate(dep, np.full((H, W, 3), 128, np.uint8), K_HR, rng, p, c2w=c2w, seg=seg, translucent=[1])


def test_iphone_v1_unchanged_golden():
    # iphone_v1 must stay bit-identical after iphone_v2 was added (values from the v1 code before v2)
    p, s = _sim("iphone_v1")
    assert float(s["depth"].astype(np.float64).sum()) == pytest.approx(24621.0640039742, rel=1e-9)
    assert np.bincount(s["conf"].ravel()).tolist() == [247, 1020, 47885]
    assert p.profile == "iphone_v1" and "profile" in p.record()


def test_pose_noise_profiles_share_draws_and_v1_legacy_identical():
    from synth.lidar import V2_ROT_STEP_DEG, PoseNoiseParams
    a, b, c = (PoseNoiseParams.sample(np.random.default_rng(3), pr) for pr in ("legacy", "iphone_v1", "iphone_v2"))
    assert a == b                                                         # legacy / v1 pose noise unchanged
    assert (a.trans_step_m, a.momentum) == (c.trans_step_m, c.momentum)   # v2 differs only in the rotation step ...
    assert V2_ROT_STEP_DEG[0] <= c.rot_step_deg <= V2_ROT_STEP_DEG[1] and c.rot_step_deg > a.rot_step_deg    # ... which is larger


def test_iphone_v2_golden_and_wiring():
    p, s = _sim("iphone_v2")
    assert p.profile == "iphone_v2" and p.record()["profile"] == "iphone_v2"
    assert (p.min_range_m, p.p_drop_dark, p.p_drop_spec, p.edge_sigma_px) == (0.12, 0.1, 0.1, 1.2)
    assert float(s["depth"].astype(np.float64).sum()) == pytest.approx(24621.475121825933, rel=1e-9)
    assert np.bincount(s["conf"].ravel()).tolist() == [247, 1020, 47885]
    # same random stream as v1 (only constants differ): per-scan sensor draws identical
    q = LidarParams.iphone_v1(np.random.default_rng(0))
    assert (p.lo_sigma_m, p.lo_mix, p.drop_mult, p.field_seed) == (q.lo_sigma_m, q.lo_mix, q.drop_mult, q.field_seed)


def test_iphone_v2_edge_bleed_closer_to_real_and_noise_level_kept():
    v1 = sim_stats(LidarParams.iphone_v1(), 0, n_az=6)
    v2 = sim_stats(LidarParams.iphone_v2(), 0, n_az=6)
    assert v2["bleed_px"] < v1["bleed_px"] and 0.2 < v2["bleed_px"] < 0.45      # real 0.25-0.40 (clean plate scene)
    assert abs(v2["sigma_mad_mm"] - v1["sigma_mad_mm"]) < 0.3


def test_iphone_v2_min_range_dropout():
    # a surface at 15 cm is confidence 0 under v1 (min range 18 cm) but not under v2 (12 cm)
    depth = np.full((H, W), 0.15, np.float32)
    rng = lambda: np.random.default_rng(0)       # noqa: E731
    rgb = np.full((H, W, 3), 128, np.uint8)
    c1 = simulate(depth, rgb, K_HR, rng(), LidarParams.iphone_v1(), c2w=lookat(np.array([0, 0.3, 0.3])))["conf"]
    c2 = simulate(depth, rgb, K_HR, rng(), LidarParams.iphone_v2(), c2w=lookat(np.array([0, 0.3, 0.3])))["conf"]
    assert (c1 == 0).mean() > 0.95 and (c2 == 0).mean() < 0.1
