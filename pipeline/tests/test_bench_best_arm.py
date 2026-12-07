"""Tests of pipeline/tools/bench_best_arm.py, the generator of docs/BENCH_BEST_ARM.md (the benchmark sheet of the arm T2(C1)).

    PYTHONPATH=pipeline:. python3 -m pytest pipeline/tests/test_bench_best_arm.py -q

Four groups, cheapest first (the deliberate-defect harness pipeline/tools/bench_best_arm_mutants.py stops at the first failing test):
  1. helper functions on hand-made rows (a missed item counts 100, the shares are inclusive, the pooled plate error, the signs and shares of the paired table, the splice of the document's blocks, the
     registered hashes, the identity machinery itself);
  2. the planner's expectations (a) to (f) at their edges, on the committed tables, and the planner's wording of (d) and (e);
  3. the document against the committed files: its generated blocks are the generator's output for the committed json, and its headline rows are re-derived BY A SECOND, SIMPLER ROUTE that shares no
     code with the generator (plain numpy and an own bootstrap with the first scorer's draw order, from results/bench_best_arm/items_best_arm.csv.gz) at the full B = 10 000;
  4. the live populations (the arm through the committed module, the identity checks of the declaration) against the same second route at a small B, and every identity check as a test.
"""
from __future__ import annotations

import copy
import json
import re
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import bench_best_arm as BB

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/bench_best_arm"
DOC = REPO / "docs/BENCH_BEST_ARM.md"
IP, V3B, VAL = "P1_ip_all", "P1_v3b_all", "P2_val"
ARM_ORDER = ("R0", "C1", "T2_C1", "C2", "CV")
HEAD_ROWS = {"R0": "R0 (shipped gate)", "C1": "C1 (blend)", "T2_C1": "T2(C1) (blend with thin-sheet cap)"}
IDS = ["iii.module", "iii.table", "iv.counts", "iv.partition_ip", "iv.partition_v3b", "i.items_ip", "i.plates_ip", "i.sealed_ip", "i.printed_ip", "i.items_v3b", "i.plates_v3b", "i.sealed_v3b",
       "i.printed_v3b", "i.items_val", "i.plates_val", "i.sealed_val", "i.printed_val", "ii.cells_fit", "ii.rows_thin", "ii.val_plates", "ii.cells_hold", "ii.hold_plates", "ii.hold_affected"]


def _scene(*s):
    return np.array(s, dtype=object)


# ============================================================================================================================ 1. helper functions on hand-made rows
def test_item_stats_missed_item_counts_100():
    vt = np.array([10.0, 20.0, 40.0, 100.0])
    v = np.array([10.0, 0.0, 50.0, 100.0])            # the second item is missed: volume 0
    s = BB.item_stats(v, vt, np.array([True, False, True, True]), _scene("a", "a", "b", "c"), 50)
    assert (s["plates"], s["items"], s["found"], s["missed"]) == (3, 4, 3, 1)
    assert s["median"] == pytest.approx(12.5) and s["mean"] == pytest.approx(31.25)    # errors 0, 100, 25, 0
    assert s["p75"] == pytest.approx(43.75) and s["p90"] == pytest.approx(77.5)
    assert s["signed_median_found"] == pytest.approx(0.0)                              # found items only: 0, +25, 0
    assert s["le10"] == pytest.approx(0.5) and s["le20"] == pytest.approx(0.5)
    assert s["pooled_abs_item"] == pytest.approx(100.0 * 30.0 / 170.0)


def test_item_stats_shares_are_inclusive_and_the_capped_mean_is_separate():
    s = BB.item_stats(np.array([110.0, 120.0, 90.0, 80.0]), np.full(4, 100.0), np.ones(4, bool), _scene("a", "b", "c", "d"), 50)    # errors exactly 10, 20, 10, 20
    assert s["le10"] == pytest.approx(0.5) and s["le20"] == pytest.approx(1.0)
    s = BB.item_stats(np.array([300.0, 100.0]), np.full(2, 100.0), np.ones(2, bool), _scene("a", "b"), 50)                          # errors 200 and 0
    assert s["mean"] == pytest.approx(100.0) and s["mean_cap100"] == pytest.approx(50.0)


