"""The freeze of the second TEST event (eval.s3deasy_freeze, docs/S3D_EASY.md A3 and A3.w): the tie rule of A3 item 2 at its boundaries, its agreement with the scorer's rule (`voldial_score.pick` with the guards off) on
thousands of random score vectors, the mapping of T1 / T2 / T3 to the scorer's configuration names, the reading of the scorer's tables, the written freeze file, and that the doc carries the rule's code verbatim."""
from __future__ import annotations

import inspect
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_rows_synth as SR  # noqa: E402

from eval import s3deasy_freeze as FZ  # noqa: E402
from eval import s3deasy_score as SC  # noqa: E402
from eval import voldial_score as VS  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
NAMES = FZ.candidate_names()


def scores_with(**over: float) -> dict[str, float]:
    base = {n: 10.0 for n in NAMES}
    base.update(over)
    return base


class FakeM:
    """What `voldial_score.pick` reads of a Matrix: the configurations' changed constants, distance and plan order (0.9.10)."""
    def __init__(self):
        self.cfgs = [{"name": n, "changes": 1 if "|" not in n else 2, "dist": 0.0, "order": SC.PLAN[n]} for n in NAMES]


# ---------------------------------------------------------------------------------------------------------------- the names and the order
def test_the_16_names_are_the_scorers_in_plan_order():
    assert NAMES == SC.cand_names() and len(set(NAMES)) == 16
    assert sorted(NAMES, key=FZ.tie_key) == NAMES                                        # the tie order of A3 is the scorer's plan order: arms alone, then w = 0.75, 0.5, 0.25, each in the order S_ext, S_fuse, S_mid, S_hid
    assert [FZ.parse(n) for n in NAMES[:5]] == [("S_ext", None), ("S_fuse", None), ("S_mid", None), ("S_hid", None), ("S_ext", 0.75)]


@pytest.mark.parametrize("bad", ["S_raw", "f", "S_ext|w0.6", "S_ext|w", "S_ext|x", "plane|stock", "S_ext|w0.75|w0.5"])
def test_other_names_are_refused(bad):
    with pytest.raises(ValueError):
        FZ.parse(bad)


# ---------------------------------------------------------------------------------------------------------------- the rule at its boundaries
def test_a_clear_winner():
    r = FZ.t1_choice({**scores_with(), "S_mid|w0.5": 4.0})
    assert r["t1"] == "S_mid|w0.5" and r["lowest"] == "S_mid|w0.5" and r["tied"] == ["S_mid|w0.5"] and r["best_score"] == 4.0


def test_an_arm_alone_beats_a_blend_within_the_tolerance():
    r = FZ.t1_choice({**scores_with(), "S_hid|w0.75": 4.0, "S_fuse": 4.2})                # the blend is the lowest by 0.2; the pure arm is tied and goes first
    assert r["lowest"] == "S_hid|w0.75" and r["t1"] == "S_fuse" and r["tied"] == ["S_fuse", "S_hid|w0.75"]


def test_exactly_the_tolerance_is_a_tie_and_a_hair_more_is_not():
    assert FZ.t1_choice({**scores_with(), "S_ext|w0.25": 4.0, "S_hid": 4.3})["t1"] == "S_hid"          # 0.3 apart: tied, the pure arm wins
    assert FZ.t1_choice({**scores_with(), "S_ext|w0.25": 4.0, "S_hid": 4.3000001})["t1"] == "S_ext|w0.25"
    assert 4.1 + 0.3 < 4.4                                                                          # in binary 4.1 + 0.3 is 4.3999999999999995: the 1e-12 guard keeps the tie, as voldial_score.pick
    assert FZ.t1_choice({**scores_with(), "S_ext|w0.25": 4.1, "S_hid": 4.4})["t1"] == "S_hid"


def test_among_pure_arms_the_order_is_ext_fuse_mid_hid():
    for order in (("S_hid", "S_mid", "S_fuse", "S_ext"), ("S_mid", "S_fuse"), ("S_hid", "S_mid")):
        s = scores_with(**{a: 4.0 + 0.05 * i for i, a in enumerate(order)})
        assert FZ.t1_choice(s)["t1"] == sorted(order, key=FZ.ARMS.index)[0]


