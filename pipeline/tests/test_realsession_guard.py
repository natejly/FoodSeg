"""pipeline/eval/realsession_guard.py: amendment A6 of docs/REAL_SESSION_PREREG.md (a crash guard in the registered scoring).  Synthetic items, sheets, run files and label maps only.

What is pinned: the sealed matcher raises on a leftover item of negative volume (the defect); the guarded matcher does not, pairs the other items as before, and gives the same answer as the sealed one
on every input on which the sealed one does not raise; a name match keeps its food and its volume; the registered flow (`score_combo`, `run_scoring`), the cell comparison and the region row of A5, the
three-volume join and the development comparison all use it; the flagged items are listed with their role; the sealed module is restored after every call."""
from __future__ import annotations

import contextlib
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_driver as D  # noqa: E402
from eval import realsession_guard as GD  # noqa: E402
from eval import realsession_idmatch as I  # noqa: E402
from eval import realsession_idmatch_dev as DEV  # noqa: E402
from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402
from eval import realsession_threevol as T  # noqa: E402
from test_realsession_idmatch import World, default_items  # noqa: E402
from test_realsession_threevol import build_fetch, make_tv  # noqa: E402

SEALED = S.match_items


def truths(*pairs):
    return [{"item_id": f"t{k}", "food_name": n, "vol_truth_ml": v} for k, (n, v) in enumerate(pairs)]


def item(i, name, vol, **kw):
    d = {"item_id": i, "name": name, "volume_ml": vol, "mass_g": None, "kcal": None}
    d.update(kw)
    return d


# ------------------------------------------------------------------------------------------------------------ rule 1: who is flagged

@pytest.mark.parametrize("v,flag", [(None, True), (0, True), (0.0, True), (-1e-9, True), (-5.0, True), (float("nan"), True), (float("inf"), True), (-float("inf"), True), ("3.5", True), (True, True),
                                    (1e-9, False), (5, False), (5.0, False), (np.float64(2.5), False), (np.int64(7), False)])
def test_an_item_is_flagged_unless_its_volume_is_a_positive_finite_number(v, flag):
    assert GD.flagged({"volume_ml": v}) is flag


def test_an_item_without_a_volume_key_is_flagged():
    assert GD.flagged({"name": "x"}) is True


# ------------------------------------------------------------------------------------------------------------ the defect and the repair

def test_the_sealed_matcher_raises_on_a_leftover_item_of_negative_volume_and_the_guarded_one_pairs_the_others():
    t = truths(("apple", 100.0), ("bread", 140.0))
    p = [item(1, "item one", 98.0), item(2, "item two", -5.0)]
    with pytest.raises(ValueError, match="math domain error"):
        SEALED(t, p, "hybrid")
    res = GD.match_items(t, p, "hybrid")
    assert res["t0"] is p[0] and res["t1"] is None                                  # the item of 98 mL is the pair of the 100 mL food, nothing else is paired; the original item dict is returned
    assert GD.match_items(t, p, "assign")["t0"] is p[0]
    with pytest.raises(ValueError):
        SEALED(t, p, "assign")


def test_the_guarded_result_equals_the_result_without_the_flagged_item_when_it_is_nobodys_name():
    t = truths(("apple", 100.0), ("bread", 140.0))
    good = [item(1, "item one", 98.0), item(2, "item two", 150.0)]
    bad = [item(9, "fragment", -0.3)]
    for order in (good + bad, bad + good, [good[0]] + bad + [good[1]]):
        got = GD.match_items(t, order, "hybrid")
        want = SEALED(t, good, "hybrid")
        assert {k: (None if v is None else v["item_id"]) for k, v in got.items()} == {k: (None if v is None else v["item_id"]) for k, v in want.items()}


def test_a_name_matched_item_keeps_its_food_and_its_volume_even_when_the_volume_is_not_positive():
    t = truths(("apple", 100.0), ("bread", 140.0))
    for vol in (-5.0, 0.0, None):
        p = [item(1, "Apple", vol), item(2, "item two", 150.0)]
        want = SEALED(t, p, "hybrid")                                                # the sealed matcher does not raise here: the apple is matched by name, bread is paired with the other item
        got = GD.match_items(t, p, "hybrid")
        assert all(got[k] is want[k] for k in want) and got["t0"] is p[0] and got["t0"]["volume_ml"] == vol


