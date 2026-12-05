"""eval.namer2_price (docs/NAMER2.md 0.2, 0.5, 0.7): the carve / plane rule for the mass volume of a re-priced row, the cache-only kcal fallback (a name with neither table row nor cached answer is listed as
missing, never priced by the generic median, and no LLM call can happen), plate_values (keep / drop / only) with planted numbers through the scorer's own function, the cache merge, the HOLD flag of
load_set, and the identity checks (a)-(c) on the real val and dev tables (CPU, a few seconds)."""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import sys

import pytest

from eval import kcal_e2e_plated as KP
from eval import namer2_data as D
from eval import namer2_price as P


# ------------------------------------------------------------------------------------------------------------------------------ fixtures
@pytest.fixture(autouse=True)
def _isolated_pricing_state(monkeypatch):
    """setup_pricing writes os.environ and process-wide pipeline state: monkeypatch records the variables so they come back, and the module / fallback state is cleared after each test."""
    for k in ("KCAL_FALLBACK_CACHE", "NAMING_MODEL", "OPENAI_BASE_URL"):
        monkeypatch.setenv(k, "placeholder")
    yield
    from foodscan import kcal_fallback as KF
    P._STATE.clear()
    KF.reset()


def write_cache(path, entries: dict[str, str] | None = None):
    """A kcal fallback cache in the pipeline's own format: {name or 'name|repair': raw answer}."""
    from foodscan import kcal_fallback as KF
    ent = {}
    for key, raw in (entries or {}).items():
        name, _, variant = key.partition("|")
        ent[KF.cache_key(KF.DEFAULT_MODEL, name, variant)] = {"raw": raw}               # the model name setup_pricing puts into NAMING_MODEL
    path.write_text(json.dumps({"prompt_version": KF.PROMPT_VERSION, "entries": ent}))
    return path


@pytest.fixture()
def empty_cache(tmp_path):
    p = write_cache(tmp_path / "cache.json")
    P.setup_pricing(p)
    return p


def mk_row(role="scored", pred_item=1, vol=100.0, mass_vol=100.0, env=120.0, kind="pile", name="rice", fp=30.0, hh=20.0, **extra):
    """A collector row (strings, as read from kcal_inputs.csv) with the columns price_row reads."""
    r = {"role": role, "scene": "s1", "gid": "1", "pred_item": "" if pred_item is None else str(pred_item), "pred_name": name, "pred_kind": kind, "pred_volume_ml": str(vol), "mass_volume_ml": str(mass_vol),
         "volume_envelope_ml": str(env), "footprint_cm2": str(fp), "height_mm": str(hh), "true_name": "kiwi"}
    r.update({k: str(v) for k, v in extra.items()})
    return r


def expected_kcal(name: str, mass_volume: float, fp: float = 30.0, hh: float = 20.0) -> float:
    """What the pipeline's own functions give for a name and the volume its mass rule takes (the independent route: estimate_mass and the nutrition table, no foodscan.main._price)."""
    from foodscan import matching
    from foodscan.density_table import estimate_mass
    from foodscan.nutrition import local_per100g
    matching.set_level("L1b")
    m = estimate_mass(name, None, mass_volume, fp, hh)
    return local_per100g(name)["kcal"] * (m["mass_g"] / 100.0)


