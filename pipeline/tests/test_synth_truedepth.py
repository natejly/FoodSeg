"""TrueDepth (structured-light) sensor model, synth/truedepth.py, and the guarantee that the LiDAR model is untouched."""
import hashlib
from dataclasses import replace

import numpy as np
import pytest

from synth import lidar
from synth.truedepth import TruedepthParams, projector_shadow, simulate_truedepth, spatial_filter

H, W = 480, 640
K = np.array([[500.0, 0, 320], [0, 500.0, 240], [0, 0, 1]])
RGB = np.full((H, W, 3), 128, np.uint8)


def clean_params(**kw):
    """Every non-noise effect off, output grid = input grid."""
    base = dict(width=W, height=H, bias_m=0.0, sat_gain=0.0, translucent_bias_m=0.0, shadows=False, edge_blend=False,
                p_drop_dark=0.0, p_drop_spec=0.0, p_drop_grazing=0.0, p_speckle=0.0, white_blur_px=0.0)
    return TruedepthParams(**{**base, **kw})


def plane(z):
    return np.full((H, W), z, np.float32)


def test_noise_law_exponent():
    for p_exp in (1.0, 2.0):
        p = clean_params(sigma0_m=0.001, sigma_exp=p_exp)
        sd = {}
        for z in (0.30, 0.60):
            s = simulate_truedepth(plane(z), RGB, K, np.random.default_rng(1), p)
            sd[z] = float((s["depth"] - z).std())
        assert sd[0.30] == pytest.approx(0.001, rel=0.05)
        assert sd[0.60] / sd[0.30] == pytest.approx(2 ** p_exp, rel=0.05)


def test_range_limits_make_holes():
    d = plane(0.5)
    d[:, :100] = 0.10          # closer than the 140 mm minimum
    d[:, 500:] = 1.20          # beyond 1 m
    s = simulate_truedepth(d, RGB, K, np.random.default_rng(0), clean_params())
    assert (s["depth"][:, :90] == 0).all() and (s["depth"][:, 510:] == 0).all()
    assert (s["depth"][:, 150:450] > 0).all()
    assert s["depth"][s["depth"] > 0].min() >= 0.14 and s["depth"].max() <= 1.0


def test_projector_shadow_geometry():
    b, zf, zb = 0.025, 0.30, 0.50
    d = plane(zb)
    d[:, 300:400] = zf
    sh = projector_shadow(d, K, b)
    expect = 500 * b * (1 / zf - 1 / zb)                      # 16.7 px
    row = sh[100]
    assert not row[300:400].any()                              # the near object itself is lit
    assert row[:300].sum() == pytest.approx(expect, abs=2)    # shadow on the -x side
    assert row[:int(300 - expect) - 3].sum() == 0 and not row[400:].any()
    assert not projector_shadow(d, K, 0.0).any()


def test_shadow_scales_with_baseline_and_flat_surface_is_lit():
    assert not projector_shadow(plane(0.4), K, 0.025).any()
    d = plane(0.5)
    d[:, 300:400] = 0.3
    n1, n2 = projector_shadow(d, K, 0.0125)[0].sum(), projector_shadow(d, K, 0.025)[0].sum()
    assert n2 == pytest.approx(2 * n1, abs=2)


def test_shadows_are_holes_in_depth():
    d = plane(0.5)
    d[:, 300:400] = 0.3
    s = simulate_truedepth(d, RGB, K, np.random.default_rng(0), clean_params(shadows=True))
    assert (s["depth"][:, 285:299] == 0).all() and (s["depth"][:, :280] > 0).all()
    assert (s["depth"][:, 300:400] > 0).all()
    s0 = simulate_truedepth(d, RGB, K, np.random.default_rng(0), clean_params(shadows=False))
    assert (s0["depth"] > 0).all()


def test_dark_pixels_drop_out_and_are_not_smeared():
    rgb = RGB.copy()
    rgb[:, :200] = 0
    s = simulate_truedepth(plane(0.4), rgb, K, np.random.default_rng(0), clean_params(p_drop_dark=1.0))
    assert (s["depth"][:, :190] == 0).all() and (s["depth"][:, 210:] > 0).all()


def test_edge_blend_makes_intermediate_values():
    d = plane(0.5)
    d[:, 300:] = 0.3
    on = simulate_truedepth(d, RGB, K, np.random.default_rng(0), clean_params(sigma0_m=0.0, edge_blend=True, edge_sigma_px=1.5))["depth"][100]
    off = simulate_truedepth(d, RGB, K, np.random.default_rng(0), clean_params(sigma0_m=0.0, edge_blend=False))["depth"][100]
    mid = lambda r: ((r > 0.31) & (r < 0.49)).sum()      # noqa: E731
    assert mid(off) == 0 and mid(on) >= 2