def test_zero_none_and_absent_volumes_were_ignored_by_the_sealed_pairing_and_still_are():
    t = truths(("apple", 100.0), ("bread", 140.0))
    p = [item(1, "x", 0.0), item(2, "y", None), {"item_id": 3, "name": "z"}, item(4, "w", 101.0)]
    want = SEALED(t, p, "hybrid")
    got = GD.match_items(t, p, "hybrid")
    assert all(got[k] is want[k] for k in want) and got["t0"] is p[3]


def test_no_leftover_food_means_the_negative_item_was_never_evaluated_and_nothing_changes():
    t = truths(("apple", 100.0))
    p = [item(1, "apple", 100.0), item(2, "frag", -3.0)]
    want = SEALED(t, p, "hybrid")
    got = GD.match_items(t, p, "hybrid")
    assert got["t0"] is want["t0"] is p[0]


def test_every_mode_and_an_empty_truth_or_prediction_are_handled():
    t = truths(("apple", 100.0))
    assert GD.match_items([], [item(1, "a", -1.0)], "hybrid") == {}
    assert GD.match_items(t, [], "hybrid") == {"t0": None}
    p = [item(1, "apple", -1.0)]
    assert GD.match_items(t, p, "name")["t0"] is p[0]
    assert GD.match_items(t, p, "assign")["t0"] is None                                # the assignment on volume cannot use an item without a positive volume
    with pytest.raises(ValueError):
        GD.match_items(t, p, "nonsense")


def test_the_guarded_matcher_agrees_with_the_sealed_one_wherever_the_sealed_one_does_not_raise():
    """Randomised: names from a small pool (so some match, some do not), volumes positive, zero, none, absent or negative (what the adapter can hand over), all three modes."""
    rng = random.Random(20261205)
    pool = ["apple", "bread", "rice", "kiwi", "x", "y"]
    raised = flagged_ok = 0
    for case in range(1500):
        n_t, n_p = rng.randint(0, 3), rng.randint(0, 5)
        t = [{"item_id": f"t{k}", "food_name": rng.choice(pool[:4]), "vol_truth_ml": 0.0 if rng.random() < 0.08 else rng.uniform(5, 300)} for k in range(n_t)]
        p = []
        for k in range(n_p):
            kind = rng.random()
            vol = rng.uniform(1, 300) if kind < 0.55 else (-rng.uniform(0.01, 3) if kind < 0.75 else (0.0 if kind < 0.85 else None))
            it = item(k, rng.choice(pool), vol)
            if rng.random() < 0.05:
                it.pop("volume_ml")
            p.append(it)
        for how in ("name", "hybrid", "assign"):
            try:
                want = SEALED(t, p, how)
            except ValueError:
                want = None
            got = GD.match_items(t, p, how)                                           # never raises
            assert set(got) == {x["item_id"] for x in t}
            used = [v for v in got.values() if v is not None]
            assert len({id(v) for v in used}) == len(used) and all(any(v is q for q in p) for v in used)             # a one-to-one assignment of items of the run
            if want is not None:
                assert all(got[k] is want[k] for k in want), (case, how)
                flagged_ok += any(GD.flagged(q) for q in p)
            else:
                raised += 1
                for k, v in got.items():
                    if v is not None and GD.flagged(v):                                # a flagged item is paired only through its name
                        food = next(x for x in t if x["item_id"] == k)
                        assert how != "assign" and R.norm_name(v["name"]) == R.norm_name(food["food_name"])
    assert raised > 100 and flagged_ok > 300                                           # the generator does produce the failure and many unaffected cases with flagged items


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -float("inf"), True, "7", None])
@pytest.mark.parametrize("how", ["hybrid", "assign"])
def test_values_the_adapter_never_hands_over_are_hidden_from_the_pairing_like_any_flagged_item(bad, how):
    """NaN, infinite, boolean and string volumes cannot reach the matcher through the adapter (`_num` maps them to None).  Should one arrive, the guard pairs the other items as if the item were not there; the sealed
    matcher would give NO pairing at all for NaN and infinity (every permutation that uses the item has a cost that is never below the initial one), which is why rule 4 of A6 is stated for what the adapter hands over."""
    t = truths(("apple", 100.0), ("bread", 200.0))
    odd, good = item(1, "q", bad), item(2, "r", 150.0)
    want = SEALED(t, [good], how)
    got = GD.match_items(t, [odd, good], how)
    assert {k: (None if v is None else v["item_id"]) for k, v in got.items()} == {k: (None if v is None else v["item_id"]) for k, v in want.items()} and got["t1"] is good
    if isinstance(bad, float) and bad > 0 or bad != bad:
        assert SEALED(t, [odd, good], how) == {"t0": None, "t1": None}                                    # NaN and +inf: no pairing at all
    if bad == -float("inf"):
        with pytest.raises(ValueError):                                                                  # -inf: the sealed matcher raises like for a negative volume
            SEALED(t, [odd, good], how)


