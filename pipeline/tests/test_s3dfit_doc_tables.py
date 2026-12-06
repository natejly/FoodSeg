"""Tests of tools.s3dfit_doc_tables (the tables of docs/S3D_FIT.md section 1 are rows of the committed CSVs, in the scorer's own format)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_s3dfit_ceil_score import synth_rows  # noqa: E402

from eval import s3dfit_ceil_score as SS  # noqa: E402
from tools import s3dfit_doc_tables as DT  # noqa: E402


def test_q_tables_are_the_scorers_rows_in_the_requested_order(tmp_path):
    t = SS.table(synth_rows(), "Q1", SS.Q1_ARMS, B=100)
    t.to_csv(tmp_path / "q1.csv", index=False)
    md = DT.q_table(pd.read_csv(tmp_path / "q1.csv"), "gt,B,all46,all", ["TRUE|V_close", "plane|stock"], DT.Q1_ORDER).splitlines()
    assert len(md) == 4 and md[2].startswith("| TRUE/V_close |") and md[3].startswith("| plane/stock |")
    r = t[(t["masks"] == "gt") & (t["rung"] == "B") & (t["set"] == "all46") & (t["pop"] == "all") & (t["config"] == "TRUE|V_close")].iloc[0]
    assert f"{r['median_ip']:.1f}" in md[2] and f"{r['score']:.1f}" in md[2]
    with pytest.raises(ValueError):
        DT.q_table(pd.read_csv(tmp_path / "q1.csv"), "gt,P,all46,all", None, DT.Q1_ORDER)
    assert DT.main(["q1", "--csv", str(tmp_path / "q1.csv"), "--context", "sam,B,without6,ge20", "--configs", "plane|stock,TRUE|V_tight"]) == 0


def test_the_generic_renderer_filters_and_formats():
    df = pd.DataFrame({"level": ["mesh", "item"], "quantity": ["iou", "iou"], "n": [48, 12], "median": [0.8765, 0.9123], "lo": [np.nan, 0.8512], "iou": [0.8765, 0.9123]})
    md = DT.generic(df, ["level=item"], ["level", "quantity", "n", "median", "lo", "iou"]).splitlines()
    assert len(md) == 3 and md[2] == "| item | iou | 12 | 0.9 | 0.9 | 0.912 |"                     # one decimal for the metrics, three for an IoU column
    assert len(DT.generic(df, [], ["level", "median"]).splitlines()) == 4 and "n/a" in DT.generic(df, ["level=mesh"], ["lo"])
    assert DT.fmt(float("nan")) == "n/a" and DT.fmt(1.26, 1) == "1.3" and DT.fmt(None) == "n/a"
