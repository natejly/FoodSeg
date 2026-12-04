import json
from collections import Counter

from eval import poolwide_ng2_manifest as M
from eval import poolwide_ng2_plate as PL
from eval.poolwide_split import unit_of

from tests.test_poolwide_ng2_plan import pool


def _build(n=12, init=None, cap=0.5):
    bases = {"v1": 990200, "v2": 991200}
    return PL.build_plate_set(pool(), "confirm", "test", n, bases, {}, cap, {"v1": 991, "v2": 992}, {"v1": 4991, "v2": 4992}, init)


def test_plate_only_scenes_new_ids_and_both_recipes():
    scenes, order, st = _build()
    assert len(scenes) == 24 and all(s["dish"] == "plate" for s in scenes.values())
    assert all(sid.startswith(("s990", "s991")) and int(sid[1:]) >= 990200 for sid in scenes)
    assert {s["recipe"] for s in scenes.values()} == {"v1", "v2"} and [len(order["v1"]), len(order["v2"])] == [12, 12]
    assert Counter(s["planned_stratum"] for s in scenes.values()) == Counter({k: 6 for k in PL.STRATA})      # the four strata cycle on plates only
    assert all("family" in i for s in scenes.values() for i in s["items"])


def test_started_plate_items_seed_the_draw():
    base, _, _ = _build(n=30)
    fam = Counter(i["family"] for s in base.values() for i in s["items"])
    top = fam.most_common(1)[0][0]
    init = PL.empty_seed()
    init["fam_items"][top] = 200                       # pretend this family already holds most items of the started plate scenes
    init["n"]["v1"] = 10
    scenes, _, st = _build(n=30, init=init, cap=0.20)
    fam2 = Counter(i["family"] for s in scenes.values() for i in s["items"])
    assert fam2.get(top, 0) < fam.get(top, 0)          # the over-represented family is drawn less
    assert top in st["scenes_with_capped_family"]       # and the cap is applied to the family that is already above it


def test_merge_queue_balances_recipes_and_queue_lines():
    scenes, order, _ = _build(n=6)
    for init_n, first in ((Counter({"v1": 5, "v2": 1}), "v2"), (Counter(), "v1")):
        m = PL.merge_queue(order, scenes, init_n)
        assert scenes[m[0]]["recipe"] == first
    lines = PL.queue_lines_plate({"confirm": PL.merge_queue(order, scenes), "val": [], "train": []}, scenes, 1000)
    q = [json.loads(l) for l in lines]
    assert len(q) == 12 and all(x["dish"] == "plate" and set(x) >= {"n", "sid", "split", "set", "layout", "seed", "recipe"} for x in q)
    # the bash helpers (ng2_lib.sh parse_line / recipe_of) rely on this key order
    assert list(q[0])[:4] == ["n", "sid", "split", "set"] and list(q[0]).index("layout") + 1 == list(q[0]).index("seed")


def test_started_scenes_states_and_seed_state():
    plan = {"scenes": {"a": {"set": "confirm", "dish": "plate", "stratum": "mixed", "planned_stratum": "mixed", "items": [{"id": "m0", "category": "Shrimp"}]},
                       "b": {"set": "confirm", "dish": "bowl", "stratum": "mixed", "planned_stratum": "mixed", "items": [{"id": "m1", "category": "Peach"}]},
                       "c": {"set": "confirm", "dish": "plate", "stratum": "sparse", "planned_stratum": "sparse", "items": [{"id": "m2", "category": "Peach"}]},
                       "d": {"set": "confirm", "dish": "plate", "stratum": "mixed", "planned_stratum": "mixed", "items": [{"id": "m3", "category": "Gyoza"}]}}}
    queue = [{"sid": k, "recipe": "v1"} for k in plan["scenes"]]
    rows = [{"scene": "a", "attempt": 0, "status": "accepted"}, {"scene": "b", "attempt": 0, "status": "accepted"}, {"scene": "c", "attempt": 1, "status": "gen_failed"}]
    st = PL.started_scenes(plan, queue, rows, {"a", "b", "c", "d"})
    assert {s["sid"]: s["state"] for s in st} == {"a": "accepted", "b": "accepted", "c": "failed", "d": "pending"}
    seed = PL.seed_state(st, plan)["confirm"]
    assert seed["fam_items"] == Counter({"Shrimp": 1, "Gyoza": 1}) and seed["n"]["v1"] == 2        # bowl and failed plate scenes do not seed


def _row(sid, status, dish, st="confirm", rec="v1"):
    return {"scene": sid, "attempt": 0, "status": status, "set": st, "recipe": rec, "dish_planned": dish, "container": {"kind": dish} if status != "gen_failed" else None,
            "items": [], "variants_present": ["v3b_nom"] if status == "accepted" else [], "bytes": {"lidar": 10, "v3b_nom": 5}, "bytes_total": 15, "paths": {}, "t_row": 0}


def test_manifest_counts_plates_only_and_reconcile(tmp_path):
    rows = [_row("s1", "accepted", "plate"), _row("s2", "accepted", "bowl"), _row("s3", "rejected", "bowl"), _row("s4", "gen_failed", "plate"), _row("s5", "accepted", "plate", rec="v2")]
    assert M.counts(rows) == {"confirm": {"v1": 1, "v2": 1}} and M.bowl_counts(rows) == {"confirm": 1}
    mp = tmp_path / "m.jsonl"
    mp.write_text("".join(json.dumps(r) + "\n" for r in rows + [rows[0]]))             # a duplicated row (finisher killed mid-scene) is dropped
    var = tmp_path / "var"
    (var / "v3b_high" / "s5").mkdir(parents=True)
    (var / "v3b_high" / "s5" / "gt.json").write_text("{}")
    (var / "v3b_nom" / "s1").mkdir(parents=True)
    (var / "v3b_nom" / "s1" / "gt.json").write_text("{}")

    class A:
        manifest, var_, variants, lists = str(mp), None, "v3b_nom,v3b_high", str(tmp_path / "lists")
    a = A()
    a.var = str(var)
    M.cmd_reconcile(a)
    out = [json.loads(l) for l in mp.read_text().splitlines()]
    by = {r["scene"]: r for r in out}
    assert [by[s]["dish"] for s in ("s1", "s2", "s3", "s4", "s5")] == ["plate", "bowl", "bowl", "plate", "plate"]
    assert by["s1"]["counts_toward_target"] and not by["s2"]["counts_toward_target"] and not by["s4"]["counts_toward_target"]
    assert by["s5"]["sensor_variants"] == ["iphone_v2", "v3b_high"] and "v3b_high" in by["s5"]["paths"]       # v3b_nom dir absent for s5 -> dropped, high found
    assert by["s1"]["variants_present"] == ["v3b_nom"] and len(out) == 5
    assert (tmp_path / "lists" / "confirm_plate_accepted.txt").read_text().split() == ["s1", "s5"]
    assert (tmp_path / "m.pre_plateonly.jsonl").exists()
