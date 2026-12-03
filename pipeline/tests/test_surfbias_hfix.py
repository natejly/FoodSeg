import numpy as np
import pytest

from eval import surfbias_hfix as H


def _rows(n=150, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        gt = rng.uniform(20, 150)
        fp = gt ** (2 / 3) * rng.uniform(0.8, 1.2)
        conv = rng.uniform(0.6, 1.0)
        V = gt * 1.1
        true_hidden = 0.12 * fp * 0.1 * 10 + 0.5 * V * (1 - conv) * 0.2          # footprint part + a concavity part
        stock = 0.12 * fp * 0.1
        sh = 0.02 * gt
        v_final = gt + true_hidden + 0.0 * sh - stock + 0.0
        rows.append({"scene": f"s{i // 2}", "name": f"n{i % 15}", "id": i, "gt_ml": gt, "v_final_ml": v_final, "total_ml": v_final - gt, "hidden_model": -stock, "shell": sh,
                     "footprint_surv_cm2": fp, "ft_v_ml": V, "ft_conv": conv, "ft_wedge_ml": 0.0, "ft_h_mm": 20.0, "ft_slope0": 0.0, "kind": "plate", "food_kind": "single"})
    return rows


def test_convexity_model_beats_stock_form_in_cv():
    rows = _rows()
    c0, c1 = H.cv_h(rows, "H0"), H.cv_h(rows, "Hc")
    assert c1["ape_median"] < c0["ape_median"] and c1["ape_median"] < 2.0


def test_plane_rows_untouched_and_components_sum():
    rows = _rows(20)
    rows[0]["path"] = "plane"
    th = H.fit_h(rows, "Hc")
    v = H.v_after(rows, th, "Hc")
    assert v[0] == pytest.approx(rows[0]["v_final_ml"])
    comp = H.component_after(rows, th, "Hc", ("off",))
    assert all(abs(c["shell"]) < 1e-12 for c in comp[1:]) and comp[0]["shell"] == rows[0]["shell"]


def test_folds_are_name_grouped():
    rows = _rows(60)
    for tr, te, _ in H.group_folds(rows, 5):
        assert not ({r["name"] for r in tr} & {r["name"] for r in te})


def test_fitrun_end_to_end(tmp_path):
    import json

    from eval import surfbias_fitrun as FR
    for tag, seed in (("ng", 0), ("f1", 1)):
        for rg in ("B", "P", "NP"):
            rows = _rows(60, seed)
            d = tmp_path / "out" / tag / rg / "set"
            d.mkdir(parents=True, exist_ok=True)
            by = {}
            for r in rows:
                by.setdefault(r["scene"], []).append(dict(r, convexity=0.9, true_height_p95_mm=20))
            for sc, items in by.items():
                (d / f"{sc}.json").write_text(json.dumps({"scene": sc, "set": "set", "items": items}))
    FR.main(["--runs", str(tmp_path / "out"), "--out", str(tmp_path / "fix"), "--boot", "50"])
    fz = json.loads((tmp_path / "fix/frozen.json").read_text())
    assert fz["H_model"] in H.H_MODELS and (tmp_path / "fix/dev_check.md").exists()
