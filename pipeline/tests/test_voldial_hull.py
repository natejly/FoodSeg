"""F7 (silhouette-vote carving, eval.voldial_hull) on ANALYTIC shapes with synthetic cameras and perfect masks: no pipeline, no open3d.  The production routine is compared with an independent oracle
(tests/hull_synth.py: ray tests of the exact silhouette cones; no shared code) and with the predictions that were committed BEFORE the production code was run against them
(results/voldial/f7/analytic_predictions.json, commit c70be3f4).

Expectations stated before the first run (derivations: docs/VOL_DIAL.md section 3.4):
* Candidates = the plane-closed solid ("prism", the pipeline's own candidate set from a perfect depth map).  A silhouette test can only remove voxels, so H_only <= prism.  For a box, a cylinder and a
  hemisphere the prism IS the shape: nothing may be removed, bias 0 (up to the voxel count of the shape, -0.26 % for the cylinder), at every capture and for every d > 0: a null test of the projection convention.
  For the sphere the prism is 5/3 pi r^3 = +25 % and the hull cuts the unseen wedge under it: the bias is POSITIVE and equals the unseen volume under the sphere: for a full ring of orthographic views at elevation e
  it is 0.5 (I1 + I2) of the sphere (closed form `unseen_fraction`: 0.78 % at 40, 4.2 % at 60 degrees, the numbers of docs/VOL_DIAL.md 0.1), more for few views and steep captures (oracle: +6.2 % T0, +0.4 % T2,
  +0.17 % T6 at d = 0), and every dilation of d pixels adds a shell under the sphere.
* Candidates = a generous box ("free": the pure visual hull): the bias is positive for every shape: a pyramid of height about a tan(e_min) over the flat top (the lowest camera elevation decides: +21 % T0, +8 % T2,
  +5 % T6 for the box), the polygon circumscribed by the azimuths, and a shell of 3 delta / r of the volume for a dilation of d pixels (delta = d D / f = 0.243 mm per pixel at 0.35 m): +3.9 / +8.2 / +16.8 % for
  d = 2 / 4 / 8 on the sphere, against 3 delta / r = 4.2 / 8.3 / 16.7 %.
* Tolerance of production against the oracle: 0.5 percentage points of the true volume for d >= 2 (voxel-count noise of a 2 mm grid is about 0.08 % for the sphere; with a dilation of at least one mask
  pixel the half-pixel raster uncertainty of a mask can never remove a voxel of the true hull); -1.0 / +0.6 points for d = 0 (no dilation: a +-1/2 pixel raster error erodes about 3 x 0.125 pixel / r = 0.5 % at 960 pixels for m = 1 and can add a little for m > 1).
"""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import voldial_hull as H  # noqa: E402
from tests import hull_synth as S  # noqa: E402

PRED = Path(__file__).resolve().parents[2] / "results/voldial/f7/analytic_predictions.json"
MW = 960
BAND_D = (-0.5, 1.0)   # production minus oracle, percentage points of the true volume, d >= 2: the voxel noise (-0.5) and the staircase of a dilated digital mask (+1.0: 0.2 to 0.4 pixel more than the exact offset)
BAND_D0 = (-1.0, 0.6)  # d = 0: no dilation, the +-1/2 pixel raster noise of a mask erodes (m = 1: about 0.5 point at 960 pixels) or, for m > 1, can also add a little
BAND_NULL_D = (-0.3, 0.3)
BAND_NULL_D0 = (-1.0, 0.1)


def _views(Ts):
    K, depth = S.K_depth(), np.zeros((S.DH, S.DW), np.float32)
    return [(K, T, depth) for T in Ts]


@lru_cache(maxsize=None)
def _masks(sname: str, cap: str, mw: int = MW, D: float = 0.35):
    sh = S.make_shape(sname)
    return [S.render_mask(sh, T, mw) for T in S.cameras(cap, sh.centre, D)]


def _votes(sname, cap, X, d_list, mw=MW, D=0.35, Ts=None):
    sh = S.make_shape(sname)
    Ts = Ts if Ts is not None else S.cameras(cap, sh.centre, D)
    masks = _masks(sname, cap, mw, D)
    votes, info = H.silhouette_votes(X, _views(Ts), lambda k: masks[k], d_list)
    return votes, info


