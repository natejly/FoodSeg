"""tools.seal2_plan (the disjointness check of the CONFIRM-2 plan) and tools.seal2_sizing / tools.seal2_family_audit helpers.  Synthetic inputs only; the planner itself (eval.poolwide_ng2_plate, unchanged) needs the cluster inputs and is run as a job."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import seal2_family_audit as FA  # noqa: E402
from tools import seal2_plan as P  # noqa: E402
from tools import seal2_sizing as Z  # noqa: E402


def _q(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def test_disjointness_ok_and_every_kind_of_clash(tmp_path):
    new = {f"s996{i:03d}" for i in range(5)} | {"s997000"}
    old_q = _q(tmp_path / "q.jsonl", [{"sid": "s990000", "seed": 991}, {"sid": "s995369", "seed": 996}])
    old_m = _q(tmp_path / "m.jsonl", [{"scene": "s991000", "seed_arg": 1992}, {"scene": "s910000", "seed_arg": 911}])
    ids = tmp_path / "ids.txt"
    ids.write_text("s000001 4\ns995362 1\n")
    ok = P.disjointness(new, {"v1": 997, "v2": 998}, [old_q], [old_m], [ids])
    assert ok["ok"] and ok["new_ids"] == 6 and ok["ids_in_use_max"] == "s995369" and ok["seeds_incl_retry"] == [997, 998, 1997, 1998] and ok["clashing_ids"] == [] and ok["clashing_seeds"] == []
    assert not P.disjointness(new | {"s990000"}, {"v1": 997, "v2": 998}, [old_q], [], [])["ok"]                    # an id of an earlier queue (and outside the reserved range)
    bad_ids = P.disjointness(new, {"v1": 997, "v2": 998}, [_q(tmp_path / "q2.jsonl", [{"sid": "s996003", "seed": 5}])], [], [])
    assert not bad_ids["ok"] and bad_ids["clashing_ids"] == ["s996003"]
    assert not P.disjointness({"s998000"}, {"v1": 997, "v2": 998}, [], [], [])["ok"]                              # outside s996000-s997999
    assert not P.disjointness(new, {"v1": 997, "v2": 998}, [_q(tmp_path / "q3.jsonl", [{"sid": "s990001", "seed": 997}])], [], [])["ok"]                     # a render seed in use
    assert not P.disjointness(new, {"v1": 997, "v2": 998}, [], [_q(tmp_path / "m3.jsonl", [{"scene": "s990001", "seed_arg": 997}])], [])["ok"]               # ... also as seed_arg
    retry = P.disjointness(new, {"v1": 997, "v2": 998}, [_q(tmp_path / "q5.jsonl", [{"sid": "s990001", "seed": 997}])], [], [])        # same seed: clash through the retry seed too
    assert retry["clashing_seeds"] and not retry["ok"]
    miss = P.disjointness(new, {"v1": 997, "v2": 998}, [tmp_path / "does_not_exist.jsonl"], [], [])
    assert not miss["ok"] and miss["sources"][0]["missing"]                                                         # a source that cannot be read is never "no clash"


def test_constants_are_the_declared_ones():
    assert P.BASES == {"v1": 996000, "v2": 997000} and P.RUN_SEEDS == {"v1": 997, "v2": 998} and P.ID_RANGE == (996000, 998000) and P.CAP == 0.10
    from eval import poolwide_ng2_plan as N
    from eval import poolwide_ng2_plate as PL
    assert N.SETS["confirm"][1] == {"v1": 990000, "v2": 991000} and N.SETS["confirm"][2] == {"v1": 991, "v2": 992} and PL.PLAN_SEED["confirm"] == {"v1": 4991, "v2": 4992}      # the first set's values: untouched
    assert not set(P.RUN_SEEDS.values()) & set(N.SETS[s][2][r] for s in N.SETS for r in ("v1", "v2")) and not set(P.PLAN_SEEDS.values()) & {v for d in PL.PLAN_SEED.values() for v in d.values()}


def test_planner_constants_are_restored_after_a_failing_run(tmp_path, monkeypatch):
    from eval import poolwide_ng2_plan as N
    from eval import poolwide_ng2_plate as PL
    before = (N.SETS["confirm"], dict(PL.PLAN_SEED["confirm"]))

    def boom(args):
        assert N.SETS["confirm"][1] == P.BASES and PL.PLAN_SEED["confirm"] == P.PLAN_SEEDS and args.sets == "confirm" and args.id_offset == 0 and args.targets.startswith("confirm=")
        raise RuntimeError("planner failed")
    monkeypatch.setattr(PL, "cmd_plan", boom)
    a = type("A", (), dict(pool="p", split="s", split_v1="s1", cache="c", out_dir=str(tmp_path), n_per_recipe=3, target=5, tries=2))()
    with pytest.raises(RuntimeError):
        P.run_planner(a, tmp_path)
    assert N.SETS["confirm"] == before[0] and PL.PLAN_SEED["confirm"] == before[1]


def test_wilson_and_binomial_tail():
    lo, hi = Z.wilson(95, 107)
    assert 0.81 < lo < 0.82 and 0.93 < hi < 0.94
    assert Z.binom_sf(10, 0.5, 0) == pytest.approx(1.0) and Z.binom_sf(10, 0.5, 11) == 0.0 and Z.binom_sf(4, 0.5, 4) == pytest.approx(1 / 16)


def test_family_audit_counts_unused_and_open_foods():
    fam = {"A": {"split": "test", "fresh": True, "categories": ["a"], "n_meshes": 2}, "B": {"split": "train", "fresh": False, "categories": ["b"], "n_meshes": 1}, "C": {"split": "val", "fresh": False, "categories": ["c"], "n_meshes": 3}}
    mans = {"ng1": [{"status": "accepted", "items": [{"family": "B"}]}, {"status": "rejected", "items": [{"family": "C"}]}], "ng2_manifest": [{"status": "accepted", "set": "confirm", "items": [{"family": "A"}]}]}
    opn = [{"id": "x1", "category": "lime", "pool": "polyhaven_food", "open_ok": True}, {"id": "x2", "category": "a", "pool": "polyhaven_food", "open_ok": True}, {"id": "x3", "category": "kiwi", "pool": "polyhaven_food", "open_ok": False}]
    r = FA.run(fam, mans, {"C": {"plate": 0, "bowl": 0, "n": 3}}, {"unplaceable": {}}, opn)
    assert r["n_unused"] == 1 and r["unused"][0]["family"] == "C" and r["unused"][0]["takeable_without_changing_generator_code"] is False and r["n_used_by_an_earlier_generated_set"] == 2
    assert r["held_out_families"] == 1 and r["held_out_families_used_by_the_first_sealed_set"] == 1 and r["held_out_families_unused"] == []
    assert r["open_assets"]["categories_not_in_the_pool"] == ["lime"] and r["open_assets"]["accepted_polyhaven_foods"] == 2