# ------------------------------------------------------------------------------------------------------------------------------ the carve / plane rule
def test_carve_row_gets_the_carved_mass_volume_of_the_new_kind(empty_cache):
    from foodscan.density_table import ENVELOPE_RATIO
    assert ENVELOPE_RATIO["single"] == pytest.approx(1.28)
    # carve path, FROZEN-1 named it 'kiwi' (kind single: mass volume = carved x 1.28 = 128); renamed 'rice' (pile): the carved volume itself
    kiwi_row = mk_row(vol=100.0, mass_vol=128.0, env=140.0, kind="single", name="kiwi")
    assert P.is_carve(kiwi_row)
    res = P.price_item(kiwi_row, "rice")
    assert res["carve"] and res["kind"] == "pile" and res["kind_changed"] and res["mass_volume_ml"] == pytest.approx(100.0)
    assert res["kcal"] == pytest.approx(expected_kcal("rice", 100.0), rel=1e-12)
    # the other way: a pile row (mass volume = carved volume) renamed 'kiwi' (single) gets carved x 1.28
    rice_row = mk_row(vol=100.0, mass_vol=100.0, env=140.0, kind="pile", name="rice")
    assert P.is_carve(rice_row)
    res = P.price_item(rice_row, "kiwi")
    assert res["kind"] == "single" and res["mass_volume_ml"] == pytest.approx(128.0)
    assert res["kcal"] == pytest.approx(expected_kcal("kiwi", 128.0), rel=1e-12)
    # an unchanged kind keeps the stored mass volume
    res = P.price_item(kiwi_row, "kiwi")
    assert not res["kind_changed"] and res["mass_volume_ml"] == pytest.approx(128.0)
    assert res["kcal"] == pytest.approx(expected_kcal("kiwi", 128.0), rel=1e-12)


def test_plane_row_keeps_its_envelope_whatever_the_new_kind(empty_cache):
    # plane-closed: the pipeline volume (underside corrected, 100) differs from the stored mass volume (= the envelope, 140)
    row = mk_row(vol=100.0, mass_vol=140.0, env=140.0, kind="single", name="kiwi")
    assert not P.is_carve(row)
    for new in ("kiwi", "rice", "orange"):
        res = P.price_item(row, new)
        assert not res["carve"] and res["mass_volume_ml"] == 140.0
        assert res["kcal"] == pytest.approx(expected_kcal(new, 140.0), rel=1e-12)


def test_carve_rule_tolerance_is_one_in_a_million(empty_cache):
    assert P.is_carve(mk_row(vol=100.0, mass_vol=128.0 * (1 + 5e-7), kind="single"))
    assert not P.is_carve(mk_row(vol=100.0, mass_vol=128.0 * (1 + 1e-5), kind="single"))
    assert not P.is_carve(mk_row(vol=100.0, mass_vol=100.0, kind="single"))       # a 'single' item whose mass volume is NOT 1.28 x the pipeline volume is not on the carve path
    assert not P.is_carve({"pred_kind": "pile"})                                  # no volumes: undecided -> not carve


def test_carved_mass_volume_import_leaves_no_stand_in_behind():
    P._carved_fn()
    if importlib.util.find_spec("open3d") is None:                                # the stand-in registered for the import is gone again
        assert "open3d" not in sys.modules and "foodscan.volume" not in sys.modules


def test_row_without_a_predicted_item_cannot_be_repriced(empty_cache):
    with pytest.raises(ValueError):
        P.price_row(mk_row(pred_item=None), "kiwi")


def test_true_name_kcal_is_the_row_priced_under_its_true_name(empty_cache):
    row = mk_row(vol=100.0, mass_vol=100.0, kind="pile", name="rice")
    row["true_name"] = "kiwi"
    assert P.true_name_kcal(row) == P.price_row(row, "kiwi") == pytest.approx(expected_kcal("kiwi", 128.0), rel=1e-12)


def test_extreme_rows_are_priced_like_the_pipeline(empty_cache):
    # envelope volume <= 0: a detection failure, the pipeline gives no mass and no kcal (never a 0 g answer, never 'missing')
    row = mk_row(vol=-1.0, mass_vol=-1.0, env=-1.0)
    miss = set()
    assert P.price_row(row, "kiwi", miss) is None and not miss


