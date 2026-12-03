import csv
import json

import numpy as np

from eval import surfbias_joint as J


def _rows(n=120, seed=0, rung="B"):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        gt = rng.uniform(25, 150)
        fp = gt ** (2 / 3) * rng.uniform(0.8, 1.2)
        ov = rng.choice([1.0, 1.0, 1.0, 2.0])                       # a quarter of the items are undercut
        V = gt * 1.1
        U = 0.08 * fp * 0.1 * 10 * 0.1 + (0.35 * V * (ov - 1.0) if ov > 1 else 0.0)   # unseen volume: footprint part + an undercut part
        stock = 0.08 * fp * 0.1
        hid = 0.8 * U
        far = 0.2 * U
        vf = gt + U - stock
        rows.append({"scene": f"s{i // 3}", "name": f"n{i % 12}", "id": i, "rung": rung, "gt_ml": gt, "v_final_ml": vf, "total_ml": vf - gt, "hidden_model": -stock, "hidden": hid, "far": far,
                     "footprint_surv_cm2": fp, "ft_v_ml": V, "ft_conv": 0.9, "ft_wedge_ml": 0.0, "ft_h_mm": 20.0, "ft_ov_ratio": ov, "ft_wfrac": 0.3, "ft_extrap_ml": 0.0, "ft_slope_kv": 0.0,
                     "v_frac40": 0.5, "v_minel": 30.0, "margin_mm": 2.0, "hf": {"fU_b3": 0.1, "fU_low": 0.05, "au_dn_cm2": 3.0}, "kind": "plate"})
    return rows


def test_overhang_feature_beats_stock_form_on_the_tail():
    rows = _rows()
    ps, pov = J.cv_pred(rows, "stock"), J.cv_pred(rows, "ov")
    ms, mo = J.metrics(rows, ps), J.metrics(rows, pov)
    assert mo["p90"] < ms["p90"] and mo["mean"] < ms["mean"]


def test_two_stage_runs_and_plane_rows_unchanged():
    rows = _rows()
    m = J.Model("two").fit(rows)
    p = m.predict(rows)
    assert p.shape == (len(rows),) and np.isfinite(p).all()
    rows[0]["path"] = "plane"
    v = J.v_with(rows, p)
    assert v[0] == rows[0]["v_final_ml"]


def test_main_end_to_end(tmp_path):
    for tag, seed in (("ng2", 0), ("f2", 1)):
        for rg in ("B", "P", "NP"):
            d = tmp_path / "out" / tag / rg / "set"
            d.mkdir(parents=True, exist_ok=True)
            by = {}
            for r in _rows(60, seed, rg):
                by.setdefault(r["scene"], []).append(dict(r, convexity=0.9, true_height_p95_mm=20))
            for sc, items in by.items():
                (d / f"{sc}.json").write_text(json.dumps({"scene": sc, "set": "set", "items": items}))
    with open(tmp_path / "far.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["masks", "rung", "scene", "item_id", "path", "c_cavity_dish", "c_cavity_open"])
        for r in _rows(60, 1, "B"):
            w.writerow(["gt", "B", r["scene"], r["id"], "carve", 0.5 * r["far"], 0.5 * r["far"]])
    J.main(["--runs", str(tmp_path / "out"), "--out", str(tmp_path / "o"), "--far-items", str(tmp_path / "far.csv"), "--boot", "50"])
    fz = json.loads((tmp_path / "o/joint_cv.json").read_text())
    assert fz["selected"] in J.MODELS and (tmp_path / "o/joint_dev.md").exists()