# ------------------------------------------------------------------------------------------------------------ installing the guard in the sealed module

def test_installed_wraps_the_matcher_in_place_and_always_restores_it():
    assert S.match_items is SEALED
    with GD.installed():
        assert S.match_items is not SEALED and S.match_items.a6_guarded
    assert S.match_items is SEALED
    with pytest.raises(RuntimeError):
        with GD.installed():
            raise RuntimeError("boom")
    assert S.match_items is SEALED
    with GD.installed():
        inner = S.match_items
        with GD.installed():
            assert S.match_items is inner                                              # idempotent: a guarded matcher is not wrapped twice
    assert S.match_items is SEALED


def test_the_guard_composes_with_an_assignment_installed_by_the_sensitivity_row():
    seen = []

    def fake(truth, pred, how):
        seen.append([p["volume_ml"] for p in pred])
        return {t["item_id"]: pred[0] for t in truth}

    p = [item(1, "x", -4.0), item(2, "y", 5.0)]
    with I.patched_match(fake):
        with GD.installed():
            res = S.match_items(truths(("apple", 1.0)), p, "hybrid")
        assert S.match_items is fake
    assert res["t0"] is p[0] and seen == [[None, 5.0]]                                 # the assignment sees the flagged item without a volume and the original comes back
    assert S.match_items is SEALED


def test_the_direct_guarded_matcher_is_not_changed_by_a_patch_of_the_sealed_module():
    t = truths(("apple", 100.0))
    p = [item(1, "q", 99.0)]
    with I.patched_match(lambda *a: {"t0": None}):
        assert GD.match_items(t, p, "hybrid")["t0"] is p[0]


def test_the_sealed_file_and_its_tests_are_not_touched():
    import subprocess
    repo = Path(__file__).resolve().parents[2]
    r = subprocess.run([sys.executable, "scripts/famm_seal_check.py", "pipeline/eval/realsession_guard.py", "pipeline/eval/realsession_driver.py", "pipeline/eval/realsession_idmatch.py",
                        "pipeline/eval/realsession_idmatch_dev.py", "pipeline/eval/realsession_threevol.py"], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    seal = json.loads((repo / "results" / "confirm" / "sealed" / "SEAL.json").read_text())["files"]
    assert "pipeline/eval/realsession_score.py" in seal                                # the reason for the wrapper


# ------------------------------------------------------------------------------------------------------------ the registered flow end to end

@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


def with_fragment(vol=-2.0, name="item three", mask=3, extra=None):
    def items_for(scan, arm):
        return default_items() + [{"id": 3, "name": name, "volume_ml": vol, "mask_ids": [mask]}] + (extra or [])
    return items_for


def tables_bytes(out: Path):
    return {str(f.relative_to(out)): f.read_bytes() for f in sorted((out / "tables").glob("*/*/tables.json"))}


def test_a_scan_with_a_leftover_item_of_negative_volume_no_longer_stops_the_scoring(world, monkeypatch):
    world.fill(with_fragment())
    with monkeypatch.context() as m:                                                    # the registered flow without the guard (the state before A6): the whole scoring stops
        m.setattr(D.GD, "installed", contextlib.nullcontext)
        with pytest.raises(ValueError, match="math domain error"):
            world.run(None, out=world.tmp / "o_unguarded")
    world.run(None, out=world.tmp / "o_guarded")
    assert (world.tmp / "o_guarded" / "tables" / "frozen" / "automatic" / "tables.md").exists()


def test_the_tables_with_the_flagged_fragment_equal_the_tables_without_it(world):
    world.fill(with_fragment())
    world.run(None, out=world.tmp / "o_with")
    world.fill(lambda s, a: default_items())
    world.run(None, out=world.tmp / "o_without")
    a, b = tables_bytes(world.tmp / "o_with"), tables_bytes(world.tmp / "o_without")
    assert len(a) == 4 and a == b                                                       # every registered number of a food plate is that of the scan without the fragment


def test_the_flagged_items_are_listed_with_their_role_in_a_csv_and_in_the_summary(world):
    world.fill(with_fragment(vol=-2.0))
    world.run(None, out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "nonpositive_items.csv").open()))
    assert list(rows[0]) == GD.COLUMNS
    assert len(rows) == 4 * 12 and {r["role"] for r in rows} == {"extra"} and {r["flag"] for r in rows} == {GD.FLAG}       # four combinations x (3 plates x (3 guided + 1 free scan)), one fragment each
    r0 = next(r for r in rows if r["combination"] == "frozen / automatic" and r["mode"] == "guided")
    assert r0["item_id"] == "3" and r0["name"] == "item three" and float(r0["volume_ml"]) == -2.0 and r0["arm"] == "FROZEN1" and r0["pipeline"] == "frozen" and r0["order"] == "automatic"
    assert {r["arm"] for r in rows if r["mode"] == "free" and r["pipeline"] == "shipped"} == {"BASE"}
    text = (world.tmp / "o" / "SUMMARY.md").read_text()
    assert "## Items of non-positive volume (amendment A6)" in text and "extra item with the flag \"non-positive volume\"" in text and "item three" in text