def test_item_stats_interval_runs_from_low_to_high_and_clusters_are_scenes():
    rng = np.random.default_rng(3)
    vt = rng.uniform(50, 150, 60)
    v = vt * rng.uniform(0.7, 1.4, 60)
    scene = _scene(*[f"s{i // 6}" for i in range(60)])          # 10 scenes of 6 items
    s = BB.item_stats(v, vt, np.ones(60, bool), scene, 300)
    assert s["lo"] <= s["median"] <= s["hi"]
    by_item = BB.item_stats(v, vt, np.ones(60, bool), _scene(*[f"i{i}" for i in range(60)]), 300)
    assert (s["lo"], s["hi"]) != (by_item["lo"], by_item["hi"])  # clustering by scene is not clustering by item


def test_plate_stats_pooled_error():
    pf = pd.DataFrame({"scene": ["a", "b", "c"], "vt_sum": [100.0, 100.0, 200.0], "X_v": [110.0, 50.0, 300.0], "X_ape": [10.0, 50.0, 50.0], "X_signed": [10.0, -50.0, 50.0]})
    s = BB.plate_stats(pf, "X", 50)
    assert s["plates"] == 3 and s["plate_median"] == pytest.approx(50.0) and s["plate_mean"] == pytest.approx(110.0 / 3.0)
    assert s["pooled_abs_plate"] == pytest.approx(100.0 * 160.0 / 400.0) and s["plate_signed_median"] == pytest.approx(10.0)


def test_paired_stats_signs_and_shares():
    vt = np.full(5, 100.0)
    a = np.array([100.0, 100.0, 100.0, 150.0, 100.0])          # errors 0, 0, 0, 50, 0
    b = np.array([130.0, 140.0, 150.0, 100.0, 160.0])          # errors 30, 40, 50, 0, 60
    sc = _scene("s1", "s2", "s3", "s4", "s5")
    s = BB.paired_stats(a, b, vt, sc, 50)
    assert s["diff"] == pytest.approx(-40.0) and s["median_item_diff"] == pytest.approx(-40.0)     # the arm minus the reference: negative when the arm is better
    assert s["improved"] == pytest.approx(0.8) and s["worse"] == pytest.approx(0.2) and s["equal"] == 0.0
    r = BB.paired_stats(b, a, vt, sc, 50)
    assert r["diff"] == pytest.approx(40.0) and r["improved"] == pytest.approx(0.2) and r["worse"] == pytest.approx(0.8)


def test_splice_replaces_only_the_block_and_refuses_bad_markers():
    doc = "head\n<!-- block: x -->\nold\n<!-- end: x -->\ntail\n"
    assert BB.splice(doc, "x", "new\n") == "head\n<!-- block: x -->\nnew\n<!-- end: x -->\ntail\n"
    for bad in ("head\n<!-- block: x -->\nold\ntail\n", "<!-- block: x -->\n<!-- end: x -->\n<!-- block: x -->\n<!-- end: x -->\n", "<!-- end: x -->\n<!-- block: x -->\n", "no markers"):
        with pytest.raises(SystemExit):
            BB.splice(bad, "x", "new")


def test_registered_hashes_need_exactly_one_value(tmp_path):
    h1, h2, t = "a" * 64, "b" * 64, "c" * 64
    ok = tmp_path / "ok.md"
    ok.write_text(f"x `pipeline/eval/fullplates_thin.py` sha256 {h1}\ny git head 0123456789ab, module sha256 {h1}\nFrozen table: sha256 {t}\n")
    assert BB.registered_hashes(ok) == {"module": h1, "table": t}
    bad = tmp_path / "bad.md"
    bad.write_text(f"`pipeline/eval/fullplates_thin.py` sha256 {h1}\ngit head 0123456789ab, module sha256 {h2}\nFrozen table: sha256 {t}\n")
    with pytest.raises(SystemExit):
        BB.registered_hashes(bad)


def test_hash_check_fails_on_a_wrong_registered_hash(monkeypatch):
    monkeypatch.setattr(BB, "registered_hashes", lambda doc=BB.THIN_DOC: {"module": "0" * 64, "table": "1" * 64})
    checks: list = []
    BB.check_hashes(checks)
    assert [c["id"] for c in checks] == ["iii.module", "iii.table"] and [c["ok"] for c in checks] == [False, False]