# ------------------------------------------------------------------------------------------------------------------------------ the cache-only kcal fallback
def test_name_without_table_row_and_cached_answer_is_missing_not_generic(empty_cache):
    from foodscan.nutrition import generic_per100g
    row = mk_row()
    miss = set()
    res = P.price_item(row, "zzyzx blorf", miss)
    assert res["kcal"] is None and res["needs_fallback"] and res["provenance"] == "needs_fallback" and miss == {"zzyzx blorf"}
    assert P.price_row(row, "zzyzx blorf") is None and P.needs_fallback("zzyzx blorf")
    # a table name is never missing, the unnamed item and category words go to the generic median without an LLM (as in the pipeline)
    assert not P.needs_fallback("kiwi") and not P.needs_fallback("food")
    g = P.price_item(row, "food", miss)
    assert g["provenance"] == "generic" and not g["needs_fallback"] and miss == {"zzyzx blorf"}
    assert g["kcal"] == pytest.approx(generic_per100g()["kcal"] * g["mass_g"] / 100.0, rel=1e-12)


def test_cached_breakdown_prices_the_name_like_the_pipeline(tmp_path):
    from foodscan.nutrition import local_per100g
    cache = write_cache(tmp_path / "c.json", {"zzyzx blorf": json.dumps({"ingredients": [{"name": "kiwi", "fraction": 1.0}]})})
    P.setup_pricing(cache)
    row = mk_row(vol=100.0, mass_vol=100.0, kind="pile")
    miss = set()
    res = P.price_item(row, "Zzyzx  Blorf", miss)              # the cache key is the normalised name
    assert not res["needs_fallback"] and not miss and res["provenance"] == "llm_ingredients"
    assert res["kcal"] == pytest.approx(local_per100g("kiwi")["kcal"] * res["mass_g"] / 100.0, rel=1e-12)
    assert not P.needs_fallback("zzyzx blorf")


def test_unmatched_first_answer_without_a_cached_repair_round_is_missing(tmp_path):
    # the first answer names an ingredient the table cannot match: the pipeline asks the LLM a second time (variant 'repair'); not in the cache -> the name must go to the cluster job, not to the generic median
    cache = write_cache(tmp_path / "c.json", {"zzyzx blorf": json.dumps({"ingredients": [{"name": "unobtainium zzyzx", "fraction": 1.0}]})})
    P.setup_pricing(cache)
    miss = set()
    res = P.price_item(mk_row(), "zzyzx blorf", miss)
    assert res["needs_fallback"] and res["kcal"] is None and miss == {"zzyzx blorf"} and res["misses"] == [("zzyzx blorf", "repair")]
    # with the repair answer cached the pipeline's chain completes
    both = {"zzyzx blorf": json.dumps({"ingredients": [{"name": "unobtainium zzyzx", "fraction": 1.0}]}), "zzyzx blorf|repair": json.dumps({"ingredients": [{"name": "kiwi", "fraction": 1.0}]})}
    cache = write_cache(tmp_path / "c2.json", both)
    P.setup_pricing(cache)
    res = P.price_item(mk_row(), "zzyzx blorf", miss)
    assert not res["needs_fallback"] and res["kcal"] is not None


def test_no_llm_call_can_happen_even_with_an_endpoint_configured(empty_cache, monkeypatch):
    from foodscan import kcal_fallback as KF
    calls = []
    monkeypatch.setattr(KF, "default_chat", lambda *a, **k: calls.append(a) or '{"ingredients": [{"name": "kiwi", "fraction": 1.0}]}')
    # (1) the pricing call removes an OPENAI_BASE_URL set meanwhile
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")
    assert P.price_row(mk_row(), "zzyzx blorf") is None
    assert "OPENAI_BASE_URL" not in os.environ and not calls
    # (2) and even when it stays set (the guard is structural: every ask() is handed a chat function that refuses)
    monkeypatch.setattr(P, "_ensure", lambda: None)
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:9/v1")
    assert KF.endpoint_configured()
    miss = set()
    assert P.price_row(mk_row(), "zzyzx blorf", miss) is None and miss == {"zzyzx blorf"} and not calls
    assert KF.ask.__name__ == "ask"                                              # the spy is gone again


def test_setup_pricing_needs_an_existing_cache(tmp_path):
    with pytest.raises(FileNotFoundError):
        P.setup_pricing(tmp_path / "absent.json")


