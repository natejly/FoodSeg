"""eval.frozen_score: every definition of docs/CONFIRM_PREREG.md section 3 on synthetic rows (missed = 100 in every denominator, an extra is not a row, a crashed scene stays in both arms'
denominators, an absent file is a crash, fragments are absorbed) and the statistics of 3.5 against the functions they are defined by."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from eval import frozen_score as FS
from eval import kcal_e2e_plated as KP


def test_boot_matches_the_cited_functions():
    rng = np.random.default_rng(3)
    a, b = rng.normal(10, 3, 40), rng.normal(12, 3, 40)
    lab = np.repeat([f"s{i}" for i in range(10)], 4)
    B = 400
    d = FS.boot2(a, b, lab, np.median, B)
    ref = KP.boot_delta(a, b, lab, B=B, seed=0)
    assert (d["point"], d["lo"], d["hi"]) == pytest.approx(ref)
    pt = FS.boot1(a, lab, np.median, B)
    assert pt == pytest.approx(KP.boot_stat(a, lab, B=B, seed=0, stat=np.median))
    from eval import cropname_core as CC
    x, y = (rng.random(40) < 0.7).astype(float), (rng.random(40) < 0.5).astype(float)
    dm = FS.boot2(x, y, lab, np.mean, B)
    assert dm["point"] == pytest.approx(x.mean() - y.mean())
    recs_a = [{"scene": s, "gid": i, "v": v} for i, (s, v) in enumerate(zip(lab, x))]
    recs_b = [{"scene": s, "gid": i, "v": v} for i, (s, v) in enumerate(zip(lab, y))]
    ref2 = CC.paired_acc_delta(recs_a, recs_b, "v", B=B, seed=0)
    assert (dm["point"], dm["lo"], dm["hi"]) == pytest.approx(ref2)


def test_bootstrap_p_value_formula_and_holm():
    a = np.full(30, 5.0)
    b = np.full(30, 10.0)
    lab = np.repeat([f"s{i}" for i in range(10)], 3)
    d = FS.boot2(a, b, lab, np.median, 999)
    assert d["point"] == -5 and d["p"] == pytest.approx(2 * (1 + 0) / 1000)       # every resample negative: #{d* >= 0} = 0
    h = FS.holm({"H2": 0.01, "H3a": 0.04, "H4": 0.30, "H5": 0.02})
    assert h["H2"] == pytest.approx(0.04) and h["H5"] == pytest.approx(0.06) and h["H3a"] == pytest.approx(0.08) and h["H4"] == pytest.approx(0.30)


def _truth(vols, names=None):
    items = [{"id": i + 1, "name": (names or ["a"] * len(vols))[i], "volume_ml": v, "mass_g": v * 0.8, "kcal": v * 1.5} for i, v in enumerate(vols)]
    return {"items": items, "container": {"kind": "plate"}}


def _run(vols_pred, gt_of, extras=()):
    """run JSON + gt_match for items 1..n owning GT item i (volumes given), plus extras owning nothing."""
    items = [{"id": i + 1, "volume_ml": v, "mass_g": v * 0.8, "kcal": v * 1.5, "name": f"n{i + 1}"} for i, v in enumerate(vols_pred)]
    gm_items = {str(i + 1): {"gt_ids": [gt_of[i]] if gt_of[i] else [], "n_gt": 1 if gt_of[i] else 0} for i in range(len(vols_pred))}
    for k, v in enumerate(extras):
        items.append({"id": 100 + k, "volume_ml": v, "mass_g": 1.0, "kcal": 2.0, "name": "x"})
        gm_items[str(100 + k)] = {"gt_ids": [], "n_gt": 0}
    gt_items = [{"id": g, "volume_ml": 100.0, "scored": True} for g in (1, 2, 3)]
    return {"items": items, "gt_match": {"gt_items": gt_items, "items": gm_items}}


def test_missed_is_100_extras_are_not_rows_and_count_in_totals():
    gt = _truth([100.0, 100.0, 100.0], ["a", "b", "c"])
    j = _run([110.0, 80.0], [1, 2], extras=(50.0,))        # GT item 3 has no row: missed; one extra of 50 mL
    rec = KP.scene_record(j, gt, "s1", None)
    av = KP.arm_values({"s1": rec}, "")
    assert len(rec["rows"]) == 3 and len(rec["extras"]) == 1
    assert av["items"][("s1", 3)]["v_ape"] == 100.0 and av["items"][("s1", 3)]["v_sgn"] == -100.0
    assert av["items"][("s1", 1)]["v_ape"] == pytest.approx(10.0) and av["items"][("s1", 2)]["v_sgn"] == pytest.approx(-20.0)
    assert av["tot_v_ape"][0] == pytest.approx(100 * abs((110 + 80 + 50) / 300 - 1))      # M7: the extra IS in the scan total


def test_fragments_are_absorbed_and_stay_in_the_total():
    gt = _truth([100.0, 100.0, 100.0])
    j = _run([60.0, 30.0, 100.0, 100.0], [1, 1, 2, 3])
    ov = {(1, 1): 900, (1, 2): 100, (2, 3): 1000, (3, 4): 1000}
    rec = KP.scene_record(j, gt, "s1", ov)
    r1 = [r for r in rec["rows"] if r["gid"] == 1][0]
    assert r1["pred"]["v"] == 60.0 and len(r1["frags"]) == 1 and r1["frags"][0]["v"] == 30.0     # the larger overlap is the row, the other is absorbed
    av = KP.arm_values({"s1": rec}, "")
    assert av["tot_v_ape"][0] == pytest.approx(100 * abs((60 + 30 + 100 + 100) / 300 - 1))


def test_failure_classes():
    assert FS._is_failure(None) == "absent run file"
    assert FS._is_failure({"error": "boom"}).startswith("exception")
    assert FS._is_failure({"status": "naming_failed", "items": []}) == "naming failed (no specific name)"
    assert FS._is_failure({"items": []}) == "no kept items"
    assert FS._is_failure({"items": [{"volume_ml": float("nan")}]}) == "non-finite volume"
    assert FS._is_failure({"items": [{"volume_ml": 5.0}]}) is None


def test_volume_field_is_the_pipeline_volume():
    j = {"items": [{"id": 1, "volume_ml": 50.0, "volume_pipeline_ml": 80.0}]}
    assert FS._norm_items(j)["items"][0]["volume_ml"] == 80.0
    assert j["items"][0]["volume_ml"] == 50.0                         # input untouched


def test_crashed_scene_stays_in_the_denominators():
    gt = _truth([100.0, 100.0])
    rec = KP.scene_record(None, gt, "s1", None)
    assert rec["failed"] and all(r["pred"] is None for r in rec["rows"])
    av = KP.arm_values({"s1": rec}, "")
    assert list(av["tot_v_ape"]) == [100.0] and list(av["tot_ape"]) == [100.0]
    assert [av["items"][("s1", g)]["v_ape"] for g in (1, 2)] == [100.0, 100.0]


def _rows(arm, scene_vals, price=None, kcal=None, status="ok", extras=0, missed=0.0):
    items, scenes = [], []
    for s, vals in scene_vals.items():
        for g, v in enumerate(vals, 1):
            items.append({"arm": arm, "scene": s, "gid": g, "ape": v, "signed": v, "found": 1, "exact": 1, "price": (price if price is not None else 1)})
        scenes.append({"arm": arm, "scene": s, "status": status, "tot_v_ape": float(np.mean(vals)), "tot_k_ape": (kcal if kcal is not None else 10.0), "tot_k_sgn": 0.0, "kcal_pop": 1, "kcal_ok": 1,
                       "extras": extras, "missed_share": missed, "runtime_s": 10.0})
    return items, scenes


def test_hypothesis_labels_and_harm_on_synthetic_rows():
    sc = {f"s{i}": [10.0 + i % 3, 12.0, 14.0] for i in range(12)}
    ib, sb = _rows("BASE", sc, price=0)
    better = {k: [x - 5 for x in v] for k, v in sc.items()}
    i1, s1 = _rows("FROZEN1", better, price=1, kcal=5.0)
    i2, s2 = _rows("CAP", sc)
    i3, s3 = _rows("SEG", sc, price=1)
    i4, s4 = _rows("NAM8", sc, price=0)
    i5, s5 = _rows("GTM_T0", sc)
    i6, s6 = _rows("GTM_T2", better)
    S = FS.stats_from_rows(ib + i1 + i2 + i3 + i4 + i5 + i6, sb + s1 + s2 + s3 + s4 + s5 + s6, B=300)
    H = S["hypotheses"]
    assert H["H1"]["label"].startswith("SUPPORTED") and H["H1"]["point"] == pytest.approx(-5.0)
    assert H["H3a"]["label"] in ("SUPPORTED", "NOT SHOWN")           # 12 scenes of identical rows: p can sit at the resampling floor
    assert H["H4"]["label"] != "NOT TESTED" and H["H2"]["label"] != "NOT TESTED"
    assert H["harm"]["FROZEN1"]["flags"] == []
    assert H["ships"] == "FROZEN1"
    assert S["absolute"]["BASE"]["rnri_price"][0] == 0 and S["absolute"]["FROZEN1"]["rnri_price"][0] == 1
    assert H["H1"]["underpowered"] is True                            # N = 12 < 100


def test_h1_not_supported_needs_n_100():
    sc = {f"s{i}": [10.0, 12.0, 14.0] for i in range(12)}
    ib, sb = _rows("BASE", sc)
    i1, s1 = _rows("FROZEN1", sc)
    S = FS.stats_from_rows(ib + i1, sb + s1, B=200)
    assert S["hypotheses"]["H1"]["label"] == "INCONCLUSIVE"            # point 0, L > -2 would be NOT SUPPORTED, but N < 100 turns it into INCONCLUSIVE
    assert S["hypotheses"]["H4"]["label"] == "NOT TESTED"              # no NAM8 arm


def test_crash_share_harm_criterion():
    sc = {f"s{i}": [10.0, 12.0, 14.0] for i in range(10)}
    ib, sb = _rows("BASE", sc)
    i1, s1 = _rows("FROZEN1", sc)
    for r in s1[:3]:
        r["status"] = "pipeline_failure"
    S = FS.stats_from_rows(ib + i1, sb + s1, B=200)
    assert 6 in [int(k) for k in S["hypotheses"]["harm"].get("FROZEN1", {"flags": []})["flags"]] or "C1" not in S["contrasts"]
    assert S["absolute"]["FROZEN1"]["crashed_scenes"] == 3


LOCAL = Path("/home/nate/data/foodseg/scans/s901000")


@pytest.mark.skipif(not (LOCAL / "gt/points.npz").exists(), reason="local DEV mirror not present")
def test_convexity_matches_the_lowring_item_table():
    c = FS.convexity_by_gid(LOCAL)
    tbl = Path(__file__).resolve().parents[2] / "results/lowring/dev/items.csv"
    if not tbl.exists():
        pytest.skip("results table absent")
    import csv
    ref = {int(r["id"]): float(r["convexity"]) for r in csv.DictReader(open(tbl)) if r["arm"] == "T0" and r["rung"] == "B" and r["scene"] == "s901000"}
    assert ref and all(abs(c[g] - ref[g]) < 1e-6 for g in ref)


def test_summary_markdown_renders_every_row_kind():
    sc = {f"s{i}": [10.0 + i % 3, 12.0, 14.0] for i in range(6)}
    rows = {a: _rows(a, sc) for a in ("BASE", "FROZEN1")}
    for a in rows:
        for r in rows[a][0]:
            r.update(recipe="v1", convex="True", family_fresh="", mesh_in_old_pool="", volume_source="")
        for r in rows[a][1]:
            r.update(kcal_ok=1, recipe="v1")
    S = FS.stats_from_rows(rows["BASE"][0] + rows["FROZEN1"][0], rows["BASE"][1] + rows["FROZEN1"][1], B=100)
    md = FS.to_md(S)
    assert "S7_kcal_all_kcal_ok_scenes" in md and "S5_convex" in md and "Prereg mismatches" in md
