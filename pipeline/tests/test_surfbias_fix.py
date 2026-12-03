import numpy as np
import pytest

from eval import surfbias_fix as FX


def _rows(n=60, seed=0, k_top=0.08, z=0.1, s_shell=1.3):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        gt = rng.uniform(20, 200)
        a_up, a_lat, fp = gt ** (2 / 3) * rng.uniform(0.8, 1.2), gt ** (2 / 3) * rng.uniform(0.5, 1.5), gt ** (2 / 3) * rng.uniform(0.7, 1.0)
        shell = -0.05 * gt ** (2 / 3) * rng.uniform(0.5, 1.5)
        hid = -0.02 * fp
        # the stock volume carries an injected surface excess, a support error and a mis-scaled shell
        v = gt + k_top * a_up + 0.1 * z * fp + (s_shell - 1) * (-shell) + rng.normal(0, 0.005 * gt)
        rows.append({"scene": f"s{i // 3}", "name": "x", "gt_ml": gt, "v_final_ml": v, "surv_area_up_cm2": a_up, "surv_area_lat_cm2": a_lat,
                     "footprint_surv_cm2": fp, "shell": shell, "hidden_model": hid})
    return rows


def test_fit_recovers_constants():
    rows = _rows()
    th = FX.fit_theta(rows, ("k_top", "z", "s_shell"))
    assert th["s_shell"] == pytest.approx(1.3, abs=0.15)      # the surface and footprint features are collinear (both ~ V^(2/3)): judge the fit by its error
    assert FX.evaluate(rows, FX.apply(rows, th), 100)["ape"][0] < 1.5
    one = FX.fit_theta(_rows(z=0.0, s_shell=1.0), ("k_top",))
    assert one["k_top"] == pytest.approx(0.08, abs=0.01)


def test_apply_reduces_error_and_stock_is_identity():
    rows = _rows()
    th = FX.fit_theta(rows, FX.WHICH["surf_support"])
    ev = FX.evaluate(rows, FX.apply(rows, th), 100)
    ev0 = FX.evaluate(rows, FX.apply(rows, {}), 100)
    assert ev["ape"][0] < ev0["ape"][0]
    assert ev0["delta_ape"][0] == pytest.approx(0.0, abs=1e-9)