def test_close_and_require_identity():
    assert BB._close(1.0, 1.0 + 1e-12) and not BB._close(1.0, 1.0 + 1e-6) and not BB._close(float("nan"), 1.0)
    BB.require_identity([{"id": "x", "claim": "c", "ok": True}])
    with pytest.raises(SystemExit):
        BB.require_identity([{"id": "x", "claim": "c", "ok": True}, {"id": "y", "claim": "c", "ok": False}])


# ============================================================================================================================ 2. the planner's expectations (a) to (f)
def _tables():
    return copy.deepcopy(json.loads((OUT / "bench.json").read_text())["tables"])


def _verdicts(res):
    return {e["id"]: e["held"] for e in BB.expectations(res)}


def test_expectations_as_committed():
    assert _verdicts(_tables()) == {"a": True, "b": True, "c": True, "d": False, "e": None, "f": True}


@pytest.mark.parametrize("ip_median, v3b_median, held", [(14.3, 16.8, True), (15.6, 18.3, True), (14.29, 17.0, False), (15.61, 17.0, False), (15.0, 16.79, False), (15.0, 18.31, False)])
def test_expectation_a_ranges_are_inclusive(ip_median, v3b_median, held):
    r = _tables()
    r["pops"][IP]["arms"]["T2_C1"]["median"], r["pops"][V3B]["arms"]["T2_C1"]["median"] = ip_median, v3b_median
    assert _verdicts(r)["a"] is held


@pytest.mark.parametrize("diff, lo, hi, held", [(-6.0, -7.0, -2.0, True), (-3.5, -5.0, -1.0, True), (-6.01, -7.0, -2.0, False), (-3.49, -5.0, -1.0, False), (-4.5, -6.0, 0.5, False)])
def test_expectation_b_range_and_interval(diff, lo, hi, held):
    r = _tables()
    r["pops"][IP]["paired"]["T2_C1_vs_R0"].update({"diff": diff, "lo": lo, "hi": hi})
    assert _verdicts(r)["b"] is held


@pytest.mark.parametrize("r0, t2, held", [(29.8, 33.0, True), (29.8, 40.0, True), (29.8, 32.99, False), (29.8, 40.01, False), (29.84, 35.0, True), (29.86, 35.0, False)])
def test_expectation_c_range(r0, t2, held):
    r = _tables()
    r["pops"][IP]["arms"]["R0"]["le10"], r["pops"][IP]["arms"]["T2_C1"]["le10"] = r0 / 100.0, t2 / 100.0
    assert _verdicts(r)["c"] is held


@pytest.mark.parametrize("r0, t2, held", [(14.1, 9.0, True), (14.1, 12.5, True), (14.1, 8.99, False), (14.1, 12.51, False), (14.14, 10.0, True), (14.16, 10.0, False)])
def test_expectation_d_range_and_the_planners_reading(r0, t2, held):
    r = _tables()
    r["pops"][IP]["plate"]["R0"]["plate_median"], r["pops"][IP]["plate"]["T2_C1"]["plate_median"] = r0, t2
    e = {x["id"]: x for x in BB.expectations(r)}["d"]
    assert e["held"] is held
    if t2 < 9.0:
        assert "improved more than the planner expected" in e["reading"]


@pytest.mark.parametrize("strict_fall, cap_fall, held", [(9.72, 5.80, None), (8.0, 8.0, True), (7.99, 7.99, False), (5.0, 9.0, None), (12.0, 9.0, True)])
def test_expectation_e_is_not_decidable_when_the_two_means_disagree(strict_fall, cap_fall, held):
    r = _tables()
    a = r["pops"][IP]["arms"]
    a["R0"]["mean"], a["T2_C1"]["mean"] = 40.0, 40.0 - strict_fall
    a["R0"]["mean_cap100"], a["T2_C1"]["mean_cap100"] = 35.0, 35.0 - cap_fall
    e = {x["id"]: x for x in BB.expectations(r)}["e"]
    assert e["held"] is held
    assert e["verdict"].startswith("not decidable as declared") == (held is None)
    if held is None:
        assert f"a fall of {strict_fall:.2f} points" in e["verdict"] and f"a fall of {cap_fall:.2f} points" in e["verdict"]