# ------------------------------------------------------------------------------------------------------------------------------ cache merge
def test_merge_caches_reports_conflicts(tmp_path):
    a = write_cache(tmp_path / "a.json", {"foie gras": "A1", "truffle": "T"})
    b = write_cache(tmp_path / "b.json", {"truffle": "T", "gyoza": "G"})
    c = write_cache(tmp_path / "c.json", {"gyoza": "G-OTHER"})
    rep = P.merge_caches([a, b], tmp_path / "ab.json")
    assert rep["n_entries"] == 3 and rep["conflicts"] == [] and rep["keys_in_several_inputs"] == 1
    out = json.loads((tmp_path / "ab.json").read_text())
    assert out["prompt_version"] == "v2" and len(out["entries"]) == 3 and all(set(v) == {"raw"} for v in out["entries"].values())
    rep = P.merge_caches([a, b, c], tmp_path / "abc.json")
    assert len(rep["conflicts"]) == 1 and rep["conflicts"][0]["key"].endswith("|gyoza") and rep["conflicts"][0]["kept_from"] == str(b)
    assert P.main(["merge-caches", "--inputs", str(a), str(b), str(c), "--out", str(tmp_path / "m.json")]) == 1
    assert P.main(["merge-caches", "--inputs", str(a), str(b), "--out", str(tmp_path / "m2.json")]) == 0
    d = tmp_path / "d.json"
    d.write_text(json.dumps({"prompt_version": "v3", "entries": {}}))
    with pytest.raises(ValueError):
        P.merge_caches([a, d])


# ------------------------------------------------------------------------------------------------------------------------------ plate values with planted numbers
def crow(scene, gid, role="scored", found=1, true_k=None, pred_k=None, hold=0, true_m=None, pred_m=None, v=100.0):
    r = {"scene": scene, "gid": str(gid), "role": role, "found": str(found), "hold": hold, "true_name": f"food{gid}", "true_volume_ml": str(v), "true_mass_g": str(true_m or (true_k or 1.0) / 2),
         "true_kcal": "" if true_k is None else str(true_k), "pred_volume_ml": str(v), "pred_mass_g": "" if pred_k is None else str(pred_m or pred_k / 2), "pred_kcal": "" if pred_k is None else str(pred_k)}
    return r


def planted_tables() -> P.SetTables:
    """Plate A: g1 (true 100, pred 80), g2 HOLD (true 200, pred 260, one fragment of 10), one extra of 30.  Plate B: g1 (true 50, pred 55).  Plate C: not in the kcal population.  Plate D: only a HOLD row (true 40, pred 30).
    Plate E: g1 found (true 100, pred 100), g2 missed (true 100)."""
    rows = [crow("A", 1, true_k=100, pred_k=80), crow("A", 2, true_k=200, pred_k=260, hold=1), crow("B", 1, true_k=50, pred_k=55), crow("C", 1, true_k=10, pred_k=10),
            crow("D", 1, true_k=40, pred_k=30, hold=1), crow("E", 1, true_k=100, pred_k=100), crow("E", 2, found=0, true_k=100)]
    scored = {(r["scene"], int(r["gid"])): r for r in rows}
    frags = {("A", 2): [crow("A", 2, role="fragment", pred_k=10, hold=1)]}
    extras = {"A": [crow("A", "", role="extra", pred_k=30)], "D": [crow("D", "", role="extra", pred_k=500)]}
    scenes = {sc: {"scene": sc, "kcal_pop": "0" if sc == "C" else "1", "kcal_ok": "1"} for sc in "ABCDE"}
    gids = {}
    for sc, g in scored:
        gids.setdefault(sc, []).append(g)
    return P.SetTables("sealed", scored, frags, extras, scenes, {}, {}, {}, {}, {}, gids)


def ape(pred, true):
    return 100.0 * abs(pred / true - 1.0)