def _bias(sh, votes_row, m, vox=S.VOX):
    return 100 * ((votes_row < m).sum() * vox ** 3 * 1e6 / sh.volume_ml() - 1)


def _pred():
    return {(r["shape"], r["capture"], r["candidates"]): r for r in json.loads(PRED.read_text())["rows"]}


# ------------------------------------------------------------------------------------------------------------------------------ the oracle itself and the predictions file
def test_the_predictions_file_is_what_the_oracle_gives():
    """The numbers committed before the production code ran are the oracle's (a file edited afterwards to fit the production code would fail here)."""
    now = S.predictions()
    old = json.loads(PRED.read_text())
    assert len(now["rows"]) == len(old["rows"]) == 24
    for a, b in zip(now["rows"], old["rows"]):
        for k, v in a.items():
            assert b[k] == pytest.approx(v, abs=1e-9), (a["shape"], a["capture"], a["candidates"], k)


@pytest.mark.parametrize("e", [40.0, 60.0])
def test_oracle_reproduces_the_unseen_wedge_under_a_sphere(e):
    """Closed form against the oracle for a full ring of 720 orthographic views (camera 1 km away) at elevation e, 1 mm voxels: unseen fraction 0.78 % (40 deg) and 4.2 % (60 deg) of the sphere."""
    sh = S.Sphere()
    X = S.prism_X(sh, 0.001)
    Ts = [S.look_at_cv(sh.centre + 1000.0 * np.array([np.cos(np.radians(a)) * np.cos(np.radians(e)), np.sin(np.radians(a)) * np.cos(np.radians(e)), np.sin(np.radians(e))]), sh.centre)
          for a in np.arange(0, 360, 0.5)]
    keep = S.oracle_votes(sh, Ts, X) < 1
    got = (keep.sum() / len(X) * (len(X) * 1e-9 * 1e6) - sh.volume_ml()) / sh.volume_ml()
    assert got == pytest.approx(S.unseen_fraction(e), rel=0.05)
    assert S.unseen_fraction(40.0) == pytest.approx(0.0078, abs=0.0005) and S.unseen_fraction(60.0) == pytest.approx(0.0417, abs=0.0005)


def test_oracle_reproduces_the_polygon_of_n_azimuths():
    """A vertical cylinder seen by n orthographic azimuths: the cross-section of the hull is the n-gon circumscribing the circle, area ratio n tan(pi / n) / pi (n = 14: +1.7 %)."""
    sh = S.Cylinder(r=0.03, h=0.2)
    X = S.free_X(sh, 0.0005, margin=0.01)
    X = X[(X[:, 2] > 0.08) & (X[:, 2] < 0.12)]                                            # a slab at mid-height: no top / bottom effect
    for n in (6, 14):
        Ts = [S.look_at_cv(sh.centre + 1000.0 * np.array([np.cos(np.radians(360 * i / n)) * np.cos(0.5), np.sin(np.radians(360 * i / n)) * np.cos(0.5), np.sin(0.5)]), sh.centre) for i in range(n)]
        keep = S.oracle_votes(sh, Ts, X) < 1
        ratio = keep.sum() * 0.0005 ** 3 / (np.pi * 0.03 ** 2 * (X[:, 2].max() - X[:, 2].min() + 0.0005))
        assert ratio == pytest.approx(S.polygon_ratio(n), abs=0.006)


# ------------------------------------------------------------------------------------------------------------------------------ the projection convention and the dilation (single view, exact)
def test_straight_pixel_edge_dilation_is_exact():
    """A mask that fills the columns < 100 of a 400 x 300 image: the signed distance at x = 100 + s is s (the boundary lies on the pixel edge), so a point is inside the mask dilated by d iff s <= d (exact for s >= -1/2; deeper inside only the sign is kept)."""
    mask = np.zeros((300, 400), bool)
    mask[:, :100] = True
    sdf = H.MaskSDF(mask, reach=8.0)
    for s in (-0.5, -0.2, 0.0, 0.3, 1.0, 2.0, 7.9):
        assert sdf.at(np.array([100.0 + s]), np.array([123.7]))[0] == pytest.approx(s, abs=1e-5)
    assert sdf.at(np.array([100.0 - 3.2]), np.array([123.7]))[0] <= -0.5 + 1e-6              # deeper inside the mask the value is only kept below 0 (it is never compared with a dilation)
    assert np.isinf(sdf.at(np.array([115.0]), np.array([123.7]))[0])                     # beyond the window (reach + 2 pixels): farther than any dilation asked for


