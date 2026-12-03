"""Synthetic checks of eval.lidarsim_labelfree: every statistic is verified against a case with a known answer."""
import json

import numpy as np
import pytest
from PIL import Image

from eval import lidarsim_labelfree as L

H, W = 192, 256


def plane_depth(z0=0.4, gu=0.1, gv=0.05):
    """A true plane seen from the camera: inverse depth is affine in the pixel (depth is ~z0 at the centre)."""
    v, u = np.mgrid[0:H, 0:W].astype(float)
    return 1.0 / (1.0 / z0 + gu * (u - W / 2) / W + gv * (v - H / 2) / H)


def test_flat_patch_recovers_white_noise_sigma():
    rng = np.random.default_rng(0)
    d = plane_depth() + rng.normal(0, 0.001, (H, W))
    rms, zc = L.flat_patches(d, np.ones((H, W), bool))
    assert len(rms) > 500
    assert np.median(rms) == pytest.approx(1.0 * np.sqrt(1 - 3 / 81), abs=0.08)      # plane fit eats 3 of 81 dof
    assert zc.mean() == pytest.approx(0.4, abs=0.02)
    rms0, _ = L.flat_patches(plane_depth(), np.ones((H, W), bool))
    assert np.median(rms0) < 1e-3                                                     # exact plane (affine in 1/z): ~0


def test_flat_patch_excludes_patches_off_the_band():
    tab = np.ones((H, W), bool)
    tab[:, 100:140] = False
    rms, _ = L.flat_patches(plane_depth(), tab, stride=1)
    _, zc_all = L.flat_patches(plane_depth(), np.ones((H, W), bool), stride=1)
    assert 0 < len(rms) < len(zc_all)


def test_edge_width_of_known_ramp():
    v, u = np.mgrid[0:H, 0:W].astype(float)
    d = 0.40 + 0.05 * np.clip((u - 100) / 3.0, 0, 1)                                  # 3 px linear ramp, 50 mm step
    w, r, c = L.edge_events(d)
    assert len(w) >= H * 0.9
    assert np.median(w) == pytest.approx(3.0, abs=0.05)
    assert set(np.unique(c)) <= {100, 101, 102}
    d_sharp = 0.40 + 0.05 * (u >= 100)
    w2, _, _ = L.edge_events(d_sharp)
    assert np.median(w2) == pytest.approx(1.0, abs=0.01)
    assert len(L.edge_events(plane_depth())[0]) == 0                                  # a slope is not a step
    # vertical edge, found through the transposed pass
    w3, r3, c3 = L.edge_events(0.40 + 0.05 * np.clip((v - 80) / 2.0, 0, 1))
    assert np.median(w3) == pytest.approx(2.0, abs=0.05) and set(np.unique(r3)) <= {80, 81}


def test_psd_white_noise_level_and_flat_slope():
    rng = np.random.default_rng(1)
    r = rng.normal(0, 1.0, (H, W))                                                    # mm
    p, n = L.tile_psd(r, np.ones((H, W), bool))
    assert n > 20
    p = p / n
    f = np.sqrt(L.PSD_EDGES[:-1] * L.PSD_EDGES[1:])
    assert np.allclose(p, 1.0, rtol=0.2)                                              # white: PSD = sigma^2 at every frequency
    assert abs(L._slope(f, p, 0.05, 0.5)) < 0.3
    # a smooth field has a steep spectrum
    from scipy import ndimage
    s = ndimage.gaussian_filter(r, 3)
    ps, ns = L.tile_psd(s * 5, np.ones((H, W), bool))
    assert L._slope(f, ps / ns, 0.05, 0.5) < -2


def test_tile_psd_requires_tiles_on_band():
    tab = np.zeros((H, W), bool)
    assert L.tile_psd(np.zeros((H, W)), tab)[1] == 0


def test_pair_residual_zero_for_consistent_geometry_and_sees_bias():
    K = np.array([[200.0, 0, W / 2 - 0.5], [0, 200.0, H / 2 - 0.5], [0, 0, 1]])
    Ti = np.eye(4)
    Tj = np.eye(4)
    Tj[:3, 3] = [0.03, 0.0, 0.02]                                                     # camera j 2 cm closer to the fronto-parallel plane
    di = np.full((H, W), 0.40)
    dj = np.full((H, W), 0.38)
    gi, gj = L.depth_gradient(di), L.depth_gradient(dj)
    res, _ = L.pair_residual(di, None, gi, K, Ti, dj, None, gj, K, Tj)
    ok = np.isfinite(res)
    assert ok.mean() > 0.5
    assert np.abs(res[ok]).max() < 1e-6
    res2, _ = L.pair_residual(di, None, gi, K, Ti, dj + 0.002, None, gj, K, Tj)
    assert np.nanmedian(res2) == pytest.approx(0.002, abs=1e-6)


def test_pair_residual_tilted_plane_with_rotation():
    # world plane z = 0.5; camera i at origin looking +z; camera j rotated 10 deg about y and moved. Depths are analytic.
    K = np.array([[200.0, 0, W / 2 - 0.5], [0, 200.0, H / 2 - 0.5], [0, 0, 1]])
    a = np.radians(10)
    Rj = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    Tj = np.eye(4)
    Tj[:3, :3] = Rj
    Tj[:3, 3] = [0.02, -0.01, -0.03]

    def depth_of(T):
        v, u = np.mgrid[0:H, 0:W].astype(float)
        ray = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u)], -1) @ T[:3, :3].T   # world dir (z-scale = cam z)
        t = (0.5 - T[2, 3]) / ray[..., 2]
        return t                                                                        # cam z = t because ray has unit camera-z

    di, dj = depth_of(np.eye(4)), depth_of(Tj)
    res, _ = L.pair_residual(di, None, L.depth_gradient(di), K, np.eye(4), dj, None, L.depth_gradient(dj), K, Tj, gmax=1e9)
    assert np.isfinite(res).mean() > 0.4
    assert np.nanmax(np.abs(res)) < 5e-4          # bilinear sampling of a slanted plane: sub-mm


