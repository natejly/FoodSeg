"""foodscan.hull_excess: exposure ray march, features on a toy hull, estimator formulas (small, deterministic)."""
import numpy as np
import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
from foodscan import hull_excess as H
from foodscan.volume import Plane

VOX = 0.002


def _grid(S):
    occ = S.any(2)
    ii, jj = np.nonzero(occ)
    nh = S.shape[2]
    cand = np.ones((len(ii), nh), bool)
    return (S[ii, jj].reshape(-1), cand, occ, ii, jj, nh, np.array([0.0, 0.0]), VOX)


def _views(n=12, elev=40.0, dist=0.5, centre=(0.02, 0.02, 0.01)):
    out = []
    for k in range(n):
        az, el = 2 * np.pi * k / n, np.radians(elev)
        T = np.eye(4)
        T[:3, 3] = np.array(centre) + dist * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        out.append((np.eye(3), T, None))
    return out


def _plane_xy():
    # basis() of the z-up plane: the (u, v) frame is what hull_features uses; z must be the height axis
    return Plane(np.array([0.0, 0.0, 1.0]), 0.0)


def test_box_is_exposed_and_features_are_sane():
    S = np.zeros((16, 16, 12), bool)
    S[3:13, 3:13, :8] = True
    f = H.hull_features(_grid(S), _plane_xy(), _views(), min_votes=2)
    assert f["ok"] == 1
    assert f["V_ml"] == pytest.approx(10 * 10 * 8 * VOX ** 3 * 1e6)
    assert 0.0 <= f["au_frac"] < 0.5          # a convex box on a table: the side and top faces are seen
    assert f["fU_tot"] > 0.5                  # but most voxels are interior (unobservable by definition)
    assert f["footprint_cm2"] == pytest.approx(10 * 10 * (VOX * 100) ** 2)
    assert f["contact_ratio"] == pytest.approx(1.0)


def test_voxel_under_a_ledge_needs_a_low_camera():
    S = np.zeros((14, 9, 16), bool)
    S[1:3, :, :5] = True                     # a pillar ...
    S[1:10, :, 5:8] = True                   # ... carrying a ledge that overhangs it towards +x
    band = np.zeros_like(S)
    band[2, 4, 1] = True                     # pillar voxel facing the space under the ledge
    far = 200.0
    steep = np.array([2.5 + far * np.cos(np.radians(60)), 4.5, 1.5 + far * np.sin(np.radians(60))])
    low = np.array([2.5 + far * np.cos(np.radians(20)), 4.5, 1.5 + far * np.sin(np.radians(20))])
    assert H.exposure(S, band, np.array([steep]))[0] == 0
    assert H.exposure(S, band, np.array([low]))[0] == 1


def test_exposure_counts_cameras_with_free_ray():
    S = np.zeros((9, 9, 9), bool)
    S[4, 4, 0] = True
    S[4, 4, 1] = True                        # a 2-voxel column
    band = np.zeros_like(S)
    band[4, 4, 0] = True                     # lower voxel: the upper one blocks the camera straight above, not the lateral one
    above = np.array([4.5, 4.5, 80.0])
    side = np.array([80.0, 4.5, 1.0])
    assert H.exposure(S, band, np.array([above, side]))[0] == 1


def test_excess_formulas():
    f = {"ok": 1, "G_ml": 6.0, "V_ml": 100.0, "footprint_cm2": 40.0, "fU_b2": 0.1}
    assert H.excess_ml("geom", f, 100.0) == pytest.approx(2.0)
    assert H.excess_ml("geom", {"ok": 0}, 100.0) == 0.0
    model = {"C": {"frac": {"feature": "fp_mm", "phi": 1.0}, "reg": {"cap": 0.3}}, "AC": {"frac": {"feature": "fp_mm", "phi": 2.0}, "reg": {"cap": 0.3}}}
    # fp_mm = 40 cm2 x 0.1 / 100 mL = 0.04 per mm: y = phi x 0.04 -> excess = carved (1 - 1 / (1 + y))
    assert H.excess_ml("frac", f, 100.0, False, model) == pytest.approx(100 * (1 - 1 / 1.04))
    assert H.excess_ml("frac", f, 100.0, True, model) == pytest.approx(100 * (1 - 1 / 1.08))
    f2 = dict(f, footprint_cm2=4000.0)       # huge footprint: capped at y = 0.3
    assert H.excess_ml("frac", f2, 100.0, False, model) == pytest.approx(100 * (1 - 1 / 1.3))


def test_shipped_artefact_loads_and_reg_runs():
    m = H.load_model()
    for k in ("AC", "C"):
        assert m[k]["frac"]["phi"] > 0 and len(m[k]["reg"]["coef"]) == len(m[k]["reg"]["features"])
    f = {"ok": 1, "G_ml": 0.0, "V_ml": 100.0, "footprint_cm2": 40.0, "aspect": 0.6, "contact_ratio": 0.8, "convexity": 0.9, "fullness": 0.7,
         "fU_b3": 0.3, "fU_low": 0.05, "au_frac": 0.2}
    x = H.excess_ml("reg", f, 100.0, True)
    assert 0.0 <= x <= 23.1                  # y is capped at 0.3
