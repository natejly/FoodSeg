import json

import numpy as np
import pytest

from eval import samlift_report as S


def gi(i, name, vol, st, owner, scored=True, touch=0.0):
    return {"id": i, "name": name, "source": "nv3d", "asset": "", "volume_ml": vol, "env_ml": vol, "off_container": False, "scored": scored, "touch": touch, "owner": owner, "status": st}


def run(scene="s1", with_split=False):
    # g1 alone (item 1), g2+g3 merged in item 2, g4 dropped, g5 no lifted points, g6 other, g7 unscored (orphan item 7)
    gt = [gi(1, "egg", 100, "matched", 1), gi(2, "rice", 50, "matched", 2, touch=0.5), gi(3, "rice", 30, "matched", 2), gi(4, "pea", 10, "dropped", 4),
          gi(5, "ham", 20, "no lifted points", None), gi(6, "kale", 15, "other", 6), gi(7, "leaf", 0.5, "matched", 7, scored=False)]
    m = {"gt_items": gt, "container": "bowl", "scored_total_ml": 225.0,
         "items": {"1": {"n_gt": 1, "gt_ids": [1], "target_ml": 100.0, "touch": 0.0, "gt_source": "nv3d"}, "2": {"n_gt": 2, "gt_ids": [2, 3], "target_ml": 80.0, "touch": 0.5, "gt_source": "nv3d"},
                   "7": {"n_gt": 0, "gt_ids": [], "target_ml": 0.0, "touch": 0.0, "gt_source": ""}}}
    if with_split:
        m["split"] = [1]
    return {"scene": scene, "items": [{"id": 1, "name": "Egg", "kind": "solid", "volume_ml": 110.0}, {"id": 2, "name": "rice", "kind": "pile", "volume_ml": 40.0},
                                      {"id": 7, "name": "leaf", "kind": "leaf", "volume_ml": 2.0}], "gt_match": m}


def test_rows_and_counts():
    j = run()
    g = S.gt_rows(j, "a:s1")
    assert [r["status"] for r in g] == ["matched", "merged", "merged", "dropped", "no lifted points", "other"]   # unscored g7 skipped
    assert g[1]["est"] == pytest.approx(40.0 * 50 / 80) and g[2]["est"] == pytest.approx(40.0 * 30 / 80)
    assert g[3]["est"] is None
    i = S.item_rows(j, "a:s1")
    assert [r["orphan"] for r in i] == [False, False, True]
    c = S.counts(g, i)
    assert (c["scored"], c["matched"], c["merged"], c["merge_groups"], c["merge_lost"], c["matched_docs"]) == (6, 1, 2, 1, 1, 2)
    assert (c["dropped"], c["no_lift"], c["other"], c["orphans"], c["orphan_ml"], c["split"]) == (1, 1, 1, 1, 2.0, 0)
    assert S.counts(S.gt_rows(run(with_split=True), "a:s1"), i)["split"] == 1


def test_errors_both_conventions():
    j = run()
    g, i = S.gt_rows(j, "a:s1"), S.item_rows(j, "a:s1")
    e = S.item_errors(i, g, False)             # item 1: +10 %; merged item 2: 40 vs 80 = -50 % (counted once); orphan skipped
    assert sorted(e.round(6)) == [-50.0, 10.0]
    e = S.item_errors(i, g, True)              # + 3 unmatched GT items at -100 %
    assert sorted(e.round(6)) == [-100.0, -100.0, -100.0, -50.0, 10.0]


def test_classes_and_scene():
    j = run()
    cr = {r["name"]: r for r in S.class_rows(j, "a:s1")}
    assert cr["egg"]["est"] == 110.0 and cr["rice"]["gt"] == 80.0 and cr["rice"]["est"] == 40.0     # names normalised ("Egg" == "egg")
    assert not cr["ham"]["has"] and cr["ham"]["est"] is None
    assert "leaf" not in cr                                                                          # unscored GT class absent
    s = S.scene_row(j, "a:s1")
    assert s["gt"] == 225.0 and s["est"] == 152.0


def test_paired_keys():
    a, b = run(), run()
    b["items"][0]["volume_ml"] = 100.0
    ga, gb = S.gt_rows(a, "a:s1"), S.gt_rows(b, "a:s1")
    keys, gt, est, _ = S.paired_gt({"x": ga, "y": gb}, ["x", "y"], False)
    assert [k[1] for k in keys] == [1, 2, 3]            # matched in both variants only
    assert est["y"][0] == 100.0 and gt[0] == 100.0
    keys, gt, est, _ = S.paired_gt({"x": ga, "y": gb}, ["x", "y"], True)
    assert len(keys) == 6 and est["x"][3] == 0.0


def test_reserved_sets_refused():
    with pytest.raises(SystemExit):
        S.check_sets(["v3val", "fresh_test"])
    S.check_sets(["v3val", "gval"])
    S.check_sets(["v4test"], look=True)


def test_end_to_end(tmp_path, capsys):
    for v in ("a", "b"):
        for k in range(4):
            d = tmp_path / v / "v3val"
            d.mkdir(parents=True, exist_ok=True)
            j = run(f"s{k}")
            if v == "b":
                j["items"][0]["volume_ml"] = 100.0 + k
            (d / f"s{k}.json").write_text(json.dumps(j))
    S.main(["--runs", str(tmp_path), "--variants", "a,b", "--sets", "v3val", "--gt-runs", str(tmp_path / "a"), "--min-n", "1", "--out", str(tmp_path / "o.md")])
    t = (tmp_path / "o.md").read_text()
    assert "| a | 4 | 24 |" in t and "Per food class" in t and "Scene total" in t