def test_a_session_without_such_an_item_says_so_and_writes_an_empty_csv(world):
    world.fill(lambda s, a: default_items())
    world.run(None, out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "nonpositive_items.csv").open()))
    assert rows == [] and (world.tmp / "o" / "nonpositive_items.csv").read_text().strip() == ",".join(GD.COLUMNS)
    assert "No pipeline item has a volume that is not a positive finite number" in (world.tmp / "o" / "SUMMARY.md").read_text()


def test_a_name_matched_item_of_zero_volume_is_listed_as_matched_by_name_and_scored_as_before(world):
    def items_for(scan, arm):
        return [{"id": 1, "name": "apple", "volume_ml": 0.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 140.0, "mask_ids": [2]}]
    world.fill(items_for)
    world.run(None, out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "nonpositive_items.csv").open()))
    assert rows and {r["role"] for r in rows} == {"matched by name"} and {r["name"] for r in rows} == {"apple"}
    t = json.loads((world.tmp / "o" / "tables" / "frozen" / "automatic" / "tables.json").read_text())
    assert t["P1"]["ci"]["est"] == pytest.approx(-50.0, abs=1e-3)                          # the registered handling: the zero-volume apple is a -100 % item (the bread is exact), not a missing one


def test_a_control_scan_keeps_its_counted_false_items_and_volume(world):
    """The guard does not touch the handling of an empty-plate control (`false_items` counts every item of the result, `false_volume_ml` adds the volumes as registered)."""
    res = {"items": [item(1, "a", 5.0), item(2, "b", -2.0), item(3, "c", None)]}
    rows = S.build_rows({"scans": [{"scan_folder": "c1", "plate_id": "E01", "mode": "free", "repeat": 1, "valid": True}], "pairs": []}, {"c1": res}, "hybrid")
    assert rows[0]["false_items"] == 3 and rows[0]["false_volume_ml"] == pytest.approx(3.0)
    with GD.installed():
        rows2 = S.build_rows({"scans": [{"scan_folder": "c1", "plate_id": "E01", "mode": "free", "repeat": 1, "valid": True}], "pairs": []}, {"c1": res}, "hybrid")
    assert rows2 == rows
    rep = GD.scan_report([], res["items"], "hybrid")
    assert [r["role"] for r in rep] == ["extra", "extra"] and [r["item_id"] for r in rep] == [2, 3]


A3_FREE = {"registered": True, "primary": "masks-first", "primary_order": "masks-first", "primary_pipeline": "SEG", "family": "frozen", "mode": "free", "message": "x"}