def test_deterministic_per_seed_and_world_bias_persistent():
    d = plane(0.35)
    c2w = np.eye(4)
    p = TruedepthParams.for_profile(rng=np.random.default_rng(3), width=W, height=H)
    a = simulate_truedepth(d, RGB, K, np.random.default_rng(7), p, c2w=c2w)
    b = simulate_truedepth(d, RGB, K, np.random.default_rng(7), p, c2w=c2w)
    c = simulate_truedepth(d, RGB, K, np.random.default_rng(8), p, c2w=c2w)
    for k in ("depth", "smooth_depth", "clean"):
        assert np.array_equal(a[k], b[k])
    assert not np.array_equal(a["depth"], c["depth"])


def test_area_downsample_default_grid_is_640x480():
    p = TruedepthParams()
    assert (p.width, p.height) == (640, 480)
    big = np.full((1440, 1920), 0.4, np.float32)
    s = simulate_truedepth(big, np.full((1440, 1920, 3), 128, np.uint8), K * np.array([[3], [3], [1]]), np.random.default_rng(0), p)
    assert s["depth"].shape == (480, 640) and s["clean"].shape == (480, 640)
    assert np.allclose(s["clean"], 0.4, atol=1e-6)
    assert s["K"][0, 0] == pytest.approx(500.0)


def test_spatial_filter_reduces_noise_and_keeps_edges():
    rng = np.random.default_rng(0)
    d = np.full((60, 80), 0.4, np.float32)
    d[:, 40:] = 0.6
    noisy = d + rng.normal(0, 0.001, d.shape).astype(np.float32)
    f = spatial_filter(noisy, 1.5, 0.004)
    assert (f - d)[:, :35].std() < 0.5 * (noisy - d)[:, :35].std()
    assert abs(f[30, 38] - 0.4) < 0.003 and abs(f[30, 41] - 0.6) < 0.003     # no bleeding across the 20 cm step
    noisy[30, 20] = 0.0
    assert spatial_filter(noisy, 1.5, 0.004)[30, 20] == pytest.approx(0.4, abs=0.004)     # single hole is filled


# ---- the LiDAR model must be bit-identical -------------------------------------------------------
IPHONE_V2_GOLDEN = {      # sha256 of the arrays lidar.simulate wrote BEFORE the TrueDepth work (numpy 1.26.4 / scipy 1.14.1), seed 5
    "depth": "b22c81dad11e1be148fb0b755952bc249070bc708e63faabda0f28fe9e80304d",
    "smooth_depth": "da5bae6ad36a785a2dffe4da246fc12fa61a135658decca3ee28f210a4454b1c",
    "conf": "e48e0022a1c22fff12657ed4787566c70c1f1fffa5ff2d993898f33d21eae899",
    "clean": "ab7d620b2d349573fdda69aec26600f9f8a2a4ede657f38d436de0efcd8a934a"}


def test_iphone_v2_lidar_bit_identical():
    from eval.lidar_validate import H as LH, K_HR, W as LW, lookat, render
    c2w = lookat(0.45 * np.array([np.cos(0.8), 0, np.sin(0.8)]))
    dep, seg = render(c2w)
    rng = np.random.default_rng(5)
    p = lidar.LidarParams.for_profile("iphone_v2", rng)
    s = lidar.simulate(dep, np.full((LH, LW, 3), 128, np.uint8), K_HR, rng, p, c2w=c2w, seg=seg, translucent=[1])
    got = {k: hashlib.sha256(np.ascontiguousarray(s[k]).tobytes()).hexdigest() for k in IPHONE_V2_GOLDEN}
    assert got == IPHONE_V2_GOLDEN
    assert (lidar.D_W, lidar.D_H) == (256, 192)
    assert s["depth"].shape == (192, 256)


# ---- matched structure, sampling, textured LiDAR identity ------------------------------------------
def _resid(p, seed, depth=None, c2w=None):
    z = plane(0.35) if depth is None else depth
    s = simulate_truedepth(z, RGB, K, np.random.default_rng(seed), p, c2w=np.eye(4) if c2w is None else c2w)
    return s["depth"] - s["clean"]