def test_local_residual_and_blobs():
    d = plane_depth()
    d[50:52, 60:62] -= 0.010                                                          # a 2x2 bump of 10 mm -> one blob, area 4
    d[100, 100] -= 0.005                                                              # one pixel of 5 mm
    gm = L.depth_gradient(d)
    res, ok = L.local_residual(d, gm)
    out, npx = L.blob_counts(res, ok)
    areas = [f"{lo}-{hi}" for lo, hi in L.BLOB_AREAS]
    assert out[0.003][0] >= 1 and out[0.003][2] >= 1                                  # single pixel and the 2x2 bump (area 4 bin)
    assert out[0.006][2] >= 1 and out[0.006][0] == 0
    assert npx > 0.5 * H * W
    flat = L.blob_counts(*L.local_residual(plane_depth(), L.depth_gradient(plane_depth())))[0]
    assert sum(flat[0.003]) == 0


def test_rgb_edge_rank_high_when_depth_edge_follows_rgb():
    v, u = np.mgrid[0:H, 0:W].astype(float)
    d = 0.40 + 0.05 * np.clip((u - 100) / 3.0, 0, 1)
    rng = np.random.default_rng(0)
    gray_aligned = 0.3 + 0.4 * (u >= 101) + rng.normal(0, 0.01, (H, W))
    gray_flat = 0.5 + rng.normal(0, 0.01, (H, W))
    for g, hi in ((gray_aligned, True), (gray_flat, False)):
        A = L.ScanAcc()
        K = np.array([[200.0, 0, W / 2 - 0.5], [0, 200.0, H / 2 - 0.5], [0, 0, 1]])
        A.add_frame(d, np.full((H, W), 2, np.uint8), K, g)
        S = A.summary()["scalars"]
        assert (S["edge_rgb_rank_mean"] > 0.95) == hi
    assert 0.3 < S["edge_rgb_rank_mean"] < 0.8                                         # unrelated: near 0.5


def _write_scan(root, n=6, sigma=0.001, seed=0):
    rng = np.random.default_rng(seed)
    for sub in ("depth", "conf", "rgb"):
        (root / sub).mkdir(parents=True)
    (root / "meta.json").write_text("{}")
    rows = []
    for i in range(n):
        T = np.eye(4)
        T[0, 3] = 0.004 * i
        d = plane_depth(0.4, 0.1, 0.05) + rng.normal(0, sigma, (H, W))
        d.astype("<f4").tofile(root / "depth" / f"{i:06d}.f32")
        np.full((H, W), 2, np.uint8).tofile(root / "conf" / f"{i:06d}.u8")
        Image.fromarray(rng.integers(0, 255, (384, 512, 3), dtype=np.uint8)).save(root / "rgb" / f"{i:06d}.jpg")
        rows.append({"index": i, "timestamp": i / 30.0, "trackingState": "normal", "transform": (T @ np.diag([1, -1, -1, 1])).tolist(),
                     "intrinsics": [[400.0, 0, 256], [0, 400.0, 192], [0, 0, 1]], "imageWidth": 512, "imageHeight": 384,
                     "depthWidth": W, "depthHeight": H})
    (root / "frames.jsonl").write_text("\n".join(json.dumps(r) for r in rows))


def test_analyze_scan_end_to_end(tmp_path):
    _write_scan(tmp_path / "scan")
    out = L.analyze_scan(tmp_path / "scan", max_frames=6)
    S = out["scalars"]
    assert S["n_frames"] == 6 and S["n_frames_plane"] == 6
    assert S["valid_frac"] == 1.0 and S["conf2_frac"] == 1.0
    assert S["plane_rms_mm"] == pytest.approx(1.0, abs=0.15)
    assert S["patch_rms_med_mm"] == pytest.approx(0.98, abs=0.1)
    assert abs(S["psd_slope_mid"]) < 0.5
    assert S["n_pairs"] > 0
    assert S["tmp_c2_b0-1cm_sigma_mm"] == pytest.approx(np.sqrt(2) * 1.0, abs=0.25)      # two independent 1 mm noises
    assert S["z_p50"] == pytest.approx(0.4, abs=0.02)
    json.dumps(out, default=float)


def test_cli_run_and_table(tmp_path, capsys):
    _write_scan(tmp_path / "a")
    _write_scan(tmp_path / "b", seed=3, sigma=0.002)
    od = tmp_path / "out"
    L.main(["run", "--group", "g1", "--out-dir", str(od), str(tmp_path / "a")])
    L.main(["run", "--group", "g2", "--out-dir", str(od), "--jobs", "2", str(tmp_path / "a"), str(tmp_path / "b")])
    L.main(["table", "--dir", str(od)])
    agg = json.loads((od / "summary.json").read_text())
    assert agg["g1"]["n_scans"] == 1 and agg["g2"]["n_scans"] == 2
    assert agg["g2"]["stats"]["plane_rms_mm"]["max"] > agg["g2"]["stats"]["plane_rms_mm"]["min"]
    assert "| statistic |" in (od / "summary.md").read_text()