def test_the_listing_names_the_true_mode_and_arm_of_each_scan_when_the_primary_pipeline_is_read_on_the_free_scans(world):
    """`score_combo` exchanges the two mode names for the sealed scorer when the primary mode is FREE; the listing of the flagged items must still say guided for a guided scan (and FROZEN1 as its arm)."""
    world.fill(with_fragment())
    world.run(None, out=world.tmp / "o", a3=A3_FREE)
    rows = list(csv.DictReader((world.tmp / "o" / "nonpositive_items.csv").open()))
    g = [r for r in rows if r["combination"] == "frozen / automatic" and r["mode"] == "guided"]
    f = [r for r in rows if r["combination"] == "frozen / automatic" and r["mode"] == "free"]
    assert len(g) == 9 and len(f) == 3 and {r["arm"] for r in g} == {"FROZEN1"} and {r["arm"] for r in f} == {"SEG"}
    assert {r["arm"] for r in rows if r["pipeline"] == "shipped" and r["mode"] == "guided"} == {"CAP"}


# ------------------------------------------------------------------------------------------------------------ the region row (A5) alike

def test_the_region_row_runs_on_a_scan_with_a_negative_leftover_and_lists_it_as_extra(world):
    world.fill(with_fragment(vol=-2.0))
    world.run(world.write_regions(), out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "idmatch" / "nonpositive_items.csv").open()))
    assert rows and {r["role"] for r in rows} == {"extra"} and {r["flag"] for r in rows} == {GD.FLAG}
    summ = json.loads((world.tmp / "o" / "idmatch" / "summary.json").read_text())
    for comb, c in summ["combinations"].items():
        assert c["counts"]["guided"]["matched"] == 18 and c["counts"]["guided"]["extra_items"] == 9 and c["registered_same_scans"]["n_items"] == 6        # the fragment is an extra item of every scan
    md = (world.tmp / "o" / "idmatch" / "IDMATCH.md").read_text()
    assert "Items of non-positive volume (amendment A6)" in md and "item three" in md
    assert "Items of non-positive volume (amendment A6)" in (world.tmp / "o" / "SUMMARY.md").read_text()


def test_under_region_identity_a_flagged_item_that_claims_a_click_stays_matched_with_its_volume(world):
    def items_for(scan, arm):
        return [{"id": 1, "name": "item one", "volume_ml": 0.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 140.0, "mask_ids": [2]}]
    world.fill(items_for)
    world.run(world.write_regions(), out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "idmatch" / "nonpositive_items.csv").open()))
    assert rows and {r["role"] for r in rows} == {"matched by region"}
    cells = list(csv.DictReader((world.tmp / "o" / "idmatch" / "cells.csv").open()))
    apple = [c for c in cells if c["combination"] == "frozen / automatic" and c["food"] == "P01a"][0]
    assert apple["region_item"] == "1" and float(apple["region_err_pct"]) == pytest.approx(-100.0)


def test_under_region_identity_a_flagged_item_that_claims_two_clicks_is_a_merged_item(world):
    def items_for(scan, arm):
        return [{"id": 1, "name": "blob", "volume_ml": -3.0, "mask_ids": [1, 2]}]
    world.fill(items_for)
    world.run(world.write_regions(), out=world.tmp / "o")
    rows = list(csv.DictReader((world.tmp / "o" / "idmatch" / "nonpositive_items.csv").open()))
    assert rows and {r["role"] for r in rows} == {"merged"}


def test_the_comparison_of_cells_calls_the_registered_matcher_with_the_guard(world, monkeypatch):
    world.fill(with_fragment(vol=-2.0))
    seen = []
    real = GD.match_items

    def spy(truth, pred, how):
        seen.append(len(pred))
        return real(truth, pred, how)
    monkeypatch.setattr(I.GD, "match_items", spy)
    world.run(world.write_regions(), out=world.tmp / "o")
    assert seen and all(n == 3 for n in seen)                                           # called directly (not through the sealed module) on the three items of every scan


