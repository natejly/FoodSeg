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
    d.loc[pick(nh & (d.celltag == "A_T0_ip"), 1), "n_gt"] = 0                                                      # an unscored orphan (no GT owner) is counted once, as unscored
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
    assert sum(s["dropped_by_reason"].values()) == s["rows_dropped"] == sum(s["dropped_by_set"].values())                # the reasons partition the dropped rows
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


def test_a_scene_whose_only_item_of_a_family_is_unusable_in_every_cell_still_counts_for_the_leakage_rule():
    d = joined()
    a = d[(d["set"] == "A") & (d["hold"] == 0)].drop_duplicates(["scene", "item_id"])
    once = a.groupby(["scene", "family"]).size()
    scene, fam = next((sc, f) for (sc, f), n in once.items() if n == 1)
    iid = int(a[(a["scene"] == scene) & (a["family"] == fam)]["item_id"].iloc[0])
    d.loc[(d["scene"] == scene) & (d["item_id"] == iid), "scored"] = False                              # unscored in every capture and sensor model: no usable row of that family in the scene
    w = RUN.build_world(d, REAL)
    assert scene in w.scene_map[fam] and scene not in SS.scene_family_map(SS.usable(d))[fam]
    assert not ((w.fit["scene"] == scene) & (w.fit["family"] == fam)).any()                               # the fit rows of the scene hold none of that family
    rec = []
    SS.lofo_outputs(w.fit, w.scene_map, ("P0", "P2"), rec)
    n_train = {f: n for f, n, _ in rec}[fam]
    assert n_train == int(((w.fit["family"] != fam) & ~w.fit["scene"].isin(w.scene_map[fam])).sum()) < int(((w.fit["family"] != fam) & ~w.fit["scene"].isin(SS.scene_family_map(SS.usable(d))[fam])).sum())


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
    dd.loc[i, "dual_v_carve"] = dd.loc[i, "geom_vol_ml"] * 1.0001                                                   # on the carve path the forced-carve volume IS the stock volume (to 1e-6 relative)
    refuse(dd, reports, plates, done, gate, "structure check")
    dd = d.copy()
    dd.loc[dd.index[0], "commit"] = "other"
    refuse(dd, reports, plates, done, gate, "more than one runner commit")
    dd = d.copy()                                                                                                     # a carve-path item without any volume is counted, not refused; one with a stock volume but no carve volume is refused
    i = dd.index[dd["gate_used"] & (dd["celltag"] == "A_T0_ip")][0]
    dd.loc[i, ["geom_vol_ml", "dual_v_carve"]] = np.nan
    rec = RUN.check_inputs(dd, reports, plates, done, gate)
    assert rec["structure"]["scored_nonfinite_stock"] == 1 and rec["structure"]["carve_path_forced_carve_not_stock"] == 0
    dd.loc[i, "geom_vol_ml"] = 10.0
    refuse(dd, reports, plates, done, gate, "structure check")


def test_check_gates_needs_a_pass_for_every_set_used_and_every_scene_graded(tmp_path):
    g = write_gates(tmp_path / "ok")
    assert RUN.check_gates(g, {"A", "B", "C", "D"})["D"]["cells"] == {"D_T0_ip": "PASS", "D_T2_ip": "PASS"}
    assert RUN.check_gates(write_gates(tmp_path / "drift", A={"status": "PASS_DRIFT", "captures": {c: {"status": "PASS_DRIFT", "n_scenes_published": 5, "n_scenes_graded": 5} for c in ("A_T0_ip", "A_T2_ip")}}), {"A"})["A"]["status"] == "PASS_DRIFT"
    with pytest.raises(SystemExit, match="set A is not a pass"):
        RUN.check_gates(write_gates(tmp_path / "fail", A={"status": "FAIL"}), {"A"})
    part = {"status": "PASS", "captures": {"A_T0_ip": {"status": "PASS", "n_scenes_published": 285, "n_scenes_graded": 6}, "A_T2_ip": {"status": "PASS", "n_scenes_published": 285, "n_scenes_graded": 6}}}
    with pytest.raises(SystemExit, match="not fully graded"):
        RUN.check_gates(write_gates(tmp_path / "partial", A=part), {"A"})                                           # the six-plate pre-flight is not the gate of the full set
    nocount = {"status": "PASS", "captures": {"A_T0_ip": {"status": "PASS"}, "A_T2_ip": {"status": "PASS"}}}
    with pytest.raises(SystemExit, match="not fully graded"):
        RUN.check_gates(write_gates(tmp_path / "nocount", A=nocount), {"A"})                                        # a report without scene counts is no proof of a full grading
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


def test_a_selection_made_with_dirty_or_unknown_code_is_refused_by_the_later_stages(selected, world, world_hold, tmp_path):
    sel = json.loads((selected / "selection.json").read_text())
    for state, ok in ((False, True), (True, False), (None, False)):
        s2 = json.loads(json.dumps(sel))
        s2["provenance"]["code_dirty"] = state
        if ok:
            RUN.verify_selection(s2, world, 40)
        else:
            with pytest.raises(SystemExit, match="differs from its commit"):
                RUN.verify_selection(s2, world, 40)
            RUN.verify_selection(s2, world, 40, allow_dirty=True)                                                   # the dry-run flag lets it through
    out = tmp_path / "o"
    shutil.copytree(selected, out)
    s2 = json.loads(json.dumps(sel))
    s2["provenance"]["code_dirty"] = True
    (out / "selection.json").write_text(json.dumps(s2))
    with pytest.raises(SystemExit, match="differs from its commit"):
        RUN.stage_tables(world, out, 40)
    with pytest.raises(SystemExit, match="differs from its commit"):
        RUN.stage_hold(RUN.build_world(joined(), REAL, keep_hold=True), out, 40, check_git=False)
    pdir = tmp_path / "par"
    pdir.mkdir()
    par_rows(world_hold, "C0", first_plates(world_hold, 2)).to_csv(pdir / "items_S285.csv", index=False)
    with pytest.raises(SystemExit, match="differs from its commit"):
        PR.stage_par(world_hold, out, 40, pdir)
    r, g = make_repo(tmp_path)
    (r / RUN.CODE_FILES[0]).unlink()                                                                               # a deleted study file is a dirty state too
    assert RUN.code_state(r)["code_dirty"] is True


