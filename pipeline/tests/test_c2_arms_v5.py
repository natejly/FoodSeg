"""Tests of the version-5 readings of eval.c2_arms (DECISIONS_7 R1 to R18 and PREREG_V5_OBLIGATIONS_DELTA, track MAIN/confirm2).

Synthetic rows and synthetic roots only (the helpers of test_c2_arms.py and test_c2_arms_cli.py are loaded from their files); nothing of the second sealed set is read.  Each test names the reading
it pins; a reading that was already as decided has its test too, so that a mutant of it is killed."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import c2_arms as C  # noqa: E402
from eval import c2_threevol as C2TV  # noqa: E402


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


T1 = _load("c2arms_v5_helpers_unit", "test_c2_arms.py")
T2 = _load("c2arms_v5_helpers_cli", "test_c2_arms_cli.py")
PRIOR = C.load_prior(T2.PRIOR_PATH)
K = T1.kept


def _verdict(rows):
    return C.row_verdict(pd.DataFrame([dict(scene="s", **r) for r in rows]))


def test_r10_the_relative_tolerance_is_the_registered_one_with_no_absolute_floor():
    r = lambda a, b: bool(C.rel_equal(a, b))                                                                     # noqa: E731
    assert r(0.0, 0.0) and r(5.0, 5.0) and r(-3.0, -3.0)                                                        # two equal values pass, also 0 and 0
    assert not r(1e-13, 5e-13)                                                                                   # no absolute floor: the relative difference is 0.8
    assert r(1000.0, 1000.0 * (1 + 9e-7)) and not r(1000.0, 1000.0 * (1 + 1.1e-6))
    assert r(1000.0, 1000.0010000005) and r(1000.0010000005, 1000.0)                                             # the larger of the two values sets the tolerance, symmetric
    assert not r(np.inf, np.inf) and not r(np.nan, np.nan) and not r(1.0, np.nan)
    assert C.rel_equal(np.array([1.0, 2.0, 0.0]), np.array([1.0, 2.1, 0.0])).tolist() == [True, False, True]


def test_r1_r2_the_identity_verdict_of_a_row_and_of_an_a1_row():
    v = _verdict([
        K(1, vs=5.0, vc=9.0, vp=np.nan, ve=0.0, path="carve"),                          # 0 A1 on the carve path, v_stock != v_carve: passes, no equality is asked there
        K(2, vs=5.0, vc=np.nan, vp=np.nan, ve=0.0, path="carve"),                       # 1 A1 with v_carve not finite: passes (version 7, rule 2: handled as in CV)
        K(3, vs=0.0, vc=9.0, vp=np.nan, ve=0.0, path="plane"),                          # 2 A1 on the plane path, v_stock = v_env = 0: passes (0 and 0)
        K(4, vs=1e-3, vc=9.0, vp=np.nan, ve=0.0, path="plane"),                         # 3 A1 on the plane path, v_stock != v_env: fails
        K(5, vs=7.0, vc=9.0, vp=np.nan, ve=0.0, path="carve", cell_status="failed"),    # 4 A1, cell status not ok
        K(6, vs=7.0, vc=9.0, vp=np.nan, ve=0.0, path="carve", row_status="failed"),     # 5 A1, row status not ok
        K(7, vs=7.0, vc=9.0, vp=np.nan, ve=0.0, path="carve", inputs_ok=False),         # 6 A1, inputs not ok
        K(8, vs=7.0, vc=9.0, vp=np.nan, ve=0.0, path="carve", identity_conflict=True),  # 7 A1, a conflict
        K(9, vs=7.0, vc=np.nan, vp=8.0, ve=8.0, path="plane", carve_available=False),   # 8 ordinary row whose carve could not be computed: passes on identity_pass
        K(10, vs=7.0, vc=9.0, vp=8.0, ve=8.0, path="whatever"),                         # 9 the gate path is no part of the verdict
        K(11, vs=7.0, vc=9.0, vp=8.0, ve=8.0, path="plane", identity_pass=False),       # 10 the replay's own flag fails
        K(12, vs=np.nan, vc=9.0, vp=8.0, ve=8.0),                                       # 11 v_stock not finite
        K(13, vs=7.0, vc=9.0, vp=np.nan, ve=3.0),                                       # 12 empty plane volume with an envelope above 0: not covered by A1
        K(14, vs=7.0, vc=9.0, vp=8.0, ve=8.0, path="plane", cell_status="failed"),      # 13 version 7, rule 1: a row of a failed replay cell never passes, whatever identity_pass says
        K(15, vs=7.0, vc=9.0, vp=8.0, ve=8.0, path="plane", row_status="failed"),      # 14 the same for the row status
        K(16, vs=np.nan, vc=9.0, vp=np.nan, ve=0.0, path="carve")])                     # 15 an A1 row needs a finite v_stock (version 7, obligations delta section 2)
    assert v["id_pass"].tolist() == [True, True, True, False, False, False, False, False, True, True, False, False, False, False, False, False]
    assert v["a1"].tolist()[:8] == [True] * 8 and v["a1"].tolist()[8:15] == [False] * 7 and v["a1"].tolist()[15] is True and "not finite" in v.loc[15, "id_why"]
    assert "v_env" in v.loc[3, "id_why"] and v.loc[1, "id_why"] == "" and "not covered" in v.loc[12, "id_why"] and "status" in v.loc[13, "id_why"] and "status" in v.loc[14, "id_why"]
    assert bool(v.loc[1, "carve_substituted"]) and v.loc[1, "v_carve_used"] == v.loc[1, "v_plane_used"]      # the carve that could not be computed becomes the plane volume (CV)
    row = pd.DataFrame([dict(scene="s", **K(1, vs=5.0, vc=9.0, vp=np.nan, ve=0.0, path="carve"))])
    assert "cell_identity_ok" not in row.columns and bool(C.row_verdict(row)["id_pass"].iloc[0])             # cell_identity_ok is not read


def test_r12_the_carve_that_could_not_be_computed_is_the_plane_volume_in_cv_and_in_the_blend():
    v = _verdict([K(1, vs=7.0, vc=9.0, vp=8.0, ve=8.0), K(2, vs=7.0, vc=np.nan, vp=8.0, ve=8.0, carve_available=False),
                  K(3, vs=7.0, vc=9.0, vp=8.0, ve=8.0, carve_available=False), K(4, vs=7.0, vc=np.nan, vp=8.0, ve=8.0, carve_available=True),
                  K(5, vs=5.0, vc=9.0, vp=np.nan, ve=0.0, path="carve")])
    assert v["carve_substituted"].tolist() == [False, True, True, True, False] and v["v_carve_used"].tolist() == [9.0, 8.0, 8.0, 8.0, 9.0]

    def mut(t):
        t.loc[t["chain_item_id"] == 2, ["carve_available", "v_carve"]] = [False, np.nan]
        t.loc[t["chain_item_id"] == 3, "carve_available"] = False                                              # a carve value is there, but the carve is flagged unavailable
    items, scenes, tv = T1._one_plate_root(mutate=mut)
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.facts["fallback_found_items"] == 0 and j.facts["carve_substituted_rows"] == 2 and j.facts["carve_substituted_served"] == 2 and j.facts["carve_substituted_found"] == 2
    it = C.stage2_arms(j, PRIOR).items.set_index("gid")
    assert [it.loc[g, "V_CV"] for g in (1, 2, 3)] == [11.0, 22.0, 32.0]                                         # CV := the plane volume where the carve could not be computed
    assert it.loc[2, "V_C1"] == pytest.approx(22.0) and it.loc[3, "V_C1"] == pytest.approx(32.0)                # the blend of the plane volume with itself
    assert it.loc[1, "V_C1"] == pytest.approx(float(np.exp(0.75 * np.log(12.0) + 0.25 * np.log(11.0))))


def test_r13_a_chain_cell_is_crashed_unless_its_status_is_ok_or_infra_rerun_ok():
    plates = [("a", "ok", [K(1, vs=50.0)], [(1, 50.0, 1)]), ("b", "infra_rerun_ok", [K(1, vs=50.0)], [(1, 50.0, 1)]), ("c", "timeout", [], [(1, 50.0, None)]),
              ("d", "pipeline_failure", [], [(1, 50.0, None)]), ("e", "infra_failure", [], [(1, 50.0, None)])]
    items, scenes, tv = T1.build(plates)
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.facts["crashed_plates"] == ["c", "d", "e"] and j.facts["fallback_plates"] == []                      # a crashed plate has no kept item and passes stage 1


def test_r8_r11_r16_a_plate_with_fewer_rows_counts_as_failed_n_of_the_bands_and_the_published_median():
    items, scenes, tv = T1._one_plate_root(drop_row=2)
    j = C.stage1_join("syn", items, scenes, tv)
    rec = C.identity_record(j, T1.published_of(items, scenes))
    assert rec["plates_failing"] == 1 and rec["failing_plates"] == ["q000"] and j.plates["fallback"].tolist() == [True]       # R8
    items, scenes, tv = T1._one_plate_root(n_plates=36)
    extra = pd.concat([scenes] + [scenes.iloc[[0]].assign(scene=f"u{i:03d}") for i in range(14)], ignore_index=True)           # 14 plates without a scored item
    j = C.stage1_join("syn", items, extra, tv)
    pub = T1.published_of(items, scenes)
    rec = C.identity_record(j, pub)
    assert rec["plates"] == 36 and (rec["limit_pass"], rec["limit_fallback"]) == (0, 3) and j.facts["plates_without_scored_item"] == [f"u{i:03d}" for i in range(14)]   # R11: n = 36, not 50
    assert rec["status"] == C.ST_PASS and rec["r0_median"]["equal"]
    pub["absolute"][C.ARM_NAME]["median_ape"] = [rec["r0_median"]["recomputed"], 99.0]
    rec2 = C.identity_record(j, pub)
    assert rec2["r0_median"]["published"] == rec["r0_median"]["recomputed"] and rec2["r0_median"]["equal"]                      # R16: the first value of the list
    pub["absolute"][C.ARM_NAME]["median_ape"] = [rec["r0_median"]["recomputed"] + 1e-6, rec["r0_median"]["recomputed"]]
    assert not C.identity_record(j, pub)["r0_median"]["equal"] and C.identity_record(j, pub)["status"] == C.ST_NOT_TESTED


def test_stage_1_compares_the_replays_number_with_the_run_files_volume_for_a_kept_item_that_is_no_row():
    w = T2.World()
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        env = T2.build_all(Path(td), w, names=["main"])
        rd = C.load_root("main", env["roots"]["main"], verify=False)
        runs = C.read_run_tables(env["roots"]["main"]["runs_dir"])[0]
        assert C.stage1_join("main", rd.items, rd.scenes, rd.tv, runs).facts["fallback_plates"] == []
        gravy = (runs["scene"] == "t002") & (runs["item"] == 3)
        assert gravy.sum() == 1
        runs2 = runs.copy()
        for col in ("volume_pipeline_ml", "volume_ml"):
            runs2.loc[gravy, col] = runs2.loc[gravy, col] * (1 + 1e-5)                                           # the run file's volume of the extra differs from the replay's v_stock
        j = C.stage1_join("main", rd.items, rd.scenes, rd.tv, runs2)
        assert j.facts["fallback_plates"] == ["t002"] and j.plates.set_index("scene").loc["t002", "plate_failed"] == False       # noqa: E712  (the total is fine, the item is not served)
        # path K divides by R0: the denominator of eval.fullplates_kcal (the kept table's v_stock) is the published volume, never the replay's
        tv2 = rd.tv.copy()
        tv2["v_stock"] = tv2["v_stock"] * (1 + 2e-9)                                                             # within 1e-6 relative of R0, but not equal to it
        j3 = C.stage2_arms(C.stage1_join("main", rd.items, rd.scenes, tv2, runs), PRIOR)
        kept = C.build_kept(j3, runs)
        rows = kept[(kept["is_row"] == 1) & kept["served"]]
        assert len(rows) > 10 and (rows["v_stock"].to_numpy() == rows["V_hat"].to_numpy()).all() and (rows["V_R0"].to_numpy() == rows["V_hat"].to_numpy()).all()
        assert np.allclose(rows["tv_v_stock"].to_numpy(), rows["v_stock"].to_numpy() * (1 + 2e-9), rtol=1e-12, atol=0) and (rows["tv_v_stock"].to_numpy() != rows["v_stock"].to_numpy()).all()
        pl = j3.plates[~j3.plates["fallback"]]
        assert len(pl) > 10 and np.allclose(pl["T_R0"].to_numpy(), pl["published_total"].to_numpy(), rtol=1e-12, atol=0)       # the plate total of R0 is the published one, not the replay's sum
        non = kept[(kept["is_row"] == 0) & kept["served"]]
        pipe = np.where(np.isfinite(non["volume_pipeline_ml"]), non["volume_pipeline_ml"], non["volume_ml"])
        assert len(non) > 5 and (non["v_stock"].to_numpy() == pipe).all()


def test_7_1b_the_pair_sentences_are_the_registered_words_of_version_5():
    head = "On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-4.20, -1.10])"
    h1 = {"lo": -4.2, "hi": -1.1, "label": "SUPPORTED"}
    p = C.h1_pair(h1, {"lo": -5.0, "hi": -0.5, "label": "SUPPORTED-F"})
    assert p["sentence"] == head + "; the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0 ([-5.00, -0.50])."
    assert p["line"] == "families as units: [-5.00, -0.50], H1-F: SUPPORTED-F" and p["disagree_about_0"] is False
    tail = head + ". Whether it carries over to food families outside these 27 is not shown: with families as the unit the interval is [{}] and does not lie wholly below 0."
    for lf, uf in ((-2.0, 0.3), (0.2, 3.0), (-1.0, 0.0)):                                                       # includes 0, wholly above 0, upper end exactly 0: the one clause
        q = C.h1_pair(h1, {"lo": lf, "hi": uf, "label": "NOT SHOWN-F"})
        assert q["sentence"] == tail.format(f"{lf:.2f}, {uf:.2f}") and q["disagree_about_0"] is True
    assert C.h1_pair({"lo": -4.2, "hi": -1.1, "label": "NOT SUPPORTED"}, {"lo": -5.0, "hi": -0.5, "label": "SUPPORTED-F"})["sentence"] is None


def test_version_5_words_for_k_plates_on_the_fallback_and_the_names_of_the_first_tests_hypotheses():
    assert [C.plates_on_fallback(k) for k in (0, 1, 2, 20)] == ["0 plates on the fallback", "1 plate on the fallback", "2 plates on the fallback", "20 plates on the fallback"]
    rep = C.replication({"hypotheses": {}}, {"hypotheses": {}})
    assert [rep[r]["first_test_name"] for r in ("R1", "R2", "R3", "R4", "R5")] == ["FH1", "FH2", "FH3a", "FH4", "FH5"] and rep["R3"]["first_test_id"] == "H3a"
    h = {"label": "SUPPORTED", "point": -3.0, "lo": -5.0, "hi": -1.0, "p": 0.01, "p_holm": 0.02}
    rep = C.replication({"hypotheses": {k: dict(h) for k in ("H1", "H2", "H3a", "H4", "H5")}}, {"hypotheses": {k: dict(h) for k in ("H1", "H2", "H3a", "H4", "H5")}})
    assert rep["R3"]["first_test_name"] == "FH3a" and rep["R1"]["first_test_name"] == "FH1" and rep["R3"]["same_label"] is True


def test_main_without_a_replay_is_not_tested_and_d6t_of_r0_needs_only_the_published_rows_of_the_repeats(tmp_path):
    w = T2.World()
    env = T2.build_all(tmp_path / "a", w, names=["main", "v3b_nom", "rep2", "rep3"], no_replay=("main",))
    res = C.run_identity(env["roots"], tmp_path / "ida", T2.PRIOR_PATH, log=T2.quiet)
    assert set(res) == {"v3b_nom", "rep2", "rep3"}                                                               # the root without a replay has no stage 1
    s = C.run_score(env["roots"], tmp_path / "ida", tmp_path / "outa", T2.PRIOR_PATH, env["first"], env["hold"], B=T2.B, n_seeds=1, log=T2.quiet)
    h = s["hypotheses"]
    assert all(h[k]["label"] == "NOT TESTED" for k in ("H1", "HA1", "HA2", "HA3", "HA4", "HA5")) and h["H1"]["h1f"]["label"] == "NOT TESTED" and "replay not completed" in s["roots"]["main"]["not_scored"]
    assert s["ship"]["ships"] == "not decided" and "D6t_R0" in s["contrasts"] and "D9" in s["contrasts"] and "main" not in s["absolute"]
    env = T2.build_all(tmp_path / "b", w, names=["main", "v3b_nom", "rep2", "rep3"], no_replay=("rep2", "rep3"))
    C.run_identity(env["roots"], tmp_path / "idb", T2.PRIOR_PATH, log=T2.quiet)
    s = C.run_score(env["roots"], tmp_path / "idb", tmp_path / "outb", T2.PRIOR_PATH, env["first"], env["hold"], B=T2.B, n_seeds=1, log=T2.quiet)
    assert "D6t_R0" in s["contrasts"] and "D6t" in s["contrasts_missing"] and "D9" in s["contrasts"] and s["hypotheses"]["HA5"]["label"] == "NOT TESTED"          # V5 8.4: D6t of R0 is computed
    env = T2.build_all(tmp_path / "c", w, names=["main", "v3b_nom", "rep2"])
    C.run_identity(env["roots"], tmp_path / "idc", T2.PRIOR_PATH, log=T2.quiet)
    s = C.run_score(env["roots"], tmp_path / "idc", tmp_path / "outc", T2.PRIOR_PATH, env["first"], env["hold"], B=T2.B, n_seeds=1, log=T2.quiet)
    assert "D6t_R0" in s["contrasts_missing"] and "D9" in s["contrasts_missing"]                                 # rep3 published no rows: NOT TESTED


def test_a_replay_manifest_without_the_sealed_mode_block_is_refused_unless_the_development_option_is_given(tmp_path, capsys):
    w = T2.World()
    env = T2.build_all(tmp_path, w, names=["main"])
    tv = env["tvb"] / "main"
    man = json.loads((tv / "manifest.json").read_text())
    assert man["sealed_mode"]["exit"]["code"] == 0                                                               # the synthetic writer records the exit decision
    del man["sealed_mode"]
    (tv / "manifest.json").write_text(json.dumps(man))
    (tv / "tv.sha256").unlink()
    C2TV.write_record(tv)
    rj = str(env["roots_json"])
    assert C.main(["verify-rows", "--roots", rj]) == 1 and "no sealed_mode block" in capsys.readouterr().out
    assert C.main(["verify-rows", "--roots", rj, "--allow-development-replay"]) == 0
    assert C.main(["identity", "--roots", rj, "--out", str(tmp_path / "id0"), "--prior", str(T2.PRIOR_PATH)]) == 0 and (tmp_path / "id0" / "NO_REPLAY.json").is_file()      # DECISIONS_10 items 1 and 6: not a refusal
    assert "no sealed_mode block" in capsys.readouterr().out
    assert C.run_identity(env["roots"], tmp_path / "id1", T2.PRIOR_PATH, log=T2.quiet) == {}
    assert "no sealed_mode block" in json.loads((tmp_path / "id1" / "NO_REPLAY.json").read_text())["roots"]["main"]["replay_not_completed"]["sealed_mode_exit"][0]
    C.run_identity(env["roots"], tmp_path / "id2", T2.PRIOR_PATH, log=T2.quiet, development_replay=True)
    doc = json.loads((tmp_path / "id2" / "identity_main.json").read_text())
    assert doc["development_replay_option"] is True and doc["sealed_mode_exit"] == {"present": False}
    with pytest.raises(C.Refused, match="no sealed_mode block"):                                                 # score does not accept it without the option either
        C.run_score(env["roots"], tmp_path / "id2", tmp_path / "out1", T2.PRIOR_PATH, env["first"], env["hold"], B=T2.B, n_seeds=1, log=T2.quiet)
    assert not (tmp_path / "out1").exists()
    common = ["--roots", rj, "--prior", str(T2.PRIOR_PATH), "--first-test", str(env["first"]), "--boot", str(T2.B), "--seeds", "1"]
    assert C.main(["run", *common, "--identity-out", str(tmp_path / "id3"), "--out", str(tmp_path / "out3")]) == 0     # main's replay did not complete: the summary says NOT TESTED
    assert json.loads((tmp_path / "out3" / "summary_arms.json").read_text())["hypotheses"]["H1"]["label"] == "NOT TESTED"
    assert C.main(["run", *common, "--identity-out", str(tmp_path / "id4"), "--out", str(tmp_path / "out4"), "--allow-development-replay"]) == 0
    assert (tmp_path / "out4" / "summary_arms.json").is_file()
    # a root with a replay whose roots file names no manifest is refused the same way
    spec = dict(env["roots"]["main"])
    spec.pop("tv_manifest")
    assert any("names no replay manifest" in x for x in C.verify_root(spec)["sealed_mode_exit"]) and C.verify_root(spec, True)["sealed_mode_exit"] is None


def test_a_replay_with_an_error_cell_and_collector_code_6_scores_with_that_plate_on_the_fallback_and_writes_the_summary_last(tmp_path, monkeypatch):
    w = T2.World()
    env = T2.build_all(tmp_path, w, names=["main"])
    tv = env["tvb"] / "main"
    rows = pd.read_csv(tv / "rows.csv", dtype=str, keep_default_na=False)
    gone = "t002"
    assert (rows["scene"] == gone).sum() >= 2
    rows[rows["scene"] != gone].to_csv(tv / "rows.csv", index=False)                                           # an error cell: the collector wrote no row for it
    man = json.loads((tv / "manifest.json").read_text())
    man["rows"] = int((rows["scene"] != gone).sum())
    man["sealed_mode"] = {"exit": {"case": "error_cell", "code": 6, "registered_identity_failures": 0, "other_identity_failures": 1, "blocking": True}}
    (tv / "manifest.json").write_text(json.dumps(man))
    (tv / "tv.sha256").unlink()
    C2TV.write_record(tv)
    res = C.run_identity(env["roots"], tmp_path / "id", T2.PRIOR_PATH, log=T2.quiet)                           # not refused: code 6 decides nothing
    assert res["main"]["status"] == C.ST_FALLBACK and res["main"]["failing_plates"] == [gone] and res["main"]["plates_failing"] == 1
    order, orig = [], Path.write_text

    def spy(self, *a, **k):
        order.append(self.name)
        return orig(self, *a, **k)
    monkeypatch.setattr(Path, "write_text", spy)
    s = C.run_score(env["roots"], tmp_path / "id", tmp_path / "out", T2.PRIOR_PATH, env["first"], env["hold"], B=T2.B, n_seeds=1, log=T2.quiet)
    monkeypatch.undo()
    assert order[-1] == "summary_arms.json" and "summary_arms.md" in order[:-1]                                # version 6: the summary file is written last
    assert s["roots"]["main"]["stage1"]["status"] == C.ST_FALLBACK and s["hypotheses"]["H1"]["label_printed"].endswith("with 1 plate on the fallback")
    assert json.loads((tmp_path / "id" / "identity_main.json").read_text())["sealed_mode_exit"]["code"] == 6                 # recorded, decides nothing
