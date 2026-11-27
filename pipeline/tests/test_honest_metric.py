import numpy as np

from eval.honest_metric import metrics, scene_rows


def _run():
    # one blob (item 1, 100 mL) owns GT a=60 and b=40 (cross-name merge); item 2 alone on c=50 (est 55); GT d=20 dropped
    g = lambda i, v, st, o: {"id": i, "scored": True, "volume_ml": v, "status": st, "owner": o}  # noqa: E731
    return {"items": [{"id": 1, "volume_ml": 100.0}, {"id": 2, "volume_ml": 55.0}],
            "gt_match": {"gt_items": [g(1, 60, "matched", 1), g(2, 40, "matched", 1), g(3, 50, "matched", 2), g(4, 20, "dropped", 9)],
                         "items": {"1": {"n_gt": 2, "gt_ids": [1, 2], "target_ml": 100.0}, "2": {"n_gt": 1, "gt_ids": [3], "target_ml": 50.0}}}}


def test_blob_scored_strictly():
    rows, grows = scene_rows(_run(), "s", ov={(2, 1): 90, (1, 1): 10})   # overlap says the blob is mostly GT 2
    r = {x["gid"]: x for x in rows}
    assert r[2]["est"] == 100.0 and r[1]["missed"] and r[1]["why"] == "blob" and r[4]["why"] == "dropped"   # full volume on ONE item, the other is missed
    assert r[1]["est_prop"] == 60.0                                                                          # old allocation (oracle): exact share
    m = metrics(rows, grows)
    assert np.allclose(sorted(m["strict"][0]), [10.0, 100.0, 100.0, 150.0])       # blob vs GT 2 = +150 %, c +10 %, a and d missed
    assert np.allclose(sorted(m["group"][0]), [0.0, 10.0])                         # group-sum hides the blob error (100 vs 100)
    assert np.median(m["prop"][0]) == 0.0
    assert scene_rows(_run(), "s")[0][0]["missed"] is False             # no overlap -> largest-volume proxy (GT 1)
