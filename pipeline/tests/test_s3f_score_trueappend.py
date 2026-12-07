"""docs/S3D_FIT.md A4.2 item 1 (i): appending the `TRUEfit-*` arms of run 1 to the rows of run 2 cannot change a candidate's row, the pick or the verdict of the frozen scorer (eval.s3f_score).  Shown here on the scorer's own
code path with SYNTHETIC rows (hand-made numbers, no real row): the scorer is run twice, with and without extra `TRUEfit-*` arms (and with and without a `truefit_rows.csv`), through `analyse` and through the command
line `main` the event uses (`eval.s3f_score_readouts score`, the scorer's own `main` with its last serialisation step made possible), and the candidate tables, the calibrated tables, the procedures, the pick and the verdict are
compared.  The extra arms are chosen to do damage if the scorer let them in: one scores 0 % (it would win every pick), one has no value on an item (it would drop the item from every context), two are plain.  The
mutants of tools.s3f_readouts_mutants show that this test sees both ways in."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3f_testkit as TK  # noqa: E402

from eval import s3f_score as S  # noqa: E402
from eval import s3f_score_readouts as RO  # noqa: E402

PURE = S.pure_names(True)
ERR = {"E0i|V_close|MED": 0.12, "R7|V_mesh|MED": 0.011, "R7|V_mesh|SIL": 0.05, "R8|V_mesh|MED": 0.02, "R8|V_close|MED": -0.09}              # hand-made signed errors; R7|V_mesh|MED is the best by more than 0.3 points
EXTRA_NAMES = ("TRUEfit-R7|V_mesh", "TRUEfit-R8|V_mesh", "TRUEfit-E0i|V_close", "TRUEfit-R7|V_close")
FINITE_EXTRA = {"TRUEfit-R7|V_mesh", "TRUEfit-E0i|V_close", "TRUEfit-R7|V_close"}


def arms(with_true_fit: bool):
    a = {n: (lambda true, i, s, e=ERR.get(n, 0.10): true * (1.0 + e)) for n in PURE}
    a["E0|v_ext|MED"] = lambda true, i, s: true * 1.3
    a["E0i|V_tight|MED"] = lambda true, i, s: true * 0.8
    if with_true_fit:
        a["TRUEfit-R7|V_mesh"] = lambda true, i, s: true                                                                  # exact: 0 % error, would win every pick
        a["TRUEfit-R8|V_mesh"] = lambda true, i, s: float("nan") if i == 3 else true * 1.2                                # no value on item 3: would drop the item from every context it is a requirement of
        a["TRUEfit-E0i|V_close"] = lambda true, i, s: true * 1.07
        a["TRUEfit-R7|V_close"] = lambda true, i, s: true * (0.95 if s == "ip" else 1.05)
    return a


def rows_of(with_true_fit: bool):
    a = arms(with_true_fit)
    return pd.concat([TK.make_rows(arms=a), TK.make_rows(arms=a, masks="sam")], ignore_index=True)


def drop_extra(t: pd.DataFrame) -> pd.DataFrame:
    return t[~t["config"].str.startswith("TRUEfit-")].reset_index(drop=True)


def test_the_scorer_selects_the_arms_it_scores_and_picks_among_from_the_candidate_list_alone():
    plain, withx = rows_of(False), rows_of(True)
    a, b = S.analyse(plain, True, B=200, tables=True), S.analyse(withx, True, B=200, tables=True)
    assert a["verdict"] == b["verdict"] and a["verdict"]["chosen_on_gt"] == "R7|V_mesh|MED"                              # the pick is the best hand-made arm, never the exact TRUEfit arm
    assert set(a["contexts"]) == set(b["contexts"]) and set(a["tables"]) == set(b["tables"]) and set(a["tables_calibrated"]) == set(b["tables_calibrated"]) and a.get("errors") == b.get("errors")
    for k in a["contexts"]:
        assert a["contexts"][k] == b["contexts"][k], k                                                                  # info (rows kept and dropped), the whole procedure (score, interval, chosen per fold), counts
    for k in a["tables"]:
        pd.testing.assert_frame_equal(a["tables"][k], drop_extra(b["tables"][k]), check_exact=True)                    # every candidate row, every reference row: bit for bit
        pd.testing.assert_frame_equal(a["tables_calibrated"][k], drop_extra(b["tables_calibrated"][k]), check_exact=True)
        extra = b["tables"][k][b["tables"][k]["config"].str.startswith("TRUEfit-")]
        assert set(extra["config"]) == FINITE_EXTRA and set(extra["kind"]) == {"oracle"}                                # in the tables as oracle rows (finite on every kept row); the arm with a missing value is not
        assert not extra["config"].isin(S.cand_names(True)).any()
    exact = b["tables"]["gt/B/all46/all"].set_index("config").loc["TRUEfit-R7|V_mesh"]
    assert exact["score"] == pytest.approx(0.0, abs=1e-9) and a["verdict"]["score"] > 1.0                               # the exact arm scores 0 but the procedure's score is that of the best candidate
    assert b["contexts"]["gt/B/all46/all"]["info"]["items_kept"] == b["contexts"]["gt/B/all46/all"]["info"]["items"] == 20      # item 3 is not dropped by the arm that lacks it


def test_the_command_line_of_the_event_gives_the_same_candidate_rows_pick_and_verdict_with_the_appended_arms(tmp_path):
    outs = {}
    for tag, wt in (("without", False), ("with", True)):
        d = tmp_path / f"in_{tag}"
        d.mkdir()
        rows_of(wt).to_csv(d / "fit_rows.csv", index=False)
        (d / "candidates.json").write_text(json.dumps(S.candidate_list(True)))
        if wt:
            tf = [{"masks": "gt", "rung": "B", "sensor": s, "scene": f"s99{i:04d}", "fit": f, "seed": sd, "h_ratio": 0.97, "h_true_mm": 40.0} for i in range(20) for s in ("ip", "v3b") for f in ("R7", "R8") for sd in range(3)]
            pd.DataFrame(tf).to_csv(d / "truefit_rows.csv", index=False)
        out = tmp_path / f"out_{tag}"
        assert RO.main(["score", "--rows", str(d), "--out", str(out), "--B", "200"]) == 0
        outs[tag] = out
    a, b = outs["without"], outs["with"]
    assert json.loads((a / "fit_verdict.json").read_text()) == json.loads((b / "fit_verdict.json").read_text())           # the verdict, the procedure of the primary context with its choice in every fold
    v = json.loads((b / "fit_verdict.json").read_text())
    assert v["verdict"]["label"] in ("CANDIDATE", "NULL", "WORSE") and v["verdict"]["chosen_on_gt"] == "R7|V_mesh|MED" and "tables_calibrated" not in v and "procedure_primary" in v
    pd.testing.assert_frame_equal(pd.read_csv(a / "fit_procedures.csv"), pd.read_csv(b / "fit_procedures.csv"), check_exact=True)
    names_a, names_b = sorted(p.name for p in a.glob("fit_table*.csv")), sorted(p.name for p in b.glob("fit_table*.csv"))
    assert names_a == names_b and len(names_a) == 16
    for n in names_a:
        ta, tb = pd.read_csv(a / n), pd.read_csv(b / n)
        pd.testing.assert_frame_equal(ta, tb[~tb["config"].str.startswith("TRUEfit-")].reset_index(drop=True), check_exact=True)
    assert not (a / "fit_height_readout.csv").exists() and (b / "fit_height_readout.csv").exists()                         # the height read-out is the only output that reads truefit_rows.csv
    h = pd.read_csv(b / "fit_height_readout.csv")
    assert set(h["quantity"]) == {"h_true_mm", "h_fit_mm", "diff_mm", "diff_pct"}


def test_the_serialisation_stand_in_leaves_everything_else_of_the_scorers_main_as_it_is(tmp_path, capsys):
    d = tmp_path / "in"
    d.mkdir()
    rows_of(False).to_csv(d / "fit_rows.csv", index=False)
    (d / "candidates.json").write_text(json.dumps(S.candidate_list(True)))
    original = S.json
    assert RO.main(["score", "--rows", str(d), "--out", str(tmp_path / "o"), "--B", "200"]) == 0
    assert S.json is original                                                                                           # the stand-in is removed after the call
    line = capsys.readouterr().out.strip().splitlines()[-1]
    assert line.startswith('{"label": ') and '"chosen_on_gt": "R7|V_mesh|MED"' in line                                  # the scorer's own printed verdict (the line is cut at 900 characters by the scorer)
    with pytest.raises(TypeError):                                                                                       # the cause: without the stand-in the scorer's main stops at the last step, after every table is written
        S.main(["score", "--rows", str(d), "--out", str(tmp_path / "o2"), "--B", "200"])
    assert (tmp_path / "o2" / "fit_procedures.csv").exists() and not (tmp_path / "o2" / "fit_verdict.json").exists()
    assert sorted(p.name for p in (tmp_path / "o").glob("fit_table*.csv")) == sorted(p.name for p in (tmp_path / "o2").glob("fit_table*.csv"))
    for n in ("fit_procedures.csv", "fit_table_gt_B_all46_all.csv"):
        pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "o" / n), pd.read_csv(tmp_path / "o2" / n), check_exact=True)       # the numbers are the scorer's either way
