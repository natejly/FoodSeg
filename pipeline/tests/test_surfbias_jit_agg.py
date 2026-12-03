import json

import numpy as np

from eval import surfbias_jit_agg as JA


def _write(root, tag, rung, shift, margin, n=30):
    rng = np.random.default_rng(3)
    d = root / tag / rung / "tdsim"
    d.mkdir(parents=True, exist_ok=True)
    for sc in range(10):
        items = []
        for i in range(3):
            gt = float(rng.uniform(30, 100))
            items.append({"id": i, "gt_ml": gt, "total_ml": gt * (shift + 0.01 * rng.standard_normal()), "path": "carve", "top": -1.0, "side": -1.0, "shell": 1.0, "hidden": 5.0,
                          "hidden_model": -5.0, "far": 2.0 * shift * 10})
        (d / f"s{sc}.json").write_text(json.dumps({"scene": f"s{sc}", "set": "tdsim", "items": items, "run": {"carve": {"sigma_mm": 2.0, "margin_mm": margin, "used": True}}}))


def test_sensor_report_gap_closed(tmp_path):
    root = tmp_path
    _write(root, "v", "B", 0.14, 5.0)
    _write(root, "v", "P", 0.03, 2.0)
    _write(root, "v_ja", "PJ", 0.05, 3.0)
    _write(root, "v_jb", "PJ", 0.09, 4.0)
    _write(root, "v_jc", "PJ", 0.07, 3.5)
    t, js = JA.sensor_report(root, "v", 100)
    gc = js["paired"]["PJ(b) 1.9 mm / 0.64 deg"]["gap_closed"]
    assert 0.4 < gc[0] < 0.75
    assert js["P"]["margin_mm"] == 2.0 and js["B"]["margin_mm"] == 5.0
    assert "gap of B - P closed" in t
