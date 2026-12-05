"""eval.size_policy_report / size_policy_run / size_policy_par / size_policy_md: the report frames, the completeness and gate refusals of A4 (8), the HOLD discipline of A4 (3), the driver stages
(check, select, tables, hold) and the matched-pose stage (C0 cross-check first, then RF and G) on synthetic rows; no real row is read."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from eval import size_policy as SP  # noqa: E402
from eval import size_policy_md as MD  # noqa: E402
from eval import size_policy_par as PR  # noqa: E402
from eval import size_policy_report as RP  # noqa: E402
from eval import size_policy_run as RUN  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from test_size_policy_study import H_FAMS, REAL, synth, validation  # noqa: E402

MAGIC = {"true_vol_ml": 12345.678, "geom_vol_ml": 23456.789, "dual_v_carve": 34567.891, "dual_v_plane": 45678.912}


def joined(seed=0, magic=False):
    """Synthetic rows of the sets A (with HOLD families), B, C (T2 and the two repeat captures) and D, in the layout of the collected + joined items; HOLD-family items also in C and D (A4 (3))."""
    d = synth("size", seed, n_scenes_a=50, n_scenes_b=40)
    rng = np.random.default_rng(seed + 11)
    conv = {}
    d["gt_convexity"] = [conv.setdefault((s, i), float(rng.uniform(0.6, 1.0))) for s, i in zip(d["scene"], d["item_id"])]
    parts = [d]
    v = validation("size", seed + 1, 40)
    v["scene"] = "c" + v["scene"]
    v["recipe"], v["gt_convexity"] = "v1", 0.9
    v["hold"] = v["family"].isin(H_FAMS).astype(int)
    c_parts = [v]
    for cap in ("R2", "R3"):
        r = v.copy()
        r["capture"], r["celltag"] = cap, f"C_{cap}_ip"
        on = (r["geom_vol_ml"] == r["dual_v_carve"]).to_numpy()
        r["dual_v_carve"] = r["dual_v_carve"] * np.exp(rng.normal(0, 0.03, len(r)))
        r["dual_v_plane"] = r["dual_v_plane"] * np.exp(rng.normal(0, 0.03, len(r)))
        r["geom_vol_ml"] = np.where(on, r["dual_v_carve"], r["dual_v_plane"])
        c_parts.append(r)
    parts += c_parts
    o = synth("size", seed + 2, n_scenes_a=8, n_scenes_b=1)
    o = o[(o["set"] == "A") & (o["sensor"] == "ip") & (o["capture"].isin(["T0", "T2"]))].copy()
    o["set"], o["scene"] = "D", "d" + o["scene"]
    o["recipe"], o["gt_convexity"] = "v1", 0.9
    o["family"] = "food" + o["item_id"].astype(str)
    o.loc[o["item_id"] == 1, "family"] = "Hfam1"                                                  # an older-plate item of a HOLD family
    o["hold"] = o["family"].isin(H_FAMS).astype(int)
    parts.append(o)
    df = pd.concat(parts, ignore_index=True)
    df["celltag"] = df["set"] + "_" + df["capture"] + "_" + df["sensor"]
    df["gate_used"] = df["geom_vol_ml"] == df["dual_v_carve"]
    df["dual_path_plane"] = (~df["gate_used"]).astype(int)
    df["entry"], df["commit"] = "meal", "f2190034"
    if magic:
        for col, val in MAGIC.items():
            df.loc[df["hold"] == 1, col] = val
    return df


@pytest.fixture(scope="module")
def world():
    return RUN.build_world(joined(), REAL)


@pytest.fixture(scope="module")
def world_hold():
    return RUN.build_world(joined(), REAL, keep_hold=True)


# ------------------------------------------------------------------ the rows: summary counts, roles, groups, HOLD split (A4 (3))
def test_world_counts_every_dropped_row_by_reason_and_every_hold_item_by_set_and_cell():
    d = joined()
    pick = lambda mask, k: list(d.index[mask][:k])                                                    # noqa: E731
    nh = d["hold"] == 0
    for i in pick(nh & (d.celltag == "A_T0_ip"), 3):
        d.loc[i, "scored"] = False
    for i in pick(nh & (d.celltag == "B_T2_ip"), 2):
        d.loc[i, "n_gt"] = 2
    d.loc[pick(nh & (d.celltag == "C_T2_ip"), 1), "true_vol_ml"] = 0.5
    d.loc[pick(nh & (d.celltag == "D_T0_ip"), 1), "geom_vol_ml"] = np.nan
    d.loc[pick(nh & (d.celltag == "A_T2_ip"), 1)[0], "dual_v_carve"] = np.nan                           # usable rows with an imputed value
    d.loc[pick(nh & (d.celltag == "A_T2_v3b"), 1)[0], "dual_v_plane"] = np.nan
    for i in pick(nh & (d.celltag == "B_T0_ip"), 4):
        d.loc[i, "height_med_mm"] = np.nan
    w = RUN.build_world(d, REAL)
    s = w.summary
    assert s["dropped_by_reason"] == {"unscored": 3, "n_gt_not_1": 2, "true_volume_not_above_1_ml": 1, "nonfinite_stock_volume": 1} and s["rows_dropped"] == 7
    assert s["rows_collected"] == len(d) == s["rows_hold_collected"] + s["rows_dropped"] + s["rows_usable"] and s["rows_usable"] == len(w.df)
    assert s["dropped_by_set"] == {"A": 3, "B": 2, "C": 1, "D": 1}
    assert s["imputed_usable_rows"] == {"vc_nonfinite_replaced_by_vs": 1, "vp_nonfinite_replaced_by_vs": 1, "height_med_nonfinite": 4}
    h = d[d["hold"] == 1]
    assert s["hold_items"]["collected_by_set"] == {k: int(v) for k, v in h.groupby("set").size().items()} and set(s["hold_items"]["collected_by_set"]) == {"A", "C", "D"}
    assert s["hold_items"]["collected_by_cell"] == {k: int(v) for k, v in h.groupby("celltag").size().items()}
    assert s["hold_items"]["usable_by_cell"] == s["hold_items"]["collected_by_cell"]
    for tag, c in s["cells"].items():
        assert c["collected"] == int((d["celltag"] == tag).sum()) and c["collected"] == c["hold_collected"] + c["usable"] + c["dropped"]
    assert s["cells"]["A_T0_ip"]["dropped"] == 3 and s["usable_by_cell"]["B_T2_ip"] == s["cells"]["B_T2_ip"]["usable"]
    assert sum(s["roles"].values()) == s["rows_usable"] + int(sum(s["hold_items"]["usable_by_cell"].values())) and s["roles"]["HOLD"] > 0


def test_hold_rows_are_split_off_in_every_set_and_only_kept_when_asked(world, world_hold):
    assert world.hold is None and (world.df["hold"] == 0).all() and set(world.df["family"]).isdisjoint(H_FAMS)
    assert set(world.fit["set"]) == {"A", "B"} and set(world.val["celltag"]) == {"C_T2_ip"} and not world.val["family"].isin(H_FAMS).any() and not world.older["family"].isin(H_FAMS).any()
    h = world_hold.hold
    assert set(h["set"]) == {"A", "C", "D"} and (h["hold"] == 1).all() and set(h["family"]) <= set(H_FAMS) and len(h) == world_hold.summary["roles"]["HOLD"]
    assert world_hold.fit.equals(world.fit) and len(world_hold.df) == len(world.df)


def test_world_scene_map_comes_from_all_rows_including_hold_items_and_unscored_rows():
    d = joined()
    d.loc[d.index[(d.hold == 0) & (d.celltag == "A_T0_ip")][0], "scored"] = False
    w = RUN.build_world(d, REAL)
    assert w.scene_map == SS.scene_family_map(d) and set(w.scene_map) >= set(H_FAMS)
    row = d.loc[d.index[(d.hold == 0) & (d.celltag == "A_T0_ip")][0]]
    assert row["scene"] in w.scene_map[row["family"]]


def test_world_summary_roles_and_groups(world):
    s = world.summary
    assert s["rows_dropped"] == 0 and set(s["roles"]) == {"FIT", "HOLD", "CHECK"} and s["roles"]["HOLD"] > 0
    assert {"A:v1", "A:v2", "B:v1", "B:v2"} <= set(s["plates_by_recipe"])
    d = world.df
    assert set(d["band_true"]) <= set(SS.BAND_LABELS) and set(d["path"]) == {"carve", "plane"} and set(d["convex"]) == {"convex", "concave"}
    big = d["true_vol_ml"] >= 80
    assert (d.loc[big, "band_true"] == ">=80").all() and (d.loc[d["true_vol_ml"] < 10, "band_true"] == "<10").all()
    assert (d["band_s"] == [SS.BAND_LABELS[i] for i in SS.band_index(SP.floor(d["dual_v_carve"]))]).all()
    assert list(d["band_true"].cat.categories) == list(SS.BAND_LABELS) and d["band_true"].cat.ordered                                    # bands sort by size


def test_world_rejects_a_scene_in_two_sets_and_duplicates_and_rows_without_family():
    d = joined()
    d.loc[d["set"] == "D", "scene"] = d.loc[d["set"] == "A", "scene"].iloc[0]
    with pytest.raises(ValueError, match="two sets"):
        RUN.build_world(d, REAL)
    d = joined()
    with pytest.raises(ValueError, match="duplicate"):
        RUN.build_world(pd.concat([d, d.iloc[:3]], ignore_index=True), REAL)
    d = joined()
    d.loc[d.index[d.hold == 0][0], "family"] = None
    with pytest.raises(ValueError, match="family"):
        RUN.build_world(d, REAL)


# ------------------------------------------------------------------ completeness and gates (A4 (8))
def write_gates(d: Path, **over):
    d.mkdir(parents=True, exist_ok=True)
    for st, (fn, cells) in RUN.GATE_FILES.items():
        j = {"status": "PASS", "captures": {c: {"status": "PASS", "n_scenes_published": 5, "n_scenes_graded": 5} for c in cells}}
        j.update(over.get(st, {}))
        (d / fn).write_text(json.dumps(j))
    (d / "identity_real.log").write_text("noise\n" + json.dumps({"cells": 4, "bad": [], "missing": [], "status": "PASS"}) + "\n")
    return d


def good_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(RUN, "EXPECT_SEALED", 50)
    d = joined()
    reports = RUN.merge_reports([{"celltags": {t: {"missing": []} for t in sorted(set(d["celltag"]))}, "errors": {}, "missing_cells": [], "n_error_cells": 0}])
    plates = sorted(set(d[d["set"] == "B"]["scene"]))
    return d, reports, plates, "COMPLETE 150 plates\n", write_gates(tmp_path / "gate")


def test_check_inputs_passes_on_complete_rows_and_records_the_checks(tmp_path, monkeypatch):
    d, reports, plates, done, gate = good_inputs(tmp_path, monkeypatch)
    rec = RUN.check_inputs(d, reports, plates, done, gate)
    assert rec["sealed_scenes"] == {"cells": list(RUN.SEALED_CELLS), "n": 50, "equal": True} and rec["train_scenes"]["n"] == 40 and rec["train_scenes"]["equal_to_accepted_list"]
    assert rec["gates"]["A"]["status"] == "PASS" and rec["gates"]["real"]["status"] == "PASS" and rec["n_error_cells"] == 0 and rec["missing_cells"] == []
    assert rec["structure"]["gate_used_vs_dual_path_plane_mismatch"] == 0 and rec["structure"]["carve_path_forced_carve_not_stock"] == 0 and rec["structure"]["entry_values"] == ["meal"]


def refuse(d, reports, plates, done, gate, match):
    with pytest.raises(SystemExit, match=match):
        RUN.check_inputs(d, reports, plates, done, gate)


def test_check_inputs_refuses_a_sealed_cell_with_other_scenes_or_the_wrong_number(tmp_path, monkeypatch):
    d, reports, plates, done, gate = good_inputs(tmp_path, monkeypatch)
    dd = d[~((d["celltag"] == "A_T2_v3b") & (d["scene"] == d[d["set"] == "A"]["scene"].iloc[0]))]                  # one scene missing in one of the three sealed cells
    refuse(dd, reports, plates, done, gate, "same 50 scenes")
    monkeypatch.setattr(RUN, "EXPECT_SEALED", 285)
    refuse(d, reports, plates, done, gate, "same 285 scenes")                                                       # the three cells agree but are not the 285
    monkeypatch.setattr(RUN, "EXPECT_SEALED", 50)
    refuse(d[d["celltag"] != "B_T0_v3b"], reports, plates, done, gate, "no rows")                                   # a FIT cell that is absent: all FIT rows or none


def test_check_inputs_refuses_train_cells_that_differ_from_the_accepted_list_or_an_unfinished_capture(tmp_path, monkeypatch):
    d, reports, plates, done, gate = good_inputs(tmp_path, monkeypatch)
    dd = d[~((d["celltag"] == "B_T2_v3b") & (d["scene"] == plates[0]))]                                              # a B cell missing a scene
    refuse(dd, reports, plates, done, gate, "exactly the scenes of the accepted list")
    refuse(d, reports, plates[:-1], done, gate, "exactly the scenes of the accepted list")                          # the list is shorter than the cells
    refuse(d, reports, plates + ["s99999"], done, gate, "exactly the scenes of the accepted list")                  # the list has a plate no cell holds
    refuse(d, reports, plates, "RUNNING 99\n", gate, "COMPLETE")
    refuse(d, reports, plates, "", gate, "COMPLETE")
    refuse(d, reports, None, done, gate, "accepted plate list")
    refuse(d, reports, plates, None, gate, "accepted plate list")


def test_check_inputs_refuses_missing_cells_unlisted_reports_and_lists_error_cells(tmp_path, monkeypatch):
    d, reports, plates, done, gate = good_inputs(tmp_path, monkeypatch)
    refuse(d, {**reports, "missing_cells": ["B_T0_ip/s00123"]}, plates, done, gate, "missing cells")
    bad = json.loads(json.dumps(reports))
    bad["celltags"]["A_T0_ip"]["missing"] = ["s1"]
    refuse(d, bad, plates, done, gate, "missing cells")
    refuse(d, {**reports, "has_missing_key": False}, plates, done, gate, "missing_cells")                          # a collector run without its cells file lists nothing: refused
    other = json.loads(json.dumps(reports))
    other["celltags"].pop("D_T2_ip")
    refuse(d, other, plates, done, gate, "other cells")
    withe = {**reports, "errors": {"C_R2_ip/s992001": "boom"}, "n_error_cells": 1}                                    # an error cell outside the FIT cells is listed, not refused
    assert RUN.check_inputs(d, withe, plates, done, gate)["error_cells"] == {"C_R2_ip/s992001": "boom"}


def test_check_inputs_refuses_rows_that_break_the_structure(tmp_path, monkeypatch):
    d, reports, plates, done, gate = good_inputs(tmp_path, monkeypatch)
    dd = d.copy()
    dd.loc[dd.index[dd["gate_used"]][0], "dual_path_plane"] = 1                                                      # gate_used and dual_path_plane agree on "plane"
    refuse(dd, reports, plates, done, gate, "structure check")
    dd = d.copy()
    i = dd.index[dd["gate_used"] & (dd["celltag"] == "A_T0_ip")][0]
    dd.loc[i, "dual_v_carve"] = dd.loc[i, "geom_vol_ml"] * 1.01                                                     # on the carve path the forced-carve volume IS the stock volume
    refuse(dd, reports, plates, done, gate, "structure check")
    dd = d.copy()
    dd.loc[dd.index[0], "commit"] = "other"
    refuse(dd, reports, plates, done, gate, "more than one runner commit")


def test_check_gates_needs_a_pass_for_every_set_used_and_every_scene_graded(tmp_path):
    g = write_gates(tmp_path / "ok")
    assert RUN.check_gates(g, {"A", "B", "C", "D"})["D"]["cells"] == {"D_T0_ip": "PASS", "D_T2_ip": "PASS"}
    assert RUN.check_gates(write_gates(tmp_path / "drift", A={"status": "PASS_DRIFT", "captures": {c: {"status": "PASS_DRIFT", "n_scenes_published": 5, "n_scenes_graded": 5} for c in ("A_T0_ip", "A_T2_ip")}}), {"A"})["A"]["status"] == "PASS_DRIFT"
    with pytest.raises(SystemExit, match="set A is not a pass"):
        RUN.check_gates(write_gates(tmp_path / "fail", A={"status": "FAIL"}), {"A"})
    part = {"status": "PASS", "captures": {"A_T0_ip": {"status": "PASS", "n_scenes_published": 285, "n_scenes_graded": 6}, "A_T2_ip": {"status": "PASS", "n_scenes_published": 285, "n_scenes_graded": 6}}}
    with pytest.raises(SystemExit, match="not fully graded"):
        RUN.check_gates(write_gates(tmp_path / "partial", A=part), {"A"})                                           # the six-plate pre-flight is not the gate of the full set
    with pytest.raises(SystemExit, match="missing"):
        (tmp_path / "ok" / "identity_valid.json").unlink()
        RUN.check_gates(tmp_path / "ok", {"A", "C"})
    g2 = write_gates(tmp_path / "noreal")
    (g2 / "identity_real.log").unlink()
    with pytest.raises(SystemExit, match="real cells"):
        RUN.check_gates(g2, {"A"})
    (g2 / "identity_real.json").write_text(json.dumps({"status": "FAIL", "bad": ["x"], "missing": []}))
    with pytest.raises(SystemExit, match="real cells is not a pass"):
        RUN.check_gates(g2, {"A"})
    g3 = write_gates(tmp_path / "onlyA")
    assert set(RUN.check_gates(g3, {"A"})) == {"A", "real"}                                                         # a set that is not used needs no gate


def test_the_identity_gate_files_of_stage_2_are_read_correctly():
    """The real gate reports (statistics of differences, no volume of a policy) are in the shape check_gates reads."""
    gate = Path("/home/nate/data/foodseg_main/sizepolicy/gate")
    if not (gate / "identity_sealed.json").exists():
        pytest.skip("stage-2 gate reports not on this machine")
    rec = RUN.check_gates(gate, {"A", "C", "D"})
    assert rec["A"]["status"] in RUN.GATE_PASS and rec["real"]["status"] in RUN.GATE_PASS


# ------------------------------------------------------------------ provenance, consistency between the stages, the HOLD stage's refusals
def make_repo(tmp_path):
    r = tmp_path / "repo"
    (r / "results").mkdir(parents=True)
    for f in RUN.CODE_FILES:
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text("# " + f + "\n")
    g = lambda *a: subprocess.run(["git", "-C", str(r), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)      # noqa: E731
    g("init", "-q")
    g("add", "-A")
    g("commit", "-q", "-m", "x")
    return r, g


def test_code_state_names_the_commit_and_detects_a_dirty_study_file(tmp_path):
    r, g = make_repo(tmp_path)
    st = RUN.code_state(r)
    assert st["code_dirty"] is False and len(st["git_head"]) == 40 and set(st["code_sha256"]) == set(RUN.CODE_FILES)
    (r / RUN.CODE_FILES[1]).write_text("# changed\n")
    st2 = RUN.code_state(r)
    assert st2["code_dirty"] is True and st2["code_sha256"][RUN.CODE_FILES[1]] != st["code_sha256"][RUN.CODE_FILES[1]]


def test_select_refuses_a_dirty_study_code_unless_told_and_records_it(world, tmp_path):
    r, g = make_repo(tmp_path)
    (r / RUN.CODE_FILES[0]).write_text("# dirty\n")
    with pytest.raises(SystemExit, match="commit it first"):
        RUN.stage_select(world, tmp_path / "o1", 20, repo=r)


def test_decision_uncommitted_lists_untracked_and_changed_decision_files(tmp_path):
    r, g = make_repo(tmp_path)
    out = r / "res"
    out.mkdir()
    for f in RUN.DECISION_FILES:
        (out / f).write_text("x")
    assert len(RUN.decision_uncommitted(out, r)) == len(RUN.DECISION_FILES) and all("not tracked" in x for x in RUN.decision_uncommitted(out, r))
    g("add", "-A")
    g("commit", "-q", "-m", "decision")
    assert RUN.decision_uncommitted(out, r) == []
    (out / "decision.txt").write_text("y")
    assert RUN.decision_uncommitted(out, r) == [str(out / "decision.txt") + " (changed since HEAD)"]


@pytest.fixture(scope="module")
def selected(world, tmp_path_factory):
    out = tmp_path_factory.mktemp("res") / "res"
    RUN.stage_select(world, out, 40, allow_dirty=True)
    return out


def test_stage_select_writes_the_declared_files_with_a_single_decision_and_provenance(selected, world):
    out = selected
    for f in ("rows_summary.json", "lofo_folds.csv", "selection.json", "scores.csv", "band_balanced.csv", "guards.csv", "deployed_params.json", "decision.txt"):
        assert (out / f).exists(), f
    sel = json.loads((out / "selection.json").read_text())
    assert set(sel) == {"B", "seeds", "amendment", "provenance", "context", "decision"} and sel["amendment"] == "A4" and sel["B"] == 40 and sel["seeds"] == [20261204, 20261205]
    assert "R1" not in json.dumps(sel["decision"]) and "reading" not in sel["decision"] and set(sel["decision"]) >= {"examined", "candidate", "result", "reason", "note", "hold_policies"}
    prov = sel["provenance"]
    assert prov["fit_rows_sha256"] == RUN.fit_rows_sha256(world.fit) and prov["n_fit_rows"] == len(world.fit) and set(prov["code_sha256"]) == set(RUN.CODE_FILES) and "git_head" in prov and "code_dirty" in prov
    text = (out / "decision.txt").read_text()
    assert text.startswith("decision (A4): ") and "R1" not in text and "the HOLD stage scores: P0, P2" in text
    assert text.strip() == RP.decision_text(sel["decision"])
    sc = pd.read_csv(out / "scores.csv")
    assert list(sc["policy"]) == list(SP.POLICIES) and {"score", "score_fam_lo", "score_scn_hi", "d_P0_fam_hi", "d_P2_scn_lo"} <= set(sc.columns)
    assert np.allclose(sc["score"], [sel["context"]["scores"][p] for p in SP.POLICIES], rtol=1e-12, atol=0)
    gd = pd.read_csv(out / "guards.csv")
    assert list(gd["policy"]) == list(SP.POLICIES) and gd["all_ok"].dtype == bool and "g3_cell1_diff" in gd.columns
    folds = pd.read_csv(out / "lofo_folds.csv")
    assert set(folds["family"]) == set(world.fit["family"])
    rows = json.loads((out / "rows_summary.json").read_text())
    assert rows == json.loads(json.dumps(world.summary, default=RUN._jsonable)) and rows["hold_items"]["collected_by_set"]
    assert json.loads((out / "deployed_params.json").read_text()) == json.loads(json.dumps(sel["context"]["deployed_params"]))


def test_band_balanced_csv_has_the_recipe_split_the_replicate_counts_and_the_context_numbers(selected):
    sel = json.loads((selected / "selection.json").read_text())
    bb = pd.read_csv(selected / "band_balanced.csv")
    assert set(bb["recipe"]) == {"all", "v1", "v2"} and set(bb["table"]) == {"T2/ip", "T2/v3b", "worse"}
    assert bb[bb["table"] != "worse"][[f"n_{lab}" for lab in SS.BAND_LABELS]].notna().all().all()
    for rec in ("all", "v1", "v2"):
        q = bb[(bb["recipe"] == rec) & (bb["policy"] == "P0") & (bb["table"] == "T2/ip")].iloc[0]
        src = sel["context"]["bb"] if rec == "all" else sel["context"]["bb_recipe"][rec]
        assert q["bb"] == pytest.approx(src["tables"]["P0"]["T2/ip"]["bb"]) and q["replicates_dropped"] == src["replicates"]["dropped"] and q["replicates_B"] == 40 and bool(q["evaluable"]) == src["replicates"]["evaluable"]
    n_all = bb[(bb["recipe"] == "all") & (bb["policy"] == "P0") & (bb["table"] == "T2/ip")][[f"n_{lab}" for lab in SS.BAND_LABELS]].iloc[0]
    n_split = sum(bb[(bb["recipe"] == r) & (bb["policy"] == "P0") & (bb["table"] == "T2/ip")][[f"n_{lab}" for lab in SS.BAND_LABELS]].iloc[0] for r in ("v1", "v2"))
    assert list(n_all) == list(n_split)                                                                                # n_all = n_v1 + n_v2 in every band


@pytest.fixture(scope="module")
def tabled(selected, world):
    RUN.stage_tables(world, selected, 40, plates3=sorted(world.val["scene"].unique()))
    return selected


def test_stage_tables_writes_the_recipe_split_both_interval_kinds_and_the_counts(tabled, world):
    out = tabled
    for f in ("fit_by_band", "fit_by_band_s", "fit_by_path", "fit_by_capture", "fit_by_convexity", "fit_by_family", "fit_by_family_T2_ip", "validation_by_band", "validation_by_path", "validation_overall",
              "older_by_band", "older_by_path", "older_overall", "validation_three_capture", "real_cells", "counts_by_set_cell_band"):
        assert (out / f"{f}.csv").exists(), f
    sel = json.loads((out / "selection.json").read_text())
    focus = sel["decision"]["hold_policies"]
    for name in ("fit_by_band", "fit_by_band_s", "fit_by_path", "fit_by_capture", "validation_by_band", "validation_by_path", "older_by_band", "older_overall"):
        st = pd.read_csv(out / f"{name}.csv")
        assert set(st["recipe"]) <= {"all", "v1", "v2"} and "all" in set(st["recipe"])
        for p in ("P0", "P1", "P2", "P3", "P4", "P5", "P6"):                                                           # n of the pooled table = n of the two recipes, per cell and policy
            q = st[st["policy"] == p]
            keys = [c for c in q.columns if c in ("capture", "sensor", "band_true", "band_s", "path")]
            pooled = q[q["recipe"] == "all"].set_index(keys)["n"]
            split = q[q["recipe"] != "all"].groupby(keys)["n"].sum()
            assert pooled.sort_index().equals(split.sort_index()), (name, p)
        assert {"ape_scn_lo", "ape_scn_hi", "ape_fam_lo", "ape_fam_hi", "d_P0_scn_lo", "d_P0_fam_hi", "d_P2_fam_lo"} <= set(st.columns)                    # 0.7: both interval kinds
        has = st.dropna(subset=["ape_scn_lo"])
        assert set(has["policy"]) <= set(focus) and set(has["policy"]) == set(focus) & set(st["policy"])               # intervals for the focus policies only, for every group (no minimum of rows)
        assert has["ape_fam_lo"].notna().all()
    band = pd.read_csv(out / "fit_by_band.csv")
    order = list(dict.fromkeys(band[(band["recipe"] == "all") & (band["capture"] == "T2") & (band["sensor"] == "ip")]["band_true"]))
    assert order == list(SS.BAND_LABELS)                                                                               # bands in order of size, not alphabetical
    fam = pd.read_csv(out / "fit_by_family.csv")
    assert set(fam["family"]) == set(world.fit["family"]) and not set(fam["family"]) & set(H_FAMS)
    assert "ape_fam_lo" not in fam.columns and "ape_scn_lo" in fam.columns
    cnt = pd.read_csv(out / "counts_by_set_cell_band.csv")
    assert cnt["n"].sum() == len(world.df) and set(cnt["set"]) == {"A", "B", "C", "D"}
    tc = pd.read_csv(out / "validation_three_capture.csv")
    assert (tc["n_items"] > 0).all() and {"T2_median_ape", "R2_median_ape", "R3_median_ape", "median3_median_ape"} <= set(tc.columns)
    rc = pd.read_csv(out / "real_cells.csv")
    assert len(rc) == 4 and "P3_ape" in rc.columns


def test_stage_tables_refuses_other_rows_other_code_other_b_and_other_parameters(selected, world, monkeypatch):
    sel = json.loads((selected / "selection.json").read_text())
    other = RUN.build_world(joined(1), REAL)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        RUN.verify_selection(sel, other, 40)
    with pytest.raises(SystemExit, match="B = 10 differs"):
        RUN.verify_selection(sel, world, 10)
    RUN.verify_selection(sel, world, 40)
    bad = json.loads(json.dumps(sel))
    bad["provenance"]["code_sha256"][RUN.CODE_FILES[0]] = "0" * 64
    with pytest.raises(SystemExit, match="code differs"):
        RUN.verify_selection(bad, world, 40)
    bad = json.loads(json.dumps(sel))
    bad["context"]["deployed_params"]["P2"]["b"] += 0.01
    with pytest.raises(SystemExit, match="deployed parameters of P2"):
        RUN.verify_selection(bad, world, 40)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        RUN.stage_tables(other, selected, 40)


def test_the_hold_stage_refuses_without_hold_rows_without_a_committed_decision_and_a_second_time(selected, world, world_hold, tabled, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    with pytest.raises(SystemExit, match="HOLD rows were not loaded"):
        RUN.stage_hold(world, out, 40, check_git=False)
    with pytest.raises(SystemExit, match="decision files are not committed"):
        RUN.stage_hold(world_hold, out, 40, check_git=True, repo=tmp_path)                                         # tmp_path is not a repository: nothing is tracked
    assert not (out / "hold.json").exists()
    res = RUN.stage_hold(world_hold, out, 40, check_git=False)
    sel = json.loads((out / "selection.json").read_text())
    assert res["policies"] == sel["decision"]["hold_policies"] and set(res["policies"]) <= {"P0", "P2"} | set(SS.SUCCESS_ELIGIBLE) and len(res["policies"]) <= 3
    with pytest.raises(SystemExit, match="runs once"):
        RUN.stage_hold(world_hold, out, 40, check_git=False)
    (out / "hold.json").unlink()                                                                                    # even a leftover table blocks a second run
    with pytest.raises(SystemExit, match="runs once"):
        RUN.stage_hold(world_hold, out, 40, check_git=False)


def test_the_hold_stage_scores_p0_p2_and_the_candidate_by_set_with_the_recipe_split(selected, world_hold, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    RUN.stage_hold(world_hold, out, 40, check_git=False)
    h = json.loads((out / "hold.json").read_text())
    pols = h["policies"]
    assert pols[:2] == ["P0", "P2"] and h["decision"]["label"] in ("selected", "not selected") and set(h["params"]) == set(pols)
    assert {k.split("/")[0] for k in h["tables"]} == {"A", "C", "D"}                                                  # HOLD items of the validation and older sets are scored here, by set
    for name in ("hold_by_band", "hold_by_path", "hold_overall", "hold_by_family"):
        st = pd.read_csv(out / f"{name}.csv")
        assert set(st["policy"]) == set(pols) and {"set"} <= set(st.columns)
        assert set(st["set"]) == {"A", "C", "D"}
        if name != "hold_by_family":
            assert {"all", "v1", "v2"} >= set(st["recipe"]) and "all" in set(st["recipe"]) and {"ape_scn_lo", "ape_fam_lo"} <= set(st.columns)
    ov = pd.read_csv(out / "hold_overall.csv")
    for st_, g in ov[(ov["policy"] == "P0")].groupby("set"):
        pooled = g[g["recipe"] == "all"].set_index(["capture", "sensor"])["n"]
        assert pooled.sort_index().equals(g[g["recipe"] != "all"].groupby(["capture", "sensor"])["n"].sum().sort_index())
    fam = pd.read_csv(out / "hold_by_family.csv")
    assert set(fam["family"]) <= set(H_FAMS) and len(fam["family"]) > 0


def test_no_output_before_the_hold_stage_names_a_hold_family_or_lists_a_hold_volume(tmp_path):
    d = joined(magic=True)
    w = RUN.build_world(d, REAL, keep_hold=False)
    out = tmp_path / "res"
    RUN.stage_select(w, out, 30, allow_dirty=True)
    RUN.stage_tables(w, out, 30, plates3=sorted(w.val["scene"].unique()))
    MD.write_md(out)
    wh = RUN.build_world(d, REAL, keep_hold=True)
    pdir = tmp_path / "par"
    pdir.mkdir()
    mine = pd.concat([wh.df, wh.hold])
    m = mine[(mine["set"] == "A") & (mine["sensor"] == "ip")]
    rows = []
    for _, r in m[m["scene"].isin(sorted(m["scene"].unique())[:6])].iterrows():
        rows.append({"set": "S285", "capture": r["capture"], "condition": "C0", "scene": r["scene"], "item_id": int(r["item_id"]), "true_vol_ml": r["true_vol_ml"], "v_stock_ml": r["geom_vol_ml"] * (1.5 if r["hold"] else 1.0),
                     "v_carve_ml": r["dual_v_carve"], "v_plane_ml": r["dual_v_plane"], "gate_path": "carve" if r["gate_used"] else "plane", "n_gt": 1, "scored": 1, "eligible": 1})
    pd.DataFrame(rows).to_csv(pdir / "items_S285.csv", index=False)                                                  # the HOLD items DIFFER between the two sessions: counted, never listed
    PR.stage_par(wh, out, 30, pdir)
    MD.write_md(out)
    for f in out.iterdir():
        txt = f.read_text()
        for fam in H_FAMS:
            assert fam not in txt, (f.name, fam)
        for v in ("12345.678", "23456.789", "34567.891", "45678.912", "12345.7", "23456.8", "34567.9", "45678.9", "51851.7"):                    # the planted HOLD volumes (and 1.5 x stock)
            assert v not in txt, (f.name, v)
    cc = json.loads((out / "par_crosscheck.json").read_text())
    assert cc["status"] == "FAILED" and cc["n_hold_items_compared"] > 0 and cc["n_hold_items_differing"] > 0           # HOLD items count in the pass / fail decision ...
    assert len(pd.read_csv(out / "par_crosscheck_items.csv")) == 0                                                     # ... and none is listed


# ------------------------------------------------------------------ the report frames
def test_error_stats_with_all_and_intervals(world):
    fit = world.fit
    outs = SS.lofo_outputs(fit, world.scene_map, ("P0", "P2", "P3"))
    d2, o2 = RP.with_all(fit, "recipe"), RP.tile_outs(outs)
    st = RP.error_stats(d2, o2, ("P0", "P2", "P3"), ["recipe", "capture", "sensor", "band_true"])
    assert set(st["recipe"]) == {"v1", "v2", "all"}
    pooled = st[(st["recipe"] == "all") & (st["policy"] == "P0")]
    assert pooled["n"].sum() == len(fit)                                                         # the pooled cells partition the rows
    split = st[(st["recipe"] != "all") & (st["policy"] == "P0")]
    assert split["n"].sum() == len(fit)
    sel_ = (st["recipe"] == "all") & (st["capture"] == "T2") & (st["sensor"] == "ip") & (st["band_true"] == "<10") & (st["policy"] == "P3")
    row = st[sel_].iloc[0]
    m = ((fit["capture"] == "T2") & (fit["sensor"] == "ip") & (fit["true_vol_ml"] < 10)).to_numpy()
    assert row["n"] == int(m.sum()) and row["median_ape"] == pytest.approx(np.median(SP.ape(outs["P3"][m], fit["true_vol_ml"][m])))
    assert row["median_signed"] == pytest.approx(np.median(SP.signed(outs["P3"][m], fit["true_vol_ml"][m]))) and row["mean_ape"] == pytest.approx(np.mean(SP.ape(outs["P3"][m], fit["true_vol_ml"][m])))
    assert row["d_median_vs_P0"] == pytest.approx(row["median_ape"] - st[(st["recipe"] == "all") & (st["capture"] == "T2") & (st["sensor"] == "ip") & (st["band_true"] == "<10") & (st["policy"] == "P0")].iloc[0]["median_ape"])
    scn, fam = SS.Draws(d2["scene"].astype(str), 100, 5), SS.Draws(d2["family"].astype(str), 100, 6)
    by = ["recipe", "capture", "sensor", "band_true"]
    st2 = RP.add_intervals(RP.add_intervals(st, d2, o2, by, ("P0", "P3"), scn, "scene"), d2, o2, by, ("P0", "P3"), fam, "family")
    r = st2[sel_].iloc[0]
    assert r["ape_scn_lo"] <= r["median_ape"] <= r["ape_scn_hi"] + 1e-9 and r["d_P0_scn_hi"] < 0 and r["d_P0_fam_hi"] < 0 and np.isnan(st2[st2["policy"] == "P2"]["ape_scn_lo"]).all()
    vt = d2["true_vol_ml"].to_numpy(float)
    idx = scn.index(d2["scene"].astype(str))
    ix = np.where((d2["recipe"] == "all") & (d2["capture"] == "T2") & (d2["sensor"] == "ip") & (d2["band_true"] == "<10"))[0]
    want = SS.paired_median_diff(SP.ape(o2["P3"][ix], vt[ix]), SP.ape(o2["P0"][ix], vt[ix]), idx[ix], scn)
    assert (r["d_P0"], r["d_P0_scn_lo"], r["d_P0_scn_hi"]) == pytest.approx((want["diff"], want["lo"], want["hi"]))
    one = RP.add_intervals(st, d2, o2, by, ("P3",), scn, "scene", min_n=10 ** 9)
    assert one["ape_scn_lo"].isna().all()


def test_convexity_cut_and_path_directions():
    d = RP.add_groups(pd.DataFrame({"true_vol_ml": [5.0, 30.0, 100.0], "geom_vol_ml": [5.0, 30.0, 100.0], "dual_v_carve": [5.0, np.nan, 0.5], "gate_used": [True, False, True],
                                    "gt_convexity": [0.8411, 0.8410, np.nan], "recipe": ["v1", None, "v2"]}))
    assert list(d["convex"]) == ["convex", "concave", "unknown"]                                              # convex = gt_convexity >= 0.8411, the cut of the published scorer
    assert list(d["path"]) == ["carve", "plane", "carve"] and list(d["recipe"]) == ["v1", "unknown", "v2"]
    assert list(d["band_s"]) == ["<10", "20-40", "<10"]                                                      # s = F(Vc) with Vc <- Vs when missing, floored at 1 mL
    assert list(d["band_true"]) == ["<10", "20-40", ">=80"]


def test_three_capture_median_uses_only_items_in_all_three_captures_and_the_median_not_the_mean(world):
    params = SS.fit_params(world.fit, ("P0", "P2", "P3"))
    rep = world.rep.copy()
    drop = rep[(rep["capture"] == "R3")].index[:5]                                                # five items lose their third capture
    rep = rep.drop(drop).reset_index(drop=True)
    t = RP.three_capture(rep, params, ("P0", "P3"))
    full = RP.three_capture(world.rep, params, ("P0", "P3"))
    assert int(t["n_items"].iloc[0]) == int(full["n_items"].iloc[0]) - 5
    only = RP.three_capture(world.rep, params, ("P0",), plates=sorted(world.val["scene"].unique())[:3])
    assert int(only["n_plates"].iloc[0]) == 3
    hand = pd.DataFrame({"capture": ["T2", "R2", "R3"], "sensor": "ip", "scene": "c1", "item_id": 1, "true_vol_ml": 20.0, "geom_vol_ml": [10.0, 20.0, 100.0],
                         "dual_v_carve": [10.0, 20.0, 100.0], "dual_v_plane": [10.0, 20.0, 100.0], "height_med_mm": 5.0})
    r = RP.three_capture(hand, {"P0": {}}, ("P0",)).iloc[0]
    assert r["median3_median_ape"] == 0.0 and r["T2_median_ape"] == 50.0 and r["R3_median_ape"] == 400.0           # the median of (10, 20, 100) is 20, not the mean 43.3
    bad = hand.copy()
    bad.loc[2, "true_vol_ml"] = 21.0
    with pytest.raises(ValueError, match="true volume differs"):
        RP.three_capture(bad, {"P0": {}}, ("P0",))


def test_the_three_capture_plate_list_is_checked_against_the_repeat_lists(world, tmp_path):
    d = tmp_path / "results/valrep"
    d.mkdir(parents=True)
    scenes = sorted(world.val["scene"].unique())
    (d / "val_plates_rep2_ok.txt").write_text("\n".join(scenes[:-1]) + "\n")
    (d / "val_plates_rep3_ok.txt").write_text("\n".join(scenes[1:]) + "\n")
    (d / "val_plates_3valid.txt").write_text("\n".join(scenes[1:-1]) + "\n")
    got = RUN.plates_with_three_captures(tmp_path, world.rep)
    assert got == scenes[1:-1]
    (d / "val_plates_3valid.txt").write_text("\n".join(scenes[:-1]) + "\n")                                         # a list that is not rep2 intersect rep3
    with pytest.raises(SystemExit, match="not the intersection"):
        RUN.plates_with_three_captures(tmp_path, world.rep)
    (d / "val_plates_3valid.txt").write_text("\n".join(scenes[1:-1] + ["c-nowhere"]) + "\n")
    (d / "val_plates_rep2_ok.txt").write_text("\n".join(scenes[:-1] + ["c-nowhere"]) + "\n")
    (d / "val_plates_rep3_ok.txt").write_text("\n".join(scenes[1:] + ["c-nowhere"]) + "\n")
    with pytest.raises(SystemExit, match="no rows in all three captures"):
        RUN.plates_with_three_captures(tmp_path, world.rep)


def test_real_table_and_params_text(world):
    params = SS.fit_params(world.fit)
    rt = RP.real_table(REAL, params, SP.POLICIES)
    assert len(rt) == 4 and rt["P0_ape"].iloc[0] == pytest.approx(100 * abs(98.8 - 90.5) / 90.5)
    assert RP.params_text("P0", {}) == "none" and "tau = " in RP.params_text("P3", params["P3"]) and "factor" in RP.params_text("P2", params["P2"])


# ------------------------------------------------------------------ the matched-pose stage
def par_rows(w, cond, plates=None, scale=1.0, caps=("T0", "T2"), include_hold=True):
    """PAR-format rows built from this study's own rows (same volumes times `scale`), so the C0 cross-check is exact when scale = 1."""
    mine = pd.concat([w.df] + ([w.hold] if include_hold and w.hold is not None else []), ignore_index=True)
    m = mine[(mine["set"] == "A") & (mine["sensor"] == "ip") & mine["capture"].isin(caps)]
    if plates is not None:
        m = m[m["scene"].isin(plates)]
    return pd.DataFrame({"set": "S285", "capture": m["capture"].to_numpy(), "condition": cond, "scene": m["scene"].to_numpy(), "item_id": m["item_id"].astype(int).to_numpy(), "true_vol_ml": m["true_vol_ml"].to_numpy(),
                         "v_stock_ml": m["geom_vol_ml"].to_numpy() * scale, "v_carve_ml": m["dual_v_carve"].to_numpy() * scale, "v_plane_ml": m["dual_v_plane"].to_numpy() * scale,
                         "gate_path": np.where(m["gate_used"].to_numpy(), "carve", "plane"), "n_gt": 1, "scored": 1, "eligible": 1})