def test_expectation_f_needs_equal_arms_and_no_changed_item():
    assert _verdicts(_tables())["f"] is True
    r = _tables()
    r["pops"][VAL]["affected_by_cap"] = 1
    assert _verdicts(r)["f"] is False
    r = _tables()
    r["pops"][VAL]["arms"]["T2_C1"]["median"] += 0.5
    assert _verdicts(r)["f"] is False
    r = _tables()
    r["pops"][VAL]["plate"]["T2_C1"]["plate_median"] += 0.01
    assert _verdicts(r)["f"] is False
    r = _tables()
    r["pops"][VAL]["arms"]["C1"]["median"] = r["pops"][VAL]["arms"]["T2_C1"]["median"] = 8.0       # equal, but not the declared 7.8
    assert _verdicts(r)["f"] is False


def test_block_expect_prints_the_planners_wording():
    exps = json.loads((OUT / "bench.json").read_text())["expectations"]
    a = _tables()["pops"][IP]["arms"]
    fs, fc = a["R0"]["mean"] - a["T2_C1"]["mean"], a["R0"]["mean_cap100"] - a["T2_C1"]["mean_cap100"]
    text = BB.block_expect(exps)
    assert (f"not decidable as declared: it holds with the mean of stages 2 and 4 (uncapped; the planner derived the expectation from those tables), a fall of {fs:.2f} points, "
            f"and fails with the first scorer's mean capped at 100, a fall of {fc:.2f} points") in text
    assert "| failed; the arm's value, " in text and "lies below the declared range of 9.0 to 12.5 %: the plate total improved more than the planner expected" in text
    assert text.count("| held |") == 4


# ============================================================================================================================ 3. the document against the committed files (no live populations)
def _block(doc: str, name: str) -> str:
    m = re.search(rf"<!-- block: {name} -->\n(.*?)\n<!-- end: {name} -->", doc, re.S)
    assert m, f"block {name} missing"
    return m.group(1)


def test_document_blocks_are_the_generators_output_for_the_committed_json():
    doc, bench = DOC.read_text(), json.loads((OUT / "bench.json").read_text())
    res = bench["tables"]
    for name, text in (("bench_headline", BB.block_headline(res)), ("bench_parts", BB.block_parts(res)), ("bench_context", BB.block_context(res)), ("bench_paired", BB.block_paired(res)),
                       ("bench_plates", BB.block_plates(res)), ("bench_expect", BB.block_expect(bench["expectations"])), ("bench_identity", BB.block_identity(bench["checks"]))):
        assert _block(doc, name) == text.strip("\n"), name


def test_committed_identity_json_is_complete_and_all_ok():
    d = json.loads((OUT / "identity.json").read_text())
    assert sorted(c["id"] for c in d["checks"]) == sorted(IDS) and d["B"] == 10000
    assert all(c["ok"] is True for c in d["checks"])


# ------------------------------------------------------------------ the second route: plain numpy and an own bootstrap, from the committed item rows only
def _items():
    d = pd.read_csv(OUT / "items_best_arm.csv.gz")
    return {k: g.reset_index(drop=True) for k, g in d.groupby("population", sort=False)}


def _groups(labels):
    labels = np.asarray(labels).astype(str)
    return [np.flatnonzero(labels == n) for n in sorted(set(labels))]


def _boot_ci(stat_of_idx, point, labels, B):
    g = _groups(labels)
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        d[k] = stat_of_idx(np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))]))
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), d


def own_stats(v, vt, found, scene, B):
    v, vt, found = np.asarray(v, float), np.asarray(vt, float), np.asarray(found, bool)
    ape = np.where(found, 100.0 * np.abs(v - vt) / vt, 100.0)                      # strict: a missed item counts 100
    med, lo, hi, _ = _boot_ci(lambda idx: np.median(ape[idx]), np.median(ape), scene, B)
    sg = 100.0 * (v[found] - vt[found]) / vt[found]
    return {"plates": len(set(np.asarray(scene).astype(str))), "items": len(ape), "found": int(found.sum()), "missed": int((~found).sum()), "median": med, "lo": lo, "hi": hi, "mean": ape.mean(),
            "mean_cap100": np.minimum(ape, 100.0).mean(), "p75": np.percentile(ape, 75), "p90": np.percentile(ape, 90), "signed_median_found": np.median(sg), "le10": np.mean(ape <= 10.0),
            "le20": np.mean(ape <= 20.0), "pooled_abs_item": 100.0 * np.abs(v - vt).sum() / vt.sum()}