def test_diagonal_pixel_edge_distance_error_is_small():
    """A 45 degree edge of a digital mask: the interpolated signed distance is within 0.2 pixel of the distance to the straight line through the staircase, from half a pixel inside to 6 pixels outside."""
    n = 200
    jj, ii = np.mgrid[0:n, 0:n]
    mask = (ii + jj + 1.0) <= n + 0.5                                                    # the half plane x + y <= n + 0.5 sampled at the pixel centres (i + 0.5, j + 0.5)
    sdf = H.MaskSDF(mask, reach=8.0)
    rng = np.random.default_rng(1)
    x, y = rng.uniform(60, 140, 4000), rng.uniform(60, 140, 4000)
    true = (x + y - (n + 0.5)) / np.sqrt(2.0)
    ok = (true > -0.5) & (true < 6)                                                       # inside the mask only the sign is kept (below -1/2)
    err = sdf.at(x, y)[ok] - true[ok]
    assert ok.sum() > 50 and np.abs(err).max() < 0.2


@pytest.mark.parametrize("mw", [1920, 960, 480])
def test_projection_matches_the_rgb_pixel_formula(mw):
    """The continuous mask position of a point is its RGB pixel position (ARKit convention, f = 1440, principal point at the centre) scaled to the mask width: x_m = (f X / Z + cx) mw / 1920."""
    rng = np.random.default_rng(3)
    sh = S.Sphere()
    T = S.look_at_cv(sh.centre + 0.35 * np.array([0.4, -0.5, 0.6]), sh.centre + np.array([0.004, -0.003, 0.002]))
    X = sh.centre + rng.uniform(-0.04, 0.04, (500, 3))
    idx, xm, ym = H.mask_coords(X, S.K_depth(), T, S.DW, S.DH, mw, int(round(mw * 0.75)))
    c = (X - T[:3, 3]) @ T[:3, :3]
    xr, yr = S.FX * c[:, 0] / c[:, 2] + 960.0, S.FX * c[:, 1] / c[:, 2] + 720.0
    assert len(idx) == 500
    assert np.allclose(xm, xr * mw / 1920.0, atol=1e-9) and np.allclose(ym, yr * mw / 1920.0, atol=1e-9)


@pytest.mark.parametrize("mw", [1920, 960])
def test_vote_threshold_is_the_dilated_silhouette_edge(mw):
    """One view of a sphere aimed at its centre: its image is the disc of radius rho = f r / sqrt(D^2 - r^2) pixels (1920 wide).  Points at a given depth whose image radius is rho + delta are inside the mask dilated by d
    pixels iff delta <= d (a one pixel margin of the 1920-wide image for the raster of the mask)."""
    sh = S.Sphere()
    D = 0.35
    T = S.look_at_cv(sh.centre + np.array([D, 0, 0]), sh.centre)
    rho = S.FX * sh.r / np.sqrt(D ** 2 - sh.r ** 2)
    mask = S.render_mask(sh, T, mw)
    views = _views([T])
    cam = T[:3, :3]
    for d in (2.0, 4.0, 8.0):
        for delta, expect_vote in ((d - 1.0, 0), (d + 1.0, 1), (-3.0, 0)):
            z = 0.33                                                                     # depth of the test points
            # a point at image radius rho + delta in the +x image direction, depth z
            P = T[:3, 3] + cam @ np.array([z * (rho + delta) / S.FX, 0.0, z])
            votes, info = H.silhouette_votes(P[None], views, lambda k: mask, [d], rgb_w=1920.0)
            assert info["n_used"] == 1 and votes[0, 0] == expect_vote, (mw, d, delta)


