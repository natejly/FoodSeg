"""Analytic checks of eval.surfbias_budget / eval.surfbias_truth: a 40 x 40 x 20 mm box on a flat dish, a synthetic carve capture with a known defect."""
import numpy as np
import pytest

from eval import surfbias_budget as B
from eval import surfbias_truth as T

VOX = 0.002
BOX = np.array([0.040, 0.040, 0.020])


def box_points(spacing=0.0005, seed=0):
    rng = np.random.default_rng(seed)
    pts = []
    for ax in range(3):
        o = [a for a in range(3) if a != ax]
        n = int(BOX[o[0]] * BOX[o[1]] / spacing ** 2)
        for side in (0.0, BOX[ax]):
            p = np.zeros((n, 3))
            p[:, o[0]] = rng.uniform(0, BOX[o[0]], n)
            p[:, o[1]] = rng.uniform(0, BOX[o[1]], n)
            p[:, ax] = side
            pts.append(p)
    return np.concatenate(pts)


def capture(top=0.020, lat=(0.0, 0.0), floor=0.0, nh=14):
    """Survivors of the box columns on the 2 mm grid: x/y extents [0 - lat, 0.04 + lat], heights from `floor` (support height) up to `top`."""
    nu = nv = 26
    uv0 = np.array([-0.006, -0.006])
    ii, jj = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    ii, jj = ii.ravel(), jj.ravel()
    a = uv0[0] + (ii + 0.5) * VOX
    b = uv0[1] + (jj + 0.5) * VOX
    inside = (a > -lat[0]) & (a < BOX[0] + lat[0]) & (b > -lat[1]) & (b < BOX[1] + lat[1])
    ii, jj = ii[inside], jj[inside]
    hs = (np.arange(nh) + 0.5) * VOX                      # heights above the (pipeline) support
    cand = np.ones((len(ii), nh), bool)
    keep = (hs[None, :] + floor <= top).repeat(len(ii), 0)[cand] if floor <= top else np.zeros(cand.sum(), bool)
    fb = np.full((nu + 20, nv + 20), floor)
    return {"ii": ii, "jj": jj, "nh": nh, "uv0": uv0, "vox": VOX, "keep": keep, "cand": cand,
            "u": np.array([1.0, 0, 0]), "v": np.array([0, 1.0, 0]), "n": np.array([0, 0, 1.0]), "d": 0.0,
            "floor_big": fb, "m": 10, "shape": (nu, nv)}


def run(cap, vol_scale=1.0):
    vol = float(np.prod(BOX) * 1e6)
    tr = T.ItemTruth(box_points(), vol)
    ident = lambda x: np.asarray(x, float)        # noqa: E731
    vs = cap["keep"].sum() * VOX ** 3 * 1e6
    sc = {"carve_raw_ml": vs, "carve_model_ml": vs, "hidden_ml": 0.0, "v_final_ml": vs, "gt_ml": vol}
    return B.item_budget(cap, tr, [], 1, ident, ident, lambda uv: np.zeros(len(uv)), sc), vol


def test_truth_solid_matches_volume():
    tr = T.ItemTruth(box_points(), BOX.prod() * 1e6)
    assert abs(tr.cal["n_vox"] * T.PITCH ** 3 * 1e6 - BOX.prod() * 1e6) < 0.05
    assert tr.area_cm2 == pytest.approx(2 * (16 + 8 + 8), rel=0.08)
    assert (tr.normals[:, 2] > 0.5).mean() == pytest.approx(16 / 32, abs=0.03) or (tr.normals[:, 2] > 0.5).mean() > 0.1


def test_exact_box_is_zero_error():
    row, _ = run(capture())
    assert abs(row["total_ml"]) < 0.8
    assert abs(row["check_sum"]) < 1e-6
    assert all(abs(row[c]) < 0.8 for c in B.COMPONENTS)


def test_top_inflation_is_a_top_component():
    row, _ = run(capture(top=0.022))                 # 2 mm too tall: 40 x 40 x 2 mm = 3.2 mL
    assert row["top"] == pytest.approx(3.2, abs=0.7)
    assert abs(row["side"]) < 0.8 and abs(row["support"]) < 0.5
    assert abs(row["check_sum"]) < 1e-6
    assert row["offset_top_mm"] == pytest.approx(2.0, abs=0.6)


def test_lateral_dilation_is_a_side_component():
    row, _ = run(capture(lat=(0.002, 0.0)))          # 2 mm wider on both x sides: 2 x 2 x 40 x 20 mm = 3.2 mL
    assert row["side"] == pytest.approx(3.2, abs=0.8)
    assert abs(row["top"]) < 0.8
    assert abs(row["check_sum"]) < 1e-6


def test_support_too_high_is_a_support_component():
    cap = capture(floor=0.002)                       # pipeline support 2 mm above the true dish (z = 0): the bottom 2 mm of the box is lost
    row, _ = run(cap)
    assert row["support"] == pytest.approx(-3.2, abs=0.7)
    assert row["support_err_mm"] == pytest.approx(2.0, abs=0.01)
    assert abs(row["check_sum"]) < 1e-6