def first_plates(w, n):
    return sorted(w.df[w.df["set"] == "A"]["scene"].unique())[:n]


def test_crosscheck_c0_status_tiers_and_failures(world_hold):
    mine = pd.concat([world_hold.df, world_hold.hold], ignore_index=True)
    par = par_rows(world_hold, "C0", first_plates(world_hold, 6))
    s, items, rec = PR.crosscheck_c0(par, mine)
    assert rec["status"] == "PASS" and rec["n_items_differing"] == 0 and len(items) == 0 and s["n_compared"].min() > 0 and rec["n_hold_items_compared"] > 0 and rec["failures"] == [] and rec["drift"] == []
    drift = par.copy()                                                                                      # 0.005 % on one volume: over 1e-6 mL, under 0.1 %: drift, not a pass
    drift.loc[drift.index[2], "v_carve_ml"] *= 1.00005
    s, items, rec = PR.crosscheck_c0(drift, mine)
    assert rec["status"] == "PASS_DRIFT" and rec["n_items_differing"] == 1 and len(items) == 1 and len(rec["drift"]) == 1
    big = par.copy()
    big.loc[big.index[2], "v_plane_ml"] *= 1.005                                                            # 0.5 % is over the second tier
    assert PR.crosscheck_c0(big, mine)[2]["status"] == "FAILED"
    tiny = par.copy()
    tiny.loc[tiny.index[2], "v_stock_ml"] += 5e-7                                                           # below 1e-6 mL absolute: still equal
    assert PR.crosscheck_c0(tiny, mine)[2]["status"] == "PASS"
    nf = par.copy()
    nf.loc[nf.index[3], "v_stock_ml"] = np.nan                                                              # non-finite on one side only
    s, _, rec = PR.crosscheck_c0(nf, mine)
    assert rec["status"] == "FAILED" and s[s["column"] == "stock"]["nonfinite_mismatch"].sum() == 1 and any("finite on one side only" in f for f in rec["failures"])
    tv = par.copy()
    tv.loc[tv.index[4], "true_vol_ml"] += 0.001                                                             # the true volume differs: not a pass
    r = PR.crosscheck_c0(tv, mine)[2]
    assert r["status"] == "FAILED" and any("true volumes differ" in f for f in r["failures"])
    gp = par.copy()
    gp.loc[gp.index[5], "gate_path"] = "plane" if gp.loc[gp.index[5], "gate_path"] == "carve" else "carve"
    assert PR.crosscheck_c0(gp, mine)[2]["status"] == "FAILED"
    assert PR.crosscheck_c0(par.drop(par.index[7]), mine)[2]["status"] == "FAILED"                          # an item on one side only
    other_set = par.assign(set="V95")                                                                        # the set column is part of the key: V95 rows do not match sealed (A) rows
    assert PR.crosscheck_c0(other_set, mine)[2]["status"] == "FAILED"
    s, items, rec = PR.crosscheck_c0(par[par["condition"] == "RF"], mine)
    assert rec["status"] == "NO_C0_ROWS" and rec["rows"] == 0 and items.empty