def test_select_refuses_a_code_state_that_git_cannot_tell(world, tmp_path):
    r = tmp_path / "nogit"
    for f in RUN.CODE_FILES:
        (r / f).parent.mkdir(parents=True, exist_ok=True)
        (r / f).write_text("# no repository here\n")
    st = RUN.code_state(r)
    assert st["code_dirty"] is None and st["git_head"] is None
    with pytest.raises(SystemExit, match="commit it first"):
        RUN.stage_select(world, tmp_path / "o", 20, repo=r)
    assert not (tmp_path / "o" / "selection.json").exists()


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
    RUN.stage_tables(world, selected, 40, plates3=sorted(world.val["scene"].unique()), allow_dirty=True)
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
    assert fam[fam["policy"] == "P0"].set_index("family")["n"].to_dict() == world.fit.groupby("family").size().to_dict()
    f2 = pd.read_csv(out / "fit_by_family_T2_ip.csv")
    t2 = world.fit[(world.fit["capture"] == "T2") & (world.fit["sensor"] == "ip")]
    assert f2[f2["policy"] == "P0"].set_index("family")["n"].to_dict() == t2.groupby("family").size().to_dict()
    ape0 = SP.ape(SP.floor(t2["geom_vol_ml"].to_numpy(float)), t2["true_vol_ml"].to_numpy(float))
    want = pd.Series(ape0, index=t2.index).groupby(t2["family"]).median().to_dict()                                 # the T0 rows have other numbers: this is the T2 / ip table
    assert f2[f2["policy"] == "P0"].set_index("family")["median_ape"].to_dict() == pytest.approx(want, rel=1e-9)
    assert "ape_fam_lo" not in fam.columns and "ape_scn_lo" in fam.columns
    cnt = pd.read_csv(out / "counts_by_set_cell_band.csv")
    assert cnt["n"].sum() == len(world.df) and set(cnt["set"]) == {"A", "B", "C", "D"}
    tc = pd.read_csv(out / "validation_three_capture.csv")
    assert (tc["n_items"] > 0).all() and {"T2_median_ape", "R2_median_ape", "R3_median_ape", "median3_median_ape"} <= set(tc.columns)
    rc = pd.read_csv(out / "real_cells.csv")
    assert len(rc) == 4 and "P3_ape" in rc.columns


def test_the_table_intervals_are_the_scene_and_family_clustered_intervals_of_the_declared_seeds(tabled, world):
    st = pd.read_csv(tabled / "fit_by_band.csv")
    r = st[(st["recipe"] == "all") & (st["capture"] == "T2") & (st["sensor"] == "ip") & (st["band_true"] == "<10") & (st["policy"] == "P3")].iloc[0]
    d2 = RP.with_all(world.fit, "recipe")
    o2 = RP.tile_outs(SS.lofo_outputs(world.fit, world.scene_map))
    ix = np.where((d2["recipe"] == "all") & (d2["capture"] == "T2") & (d2["sensor"] == "ip") & (d2["true_vol_ml"] < 10))[0]
    vt = d2["true_vol_ml"].to_numpy(float)
    for tag, col, seed in (("scn", "scene", SS.SEED_SCENE), ("fam", "family", SS.SEED_FAMILY)):
        draws = SS.Draws(d2[col].astype(str), 40, seed)
        idx = draws.index(d2[col].astype(str))
        lo, hi = SS.interval(draws.medians(SP.ape(o2["P3"][ix], vt[ix]), idx[ix]))
        assert (r[f"ape_{tag}_lo"], r[f"ape_{tag}_hi"]) == pytest.approx((lo, hi), rel=1e-9)
        d = SS.paired_median_diff(SP.ape(o2["P3"][ix], vt[ix]), SP.ape(o2["P0"][ix], vt[ix]), idx[ix], draws)
        assert (r["d_P0"], r[f"d_P0_{tag}_lo"], r[f"d_P0_{tag}_hi"]) == pytest.approx((d["diff"], d["lo"], d["hi"]), rel=1e-9)


def test_small_groups_get_an_interval_too_by_default():
    d = pd.DataFrame({"scene": ["s1", "s2", "s3", "s4"], "family": list("abab"), "true_vol_ml": [10.0, 10.0, 10.0, 10.0], "grp": ["x", "x", "y", "y"]})
    outs = {"P0": np.array([11.0, 12.0, 11.0, 13.0]), "P3": np.array([10.5, 10.5, 10.5, 10.5])}
    st = RP.error_stats(d, outs, ("P0", "P3"), ["grp"])
    got = RP.add_intervals(st, d, outs, ["grp"], ("P0", "P3"), SS.Draws(d["scene"], 50, 3), "scene")                    # groups of 2 rows
    assert got["n"].max() == 2 and got["ape_scn_lo"].notna().all() and got["d_P0_scn_hi"][got["policy"] == "P3"].notna().all()