def test_among_blends_the_larger_w_then_the_arm_order():
    s = {**scores_with(), "S_hid|w0.25": 4.0, "S_mid|w0.5": 4.1, "S_fuse|w0.5": 4.2, "S_hid|w0.75": 4.25, "S_ext|w0.75": 4.3}
    assert FZ.t1_choice(s)["t1"] == "S_ext|w0.75"                                                  # no pure arm is within 0.3; w = 0.75 beats 0.5 and 0.25; S_ext first at w = 0.75
    s["S_ext|w0.75"] = 4.31
    assert FZ.t1_choice(s)["t1"] == "S_hid|w0.75"
    s["S_hid|w0.75"] = 4.31
    assert FZ.t1_choice(s)["t1"] == "S_fuse|w0.5"                                                  # w = 0.75 is out of the tolerance: the larger of the remaining w = 0.5, then the arm order


def test_missing_or_nonfinite_scores_stop_the_freeze():
    s = scores_with()
    del s["S_mid"]
    with pytest.raises(ValueError):
        FZ.t1_choice(s)
    with pytest.raises(ValueError):
        FZ.t1_choice({**scores_with(), "S_hid": float("nan")})
    with pytest.raises(ValueError):
        FZ.t1_choice({**scores_with(), "S_hid|w0.25": math.inf})


def test_the_rule_equals_the_scorers_rule_with_guards_off_on_random_scores():
    rng = np.random.default_rng(7)
    M = FakeM()
    allowed = np.ones(16, bool)
    n_tie = n_pure = 0
    for trial in range(4000):
        sc = np.round(rng.uniform(3.0, 3.0 + rng.choice([0.4, 1.0, 5.0]), 16), int(rng.choice([1, 2, 3])))
        want = M.cfgs[VS.pick(sc, M, allowed)]["name"]
        got = FZ.t1_choice(dict(zip(NAMES, map(float, sc))))
        assert got["t1"] == want, (trial, sc, got, want)
        n_tie += len(got["tied"]) > 1
        n_pure += "|" not in got["t1"]
    assert n_tie > 1500 and 300 < n_pure < 3700                                                    # the random draws exercise ties and both kinds of winner


# ---------------------------------------------------------------------------------------------------------------- the definitions
def test_definitions_of_the_three_arms():
    d = FZ.arm_definition("T1", "S_mid|w0.5", "x")
    assert d["scorer_name"] == "S_mid|w0.5" and d["arm"] == "S_mid" and d["blend_w_plane"] == 0.5 and d["fit_outputs_needed"] == ["S_fuse", "f"]
    assert "exp(0.5 * ln max(V_plane, 1) + 0.5 * ln max(S_mid, 1))" in d["formula"]
    d = FZ.arm_definition("T2", "S_hid", "x")
    assert d["blend_w_plane"] is None and d["formula"] == "V = S_hid" and d["fit_outputs_needed"] == ["S_hid"]


def test_the_groups_cover_the_eleven_test_categories_once():
    rows = [ln.split("\t") for ln in (REPO / "results/voldial/easy_split_v2.tsv").read_text().splitlines()[1:] if ln.strip()]
    test_cats = {r[0] for r in rows if r[3] == "TEST"}
    assert len(test_cats) == 11 and set(FZ.GROUP_I) | set(FZ.GROUP_II) == test_cats and not set(FZ.GROUP_I) & set(FZ.GROUP_II)
    assert len(FZ.GROUP_I) == 5 and len(FZ.GROUP_II) == 6


# ---------------------------------------------------------------------------------------------------------------- from the scorer's files to the freeze file
def run_scorer(tmp_path, err):
    rows = SR.make_rows(n_cat=8, per_cat=3, err=err)
    rows.to_csv(tmp_path / "rows.csv", index=False)
    assert SC.main(["--rows", str(tmp_path / "rows.csv"), "--out", str(tmp_path / "score"), "--B", "200"]) == 0
    return tmp_path / "score"


ERR = {"S_ext": lambda i, s, m: 0.09, "S_fuse": lambda i, s, m: 0.08, "S_mid": lambda i, s, m: 0.07, "S_hid": lambda i, s, m: 0.10}


