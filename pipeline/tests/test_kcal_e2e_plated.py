import numpy as np

from eval import kcal_e2e_plated as K


def _gt():
    it = lambda i, v, m, k, off=False: {"id": i, "name": f"f{i}", "volume_ml": v, "mass_g": m, "kcal": k, "off_container": off}  # noqa: E731
    return {"container": {"kind": "plate"}, "items": [it(1, 100, 80, 160), it(2, 50, 50, 100), it(3, 40, 40, 40), it(4, 0.5, 1, 1), it(5, 60, 60, 60, True)]}


def _run(items, owns):
    g = lambda i, st, o: {"id": i, "scored": True, "volume_ml": 1.0, "status": st, "owner": o}  # noqa: E731
    return {"items": items, "gt_match": {"gt_items": [g(1, "matched", 1), g(2, "matched", 2), g(3, "dropped", 9)],
            "items": {str(i): {"n_gt": len(v), "gt_ids": v, "target_ml": 1.0} for i, v in owns.items()}}}


def _rec():
    # item 1 -> GT1: v 120 (true 100), m 60 (rho^ .5), k 120 (c^ 2).  item 2 -> GT2 exact.  GT3 missed.  item 9 = extra with 30 kcal.
    its = [{"id": 1, "volume_ml": 120, "mass_g": 60, "kcal": 120}, {"id": 2, "volume_ml": 50, "mass_g": 50, "kcal": 100},
           {"id": 9, "volume_ml": 5, "mass_g": 10, "kcal": 30}]
    return K.scene_record(_run(its, {1: [1], 2: [2], 9: []}), _gt(), "s902000")


def test_accounting_and_totals():
    r = _rec()
    assert [x["gid"] for x in r["rows"]] == [1, 2, 3]                  # unscored GT (tiny, off container) excluded
    assert r["rows"][2]["pred"] is None and len(r["extras"]) == 1
    v = K.arm_values({"s902000": r}, "")
    assert np.isclose(v["tot_ape"][0], 100 * abs((120 + 100 + 30) / 300 - 1))      # extras in the total, missed GT adds 0
    assert np.isclose(v["items"][("s902000", 1)]["k_ape"], 25.0)
    assert v["items"][("s902000", 3)]["k_ape"] == 100.0


def test_swaps():
    r = _rec()
    row = r["rows"][0]
    assert K.swapped(row, "")[2] == 120
    assert np.isclose(K.swapped(row, "V")[2], 100 * 0.5 * 2)           # v*=100, rho^=.5, c^=2 -> 100
    assert np.isclose(K.swapped(row, "D")[2], 120 * (80 / 100) * 2)    # v^=120, rho*=.8, c^=2 -> 192
    assert np.isclose(K.swapped(row, "K")[2], 60 * 2.0)                # c*=2 equals c^ here -> 120
    assert np.isclose(K.swapped(row, "VDK")[2], 160)                   # all oracle = true kcal
    assert K.swapped(r["rows"][2], "VDK") == (0.0, 0.0, 0.0)           # missed stays missed
    v = K.arm_values({"s902000": r}, "VDK")
    assert v["items"][("s902000", 1)]["k_ape"] < 1e-9 and np.isclose(v["tot_ape"][0], 100 * abs((160 + 100 + 30) / 300 - 1))


def test_failed_run_and_bootstrap():
    f = K.scene_record({"error": "x"}, _gt(), "s902001")
    assert f["failed"] and all(x["pred"] is None for x in f["rows"])
    assert K.arm_values({"s902001": f})["tot_ape"][0] == 100.0
    vals = np.arange(20.0)
    lab = [f"s{i // 2}" for i in range(20)]
    p, lo, hi = K.boot_stat(vals, lab, B=200)
    assert lo <= p <= hi
    d = K.boot_delta(vals + 5, vals, lab, B=200)
    assert d[0] == 5 and d[1] == 5 and d[2] == 5


def test_report_runs():
    arms = {a: {"s902000": _rec(), "s902002": _rec()} for a in ("vlm", "gtnames", "gtmasks")}
    res = K.report(arms, B=50)
    assert res["configs"]["cum 5: + GT kcal/g (all oracle)"]["scan_total_ape"][0] < res["configs"]["A0 baseline (VLM names, SAM 3)"]["scan_total_ape"][0] + 1e9
    assert "plate" in res["groups"] and "|" in K.to_md(res)