def test_stage_tables_refuses_other_rows_other_code_other_b_and_other_parameters(selected, world, monkeypatch):
    sel = json.loads((selected / "selection.json").read_text())
    other = RUN.build_world(joined(1), REAL)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        RUN.verify_selection(sel, other, 40, allow_dirty=True)
    with pytest.raises(SystemExit, match="B = 10 differs"):
        RUN.verify_selection(sel, world, 10, allow_dirty=True)
    RUN.verify_selection(sel, world, 40, allow_dirty=True)
    bad = json.loads(json.dumps(sel))
    bad["provenance"]["code_sha256"][RUN.CODE_FILES[0]] = "0" * 64
    with pytest.raises(SystemExit, match="code differs"):
        RUN.verify_selection(bad, world, 40, allow_dirty=True)
    for delta in (0.01, 1e-5 * abs(sel["context"]["deployed_params"]["P2"]["b"])):
        bad = json.loads(json.dumps(sel))
        bad["context"]["deployed_params"]["P2"]["b"] += delta
        with pytest.raises(SystemExit, match="deployed parameters of P2"):
            RUN.verify_selection(bad, world, 40, allow_dirty=True)
    ok = json.loads(json.dumps(sel))
    ok["context"]["deployed_params"]["P2"]["b"] *= 1 + 1e-12                                                       # a float round trip is not a mismatch
    RUN.verify_selection(ok, world, 40, allow_dirty=True)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        RUN.stage_tables(other, selected, 40, allow_dirty=True)