def test_read_primary_and_the_written_freeze(tmp_path):
    sd = run_scorer(tmp_path, ERR)
    scores, meta = FZ.read_primary(sd / "tables.csv")
    assert sorted(scores) == sorted(NAMES) and meta["n_ip"] == meta["n_v3b"] == 24 and meta["n_categories"] == 8
    assert scores["S_mid"] == pytest.approx(7.0, abs=1e-6) and scores["S_hid"] == pytest.approx(10.0, abs=1e-6)         # the worse sensor's median of the dictated errors
    out = tmp_path / "frozen_s3d.json"
    assert FZ.main(["--score", str(sd), "--rows", str(tmp_path / "rows.csv"), "--a3-commit", "abc12345", "--out", str(out), "--date", "2026-12-05T10:00:00"]) == 0
    fz = json.loads(out.read_text())
    assert fz["frozen"] is True and fz["commit_a3"] == "abc12345" and fz["arms"]["T1"]["scorer_name"] in NAMES
    assert fz["arms"]["T2"]["scorer_name"] == "S_hid" and fz["arms"]["T3"]["scorer_name"] == "S_mid" and fz["arms"]["T2"]["blend_w_plane"] is None
    summ = json.loads((sd / "summary.json").read_text())
    assert fz["dev_scoring"]["scorer_insample_unguarded"] == summ["selection"]["gt/B/all46/all"]["insample_unguarded"] == fz["arms"]["T1"]["scorer_name"]
    assert fz["dev_scoring"]["agrees_with_scorer_pick"] is True and len(fz["dev_scoring"]["scores"]) == 16
    assert all(len(v["sha256"]) == 64 for v in fz["dev_scoring"]["files"].values())
    assert fz["views"]["K"] == 12 and fz["views"]["area_tiers_px"] == [8000, 2500, 1000, 400, 100] and fz["views"]["elevation_deg"] == [15.0, 80.0]
    assert fz["comparisons"]["paired_differences"] == ["T_k - C1", "T_k - C2", "T_k - R0"] and fz["comparisons"]["interval"]["B"] == 10000 and fz["comparisons"]["interval"]["seed"] == 20261206
    assert fz["statement"]["text"] == "T_k is better than the owner's blend on held-out foods"
    assert fz["groups"]["I_hollow_or_irregular"] == list(FZ.GROUP_I) and fz["groups"]["II_compact"] == list(FZ.GROUP_II)
    assert fz["references"]["file"] == "results/voldial/test/test_arm_volumes.csv" and {fz["references"][k]["column"] for k in ("C1", "C2", "R0")} == {"C1", "C2", "R0"}


def test_t1_equal_to_t2_gives_two_event_arms(tmp_path):
    sd = run_scorer(tmp_path, {**ERR, "S_hid": lambda i, s, m: 0.02})
    out = tmp_path / "f.json"
    assert FZ.main(["--score", str(sd), "--rows", str(tmp_path / "rows.csv"), "--a3-commit", "x", "--out", str(out), "--date", "d"]) == 0
    fz = json.loads(out.read_text())
    assert fz["arms"]["T1"]["scorer_name"] == "S_hid" and fz["event_arms"] == ["S_hid", "S_mid"] and fz["n_event_arms"] == 2 and fz["same_as"] == {"T1": ["T2"], "T2": ["T1"], "T3": []}
    assert fz["fit_outputs_needed"] == ["S_fuse", "f", "S_hid"]


def test_a_disagreement_with_the_scorers_pick_writes_nothing_unless_forced(tmp_path):
    sd = run_scorer(tmp_path, ERR)
    j = json.loads((sd / "summary.json").read_text())
    j["selection"]["gt/B/all46/all"]["insample_unguarded"] = "S_hid"
    (sd / "summary.json").write_text(json.dumps(j))
    out = tmp_path / "f.json"
    args = ["--score", str(sd), "--rows", str(tmp_path / "rows.csv"), "--a3-commit", "x", "--out", str(out), "--date", "d"]
    assert FZ.main(args) == 3 and not out.exists()
    assert FZ.main(args + ["--force"]) == 0 and json.loads(out.read_text())["dev_scoring"]["agrees_with_scorer_pick"] is False


def test_a_primary_context_without_the_16_candidates_is_refused(tmp_path):
    sd = run_scorer(tmp_path, ERR)
    import pandas as pd
    t = pd.read_csv(sd / "tables.csv")
    t[t["config"] != "S_mid"].to_csv(sd / "tables.csv", index=False)
    with pytest.raises(ValueError):
        FZ.read_primary(sd / "tables.csv")


# ---------------------------------------------------------------------------------------------------------------- the doc carries the rule
def test_the_doc_carries_the_rule_as_code():
    doc = (REPO / "docs/S3D_EASY.md").read_text()
    for fn in (FZ.tie_key, FZ.t1_choice):
        assert inspect.getsource(fn).strip() in doc, f"docs/S3D_EASY.md does not carry {fn.__name__} verbatim"
    assert "A3 (2026-12-05, planner;" in doc and "A3.w" in doc