def test_crosscheck_counts_hold_items_but_lists_none(world_hold):
    mine = pd.concat([world_hold.df, world_hold.hold], ignore_index=True)
    par = par_rows(world_hold, "C0", first_plates(world_hold, 8))
    hold_keys = set(zip(world_hold.hold["scene"], world_hold.hold["item_id"]))
    hi = [i for i, (s_, it) in enumerate(zip(par["scene"], par["item_id"])) if (s_, int(it)) in hold_keys]
    ni = [i for i, (s_, it) in enumerate(zip(par["scene"], par["item_id"])) if (s_, int(it)) not in hold_keys]
    assert hi and ni
    bad = par.copy()
    bad.loc[bad.index[hi[0]], "v_carve_ml"] += 1.0
    bad.loc[bad.index[ni[0]], "v_carve_ml"] += 1.0
    s, items, rec = PR.crosscheck_c0(bad, mine)
    assert rec["status"] == "FAILED" and rec["n_items_differing"] == 2 and rec["n_hold_items_differing"] >= 1 and len(items) == 1                              # both count, only the non-HOLD item is listed
    assert (items["scene"] == par.loc[par.index[ni[0]], "scene"]).all() and (items["item_id"] == par.loc[par.index[ni[0]], "item_id"]).all()
    only_hold = par.copy()
    only_hold.loc[only_hold.index[hi[0]], "v_carve_ml"] += 1.0
    s, items, rec = PR.crosscheck_c0(only_hold, mine)
    assert rec["status"] == "FAILED" and len(items) == 0 and rec["n_hold_items_differing"] >= 1                                                            # fails on a HOLD item alone, lists nothing


