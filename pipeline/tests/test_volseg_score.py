"""Toy tests for eval.volseg_score (post-hoc oracles, joint split) and eval.volseg_run label hooks."""
import numpy as np

from eval import volseg_score as V


def toy_json(vols, owners=None):
    """Two touching GT items 1, 2 (gt 100, 300), items estimated at `vols` ({id: ml})."""
    gt_items = [{"id": 1, "scored": True, "volume_ml": 100.0, "status": "matched", "owner": 1}, {"id": 2, "scored": True, "volume_ml": 300.0, "status": "matched", "owner": 2}]
    items = {str(i): {"gt_ids": [i], "target_ml": g} for i, g in ((1, 100.0), (2, 300.0)) if i in vols}
    return {"items": [{"id": i, "name": "a" if i == 1 else "b", "volume_ml": v, "volume_pipeline_ml": v} for i, v in vols.items()], "gt_match": {"gt_items": gt_items, "items": items}}


GI = {"items": {"1": {"name": "a", "scored": True, "touching": True, "comp": 1, "hidden_frac": 0.1}, "2": {"name": "b", "scored": True, "touching": True, "comp": 1, "hidden_frac": 0.1}}}


def test_plain_and_oracles():
    j = toy_json({1: 200.0, 2: 200.0})
    d = V.scene_arm(j, "s", "raw", "none", GI)
    assert abs(d["tot"][1] - 400) < 1e-9 and abs(d["names"]["a"][1] - 200) < 1e-9
    cp = V.scene_arm(j, "s", "raw", "compPart", GI)          # total kept (400), split by GT 1:3
    assert abs(cp["gt"][1]["est"] - 100) < 1e-9 and abs(cp["gt"][2]["est"] - 300) < 1e-9
    ct = V.scene_arm(j, "s", "raw", "compTot", GI)           # total set to 400 GT, proportions kept (1:1)
    assert abs(ct["gt"][1]["est"] - 200) < 1e-9


def test_missed_counts_100_and_pair_sep():
    j = toy_json({2: 300.0})
    d = V.scene_arm(j, "s", "raw", "none", GI)
    assert d["gt"][1]["missed"] and d["sep"] == [{"same_name": False, "sep": False}]
    assert V.units({"scenes": {"s": d}}, "item")["s"].tolist() == [100.0, 0.0]


def test_joint_split_uses_base_proportions():
    base = toy_json({1: 100.0, 2: 300.0})
    jj = {"items": [{"id": 1, "name": "a", "volume_ml": 800.0, "volume_pipeline_ml": 800.0}], "gt_match": base["gt_match"], "joint_groups": {"1": [1, 2]}}
    d = V.scene_arm(jj, "s", "raw", "joint=base", GI, base)
    assert abs(d["gt"][1]["est"] - 200) < 1e-9 and abs(d["gt"][2]["est"] - 600) < 1e-9


def test_boot_and_paired():
    a = {"s1": np.array([10.0, 20.0]), "s2": np.array([30.0])}
    b = {"s1": np.array([5.0, 10.0]), "s2": np.array([20.0])}
    assert abs(V.paired(a, b, ["s1", "s2"], 200)[0] - 10.0) < 1e-9
    assert V.boot_stat(a, ["s1", "s2"], 200)[3] == 3
