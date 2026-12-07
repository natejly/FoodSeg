"""pipeline/tools/mf3d_tv_identity.py: the identity check of the single-food replay rows against the volumes the benchmark published.  Synthetic files only (four development scenes); each deliberate defect must be
caught by exactly the count that names it.  The scorer fixture holds ONLY the five columns the tool reads (arm, scene, found, row_item, V_hat): the tool needs no truth column."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import mf3d_tv_identity as M  # noqa: E402

DEV = ["s998000", "s998001", "s998002", "s998003"]
ROW_COLS = ["root_tag", "arm", "capture", "variant", "scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane", "v_env", "gate_path", "footprint_cm2", "height_mm", "identity_why", "identity_pass",
            "identity_ok", "audit_ok", "inputs_ok", "identity_conflict", "geom_equal", "row_status", "cell_status", "kind"]
PAR_COLS = ["arm", "scene", "cap", "role", "pred_item", "pred_volume_ml", "volume_envelope_ml", "footprint_cm2", "height_mm", "pred_name", "gate_used"]
SC_COLS = ["arm", "scene", "found", "row_item", "V_hat"]
# (scene, item, role, name, v_stock, v_carve, v_plane, v_env, gate, footprint, height)
ITEMS = [("s998000", 1, "scored", "apple", 200.0, 200.0, 190.0, 260.0, "carve", 40.0, 55.0),
         ("s998001", 1, "scored", "rice", 120.5, 120.5, 100.0, 150.0, "carve", 30.0, 25.0),
         ("s998001", 2, "extra", "rice", 3.25, 3.25, 2.0, 4.0, "carve", 5.0, 9.0),
         ("s998002", 1, "scored", "steak", 150.0, 140.0, 150.0, 150.0, "plane", 35.0, 20.0),
         ("s998003", 1, "scored", "leaf", -0.5, 1.5, "", -0.5, "plane", 10.0, 1.0)]       # the last one: a row of amendment A1 (plane volume empty, envelope not above 0, plane path, v_stock = v_env)


def row(arm, cap, it, tag):
    s, i, role, name, vs, vc, vp, ve, gate, fp, h = it
    a1 = vp == ""
    return {"root_tag": tag, "arm": arm, "capture": cap, "variant": "iphone_v2", "scene": s, "chain_item_id": i, "item_name": name, "v_stock": vs, "v_carve": vc, "v_plane": vp, "v_env": ve, "gate_path": gate,
            "footprint_cm2": fp, "height_mm": h, "identity_why": "the chain's volume is not the plane-closing volume" if a1 else "", "identity_pass": "False" if a1 else "True", "identity_ok": "False" if a1 else "True",
            "audit_ok": "False" if a1 else "True", "inputs_ok": "True", "identity_conflict": "False", "geom_equal": "True", "row_status": "ok", "cell_status": "ok", "kind": "single"}


def write(path, cols, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def files(tmp_path):
    def scaled(it, k):                                                                                    # the BASE arm's volumes differ from FROZEN1's by 1 %, except the A1 row (v_stock = v_env there)
        return it if it[6] == "" else (it[0], it[1], it[2], it[3], it[4] * k, it[5], it[6], it[7], it[8], it[9], it[10])
    rows = {"FROZEN1": [row("FROZEN1", "T2", it, "single_frozen1") for it in ITEMS], "BASE": [row("BASE", "T0", scaled(it, 1.01), "single_base") for it in ITEMS]}
    par, sc = [], []
    for arm, cap in (("FROZEN1", "T2"), ("BASE", "T0")):
        for it in ITEMS:
            s, i, role, name, vs, vc, vp, ve, gate, fp, h = scaled(it, 1.0 if arm == "FROZEN1" else 1.01)
            par.append({"arm": arm, "scene": s, "cap": cap, "role": role, "pred_item": i, "pred_volume_ml": vs, "volume_envelope_ml": ve, "footprint_cm2": fp, "height_mm": h, "pred_name": name,
                        "gate_used": "plane_closing" if gate == "plane" else "carve"})
            if role == "scored":
                sc.append({"arm": arm, "scene": s, "found": 1, "row_item": i, "V_hat": vs})
    write(tmp_path / "frozen1.csv", ROW_COLS, rows["FROZEN1"])
    write(tmp_path / "base.csv", ROW_COLS, rows["BASE"])
    write(tmp_path / "par.csv", PAR_COLS, par)
    write(tmp_path / "scorer.csv", SC_COLS, sc)
    (tmp_path / "dev.txt").write_text("\n".join(DEV) + "\n")
    return tmp_path


def run(d, which=("frozen1", "base"), out="identity.json", items=False, full=False):
    args = []
    for w in which:
        args += ["--rows", str(d / f"{w}.csv")]
    args += ["--scorer", str(d / "scorer.csv"), "--par", str(d / "par.csv"), "--dev", str(d / "dev.txt"), "--out", str(d / out)]
    if items:
        args += ["--items-dir", str(d / "items")]
    if full:
        args += ["--full"]
    rc = M.main(args)
    return rc, json.loads((d / out).read_text())


def edit(d, name, fn):
    p = d / name
    with open(p, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    fn(rows)                                                                                              # edits the rows in place (the return value is not used)
    write(p, cols, rows)


def test_a_clean_pair_of_roots_passes_and_counts_the_a1_row(files):
    rc, res = run(files, items=True)
    assert rc == 0 and res["identity_ok_all_roots"] is True and len(res["roots"]) == 2
    b = res["roots"][0]
    assert (b["arm"], b["capture"], b["rows"], b["scenes_in_rows"], b["extras_among_rows"]) == ("FROZEN1", "T2", 5, 4, 1)
    assert b["scorer"]["scored_items"] == 4 == b["scorer"]["v_stock_equal_to_V_hat"] and b["scorer"]["max_rel_diff"] == 0.0
    assert b["per_item_table"]["items_in_both"] == 5 and b["per_item_table"]["v_stock_ok_count"] == 5 and b["per_item_table"]["items_only_in_replay_rows"] == []
    assert b["a1_rows_count"] == 1 and b["a1_rows_passing_by_the_rule"] == 1 and b["a1_rows"][0]["gate_path"] == "plane" and b["empty_plane_volume_rows"] == 1
    assert b["failing_rows_count"] == 0 and b["flags"]["identity_pass"] == {"False": 1, "True": 4}
    assert res["roots"][1]["arm"] == "BASE" and res["roots"][1]["identity_ok"] is True        # each arm is joined to its own published rows only
    lines = (files / "items/identity_items_single_frozen1.csv").read_text().splitlines()
    assert len(lines) == 6 and "v_stock_ok" in lines[0]


def test_a_volume_off_by_1e4_relative_is_caught_by_both_published_sources(files):
    edit(files, "frozen1.csv", lambda rs: rs[1].update(v_stock="120.51205"))
    rc, res = run(files, which=("frozen1",))
    b = res["roots"][0]
    assert rc == 6 and b["identity_ok"] is False
    assert b["scorer"]["v_stock_equal_to_V_hat"] == 3 and b["per_item_table"]["v_stock_ok_count"] == 4 and b["scorer"]["max_rel_diff"] > 1e-5


def test_the_tolerance_is_one_in_a_million_relative(files):
    edit(files, "frozen1.csv", lambda rs: rs[0].update(v_stock=str(200.0 * (1 + 5e-7))))
    assert run(files, which=("frozen1",))[1]["roots"][0]["identity_ok"] is True
    edit(files, "frozen1.csv", lambda rs: rs[0].update(v_stock=str(200.0 * (1 + 2e-6))))
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["scorer"]["v_stock_equal_to_V_hat"] == 3


def test_a_missing_or_an_invented_item_is_caught(files):
    edit(files, "frozen1.csv", lambda rs: rs.pop(2))                                                  # the extra item of s998001 is missing in the replay
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["per_item_table"]["items_only_in_published_table"] == ["s998001:2"] and b["scorer"]["v_stock_equal_to_V_hat"] == 4
    edit(files, "frozen1.csv", lambda rs: rs.append(dict(rs[0], chain_item_id="7")))                   # an item the benchmark never published
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and "s998000:7" in b["per_item_table"]["items_only_in_replay_rows"]


def test_a_scored_item_that_the_replay_does_not_have_is_caught_and_a_subset_of_scenes_is_caught_only_by_full(files):
    edit(files, "frozen1.csv", lambda rs: rs.pop(1))                                                  # the scored item 1 of s998001 is missing (its extra item 2 is there)
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["scorer"]["missing_in_replay_rows"] == ["s998001:1"] and b["scorer"]["v_stock_equal_to_V_hat"] == 3 and b["per_item_table"]["items_only_in_published_table"] == ["s998001:1"]


def test_full_requires_all_development_scenes_and_the_smoke_does_not(files):
    assert run(files, which=("frozen1",), full=True)[0] == 0
    edit(files, "frozen1.csv", lambda rs: [rs.pop(0)])                                                # the scene s998000 is no longer replayed: a smoke-like subset
    rc, res = run(files, which=("frozen1",))
    assert rc == 0 and res["roots"][0]["dev_scenes_without_rows"] == 1 and res["roots"][0]["scenes_in_rows"] == 3 and res["roots"][0]["must_cover_all_dev_scenes"] is False
    rc, res = run(files, which=("frozen1",), full=True)
    assert rc == 6 and res["roots"][0]["identity_ok"] is False and res["roots"][0]["must_cover_all_dev_scenes"] is True


def test_a_scene_outside_the_development_list_is_caught_even_when_every_published_row_agrees(files):
    edit(files, "frozen1.csv", lambda rs: rs.append(dict(rs[0], scene="s998050")))
    edit(files, "par.csv", lambda rs: rs.append(dict(next(r for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998000"), scene="s998050")))
    edit(files, "scorer.csv", lambda rs: rs.append(dict(next(r for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998000"), scene="s998050")))
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["scenes_outside_dev"] == ["s998050"] and b["per_item_table"]["items_only_in_replay_rows"] == [] and b["scorer"]["v_stock_equal_to_V_hat"] == 5
    assert b["identity_ok"] is False                                                                  # only the development-list condition is left to fail


def test_a_repeated_item_is_caught_even_when_the_published_rows_agree(files):
    edit(files, "frozen1.csv", lambda rs: rs.append(dict(rs[1])))
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["repeated_items"] == ["s998001:1"] and b["per_item_table"]["items_only_in_replay_rows"] == [] and b["per_item_table"]["v_stock_ok_count"] == b["per_item_table"]["items_in_both"] == 5
    assert b["identity_ok"] is False


def test_each_published_source_can_fail_alone(files):
    edit(files, "scorer.csv", lambda rs: next(r for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998002").update(V_hat="150.15"))        # the scorer's row differs, the table agrees
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["scorer"]["v_stock_equal_to_V_hat"] == 3 and b["per_item_table"]["v_stock_ok_count"] == 5
    edit(files, "scorer.csv", lambda rs: next(r for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998002").update(V_hat="150.0"))
    edit(files, "par.csv", lambda rs: next(r for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998002").update(pred_volume_ml="150.15"))   # the table differs, the scorer agrees
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["scorer"]["v_stock_equal_to_V_hat"] == 4 and b["per_item_table"]["v_stock_ok_count"] == 4


@pytest.mark.parametrize("col,val,count", [("item_name", "pear", "name_ok_count"), ("gate_path", "plane", "gate_ok_count"), ("footprint_cm2", "41", "footprint_ok_count"), ("height_mm", "56", "height_ok_count"),
                                           ("v_env", "261", "env_ok_count")])
def test_every_compared_field_is_checked(files, col, val, count):
    edit(files, "frozen1.csv", lambda rs: rs[0].update({col: val}))
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["per_item_table"][count] == 4


def test_an_a1_row_that_breaks_the_rule_and_an_ordinary_row_with_a_false_flag_are_failing_rows(files):
    edit(files, "frozen1.csv", lambda rs: rs[4].update(v_stock="-0.4"))                                # not equal to v_env: the A1 rule fails
    edit(files, "par.csv", lambda rs: [r.update(pred_volume_ml="-0.4") for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998003"])
    edit(files, "scorer.csv", lambda rs: [r.update(V_hat="-0.4") for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998003"])
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["a1_rows_count"] == 1 and b["a1_rows_passing_by_the_rule"] == 0 and b["failing_rows_count"] == 1
    edit(files, "frozen1.csv", lambda rs: rs[4].update(v_stock="-0.5"))
    edit(files, "par.csv", lambda rs: [r.update(pred_volume_ml="-0.5") for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998003"])
    edit(files, "scorer.csv", lambda rs: [r.update(V_hat="-0.5") for r in rs if r["arm"] == "FROZEN1" and r["scene"] == "s998003"])
    assert run(files, which=("frozen1",))[1]["roots"][0]["identity_ok"] is True
    edit(files, "frozen1.csv", lambda rs: rs[0].update(identity_pass="False"))
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["failing_rows_count"] == 1 and b["failing_rows"][0]["row"] == "s998000:1"


def test_the_published_table_of_another_capture_is_flagged(files):
    edit(files, "par.csv", lambda rs: [r.update(cap="T0") for r in rs if r["arm"] == "FROZEN1"])
    b = run(files, which=("frozen1",))[1]["roots"][0]
    assert b["identity_ok"] is False and b["per_item_table"]["published_capture_matches"] is False


def test_the_tool_reads_no_truth_column_and_records_the_inputs(files):
    assert list(csv.DictReader(open(files / "scorer.csv")).fieldnames) == SC_COLS
    rc, res = run(files)
    assert rc == 0 and set(res["inputs_sha256"]) == {str(files / n) for n in ("frozen1.csv", "base.csv", "scorer.csv", "par.csv", "dev.txt")}
    assert all(len(v) == 64 for v in res["inputs_sha256"].values())
    text = Path(M.__file__).read_text()                                    # the source names no truth column of the benchmark's files (the scorer's and the table's truth, mass and calorie columns)
    for forbidden in ("true_", "V_g", "vol_ape", "vol_signed", "'ape'", '"ape"', "kcal", "mass", "k_ape", "exact", "price", "convex", "family"):
        assert forbidden not in text, forbidden
