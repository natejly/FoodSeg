"""Tests of eval.namer2_core and eval.namer2_data (track MAIN/namer2, docs/NAMER2.md): prompts, schemas, union list, answer parsers, the row rule, the instance table and the paid-arm plan."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import namer2_core as K  # noqa: E402
from eval import namer2_data as D  # noqa: E402


def test_chooser_prompt_and_schema_hold_the_candidates_and_the_none_entry_last():
    cands = ["kiwi", "kiwifruit", "fritter"]
    t = K.chooser_text(5, cands)
    assert "Candidates: kiwi; kiwifruit; fritter; none of these." in t
    assert t.startswith("These 5 image(s) show the SAME single food item")
    assert "sharp, bright one in the centre" in t
    s = K.chooser_schema(cands)
    assert s["properties"]["name"]["enum"] == cands + [K.NONE]
    assert s["additionalProperties"] is False


def test_free_prompt_has_no_example_food_and_a_three_name_schema():
    t = K.free_text(3)
    for food in ("kiwi", "sweet potato", "chicken nugget", "grilled chicken"):
        assert food not in t
    assert "three best names, most likely first" in t
    s = K.free_schema()
    assert list(s["properties"]) == ["name_1", "name_2", "name_3"] and s["required"] == ["name_1", "name_2", "name_3"]


def test_union_list_appends_new_free_names_only_at_most_three():
    base = ["kiwi", "fritter", "tomato slice"]
    assert K.union_list(base, ["kiwi", "falafel", "Tomato slices", "meatball", "hush puppy", "crab cake"]) == base + ["falafel", "meatball", "hush puppy"]
    assert K.union_list(base, None) == base
    assert K.union_list(base, ["", "  ", "KIWI"]) == base


def test_parse_choice_ok_none_bad_and_normalised_match():
    cands = ["kiwi", 'chicken "wings"', "tomato slice"]
    assert K.parse_choice('{"name": "kiwi"}', cands) == ("ok", "kiwi")
    assert K.parse_choice('{"name": "none of these"}', cands) == ("none", None)
    assert K.parse_choice('{"name": "Tomato Slices"}', cands) == ("ok", "tomato slice")        # normalised match (plural, case)
    assert K.parse_choice('{"name": "chicken \'wings\'"}', cands) == ("ok", 'chicken "wings"')   # the API-safe enum entry maps back (amendment A2)
    assert K.parse_choice('{"name": "pizza"}', cands) == ("bad", None)
    assert K.parse_choice("not json", cands) == ("bad", None)
    assert K.parse_choice("", cands) == ("bad", None)


def test_parse_free_cleans_and_drops_duplicates_and_empties():
    assert K.parse_free('{"name_1": " Falafel ", "name_2": "falafels", "name_3": "meatball"}') == ["falafel", "meatball"]
    assert K.parse_free('{"name_1": "", "name_2": "", "name_3": ""}') == []
    assert K.parse_free("nothing") == []


def test_row_name_rule():
    assert K.row_name("fritter", "falafel", None) == "fritter"                 # no arm name: N0's final name
    assert K.row_name("fritter", "falafel", "Falafels") == "fritter"           # the arm agrees with A5's choice: N0's final name (A1's reassignment is not undone)
    assert K.row_name("fritter", "falafel", "crab cake") == "crab cake"        # the arm differs from A5: its name
    assert K.row_name("kiwi", None, "kiwi fruit") == "kiwi fruit"


def test_instance_task_uses_the_number_of_crops():
    r = {"crops": ["a/1_0_dim.jpg", "a/1_1_dim.jpg", "a/1_2_dim.jpg"], "list10": ["x"], "list30": ["x"]}
    text, schema = K.instance_task(r, "choose", ["x", "y"])
    assert text.startswith("These 3 image(s)") and schema["properties"]["name"]["enum"] == ["x", "y", K.NONE]
    text, schema = K.instance_task(r, "free", None)
    assert "name_1" in schema["properties"]
    r5 = {"crops": [f"a/1_{i}_dim.jpg" for i in range(7)], "list10": ["x"], "list30": ["x"]}
    assert K.instance_task(r5, "free", None)[0].startswith("These 5 image(s)")             # never more than five


def test_jsonl_roundtrip_and_ikey(tmp_path):
    rows = [{"set": "val", "scene": "s1", "inst": 2, "b": 1}, {"set": "val", "scene": "s1", "inst": 3, "b": 2}]
    p = tmp_path / "x" / "y.jsonl"
    K.write_jsonl(p, rows)
    assert K.read_jsonl(p) == rows
    assert K.ikey(rows[0]) == ("val", "s1", "2")
    assert K.read_jsonl(tmp_path / "missing.jsonl") == []


def _toy_tree(root: Path) -> None:
    d = root / "data" / "val"
    (d / "a5").mkdir(parents=True)
    scene = d / "crops" / "s1"
    scene.mkdir(parents=True)
    names10 = [f"n{i}" for i in range(10)]
    (d / "a5/lists.json").write_text(json.dumps({"s1": {"1": names10, "2": names10, "3": names10}}))
    (d / "a5/names.json").write_text(json.dumps({"s1": {"1": "n0", "2": "n1", "3": "n2"}}))
    (d / "a5/retrieval.json").write_text(json.dumps({"_meta": {}, "res": {"s1": {"1": {"V1": names10 + ["m1", "m2"], "V1_scores": []}, "2": {"V1": names10}, "3": {"V1": names10}}}}))
    (scene / "meta.json").write_text(json.dumps({"instances": {"1": {"views": [0, 1, 2, 3, 4, 5]}, "2": {"views": [0, 1]}, "3": {"views": []}}}))
    for i in range(6):
        (scene / f"1_{i}_dim.jpg").write_bytes(b"x")
    for i in range(2):
        (scene / f"2_{i}_dim.jpg").write_bytes(b"x")


def test_build_instances_from_a_toy_tree(tmp_path):
    _toy_tree(tmp_path)
    rows = D.build_instances("val", root=tmp_path)
    assert [r["inst"] for r in rows] == ["1", "2"]                       # instance 3 has no view: skipped
    r1 = rows[0]
    assert r1["crops"] == [f"s1/1_{i}_dim.jpg" for i in range(5)]        # at most five, in selection order
    assert r1["list10"] == [f"n{i}" for i in range(10)] and r1["list30"][-2:] == ["m1", "m2"] and r1["a5_name"] == "n0"
    assert set(r1) == {"set", "scene", "inst", "crops", "list10", "list30", "a5_name"}      # nothing derived from the ground truth


def _kcal_table(path: Path, rows: list[dict]) -> None:
    cols = ["arm", "role", "scene", "gid", "a5_inst", "family", "kcal_pop"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def test_plan_api_order_whole_plates_and_hold_never(tmp_path, monkeypatch):
    hold = tmp_path / "hold.txt"
    hold.write_text("Sushi\n")
    monkeypatch.setattr(D, "HOLD_FILE", hold)
    val = tmp_path / "val.csv"
    sealed = tmp_path / "sealed.csv"
    _kcal_table(val, [{"arm": "FROZEN1", "role": "scored", "scene": "v2", "gid": 1, "a5_inst": 1, "family": "kiwi"}, {"arm": "FROZEN1", "role": "scored", "scene": "v1", "gid": 1, "a5_inst": 2, "family": "kiwi"},
                      {"arm": "BASE", "role": "scored", "scene": "v1", "gid": 1, "a5_inst": 9, "family": "kiwi"}])
    rows = []
    for i, (fam, pop) in enumerate([("Taco", "1"), ("Sushi", "1"), ("Taco", "0"), ("Taco", "0"), ("Taco", "0")]):
        rows.append({"arm": "FROZEN1", "role": "scored", "scene": f"p{i}", "gid": 1, "a5_inst": 1, "family": fam, "kcal_pop": pop})
    rows.append({"arm": "FROZEN1", "role": "scored", "scene": "p0", "gid": 2, "a5_inst": 2, "family": "Sushi", "kcal_pop": "1"})        # a HOLD row on a FIT plate
    _kcal_table(sealed, rows)
    plan = D.plan_api(seed=1, tables={"val": val, "dev": tmp_path / "none.csv", "sealed": sealed})
    assert [(r["set"], r["scene"]) for r in plan[:2]] == [("val", "v1"), ("val", "v2")]                  # val first, plates in sorted order
    sealed_rows = [r for r in plan if r["set"] == "sealed"]
    assert {(r["scene"], r["inst"]) for r in sealed_rows} == {("p0", "1"), ("p2", "1"), ("p3", "1"), ("p4", "1")}       # no HOLD instance (p1 is all HOLD; p0's instance 2 is HOLD)
    assert [r["tier"] for r in sealed_rows][0] == "sealed_pop" and {r["tier"] for r in sealed_rows[1:]} == {"sealed_rest"}
    again = D.plan_api(seed=1, tables={"val": val, "dev": tmp_path / "none.csv", "sealed": sealed})
    assert again == plan                                                                             # seeded: reproducible


def test_plan_api_include_hold_adds_a_last_tier_with_the_hold_instances_only(tmp_path, monkeypatch):
    hold = tmp_path / "hold.txt"
    hold.write_text("Sushi\n")
    monkeypatch.setattr(D, "HOLD_FILE", hold)
    sealed = tmp_path / "sealed.csv"
    _kcal_table(sealed, [{"arm": "FROZEN1", "role": "scored", "scene": "p0", "gid": 1, "a5_inst": 1, "family": "Taco", "kcal_pop": "1"},
                         {"arm": "FROZEN1", "role": "scored", "scene": "p0", "gid": 2, "a5_inst": 2, "family": "Sushi", "kcal_pop": "1"},
                         {"arm": "FROZEN1", "role": "scored", "scene": "p1", "gid": 1, "a5_inst": 3, "family": "Sushi", "kcal_pop": "0"}])
    tables = {"val": tmp_path / "none.csv", "dev": tmp_path / "none.csv", "sealed": sealed}
    base = D.plan_api(seed=1, tables=tables)
    assert {(r["scene"], r["inst"]) for r in base} == {("p0", "1")}
    full = D.plan_api(seed=1, tables=tables, include_hold=True)
    assert full[:len(base)] == base                                                  # the FIT part and its order are unchanged
    assert [(r["scene"], r["inst"], r["tier"]) for r in full[len(base):]] == [("p0", "2", "sealed_hold"), ("p1", "3", "sealed_hold")]