# ------------------------------------------------------------------------------------------------------------------------------ views outside the image, empty and full masks, thresholds
def test_views_outside_the_image_empty_and_full_masks_and_behind_the_camera():
    sh = S.Sphere()
    T = S.look_at_cv(sh.centre + np.array([0.35, 0, 0]), sh.centre)
    views = _views([T, T, T, T])
    empty = np.zeros((720, 960), bool)
    full = np.ones((720, 960), bool)
    disc = S.render_mask(sh, T, 960)
    P_in = sh.centre[None] + np.array([[0.0, 0.2, 0.0]])                                    # inside the image (to the side), far outside the sphere's silhouette
    P_out = sh.centre[None] + np.array([[0.0, 3.0, 0.0]])                                   # 3 m to the side: outside the image
    P_back = T[:3, 3][None] - T[:3, :3][:, 2][None] * 0.1                                   # behind the camera
    X = np.concatenate([P_in, P_out, P_back])
    masks = [disc, empty, full, None]
    votes, info = H.silhouette_votes(X, views, lambda k: masks[k], [2.0])
    assert info["n_views"] == 4 and info["n_used"] == 2                                      # the empty mask and the missing mask carry no silhouette
    assert votes[0].tolist() == [1, 0, 0]                                                    # the disc view votes against the point in the image only; the full-image view never votes
    votes, info = H.silhouette_votes(X, views, lambda k: empty, [2.0])
    assert info["n_used"] == 0 and votes.sum() == 0
    votes, info = H.silhouette_votes(X, views, lambda k: full, [2.0])
    assert info["n_used"] == 4 and votes.sum() == 0


def test_a_voxel_is_removed_at_m_votes_and_kept_below():
    keep = {}
    votes = np.array([[0, 1, 2, 3, 4]], np.int16)
    ks = H.variant_keeps(votes, [2.0], [1, 2, 3], np.ones(5, bool), lambda idx: np.ones(len(idx), bool), lambda idx: np.ones(len(idx), bool))
    for j, m in enumerate((1, 2, 3)):
        assert ks[("only", 0, j)].tolist() == (votes[0] < m).tolist()
    assert ks[("only", 0, 0)].tolist() == [True, False, False, False, False] and ks[("only", 0, 2)].tolist() == [True, True, True, False, False]


def test_votes_do_not_increase_with_the_dilation_and_survivors_with_m():
    sh = S.Sphere()
    X = S.prism_X(sh)
    votes, _ = _votes("sphere", "T6", X, [2.0, 4.0, 8.0])
    assert (votes[0] >= votes[1]).all() and (votes[1] >= votes[2]).all()
    n = [(votes[1] < m).sum() for m in (1, 2, 3)]
    assert n[0] <= n[1] <= n[2]


def test_d_is_defined_at_full_rgb_width_and_scaled_to_the_mask():
    assert H.d_eff(4.0, 1920) == 4.0 and H.d_eff(4.0, 960) == 2.0 and H.d_eff(2.0, 480) == 0.5
    # the same physical dilation at three mask widths: H_only of the sphere (T6, d = 4) agrees within the raster noise
    sh = S.Sphere()
    X = S.prism_X(sh)
    res = {}
    for mw in (1920, 960, 480):
        votes, _ = _votes("sphere", "T6", X, [4.0], mw=mw)
        res[mw] = _bias(sh, votes[0], 1)
    assert abs(res[960] - res[1920]) < 0.35 and abs(res[480] - res[1920]) < 0.7, res