def test_no_flagged_item_means_no_file_content_and_no_extra_sentence_in_the_region_section(world):
    world.fill(lambda s, a: default_items())
    world.run(world.write_regions(), out=world.tmp / "o")
    assert (world.tmp / "o" / "idmatch" / "nonpositive_items.csv").read_text().strip() == ",".join(GD.COLUMNS)
    assert "Items of non-positive volume" not in (world.tmp / "o" / "idmatch" / "IDMATCH.md").read_text()


# ------------------------------------------------------------------------------------------------------------ the join of the three-volume readout

def test_the_three_volume_join_uses_the_guarded_matcher_and_keeps_the_matched_rows(tmp_path):
    session, fetch, ip, sp = build_fetch(tmp_path)
    make_tv(session, fetch)
    before = T.readout_rows(session, fetch)
    folders = [s["scan_folder"] for s in session["scans"] if s["mode"] == "guided"]
    for root in ("root", "root_m"):
        f = next((fetch / root / "runs" / "FROZEN1").glob(f"*/{folders[0]}.json"))
        j = json.loads(f.read_text())
        j["items"][0]["name"] = "something else"                                         # one food is no longer found by its name: a leftover pairing by volume is needed
        j["items"].append({"id": 99, "name": "fragment", "volume_ml": -3.0, "volume_pipeline_ml": -3.0, "mass_g": 1.0, "kcal": 1.0, "kind": "single"})
        f.write_text(json.dumps(j))
    with pytest.MonkeyPatch.context() as mp:                                           # without the guard (the state before A6) the join raises on this very scan
        mp.setattr(GD, "match_items", SEALED)
        with pytest.raises(ValueError, match="math domain error"):
            T.readout_rows(session, fetch)
    rows = T.readout_rows(session, fetch)                                                # does not raise
    assert len(rows) == len(before)
    by = lambda rs, order: [r for r in rs if r["scan_folder"] == folders[0] and r["order"] == order]      # noqa: E731
    for order in T.ORDERS:
        assert {r["status"] for r in by(rows, order)} <= {"ok", "item not found"} and any(r["status"] == "ok" for r in by(rows, order))
    others = [r for r in rows if r["scan_folder"] != folders[0]]
    assert others == [r for r in before if r["scan_folder"] != folders[0]]               # every other scan is exactly as before


# ------------------------------------------------------------------------------------------------------------ the development comparison

def test_the_development_comparison_scores_a_scene_with_a_negative_leftover_and_records_the_flagged_item():
    truth = [{"item_id": "1", "food_name": "apple", "vol_truth_ml": 100.0}, {"item_id": "2", "food_name": "bread", "vol_truth_ml": 140.0}]
    pred = [item(1, "q", 98.0), item(2, "r", 150.0), item(3, "frag", -2.0)]
    named, hybrid, competing = DEV.match_detail(truth, pred)
    assert hybrid["1"] is pred[0] and hybrid["2"] is pred[1] and all(v is None for v in named.values())
    assert competing is True
    with pytest.raises(ValueError):
        SEALED(truth, pred, "hybrid")