def test_load_par_filters_to_the_eligible_single_owner_items(tmp_path, world_hold):
    par = par_rows(world_hold, "RF", first_plates(world_hold, 4))
    par.loc[par.index[0], "eligible"] = 0
    par.loc[par.index[1], "n_gt"] = 2
    par.to_csv(tmp_path / "items_S285.csv", index=False)
    got = PR.load_par(tmp_path)
    assert len(got) == len(par) - 2 and got.attrs["dropped"] == {"rows": len(par), "not_eligible_or_n_gt_not_1": 2}
    assert PR.load_par(tmp_path / "nothing") is None
    par.drop(columns=["gate_path"]).to_csv(tmp_path / "items_S285.csv", index=False)
    with pytest.raises(ValueError, match="lacks columns"):
        PR.load_par(tmp_path)


def test_par_frame_drops_hold_unmatched_and_unusable_rows_counted_and_rf_must_be_on_v1_plates(world_hold):
    mine = pd.concat([world_hold.df, world_hold.hold], ignore_index=True)
    v1 = sorted(mine[(mine["set"] == "A") & (mine["recipe"] == "v1")]["scene"].unique())[:6]
    par = par_rows(world_hold, "RF", v1)
    par = pd.concat([par, par.iloc[:1].assign(scene="nowhere")], ignore_index=True)                           # a row without a match in this study
    par.loc[par.index[3], "v_stock_ml"] = np.nan                                                              # a non-finite stock volume: not usable
    d, cnt = PR.par_frame(par, "RF", mine)
    n_hold = int(sum((s_, int(i)) in set(zip(world_hold.hold["scene"], world_hold.hold["item_id"])) for s_, i in zip(par["scene"], par["item_id"])))
    assert cnt["rows"] == len(par) and cnt["unmatched"] == 1 and cnt["hold_excluded"] == n_hold and cnt["not_usable"] in (0, 1) and n_hold > 0
    assert cnt["rows"] == cnt["unmatched"] + cnt["hold_excluded"] + cnt["not_usable"] + len(d) and (d["hold"] == 0).all() and not d["family"].isin(H_FAMS).any()
    assert d["height_med_mm"].isna().all() and d["gate_used"].dtype == bool
    v2 = sorted(mine[(mine["set"] == "A") & (mine["recipe"] == "v2")]["scene"].unique())[:2]
    with pytest.raises(ValueError, match="recipe-v1 plates only"):
        PR.par_frame(par_rows(world_hold, "RF", v1 + v2), "RF", mine)
    PR.par_frame(par_rows(world_hold, "G", v1 + v2), "G", mine)                                                 # G exists for every plate