# ------------------------------------------------------------------------------------------------------------------------------ analytic shapes: production against the oracle and the committed predictions
@pytest.mark.parametrize("sname", S.SHAPES)
@pytest.mark.parametrize("cap", S.CAPTURES)
def test_h_only_on_the_plane_closed_candidates_matches_the_oracle_and_the_prediction(sname, cap):
    sh = S.make_shape(sname)
    X = S.prism_X(sh)
    pred = _pred()[(sname, cap, "prism")]
    d_list = [0.0] + (list(S.D_PX) if sname == "sphere" else [2.0])
    votes, info = _votes(sname, cap, X, d_list)
    assert info["n_used"] == info["n_views"] == len(S.capture_dirs(cap))
    Ts = S.cameras(cap, sh.centre)
    for i, d in enumerate(d_list):
        for m in S.M_VOTES:
            got = _bias(sh, votes[i], m)
            if sname == "sphere" or d == 0:
                orc = 100 * (S.oracle_ml(sh, Ts, X, d, m) / sh.volume_ml() - 1)
                assert orc == pytest.approx(pred[f"d{d:g}m{m}"], abs=1e-9)            # the prediction file is the oracle
                lo, hi = BAND_D0 if d == 0 else BAND_D
                assert lo <= got - orc <= hi, (sname, cap, d, m, got, orc)
            if sname != "sphere":                                                     # null test: the prism is the shape, nothing may be removed (the cylinder's -0.26 % is the voxel count of the shape)
                lo, hi = BAND_NULL_D0 if d == 0 else BAND_NULL_D
                assert lo <= got - pred["cand_bias_pct"] <= hi, (sname, cap, d, m, got, pred["cand_bias_pct"])
    if sname == "sphere":
        assert pred["cand_bias_pct"] == pytest.approx(25.11, abs=0.05)                  # 5/3 pi r^3 over 4/3 pi r^3
        assert pred["d0m1"] > 0 and _bias(sh, votes[1], 1) > 0                           # positive: the unseen wedge under the sphere is left
    assert all(_bias(sh, votes[min(1, len(d_list) - 1)], m) <= pred["cand_bias_pct"] + 0.3 for m in S.M_VOTES)      # a silhouette test only removes


def test_the_unseen_volume_under_a_sphere_falls_with_the_low_views():
    sh = S.Sphere()
    X = S.prism_X(sh)
    b = {cap: _bias(sh, _votes("sphere", cap, X, [2.0])[0][0], 1) for cap in S.CAPTURES}                # d = 2 pixels: an F7 setting (the shell adds about 1.7 points under the sphere)
    assert b["T0"] > b["T2"] > b["T6"] > 0 and b["T0"] > 5.0 and b["T6"] < 3.0, b


@pytest.mark.parametrize("sname", S.SHAPES)
@pytest.mark.parametrize("cap", S.CAPTURES)
def test_h_only_on_free_candidates_is_the_visual_hull_of_the_oracle(sname, cap):
    sh = S.make_shape(sname)
    X = S.free_X(sh)
    pred = _pred()[(sname, cap, "free")]
    d_list = [0.0] + (list(S.D_PX) if sname == "sphere" else [])
    votes, _ = _votes(sname, cap, X, d_list)
    Ts = S.cameras(cap, sh.centre)
    for i, d in enumerate(d_list):
        for m in S.M_VOTES:
            got = _bias(sh, votes[i], m)
            orc = 100 * (S.oracle_ml(sh, Ts, X, d, m) / sh.volume_ml() - 1)
            lo, hi = BAND_D0 if d == 0 else BAND_D
            assert lo <= got - orc <= hi, (sname, cap, d, m, got, orc)
    lo, hi = BAND_D0
    assert lo <= _bias(sh, votes[0], 1) - pred["d0m1"] <= hi                                 # the committed prediction
    assert pred["d0m1"] > 0                                                                  # positive for every shape: the hull contains the body (the digital mask at d = 0 may erode it a little)


def test_free_hull_is_larger_at_steeper_captures_and_the_shell_follows_3_delta_over_r():
    sh = S.Sphere()
    X = S.free_X(sh)
    out = {}
    for cap in S.CAPTURES:
        votes, _ = _votes("sphere", cap, X, [2.0, 4.0, 8.0])
        out[cap] = [_bias(sh, votes[i], 1) for i in range(3)]
    assert out["T0"][0] > out["T2"][0] > out["T6"][0] > 0
    for (i, d), (j, d2) in (((0, 2.0), (1, 4.0)), ((1, 4.0), (2, 8.0))):
        shell = out["T6"][j] - out["T6"][i]                                                  # the extra shell of (d2 - d) pixels: 3 delta / r of the volume, delta = (d2 - d) D / f
        expect = 100 * 3 * (d2 - d) * 0.35 / S.FX / sh.r
        assert shell == pytest.approx(expect, rel=0.12), (d, d2, shell, expect)


