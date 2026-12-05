"""pipeline/eval/covgap_subset.py (the frame-subset layer of the coverage-gap track) against its specification, docs/COV_GAP.md 0.8.1 to 0.8.5 (plus 0.8.11 items 1 to 3, the worker's later
amendments: simulated scans are cut about the ground-truth item's centre, the half-open rule is evaluated relative to the first frame, a sector may fall into a hole and drop nothing).

Independent of the module's code: synthetic ARKit poses are built here (a circular orbit of cameras that look at a centre c0), the expected azimuths are the CONSTRUCTED ones, and the expected
subsets / gaps / margins come from oracles written in this file from the specification (unwrapped sector membership, sorted-azimuth gaps), not from the module's formulas.

Floating point: the azimuth of a pose built from cos / sin carries about 6e-14 degrees of noise. So the generic fixtures keep every frame (except row 0) at least 0.5 degrees away from every
possible sector edge (an edge is always a multiple of 30 degrees after row 0's azimuth), which makes the expected subsets exact; row 0 itself is decided EXACTLY by the module (it works
relative to the first frame), and the tests that put other frames exactly on an edge (a ring at multiples of 15 degrees) allow only the ambiguity the noise really has (one frame per such edge).
Numpy only, no network, no cluster.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

# found through PYTHONPATH=pipeline:. (the repo's way); the append makes the file runnable from anywhere without shadowing an earlier PYTHONPATH entry
sys.path.append(str(Path(__file__).resolve().parents[1]))

from eval import covgap_subset as cg  # noqa: E402

# ------------------------------------------------------------------------------------------------------------------------------ the specification's numbers
SPEC_GAPS = (60, 90, 120, 150, 180)                         # docs/COV_GAP.md 0.3 grid
SPEC_LINK_DIRS = ("rgb", "depth", "conf", "smooth_depth", "gt")   # 0.8.5: the per-frame directories linked whole
CELLS = [(step, j, gap) for step, n_place in ((60.0, 6), (90.0, 4)) for gap in SPEC_GAPS for j in range(n_place)]   # (step, placement, gap): 30 real + 20 sim
CELL_PARAMS = [pytest.param(*c, id=f"step{int(c[0])}-j{c[1]}-gap{c[2]}") for c in CELLS]

C0 = np.array([0.3, -0.5, -0.2])                            # the point the synthetic cameras look at (not the origin, on purpose)
RADIUS, HEIGHT = 0.15, 0.2
UP = np.array([0.0, 1.0, 0.0])                              # ARKit up


# ------------------------------------------------------------------------------------------------------------------------------ synthetic poses
def pose_looking_at(cam, target, up=UP) -> np.ndarray:
    """ARKit camera-to-world 4x4 (nested-list layout of frames.jsonl: translation in [:3, 3]): +X right, +Y as close to `up` as the view allows, the camera looks along its own -Z."""
    cam = np.asarray(cam, float)
    forward = np.asarray(target, float) - cam
    forward = forward / np.linalg.norm(forward)
    z = -forward
    up = np.asarray(up, float)
    y = up - (up @ z) * z
    y = y / np.linalg.norm(y)
    x = np.cross(y, z)                                      # right-handed: x cross y = z
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, cam
    return T


def make_row(i, T, state="normal") -> dict:
    return {"index": i, "trackingState": state, "transform": np.asarray(T, float).tolist()}


def orbit_position(t_deg, radius=RADIUS, height=HEIGHT, centre=C0) -> np.ndarray:
    """Camera centre of azimuth t about the vertical axis through `centre`: u0 = +X world, v0 = up x u0 = -Z world, so the position is centre + (r cos t, h, -r sin t)."""
    a = np.radians(t_deg)
    return np.asarray(centre, float) + np.array([radius * np.cos(a), height, -radius * np.sin(a)])


def orbit_rows(az_deg, aim=None, states=None, centre=C0) -> list[dict]:
    """One row per azimuth: the camera on the circle at that azimuth looking at `centre` (plus aim[i], when given)."""
    rows = []
    for i, t in enumerate(az_deg):
        target = np.asarray(centre, float) if aim is None else np.asarray(centre, float) + np.asarray(aim[i], float)
        rows.append(make_row(i, pose_looking_at(orbit_position(t, centre=centre), target), "normal" if states is None else states[i]))
    return rows


def uneven_rel(n, seed, clearance=0.5) -> list[float]:
    """Azimuths relative to row 0 (rel[0] = 0.0 exactly), in a random (unsorted) row order, none but row 0 within `clearance` degrees of a multiple of 30."""
    rng = np.random.default_rng(seed)
    out = [0.0]
    while len(out) < n:
        x = float(rng.uniform(0.0, 360.0))
        d = x % 30.0
        if min(d, 30.0 - d) >= clearance:
            out.append(x)
    return out


def clearance_from_edges(rel) -> float:
    """Smallest distance of any frame but row 0 to a multiple of 30 degrees (every sector edge is one, relative to row 0)."""
    return min(min(x % 30.0, 30.0 - x % 30.0) for x in list(rel)[1:])


A0 = 23.0                                                   # azimuth of row 0 of the evenly spaced orbit
N_EVEN = 37                                                 # prime, so no frame but row 0 can sit on a multiple of 30 degrees: closest approach 30/37 = 0.81 degrees
EVEN_REL = [360.0 * k / N_EVEN for k in range(N_EVEN)]
EVEN_ROWS = orbit_rows([A0 + r for r in EVEN_REL])
UNEVEN_A0 = 211.7
UNEVEN_REL = uneven_rel(60, seed=7)
UNEVEN_ROWS = orbit_rows([UNEVEN_A0 + r for r in UNEVEN_REL])
RING15_REL = [15.0 * k for k in range(24)]                  # frames exactly ON the sector edges (all edges are multiples of 30 after row 0)


# ------------------------------------------------------------------------------------------------------------------------------ oracles written from the specification
def cdiff(a, b):
    """Circular difference of two angles in degrees, in [0, 180]."""
    return np.abs((np.asarray(a, float) - np.asarray(b, float) + 180.0) % 360.0 - 180.0)


def in_sector(x, start, gap) -> bool:
    """x lies in the half-open arc [start, start + gap) of the circle (degrees): x is unwrapped by whole turns, nothing is ever reduced by a modulo of a difference."""
    return any(start <= x + 360.0 * m < start + gap for m in range(-3, 4))


def oracle_dropped(rel, j, step, gap) -> list[int]:
    """Positions inside [j*step, j*step + gap) for azimuths relative to row 0 (the sector is [a0 + j*step, a0 + j*step + gap), 0.8.2); exact for row 0 (rel 0.0)."""
    return [k for k, x in enumerate(rel) if in_sector(x, j * step, gap)]


def oracle_largest_gap(az) -> float:
    s = sorted(float(a) % 360.0 for a in az)
    if len(s) < 2:
        return 360.0
    return max([s[i + 1] - s[i] for i in range(len(s) - 1)] + [s[0] + 360.0 - s[-1]])


def oracle_edge_margin(rel, j, step, gap) -> float:
    start, end = j * step, j * step + gap
    return float(min(min(cdiff(x, start), cdiff(x, end)) for x in rel))


def oracle_azimuth(centres, o) -> np.ndarray:
    """0.8.1: atan2(rel . v0, rel . u0), u0 = +X, v0 = up x u0 = -Z, in [0, 360)."""
    rel = np.asarray(centres, float) - np.asarray(o, float)
    return np.degrees(np.arctan2(-rel[:, 2], rel[:, 0])) % 360.0


def check_cell(rows, a0, rel, step, j, gap, *, n_not_normal=0, centre=C0, o=None) -> dict:
    """subset(rows, gap, j, step[, o]) against the oracles; `rel` are the constructed azimuths relative to row 0 (about `centre`), `a0` the azimuth of row 0. Frames other than row 0 must be
    clear of the edges."""
    n = len(rows)
    rec = cg.subset(rows, gap, j, step, o=o)
    exp_dropped = oracle_dropped(rel, j, step, gap)
    exp_kept = [k for k in range(n) if k not in set(exp_dropped)]
    ctx = f"(step {step}, placement {j}, gap {gap})"
    assert rec["dropped"] == exp_dropped, ctx
    assert rec["kept"] == exp_kept, ctx
    assert all(type(k) is int for k in rec["kept"] + rec["dropped"]), "positions must be plain ints (the record goes to json)"
    assert rec["n_frames"] == n and rec["n_kept"] == len(exp_kept) and rec["n_dropped"] == len(exp_dropped)
    assert rec["n_kept"] + rec["n_dropped"] == rec["n_frames"]
    assert rec["gap_deg"] == float(gap) and rec["placement"] == j and rec["step_deg"] == float(step)
    assert np.allclose(rec["centre"], centre, atol=1e-9), ctx
    assert cdiff(rec["a0_deg"], a0) < 1e-9, ctx
    assert cdiff(rec["sector_start_deg"], a0 + j * step) < 1e-9, ctx
    assert cdiff(rec["sector_end_deg"], a0 + j * step + gap) < 1e-9, ctx
    assert 0.0 <= rec["sector_start_deg"] < 360.0 and 0.0 <= rec["sector_end_deg"] < 360.0, ctx      # both edges are azimuths, reduced to [0, 360) like every azimuth (0.8.1)
    absolute = [a0 + r for r in rel]
    assert rec["full_gap_deg"] == pytest.approx(oracle_largest_gap(absolute), abs=1e-9), ctx
    assert rec["actual_gap_deg"] == pytest.approx(oracle_largest_gap([absolute[k] for k in exp_kept]), abs=1e-9), ctx
    assert rec["actual_gap_deg"] >= gap - 1e-9, ctx                      # 0.8.4: at least G
    assert rec["edge_margin_deg"] == pytest.approx(oracle_edge_margin(rel, j, step, gap), abs=1e-9), ctx
    assert rec["n_not_normal"] == n_not_normal
    # the specification's own words, on the computed azimuths: every dropped frame lies in [s, s + G), every kept one outside (row 0 is covered by the exact rule above)
    az = cg.azimuths_deg(cg.camera_centres(rows), rec["centre"])
    for k in range(1, n):
        assert in_sector(float(az[k]), rec["sector_start_deg"], gap) == (k in rec["dropped"]), f"{ctx} frame {k}"
    return rec


# ------------------------------------------------------------------------------------------------------------------------------ fixtures sanity
def test_fixture_orbits_are_clear_of_every_sector_edge():
    assert clearance_from_edges(EVEN_REL) >= 0.8
    assert clearance_from_edges(UNEVEN_REL) >= 0.5
    assert len(UNEVEN_REL) == 60 and UNEVEN_REL[0] == 0.0 and UNEVEN_REL != sorted(UNEVEN_REL)      # rows are not in azimuth order


def test_synthetic_pose_builder_makes_proper_arkit_poses():
    for row in EVEN_ROWS[:5]:
        T = np.array(row["transform"])
        R = T[:3, :3]
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-12) and np.linalg.det(R) == pytest.approx(1.0, abs=1e-12)
        assert np.allclose(np.cross(R[:, 0], R[:, 1]), R[:, 2], atol=1e-12)          # right-handed
        assert R[:, 1] @ UP > 0.5                                                      # +Y roughly up
        assert np.allclose(T[3], [0, 0, 0, 1])


# ------------------------------------------------------------------------------------------------------------------------------ file readers
def test_read_lines_gives_the_non_empty_lines_exactly_as_written(tmp_path):
    p = tmp_path / "frames.jsonl"
    p.write_text('{"a": 1}\n\n  {"b":2 }  \n   \n{"c" :[1,2]}')                       # blank and blank-only lines are not rows; no final newline
    assert cg.read_lines(p) == ['{"a": 1}', '  {"b":2 }  ', '{"c" :[1,2]}']
    assert cg.read_lines(str(p)) == cg.read_lines(p)
    assert cg.read_rows(p) == [{"a": 1}, {"b": 2}, {"c": [1, 2]}]


def test_sha256_file(tmp_path):
    p = tmp_path / "x.bin"
    p.write_bytes(b"abc")
    assert cg.sha256_file(p) == hashlib.sha256(b"abc").hexdigest() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


# ------------------------------------------------------------------------------------------------------------------------------ poses: centres, optical axes, orbit centre
def test_camera_centres_are_the_translations():
    rows = [make_row(0, np.array([[1, 0, 0, 1.5], [0, 1, 0, -2.0], [0, 0, 1, 0.25], [0, 0, 0, 1]])), make_row(1, np.eye(4))]
    c = cg.camera_centres(rows)
    assert c.shape == (2, 3) and np.allclose(c, [[1.5, -2.0, 0.25], [0, 0, 0]])
    assert cg.camera_centres([]).shape == (0, 3)


def test_optical_axis_is_minus_z_of_the_camera_in_world_coordinates():
    identity = make_row(0, np.eye(4))                                                  # ARKit identity: looks along world -Z
    rot_y90 = make_row(1, np.array([[0, 0, 1, 7], [0, 1, 0, 8], [-1, 0, 0, 9], [0, 0, 0, 1.0]]))   # z column = (1, 0, 0): looks along world -X
    axes = cg.optical_axes([identity, rot_y90])
    assert axes.shape == (2, 3)
    assert np.allclose(axes, [[0, 0, -1], [-1, 0, 0]])


@pytest.mark.parametrize("ts", [[A0 + r for r in EVEN_REL], [UNEVEN_A0 + r for r in UNEVEN_REL], [0.0, 90.0, 200.0]], ids=["even", "uneven", "three"])
def test_optical_axes_of_an_orbit_are_unit_vectors_from_the_camera_to_the_centre(ts):
    axes = cg.optical_axes(orbit_rows(ts))
    assert axes.shape == (len(ts), 3)
    assert np.allclose(np.linalg.norm(axes, axis=1), 1.0, atol=1e-12)
    for t, d in zip(ts, axes):
        expected = C0 - orbit_position(t)                                                  # from the camera at azimuth t to the point it looks at
        assert np.allclose(d, expected / np.linalg.norm(expected), atol=1e-9)


@pytest.mark.parametrize("rows", [EVEN_ROWS, UNEVEN_ROWS, orbit_rows([0, 120, 240])], ids=["even", "uneven", "three"])
def test_look_at_point_recovers_the_centre_of_an_orbit(rows):
    o = cg.look_at_point(rows)
    assert o.shape == (3,) and np.allclose(o, C0, atol=1e-9)


def test_look_at_point_is_the_least_squares_point_of_skew_axes():
    # axis 1: the line (s, 0, 0); axis 2: the line (0, s, 1). sum of squared distances = y^2 + z^2 + x^2 + (z - 1)^2, minimal at (0, 0, 0.5)
    a = make_row(0, pose_looking_at([5, 0, 0], [0, 0, 0]))
    b = make_row(1, pose_looking_at([0, 5, 1], [0, 0, 1], up=[1, 0, 0]))
    assert np.allclose(cg.look_at_point([a, b]), [0.0, 0.0, 0.5], atol=1e-12)


@pytest.mark.parametrize("bad_states", [("limited", "notAvailable"), ("limited:excessiveMotion", "notAvailable")])
def test_look_at_point_ignores_frames_whose_tracking_state_is_not_normal(bad_states):
    far_aim = [0.5, -0.4, 0.6]
    bad = [make_row(100 + i, pose_looking_at(orbit_position(40.0 + 90 * i), C0 + far_aim), s) for i, s in enumerate(bad_states)]
    rows = EVEN_ROWS + bad
    assert np.allclose(cg.look_at_point(rows), C0, atol=1e-9)
    forced = EVEN_ROWS + [dict(r, trackingState="normal") for r in bad]
    assert np.linalg.norm(cg.look_at_point(forced) - C0) > 1e-3                         # guard: these frames WOULD move the centre if they counted


# ------------------------------------------------------------------------------------------------------------------------------ azimuth (0.8.1)
def test_horizontal_basis_is_x_and_minus_z_for_arkit_up():
    assert np.allclose(cg.ARKIT_UP, [0.0, 1.0, 0.0])
    u0, v0 = cg.horizontal_basis()
    assert np.allclose(u0, [1, 0, 0]) and np.allclose(v0, [0, 0, -1])
    assert np.allclose(np.cross(UP, u0), v0)                                           # v0 = up x u0


@pytest.mark.parametrize("up", [(0, 1, 0), (0, 0, 1), (0.1, 1.0, 0.2), (0, 1, 1)])
def test_horizontal_basis_is_an_orthonormal_right_handed_basis_of_the_horizontal_plane(up):
    up_hat = np.asarray(up, float) / np.linalg.norm(up)
    u0, v0 = cg.horizontal_basis(up)
    assert np.linalg.norm(u0) == pytest.approx(1.0) and np.linalg.norm(v0) == pytest.approx(1.0)
    assert abs(u0 @ v0) < 1e-12 and abs(u0 @ up_hat) < 1e-12 and abs(v0 @ up_hat) < 1e-12
    assert np.allclose(np.cross(up_hat, u0), v0, atol=1e-12)


def test_azimuth_convention_counter_clockwise_seen_from_above():
    # +X is 0 degrees, -Z is 90 (the rotation from +X to -Z is counter-clockwise seen from +Y looking down), -X 180, +Z 270; height does not matter
    centres = np.array([[1, 0, 0], [0, 0, -1], [-1, 0, 0], [0, 0, 1], [1, 7, 0], [0, -3, -1], [1, 2, -1], [-1, 0, -1], [-1, 5, 1], [1, 0, 1]], float)
    expected = [0, 90, 180, 270, 0, 90, 45, 135, 225, 315]
    assert np.allclose(cg.azimuths_deg(centres, [0, 0, 0]), expected, atol=1e-9)
    o = np.array([0.3, -0.5, -0.2])                                                    # about o, not about the origin
    assert np.allclose(cdiff(cg.azimuths_deg(centres + o, o), expected), 0.0, atol=1e-9)
    assert not np.allclose(cdiff(cg.azimuths_deg(centres + o, [0, 0, 0]), expected), 0.0, atol=1e-3)   # guard: the origin would give other azimuths


def test_azimuths_of_a_constructed_orbit_are_the_constructed_ones_in_0_360():
    ts = [float(t) for t in range(-725, 725, 7)] + [0.0, 360.0, -360.0, 720.0, 359.999999, -1e-9, 1e-9, 90.0, 180.0, 270.0]
    rows = orbit_rows(ts)
    o = cg.look_at_point(rows)
    az = cg.azimuths_deg(cg.camera_centres(rows), o)
    assert az.shape == (len(ts),)
    assert np.all(az >= 0.0) and np.all(az < 360.0)                                    # [0, 360)
    assert np.all(cdiff(az, np.mod(ts, 360.0)) < 1e-9)


@pytest.mark.parametrize("z", [1e-300, 1e-20, 1e-16, 5e-15, 1e-13])
def test_an_azimuth_a_hair_below_zero_is_reported_as_0_never_360(z):
    # rel . v0 = -z < 0, so atan2 is a tiny negative angle: a plain "mod 360" of it can round to exactly 360.0, which is outside [0, 360). (Pose noise decides the sign of such an angle
    # in the orbit test above, so this one feeds exact centres.)
    az = cg.azimuths_deg([[1.0, 0.0, z], [3.0, 5.0, z]], [0.0, 0.0, 0.0])
    assert az.shape == (2,) and np.all(az >= 0.0) and np.all(az < 360.0)
    assert np.all(cdiff(az, 0.0) < 1e-9)


def test_azimuth_does_not_depend_on_the_camera_height():
    heights = [-0.4, 0.0, 0.1, 0.2, 1.5]
    centres = np.array([orbit_position(33.3, height=h) for h in heights])
    assert np.all(cdiff(cg.azimuths_deg(centres, C0), 33.3) < 1e-9)


# ------------------------------------------------------------------------------------------------------------------------------ largest gap
@pytest.mark.parametrize("az,expected", [
    ([10, 20, 30, 40], 330.0),                       # the wrap-around gap is the largest
    ([100, 110, 120], 340.0),
    ([350, 355, 5, 10], 340.0),                      # unsorted, straddling 0
    ([0, 90], 270.0), ([0, 180], 180.0), ([10, 190], 180.0), ([350, 10], 340.0), ([0.0, 359.0], 359.0),
    ([45, 135, 225, 315], 90.0),
    ([100, 100], 360.0), ([100, 100, 100], 360.0),   # all frames at one azimuth: the empty arc is the whole circle
    ([123.4], 360.0), ([], 360.0),                   # fewer than two
])
def test_largest_gap_literals(az, expected):
    got = cg.largest_gap_deg(az)
    assert isinstance(got, float) and got == pytest.approx(expected, abs=1e-12)
    assert cg.largest_gap_deg(np.array(az, float)) == pytest.approx(expected, abs=1e-12)


@pytest.mark.parametrize("n", [3, 4, 7, 12, 36, 37])
@pytest.mark.parametrize("start", [0.0, 10.0, 123.4, 350.0])
def test_largest_gap_of_evenly_spaced_azimuths_is_the_spacing_in_any_order(n, start):
    delta = 360.0 / n
    az = (start + delta * np.arange(n)) % 360.0
    assert cg.largest_gap_deg(az) == pytest.approx(delta, abs=1e-9)
    assert cg.largest_gap_deg(az[::-1]) == pytest.approx(delta, abs=1e-9)
    assert cg.largest_gap_deg(np.random.default_rng(n).permutation(az)) == pytest.approx(delta, abs=1e-9)
    assert cg.largest_gap_deg(az[1:]) == pytest.approx(2 * delta, abs=1e-9)          # one frame removed: the gap across it, whether or not it straddles 0/360


def test_largest_gap_of_the_wrap_around_case_with_a_removed_frame_at_zero():
    az = [30.0 * k for k in range(1, 12)]                                              # 30, 60, ..., 330: the biggest gap is 330 -> 30 across zero
    assert cg.largest_gap_deg(az) == pytest.approx(60.0, abs=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ the sector
@pytest.mark.parametrize("a0,j,step,expected", [(10.0, 0, 60.0, 10.0), (10.0, 5, 60.0, 310.0), (100.0, 5, 60.0, 40.0), (350.0, 1, 90.0, 80.0), (0.0, 3, 90.0, 270.0), (359.5, 0, 60.0, 359.5)])
def test_sector_start_deg_is_a0_plus_j_step_in_0_360(a0, j, step, expected):
    got = cg.sector_start_deg(a0, j, step)
    assert 0.0 <= got < 360.0 and got == pytest.approx(expected, abs=1e-9)


def test_drop_mask_is_half_open_with_no_tolerance():
    az = [10, 70, 70.0000001, 69.9999999]
    got = cg.drop_mask(az, 10, 60)
    assert got.dtype == bool and got.shape == (4,)
    assert list(got) == [True, False, False, True]            # 10 dropped (at s), 70 kept (exactly s + G), 70.0000001 kept, 69.9999999 dropped
    # no tolerance at all: exact floats resolve a 1e-12 degree offset (the spacing of doubles near 60 is 7e-15)
    eps = 1e-12
    assert list(cg.drop_mask([70 - eps, 70 + eps, 10 - eps, 10 + eps], 10, 60)) == [True, False, False, True]


def test_drop_mask_wrap_around_sector():
    # [340, 400) = 340..360 and 0..40; -20 is 340 (start edge), 360 is 0, 400 is 40 (the END edge: kept)
    az = [339.999, 340, 350, 359.999, 0, 20, 39.999, 40, 40.001, 180, -20, 360, 400]
    expected = [False, True, True, True, True, True, True, False, False, False, True, True, False]
    assert list(cg.drop_mask(az, 340, 60)) == expected


def test_drop_mask_gap_larger_than_half_the_circle_and_empty_gap():
    az = [39.9, 40, 50, 99.9, 100, 200, 359.9]
    assert list(cg.drop_mask(az, 100, 300)) == [True, False, False, False, True, True, True]   # [100, 400) = 100..360 and 0..40
    assert not cg.drop_mask(az, 100, 0).any()                                                   # [s, s) is empty
    assert not cg.drop_mask([100.0], 100.0, 0.0).any()


# ------------------------------------------------------------------------------------------------------------------------------ subset(): against the oracles
@pytest.mark.parametrize("step,j,gap", CELL_PARAMS)
def test_subset_even_orbit_matches_the_oracle(step, j, gap):
    check_cell(EVEN_ROWS, A0, EVEN_REL, step, j, gap)


@pytest.mark.parametrize("step,j,gap", CELL_PARAMS)
def test_subset_uneven_shuffled_orbit_matches_the_oracle(step, j, gap):
    check_cell(UNEVEN_ROWS, UNEVEN_A0, UNEVEN_REL, step, j, gap)


@pytest.mark.parametrize("a0", [0.0, 137.25, 301.5, 359.0])
def test_subset_depends_on_the_azimuth_relative_to_row_0_only(a0):
    rows = orbit_rows([a0 + r for r in EVEN_REL])
    for step, j, gap in CELLS:
        check_cell(rows, a0, EVEN_REL, step, j, gap)


def test_sector_runs_in_the_direction_of_increasing_azimuth():
    rel = [0.0, 20.0, 340.0, 100.0, 200.0]                    # row 0 at a0; 20 degrees counter-clockwise of it; 20 degrees clockwise of it
    rows = orbit_rows([50.0 + r for r in rel])
    rec = cg.subset(rows, 60, 0, 60.0)
    assert rec["dropped"] == [0, 1] and rec["kept"] == [2, 3, 4]                         # [a0, a0 + 60): the frame at -20 is outside
    rec = cg.subset(rows, 60, 5, 60.0)                                                   # [a0 + 300, a0 + 360): the frame at -20 (= 340) is inside, row 0 (= 360) is not
    assert rec["dropped"] == [2] and rec["kept"] == [0, 1, 3, 4]


@pytest.mark.parametrize("rows,a0,rel", [(EVEN_ROWS, A0, EVEN_REL), (UNEVEN_ROWS, UNEVEN_A0, UNEVEN_REL)], ids=["even", "uneven"])
@pytest.mark.parametrize("gap", [1e-9, 0.5, 60, 90, 120, 150, 180, 270, 359.999])
@pytest.mark.parametrize("step", [60.0, 90.0])
def test_row_0_is_dropped_for_placement_0_for_any_positive_gap(rows, a0, rel, gap, step):
    rec = cg.subset(rows, gap, 0, step)
    assert 0 in rec["dropped"] and 0 not in rec["kept"]                                  # the sector starts exactly at row 0


def test_subset_with_gap_close_to_360_keeps_nothing_and_reports_gap_360():
    rec = cg.subset(EVEN_ROWS, 359.999, 0, 60.0)
    assert rec["kept"] == [] and rec["n_kept"] == 0 and rec["n_dropped"] == N_EVEN
    assert rec["actual_gap_deg"] == 360.0                                               # fewer than two kept frames


@pytest.mark.parametrize("rel", [[0.0, 10.0, 20.0, 30.0, 40.0, 50.0], [0.0, 10.0, 20.0, 30.0, 40.0, 100.0]], ids=["none-kept", "one-kept"])
def test_actual_gap_is_360_with_fewer_than_two_kept_frames(rel):
    rec = cg.subset(orbit_rows([75.0 + r for r in rel]), 60, 0, 60.0)
    assert rec["n_kept"] == len([r for r in rel if r >= 60.0]) and rec["n_kept"] < 2
    assert rec["actual_gap_deg"] == 360.0
    assert rec["full_gap_deg"] == pytest.approx(oracle_largest_gap([75.0 + r for r in rel]), abs=1e-9)


@pytest.mark.parametrize("rows,a0,rel", [(EVEN_ROWS, A0, EVEN_REL), (UNEVEN_ROWS, UNEVEN_A0, UNEVEN_REL)], ids=["even", "uneven"])
@pytest.mark.parametrize("step", [60.0, 90.0])
def test_gap_0_keeps_every_frame_with_one_placement(rows, a0, rel, step):
    n = len(rows)
    for gap in (0, 0.0):
        rec = cg.subset(rows, gap, 0, step)
        assert rec["kept"] == list(range(n)) and rec["dropped"] == [] and rec["n_kept"] == n and rec["n_dropped"] == 0
        assert rec["gap_deg"] == 0.0 and rec["n_frames"] == n
        assert rec["actual_gap_deg"] == pytest.approx(rec["full_gap_deg"], abs=1e-12)          # nothing removed: the kept frames' gap is the scan's own
        assert rec["full_gap_deg"] == pytest.approx(oracle_largest_gap([a0 + r for r in rel]), abs=1e-9)
        assert np.allclose(rec["centre"], C0, atol=1e-9) and rec["n_not_normal"] == 0
    for j in range(1, int(round(360.0 / step)) + 2):                                           # every placement but 0, including ones outside the step's range
        with pytest.raises(ValueError):
            cg.subset(rows, 0, j, step)


@pytest.mark.parametrize("gap", [-1, -0.001, -1e-9, 360, 360.0, 360.5, 400, 1e6])
def test_subset_rejects_a_gap_outside_0_360(gap):
    with pytest.raises(ValueError):
        cg.subset(EVEN_ROWS, gap, 0, 60.0)


@pytest.mark.parametrize("step,placement", [(60.0, -1), (60.0, 6), (60.0, 7), (60.0, 100), (90.0, -1), (90.0, 4), (90.0, 5)])
def test_subset_rejects_a_placement_outside_the_steps_range(step, placement):
    with pytest.raises(ValueError):
        cg.subset(EVEN_ROWS, 120, placement, step)
    assert cg.subset(EVEN_ROWS, 120, 3, 60.0)["placement"] == 3                          # 3 is valid for step 60 ...
    assert cg.subset(EVEN_ROWS, 120, 3, 90.0)["placement"] == 3                          # ... and for step 90 (0..3)


@pytest.mark.parametrize("rows,rel", [(EVEN_ROWS, EVEN_REL), (UNEVEN_ROWS, UNEVEN_REL)], ids=["even", "uneven"])
@pytest.mark.parametrize("step,n_place", [(60.0, 6), (90.0, 4)])
def test_at_gap_180_placements_j_and_j_plus_half_are_complementary_and_partition_the_frames(rows, rel, step, n_place):
    n = len(rows)
    for j in range(n_place // 2):
        a = cg.subset(rows, 180, j, step)
        b = cg.subset(rows, 180, j + n_place // 2, step)                                 # j + 3 (step 60), j + 2 (step 90)
        assert set(a["dropped"]).isdisjoint(b["dropped"]), j
        assert sorted(a["dropped"] + b["dropped"]) == list(range(n)), j
        assert a["kept"] == b["dropped"] and b["kept"] == a["dropped"], j
        assert a["n_dropped"] + b["n_dropped"] == n
        assert cdiff(b["sector_start_deg"], a["sector_start_deg"] + 180.0) < 1e-9        # the second sector is the first one rotated by half a turn


@pytest.mark.parametrize("step,j,gap", CELL_PARAMS)
def test_actual_gap_of_an_evenly_spaced_orbit_is_the_kept_frames_spacing_across_the_missing_run(step, j, gap):
    delta = 360.0 / N_EVEN
    rec = cg.subset(EVEN_ROWS, gap, j, step)
    assert rec["full_gap_deg"] == pytest.approx(delta, abs=1e-9)
    assert rec["actual_gap_deg"] == pytest.approx((rec["n_dropped"] + 1) * delta, abs=1e-9)   # the dropped run is contiguous, its neighbours are kept
    assert gap <= rec["actual_gap_deg"] < gap + 2 * delta                                    # 0.8.4: at least G, larger by less than the spacing at the two edges


def test_sectors_of_one_gap_are_rotations_of_each_other_by_multiples_of_the_step():
    for step, n_place in ((60.0, 6), (90.0, 4)):
        recs = [cg.subset(UNEVEN_ROWS, 120, j, step) for j in range(n_place)]
        for j, rec in enumerate(recs):
            assert cdiff(rec["sector_start_deg"], recs[0]["sector_start_deg"] + j * step) < 1e-9
            assert cdiff(rec["sector_end_deg"], rec["sector_start_deg"] + 120.0) < 1e-9
            assert sorted(rec["kept"] + rec["dropped"]) == list(range(len(UNEVEN_ROWS)))
        assert len({tuple(r["dropped"]) for r in recs}) == n_place                          # a rotation by the step moves the cut: no two placements drop the same frames here


def test_subset_record_is_plain_json_and_does_not_touch_the_rows():
    before = copy.deepcopy(UNEVEN_ROWS)
    rec = cg.subset(UNEVEN_ROWS, 150, 2, 60.0)
    assert UNEVEN_ROWS == before
    assert json.loads(json.dumps(rec)) == rec                                            # the marker file holds the record and is compared to it on a rerun
    rec0 = cg.subset(UNEVEN_ROWS, 0, 0, 60.0)
    assert json.loads(json.dumps(rec0)) == rec0


def test_edge_margin_is_the_distance_of_the_closest_frame_to_an_edge():
    # row 0 at a0; a frame 0.25 degrees inside the start edge of placement 1 (60), another 0.5 degrees before the end edge (60 + 90)
    rel = [0.0, 60.25, 149.5, 200.0, 300.0]
    rows = orbit_rows([10.0 + r for r in rel])
    rec = cg.subset(rows, 90, 1, 60.0)
    assert rec["dropped"] == [1, 2]
    assert rec["edge_margin_deg"] == pytest.approx(0.25, abs=1e-9)
    rec = cg.subset(rows, 90, 2, 60.0)                                                   # [120, 210): the frames at 149.5 and 200 are inside, 60.25 and 300 outside
    assert rec["dropped"] == [2, 3]
    assert rec["edge_margin_deg"] == pytest.approx(10.0, abs=1e-9)                       # the frame at 200 is 10 degrees inside the end edge 210; every other frame is further from both edges
    assert rec["edge_margin_deg"] == pytest.approx(oracle_edge_margin(rel, 2, 60.0, 90), abs=1e-9)


# ------------------------------------------------------------------------------------------------------------------------------ subset(): frames exactly on an edge
def test_row_0_exactly_on_an_edge_is_decided_exactly_on_the_ring_of_15_degree_frames():
    rows = orbit_rows(RING15_REL)                                                        # azimuths 0, 15, ..., 345
    end = cg.subset(rows, 60, 5, 60.0)                                                   # [300, 360): row 0 sits exactly at the END edge -> kept
    assert 0 in end["kept"] and 0 not in end["dropped"]
    assert all(k in end["dropped"] for k in (21, 22, 23))                                # 315, 330, 345: strictly inside
    assert all(k in end["kept"] for k in range(1, 20))                                   # 15 ... 285: strictly outside
    assert abs(end["n_dropped"] - 4) <= 1                                                # the frame at 300 sits at the START edge: decided by noise, count within one
    start = cg.subset(rows, 60, 0, 60.0)                                                 # [0, 60): row 0 sits exactly at the START edge -> dropped
    assert 0 in start["dropped"] and 0 not in start["kept"]
    assert all(k in start["dropped"] for k in (1, 2, 3))                                 # 15, 30, 45
    assert all(k in start["kept"] for k in range(5, 24))                                 # 75 ... 345
    assert abs(start["n_dropped"] - 4) <= 1                                              # the frame at 60 sits at the END edge: by noise


EPS = 1e-9                                  # degrees: four orders above the pose noise (about 6e-14), so the decisions below are not ambiguous, and far below any tolerance one might add


@pytest.mark.parametrize("step,j,gap,dropped,margin", [
    (60.0, 0, 60, [0, 1], 0.0),            # [0, 60): row 0 at the start edge; the frame EPS inside the end edge is dropped, the one EPS outside it is kept
    (60.0, 5, 60, [5], 0.0),               # [300, 360): the frame EPS inside the start edge is dropped, the one EPS before it is kept; row 0 is at the end edge: kept
    (60.0, 1, 60, [2], EPS),               # [60, 120): 60 + EPS dropped, 60 - EPS kept; the record keeps the margin EPS, so the near tie is visible
])
def test_no_tolerance_at_the_edges_a_frame_1e_minus_9_degrees_off_an_edge_goes_the_way_it_lies(step, j, gap, dropped, margin):
    rel = [0.0, 60.0 - EPS, 60.0 + EPS, 150.0, 300.0 - EPS, 300.0 + EPS, 240.0]
    a0 = 77.0
    rows = orbit_rows([a0 + r for r in rel])
    rec = check_cell(rows, a0, rel, step, j, gap)
    assert rec["dropped"] == dropped
    assert rec["edge_margin_deg"] == pytest.approx(margin, abs=1e-11)


@pytest.mark.parametrize("a0", [0.0, 15.0, 75.0, 210.0, 345.0])
@pytest.mark.parametrize("step,j,gap", CELL_PARAMS)
def test_ring_of_15_degree_frames_row_0_exact_other_edge_frames_ambiguous_by_one_each(a0, step, j, gap):
    rows = orbit_rows([a0 + r for r in RING15_REL])
    rec = cg.subset(rows, gap, j, step)
    start, end = j * step, j * step + gap
    on_edge = [k for k in range(1, 24) if RING15_REL[k] in (start % 360.0, end % 360.0)]
    exact = oracle_dropped(RING15_REL, j, step, gap)
    assert (0 in rec["dropped"]) == (0 in exact)                                          # row 0: exact, at an edge or not
    for k in range(1, 24):
        if k not in on_edge:
            assert (k in rec["dropped"]) == (k in exact), k                               # frames off the edges follow the half-open rule
    assert abs(rec["n_dropped"] - len(exact)) <= len(on_edge)                             # the frames on an edge may go either way, nothing else may
    assert sorted(rec["kept"] + rec["dropped"]) == list(range(24))


@pytest.mark.parametrize("step,j,gap", CELL_PARAMS)
def test_a_row_with_the_pose_of_row_0_is_decided_like_row_0(step, j, gap):
    rows = orbit_rows([75.0 + r for r in RING15_REL])
    rows.append(dict(rows[0], index=99))                                                  # position 24: exactly row 0's azimuth
    rec = cg.subset(rows, gap, j, step)
    expected = in_sector(0.0, j * step, gap)                                              # exact: the azimuth relative to row 0 is 0
    assert (0 in rec["dropped"]) == expected and (24 in rec["dropped"]) == expected


# ------------------------------------------------------------------------------------------------------------------------------ subset(): the orbit centre, tracking state, near-overhead frames
def test_explicit_centre_keeps_the_azimuths_of_a_thinned_list():
    rel = uneven_rel(48, seed=11)
    a0 = 211.7
    aim = np.random.default_rng(5).normal(0.0, 0.03, size=(len(rel), 3))                  # every camera aims a few cm off: the centre of a thinned list moves
    rows = orbit_rows([a0 + r for r in rel], aim=aim)
    o_full = cg.look_at_point(rows)
    rec_full = cg.subset(rows, 120, 2, 60.0)
    assert np.allclose(rec_full["centre"], o_full, atol=1e-12)
    thin = [rows[k] for k in rec_full["kept"]]
    assert 0 < len(thin) < len(rows)
    o_thin = cg.look_at_point(thin)
    assert np.linalg.norm(o_thin - o_full) > 1e-4                                         # guard: without the parameter the azimuths of the thinned list would be about another point
    rec_default = cg.subset(thin, 0, 0, 60.0)
    assert np.allclose(rec_default["centre"], o_thin, atol=1e-12)
    assert abs(rec_default["full_gap_deg"] - rec_full["actual_gap_deg"]) > 1e-6           # guard: the scenario discriminates
    rec_o = cg.subset(thin, 0, 0, 60.0, o=o_full)
    assert np.allclose(rec_o["centre"], o_full, atol=1e-12)
    assert rec_o["full_gap_deg"] == pytest.approx(rec_full["actual_gap_deg"], abs=1e-9)   # same azimuths -> the largest gap of the kept frames is the same
    az_full = oracle_azimuth(cg.camera_centres(rows), o_full)
    az_thin = az_full[rec_full["kept"]]
    assert cdiff(rec_o["a0_deg"], az_thin[0]) < 1e-9
    for gap, j in ((90, 3), (150, 1), (60, 5)):                                           # a further sector cut from the thinned list, about the full scan's centre
        rel_t = (az_thin - az_thin[0]) % 360.0
        rel_t[0] = 0.0
        edges = [j * 60.0, j * 60.0 + gap]
        assert min(float(cdiff(x, e)) for x in rel_t[1:] for e in edges) > 1e-6            # guard: no tie
        rec = cg.subset(thin, gap, j, 60.0, o=list(o_full))
        assert rec["dropped"] == oracle_dropped(rel_t, j, 60.0, gap)
        assert np.allclose(rec["centre"], o_full, atol=1e-12)


@pytest.mark.parametrize("step,j,gap", [(60.0, 1, 120), (60.0, 0, 90), (90.0, 2, 150), (60.0, 5, 60)])
def test_non_normal_frames_do_not_move_the_centre_are_counted_and_are_cut_by_azimuth_like_the_rest(step, j, gap):
    rel = [0.0] + [30.0 * k + 7.0 for k in range(1, 12)]                                 # clear of every edge
    a0 = 40.0
    states = ["normal"] * 12
    states[0], states[4], states[8] = "limited", "notAvailable", "limited"               # row 0 included: ARKit scans often start limited
    aim = np.zeros((12, 3))
    for k in (0, 4, 8):
        aim[k] = [0.4, -0.2, 0.3]                                                         # on the circle like the others, but aimed away: they would move the centre if they counted
    rows = orbit_rows([a0 + r for r in rel], aim=aim, states=states)
    assert np.allclose(cg.look_at_point(rows), C0, atol=1e-9)
    assert np.linalg.norm(cg.look_at_point([dict(r, trackingState="normal") for r in rows]) - C0) > 1e-3
    rec = check_cell(rows, a0, rel, step, j, gap, n_not_normal=3)
    assert sorted(rec["kept"] + rec["dropped"]) == list(range(12))                       # every row, normal or not, is kept or dropped


@pytest.mark.parametrize("step,j,gap", [(60.0, 1, 90), (60.0, 0, 120), (90.0, 1, 60), (60.0, 2, 150), (60.0, 4, 180)])
def test_near_overhead_frame_is_treated_like_every_other_frame(step, j, gap):
    rel = uneven_rel(30, seed=3)
    a0 = 100.0
    rows = orbit_rows([a0 + r for r in rel])
    t_over = a0 + 77.5
    a = np.radians(t_over)
    cam = C0 + np.array([2e-3 * np.cos(a), 1.5, -2e-3 * np.sin(a)])                       # 1.5 m above, 2 mm off the vertical axis through the centre, looking down at it
    rows.append(make_row(len(rows), pose_looking_at(cam, C0, up=[0, 0, -1])))
    rel = rel + [77.5]
    az = cg.azimuths_deg(cg.camera_centres(rows), cg.look_at_point(rows))
    assert cdiff(az[-1], t_over) < 1e-6
    check_cell(rows, a0, rel, step, j, gap)


@pytest.mark.parametrize("step,j,gap", [(60.0, 1, 60), (60.0, 2, 90), (60.0, 1, 150), (90.0, 1, 120), (90.0, 0, 60), (60.0, 0, 60)])
def test_a_sector_that_falls_into_a_hole_of_the_orbit_drops_nothing(step, j, gap):
    # 0.8.11 item 3: the missing sector can fall into an existing hole and drop nothing; the kept frames' gap is then the scan's own (>= G, since the sector lies in the hole)
    rel = [0.0, 11.0, 22.0, 41.0, 52.0, 262.0, 273.0, 284.0, 293.0, 311.0, 322.0, 341.0, 352.0]      # no frame in (52, 262): a hole of 210 degrees
    assert clearance_from_edges(rel) >= 0.5
    a0 = 17.0
    rows = orbit_rows([a0 + r for r in rel])
    rec = check_cell(rows, a0, rel, step, j, gap)
    if j * step > 52.0 and j * step + gap <= 262.0:                                                    # the sector lies inside the hole (52, 262)
        assert rec["dropped"] == [] and rec["kept"] == list(range(len(rel)))
        assert rec["actual_gap_deg"] == pytest.approx(210.0, abs=1e-9) and rec["actual_gap_deg"] >= gap
    else:
        assert rec["n_dropped"] > 0


# ------------------------------------------------------------------------------------------------------------------------------ simulated scans: the azimuth is about the ground-truth item (0.8.11 item 1)
ITEM_C = np.array([0.45, -0.52, 0.1])                                    # centre of a synthetic ground-truth item, away from where the cameras aim
ITEM_HALF = np.array([0.04, 0.02, 0.05])


def test_item_centre_from_gt_is_the_centre_of_the_items_bounding_box():
    one = {"scene_id": "s1", "items": [{"name": "kiwi", "bbox_arkit": [(ITEM_C - ITEM_HALF).tolist(), (ITEM_C + ITEM_HALF).tolist()]}]}
    c = cg.item_centre_from_gt(one)
    assert np.shape(c) == (3,) and np.allclose(c, ITEM_C, atol=1e-12)


def test_item_centre_from_gt_of_several_items_is_the_centre_of_the_union_box():
    # 0.8.11 speaks of "the ground-truth item's bounding box"; for several items the union box is the natural reading (the specification is silent on it)
    gt = {"items": [{"bbox_arkit": [[0.0, 0.0, 0.0], [0.2, 0.1, 0.1]]}, {"bbox_arkit": [[0.3, -0.05, 0.05], [0.5, 0.05, 0.4]]}]}
    assert np.allclose(cg.item_centre_from_gt(gt), [0.25, 0.025, 0.2], atol=1e-12)


@pytest.mark.parametrize("step,j,gap", [(90.0, 0, 120), (90.0, 1, 60), (90.0, 3, 150), (90.0, 2, 90), (90.0, 2, 180), (60.0, 4, 120)])
def test_subset_about_the_item_centre_when_the_cameras_do_not_aim_at_it(step, j, gap):
    rel = uneven_rel(40, seed=21)
    a0 = 305.0
    aim = np.random.default_rng(9).normal(0.0, 0.12, size=(len(rel), 3))   # T0-like: the cameras do not always aim at the item
    rows = orbit_rows([a0 + r for r in rel], aim=aim, centre=ITEM_C)       # on a circle about the item, so the azimuths about the item are the constructed ones
    gt = {"items": [{"bbox_arkit": [(ITEM_C - ITEM_HALF).tolist(), (ITEM_C + ITEM_HALF).tolist()]}]}
    o_item = cg.item_centre_from_gt(gt)
    assert np.linalg.norm(cg.look_at_point(rows) - ITEM_C) > 5e-3          # guard: the look-at point is another point
    check_cell(rows, a0, rel, step, j, gap, o=o_item, centre=ITEM_C)
    # about the look-at point (no `o`) row 0 has another azimuth and the sectors move: the parameter is what puts them about the item
    assert cdiff(cg.subset(rows, gap, j, step)["a0_deg"], a0) > 1e-3


# ------------------------------------------------------------------------------------------------------------------------------ the reported gap (0.8.4)
@pytest.mark.parametrize("why,expected", [
    ("292 views, azimuth gap 6 deg, sigma 2.3 mm", 6),
    ("largest azimuth gap 230 deg > 210", 230),
    ("forced", None),
    ("5 views < 8", None),
    ("depth noise estimate None outside (0.0003, 0.012)", None),
    (None, None),
    ("", None),
    ("12 views, azimuth gap 0 deg, sigma 1.0 mm", 0),            # 0 is a gap, not "none"
    ("360 views, azimuth gap 359 deg, sigma 0.5 mm", 359),
    ("largest azimuth gap 211 deg > 210", 211),
])
def test_parse_reported_gap(why, expected):
    got = cg.parse_reported_gap(why)
    if expected is None:
        assert got is None
    else:
        assert got == expected and isinstance(got, int) and not isinstance(got, bool)


# ------------------------------------------------------------------------------------------------------------------------------ constants and the grid
def test_constants_and_grid_of_the_specification():
    assert cg.GAPS_DEG == (60, 90, 120, 150, 180)
    assert cg.STEP_DEG == {"real": 60.0, "sim": 90.0}
    assert set(cg.LINK_DIRS) == set(SPEC_LINK_DIRS) and len(cg.LINK_DIRS) == 5
    assert isinstance(cg.MARK, str) and cg.MARK and "/" not in cg.MARK
    assert cg.MARK not in set(SPEC_LINK_DIRS) | {"frames.jsonl", "meta.json", "gt.json"}   # the marker must not collide with a scan file
    assert list(cg.placements("real")) == [0, 1, 2, 3, 4, 5] and len(cg.placements("real")) == 6
    assert list(cg.placements("sim")) == [0, 1, 2, 3] and len(cg.placements("sim")) == 4


@pytest.mark.parametrize("kind,n_place,n_pairs", [("real", 6, 31), ("sim", 4, 21)])
def test_grid_is_the_full_scan_then_every_gap_with_every_placement(kind, n_place, n_pairs):
    pairs = list(cg.grid(kind))
    assert len(pairs) == n_pairs == 1 + 5 * n_place
    assert pairs[0] == (0, 0) and len(set(pairs)) == len(pairs)
    assert set(pairs[1:]) == {(g, j) for g in SPEC_GAPS for j in range(n_place)}
    for g, j in pairs:                                                                    # every pair is a valid cell of its scan kind
        rec = cg.subset(EVEN_ROWS, g, j, cg.STEP_DEG[kind])
        assert (rec["n_dropped"] == 0) == (g == 0)


# ------------------------------------------------------------------------------------------------------------------------------ simulated scans: gt.json
SCAN_N = 12                                                              # the fake parent scan of the tests below: 12 frames
SCAN_A0 = 40.0
SCAN_REL = [0.0] + [30.0 * k + 7.0 for k in range(1, SCAN_N)]            # clear of every edge
SCAN_INDEX = [5 * i + 2 for i in range(SCAN_N)]                         # original 'index' values, deliberately not the positions


def _record(gap=120, placement=1):
    return cg.subset(orbit_rows([SCAN_A0 + r for r in SCAN_REL]), gap, placement, 60.0)


def test_gt_with_subset_without_a_parent_map_uses_the_kept_positions_and_sets_source_scan():
    rec = _record()
    parent = {"scene_id": "s1", "items": [{"name": "kiwi", "extra": {"nested": [1, 2]}}]}
    out = cg.gt_with_subset(parent, Path("/data/parent_scan"), rec["kept"], rec)
    assert out["gt_frame_map"] == rec["kept"]                                             # no map in the parent: identity composed with the kept positions
    assert out["views_subset"]["n"] == rec["n_kept"] and out["views_subset"]["indices"] == rec["kept"]
    assert out["views_subset"]["from"] == "/data/parent_scan"
    assert out["depth_sensor"]["source_scan"] == "/data/parent_scan"
    assert out["scene_id"] == "s1" and out["items"] == parent["items"]


def test_gt_with_subset_composes_the_parents_own_map_and_leaves_an_existing_source_scan():
    rec = _record()
    pmap = [7, 3, 9, 11, 0, 2, 5, 4, 8, 10, 1, 6]
    parent = {"scene_id": "s1", "items": [], "gt_frame_map": pmap, "depth_sensor": {"kind": "tof", "noise_mm": 1.5, "source_scan": "/data/original_scan"}}
    out = cg.gt_with_subset(parent, Path("/data/parent_scan"), rec["kept"], rec)
    assert out["gt_frame_map"] == [pmap[k] for k in rec["kept"]]
    assert out["depth_sensor"] == {"kind": "tof", "noise_mm": 1.5, "source_scan": "/data/original_scan"}
    assert out["views_subset"]["from"] == "/data/parent_scan" and out["views_subset"]["indices"] == rec["kept"]


def test_gt_with_subset_adds_source_scan_to_a_depth_sensor_that_has_none():
    rec = _record()
    parent = {"scene_id": "s1", "items": [], "depth_sensor": {"kind": "tof", "noise_mm": 1.5}}
    out = cg.gt_with_subset(parent, Path("/data/parent_scan"), rec["kept"], rec)
    assert out["depth_sensor"] == {"kind": "tof", "noise_mm": 1.5, "source_scan": "/data/parent_scan"}


def test_gt_with_subset_calls_are_independent_of_each_other():
    rec_a, rec_b = _record(), _record(90, 3)
    assert rec_a["kept"] != rec_b["kept"]
    pmap = [7, 3, 9, 11, 0, 2, 5, 4, 8, 10, 1, 6]
    parent = {"scene_id": "s1", "items": [], "gt_frame_map": pmap, "depth_sensor": {"kind": "tof"}}
    snapshot_before = copy.deepcopy(parent)
    a1 = cg.gt_with_subset(parent, Path("/p"), rec_a["kept"], rec_a)
    b1 = cg.gt_with_subset(parent, Path("/p"), rec_b["kept"], rec_b)                      # after a call for another cell: must not compose onto it
    assert parent == snapshot_before
    assert b1["gt_frame_map"] == [pmap[k] for k in rec_b["kept"]]
    assert b1 == cg.gt_with_subset(copy.deepcopy(snapshot_before), Path("/p"), rec_b["kept"], rec_b)
    assert a1 == cg.gt_with_subset(copy.deepcopy(snapshot_before), Path("/p"), rec_a["kept"], rec_a)


# ------------------------------------------------------------------------------------------------------------------------------ simulated scans: the subset directory
def scan_lines() -> list[str]:
    """12 frames.jsonl lines with deliberately odd text: other key order, other separators, tabs, trailing blanks (a copy must not re-serialise them)."""
    lines = []
    for i, row in enumerate(orbit_rows([SCAN_A0 + r for r in SCAN_REL])):
        row = dict(row, index=SCAN_INDEX[i])
        if i % 3 == 0:
            lines.append(json.dumps(row))
        elif i % 3 == 1:
            lines.append(json.dumps({"transform": row["transform"], "trackingState": row["trackingState"], "index": row["index"]}, separators=(",", ":")))
        else:
            lines.append('{ "index" :%d ,\t"trackingState" : "normal",  "transform" : %s }  ' % (row["index"], json.dumps(row["transform"], separators=(", ", ":"))))
    return lines


def build_scan(root: Path, gt=None, skip_dirs=(), blank_line_after=None, name="parent_scan") -> tuple[Path, list[str]]:
    src = root / name
    src.mkdir(parents=True)
    for d in SPEC_LINK_DIRS:
        if d in skip_dirs:
            continue
        (src / d).mkdir()
        for i in range(2):
            (src / d / f"{d}_{i}.bin").write_bytes(f"{d}:{i}".encode() * 3)
    lines = scan_lines()
    text = list(lines)
    if blank_line_after is not None:
        text.insert(blank_line_after + 1, "")
    (src / "frames.jsonl").write_text("\n".join(text) + "\n")
    (src / "meta.json").write_text(json.dumps({"savedFrames": SCAN_N, "device": "x"}))
    (src / "gt.json").write_text(json.dumps({"scene_id": "s1", "items": []} if gt is None else gt))
    return src, lines


def snapshot(root) -> dict:
    """The whole tree below `root` (links not followed): files with content, mtime and inode, directories with mtime and inode, links with their target."""
    root = Path(root)
    st = os.lstat(root)
    out = {".": ("dir", st.st_mtime_ns, st.st_ino)}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            p = Path(dirpath) / name
            st = os.lstat(p)
            rel = str(p.relative_to(root))
            if p.is_symlink():
                out[rel] = ("link", os.readlink(p))
            elif p.is_dir():
                out[rel] = ("dir", st.st_mtime_ns, st.st_ino)
            else:
                out[rel] = ("file", p.read_bytes(), st.st_mtime_ns, st.st_ino)
    return out


def covgaptmp_leftovers(root) -> list[str]:
    return [os.path.join(d, n) for d, dirs, files in os.walk(root) for n in dirs + files if n.endswith(".covgaptmp")]


def record_of(src: Path, gap, placement, step=60.0) -> dict:
    return cg.subset(cg.read_rows(src / "frames.jsonl"), gap, placement, step)


def test_make_subset_dir_builds_the_specified_layout(tmp_path):
    src, lines = build_scan(tmp_path)
    parent_before = snapshot(src)
    rec = record_of(src, 120, 1)
    assert 0 < rec["n_kept"] < SCAN_N
    out = tmp_path / "out"
    out.mkdir()
    dst = out / "s1_g120_p1"
    assert cg.make_subset_dir(str(src), str(dst), rec) is True                             # also accepts plain strings

    # frames.jsonl: exactly the kept lines, in order, unchanged (odd key order / spacing / trailing blanks), original index values kept
    got = (dst / "frames.jsonl").read_bytes()
    assert got == "".join(lines[k] + "\n" for k in rec["kept"]).encode()
    assert [json.loads(ln)["index"] for ln in got.decode().splitlines()] == [SCAN_INDEX[k] for k in rec["kept"]]
    # the per-frame directories are linked whole to the parent's
    for d in SPEC_LINK_DIRS:
        link = dst / d
        assert link.is_symlink() and link.resolve() == (src / d).resolve(), d
        assert sorted(p.name for p in link.iterdir()) == sorted(p.name for p in (src / d).iterdir())
        for p in (src / d).iterdir():
            assert (link / p.name).read_bytes() == p.read_bytes()
    # meta.json: savedFrames = the number kept, the rest as it was
    meta = json.loads((dst / "meta.json").read_text())
    assert meta["savedFrames"] == rec["n_kept"] and meta["device"] == "x"
    # gt.json: gt_frame_map, views_subset, depth_sensor.source_scan
    gt = json.loads((dst / "gt.json").read_text())
    assert gt["scene_id"] == "s1" and gt["items"] == []
    assert gt["gt_frame_map"] == rec["kept"]                                               # the parent has no map: identity composed with the kept positions
    vs = gt["views_subset"]
    assert vs["n"] == rec["n_kept"] and vs["from"] == str(src) and vs["indices"] == rec["kept"]
    assert gt["depth_sensor"]["source_scan"] == str(src)
    assert (dst / cg.MARK).is_file()
    assert covgaptmp_leftovers(tmp_path) == []
    assert snapshot(src) == parent_before                                                   # the parent scan is untouched, file by file


def test_make_subset_dir_composes_the_parents_gt_frame_map_and_keeps_its_source_scan(tmp_path):
    pmap = [7, 3, 9, 11, 0, 2, 5, 4, 8, 10, 1, 6]
    gt_parent = {"scene_id": "s1", "items": [], "gt_frame_map": pmap, "depth_sensor": {"kind": "tof", "source_scan": "/data/original_scan"}}
    src, _ = build_scan(tmp_path, gt=gt_parent)
    rec = record_of(src, 90, 3)
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, rec) is True
    gt = json.loads((dst / "gt.json").read_text())
    assert gt["gt_frame_map"] == [pmap[k] for k in rec["kept"]]
    assert gt["depth_sensor"] == {"kind": "tof", "source_scan": "/data/original_scan"}      # the parent had one: left alone
    assert gt["views_subset"]["indices"] == rec["kept"] and gt["views_subset"]["from"] == str(src)
    assert json.loads((src / "gt.json").read_text()) == gt_parent                           # the parent's own gt.json is not rewritten


def test_make_subset_dir_adds_source_scan_when_the_parents_depth_sensor_has_none(tmp_path):
    src, _ = build_scan(tmp_path, gt={"scene_id": "s1", "items": [], "depth_sensor": {"kind": "tof", "noise_mm": 1.5}})
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, record_of(src, 150, 0)) is True
    assert json.loads((dst / "gt.json").read_text())["depth_sensor"] == {"kind": "tof", "noise_mm": 1.5, "source_scan": str(src)}


def test_make_subset_dir_second_identical_call_returns_false_and_changes_nothing(tmp_path):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 120, 1)
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, rec) is True
    (dst / "sentinel.txt").write_text("a rebuild would remove this")
    before = snapshot(dst)
    assert cg.make_subset_dir(src, dst, rec) is False
    assert cg.make_subset_dir(src, dst, copy.deepcopy(rec)) is False                        # an equal record, not the same object
    assert snapshot(dst) == before                                                          # contents, mtimes and inodes
    assert (dst / "sentinel.txt").read_text() == "a rebuild would remove this"
    assert covgaptmp_leftovers(tmp_path) == []


def test_make_subset_dir_rebuilds_for_a_different_record_and_touches_nothing_of_the_parent(tmp_path):
    src, lines = build_scan(tmp_path)
    rec1, rec2 = record_of(src, 120, 1), record_of(src, 90, 3)
    assert rec1["kept"] != rec2["kept"]
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, rec1) is True
    parent_before = snapshot(src)
    assert cg.make_subset_dir(src, dst, rec2) is True                                       # rebuilt
    assert snapshot(src) == parent_before                                                   # every parent file and directory still there, unchanged
    for d in SPEC_LINK_DIRS:
        assert (src / d).is_dir() and len(list((src / d).iterdir())) == 2
        assert (dst / d).is_symlink() and (dst / d).resolve() == (src / d).resolve()
    assert (dst / "frames.jsonl").read_bytes() == "".join(lines[k] + "\n" for k in rec2["kept"]).encode()
    gt = json.loads((dst / "gt.json").read_text())
    assert gt["gt_frame_map"] == rec2["kept"] and gt["views_subset"]["indices"] == rec2["kept"]
    assert json.loads((dst / "meta.json").read_text())["savedFrames"] == rec2["n_kept"]
    assert covgaptmp_leftovers(tmp_path) == []
    assert cg.make_subset_dir(src, dst, rec2) is False                                      # and the new record is now the recorded one


def test_make_subset_dir_replaces_a_stale_temporary_directory_without_following_its_links(tmp_path):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 120, 1)
    dst = tmp_path / "out_scan"
    stale = tmp_path / "out_scan.covgaptmp"                                                 # what a crashed earlier run leaves behind
    stale.mkdir()
    (stale / "junk.txt").write_text("stale")
    os.symlink(src / "rgb", stale / "rgb")
    parent_before = snapshot(src)
    assert cg.make_subset_dir(src, dst, rec) is True
    assert covgaptmp_leftovers(tmp_path) == []
    assert not (dst / "junk.txt").exists()
    assert snapshot(src) == parent_before                                                   # the stale link was removed, not followed into the parent
    assert (dst / "rgb").resolve() == (src / "rgb").resolve()


def test_make_subset_dir_never_touches_a_destination_without_the_marker(tmp_path):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 120, 1)
    parent_before = snapshot(src)

    foreign = tmp_path / "foreign_dir"
    foreign.mkdir()
    (foreign / "precious.txt").write_text("keep me")
    before = snapshot(foreign)
    with pytest.raises(RuntimeError):
        cg.make_subset_dir(src, foreign, rec)
    assert snapshot(foreign) == before and (foreign / "precious.txt").read_text() == "keep me"

    with pytest.raises(RuntimeError):                                                       # the parent scan itself as the destination: the worst mistake
        cg.make_subset_dir(src, src, rec)
    assert snapshot(src) == parent_before

    link = tmp_path / "link_to_parent"
    link.symlink_to(src, target_is_directory=True)
    with pytest.raises(RuntimeError):
        cg.make_subset_dir(src, link, rec)
    assert link.is_symlink() and snapshot(src) == parent_before

    a_file = tmp_path / "plain_file"
    a_file.write_text("not a directory")
    with pytest.raises(RuntimeError):
        cg.make_subset_dir(src, a_file, rec)
    assert a_file.read_text() == "not a directory"
    assert covgaptmp_leftovers(tmp_path) == []


def test_make_subset_dir_rejects_a_record_for_another_number_of_frames(tmp_path):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 120, 1)
    parent_before = snapshot(src)
    dst = tmp_path / "out_scan"
    with pytest.raises(ValueError):
        cg.make_subset_dir(src, dst, dict(rec, n_frames=SCAN_N + 1))
    with pytest.raises(ValueError):
        cg.make_subset_dir(src, dst, dict(rec, n_frames=SCAN_N - 1))
    assert not dst.exists() and covgaptmp_leftovers(tmp_path) == []
    assert snapshot(src) == parent_before


def test_make_subset_dir_with_gap_0_copies_frames_jsonl_byte_for_byte(tmp_path):
    pmap = [7, 3, 9, 11, 0, 2, 5, 4, 8, 10, 1, 6]
    for name, gt in (("with_map", {"scene_id": "s1", "items": [], "gt_frame_map": pmap}), ("no_map", None)):
        src, _ = build_scan(tmp_path, gt=gt, name=name)
        rec = record_of(src, 0, 0)
        assert rec["n_kept"] == SCAN_N
        dst = tmp_path / f"out_{name}"
        assert cg.make_subset_dir(src, dst, rec) is True
        assert (dst / "frames.jsonl").read_bytes() == (src / "frames.jsonl").read_bytes()
        out_gt = json.loads((dst / "gt.json").read_text())
        assert out_gt["gt_frame_map"] == (pmap if gt else list(range(SCAN_N)))
        assert out_gt["views_subset"]["n"] == SCAN_N and out_gt["views_subset"]["indices"] == list(range(SCAN_N))
        assert json.loads((dst / "meta.json").read_text())["savedFrames"] == SCAN_N


def test_make_subset_dir_positions_are_rows_not_physical_lines(tmp_path):
    src, lines = build_scan(tmp_path, blank_line_after=3)                                   # a blank line between rows 3 and 4 of the file
    assert len((src / "frames.jsonl").read_text().splitlines()) == SCAN_N + 1
    rows = cg.read_rows(src / "frames.jsonl")
    assert len(rows) == SCAN_N and [r["index"] for r in rows] == SCAN_INDEX
    rec = cg.subset(rows, 120, 1, 60.0)
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, rec) is True
    got = (dst / "frames.jsonl").read_text().splitlines()
    assert got == [lines[k] for k in rec["kept"]]
    assert [json.loads(ln)["index"] for ln in got] == [SCAN_INDEX[k] for k in rec["kept"]]


def test_make_subset_dir_accepts_the_parents_lines_already_read(tmp_path):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 150, 2)
    a, b = tmp_path / "a_scan", tmp_path / "b_scan"
    assert cg.make_subset_dir(src, a, rec) is True
    assert cg.make_subset_dir(src, b, rec, src_lines=cg.read_lines(src / "frames.jsonl")) is True
    assert (a / "frames.jsonl").read_bytes() == (b / "frames.jsonl").read_bytes()
    for name in ("meta.json", "gt.json"):
        assert json.loads((a / name).read_text()) == json.loads((b / name).read_text())


def test_make_subset_dir_leaves_no_dangling_link_for_a_directory_the_parent_lacks(tmp_path):
    src, _ = build_scan(tmp_path, skip_dirs=("conf",))
    dst = tmp_path / "out_scan"
    assert cg.make_subset_dir(src, dst, record_of(src, 120, 1)) is True
    for d in SPEC_LINK_DIRS:
        assert not os.path.lexists(dst / d) or (dst / d).exists(), d                         # either no link or one that resolves
    for d in set(SPEC_LINK_DIRS) - {"conf"}:
        assert (dst / d).is_symlink() and (dst / d).resolve() == (src / d).resolve()


@pytest.mark.xfail(strict=True, reason="FINDING of this suite (not in the 0.8.5 text, which only says 'linked whole'): with a RELATIVE src the link targets are written relative "
                                       "(os.symlink(src / sub, ...)) and are resolved against the link's own directory, so all five links dangle and gt.json records a relative path. "
                                       "Latent: eval.covgap_sim_prep passes absolute /nfs/... paths. Remove this marker once make_subset_dir makes the target absolute.")
def test_make_subset_dir_links_resolve_when_the_paths_are_given_relative(tmp_path, monkeypatch):
    src, _ = build_scan(tmp_path)
    rec = record_of(src, 120, 1)
    (tmp_path / "out").mkdir()
    monkeypatch.chdir(tmp_path)
    assert cg.make_subset_dir("parent_scan", "out/sub", rec) is True
    for d in SPEC_LINK_DIRS:
        link = tmp_path / "out" / "sub" / d
        assert link.is_symlink() and link.exists() and link.resolve() == (src / d).resolve(), d
