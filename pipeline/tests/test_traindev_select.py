"""tools.traindev_select (docs/TRAIN_DEV.md section 1): the diversity selection of the train plate scenes.  Synthetic plan fixtures only (no cluster data)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import traindev_select as T  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CELLS = [(r, s) for r in ("v1", "v2") for s in T.STRATA]


def _toy(tmp_path, n_per_cell=4, seed=3):
    """A plan + queue with 8 cells x n_per_cell train scenes, one heavy family (H) that appears in most scenes, five rarer ones; plus CONFIRM queue lines WITHOUT plan entries (they must never be needed)."""
    rng = np.random.default_rng(seed)
    fams = ["H", "A", "B", "C", "D", "E"]
    plan, queue = {}, []
    k = 0
    for r, s in CELLS:
        for _ in range(n_per_cell):
            sid = f"s9942{k:02d}"
            k += 1
            nit = int(rng.integers(2, 5))
            items = []
            for _ in range(nit):
                f = "H" if rng.random() < 0.55 else fams[1 + int(rng.integers(0, 5))]
                items.append({"id": f"mesh_{f}_{int(rng.integers(1, 4))}", "name": f.lower(), "category": f, "family": f})
            plan[sid] = {"split": "train", "set": "train", "recipe": r, "stratum": s, "planned_stratum": s, "dish": "plate", "layout": "crowded", "items": items}
            queue.append({"n": k, "sid": sid, "split": "train", "set": "train", "stratum": s, "dish": "plate", "layout": "crowded", "seed": 995, "n_items": nit, "recipe": r})
    conf = [{"n": 9000 + i, "sid": f"s9902{i:02d}", "split": "test", "set": "confirm", "stratum": "mixed", "dish": "plate", "layout": "crowded", "seed": 991, "n_items": 3, "recipe": "v1"} for i in range(5)]
    qpath, ppath = tmp_path / "queue.jsonl", tmp_path / "plan.json"
    qpath.write_text("".join(json.dumps(x) + "\n" for x in conf + queue))
    ppath.write_text(json.dumps({"seed": 0, "scenes": plan}))
    return ppath, qpath, plan


def test_load_universe_reads_only_train_lines_in_queue_order(tmp_path):
    ppath, qpath, plan = _toy(tmp_path)
    uni = T.load_universe(ppath, qpath)
    assert len(uni) == 32 and [s["sid"] for s in uni] == sorted(plan) and [s["qpos"] for s in uni] == list(range(32))      # the 5 CONFIRM lines (no plan entry) were never looked up
    assert all(it["family"] for s in uni for it in s["items"])
    bad = json.loads(ppath.read_text())
    bad["scenes"]["s994200"]["dish"] = "bowl"
    ppath.write_text(json.dumps(bad))
    with pytest.raises(ValueError, match="dish"):
        T.load_universe(ppath, qpath)


def test_solve_obeys_the_rule_and_beats_the_plain_queue_order(tmp_path):
    ppath, qpath, _ = _toy(tmp_path)
    uni = T.load_universe(ppath, qpath)
    m = T.Model(uni)
    res = T.solve(m, n=16, cap=0.40, lam_mesh=0.02, time_limit=60)
    assert res["status"] == "optimal" and len(res["selected"]) == 16
    rule = T.check_rule(uni, res["selected"], 16, 0.40)
    assert rule["n_ok"] and rule["recipe_balance_ok"] and rule["cells_ok"] and rule["cap_ok"] and rule["all_families_present"]
    first = T.stats(uni, [s["sid"] for s in uni[:16]])
    assert rule["stats"]["effective_families"] >= first["effective_families"] - 1e-9          # the optimum is at least as balanced as taking the first 16 lines
    assert rule["stats"]["max_share"] <= 0.40 + 1e-12
    with pytest.raises(RuntimeError, match="no selection"):
        T.solve(m, n=16, cap=0.05, lam_mesh=0.02, time_limit=30)                              # 6 families cannot all stay under 5 %: infeasible, refused instead of silently relaxed


def test_check_rule_catches_each_violation(tmp_path):
    ppath, qpath, _ = _toy(tmp_path)
    uni = T.load_universe(ppath, qpath)
    good = T.solve(T.Model(uni), n=16, cap=0.40, time_limit=60)["selected"]
    assert T.check_rule(uni, good, 16, 0.40)["cap_ok"]
    assert not T.check_rule(uni, good, 16, 0.10)["cap_ok"]
    by = {s["sid"]: s for s in uni}
    v1_only = [s for s in sorted(by) if by[s]["recipe"] == "v1"][:16]
    r = T.check_rule(uni, v1_only, 16, 1.0)
    assert not r["recipe_balance_ok"] and not r["cells_ok"]
    assert not T.check_rule(uni, good[:-1] + good[:1], 16, 0.40)["n_ok"]                      # a duplicate scene id


def test_order_is_a_permutation_with_balanced_prefixes(tmp_path):
    ppath, qpath, _ = _toy(tmp_path)
    uni = T.load_universe(ppath, qpath)
    m = T.Model(uni)
    sel = T.solve(m, n=16, cap=0.40, time_limit=60)["selected"]
    chosen, reserve = T.order_selected(m, sel), T.order_reserve(m, sel, 0.40)
    assert sorted(chosen) == sorted(sel) and sorted(chosen + reserve) == sorted(m.sids) and not set(chosen) & set(reserve)
    by = {s["sid"]: s for s in uni}
    assert len({(by[s]["recipe"], by[s]["stratum"]) for s in chosen[:8]}) == 8                # the first 8 chosen scenes: one per cell
    assert T.order_selected(m, sel) == chosen and T.order_reserve(m, sel, 0.40) == reserve    # deterministic
    for k in (4, 8, 12):
        assert abs(sum(by[s]["recipe"] == "v1" for s in chosen[:k]) - k / 2) <= 1


def _split():
    meshes = []
    for sp, cats in (("train", ["Apple", "Bagel", "Tomato"]), ("val", ["Kiwi", "Tomato_slice"]), ("test", ["Sushi", "Taco"])):
        for c in cats:
            meshes += [{"id": f"mesh_{c}_{i}", "category": c, "split": sp} for i in (1, 2)]
    return {"meshes": meshes, "families": [["Tomato", "Tomato_slice"]]}


def test_split_check_passes_and_detects_a_leak():
    # Tomato (train) and Tomato_slice (val) are one family: the merged family name is in BOTH splits -> the split file itself would be inconsistent
    sp = _split()
    uni = [{"sid": "s994200", "items": [{"id": "mesh_Apple_1", "family": "Apple"}, {"id": "mesh_Bagel_2", "family": "Bagel"}]}]
    sp_ok = {"meshes": [m for m in sp["meshes"] if m["category"] != "Tomato"], "families": sp["families"]}
    sp_ok["meshes"].append({"id": "mesh_Tomato_1", "category": "Tomato", "split": "val"})
    ok = T.split_check(sp_ok, uni, ["s994200"], val_families=["Kiwi", "Tomato+Tomato_slice"], assets=["mesh_Apple_1", "mesh_Bagel_2"])
    assert ok["ok"] and ok["pairwise_disjoint"] and ok["chosen_families_all_train"] and ok["splits"]["train"] == {"meshes": 4, "categories": 2, "families": 2}
    assert not T.split_check(sp, uni, ["s994200"])["pairwise_disjoint"]                          # merged family straddles train and val
    leak = [{"sid": "s994201", "items": [{"id": "mesh_Sushi_1", "family": "Sushi"}]}]
    r = T.split_check(sp_ok, uni + leak, ["s994200", "s994201"])
    assert not r["ok"] and r["items_planned_not_train_mesh"] == ["mesh_Sushi_1"] and r["chosen_families_in_heldout"] == ["Sushi"]
    assert not T.split_check(sp_ok, uni, ["s994200"], val_families=["Apple"])["ok"]              # a validation family that is also a train family
    assert not T.split_check(sp_ok, uni, ["s994200"], assets=["mesh_Apple_1", "mesh_Kiwi_1"])["ok"]


def test_cli_select_then_verify_and_a_tampered_selection_fails(tmp_path, capsys):
    ppath, qpath, plan = _toy(tmp_path)
    sp = tmp_path / "split.json"
    meshes = []
    for s in plan.values():
        for it in s["items"]:
            meshes.append({"id": it["id"], "category": it["family"], "split": "train"})
    meshes += [{"id": "mesh_Q_1", "category": "Q", "split": "test"}]
    sp.write_text(json.dumps({"meshes": list({m["id"]: m for m in meshes}.values()), "families": []}))
    out = tmp_path / "out"
    rc = T.main(["select", "--plan", str(ppath), "--queue", str(qpath), "--split", str(sp), "--out", str(out), "--n", "16", "--cap", "0.40", "--time-limit", "60"])
    assert rc == 0
    sel = json.loads((out / "selection.json").read_text())
    assert (out / "train_queue_order.txt").read_text().split() == sel["queue_order"] and len(sel["queue_order"]) == 32 and sel["split_ok"] and sel["solver"]["status"] == "optimal"
    assert "| **total** |" in (out / "family_table_plan.md").read_text()
    assert T.main(["verify", "--plan", str(ppath), "--queue", str(qpath), "--selection", str(out / "selection.json")]) == 0
    sel["chosen"][0], sel["chosen"][-1] = sel["reserve"][0], sel["chosen"][0]
    sel["queue_order"] = sel["chosen"] + sel["reserve"]
    (out / "tampered.json").write_text(json.dumps(sel))
    assert T.main(["verify", "--plan", str(ppath), "--queue", str(qpath), "--selection", str(out / "tampered.json")]) == 1
    assert "FAIL" in capsys.readouterr().out


@pytest.mark.skipif(not (REPO / "results/traindev/selection.json").exists(), reason="the committed selection is absent")
def test_committed_selection_verifies_against_the_committed_plan():
    d = REPO / "results/traindev"
    plan, queue = REPO / "results/poolwide/ng2/plateonly/plan_new_scenes.json", REPO / "results/poolwide/ng2/plateonly/queue_new.jsonl"
    assert T.main(["verify", "--plan", str(plan), "--queue", str(queue), "--selection", str(d / "selection.json")]) == 0
    sel = json.loads((d / "selection.json").read_text())
    assert len(sel["chosen"]) == 150 and sel["stats_chosen"]["families"] == 29 and sel["stats_chosen"]["max_share"] <= 0.05 + 1e-12 and sel["split_ok"]
    assert (d / "train_queue_order.txt").read_text().split() == sel["queue_order"] and len(sel["queue_order"]) == 340
    assert {s[:5] for s in sel["queue_order"]} == {"s9942", "s9943", "s9952", "s9953"}                  # only the plate-only train ids of docs/POOL_WIDENING.md section 10