def test_the_guard_check_does_not_pass_vacuously_and_prints_an_item_without_a_volume(tmp_path):
    def folder(name, cells, raised, flagged=(), companions=True):
        d = tmp_path / name
        d.mkdir()
        cols = ["order", "scene", "gid", "R_item", "R_err", "route_R_vs_G", "Z_item"]
        with (d / "val_cells.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(cells)
        pops = {p: {"R_matcher_errors": {}, "R": {"assigned": 3}} for p in ("A_all_one_to_one", "B_distinct", "C_all_scenes_Z_only")}
        pops["C_all_scenes_Z_only"]["R_matcher_errors"] = raised
        (d / "val_compare.json").write_text(json.dumps({"orders": {"automatic": pops}}))
        if companions:
            (d / "val_scene_status.csv").write_text("scene\ns1\n")
            (d / "val_gt_clicks.csv").write_text("scan_folder\ns1\n")
        with (d / "val_flagged.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=DEV.FLAGGED_COLUMNS)
            w.writeheader()
            w.writerows(flagged)
        return d
    row = lambda scene, gid, r, e="1.5": {"order": "automatic", "scene": scene, "gid": gid, "R_item": r, "R_err": e, "route_R_vs_G": "", "Z_item": "1"}      # noqa: E731
    flagged = [{"order": "automatic", "scene": "s2", "population_A": 0, "population_B": 0, "n_items_run": 5, "item": 9, "name": "frag", "volume_ml": "", "R_status": "scored", "R_role": "extra", "G_role": "extra", "Z_role": "extra"}]
    old = folder("old", [row("s1", "1", "4"), row("s2", "1", ""), row("s2", "2", "")], {"s2": "math domain error"})
    new = folder("new", [row("s1", "1", "4"), row("s2", "1", "5", "-3.25"), row("s2", "2", "6", "7.5")], {}, flagged)
    c = DEV.guard_check(old, new)
    assert c["pass"] and "9 (frag, none, extra)" in c["raised_scenes_now"]["automatic / s2"]["flagged_items"]
    assert "| none |" in DEV.guard_check_markdown(c)                                                       # an item without a volume is printed, not a crash
    nothing_raised = folder("old2", [row("s1", "1", "4"), row("s2", "1", "5")], {})
    assert not DEV.guard_check(nothing_raised, nothing_raised)["pass"]                                        # nothing raised before: there is nothing to show
    no_companion = folder("new2", [row("s1", "1", "4"), row("s2", "1", "5", "-3.25"), row("s2", "2", "6", "7.5")], {}, flagged, companions=False)
    assert not DEV.guard_check(old, no_companion)["pass"]
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "val_cells.csv").write_text("order,scene,gid,R_item\n")
    (empty / "val_compare.json").write_text(json.dumps({"orders": {}}))
    assert not DEV.guard_check(empty, empty)["pass"]


def test_the_guard_check_compares_two_development_folders(tmp_path):
    def folder(name, cells, raised, flagged=()):
        d = tmp_path / name
        d.mkdir()
        cols = ["order", "scene", "gid", "R_item", "R_err", "route_R_vs_G", "Z_item"]
        with (d / "val_cells.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(cells)
        pops = {p: {"R_matcher_errors": {}, "R": {"assigned": 3}} for p in ("A_all_one_to_one", "B_distinct", "C_all_scenes_Z_only")}
        pops["C_all_scenes_Z_only"]["R_matcher_errors"] = raised
        (d / "val_compare.json").write_text(json.dumps({"orders": {"automatic": pops}}))
        (d / "val_scene_status.csv").write_text("scene\ns1\n")
        (d / "val_gt_clicks.csv").write_text("scan_folder\ns1\n")
        with (d / "val_flagged.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=DEV.FLAGGED_COLUMNS)
            w.writeheader()
            w.writerows(flagged)
        return d
    row = lambda scene, gid, r, e="1.5", z="1": {"order": "automatic", "scene": scene, "gid": gid, "R_item": r, "R_err": e, "route_R_vs_G": "", "Z_item": z}      # noqa: E731
    old = folder("old", [row("s1", "1", "4"), row("s2", "1", ""), row("s2", "2", "", "")], {"s2": "math domain error"})
    new = folder("new", [row("s1", "1", "4"), row("s2", "1", "5", "-3.25"), row("s2", "2", "6", "7.5")], {},
                 [{"order": "automatic", "scene": "s2", "population_A": 0, "population_B": 0, "n_items_run": 5, "item": 9, "name": "frag", "volume_ml": -0.5, "R_status": "scored", "R_role": "extra", "G_role": "extra", "Z_role": "extra"}])
    c = DEV.guard_check(old, new)
    assert c["pass"] and c["previously_scored_cells"] == 1 and c["previously_scored_cells_identical"] == 1 and c["scenes_with_a_changed_cell"] == ["automatic / s2"]
    assert c["raised_scenes_now"]["automatic / s2"]["foods_with_a_registered_item_now"] == 2 and "9 (frag, -0.5000 mL, extra)" in c["raised_scenes_now"]["automatic / s2"]["flagged_items"]
    assert "PASS" in DEV.guard_check_markdown(c)
    changed = folder("changed", [row("s1", "1", "7"), row("s2", "1", "5", "-3.25"), row("s2", "2", "6", "7.5")], {})                  # a previously scoring scene whose number changed: FAIL
    bad = DEV.guard_check(old, changed)
    assert not bad["pass"] and not bad["changed_scenes_are_exactly_the_raised_ones"] and "FAIL" in DEV.guard_check_markdown(bad)
