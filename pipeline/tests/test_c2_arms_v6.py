"""Tests of the arm scorer's changes of the planner's DECISIONS_10 (2026-12-07): item 1 (a root whose replay record does not verify is a root whose replay did not complete, for that root only), item 6 (no root with a
replay: a clean record, exit 0), item 3 (the seal's per-root scene lists) and S13 beside every label, flag and ship decision of a root that proceeds with the fallback (3.7).  Development data only: the synthetic sealed layout of
test_c2_arms_cli."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import c2_arms as C  # noqa: E402
from eval import c2_threevol as C2TV  # noqa: E402
from eval import frozen_score as FS  # noqa: E402
from test_c2_arms_cli import B, PRIOR_PATH, World, build_all, quiet  # noqa: E402


@pytest.fixture(scope="module")
def world():
    return World()


def corrupt_rows(env, name):
    p = env["tvb"] / name / "rows.csv"
    p.write_text(p.read_text() + " ")                                                              # tv.sha256 no longer matches


def drop_exit_block(env, name, whole=False):
    tv = env["tvb"] / name
    m = json.loads((tv / "manifest.json").read_text())
    if whole:
        del m["sealed_mode"]                                                                       # a development replay's manifest
    else:
        m["sealed_mode"] = {"note": "a block without the exit decision"}
    (tv / "manifest.json").write_text(json.dumps(m))
    (tv / "tv.sha256").unlink()
    C2TV.write_record(tv)                                                                          # the record matches again: only the sealed_mode.exit problem is left


def score(env, tmp, **kw):
    return C.run_score(env["roots"], tmp / "id", tmp / "out", PRIOR_PATH, env["first"], env["hold"], B=B, n_seeds=1, log=quiet, **kw)


# ------------------------------------------------------------------------------------------------------------------------------ item 1: the replay record that does not verify
def test_split_unverified_replays_demotes_only_the_roots_whose_replay_record_fails_and_names_the_record(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    corrupt_rows(env, "rep2")
    drop_exit_block(env, "rep3")
    drop_exit_block(env, "v3b_nom", whole=True)
    roots, demoted = C.split_unverified_replays(env["roots"])
    assert sorted(demoted) == ["rep2", "rep3", "v3b_nom"] and list(demoted["rep2"]) == ["tv_sha256"] and list(demoted["rep3"]) == ["sealed_mode_exit"] and list(demoted["v3b_nom"]) == ["sealed_mode_exit"]
    assert "without the exit decision" in demoted["rep3"]["sealed_mode_exit"][0] and "no sealed_mode block" in demoted["v3b_nom"]["sealed_mode_exit"][0]
    for n in ("rep2", "rep3", "v3b_nom"):
        assert not any(k in roots[n] for k in ("tv_root", "tv_rows", "tv_manifest", "tv_record")) and roots[n]["replay_not_completed"] and roots[n]["score_dir"] == env["roots"][n]["score_dir"]
    assert roots["main"] == env["roots"]["main"] and "replay_not_completed" not in roots["main"] and "tv_rows" in env["roots"]["rep2"]     # the input is not changed
    assert sorted(C.split_unverified_replays(env["roots"], development_replay=True)[1]) == ["rep2", "rep3"]                        # a development replay's manifest (no block) is accepted with the option, a block without the exit decision never


def test_a_replay_record_that_does_not_verify_is_not_completed_for_that_root_only_with_the_consequences_of_8_4(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "v3b_high", "rep2", "rep3"])
    corrupt_rows(env, "rep2")
    drop_exit_block(env, "v3b_nom")
    corrupt_rows(env, "v3b_high")
    lines = []
    res = C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=lines.append)
    assert sorted(res) == ["main", "rep3"] and all(r["status"] == "PASSED" for r in res.values())
    text = "\n".join(lines)
    for n in ("rep2", "v3b_nom", "v3b_high"):
        assert f"identity {n}: the replay's record does not verify" in text and "did not complete" in text
    assert sorted(p.name for p in (tmp_path / "id").glob("*.json")) == ["identity_main.json", "identity_rep3.json"]
    s = score(env, tmp_path)
    assert s["roots"]["main"]["replay"] is True and s["hypotheses"]["H1"]["label"] != "NOT TESTED"                                    # main is scored
    ha5 = s["hypotheses"]["HA5"]
    assert ha5["label"] == "NOT TESTED" and ha5["p_used"] == 1.0 and "D6" in s["contrasts_missing"] and "D6t" in s["contrasts_missing"]
    assert [h for h in ("HA1", "HA2", "HA3", "HA4", "HA5") if "p_holm" in s["hypotheses"][h]] == ["HA1", "HA2", "HA3", "HA4", "HA5"]       # the Holm family stays five
    for arm in C.FLAG_ARMS:
        assert s["flags"][arm][2]["holds"] is True and s["flags"][arm][2]["evaluated"] is False and 2 in s["flags"][arm]["flagged"]
    assert s["sensitivity"]["S1"]["status"].startswith("missing") and s["ship"]["ships"] != "FROZEN-2"
    for n in ("rep2", "v3b_nom", "v3b_high"):
        r = s["roots"][n]
        assert r["replay"] is False and "its record does not verify" in r["not_scored"] and r["replay_not_completed"]
    assert "sensor_high" not in s["absolute"] and "R0" in s["absolute_chain_only_roots"]["sensor_high"] and "rep2" not in s["absolute"]


def test_a_main_whose_replay_record_does_not_verify_gives_a_summary_that_says_not_tested_and_scores_nothing_of_main(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"])
    corrupt_rows(env, "main")
    res = C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert sorted(res) == ["rep2", "rep3", "v3b_nom"]                                              # the other roots go through their stage 1
    s = score(env, tmp_path)
    for hid in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5"):
        assert s["hypotheses"][hid]["label"] == "NOT TESTED", hid
    for arm in C.FLAG_ARMS:
        for n in (1, 2, 3, 4):
            assert s["flags"][arm][n]["holds"] is True and s["flags"][arm][n]["evaluated"] is False
    assert s["ship"]["ships"] != "FROZEN-2" and "main" not in s["absolute"] and "R0" in s["absolute_chain_only_roots"]["main"]
    assert s["roots"]["main"]["replay"] is False and "its record does not verify" in s["roots"]["main"]["not_scored"]
    assert not (tmp_path / "out" / "joined" / "items_main.csv").exists() and (tmp_path / "out" / "summary_arms.json").is_file()
    assert "NOT TESTED" in (tmp_path / "out" / "summary_arms.md").read_text()


@pytest.mark.parametrize("name,no_replay", [("rep3", ("rep3",)), ("rep2", ())])
def test_the_chain_roots_own_record_rows_sha256_still_refuses_at_stage_1_for_every_root(tmp_path, world, name, no_replay):
    env = build_all(tmp_path, world, names=["main", "rep2", "rep3"], no_replay=no_replay)
    run = next((env["base"] / name / "runs").rglob("t002.json"))                                    # a root with and a root without a replay: the chain's own record is verified for both
    run.write_text(run.read_text() + " ")
    with pytest.raises(C.Refused, match=f"{name}: rows_sha256 does not verify"):
        C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert not (tmp_path / "id").exists()


def test_a_chain_roots_own_record_that_does_not_verify_is_no_replay_problem_and_still_refuses_when_it_is_the_only_root_with_a_replay(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2"], no_replay=("main",))
    run = next((env["base"] / "rep2" / "runs").rglob("t002.json"))
    run.write_text(run.read_text() + " ")
    roots, demoted = C.split_unverified_replays(env["roots"])                                      # the chain's own record is not read here: nothing is demoted
    assert demoted == {} and "tv_rows" in roots["rep2"] and "replay_not_completed" not in roots["rep2"]
    with pytest.raises(C.Refused, match="rep2: rows_sha256 does not verify"):                      # not a NO_REPLAY record with exit 0
        C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert not (tmp_path / "id").exists()


@pytest.mark.parametrize("field,value", [("status", "FALLBACK"), ("failing_plates", ["q001"]), ("plates_failing", 1)])
def test_score_refuses_a_stage_1_record_that_stage_1_recomputed_in_score_does_not_reproduce(tmp_path, world, field, value):
    env = build_all(tmp_path, world, names=["main"])
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    p = tmp_path / "id" / "identity_main.json"
    doc = json.loads(p.read_text())
    assert doc["record"][field] != value
    doc["record"][field] = value                                                                   # the record is no longer what stage 1 gives on these files
    p.write_text(json.dumps(doc))
    with pytest.raises(C.Refused, match="stage 1 of root main recomputed here differs from its identity record"):
        score(env, tmp_path)
    assert not (tmp_path / "out" / "summary_arms.json").exists()


# ------------------------------------------------------------------------------------------------------------------------------ item 6: no root with a replay
def test_no_root_with_a_replay_ends_cleanly_with_a_record_and_stage_2_says_not_tested(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "rep2"], no_replay=("main", "rep2"))
    assert C.NO_REPLAY_STATEMENT == "no root has a replay: the arithmetic arms are NOT TESTED"
    argv = ["identity", "--roots", str(env["roots_json"]), "--out", str(tmp_path / "id"), "--prior", str(PRIOR_PATH)]
    assert C.main(argv) == 0
    assert C.NO_REPLAY_STATEMENT in capsys.readouterr().out
    rec = json.loads((tmp_path / "id" / "NO_REPLAY.json").read_text())
    assert rec["statement"] == C.NO_REPLAY_STATEMENT and sorted(rec["roots"]) == ["main", "rep2"] and not list((tmp_path / "id").glob("identity_*.json"))
    assert rec["modules"]["prior_sha256"] == C.PRIOR_SHA256 and rec["roots"]["main"]["listed_without_replay"] is True
    assert C.main(argv) == 1                                                                       # a record is never overwritten
    capsys.readouterr()
    assert C.main(["score", "--roots", str(env["roots_json"]), "--identity", str(tmp_path / "id"), "--out", str(tmp_path / "out"), "--prior", str(PRIOR_PATH), "--first-test", str(env["first"]),
                   "--hold-list", str(env["hold"]), "--boot", "100", "--seeds", "1", "--deviation", "the gate's record was missing"]) == 0
    s = json.loads((tmp_path / "out" / "summary_arms.json").read_text())
    assert s["hypotheses"]["H1"]["label"] == "NOT TESTED" and s["roots"]["main"]["replay"] is False and s["stage1"] == {}
    assert s["deviations"] == [{"root": "all", "what": "the gate's record was missing"}] and "the gate's record was missing" in (tmp_path / "out" / "summary_arms.md").read_text()


def test_every_replay_record_failing_is_the_same_record_with_the_reasons_and_not_a_refusal(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2"])
    corrupt_rows(env, "main")
    drop_exit_block(env, "rep2")
    lines = []
    assert C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=lines.append) == {}
    rec = json.loads((tmp_path / "id" / "NO_REPLAY.json").read_text())
    assert rec["roots"]["main"]["listed_without_replay"] is False and "tv_sha256" in rec["roots"]["main"]["replay_not_completed"] and "sealed_mode_exit" in rec["roots"]["rep2"]["replay_not_completed"]
    assert lines[-1] == C.NO_REPLAY_STATEMENT


# ------------------------------------------------------------------------------------------------------------------------------ item 3: the seal's lists
def test_layout_takes_the_scene_list_of_each_root_from_the_seals_lists_directory(tmp_path, world, capsys):
    env = build_all(tmp_path, world, names=["main", "rep2", "rep3"])
    ld = tmp_path / "seal" / "lists"
    for r in ("main", "rep2"):
        (ld / r).mkdir(parents=True)
        (ld / r / "T2.txt").write_text(env["scene_list"].read_text())
        (ld / r / "T0.txt").write_text(env["scene_list"].read_text())
    spec = C.layout(env["base"], env["tvb"], lists_dir=ld)
    assert spec["main"]["scene_list"] == str(ld / "main" / "T2.txt") and spec["rep2"]["scene_list"] == str(ld / "rep2" / "T2.txt") and "scene_list" not in spec["rep3"]
    assert C.layout(env["base"], env["tvb"], lists_dir=ld, list_name="T0")["main"]["scene_list"] == str(ld / "main" / "T0.txt")
    assert C.layout(env["base"], env["tvb"], scene_list=env["scene_list"])["rep3"]["scene_list"] == str(env["scene_list"])                # the single list still works
    out = tmp_path / "r.json"
    assert C.main(["layout", "--base", str(env["base"]), "--tv-base", str(env["tvb"]), "--lists-dir", str(ld), "--out", str(out)]) == 0
    assert "no scene list found for: rep3" in capsys.readouterr().out and json.loads(out.read_text())["rep2"]["scene_list"] == str(ld / "rep2" / "T2.txt")
    (ld / "rep2" / "T2.txt").write_text("".join(env["scene_list"].read_text().splitlines(True)[:-1]))
    with pytest.raises(C.Refused, match="the scored scenes are not the listed scenes"):
        C.load_root("rep2", C.load_roots_file(out)["rep2"], verify=False)


def test_the_truth_of_the_joined_rows_is_read_safely_and_its_status_is_recorded(tmp_path, world):
    env = build_all(tmp_path, world, names=["main"])
    df, st = C.read_truth_safely(env["scene_list"], world.scenes)
    assert st == "read" and len(df) == 36 * 2 + 12
    assert C.read_truth_safely(None, world.scenes) == (None, "no scene list: the truth columns stay empty")
    plain = tmp_path / "plain.txt"
    plain.write_text("t000\nt001\n")
    assert C.read_truth_safely(plain, world.scenes)[0] is None and C.read_truth_safely(plain, world.scenes)[1].startswith("no scan directories")
    (tmp_path / "scans" / "t005" / "gt.json").unlink()
    df, st = C.read_truth_safely(env["scene_list"], world.scenes)
    assert df is None and st.startswith("not read (")                                               # a missing gt.json never stops the primary result


# ------------------------------------------------------------------------------------------------------------------------------ S13 beside the labels
def test_s13_is_beside_every_label_flag_and_ship_decision_of_a_root_on_the_fallback_per_root_with_k_above_0(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "v3b_nom", "rep2", "rep3"], break_plates={"main": 1, "rep2": 2, "v3b_nom": 1})        # n = 36: pass limit 0, fallback limit 3
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    s = score(env, tmp_path)
    mb, rb = s["stage1"]["main"]["failing_plates"], s["stage1"]["rep2"]["failing_plates"]
    assert len(mb) == 1 and len(rb) == 2 and s["stage1"]["main"]["status"] == "FALLBACK" and s["stage1"]["v3b_nom"]["status"] == "FALLBACK" and len(s["stage1"]["v3b_nom"]["failing_plates"]) == 1
    h = s["hypotheses"]
    for hid in ("H1", "HA1", "HA2", "HA3", "HA4"):
        assert set(h[hid]["s13"]) == {"main"} and h[hid]["s13"]["main"]["plates_left_out"] == mb and "label" in h[hid]["s13"]["main"], hid
    assert set(h["HA5"]["s13"]) == {"main", "rep2", "all"} and h["HA5"]["s13"]["rep2"]["plates_left_out"] == rb and h["HA5"]["s13"]["all"]["plates_left_out"] == sorted(set(mb) | set(rb))
    assert "s13" not in h["R6"] and set(h["H1"]["h1f"]["s13"]) == {"main"} and h["H1"]["h1f"]["s13"]["main"]["label"] in ("SUPPORTED-F", "NOT SHOWN-F")
    assert set(s["contrasts"]["D6t"]["s13"]) == {"main", "rep2", "all"} and "s13" not in s["contrasts"]["D6t_R0"]
    for arm in C.FLAG_ARMS:
        for n in (1, 3, 4):
            assert set(s["flags"][arm][n]["s13"]) == {"main"}, (arm, n)
        assert set(s["flags"][arm][2]["s13"]) == {"v3b_nom"}                                       # flag 2 reads the root v3b_nom (role sensor_nom)
    for arm in C.FLAG_ARMS:
        assert set(s["flags"][arm][5]["s13"]) == {"main"}, arm
    assert set(s["ship"]["s13"]) == {"main", "rep2", "v3b_nom", "all"} and set(s["ship"]["three_captures"]["s13"]) == {"main", "rep2", "all"} and "ships" in s["ship"]["s13"]["main"]
    # the numbers: H1's S13 is D1 on the joined rows of main without the failed plate, with the unchanged boot2 (and flag 1 is the same comparison)
    it = pd.read_csv(tmp_path / "out" / "joined" / "items_main.csv")
    it = it[~it["scene"].isin(mb)]
    ape = lambda col: 100 * np.abs(it[col] / it["V_g"] - 1)                                       # noqa: E731
    ref = FS.boot2(ape("V_T2_C1").to_numpy(), ape("V_R0").to_numpy(), it["scene"].to_numpy(object), np.median, B)
    got = h["H1"]["s13"]["main"]
    assert (got["point"], got["lo"], got["hi"], got["p"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"], ref["p"]), abs=1e-9)
    assert s["flags"]["T2_C1"][1]["s13"]["main"]["lo"] == got["lo"] and s["hypotheses"]["H1"]["label_printed"].endswith("with 1 plate on the fallback")
    pl = pd.read_csv(tmp_path / "out" / "joined" / "plates_main.csv")                               # HA4 (D5, the plate totals) without the failed plate
    pl = pl[~pl["scene"].isin(mb)]
    ref = FS.boot2(pl["E_T2_C1"].to_numpy(), pl["E_R0"].to_numpy(), pl["scene"].to_numpy(object), np.median, B)
    got4 = h["HA4"]["s13"]["main"]
    assert (got4["point"], got4["lo"], got4["hi"]) == pytest.approx((ref["point"], ref["lo"], ref["hi"]), abs=1e-9)
    assert "## S13: " in (tmp_path / "out" / "summary_arms.md").read_text() and s["truth_columns"] == {"main": "read"}
    assert h["HA5"]["label_printed"].endswith("with 1 plate on the fallback (main); with 2 plates on the fallback (rep2)")                  # a label that reads several roots names each root with its own k
    assert s["ship"]["ships_printed"].endswith("with 1 plate on the fallback (main); with 1 plate on the fallback (v3b_nom); with 2 plates on the fallback (rep2)")


def test_a_root_that_passes_stage_1_has_no_s13_beside_its_labels(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2", "rep3"])
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    s = score(env, tmp_path)
    assert not any("s13" in v for v in s["hypotheses"].values() if isinstance(v, dict)) and "s13" not in s["ship"] and "s13" not in s["contrasts"]["D6t"]
    assert "## S13: " not in (tmp_path / "out" / "summary_arms.md").read_text()


# ------------------------------------------------------------------------------------------------------------------------------ version 6: what stage 1's record says, the label text of C1
def test_the_identity_record_says_per_failed_id_which_comparison_failed(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2"], break_plates={"rep2": 1})
    C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    rec = json.loads((tmp_path / "id" / "identity_rep2.json").read_text())["record"]
    assert rec["status"] == "FALLBACK" and len(rec["failing_plates"]) == 1
    assert any("differs" in w for w in rec["failing_plate_reasons"][rec["failing_plates"][0]])
    assert rec["failing_item_reasons"] and all(len(x) == 3 and ("v_stock differs" in x[2] or "no replay row" in x[2]) for x in rec["failing_item_reasons"])
    assert [x[:2] for x in rec["failing_item_reasons"]] == rec["failing_items"] and rec["failing_plate_reasons"].keys() == set(rec["failing_plates"])


def test_the_c1_label_names_cv_and_the_plane_volume_where_the_carve_could_not_be_computed():
    txt = C.ARMS["C1"][1]
    assert "F(CV)" in txt and "plane volume" in txt and "F(v_carve)" not in txt


# ------------------------------------------------------------------------------------------------------------------------------ the planner's four rules of version 7
def test_a_row_of_a_failed_replay_cell_is_on_the_fallback_whatever_its_identity_pass_says(tmp_path, world):
    env = build_all(tmp_path, world, names=["main", "rep2"])
    p = env["tvb"] / "rep2" / "rows.csv"
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    df.loc[df.index[df["scene"] == "t004"][0], "cell_status"] = "failed"                           # identity_pass stays true
    df.to_csv(p, index=False)
    (env["tvb"] / "rep2" / "tv.sha256").unlink()
    C2TV.write_record(env["tvb"] / "rep2")
    res = C.run_identity(env["roots"], tmp_path / "id", PRIOR_PATH, log=quiet)
    assert res["main"]["status"] == "PASSED" and res["rep2"]["status"] == "FALLBACK" and res["rep2"]["failing_plates"] == ["t004"]


def test_rule_4_an_interval_that_touches_0_includes_0_in_the_labels():
    d = {"point": -1.0, "lo": -2.0, "hi": 0.0}
    assert not C.label_h1(d).startswith("SUPPORTED") and C.label_h1({**d, "hi": -1e-9}).startswith("SUPPORTED")
    assert C.label_upper({"hi": 0.0}) == "NOT SHOWN" and C.label_upper({"hi": -1e-9}) == "SUPPORTED"