def test_par_outputs_apply_the_floor_and_the_imputation_to_the_raw_volumes():
    df = pd.DataFrame({"geom_vol_ml": [0.4, 50.0, 30.0], "dual_v_carve": [np.nan, 60.0, np.inf], "dual_v_plane": [np.nan, np.nan, 20.0], "height_med_mm": [np.nan] * 3, "true_vol_ml": [2.0, 50.0, 30.0]})
    params = {p: {} for p in SP.POLICIES} | {"P2": {"b": 0.1}, "P3": {"tau": 40.0}, "P4": {"tau": 20.0, "k": 2}, "P5": {"h": 8.0}, "P6": {"tau": 20.0, "k": 2, "b": 0.1}}
    o, info = PR.par_outputs(df, params)
    assert info == {"p5_evaluable": False, "height_lack_share": 1.0} and np.isnan(o["P5"]).all()
    assert list(o["P0"]) == [1.0, 50.0, 30.0] and list(o["P1"]) == [1.0, 50.0, 20.0]                           # floor at 1 mL, a missing plane volume <- the stock volume
    assert o["P3"][1] == 50.0 and o["P3"][0] == 1.0 and o["P3"][2] == 20.0                                      # s = F(vc): 1 (vc <- vs, floored), 60, 30 (vc <- vs) against tau 40


