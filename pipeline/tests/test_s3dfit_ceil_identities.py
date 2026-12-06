"""Tests of tools.s3dfit_ceil_identities (docs/S3D_FIT.md 0.12 (f), I3 to I5) on hand-made cell JSONs and synthetic round-1 budget rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3dfit_ceil_identities as ID  # noqa: E402

FPV = {"support": 0.5, "top": 0.2, "side": 0.1, "bottom_vis": 0.0, "hidden": 6.0, "neighbour": 0.0, "far": 1.5, "deep": 0.0}
FNV = {"hidden": 0.8, "far": 0.1}


def make(tmp_path, surv_shift=0.0, tight_shift=0.0):
    cells = tmp_path / "cells.tsv"
    cells.write_text("EASY_T0_ip_B_gt_stock\tEASY\t/x/s998001\tT0\tip\tB\tgt\t-\tstock\t1\tDEV\n")
    d = tmp_path / "ceil" / "cells" / "EASY_T0_ip_B_gt_stock"
    d.mkdir(parents=True)
    surv = 100.0
    rec = {"comps": {"surv_ml": surv + surv_shift, "registration": {"register_resid_mm": 1.1}, "identities": {"v_carve": 98.0, "hidden_ml": 4.0},
                     "TRUE": {"V_tight": surv - sum(FPV.values()) + tight_shift, "X_raw_ml": 9.0, "X_ml": 9.0, "V_close": 93.0}}}
    (d / "s998001.json").write_text(json.dumps(rec))
    row = {"split": "DEV", "scored": True, "n_gt": 1, "v_stock": 98.0, "true_vol_ml": 90.0, "category": "fruit", "masks": "gt", "rung": "B", "knob": "stock", "capture": "T0", "sensor": "ip", "scene": "s998001",
           "b2_survivors_ml": surv, "v_carve": 98.0, "b2_hidden_model": -4.0, "b2_hidden": 5.0, "b2_far": 1.0, **{f"b2_fp_{k}": v for k, v in FPV.items()}, "b2_fn_hidden": FNV["hidden"], "b2_fn_far": FNV["far"]}
    return cells, pd.DataFrame([row])


def test_the_identities_hold_on_consistent_numbers_and_the_differences_are_explained(tmp_path):
    cells, r1 = make(tmp_path)
    df, s = ID.build(tmp_path / "ceil", cells, r1)
    r = df.iloc[0]
    assert s["n_cells"] == 1 and s["n_without_round1_row"] == 0 and s["max_abs_surv_diff"] == 0.0 and s["max_abs_v_carve_diff"] == 0.0 and s["max_abs_hidden_ml_diff"] == 0.0
    assert r["vtight_diff"] == pytest.approx(0.0, abs=1e-12) and r["budget_vtight"] == pytest.approx(100.0 - 8.3)
    assert r["fp_unseen"] == pytest.approx(7.5) and r["u_signed"] == pytest.approx(6.0) and r["fn_unseen"] == pytest.approx(0.9) and r["fp_other"] == pytest.approx(0.8)
    assert r["x_minus_fp_unseen"] == pytest.approx(1.5) and r["x_minus_u"] == pytest.approx(3.0) and r["o_hid1"] == pytest.approx(98.0 + 4.0 - 6.0) and r["v_close_minus_o_hid1"] == pytest.approx(93.0 - 96.0)


def test_a_wrong_survivor_count_or_a_wrong_tight_volume_shows_up(tmp_path):
    for name in ("a", "b", "c"):
        (tmp_path / name).mkdir()
    cells, r1 = make(tmp_path / "a", surv_shift=0.01)
    assert ID.build(tmp_path / "a" / "ceil", cells, r1)[1]["max_abs_surv_diff"] == pytest.approx(0.01)
    cells, r1 = make(tmp_path / "b", tight_shift=0.9)
    assert ID.build(tmp_path / "b" / "ceil", cells, r1)[1]["vtight_diff_rel_true_max_abs"] == pytest.approx(0.9 / 90.0)
    cells, r1 = make(tmp_path / "c")
    r1.to_csv(tmp_path / "r1.csv", index=False)
    assert ID.main(["--ceil", str(tmp_path / "c" / "ceil"), "--cells", str(cells), "--r1", str(tmp_path / "r1.csv"), "--out", str(tmp_path / "o")]) == 0
    assert {p.name for p in (tmp_path / "o").iterdir()} == {"identities.csv", "identities.json"}
    r1_missing = r1[r1["sensor"] == "none"]
    assert ID.build(tmp_path / "c" / "ceil", cells, r1_missing)[0].iloc[0]["why"].startswith("0 round-1 rows")