def test_the_hold_stage_refuses_without_hold_rows_without_a_committed_decision_and_a_second_time(selected, world, world_hold, tabled, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    with pytest.raises(SystemExit, match="HOLD rows were not loaded"):
        RUN.stage_hold(world, out, 40, check_git=False, allow_dirty=True)
    nohold = RUN.build_world(joined().query("hold == 0"), REAL, keep_hold=True)
    with pytest.raises(SystemExit, match="no usable HOLD item"):
        RUN.stage_hold(nohold, out, 40, check_git=False, verify=False)
    with pytest.raises(SystemExit, match="decision files are not committed"):
        RUN.stage_hold(world_hold, out, 40, check_git=True, repo=tmp_path, allow_dirty=True)                                         # tmp_path is not a repository: nothing is tracked
    assert not (out / "hold.json").exists()
    res = RUN.stage_hold(world_hold, out, 40, check_git=False, allow_dirty=True)
    sel = json.loads((out / "selection.json").read_text())
    assert res["policies"] == sel["decision"]["hold_policies"] and set(res["policies"]) <= {"P0", "P2"} | set(SS.SUCCESS_ELIGIBLE) and len(res["policies"]) <= 3
    with pytest.raises(SystemExit, match="runs once"):
        RUN.stage_hold(world_hold, out, 40, check_git=False, allow_dirty=True)
    (out / "hold.json").unlink()                                                                                    # even a leftover table blocks a second run
    with pytest.raises(SystemExit, match="runs once"):
        RUN.stage_hold(world_hold, out, 40, check_git=False, allow_dirty=True)


def test_the_hold_stage_scores_p0_p2_and_the_candidate_by_set_with_the_recipe_split(selected, world_hold, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    RUN.stage_hold(world_hold, out, 40, check_git=False, allow_dirty=True)
    h = json.loads((out / "hold.json").read_text())
    pols = h["policies"]
    sel = json.loads((out / "selection.json").read_text())
    assert pols[:2] == ["P0", "P2"] and set(h["params"]) == set(pols) and h["decision"] == {"candidate": sel["decision"]["candidate"], "result": sel["decision"]["result"],
                                                                                          "label": "selected" if sel["decision"]["result"] else "not selected"}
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


def test_the_hold_stage_uses_the_deployed_parameters_and_refuses_other_rows(selected, world_hold, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    sel = json.loads((out / "selection.json").read_text())
    dep = sel["context"]["deployed_params"]
    poisoned = world_hold.hold.copy()
    poisoned["true_vol_ml"] = poisoned["true_vol_ml"] * 6.0                                                      # the HOLD truths never enter a parameter
    wp = RUN.World(world_hold.df, world_hold.summary, world_hold.real, world_hold.scene_map, poisoned)
    other = tmp_path / "other"
    shutil.copytree(selected, other)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        RUN.stage_hold(RUN.build_world(joined(1), REAL, keep_hold=True), other, 40, check_git=False, allow_dirty=True)           # the stage verifies the selection against its rows
    assert not (other / "hold.json").exists()
    res = RUN.stage_hold(wp, out, 40, check_git=False, allow_dirty=True)
    pols = res["policies"]
    assert all(res["params"][p] == pytest.approx(dep[p]) for p in pols)
    ov = pd.read_csv(out / "hold_overall.csv")
    for p in pols:
        sub = poisoned[(poisoned["set"] == "A") & (poisoned["capture"] == "T2") & (poisoned["sensor"] == "ip")]
        o = SS.outputs(sub, {p: dep[p]})[p]
        r = ov[(ov["set"] == "A") & (ov["recipe"] == "all") & (ov["capture"] == "T2") & (ov["sensor"] == "ip") & (ov["policy"] == p)].iloc[0]
        assert r["median_ape"] == pytest.approx(np.median(SP.ape(o, sub["true_vol_ml"])), rel=1e-9) and r["n"] == len(sub)             # the deployed parameters, the HOLD rows' own errors


def test_the_check_set_tables_use_the_deployed_parameters(tabled, world):
    sel = json.loads((tabled / "selection.json").read_text())
    dep = sel["context"]["deployed_params"]
    for name, df in (("validation_overall", world.val), ("older_overall", world.older)):
        st = pd.read_csv(tabled / f"{name}.csv")
        for p in ("P0", "P2", "P3"):
            for cap, sen in sorted({(c, s_) for c, s_ in zip(df["capture"], df["sensor"])}):
                sub = df[(df["capture"] == cap) & (df["sensor"] == sen)]
                o = SS.outputs(sub, {p: dep[p]})[p]
                r = st[(st["recipe"] == "all") & (st["capture"] == cap) & (st["sensor"] == sen) & (st["policy"] == p)].iloc[0]
                assert r["median_ape"] == pytest.approx(np.median(SP.ape(o, sub["true_vol_ml"])), rel=1e-9) and r["n"] == len(sub), (name, p)


def test_no_output_before_the_hold_stage_depends_on_a_hold_volume(tmp_path):
    """Poison every HOLD volume (true, stock, forced carve, plane: x3) and keep the other session's HOLD rows 1.5 times this study's: every file of check / select / tables / par / md is byte-identical, so no
    aggregate of a HOLD volume (a sum, a maximum of a difference) reaches a file either."""
    texts = []
    for k, scale in enumerate((1.0, 3.0)):
        d = joined()
        for c in ("true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane"):
            d.loc[d["hold"] == 1, c] = d.loc[d["hold"] == 1, c] * scale
        w = RUN.build_world(d, REAL, keep_hold=True)
        out = tmp_path / f"r{k}"
        RUN.stage_check(w, out)
        RUN.stage_select(w, out, 30, allow_dirty=True)
        RUN.stage_tables(w, out, 30, plates3=sorted(w.val["scene"].unique()), allow_dirty=True)
        pdir = tmp_path / f"par{k}"
        pdir.mkdir()
        mine = pd.concat([w.df, w.hold])
        m = mine[(mine["set"] == "A") & (mine["sensor"] == "ip") & mine["scene"].isin(first_plates(w, 6))]
        hold_row = (m["hold"] == 1).to_numpy()
        k_ = np.where(hold_row, 1.5, 1.0)                                                                           # the stock volume differs by a factor (the absolute difference grows with the scale) ...
        add_ = np.where(hold_row, 5.0, 0.0)                                                                         # ... the forced-carve volume by 5 mL (the relative difference falls with the scale)
        pd.DataFrame({"set": "S285", "capture": m["capture"].to_numpy(), "condition": "C0", "scene": m["scene"].to_numpy(), "item_id": m["item_id"].astype(int).to_numpy(), "true_vol_ml": m["true_vol_ml"].to_numpy(),
                      "v_stock_ml": m["geom_vol_ml"].to_numpy() * k_, "v_carve_ml": m["dual_v_carve"].to_numpy() + add_, "v_plane_ml": m["dual_v_plane"].to_numpy(),
                      "gate_path": np.where(m["gate_used"].to_numpy(), "carve", "plane"), "n_gt": 1, "scored": 1, "eligible": 1}).to_csv(pdir / "items_S285.csv", index=False)
        PR.stage_par(w, out, 30, pdir, allow_dirty=True)
        MD.write_md(out)
        texts.append({f.name: f.read_text() for f in sorted(out.iterdir())})
    assert set(texts[0]) == set(texts[1])
    cc = json.loads(texts[0]["par_crosscheck.json"])
    assert cc["status"] == "FAILED" and cc["n_hold_items_differing"] > 0                                          # the HOLD items do differ between the sessions: counted
    for name in texts[0]:
        assert texts[0][name] == texts[1][name], name


def test_no_output_before_the_hold_stage_names_a_hold_family_or_lists_a_hold_volume(tmp_path):
    d = joined(magic=True)
    w = RUN.build_world(d, REAL, keep_hold=False)
    out = tmp_path / "res"
    RUN.stage_select(w, out, 30, allow_dirty=True)
    RUN.stage_tables(w, out, 30, plates3=sorted(w.val["scene"].unique()), allow_dirty=True)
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
    PR.stage_par(wh, out, 30, pdir, allow_dirty=True)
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
    assert list(rt["P0_ape"]) == pytest.approx([100 * abs(a - t) / t for a, t in zip(REAL["vs"], REAL["truth_ml"])]) and list(rt["P0_signed"]) == pytest.approx([100 * (a - t) / t for a, t in zip(REAL["vs"], REAL["truth_ml"])])
    assert list(rt["P1_ml"]) == pytest.approx(list(REAL["vp"])) and rt["P1_signed"].iloc[2] == pytest.approx(100 * (221.3 - 252.0) / 252.0) and list(rt["truth_ml"]) == list(REAL["truth_ml"])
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
    big_hold = par.copy()                                                                                   # a HOLD item that differs by 1000 mL: counted as a difference, its size is in no number written
    big_hold.loc[big_hold.index[hi[0]], "v_carve_ml"] += 1000.0
    big_hold.loc[big_hold.index[ni[0]], "v_carve_ml"] += 1.0
    s2, _, rec2 = PR.crosscheck_c0(big_hold, mine)
    assert rec2["max_abs_ml"] == pytest.approx(1.0) and s2[s2["column"] == "carve"]["max_abs_ml"].max() == pytest.approx(1.0) and rec2["n_items_differing"] == 2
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
    assert (d["path"] == d["gate_path"]).all() and set(d["path"]) == {"carve", "plane"}                                      # path = PAR's gate path of the item
    assert (d["recipe"] == "v1").all()                                                                           # RF rows are all on v1 plates: its "all" table is its "v1" table
    ok = PR.par_frame(par.assign(recipe="v1"), "RF", mine)[1]                                                  # PAR's own recipe field agrees with the metadata join
    assert ok == cnt
    with pytest.raises(ValueError, match="recipe that differs"):
        PR.par_frame(par.assign(recipe="v2"), "RF", mine)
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


def flag_case(w, tmp_path, kind, candidate="P3", t0_kind=None, result="same"):
    """RF rows on this study's sealed v1 plates with planted volumes (true volume 10 mL everywhere, so P3 with tau = 30 always switches to plane closing): win (carving over-estimates by 50 %, plane
    closing is exact), none (all three estimators equal), loss (plane closing is the over-estimate), straddle (half of the plates win, half lose); C0 rows = this study's own rows (the cross-check passes)."""
    out = tmp_path / kind
    fake_selection(out, candidate, candidate if result == "same" else result)
    pdir = tmp_path / f"par_{kind}"
    pdir.mkdir()
    rf = par_rows(w, "RF", v1_plates(w), include_hold=False)
    lose = (rf["scene"].str[1:].astype(int) % 4 == 2).to_numpy()                                               # half of the v1 plates
    rf["true_vol_ml"] = 10.0
    for cap, k in (("T2", kind), ("T0", t0_kind or kind)):
        m = (rf["capture"] == cap).to_numpy()
        if k == "win":
            st, pl = np.full(len(rf), 15.0), np.full(len(rf), 10.0)
        elif k == "none":
            st, pl = np.full(len(rf), 12.0), np.full(len(rf), 12.0)
        elif k == "loss":
            st, pl = np.full(len(rf), 10.0), np.full(len(rf), 15.0)
        elif k == "straddle":
            st, pl = np.where(lose, 10.0, 15.0), np.where(lose, 15.0, 10.0)
        rf.loc[m, "v_stock_ml"] = rf.loc[m, "v_carve_ml"] = st[m]
        rf.loc[m, "v_plane_ml"] = pl[m]
    pd.concat([rf, par_rows(w, "C0", first_plates(w, 6))], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    PR.stage_par(w, out, 30, pdir, verify=False)
    return json.loads((out / "par_flag.json").read_text()), out


@pytest.mark.parametrize("kind,expect", [("win", False), ("none", True), ("loss", True), ("straddle", True)])
def test_the_simulator_poses_only_flag_is_raised_unless_the_interval_lies_below_zero(world_hold, tmp_path, kind, expect):
    pf, out = flag_case(world_hold, tmp_path, kind)
    f = pf["flag"]
    assert pf["crosscheck"]["status"] == "PASS" and f["policy"] == "P3" and f["accepted"] is True and f["simulator_poses_only"] is expect
    assert pf["empty_parts"] == ["RF/v2"]                                                                           # RF has no row on a v2 plate: the empty table is recorded, not skipped silently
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


def test_the_flag_is_decided_on_the_t2_capture_not_on_t0(world_hold, tmp_path):
    pf, _ = flag_case(world_hold, tmp_path / "a", "win", t0_kind="loss")                                         # T2 wins, T0 loses: decided on T2
    assert pf["flag"]["simulator_poses_only"] is False and pf["flag"]["diff_vs_P0"]["hi"] < 0
    pf, _ = flag_case(world_hold, tmp_path / "b", "loss", t0_kind="win")
    assert pf["flag"]["simulator_poses_only"] is True and pf["flag"]["diff_vs_P0"]["lo"] > 0
    n_t2 = int(((world_hold.df["set"] == "A") & (world_hold.df["capture"] == "T2") & (world_hold.df["sensor"] == "ip") & world_hold.df["scene"].isin(v1_plates(world_hold))).sum())
    assert pf["flag"]["rows"] == n_t2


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


def test_stage_par_refuses_rows_that_are_not_those_of_the_selection(selected, tmp_path):
    other = RUN.build_world(joined(1), REAL, keep_hold=True)
    out = tmp_path / "res"
    shutil.copytree(selected, out)
    pdir = tmp_path / "par"
    pdir.mkdir()
    pd.concat([par_rows(other, "C0", first_plates(other, 6))], ignore_index=True).to_csv(pdir / "items_S285.csv", index=False)
    with pytest.raises(SystemExit, match="FIT rows differ"):
        PR.stage_par(other, out, 40, pdir, allow_dirty=True)


def test_the_flag_is_computed_for_the_candidate_even_when_the_success_condition_failed(world_hold, tmp_path):
    out = tmp_path / "x"
    pf, out = flag_case(world_hold, tmp_path, "win", result=None)
    assert pf["flag"]["policy"] == "P3" and pf["flag"]["accepted"] is False and pf["flag"]["simulator_poses_only"] is False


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
    RUN.stage_hold(world_hold, out, 40, check_git=False, allow_dirty=True)
    txt = MD.write_md(out).read_text()
    assert "HOLD items (families not used for fitting), scored once after the decision" in txt and "HOLD selection score of set A" in txt and "HOLD items by family" in txt
    assert MD.wide_stats(pd.read_csv(out / "fit_by_band.csv"), ["capture", "sensor", "band_true"], ["P0", "P3"]).shape[0] > 0


# ------------------------------------------------------------------ pins, hashes, wiring, numbers that reach the files
def test_the_declared_driver_constants():
    assert RUN.SEALED_CELLS == ("A_T0_ip", "A_T2_ip", "A_T2_v3b") and RUN.TRAIN_CELLS == ("B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b") and RUN.EXPECT_SEALED == 285
    assert RUN.FIT_CELLS == RUN.SEALED_CELLS + RUN.TRAIN_CELLS and RUN.GATE_PASS == ("PASS", "PASS_DRIFT")
    assert RUN.GATE_FILES == {"A": ("identity_sealed.json", ("A_T0_ip", "A_T2_ip")), "C": ("identity_valid.json", ("C_T2_ip",)), "D": ("identity_lowring.json", ("D_T0_ip", "D_T2_ip"))}
    assert set(RUN.CODE_FILES) == {f"pipeline/eval/{n}.py" for n in ("size_policy", "size_policy_study", "size_policy_run", "size_policy_report", "size_policy_par", "size_policy_md", "szp_meta")}
    assert all((RUN.REPO / f).exists() for f in RUN.CODE_FILES)
    assert set(RUN.DECISION_FILES) == {"selection.json", "decision.txt", "scores.csv", "band_balanced.csv", "guards.csv", "deployed_params.json", "rows_summary.json", "lofo_folds.csv"}


def test_the_fit_rows_hash_covers_every_number_the_fit_and_the_selection_read(world):
    fit = world.fit
    base = RUN.fit_rows_sha256(fit)
    assert RUN.fit_rows_sha256(fit.sample(frac=1.0, random_state=3)) == base                                    # row order does not matter
    assert RUN.fit_rows_sha256(fit.assign(gt_convexity=0.1, recipe="v9")) == base                                # columns the fit does not read do not matter
    for col in ("true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane", "height_med_mm"):
        f = fit.copy()
        f.loc[f.index[7], col] = f.loc[f.index[7], col] * 1.0000001
        assert RUN.fit_rows_sha256(f) != base, col
    for col, val in (("family", "zzz"), ("scene", "s_zz"), ("item_id", 99999), ("celltag", "A_T0_zz")):
        f = fit.copy()
        f.loc[f.index[7], col] = val
        assert RUN.fit_rows_sha256(f) != base, col
    assert RUN.fit_rows_sha256(fit.iloc[:-1]) != base


def test_main_wires_the_stages_the_defaults_the_hold_rows_and_the_b_of_the_selection(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(RUN, "load_world", lambda *a, **k: calls.append(("load", a, k)) or "W")
    monkeypatch.setattr(RUN, "stage_check", lambda w, out: calls.append(("check", out)))
    monkeypatch.setattr(RUN, "stage_select", lambda w, out, B, allow_dirty=False: calls.append(("select", out, B, allow_dirty)))
    monkeypatch.setattr(RUN, "stage_tables", lambda w, out, B, allow_dirty=False: calls.append(("tables", out, B, allow_dirty)))
    monkeypatch.setattr(RUN, "stage_hold", lambda w, out, B, repo=None, allow_dirty=False: calls.append(("hold", out, B, repo, allow_dirty)))
    monkeypatch.setattr(PR, "stage_par", lambda w, out, B, par_dir, allow_dirty=False: calls.append(("par", out, B, par_dir, allow_dirty)))
    monkeypatch.setattr(MD, "write_md", lambda out: calls.append(("md", out)))
    out = tmp_path / "o"
    out.mkdir()
    RUN.main(["check", "--out", str(out)])
    RUN.main(["select", "--out", str(out), "--allow-dirty"])
    assert calls[1] == ("check", out) and calls[3] == ("select", out, 10000, True)
    assert calls[0][2]["keep_hold"] is False and calls[2][2]["keep_hold"] is False and calls[0][2]["check"] if "check" in calls[0][2] else True
    (out / "selection.json").write_text(json.dumps({"B": 77}))
    calls.clear()
    for st in ("tables", "hold", "par"):
        RUN.main([st, "--out", str(out), "--par-dir", str(tmp_path / "p")])
    assert [c[0] for c in calls if c[0] != "load"] == ["tables", "hold", "par"] and [c[2] for c in calls if c[0] in ("tables", "hold", "par")] == [77, 77, 77]
    assert [c for c in calls if c[0] == "hold"][0][3] == RUN.REPO                                              # the decision must be committed in this repository
    assert [c[2]["keep_hold"] for c in calls if c[0] == "load"] == [False, True, True]                      # the HOLD rows are loaded only by the hold stage and the cross-check
    calls.clear()
    for st in ("tables", "hold", "par"):                                                                            # --allow-dirty reaches every later stage
        RUN.main([st, "--out", str(out), "--par-dir", str(tmp_path / "p"), "--allow-dirty"])
    assert [c[-1] for c in calls if c[0] in ("tables", "hold", "par")] == [True, True, True]
    calls.clear()
    RUN.main(["select", "--out", str(out), "--B", "5"])
    assert [c for c in calls if c[0] == "select"] == [("select", out, 5, False)]
    calls.clear()
    RUN.main(["md", "--out", str(out)])
    assert calls == [("md", out)]
    a = RUN.build_parser().parse_args(["select"])
    assert [p.name for p in a.items] == ["ACD_items.csv", "B_items.csv"] and [p.name for p in a.reports] == ["ACD_report.json", "B_report.json"]
    assert a.train_plates.name == "train_plates_both.txt" and a.train_done.name == "DONE" and a.gate_dir.name == "gate" and a.out == RUN.REPO / "results/sizepolicy" and a.B is None and a.allow_dirty is False and a.decision_repo == RUN.REPO


def test_merge_reports_unites_the_collector_reports_and_notes_a_missing_cells_list():
    r1 = {"celltags": {"A": {"missing": []}}, "errors": {"A/s1": "boom"}, "missing_cells": [], "n_error_cells": 1}
    r2 = {"celltags": {"B": {"missing": []}}, "errors": {"B/s2": "bad"}, "missing_cells": ["B/s9"], "n_error_cells": 1}
    m = RUN.merge_reports([r1, r2])
    assert set(m["celltags"]) == {"A", "B"} and m["errors"] == {"A/s1": "boom", "B/s2": "bad"} and m["missing_cells"] == ["B/s9"] and m["n_error_cells"] == 2 and m["has_missing_key"] is True
    assert RUN.merge_reports([r1, {k: v for k, v in r2.items() if k != "missing_cells"}])["has_missing_key"] is False


def test_the_scores_and_guards_files_carry_the_context_numbers_under_the_right_interval_kind(selected):
    ctx = json.loads((selected / "selection.json").read_text())["context"]
    sc = pd.read_csv(selected / "scores.csv").set_index("policy")
    for p in SP.POLICIES:
        for k, tag in (("family", "fam"), ("scene", "scn")):
            ci = ctx["score_ci"][k][p]
            assert (sc.loc[p, f"score_{tag}_lo"], sc.loc[p, f"score_{tag}_hi"]) == pytest.approx((ci["lo"], ci["hi"]), rel=1e-9)
            for ref in ("P0", "P2"):
                d = ctx["score_diff"][k][p][ref]
                assert (sc.loc[p, f"d_{ref}"], sc.loc[p, f"d_{ref}_{tag}_lo"], sc.loc[p, f"d_{ref}_{tag}_hi"]) == pytest.approx((d["diff"], d["lo"], d["hi"]), rel=1e-9)
            for t, v in ctx["table_ci"][k][p].items():
                assert (sc.loc[p, t], sc.loc[p, f"{t}_{tag}_lo"], sc.loc[p, f"{t}_{tag}_hi"]) == pytest.approx((v["median"], v["lo"], v["hi"]), rel=1e-9)
    gd = pd.read_csv(selected / "guards.csv").set_index("policy")
    for p in SP.POLICIES:
        g = ctx["guards"][p]
        for t, v in g["big"]["tables"].items():
            assert gd.loc[p, f"g1_{t}_n"] == v["n"] and (np.isnan(v["diff"]) or gd.loc[p, f"g1_{t}_diff"] == pytest.approx(v["diff"]))
        assert gd.loc[p, "g2_diff"] == pytest.approx(g["validation"]["diff"]) and gd.loc[p, "g3_max_diff"] == pytest.approx(g["real"]["max_diff"]) and bool(gd.loc[p, "all_ok"]) == g["ok"]
        for t, v in g["signed"]["signed_median"].items():
            assert gd.loc[p, f"g4_{t}"] == pytest.approx(v)
        assert [bool(gd.loc[p, c]) for c in ("g1_ok", "g2_ok", "g3_ok", "g4_ok")] == [g[k]["ok"] for k in SS.GUARDS]
        assert [gd.loc[p, f"g3_cell{i + 1}_diff"] for i in range(4)] == pytest.approx(g["real"]["per_cell_diff"])


def test_the_markdown_carries_the_numbers_of_the_files(selected, tabled, tmp_path):
    out = tmp_path / "res"
    shutil.copytree(tabled, out)
    txt = MD.write_md(out).read_text()
    sel = json.loads((out / "selection.json").read_text())
    rs = json.loads((out / "rows_summary.json").read_text())
    assert RP.decision_text(sel["decision"]) in txt and f"Rows collected {rs['rows_collected']}" in txt and json.dumps(rs["dropped_by_reason"]) in txt and sel["provenance"]["fit_rows_sha256"][:16] in txt
    scs = pd.read_csv(out / "scores.csv").set_index("policy")
    for p in SP.POLICIES:
        assert f"| {p} | {scs.loc[p, 'params']} | {sel['context']['scores'][p]:.2f} |" in txt
    st = pd.read_csv(out / "fit_by_band.csv")
    r = st[(st["recipe"] == "all") & (st["capture"] == "T2") & (st["sensor"] == "ip") & (st["band_true"] == "<10") & (st["policy"] == "P3")].iloc[0]
    assert RP.interval_text(r["median_ape"], r["ape_scn_lo"], r["ape_scn_hi"], 1) in txt and RP.interval_text(r["d_P0"], r["d_P0_scn_lo"], r["d_P0_scn_hi"], 1, True) in txt
    assert RP.interval_text(r["d_P0"], r["d_P0_fam_lo"], r["d_P0_fam_hi"], 1, True) in txt
    q = st[(st["recipe"] == "all") & st["ape_scn_lo"].notna()]                                                        # a group whose scene- and family-clustered interval texts differ: the column shows the scene one
    q = q[[RP.interval_text(a, b, c, 1) != RP.interval_text(a, d_, e, 1) for a, b, c, d_, e in zip(q["median_ape"], q["ape_scn_lo"], q["ape_scn_hi"], q["ape_fam_lo"], q["ape_fam_hi"])]]
    assert len(q) > 0
    scn_txt = {RP.interval_text(a, b, c, 1) for a, b, c in zip(q["median_ape"], q["ape_scn_lo"], q["ape_scn_hi"])}
    assert all(t in txt for t in scn_txt)
    bb = pd.read_csv(out / "band_balanced.csv")
    q = bb[(bb["recipe"] == "all") & (bb["policy"] == "P3") & (bb["table"] == "worse")].iloc[0]
    assert RP.interval_text(q["bb"], q["lo"], q["hi"], 2) in txt and "**plates of recipe: v2**" in txt


def test_the_own_rows_table_of_the_matched_pose_stage_is_the_deployed_parameters_on_the_sealed_t2_rows(world_hold, tmp_path):
    _, out = flag_case(world_hold, tmp_path, "win")
    own = pd.read_csv(out / "par_own_rows_T2_ip.csv")
    d = world_hold.df[(world_hold.df["set"] == "A") & (world_hold.df["celltag"] == "A_T2_ip")]
    params = json.loads((out / "selection.json").read_text())["context"]["deployed_params"]
    for part in ("all", "v1", "v2"):
        dd = d if part == "all" else d[d["recipe"] == part]
        for p in ("P0", "P2", "P3"):
            q = own[(own["rows_of"] == part) & (own["policy"] == p)].iloc[0]
            o = SS.outputs(dd, {p: params[p]})[p]
            assert q["n"] == len(dd) and q["plates"] == dd["scene"].nunique() and q["median_ape"] == pytest.approx(np.median(SP.ape(o, dd["true_vol_ml"])), rel=1e-9)
            assert q["median_signed"] == pytest.approx(np.median(SP.signed(o, dd["true_vol_ml"])), rel=1e-9)
            if p != "P0":
                assert np.isfinite(q["d_P0"]) and q["d_P0"] == pytest.approx(np.median(SP.ape(o, dd["true_vol_ml"])) - np.median(SP.ape(SS.outputs(dd, {"P0": {}})["P0"], dd["true_vol_ml"])), rel=1e-9)
    t = pd.read_csv(out / "par_matched_tables.csv")
    r = t[(t["plates_of"] == "all") & (t["policy"] == "P3") & (t["capture"] == "T2")].iloc[0]
    assert r["n"] > 0 and r["median_ape"] == pytest.approx(0.0, abs=1e-9) and r["d_P0"] == pytest.approx(-50.0)                # the planted win: P3 exact, P0 off by 50 %
    pf = json.loads((out / "par_flag.json").read_text())
    assert pf["rows_dropped"]["by_condition"]["RF"]["rows"] > 0 and pf["rows_dropped"]["par_file"]["rows"] > 0 and pf["p5"]["RF"]["p5_evaluable"] is False


# ------------------------------------------------------------------ load_world end to end on a miniature repository (synthetic metadata, collector-format rows)
def mini_repo(tmp_path, d):
    """A repository directory with the committed summaries of the sets in the layout eval.szp_meta reads, built from the synthetic rows `d`, and the collector-format items file."""
    r = tmp_path / "mini"
    (r / "results/confirm/sealed").mkdir(parents=True)
    (r / "results/valcap").mkdir(parents=True)
    (r / "results/lowring/dev").mkdir(parents=True)
    (r / "results/frozen2").mkdir(parents=True)
    (r / "results/frozen2/hold_families.txt").write_text("\n".join(H_FAMS) + "  \n")                                                       # a trailing blank
    a = d[d["set"] == "A"].drop_duplicates(["scene", "item_id"])
    (r / "results/confirm/sealed/META.json").write_text(json.dumps({"items": {f"{s}:{i}": {"family": f, "category": f, "mesh": "m", "family_fresh": True, "mass_suspect": False} for s, i, f in zip(a["scene"], a["item_id"], a["family"])},
                                                                    "scenes": {s: {"recipe": rc} for s, rc in zip(a["scene"], a["recipe"])}}))
    def summ(sub):
        sub = sub.drop_duplicates(["scene", "item_id"])
        return {"scenes": {s: {"recipe": g["recipe"].iloc[0], "layout": None, "stratum": None, "items": [{"id": int(i), "family": f, "category": f, "mesh": "m", "family_fresh": True, "mass_suspect": False} for i, f in zip(g["item_id"], g["family"])]} for s, g in sub.groupby("scene")}}
    (r / "results/valcap/valcap_summary.json").write_text(json.dumps(summ(d[d["set"] == "C"])))
    (tmp_path / "traincap_summary.json").write_text(json.dumps(summ(d[d["set"] == "B"])))
    dd = d[(d["set"] == "D") & (d["celltag"] == "D_T0_ip")].drop_duplicates(["scene", "item_id"])
    pd.DataFrame({"arm": "T0", "rung": "B", "scene": dd["scene"], "id": dd["item_id"], "name": dd["family"]}).to_csv(r / "results/lowring/dev/items.csv", index=False)
    items = d.drop(columns=["family", "hold", "recipe"])
    for c in ("family", "category", "mesh", "recipe"):
        items[c] = ""                                                                                                                   # the collector's empty metadata columns
    items.to_csv(tmp_path / "items.csv", index=False)
    return r


def test_load_world_reads_the_collected_rows_checks_them_joins_the_metadata_and_splits_the_hold_items(tmp_path, monkeypatch):
    monkeypatch.setattr(RUN, "EXPECT_SEALED", 50)
    d = joined()
    repo = mini_repo(tmp_path, d)
    reports = tmp_path / "report.json"
    reports.write_text(json.dumps({"celltags": {t: {"missing": []} for t in sorted(set(d["celltag"]))}, "errors": {}, "missing_cells": [], "n_error_cells": 0}))
    plates = tmp_path / "plates.txt"
    plates.write_text("\n".join(sorted(set(d[d["set"] == "B"]["scene"]))) + "\n")
    done = tmp_path / "DONE"
    done.write_text("COMPLETE 40\n")
    gate = write_gates(tmp_path / "gate")
    kw = dict(repo=repo, reports=[reports], train_plates=plates, train_done=done, gate_dir=gate, expect_hold=3)
    w = RUN.load_world([tmp_path / "items.csv"], tmp_path / "traincap_summary.json", **kw)
    ref = RUN.build_world(d, None)
    assert w.hold is None and w.real is None and len(w.df) == len(ref.df) and w.summary["rows_hold_collected"] == ref.summary["rows_hold_collected"]
    key = ["celltag", "scene", "item_id"]
    a, b = w.df.sort_values(key).reset_index(drop=True), ref.df.sort_values(key).reset_index(drop=True)
    for c in ("family", "recipe", "hold", "band_true", "path"):
        assert a[c].astype(str).tolist() == b[c].astype(str).tolist(), c
    for c in ("true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane"):
        assert np.allclose(a[c], b[c], rtol=1e-12, atol=0), c
    assert w.scene_map == ref.scene_map and w.summary["checks"]["sealed_scenes"]["n"] == 50 and w.summary["checks"]["train_scenes"]["n"] == 40
    assert set(w.summary["inputs"]) == {str(tmp_path / "items.csv"), str(reports), str(tmp_path / "traincap_summary.json")} and all(len(v) == 64 for v in w.summary["inputs"].values())
    wh = RUN.load_world([tmp_path / "items.csv"], tmp_path / "traincap_summary.json", keep_hold=True, **kw)
    assert wh.hold is not None and len(wh.hold) == ref.summary["roles"]["HOLD"] and set(wh.hold["set"]) == {"A", "C", "D"}
    for k in ("train_plates", "train_done", "gate_dir"):                                                                                  # a missing input is a refusal, not a silent skip
        with pytest.raises(SystemExit):
            RUN.load_world([tmp_path / "items.csv"], tmp_path / "traincap_summary.json", **{**kw, k: tmp_path / "nowhere" if k != "gate_dir" else None})
    with pytest.raises(SystemExit, match="missing_cells"):
        reports.write_text(json.dumps({"celltags": {t: {"missing": []} for t in sorted(set(d["celltag"]))}, "errors": {}, "n_error_cells": 0}))
        RUN.load_world([tmp_path / "items.csv"], tmp_path / "traincap_summary.json", **kw)