def test_p5_is_evaluable_on_the_other_sessions_rows_only_when_at_most_five_percent_lack_the_height():
    n = 200
    df = pd.DataFrame({"geom_vol_ml": [50.0] * n, "dual_v_carve": [50.0] * n, "dual_v_plane": [40.0] * n, "height_med_mm": [5.0] * n, "true_vol_ml": [45.0] * n})
    assert PR.p5_evaluable(df) == (True, 0.0)
    df.loc[:9, "height_med_mm"] = np.nan                                                                          # 10 of 200 = 5 %: evaluable (more than 5 % is not)
    assert PR.p5_evaluable(df) == (True, 0.05)
    df.loc[10, "height_med_mm"] = np.nan
    ok, lack = PR.p5_evaluable(df)
    assert ok is False and lack == pytest.approx(11 / 200)
    assert PR.p5_evaluable(df.drop(columns="height_med_mm")) == (False, 1.0)
    params = {p: {} for p in SP.POLICIES} | {"P5": {"h": 8.0}, "P2": {"b": 0.0}, "P3": {"tau": 10.0}, "P4": {"tau": 10.0, "k": 1}, "P6": {"tau": 10.0, "k": 1, "b": 0.0}}
    o, info = PR.par_outputs(df.assign(height_med_mm=np.where(np.arange(n) < 10, np.nan, 5.0)), params)
    assert info["p5_evaluable"] and np.isfinite(o["P5"]).all() and o["P5"][:10].tolist() == [50.0] * 10 and o["P5"][10:].tolist() == [40.0] * 190      # missing height: the stock volume (section 0.5)


