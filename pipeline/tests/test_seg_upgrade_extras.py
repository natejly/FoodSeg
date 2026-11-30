"""eval.seg_upgrade.extras: opt-in offline rules on a run JSON (neighbour recovery, merge, volume floor)."""
import pytest

from eval.seg_upgrade.extras import apply_rule, neighbours


def run():
    def it(i, name, v, sc=0.8):
        return {"id": i, "name": name, "volume_ml": v, "mass_g": v, "mask_score": sc, "n_points": 10}
    ex = lambda n, v, c: {"n_nbr": n, "nbr_vol_ml": v, "contact_frac": c, "nv_mean": 10.0}
    return {"items": [it(1, "rice", 100.0), it(2, "rice", 5.0), it(3, "food", 3.0), it(4, "peas", 1.0)], "dropped_items": [], "totals": {},
            "gt_match": {"gt_items": [], "items": {}}, "extras": {"1": ex(2, 8.0, .5), "2": ex(1, 100.0, .5), "3": ex(1, 100.0, .5), "4": ex(0, 0.0, 0.0)}}


def test_rules():
    j = run()
    assert neighbours(j) == {1: [2, 3], 2: [1], 3: [1], 4: []}
    m = apply_rule(j, {"merge": {"ratio": 0.5, "contact": 0.1}})
    assert [i["id"] for i in m["items"]] == [1, 4] and m["items"][0]["volume_ml"] == 108.0 and m["totals"]["volume_ml"] == 109.0   # same-name and generic fragments join rice
    assert [i["id"] for i in apply_rule(j, {"vol_frac": 0.02})["items"]] == [1, 2, 3]       # peas 1/109 < 2 %
    assert len(j["items"]) == 4                                                           # input untouched
    with pytest.raises(AssertionError):
        apply_rule(j, {"bogus": 1})


def test_drop_updates_gt_status_and_touching():
    j = run()
    j["gt_match"] = {"gt_items": [{"id": 1, "owner": 4, "status": "matched", "scored": True}], "items": {}}
    j["extras"]["4"]["contact_frac"] = 0.0
    assert apply_rule(j, {"vol_frac": 0.02, "touching": 0.1})["gt_match"]["gt_items"][0]["status"] == "matched"      # isolated small item stays
    assert apply_rule(j, {"vol_frac": 0.02})["gt_match"]["gt_items"][0]["status"] == "dropped"
