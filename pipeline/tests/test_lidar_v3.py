"""lidar_v3 (synth/lidar_v3.py): sparse dToF anchors + RGB-guided densifier. Analytic scenes only (no Blender, no open3d)."""
import hashlib
import importlib.util
import subprocess
import sys
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import numpy as np
import pytest

from synth import lidar
from synth import lidar_v3 as L3
from synth.lidar_v3 import LidarV3Params, simulate_v3

W, H = 512, 384                    # render resolution (factor 2 to the 256x192 sensor grid)
K_HR = np.array([[428.0, 0, W / 2], [0, 428.0, H / 2], [0, 0, 1.0]])
CLEAN = dict(anchor_sigma_a_m=0.0, anchor_sigma_b=0.0, bias_amp_m=0.0, translucent_bias_m=0.0, dense_sigma_m=0.0, p_drop_max=0.0, p_drop_spec=0.0)


def P(**kw):
    return replace(LidarV3Params(), **{**CLEAN, **kw})


def flat(z=0.3):
    return np.full((H, W), z, np.float32)


def grey(v=128):
    return np.full((H, W, 3), v, np.uint8)


def run(dep, rgb, p, seed=0, **kw):
    return simulate_v3(dep, rgb, K_HR, np.random.default_rng(seed), p, **kw)


# ---- determinism, contract, hook --------------------------------------------------------------------------------------
def test_deterministic_and_contract():
    rng = np.random.default_rng(1)
    dep = flat(0.35) + (np.arange(W)[None, :] * 1e-4).astype(np.float32)
    rgb = rng.integers(0, 255, (H, W, 3), dtype=np.uint8)
    p = LidarV3Params.for_scan(np.random.default_rng(7))
    a, b = run(dep, rgb, p, 5, c2w=np.eye(4)), run(dep, rgb, p, 5, c2w=np.eye(4))
    for k in ("depth", "smooth_depth", "conf", "clean", "anchors"):
        assert np.array_equal(a[k], b[k]), k
    c = run(dep, rgb, p, 6, c2w=np.eye(4))
    assert not np.array_equal(a["depth"], c["depth"])
    assert a["depth"].shape == a["smooth_depth"].shape == a["conf"].shape == a["clean"].shape == (192, 256)
    assert a["depth"].dtype == np.float32 and a["conf"].dtype == np.uint8 and set(np.unique(a["conf"])) <= {0, 1, 2}
    assert 400 <= len(a["anchors"]) <= 576
    # the same through the lidar.py hook (profile selection) and for float-linear RGB
    rng1, rng2 = np.random.default_rng(3), np.random.default_rng(3)
    pp = lidar.LidarParams.for_profile("lidar_v3", rng1)
    assert isinstance(pp, LidarV3Params) and pp == LidarV3Params.for_scan(rng2)
    h = lidar.simulate(dep, rgb, K_HR, rng1, pp, c2w=np.eye(4))
    d = simulate_v3(dep, rgb, K_HR, rng2, pp, c2w=np.eye(4))
    assert np.array_equal(h["depth"], d["depth"]) and np.array_equal(h["conf"], d["conf"])
    run(dep, (rgb / 255.0).astype(np.float32) ** 2.2, p, 1)


def test_anchor_pattern_changes_between_frames():
    p = LidarV3Params()
    x0, y0 = L3.anchor_positions(np.random.default_rng(0), p)
    x1, y1 = L3.anchor_positions(np.random.default_rng(1), p)
    assert x0.size == 576 and (np.abs(x0 - x1).mean() > 1.0)
    assert x0.min() >= 0 and x0.max() < 256 and y0.min() >= 0 and y0.max() < 192


def test_anchor_noise_and_bias_follow_params():
    dep, rgb = flat(0.4), grey()
    a = run(dep, rgb, P(anchor_sigma_a_m=0.002), 0)["anchors"][:, 2]
    assert np.std(a) == pytest.approx(0.002, rel=0.25)
    b = run(dep, rgb, P(anchor_sigma_a_m=0.0, anchor_sigma_b=0.0), 0)["anchors"][:, 2]
    assert np.std(b) < 1e-6 and abs(b.mean() - 0.4) < 1e-4
    far = run(flat(0.8), rgb, P(anchor_sigma_a_m=0.0, anchor_sigma_b=0.01), 0)["anchors"][:, 2]       # sigma = b z^2
    assert np.std(far) == pytest.approx(0.0064, rel=0.25)