def test_half_pixel_convention_error_would_be_caught():
    """A deliberately shifted projection (half a depth-grid pixel = 3.75 RGB pixels) changes the null-test volume of the box at d = 2 by more than the tolerance of the other tests, so those tests have teeth."""
    sh = S.Box()
    X = S.prism_X(sh)
    Ts = S.cameras("T6", sh.centre)
    masks = _masks("box", "T6")
    K = S.K_depth().copy()
    K[0, 2] += 0.5                                                                           # the wrong convention (centres at half integers)
    views = [(K, T, np.zeros((S.DH, S.DW), np.float32)) for T in Ts]
    votes, _ = H.silhouette_votes(X, views, lambda k: masks[k], [2.0])
    assert _bias(sh, votes[0], 1) < -0.5
    good, _ = _votes("box", "T6", X, [2.0])
    assert abs(_bias(sh, good[0], 1)) < 0.3


# ------------------------------------------------------------------------------------------------------------------------------ pose error
def test_pose_misalignment_erodes_m1_more_than_m3():
    """Perfect masks from the true poses, the voxels projected with poses displaced by a random 3-D translation of 1 mm rms per view (iid N(0, (1 mm / sqrt 3)^2) per axis, no rotation), sphere, T6, plane-closed candidates.
    Expectation: every extra vote needed protects the surface: erosion(m = 1) > erosion(m = 2) > erosion(m = 3) at each d (erosion = volume lost against the same setting with exact poses), and a larger d erodes less."""
    sh = S.Sphere()
    X = S.prism_X(sh)
    Ts = S.cameras("T6", sh.centre)
    rng = np.random.default_rng(20261205)
    Tp = []
    for T in Ts:
        T2 = T.copy()
        T2[:3, 3] += rng.normal(0.0, 1e-3 / np.sqrt(3.0), 3)
        Tp.append(T2)
    d_list = [2.0, 4.0, 8.0]
    exact, _ = _votes("sphere", "T6", X, d_list)
    pert, _ = _votes("sphere", "T6", X, d_list, Ts=Tp)
    table = {}
    for i, d in enumerate(d_list):
        for m in S.M_VOTES:
            table[(d, m)] = (_bias(sh, pert[i], m), _bias(sh, exact[i], m))
    ero = {k: v[1] - v[0] for k, v in table.items()}
    for d in d_list:
        assert ero[(d, 1)] > ero[(d, 2)] > ero[(d, 3)], (d, ero)
        assert ero[(d, 1)] > 0.5 and ero[(d, 3)] < ero[(d, 1)] / 2, (d, ero)
    for m in S.M_VOTES:
        assert ero[(2.0, m)] >= ero[(4.0, m)] >= ero[(8.0, m)], (m, ero)
    print("pose misalignment 1 mm rms, sphere T6 (bias % of the true volume with / without the misalignment):", {f"d{d:g}m{m}": (round(a, 2), round(b, 2)) for (d, m), (a, b) in table.items()})


def test_the_alignment_diagnostic_sees_a_frame_shift_of_the_masks():
    """The share of the item's own surface points that fall outside the mask dilated by 8 pixels is 0 when poses, frame order and masks agree and clearly positive when the masks are one frame off (an asymmetric body: the box;
    a sphere looks the same from every side and cannot show it)."""
    sh = S.Box()
    rng = np.random.default_rng(0)
    P = np.concatenate([np.stack([rng.uniform(-sh.a / 2, sh.a / 2, 4000), rng.uniform(-sh.b / 2, sh.b / 2, 4000), np.full(4000, z)], 1) for z in (0.0, sh.height)]
                       + [np.stack([rng.uniform(-sh.a / 2, sh.a / 2, 4000), np.full(4000, sgn * sh.b / 2), rng.uniform(0, sh.height, 4000)], 1) for sgn in (-1, 1)]
                       + [np.stack([np.full(4000, sgn * sh.a / 2), rng.uniform(-sh.b / 2, sh.b / 2, 4000), rng.uniform(0, sh.height, 4000)], 1) for sgn in (-1, 1)])
    P = P @ sh._R.T
    Ts = S.cameras("T6", sh.centre)
    masks = _masks("box", "T6")
    views = _views(Ts)
    n = len(Ts)
    for shift, expect_positive in ((0, False), (1, True)):
        v, info = H.silhouette_votes(P, views, lambda k: masks[(k + shift) % n], [8.0])
        frac = float(v.sum()) / (len(P) * info["in_image_mean"] * info["n_used"])
        assert (frac > 0.02) == expect_positive, (shift, frac)
