"""eval.surfbias_agg on rows produced by the budget code for synthetic boxes (no cluster data)."""
import json

import numpy as np
import pytest

from eval import surfbias_agg as AG
from tests.test_surfbias_budget import capture, run


def _rows(rung_top):
    rows = []
    for k, (top, lat) in enumerate([(0.020, 0.0), (0.022, 0.0), (0.022, 0.002), (0.024, 0.0)]):
        row, _ = run(capture(top=top, lat=(lat, 0.0)))
        row.update(scene=f"s{k // 2}", rung="B", kind="plate" if k % 2 else "bowl", convexity=0.9, true_height_p95_mm=19.0)
        rows.append(row)
    return rows


def test_boot_ci_and_table():
    rows = _rows(0)
    t = AG.table(rows, 200)
    assert t["n_items"] == 4 and t["n_scenes"] == 2
    assert t["top"]["ml"][0] > 0.5                         # the three inflated boxes
    assert t["signed_pct"][0] > 0
    assert abs(sum(t[c]["mean_pct"] for c in AG.ORDER) - np.mean([100 * r["total_ml"] / r["gt_ml"] for r in rows])) < 1e-6   # the budget sums to the mean total


def test_paired_and_strata(tmp_path):
    rows = _rows(0)
    rows2 = [dict(r, top=r["top"] - 1.0, total_ml=r["total_ml"] - 1.0, rung="P") for r in rows]
    p = AG.paired(rows, rows2, 100)
    assert p["total_ml"]["ml"][0] == pytest.approx(-1.0)
    st = AG.strata(rows)
    assert st["plate"].sum() == 2 and st["bowl"].sum() == 2


def test_main_roundtrip(tmp_path):
    rows = _rows(0)
    for r in ("B", "P"):
        for sc in ("s0", "s1"):
            d = tmp_path / "runs" / "stock" / r / "set"
            d.mkdir(parents=True, exist_ok=True)
            items = [x for x in rows if x["scene"] == sc]
            (d / f"{sc}.json").write_text(json.dumps({"scene": sc, "set": "set", "items": items}, default=float))
    AG.main(["--runs", str(tmp_path / "runs"), "--tag", "stock", "--rungs", "B,P", "--out", str(tmp_path / "out"), "--boot", "50"])
    assert (tmp_path / "out/budget.md").exists() and "rung B" in (tmp_path / "out/budget.md").read_text()