def own_paired(a, b, vt, found, scene, B):
    vt, found = np.asarray(vt, float), np.asarray(found, bool)
    ea, eb = (np.where(found, 100.0 * np.abs(np.asarray(x, float) - vt) / vt, 100.0) for x in (a, b))
    point = np.median(ea) - np.median(eb)
    _, lo, hi, d = _boot_ci(lambda idx: np.median(ea[idx]) - np.median(eb[idx]), point, scene, B)
    return {"items": len(ea), "plates": len(set(np.asarray(scene).astype(str))), "diff": point, "lo": lo, "hi": hi, "p": min(1.0, 2.0 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1)),
            "median_item_diff": np.median(ea - eb), "improved": np.mean(ea < eb), "worse": np.mean(ea > eb), "equal": np.mean(ea == eb)}


def _row_text(name, s):
    return (f"| {name} | {s['plates']} | {s['items']} ({s['found']} / {s['missed']}) | {s['median']:.1f} [{s['lo']:.1f}, {s['hi']:.1f}] | {s['mean']:.1f} | {s['p75']:.1f} | {s['p90']:.1f} | "
            f"{s['signed_median_found']:.1f} | {100 * s['le10']:.1f} % | {100 * s['le20']:.1f} % |")


def test_document_headline_rows_equal_the_second_route_at_full_B():
    items, doc, head = _items(), _block(DOC.read_text(), "bench_headline"), pd.read_csv(OUT / "headline.csv")
    for key in (IP, V3B, VAL):
        d = items[key]
        for arm, name in HEAD_ROWS.items():
            s = own_stats(d[arm], d["vt"], d["found"].astype(bool), d["scene"], 10000)
            assert _row_text(name, s) in doc, (key, arm)
            c = head[(head.population == key) & (head.arm == arm)].iloc[0]
            for k in ("median", "lo", "hi", "mean", "mean_cap100", "p75", "p90", "signed_median_found", "le10", "le20", "pooled_abs_item", "items", "found", "missed", "plates"):
                assert float(c[k]) == pytest.approx(float(s[k]), rel=1e-9, abs=1e-9), (key, arm, k)


def test_opening_lines_state_what_a_reader_must_not_miss():
    items, doc = _items(), DOC.read_text()
    opening = doc[: doc.index("\n## 0. Declaration")]
    ip = items[IP]
    changed, chips = ip[ip.cap_changes_item == 1], None
    chips = int((changed.family == "Tortilla_Chips").sum())
    assert f"changes {len(changed)} of the {len(ip)} items" in opening and f"{chips} of them tortilla chips" in opening
    assert f"{int(items[V3B].cap_changes_item.sum())} items under the second sensor model" in opening and f"{int(items[VAL].cap_changes_item.sum())} of the {len(items[VAL])} validation items" in opening
    assert "development evidence" in opening and "has not run" in opening
    m = {a: own_stats(ip[a], ip["vt"], ip["found"].astype(bool), ip["scene"], 20) for a in ("R0", "C1", "T2_C1")}
    assert f"(per item, {m['C1']['mean']:.1f} % to {m['T2_C1']['mean']:.1f} %)" in opening and f"({m['C1']['median']:.1f} % to {m['T2_C1']['median']:.1f} %)" in opening
    assert f"({m['R0']['mean']:.1f} % mean, {m['R0']['median']:.1f} % median)" in opening
    assert doc.index("## 0.A1 ") < doc.index("## 1. Identity checks and their results") and doc.index("## 0. Declaration") < doc.index("## 0.A1 ")


# ============================================================================================================================ 4. live populations and the identity checks
@pytest.fixture(scope="module")
def world():
    prior, chain = BB.load_inputs()
    pops = BB.build_pops(chain, prior)
    checks = BB.identity_checks(chain, prior, pops, BB.B_DEFAULT)
    return types.SimpleNamespace(prior=prior, chain=chain, pops=pops, checks=checks)


def test_identity_check_ids_are_complete(world):
    ids = [c["id"] for c in world.checks]
    assert sorted(ids) == sorted(IDS) and len(set(ids)) == 23


@pytest.mark.parametrize("cid", IDS)
def test_identity_check_holds(world, cid):
    c = [x for x in world.checks if x["id"] == cid]
    assert len(c) == 1 and c[0]["ok"] is True, c