def fake_selection(out: Path, candidate="P3", result="P3"):
    params = {p: {} for p in SP.POLICIES} | {"P2": {"b": 0.0}, "P3": {"tau": 30.0}, "P4": {"tau": 30.0, "k": 4}, "P5": {"h": 8.0}, "P6": {"tau": 30.0, "k": 4, "b": 0.0}}
    out.mkdir(parents=True, exist_ok=True)
    (out / "selection.json").write_text(json.dumps({"B": 30, "provenance": {}, "context": {"deployed_params": params},
                                                    "decision": {"candidate": candidate, "result": result, "hold_policies": ["P0", "P2"] + ([candidate] if candidate not in (None, "P0", "P2") else [])}}))


def v1_plates(w):
    return sorted(w.df[(w.df["set"] == "A") & (w.df["recipe"] == "v1")]["scene"].unique())


def flag_case(w, tmp_path, kind, candidate="P3"):
    """RF rows on this study's sealed v1 plates with planted volumes (true volume 10 mL everywhere, so P3 with tau = 30 always switches to plane closing): win (carving over-estimates by 50 %, plane
    closing is exact), none (all three estimators equal), loss (plane closing is the over-estimate), straddle (half of the plates win, half lose); C0 rows = this study's own rows (the cross-check passes)."""
    out = tmp_path / kind
    fake_selection(out, candidate)
    pdir = tmp_path / f"par_{kind}"
    pdir.mkdir()
    rf = par_rows(w, "RF", v1_plates(w), include_hold=False)
    lose = (rf["scene"].str[1:].astype(int) % 4 == 2).to_numpy()                                               # half of the v1 plates
    rf["true_vol_ml"] = 10.0
    if kind == "win":
        rf["v_stock_ml"] = rf["v_carve_ml"] = 15.0
        rf["v_plane_ml"] = 10.0
    elif kind == "none":
        rf["v_stock_ml"] = rf["v_carve_ml"] = rf["v_plane_ml"] = 12.0
    elif kind == "loss":
        rf["v_stock_ml"] = rf["v_carve_ml"] = 10.0
        rf["v_plane_ml"] = 15.0
    elif kind == "straddle":
        rf["v_stock_ml"] = rf["v_carve_ml"] = np.where(lose, 10.0, 15.0)
        rf["v_plane_ml"] = np.where(lose, 15.0, 10.0)
    pd.concat([rf, par_rows(w, "C0", first_plates(w, 6))], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    PR.stage_par(w, out, 30, pdir, verify=False)
    return json.loads((out / "par_flag.json").read_text()), out


@pytest.mark.parametrize("kind,expect", [("win", False), ("none", True), ("loss", True), ("straddle", True)])
def test_the_simulator_poses_only_flag_is_raised_unless_the_interval_lies_below_zero(world_hold, tmp_path, kind, expect):
    pf, out = flag_case(world_hold, tmp_path, kind)
    f = pf["flag"]
    assert pf["crosscheck"]["status"] == "PASS" and f["policy"] == "P3" and f["accepted"] is True and f["simulator_poses_only"] is expect
    if kind == "win":
        assert f["diff_vs_P0"]["hi"] < 0
    if kind == "none":
        assert f["diff_vs_P0"] == {"diff": 0.0, "lo": 0.0, "hi": 0.0}                                          # no effect: an interval at 0 does not lie below 0
    if kind == "loss":
        assert f["diff_vs_P0"]["lo"] > 0
    if kind == "straddle":
        assert f["diff_vs_P0"]["lo"] < 0 < f["diff_vs_P0"]["hi"]
    t = pd.read_csv(out / "par_matched_tables.csv")
    assert set(t["condition"]) == {"RF"} and set(t["plates_of"]) == {"all", "v1"} and t["label"].isna().all()
    assert "P5" not in set(t["policy"]) and set(t[t["ape_scn_lo"].notna()]["policy"]) == {"P0", "P2", "P3"}
    own = pd.read_csv(out / "par_own_rows_T2_ip.csv")
    assert set(own["rows_of"]) == {"all", "v1", "v2"} and set(own["policy"]) == {"P0", "P2", "P3"}


def test_the_flag_is_not_decided_when_the_flag_policy_is_p5_and_the_height_is_missing(world_hold, tmp_path):
    out = tmp_path / "p5"
    fake_selection(out, "P5", "P5")
    pdir = tmp_path / "par_p5"
    pdir.mkdir()
    pd.concat([par_rows(world_hold, "RF", v1_plates(world_hold), include_hold=False), par_rows(world_hold, "C0", first_plates(world_hold, 6))], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    PR.stage_par(world_hold, out, 30, pdir, verify=False)
    pf = json.loads((out / "par_flag.json").read_text())
    assert pf["flag"]["simulator_poses_only"] is None and "not evaluable" in pf["flag"]["note"] and pf["p5"]["RF"]["p5_evaluable"] is False
    assert "P5" not in set(pd.read_csv(out / "par_matched_tables.csv")["policy"])


def test_a_failed_cross_check_labels_the_tables_and_leaves_the_flag_undecided(world_hold, tmp_path):
    out = tmp_path / "failed"
    fake_selection(out)
    pdir = tmp_path / "par_failed"
    pdir.mkdir()
    c0 = par_rows(world_hold, "C0", first_plates(world_hold, 6), include_hold=False)
    c0.loc[c0.index[0], "v_carve_ml"] *= 1.5
    pd.concat([par_rows(world_hold, "RF", v1_plates(world_hold), include_hold=False), c0], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    PR.stage_par(world_hold, out, 30, pdir, verify=False)
    pf = json.loads((out / "par_flag.json").read_text())
    assert pf["crosscheck"]["status"] == "FAILED" and pf["flag"]["simulator_poses_only"] is None and pf["flag"]["note"] == "cross-check failed, not used for the flag" and pf["label"] == PR.LABEL_FAILED
    t = pd.read_csv(out / "par_matched_tables.csv")
    assert (t["label"] == "cross-check failed, not used for the flag").all()


def test_rf_and_g_rows_without_c0_rows_give_a_clean_message_and_are_not_used(world_hold, tmp_path, capsys):
    out = tmp_path / "noc0"
    fake_selection(out)
    pdir = tmp_path / "par_noc0"
    pdir.mkdir()
    pd.concat([par_rows(world_hold, "RF", v1_plates(world_hold), include_hold=False), par_rows(world_hold, "G", None, include_hold=False)], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    PR.stage_par(world_hold, out, 30, pdir, verify=False)
    assert "RF and G rows are not used before the cross-check" in capsys.readouterr().out
    assert "no C0 rows" in (out / "matched_poses.md").read_text() and not (out / "par_matched_tables.csv").exists()
    pf = json.loads((out / "par_flag.json").read_text())
    assert pf["crosscheck"]["status"] == "NO_C0_ROWS" and pf["flag"]["simulator_poses_only"] is None


def test_stage_par_without_any_rows_writes_a_note_and_no_flag(world_hold, tmp_path):
    out = tmp_path / "none"
    fake_selection(out)
    (tmp_path / "empty").mkdir()
    PR.stage_par(world_hold, out, 30, tmp_path / "empty", verify=False)
    assert "undecided" in (out / "matched_poses.md").read_text() and not (out / "par_flag.json").exists()


def test_the_flag_has_nothing_to_flag_when_no_size_rule_is_the_candidate(world_hold, tmp_path):
    pf, _ = flag_case(world_hold, tmp_path, "win", candidate="P2")
    assert pf["flag"]["simulator_poses_only"] is None and "no size-rule candidate" in pf["flag"]["note"]


# ------------------------------------------------------------------ the markdown
def test_the_markdown_renders_every_section_from_the_files(selected, tabled, world_hold, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    p = MD.write_md(out)
    txt = p.read_text()
    for s in ("## Rows", "## Selection scores", "## Decision (amendments A2 and A4)", "## Band-balanced error", "## Guards of every policy", "plates of recipe: v1", "Check sets", "Median of three captures",
              "The four real cells", "Rows per set, cell and band", "replicates dropped"):
        assert s in txt, s
    assert "HOLD items (families not used for fitting)" not in txt and "R1" not in txt
    RUN.stage_hold(world_hold, out, 40, check_git=False)
    txt = MD.write_md(out).read_text()
    assert "HOLD items (families not used for fitting), scored once after the decision" in txt and "HOLD selection score of set A" in txt and "HOLD items by family" in txt
    assert MD.wide_stats(pd.read_csv(out / "fit_by_band.csv"), ["capture", "sensor", "band_true"], ["P0", "P3"]).shape[0] > 0