def test_dropout_dark_and_grazing_use_albedo():
    dep = flat(0.4)
    bright = len(run(dep, grey(200), P(p_drop_max=0.9), 0)["anchors"])
    dark = len(run(dep, grey(3), P(p_drop_max=0.9), 0)["anchors"])
    assert dark < 0.5 * bright
    out_of_range = len(run(flat(0.05), grey(), P(), 0)["anchors"])
    assert out_of_range == 0


# ---- thin structures, edges --------------------------------------------------------------------------------------------
def _thin_line_survival(n, width_px, seeds=range(14)):
    dep = flat(0.4)
    rgb = grey(200)
    c0 = 128 * 2 - width_px                  # line of `width_px` depth pixels, columns 126..128 (render cols doubled)
    dep[:, c0:c0 + 2 * width_px] = 0.34
    rgb[:, c0:c0 + 2 * width_px] = 30
    p = P(grid_nx=n, grid_ny=n)
    s = []
    for sd in seeds:
        o = run(dep, rgb, p, sd)
        line = o["depth"][20:-20, 128 - width_px // 2:128 + (width_px + 1) // 2 - 0]
        s.append((0.4 - line.mean()) / 0.06)
    return float(np.mean(s))


def test_thin_line_loss_scales_with_dot_spacing():
    surv = [_thin_line_survival(n, 6, seeds=range(24)) for n in (48, 24, 12, 6)]       # dot pitch 5.3 / 10.7 / 21 / 43 px for a 6 px line
    assert surv[0] > 1.1 * surv[1] > 1.1 * 1.3 * surv[3] and surv[1] >= surv[2] * 0.95 and surv[2] > surv[3] and surv[0] > 1.4 * surv[2], surv
    assert surv[0] > 0.45 and surv[3] < 0.5 * surv[0]
    # a wider line survives better at the same spacing
    assert _thin_line_survival(12, 8, seeds=range(12)) > _thin_line_survival(12, 2, seeds=range(12))


def _edge_location(k, seeds=range(12), **kw):
    """Sub-pixel column (depth px) where the output crosses the mid depth; true depth step at column 128, RGB step at 128 + k."""
    dep = flat(0.3)
    dep[:, W // 2:] = 0.4
    rgb = grey(60)
    rgb[:, W // 2 + 2 * k:] = 200
    locs = []
    for sd in seeds:
        d = run(dep, rgb, P(**kw), sd)["depth"][30:-30]
        row = np.median(d, 0)
        j = int(np.argmax(row > 0.35))
        locs.append(j - 1 + (0.35 - row[j - 1]) / (row[j] - row[j - 1]) + 0.5)
    return float(np.mean(locs))


def test_depth_edge_snaps_toward_rgb_edge():
    base = _edge_location(0)
    assert base == pytest.approx(128.0, abs=0.7)
    shifts = [_edge_location(k) - base for k in (2, 4)]
    assert 0.3 * 2 < shifts[0] < shifts[1]
    assert shifts[1] > 0.3 * 4                                    # partial: dots inside the strip between the two edges pull the other way
    assert _edge_location(-3) - base < -0.6                       # and the other direction
    # weaker RGB guidance (huge range sigma, edges no longer stop the interpolation): the shift mostly disappears
    assert _edge_location(4, guide_sigma=50.0) - base < 0.5 * shifts[1]


# ---- noise ------------------------------------------------------------------------------------------------------------
def _flat_rms(p, z=0.3, seeds=range(8)):
    r = np.concatenate([(lambda o: (o["depth"] - o["clean"])[8:-8, 8:-8].ravel())(run(flat(z), grey(), p, sd, c2w=np.eye(4))) for sd in seeds])
    return float(np.sqrt(np.mean(r ** 2)))


def test_flat_patch_noise_matches_configurable_target():
    base = replace(LidarV3Params(), bias_amp_m=0.0, translucent_bias_m=0.0)
    assert _flat_rms(base) == pytest.approx(0.00044, rel=0.15)                 # the shipped default
    for target in (0.0003, 0.0010):
        q = L3.calibrate_dense_sigma(target, replace(base, anchor_sigma_a_m=0.0001, anchor_sigma_b=0.0))
        assert _flat_rms(q, seeds=range(20, 28)) == pytest.approx(target, rel=0.15)
    assert _flat_rms(P(dense_sigma_m=0.0007)) == pytest.approx(0.0007, rel=0.1)             # dense noise only
    # range law: dense noise ~ (z / z0)^exp
    r = _flat_rms(P(dense_sigma_m=0.0007), z=0.6) / _flat_rms(P(dense_sigma_m=0.0007), z=0.3)
    assert r == pytest.approx(2 ** 1.5, rel=0.15)


def test_dense_noise_grows_with_incidence():
    z = 0.4 + (np.arange(W)[None, :] - W / 2) * 0.0011 * np.ones((H, 1))          # tilted plane, large incidence
    z = np.clip(z, 0.25, 0.9).astype(np.float32)
    p = P(dense_sigma_m=0.0007)
    a = run(flat(0.4), grey(), p, 0)
    b = run(z, grey(), p, 0)
    ra = (a["depth"] - a["clean"])[10:-10, 10:-10].std()
    rb = (b["depth"] - b["clean"])[10:-10, 10:-10].std()
    assert rb > 1.4 * ra


# ---- texture leak -----------------------------------------------------------------------------------------------------
def test_texture_leak_proportional_to_strength():
    rng = np.random.default_rng(0)
    g = ndimage_smooth(rng.random((H // 8, W // 8)))
    rgb = np.repeat((60 + 120 * g)[..., None], 3, -1).astype(np.uint8)
    out = {s: run(flat(0.35), rgb, P(leak_strength_m=s), 3)["depth"] for s in (0.0, 0.001, 0.002, 0.004)}
    d1, d2, d4 = (out[s] - out[0.0] for s in (0.001, 0.002, 0.004))
    assert np.abs(d1).max() > 1e-4
    assert np.allclose(d2, 2 * d1, atol=2e-6) and np.allclose(d4, 4 * d1, atol=4e-6)
    # it follows the RGB texture: the leaked depth correlates with luminance high-pass
    from scipy import ndimage
    lum = rgb[..., 0].astype(float).reshape(192, 2, 256, 2).mean((1, 3))
    hp = lum - ndimage.gaussian_filter(lum, 3.0)
    assert np.corrcoef(d4.ravel(), hp.ravel())[0, 1] > 0.6


def ndimage_smooth(a):
    from scipy import ndimage
    z = ndimage.zoom(a, 8, order=1)
    return (z - z.min()) / (z.max() - z.min())


# ---- confidence -------------------------------------------------------------------------------------------------------
def test_confidence_monotone_in_anchor_support():
    dep, rgb = flat(0.35), grey()
    means, scores = [], []
    for n in (24, 12, 6):
        o = run(dep, rgb, P(grid_nx=n, grid_ny=n, conf_mode="fixed", conf_thr=(1.5, 2.2)), 0, want_score=True)
        means.append(o["conf"].mean())
        scores.append(o["score"].mean())
    assert scores[0] < scores[1] < scores[2] and means[0] > means[1] > means[2], (scores, means)
    # inside one frame: farther from every anchor = lower confidence (binned means never increase)
    from scipy.spatial import cKDTree
    o = run(dep, rgb, P(grid_nx=8, grid_ny=8, conf_mode="fixed", conf_thr=(1.0, 1.6)), 0, want_score=True)
    yy, xx = np.mgrid[0:192, 0:256]
    dist = cKDTree(o["anchors"][:, :2]).query(np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1))[0]
    bins = np.digitize(dist, np.quantile(dist, [0.25, 0.5, 0.75]))
    m = [o["conf"].ravel()[bins == b].mean() for b in range(4)]
    assert all(m[i] >= m[i + 1] - 1e-9 for i in range(3)) and m[0] > m[3], m
    s = [o["score"].ravel()[bins == b].mean() for b in range(4)]
    assert s[0] < s[1] < s[2] < s[3]
    # anchors lost to dropout (dark patch) lower the confidence there
    rgb2 = grey(200)
    rgb2[100:300, 150:350] = 2
    o = run(dep, rgb2, P(p_drop_max=1.0, signal_thr=0.05, signal_width=0.2, grid_nx=12, grid_ny=12, conf_mode="fixed", conf_thr=(1.5, 2.2)), 0)
    assert o["conf"][60:140, 90:170].mean() < o["conf"][:40].mean()


def test_conf_quantile_mode_hits_targets():
    p = P(conf_mode="quantile", target_conf1_frac=0.03, target_conf0_frac=0.01)
    rng = np.random.default_rng(0)
    rgb = grey(128)
    dep = flat(0.35) + (rng.random((H // 16, W // 16)).repeat(16, 0).repeat(16, 1) * 0.004).astype(np.float32)
    c = run(dep, rgb, p, 0)["conf"]
    assert (c == 0).mean() == pytest.approx(0.01, abs=0.004) and (c == 1).mean() == pytest.approx(0.03, abs=0.006)


# ---- parameters ---------------------------------------------------------------------------------------------------------
def test_provenance_overrides_json_and_frozen(tmp_path, monkeypatch):
    from dataclasses import fields
    prov = LidarV3Params.provenance()
    assert set(prov) == {f.name for f in fields(LidarV3Params)}
    assert all(v == "ASSUMPTION" or v.startswith("FIT-FROM-") or v == "n/a" for v in prov.values()), prov
    assert sum(v == "ASSUMPTION" for v in prov.values()) > 5 and sum(v.startswith("FIT-FROM-") for v in prov.values()) > 5
    p = LidarV3Params()
    with pytest.raises(FrozenInstanceError):
        p.grid_nx = 5
    f = tmp_path / "ov.json"
    f.write_text('{"lidar_v3": {"grid_nx": 12, "conf_thr": [3.0, 4.0], "leak_strength_m": 0.0}}')
    q = LidarV3Params.from_json(f)
    assert q.grid_nx == 12 and q.conf_thr == (3.0, 4.0) and q.leak_strength_m == 0.0 and q.grid_ny == 24
    with pytest.raises(KeyError):
        p.with_overrides({"nope": 1})
    monkeypatch.setenv("LIDAR_V3_PARAMS", str(f))
    r = lidar.LidarParams.for_profile("lidar_v3", np.random.default_rng(0))
    assert r.grid_nx == 12
    assert LidarV3Params(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in q.record().items()}) == q


# ---- iphone_v2 stays bit-identical -------------------------------------------------------------------------------------------
def _ref_lidar_module():
    """lidar.py before the TrueDepth / lidar_v3 work (git), as a standalone module; None if git history is unavailable."""
    try:
        src = subprocess.run(["git", "show", "0c88be30^:pipeline/synth/lidar.py"], cwd=Path(__file__).parent, capture_output=True, text=True, check=True, timeout=20).stdout
    except Exception:       # noqa: BLE001
        return None
    pkg = sys.modules["synth"]
    spec = importlib.util.spec_from_loader("synth._lidar_ref_v3", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "synth"
    mod.__path__ = pkg.__path__
    sys.modules["synth._lidar_ref_v3"] = mod
    exec(compile(src, "lidar_ref.py", "exec"), mod.__dict__)
    return mod


def _scene():
    v, u = np.mgrid[0:H, 0:W] + 0.5
    dep = (0.40 + 0.0004 * (u - W / 2) + 0.06 * ((u - W / 2) ** 2 + (v - H / 2) ** 2 < 70 ** 2) * -1.0).astype(np.float32)
    seg = ((u - W / 2) ** 2 + (v - H / 2) ** 2 < 70 ** 2).astype(np.uint8)
    g = np.random.default_rng(3).random((H // 8, W // 8)).astype(np.float32)
    lum = np.kron(g, np.ones((8, 8), np.float32))
    lum = np.where(lum < 0.15, 0.01, np.where(lum > 0.85, 0.99, lum))
    return dep, seg, (np.repeat(lum[..., None], 3, -1) * 255).astype(np.uint8)


@pytest.mark.parametrize("profile", ["iphone_v2", "iphone_v1", "legacy"])
def test_existing_profiles_bit_identical(profile):
    ref = _ref_lidar_module()
    if ref is None:
        pytest.skip("git history for the pre-change lidar.py unavailable")
    dep, seg, rgb = _scene()
    c2w = np.eye(4)
    c2w[:3, 3] = (0.0, 0.0, 0.4)
    outs, hs = [], []
    for mod in (ref, lidar):
        rng = np.random.default_rng(5)
        p = mod.LidarParams.for_profile(profile, rng)
        o = mod.simulate(dep, rgb, K_HR, rng, p, c2w=c2w, seg=seg, translucent=[1])
        outs.append(o)
        hs.append(rng.random())                            # stream state afterwards
    for k in ("depth", "smooth_depth", "conf", "clean"):
        assert np.array_equal(outs[0][k], outs[1][k]), k
    assert hs[0] == hs[1] and set(outs[0]) == set(outs[1])
    if profile == "iphone_v2":
        assert (outs[1]["conf"] == 0).any()
        assert hashlib.sha256(outs[1]["depth"].tobytes()).hexdigest() == hashlib.sha256(outs[0]["depth"].tobytes()).hexdigest()


# ---- standalone re-finalizer --------------------------------------------------------------------------------------------------
def _fixture(root: Path, sid="s999001", n=3):
    from PIL import Image
    scan, raw, spec = root / "scans" / sid, root / "raw" / sid, root / "specs" / sid
    for d in (scan / "rgb", scan / "gt" / "masks", scan / "depth", raw, spec):
        d.mkdir(parents=True)
    dep, seg, rgb = _scene()
    c2w = np.eye(4)
    c2w[:3, 3] = (0.0, 0.0, 0.4)
    rows = []
    for i in range(n):
        np.savez(raw / f"frame_{i:06d}.npz", depth=dep, seg=seg, rgb=rgb)
        Image.fromarray(rgb).save(scan / "rgb" / f"{i:06d}.jpg")
        rows.append({"index": i, "transform": np.eye(4).tolist(), "depthWidth": 256, "depthHeight": 192})
    (scan / "frames.jsonl").write_text("".join(__import__("json").dumps(r) + "\n" for r in rows))
    (scan / "meta.json").write_text('{"savedFrames": %d}' % n)
    (scan / "gt" / "points.npz").write_bytes(b"x")
    (scan / "gt.json").write_text(__import__("json").dumps({"scene_id": sid, "lidar_params": {"profile": "iphone_v2"}, "provenance": {}}))
    (spec / "spec.json").write_text(__import__("json").dumps({"camera": {"c2w": [c2w.tolist()] * n, "K": K_HR.tolist()}, "items": [{"id": 1, "name": "rice"}]}))
    (raw / "render_meta.json").write_text("{}")
    return scan, raw


def test_refinalize_scan(tmp_path):
    import json
    from eval.lidarsim_refinalize import build
    scan, raw = _fixture(tmp_path)
    out = tmp_path / "out"
    gt = build(scan, raw, out, seed=2, sets=["leak_strength_m=0.001"])
    d0 = np.fromfile(out / "depth" / "000000.f32", "<f4")
    assert d0.size == 256 * 192 and (d0 > 0).all()
    assert np.fromfile(out / "conf" / "000002.u8", np.uint8).size == 256 * 192
    assert (out / "rgb" / "000001.jpg").is_symlink() and (out / "gt" / "points.npz").is_symlink() and not (out / "gt" / "depth_clean").is_symlink()
    g = json.loads((out / "gt.json").read_text())
    assert g["lidar_params"]["profile"] == "lidar_v3" and g["lidar_params"]["leak_strength_m"] == 0.001 and g["depth_sensor"]["kind"] == "lidar_v3"
    assert json.loads((out / "meta.json").read_text())["depthSource"] == "lidar_v3"
    out2 = tmp_path / "out2"
    build(scan, raw, out2, seed=2, sets=["leak_strength_m=0.001"])
    assert all((out / "depth" / f"{i:06d}.f32").read_bytes() == (out2 / "depth" / f"{i:06d}.f32").read_bytes() for i in range(3))
    build(scan, raw, tmp_path / "out3", seed=3)
    assert (tmp_path / "out3" / "depth" / "000000.f32").read_bytes() != (out / "depth" / "000000.f32").read_bytes()
    with pytest.raises(KeyError):
        build(scan, raw, tmp_path / "bad", sets=["nope=1"])


def test_presets_load_and_change_only_listed_fields():
    import json
    from dataclasses import fields
    from synth.lidar_v3 import LidarV3Params
    base = LidarV3Params()
    for name in ("arkit_room", "plate"):
        p = LidarV3Params.preset(name)
        ov = json.load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("synth.lidar_v3", fromlist=["x"]).__file__), "lidar_v3_presets.json")))[name]
        for f in fields(LidarV3Params):
            if f.name in ov:
                assert getattr(p, f.name) == (tuple(ov[f.name]) if isinstance(ov[f.name], list) else ov[f.name])
            else:
                assert getattr(p, f.name) == getattr(base, f.name)


def test_new_params_default_to_old_behaviour():
    from synth.lidar_v3 import LidarV3Params
    p = LidarV3Params()
    assert p.signal_z_exp == 2.0 and p.bias_amp_per_m == 0.0


def test_score_helpers_and_maps_regions():
    import numpy as np
    from eval import lidarsim_score as S, lidarsim_maps as M
    assert S.dev_test(903000) == "dev" and S.dev_test(903001) == "dev" and S.dev_test(903002) == "test" and S.dev_test(903003) == "test"
    rows = [{"scene": "tdsim:s1", "gid": 1, "vol": 5.0, "container": "plate"}, {"scene": "tdsim:s1", "gid": 2, "vol": 50.0, "container": "bowl"}]
    sp = S.splits(rows, {("tdsim:s1", 1): 8.0, ("tdsim:s1", 2): 30.0}, (10.0, 20.0))
    assert len(sp["small (GT vol tertile 1)"]) == 1 and len(sp["large (tertile 3)"]) == 1
    assert [r["gid"] for r in sp[f"thin (< {S.THIN_MM:g} mm tall)"]] == [1] and [r["gid"] for r in sp[f"thick (>= {S.THIN_MM:g} mm)"]] == [2]
    clean = np.full((192, 256), 0.4, np.float32)
    clean[80:110, 100:140] = 0.38                         # 20 mm bump -> edge band around it, interior flat-ish, small-object proxy
    reg = M.regions(clean)
    assert reg["edge_band"].any() and reg["flat"].sum() > 0.8 * clean.size


def test_inverse_depth_bilinear_densifier_reproduces_oblique_planes():
    """v3b densifier options: bilinear sub-pixel data rows + inverse-depth interpolation make a tilted plane exact (the plain disc / depth interpolation leaves a ~0.4 mm bump pattern)."""
    import numpy as np
    from dataclasses import replace
    from synth.lidar_v3 import LidarV3Params, simulate_v3
    H, W = 480, 640
    K = np.array([[714.0, 0, W / 2], [0, 714.0, H / 2], [0, 0, 1.0]])
    v = (np.arange(H)[:, None] - H / 2) / K[1, 1]
    u = (np.arange(W)[None, :] - W / 2) / K[0, 0]
    n = np.array([0, np.sin(np.radians(45)), np.cos(np.radians(45))])
    z = (0.4 * n[2] / (n[0] * u + n[1] * v + n[2])).astype(np.float32)
    rgb = np.full((H, W, 3), 128, np.uint8)
    base = replace(LidarV3Params(), anchor_sigma_a_m=0.0, anchor_sigma_b=0.0, dense_sigma_m=0.0, bias_amp_m=0.0, blend_prob=0.0, edge_blur_px=0.0, anchor_weight=200.0)
    err = {}
    for name, kw in (("plain", {}), ("v3b", dict(densify_inverse=True, data_bilinear=True))):
        o = simulate_v3(z, rgb, K, np.random.default_rng(0), replace(base, **kw), c2w=np.eye(4))
        e = (o["depth"] - o["clean"])[30:-30, 30:-30]
        err[name] = float(np.median(np.abs(e)))
    assert err["plain"] > 3e-4 and err["v3b"] < 0.5 * err["plain"] and err["v3b"] < 2e-4, err      # residual v3b offset = 1/z^2 return-strength weighting of the footprint
    p = LidarV3Params()
    assert p.densify_inverse is False and p.data_bilinear is False        # defaults unchanged


def test_v3b_presets_frozen_levels():
    from synth.lidar_v3 import LidarV3Params
    lv = {n: LidarV3Params.preset(n) for n in ("v3b_low", "v3b_nom", "v3b_high")}
    assert [lv[n].bias_amp_m for n in lv] == [0.0005, 0.0015, 0.0048]
    for n, p in lv.items():
        assert p.profile == "lidar_v3b" and p.densify_inverse and p.data_bilinear and p.bias_mix == (0.0, 1.0)
    a = lv["v3b_low"].record()
    b = lv["v3b_high"].record()
    assert {k for k in a if a[k] != b[k]} == {"bias_amp_m"}