def test_matched_structure_shares_and_incidence():
    base = dict(width=W, height=H, translucent_bias_m=0.0, shadows=False, edge_blend=False, p_drop_dark=0.0, p_drop_spec=0.0, p_drop_grazing=0.0, p_speckle=0.0,
                sat_gain=0.0, sigma0_m=0.0018, hp_sigma_m=0.0)
    pm = TruedepthParams.for_profile(rng=np.random.default_rng(1), structure="matched", **base)
    a, b = _resid(pm, 10), _resid(pm, 11)                 # same scan (field seed), different frame noise: fixed + persistent parts repeat
    share = pm.lo_mix[0] + pm.lo_mix[1]
    assert np.corrcoef(a.ravel(), b.ravel())[0, 1] == pytest.approx(share, abs=0.2)
    pi = TruedepthParams.for_profile(rng=np.random.default_rng(1), **base)
    assert np.corrcoef(_resid(pi, 10).ravel(), _resid(pi, 11).ravel())[0, 1] < 0.3     # independent mode: noise mostly fresh per frame
    # incidence growth: a plane tilted ~70 deg from the view direction is noisier than a fronto-parallel one
    tilted = (0.35 + 1.0 * (np.arange(W)[None, :] - 320) * 0.35 / 500.0 * 2.75 * np.ones((H, 1))).astype(np.float32)
    tilted = np.clip(tilted, 0.2, 0.9)
    r_t = _resid(pm, 12, depth=tilted)
    assert r_t.std() > 1.4 * a.std()


def test_matched_per_scan_draws_and_validation():
    a = TruedepthParams.for_profile(rng=np.random.default_rng(1), structure="matched")
    b = TruedepthParams.for_profile(rng=np.random.default_rng(2), structure="matched")
    assert a.lo_mix != b.lo_mix and a.scan_scale != b.scan_scale and abs(sum(a.lo_mix) - 1) < 1e-9
    with pytest.raises(ValueError):
        simulate_truedepth(plane(0.4), RGB, K, np.random.default_rng(0), clean_params(structure="nope"))


def test_median_sampling_does_not_mix_depths_at_edges():
    from synth.truedepth import sample_depth
    hr = np.full((1440, 1920), 0.5, np.float32)
    hr[:, 901:] = 0.3                     # edge falls inside an output footprint (3x3 blocks: 900-902)
    med = sample_depth(hr, 640, 480, "median")[10]
    area = sample_depth(hr, 640, 480, "area")[10]
    assert (np.isclose(med, 0.3, atol=1e-5) | np.isclose(med, 0.5, atol=1e-5)).all()
    assert ((area > 0.31) & (area < 0.49)).any()


def _ref_lidar_module():
    """lidar.py as it was before the TrueDepth work (git), loaded as a standalone module; None if git history is unavailable."""
    import importlib.util
    import subprocess
    import sys
    from pathlib import Path
    try:
        src = subprocess.run(["git", "show", "0c88be30^:pipeline/synth/lidar.py"], cwd=Path(__file__).parent, capture_output=True, text=True, check=True, timeout=20).stdout
    except Exception:       # noqa: BLE001
        return None
    pkg = sys.modules["synth"]
    spec = importlib.util.spec_from_loader("synth._lidar_ref", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "synth"
    mod.__path__ = pkg.__path__
    sys.modules["synth._lidar_ref"] = mod
    exec(compile(src, "lidar_ref.py", "exec"), mod.__dict__)
    return mod


def _textured_rgb(h, w):
    rng = np.random.default_rng(3)
    g = rng.random((h // 8, w // 8)).astype(np.float32)
    g = np.kron(g, np.ones((8, 8), np.float32))
    lum = np.where(g < 0.15, 0.01, np.where(g > 0.85, 0.99, g))        # dark and specular patches so every dropout branch runs
    return (np.repeat(lum[..., None], 3, -1) * 255).astype(np.uint8)


def test_iphone_v2_identical_textured_vs_pre_change_code():
    from eval.lidar_validate import H as LH, K_HR, W as LW, lookat, render
    ref = _ref_lidar_module()
    if ref is None:
        pytest.skip("git history for the pre-change lidar.py unavailable")
    c2w = lookat(0.45 * np.array([np.cos(0.8), 0, np.sin(0.8)]))
    dep, seg = render(c2w)
    rgb = _textured_rgb(LH, LW)
    outs = []
    for mod in (ref, lidar):
        rng = np.random.default_rng(5)
        p = mod.LidarParams.for_profile("iphone_v2", rng)
        outs.append(mod.simulate(dep, rgb, K_HR, rng, p, c2w=c2w, seg=seg, translucent=[1]))
    for k in ("depth", "smooth_depth", "conf", "clean"):
        assert np.array_equal(outs[0][k], outs[1][k]), k
    assert (outs[1]["conf"] == 0).any()           # dropout branches really ran