def test_plate_values_keep_drop_only_with_planted_numbers(monkeypatch):
    t = planted_tables()
    calls = []
    orig = KP.arm_values
    monkeypatch.setattr(KP, "arm_values", lambda recs, swaps="": calls.append(sorted(recs)) or orig(recs, swaps))
    keep = P.plate_values(t, None, "keep")
    assert calls == [["A", "B", "D", "E"]]                                       # through the scorer's own function, kcal-population plates only
    assert keep == pytest.approx({"A": ape(80 + 260 + 10 + 30, 300), "B": ape(55, 50), "D": ape(30 + 500, 40), "E": ape(100, 200)})
    drop = P.plate_values(t, None, "drop")                                       # HOLD rows and their fragments leave both totals, extras stay; plate D has no FIT row
    assert drop == pytest.approx({"A": ape(80 + 30, 100), "B": ape(55, 50), "E": ape(100, 200)})
    only = P.plate_values(t, None, "only")                                       # HOLD rows and their fragments only, no extras
    assert only == pytest.approx({"A": ape(260 + 10, 200), "D": ape(30, 40)})
    signed = P.plate_values(t, None, "keep", signed=True)
    assert signed["A"] == pytest.approx(100 * (380 / 300 - 1)) and signed["E"] == pytest.approx(-50.0)
    with pytest.raises(ValueError):
        P.plate_values(t, None, "some")


def test_plate_values_with_renamed_rows(monkeypatch):
    t = planted_tables()
    new = {("A", 1): 100.0, ("A", 2): 150.0}
    keep = P.plate_values(t, new, "keep")
    assert keep["A"] == pytest.approx(ape(100 + 150 + 10 + 30, 300))             # the fragment and the extra keep their kcal
    assert P.plate_values(t, new, "drop")["A"] == pytest.approx(ape(100 + 30, 100))
    assert P.plate_values(t, new, "only")["A"] == pytest.approx(ape(150 + 10, 200))
    assert P.plate_values(t, {("B", 1): None}, "keep")["B"] == pytest.approx(100.0)   # an item without kcal counts 0, as in the scorer
    assert P.plate_values(t, {("E", 1): 300.0}, "keep")["E"] == pytest.approx(ape(300, 200))
    assert P.plate_values(t, None, "keep")["A"] == pytest.approx(P.plate_values(t, {}, "keep")["A"])
    with pytest.raises(ValueError):
        P.plate_values(t, {("E", 2): 5.0})                                       # a missed GT item has no predicted item to rename
    with pytest.raises(ValueError):
        P.plate_values(t, {("Z", 1): 5.0})


def test_plate_values_equal_the_scorer_on_hand_built_records():
    t = planted_tables()
    rec = {"scene": "B", "container": "plate", "pilot": False, "failed": False, "kcal_ok": True,
           "rows": [{"gid": 1, "true": {"v": 100.0, "m": 25.0, "k": 50.0, "name": "food1"}, "pred": {"v": 100.0, "m": 27.5, "k": 55.0}, "frags": []}], "extras": []}
    av = KP.arm_values({"B": rec}, "")
    assert P.plate_values(t, None, "keep")["B"] == float(av["tot_ape"][0])


