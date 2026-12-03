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


def _frag_run(ov=None):
    # GT1 (100 kcal, 100 mL, 100 g) is owned by two fragments: item 1 (90 kcal / 90 mL / 90 g) and item 2 (10 / 10 / 10); item 2 is listed LAST
    its = [{"id": 1, "volume_ml": 90, "mass_g": 90, "kcal": 90}, {"id": 2, "volume_ml": 10, "mass_g": 10, "kcal": 10}]
    g = lambda i: {"id": i, "scored": True, "volume_ml": 100.0, "status": "matched", "owner": 1}  # noqa: E731
    return {"items": its, "gt_match": {"gt_items": [g(1)], "items": {"1": {"gt_ids": [1]}, "2": {"gt_ids": [1]}}}}


def _gt1():
    return {"container": {"kind": "bowl"}, "items": [{"id": 1, "name": "a", "volume_ml": 100, "mass_g": 100, "kcal": 100, "off_container": False}]}


def test_fragments_largest_wins_and_no_double_count():
    r = K.scene_record(_frag_run(), _gt1(), "s902010")
    assert r["rows"][0]["pred"]["k"] == 90 and len(r["rows"][0]["frags"]) == 1 and r["extras"] == []     # the 90 is the row, not the last one
    v0 = K.arm_values({"s902010": r}, "")
    assert np.isclose(v0["items"][("s902010", 1)]["k_ape"], 10.0) and np.isclose(v0["tot_ape"][0], 0.0)    # fragments in the total with no swap: 90 + 10
    assert np.isclose(K.arm_values({"s902010": r}, "D")["tot_ape"][0], 10.0)     # D: row 90 g x rho* 1 -> 90 kcal, fragments dropped (not 100 + double)
    assert np.isclose(K.arm_values({"s902010": r}, "VD")["tot_ape"][0], 0.0)
    assert np.isclose(K.arm_values({"s902010": r}, "VDK")["tot_ape"][0], 0.0)
    assert np.isclose(K.arm_values({"s902010": r}, "V")["tot_ape"][0], 0.0)      # v*=100, rho^=1, c^=1 -> 100 kcal, not 190
    # overlap files decide when present: the small fragment with the larger overlap becomes the row
    r2 = K.scene_record(_frag_run(), _gt1(), "s902011", ov={(1, 1): 10, (1, 2): 50})
    assert r2["rows"][0]["pred"]["k"] == 10


def test_truth_incomplete_scene_excluded_from_kcal_not_volume():
    gt = _gt1()
    gt["items"].append({"id": 2, "name": "leaf", "volume_ml": 30, "mass_g": None, "kcal": None, "off_container": False})
    r = K.scene_record(_frag_run(), gt, "s902012")
    assert r["kcal_ok"] is False
    v = K.arm_values({"s902012": r}, "")
    assert len(v["scenes_k"]) == 0 and len(v["scenes_v"]) == 1 and "k_ape" not in v["items"][("s902012", 1)] and "v_ape" in v["items"][("s902012", 2)]
    assert np.isclose(v["tot_v_ape"][0], 100 * abs(100 / 130 - 1))          # volume total over predicted 90 + 10 vs true 130
    arms = {a: {"s902012": r, "s902010": K.scene_record(_frag_run(), _gt1(), "s902010")} for a in ("vlm", "gtnames", "gtmasks")}
    res = K.report(arms, B=20)
    assert res["configs"]["A0 baseline (VLM names, SAM 3)"]["n_scenes"] == 1 and res["n_scenes_truth_incomplete"]["vlm"] == 1
    assert res["volume_ladder"]["V0 baseline (VLM names, SAM 3)"]["n_scenes"] == 2 and "per-item volume" in K.to_md(res)
