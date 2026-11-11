"""Cluster-free tests of synth_learn.features on synthetic data.  Run:  cd pipeline; python -m pytest synth_learn/tests -q"""
import numpy as np

from foodscan.volume import Plane
from synth_learn import features as F

PLANE = Plane(np.array([0.0, 0.0, 1.0]), 0.0)          # table z = 0


def dome(r=0.03, h=0.02, n=20000, seed=0):
    """Points on a spherical-cap-ish dome (visible surface of a round item) at the origin."""
    rng = np.random.default_rng(seed)
    a = rng.uniform(0, 2 * np.pi, n)
    rr = r * np.sqrt(rng.uniform(0, 1, n))
    z = h * np.sqrt(np.clip(1 - (rr / r) ** 2, 0, 1)) + 0.0015
    return np.c_[rr * np.cos(a), rr * np.sin(a), z]


def test_compose_stack_matches_report_formula():
    c = F.compose_stack(10.0, 12.0, 2.0, "pieces", 5.0)
    assert c["v_r2_ml"] == 10.0 and c["v_r3_ml"] == 12.0 and c["v_stack_ml"] == 12.0 and c["gate_skip"] == 0
    c = F.compose_stack(None, 12.0, 2.0, "leaf", 5.0)                                  # carve declined -> auto volume; class gate skips the add
    assert c["v_r2_ml"] == 12.0 and c["v_stack_ml"] == 12.0 and c["gate_skip"] == 1 and c["v_stack_noclass_ml"] == 14.0
    c = F.compose_stack(10.0, 12.0, 2.0, "topping", 10.0)                              # sauce: footprint x 8.189 mm
    assert abs(c["v_stack_ml"] - 10.0 * 0.8189281643514171) < 1e-9


def test_shape_descriptors_dome():
    ip = dome()
    top, occ, obs, uv0 = F.topmap(ip, PLANE)
    d = F.shape_descriptors(top, occ, obs)
    assert abs(d["fp_area_cm2"] - np.pi * 3.0 ** 2) < 3.0
    assert 17 < d["h_max_mm"] < 23
    assert abs(d["plane_closed_ml"] / ((2 / 3) * np.pi * 0.03 ** 2 * 0.02 * 1e6 + np.pi * 9 * 0.15) - 1) < 0.15      # half-ellipsoid 37.7 mL + 1.5 mm offset
    assert d["surf_top_cm2"] > d["fp_area_cm2"] and d["fp_circularity"] > 0.6 and d["thin"] == 0
    assert 0.0 <= d["porosity"] <= 1.0


def test_view_coverage_overhead_cameras():
    ip = dome()
    top, occ, obs, uv0 = F.topmap(ip, PLANE)
    views = [(None, np.block([[np.eye(3), np.array([[0.3 * np.cos(a)], [0.3 * np.sin(a)], [0.3]])], [np.zeros((1, 3)), np.ones((1, 1))]]), None)
             for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
    f = F.view_coverage(top, occ, uv0, PLANE, views)
    assert f["n_views"] == 8 and f["top_seen_ge1"] > 0.95 and f["view_az_gap_deg"] < 50 and 30 < f["view_elev_mean"] < 60


def test_context_and_grid():
    a, b = dome(seed=1), dome(seed=2)
    b = b + np.array([0.05, 0.0, 0.0])                                                  # touching neighbour
    bg = np.c_[np.random.default_rng(3).uniform(-0.1, 0.1, (3000, 2)), np.full(3000, 0.006)]
    xyz = np.vstack([a, b, bg])
    lab = np.r_[np.full(len(a), 1), np.full(len(b), 2), np.zeros(len(bg), int)]
    sm = F.SceneMaps(xyz, lab, PLANE)
    c = F.context_features(sm, 1, {1: "pieces", 2: "topping"})
    assert c["n_neighbours"] == 1 and c["contact_cm2_topping"] > 0 and c["contact_cm2_pieces"] == 0 and c["topping_cover_frac"] > 0
    assert 0 <= c["frac_under_nbr"] <= 1 and abs(c["dish_obs_h_p95_mm"] - 6) < 0.5
    g = F.item_grid(sm, 1, None)
    assert g.shape == (len(F.GRID_CHANNELS), F.W, F.W) and g.dtype == np.float16
    assert g[0].sum() > 100 and g[6].sum() > 0 and np.isfinite(g.astype(float)).all()


def test_feature_columns_noclass():
    cols = ["scene_id", "item_id", "kind", "name", "v_stack_ml", "v_model_ml", "lbl_gt_ml", "chk_model_ml", "h_max_mm", "contact_cm2_pile"]
    assert F.feature_columns(cols, True) == ["v_stack_ml", "v_model_ml", "h_max_mm", "contact_cm2_pile"]
    assert F.feature_columns(cols, False) == ["v_model_ml", "h_max_mm"]