# ------------------------------------------------------------------------------------------------------------------------------ load_set and the HOLD flag
def write_tables(root, rows: list[dict], scenes: list[dict], items: list[dict], pscenes: list[dict], summary: dict):
    root.mkdir(parents=True, exist_ok=True)
    for name, data in (("kcal_inputs.csv", rows), ("kcal_scenes.csv", scenes), ("rows_items.csv", items), ("rows_scenes.csv", pscenes)):
        cols = sorted({k for r in data for k in r})
        with open(root / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(data)
    (root / "summary.json").write_text(json.dumps(summary))


def test_load_set_flags_hold_rows_on_the_sealed_set_only(tmp_path):
    base = {"arm": "FROZEN1", "scene": "s1", "found": "1", "pred_item": "1", "volume_envelope_ml": "10"}
    rows = [{**base, "role": "scored", "gid": "1", "family": "Sushi"}, {**base, "role": "fragment", "gid": "1", "family": "Sushi", "pred_item": "2"},
            {**base, "role": "scored", "gid": "2", "family": "Taco"}, {**base, "role": "extra", "gid": "", "family": "", "pred_item": "3"},
            {**base, "arm": "ORN_T2", "role": "scored", "gid": "1", "family": "Sushi"}, {**base, "arm": "FROZEN1_M", "role": "scored", "gid": "9", "family": "Sushi"}]
    scenes = [{"arm": "FROZEN1", "scene": "s1", "kcal_pop": "1", "kcal_ok": "1"}]
    items = [{"arm": "FROZEN1", "scene": "s1", "gid": "1", "exact": "0", "price": "0"}, {"arm": "FROZEN1", "scene": "s1", "gid": "2", "exact": "0", "price": "0"}]
    write_tables(tmp_path / "c", rows, scenes, items, [{"arm": "FROZEN1", "scene": "s1", "kcal_pop": "1", "tot_k_ape": "5.0"}], {"B": 10, "absolute": {}})
    # the real hold list holds 'Sushi'; sealed only
    t = P.load_set("sealed", collect_dir=tmp_path / "c", published_dir=tmp_path / "c")
    assert t.scored[("s1", 1)]["hold"] == 1 and t.scored[("s1", 2)]["hold"] == 0
    assert [f["hold"] for f in t.fragments[("s1", 1)]] == [1] and [e["hold"] for e in t.extras["s1"]] == [0]
    assert set(t.scored) == {("s1", 1), ("s1", 2)} and set(t.orn) == {("s1", 1)} and t.gids == {"s1": [1, 2]}
    assert set(P.published_plate_values(t)) == {"s1"}
    v = P.load_set("val", collect_dir=tmp_path / "c", published_dir=tmp_path / "c")
    assert all(r["hold"] == 0 for r in v.scored.values())
    assert P.load_set("sealed", collect_dir=tmp_path / "c", published_dir=tmp_path / "c", hold={"Taco"}).scored[("s1", 2)]["hold"] == 1
    with pytest.raises(FileNotFoundError):
        P.load_set("sealed", collect_dir=tmp_path / "nowhere", published_dir=tmp_path / "c")
    with pytest.raises(ValueError):
        P.load_set("train")


def test_identity_cli_fails_when_the_tables_of_a_set_are_missing(tmp_path, monkeypatch):
    monkeypatch.setitem(D.KCAL_TABLES, "sealed", tmp_path / "nowhere" / "kcal_inputs.csv")
    cache = write_cache(tmp_path / "c.json")
    assert P.main(["identity", "--sets", "sealed", "--out", str(tmp_path / "out"), "--cache", str(cache)]) == 1
    j = json.loads((tmp_path / "out" / "identity_sealed.json").read_text())
    assert j["status"] == "FAIL" and "tables not found" in j["error"]
    assert "FAIL" in (tmp_path / "out" / "identity_sealed.md").read_text()


# ------------------------------------------------------------------------------------------------------------------------------ check (c) under amendment A1
def a1_tables(tmp_path, fb_factor: float, table_factor: float = 1.0):
    """A set with one scored row priced from the cached fallback (stored kcal = what the re-price gives x fb_factor) and one priced from a table row (x table_factor)."""
    cache = write_cache(tmp_path / "c.json", {"zzyzx blorf": json.dumps({"ingredients": [{"name": "kiwi", "fraction": 1.0}]})})
    P.setup_pricing(cache)
    fb = mk_row(name="zzyzx blorf", found=1, gid=1, nutrition_provenance="llm_ingredients")
    tb = mk_row(name="kiwi", kind="single", mass_vol=128.0, found=1, gid=2, nutrition_provenance="table")
    fb["pred_kcal"] = repr(P.price_row(fb, "zzyzx blorf") * fb_factor)
    tb["pred_kcal"] = repr(P.price_row(tb, "kiwi") * table_factor)
    return P.SetTables("val", {("s1", 1): fb, ("s1", 2): tb}, {}, {}, {}, {}, {}, {}, {}, {}, {"s1": [1, 2]})


def test_check_c_fallback_rows_pass_at_relative_1e_12_and_table_rows_at_1e_9(tmp_path):
    c = P.check_c(a1_tables(tmp_path, 1.0), set())                                  # bit-equal: passes under both rules
    assert c["status"] == "PASS" and c["status_strict_equality"] == "PASS" and c["fallback_rows_exactly_equal"] == 1 and c["a1_tolerated"] == []
    c = P.check_c(a1_tables(tmp_path, 1.0 + 4e-13), set())                          # one unit in the last place or a few: A1 passes it, equality would not
    assert c["status"] == "PASS" and c["failing_rows"] == 0 and c["fallback_rows_a1_tolerated"] == 1 and c["fallback_rows_exactly_equal"] == 0
    assert c["status_strict_equality"] == "FAIL" and c["a1_tolerated"][0]["pred_name"] == "zzyzx blorf" and 0 < c["a1_tolerated"][0]["rel_diff"] < 1e-12
    c = P.check_c(a1_tables(tmp_path, 1.0 + 4e-12), set())                          # above 1e-12: a real difference, FAIL
    assert c["status"] == "FAIL" and c["failing_rows"] == 1 and c["failing"][0]["pred_name"] == "zzyzx blorf" and c["failing"][0]["ulp_only"] is False
    c = P.check_c(a1_tables(tmp_path, 1.0, 1.0 + 4e-10), set())                     # table rows keep the 1e-9 rule ...
    assert c["status"] == "PASS"
    c = P.check_c(a1_tables(tmp_path, 1.0, 1.0 + 4e-9), set())                      # ... and fail above it
    assert c["status"] == "FAIL" and c["failing"][0]["pred_name"] == "kiwi"


def test_identity_markdown_states_the_a1_rule_and_lists_tolerated_rows(tmp_path):
    t = a1_tables(tmp_path, 1.0 + 4e-13)
    res = {"set": "val", "status": "PASS", "a": P.check_a(t), "c": P.check_c(t, set()), "d": P.oracle_report(t, set()), "carve_plane": P.carve_plane_report(t), "missing_names": [], "tables": {},
           "b": {"status": "PASS", "plates": 0, "plates_published": 0, "plates_over_tolerance": 0, "max_abs_plate_diff": None, "max_abs_diff_to_summary": 0.0, "plates_without_hold_row": 0,
                 "fit_value_differs_from_published_on_those": 0, "B": 10, "plates_with_fit_rows": 0, "plates_with_hold_rows": 0, "median_ci_mine": [0, 0, 0], "median_ci_published_rows": [0, 0, 0],
                 "median_ci_summary_json": [0, 0, 0], "worst_plates": [], "plates_only_in_collector": [], "plates_only_in_published": []},
           "settings": {"matching": "L1b", "kcal_fallback": "cache only", "naming_model": "m", "cache": "c", "cache_entries": 1, "cache_sha256_16": "0", "shipped_seed_cache_present": False,
                        "openai_base_url_set": False}}
    md = P.to_md(res)
    assert "amendment A1" in md and "pass under amendment A1" in md and "zzyzx blorf" in md and "Status under the rule as first written (equality): **FAIL**" in md


# ------------------------------------------------------------------------------------------------------------------------------ the identity checks on the real tables
@pytest.fixture(scope="module")
def merged_cache(tmp_path_factory):
    have = [p for p in P.SET_CACHES.values() if p.exists()]
    if len(have) < 2 or not all(P.SET_CACHES[s].exists() for s in ("val", "dev")):
        pytest.skip("the per-run kcal fallback caches (val, dev) are not in /home/nate/data/foodseg_main/namer2/caches (hand-off: read-only cat over ssh)")
    out = tmp_path_factory.mktemp("kcache") / "kcal_cache_all.json"
    rep = P.merge_caches(have, out)
    assert rep["conflicts"] == []                                                # a name has the same answer in every cache
    return out


def real_tables_or_skip(name: str):
    t = D.KCAL_TABLES[name]
    if not t.exists():
        pytest.skip(f"the collector tables of set {name} are not there yet ({t})")


SETS = ["val", "dev", pytest.param("sealed", id="sealed")]


@pytest.mark.parametrize("name", SETS)
def test_identity_checks_a_b_c_on_the_real_tables(name, merged_cache, tmp_path):
    real_tables_or_skip(name)
    res = P.identity(name, cache=merged_cache)
    a, b, c = res["a"], res["b"], res["c"]
    assert a["status"] == "PASS", a["failing"][:5]                               # (a) exact / price of the re-matched names = the published columns
    assert b["status"] == "PASS", {k: b[k] for k in ("plates_over_tolerance", "worst_plates", "max_abs_diff_to_summary", "median_ci_mine", "median_ci_summary_json")}
    assert b["plates"] > 0 and b["max_abs_plate_diff"] <= 1e-9                    # (b) every kcal-population plate to 1e-9, median and interval = summary.json
    assert b["fit_value_differs_from_published_on_those"] == 0
    # (c) the own name reproduces pred_kcal: rows priced from a table row to 1e-9 relative (all of them), rows priced from the cached fallback to 1e-12 relative (amendment A1 of docs/NAMER2.md: the
    # mass-weighted mean of kcal_fallback uses the builtin sum(), which is compensated from Python 3.12 on (the cluster), so an older interpreter can differ in the last digit of a fallback row).  No row
    # fails on any Python version; the fallback rows that are not bit-equal are listed as tolerated and the strict-equality status says what the rule as first written would give.
    assert c["failing_rows"] == 0 and c["status"] == "PASS", c["failing"][:5]
    assert c["fallback_rows_exactly_equal"] + c["fallback_rows_a1_tolerated"] == c["rows_priced_from_fallback"]
    assert c["status_strict_equality"] == ("PASS" if c["fallback_rows_a1_tolerated"] == 0 else "FAIL")
    assert all(x["rel_diff"] < 1e-12 for x in c["a1_tolerated"])
    if sys.version_info >= (3, 12):
        assert c["fallback_rows_a1_tolerated"] == 0
    assert c["status_if_ulp_only_tolerated"] == "PASS" and sum(c["rows_checked"].values()) > 0
    assert res["missing_names"] == []                                            # no own name or true name needs the cluster's fallback job
    # (d) report: the O2 re-price against ORN_T2.  Every disagreement must be a name swap inside ORN_T2 (its own name is not the true name; priced under that name the row reproduces ORN_T2's kcal),
    # never a pricing difference
    d = res["d"]
    assert d["comparable"] > 0 and d["disagree_with_orn_name_equal_to_the_true_name"] == 0
    assert d["disagree_but_agree_when_priced_under_the_orn_name"] == d["disagree"]
    # the carve / plane rule: every plane row has its envelope as the mass volume; against the published carve flag where the file has one
    cp = res["carve_plane"]
    assert cp["plane_mass_volume_equals_envelope"] == cp["plane"]
    if cp["flag_available"]:
        assert cp["agree_with_scene_flag"] == cp["flag_available"]
    jp, mp = P.write_identity(res, tmp_path)
    assert json.loads(jp.read_text())["set"] == name and "## (c)" in mp.read_text()
    assert ("amendment A1" in mp.read_text()) and (bool(c["a1_tolerated"]) == ("pass under amendment A1" in mp.read_text()))


def test_real_rows_repriced_under_their_own_and_a_foreign_name(merged_cache):
    real_tables_or_skip("val")
    t = P.load_set("val")
    P.setup_pricing(merged_cache)
    key = next(k for k, r in t.scored.items() if r["found"] == "1" and r["pred_kind"] == "single" and P.is_carve(r))
    r = t.scored[key]
    own = P.price_row(r, r["pred_name"])
    assert own == pytest.approx(float(r["pred_kcal"]), rel=1e-9)
    other = P.price_item(r, "white rice")                                        # single -> pile on a carve row: the 1.28 factor goes away
    assert other["kind"] != "single" and other["mass_volume_ml"] == pytest.approx(float(r["pred_volume_ml"]))
    assert other["kcal"] != pytest.approx(own)