def test_count_check_can_fail(world):
    s = copy.deepcopy(world.chain.summary)
    s["val_items"] = 380
    checks: list = []
    BB.check_counts(checks, types.SimpleNamespace(summary=s), world.pops)
    assert {c["id"]: c["ok"] for c in checks}["iv.counts"] is False
    pops = dict(world.pops)
    pops[IP] = {**world.pops[IP], "frame": world.pops[IP]["frame"].iloc[:-1]}
    checks = []
    BB.check_counts(checks, world.chain, pops)
    assert {c["id"]: c["ok"] for c in checks}["iv.counts"] is False


def test_populations_have_the_declared_sizes(world):
    p = world.pops
    assert [len(p[k]["vt"]) for k in (IP, V3B, VAL, "P1_ip_fit", "P1_ip_hold")] == [1209, 1209, 381, 695, 514]
    assert [len(set(p[k]["scene"].tolist())) for k in (IP, V3B, VAL)] == [285, 285, 95]
    assert [int(p[k]["affected"].sum()) for k in (IP, V3B, VAL)] == [int(_items()[k].cap_changes_item.sum()) for k in (IP, V3B, VAL)]


@pytest.mark.parametrize("key", [IP, V3B, VAL])
def test_live_items_equal_the_second_route(world, key):
    pop, d = world.pops[key], _items()[key]
    assert np.array_equal(pop["scene"].astype(str), d["scene"].astype(str))
    assert np.allclose(pop["vt"], d["vt"], rtol=1e-12) and np.array_equal(pop["found"], d["found"].astype(bool)) and np.array_equal(pop["affected"], d["cap_changes_item"].astype(bool))
    for arm in ARM_ORDER:
        assert np.allclose(pop["arms"][arm], d[arm], rtol=1e-9, atol=1e-9), arm
        mine = own_stats(d[arm], d["vt"], d["found"].astype(bool), d["scene"], 400)
        live = BB.item_stats(pop["arms"][arm], pop["vt"], pop["found"], pop["scene"], 400)
        for k, x in mine.items():
            assert live[k] == pytest.approx(float(x), rel=1e-9, abs=1e-9), (arm, k)


@pytest.mark.parametrize("key", [IP, V3B, VAL])
def test_live_paired_equal_the_second_route(world, key):
    pop, d = world.pops[key], _items()[key]
    for a, ref in (("T2_C1", "R0"), ("C1", "R0"), ("T2_C1", "C1")):
        mine = own_paired(d[a], d[ref], d["vt"], d["found"].astype(bool), d["scene"], 400)
        live = BB.paired_stats(pop["arms"][a], pop["arms"][ref], pop["vt"], pop["scene"], 400)
        for k, x in mine.items():
            assert live[k] == pytest.approx(float(x), rel=1e-9, abs=1e-9), (a, ref, k)


@pytest.mark.parametrize("key", [IP, V3B, VAL])
def test_live_plates_equal_the_second_route(world, key):
    pf = world.pops[key]["pf"]
    pp = pd.read_csv(OUT / "plates_per_plate.csv")
    pp = pp[pp.population == key].reset_index(drop=True)
    assert np.array_equal(pf["scene"].astype(str), pp["scene"].astype(str)) and np.allclose(pf["vt_sum"], pp["vt_sum"], rtol=1e-12)
    for arm in ("R0", "C2", "C1", "T2_C1"):
        assert np.allclose(pf[f"{arm}_v"], pp[f"{arm}_v"], rtol=1e-9, atol=1e-9), arm
        v, vt = pp[f"{arm}_v"].to_numpy(float), pp["vt_sum"].to_numpy(float)
        ape = 100.0 * np.abs(v / vt - 1.0)
        med, lo, hi, _ = _boot_ci(lambda idx: np.median(ape[idx]), np.median(ape), pp["scene"], 400)
        live = BB.plate_stats(pf, arm, 400)
        mine = {"plates": len(ape), "plate_median": med, "plate_lo": lo, "plate_hi": hi, "plate_mean": ape.mean(), "plate_p90": np.percentile(ape, 90), "plate_signed_median": np.median(100.0 * (v / vt - 1.0)),
                "pooled_abs_plate": 100.0 * np.abs(v - vt).sum() / vt.sum()}
        for k, x in mine.items():
            assert live[k] == pytest.approx(float(x), rel=1e-9, abs=1e-9), (arm, k)
