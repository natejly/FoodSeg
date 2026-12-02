"""Food-matching levels (foodscan/matching.py, results/food_matching/PREREG.md): L0 is the old behaviour, L1 fixes the audited bugs."""
import pytest

from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import nutrition as N
from _data_gate import needs_fndds  # noqa: E402


@pytest.fixture(autouse=True)
def _level():
    yield
    M.set_level("L0")


def desc(name):
    f = N.fndds_per100g(name)
    return f["matched"] if f else None


@needs_fndds
def test_l0_keeps_the_known_bugs():
    M.set_level("L0")
    assert desc("french fries") == "French toast, NFS"        # alias output not re-singularised
    assert dt.default_table().match("vegetables")[0].food == "garlic"
    assert dt.default_table().match("onion rings")[0].food == "burrito"


@needs_fndds
def test_l1_fixes():
    M.set_level("L1")
    assert desc("french fries") == "Potato, french fries, NFS"
    assert desc("potato chips") == "Potato chips, NFS"
    assert desc("tortilla chips").startswith("Tortilla chips")
    assert desc("lobster tail") == "Lobster" and desc("crab legs") == "Crab" and desc("pineapple ring") == "Pineapple, raw"
    t = dt.default_table()
    assert t.match("vegetables")[0] is None and t.match("vegetable")[0] is None      # generic mixtures no longer map to garlic
    assert t.match("onion rings")[0] is None or t.match("onion rings")[0].food != "burrito"
    assert t.match("cheeseburger")[0].food == "ground beef cooked"
    assert t.match("lime")[0].food == "orange segments"
    assert t.match("lobster tail")[0].food == "crab meat"                          # part word stripped


@needs_fndds
def test_l1_onion_rings_corn_stick_doughnut():
    M.set_level("L1")
    assert desc("onion rings") == "Fried onion rings" and desc("onion ring") == "Fried onion rings"      # was raw onion (38 kcal) after the part-word strip
    assert "corn" in desc("corn stick").lower() and "bread" not in desc("corn stick").lower() and "muffin" not in desc("corn stick").lower()  # MF3D Corn_Stick = corn on the cob
    for n in ("donut", "doughnut", "donuts", "glazed donut"):
        assert desc(n).startswith("Doughnut"), n                                                          # L0: no entry
    M.set_level("L0")
    assert desc("doughnut") is None or not desc("doughnut").startswith("Doughnut")


@needs_fndds
def test_l1_does_not_move_good_matches():
    for L in ("L0", "L1"):
        M.set_level(L)
        assert desc("apple").startswith("Apple") and desc("broccoli") == "Broccoli, raw" and desc("hot dog") == "Hot dog, NFS"
        assert dt.default_table().match("white rice cooked")[1] == "exact"


def test_l3_containment_beats_proxy_synonym():
    M.set_level("L3")
    assert dt.default_table().match("asparagus")[0].food == "asparagus cooked"      # was the green beans proxy (0.53 vs 0.76 g/mL)


@needs_fndds
def test_l4_composite_only_when_no_entry_explains_the_name():
    M.set_level("L4")
    assert N.composite_per100g("macaroni and cheese") is None                       # FNDDS has it
    c = N.composite_per100g("scrambled eggs with bell peppers")
    assert c and c["source"].startswith("composite of")


def test_density_rank_lists_the_matched_row_first():
    M.set_level("L1")
    rows = dt.default_table().rank("french fries", 5)
    assert rows and rows[0][0].food == "french fries"


@needs_fndds
def test_settings_switch_reaches_price(monkeypatch):
    from foodscan import main as fm
    it = dict(name="french fries", volume_envelope_ml=100.0, mass_volume_ml=100.0, footprint_cm2=30.0, height_mm=30.0, warnings=[])
    assert fm.SETTINGS["matching"] == "L1b"                   # L1 (ADOPTED_L1.md) + generic bug classes (ADOPTED_L1B.md)
    out = {}
    for lvl in ("L0", "L1"):
        monkeypatch.setitem(fm.SETTINGS, "matching", lvl)
        d = dict(it); fm._price(d); out[lvl] = d["nutrition_source"]
    assert "French toast" in out["L0"] and "french fries" in out["L1"]


@needs_fndds
def test_l1d_measured_rows_take_precedence_and_keep_fallbacks():
    M.set_level("L1")
    t1 = dt.default_table()
    assert t1.match("milkshake")[0].food == "ice cream" and t1.match("biscuits")[0].food == "muffin"
    M.set_level("L1d")
    t = dt.default_table()
    r, meth, _ = t.match("milkshake")
    assert r.food == "milkshake (fao)" and not r.is_estimate and "FAO/INFOODS" in r.source and meth == "exact"
    assert t.match("biscuits")[0].food == "biscuit (fao)" and t.match("paella")[0].food == "rice dish (fao)"
    assert t.match("pancake")[0].food == "cornbread"                                  # no FAO entry: unchanged (still the audited proxy)
    assert t.kind_median == t1.kind_median and t.global_median == t1.global_median    # fallbacks use the base rows only
    assert abs(t.match("beer")[0].bulk - 1.007) < 1e-3                                # median of FAO beer entries
    assert desc("donut").startswith("Doughnut")                                       # L1d keeps every L1 fix


@needs_fndds
def test_generic_food_fallback_follows_the_level():
    M.set_level("L0"); a = N.generic_per100g()["kcal"]
    M.set_level("L1"); b = N.generic_per100g()["kcal"]
    M.set_level("L1d"); c = N.generic_per100g()["kcal"]
    assert b == c                                       # ext rows do not enter the median; the cache is cleared by set_level
    assert dt.default_table().base_rows is not dt.default_table().rows


@needs_fndds
def test_l1b_r1_substitute_entries_filtered():
    M.set_level("L1")
    assert "meatless" in desc("chicken").lower()                                    # the bug at L1
    M.set_level("L1b")
    for n in ("chicken", "fried chicken", "meatball", "quiche"):
        assert not set(desc(n).lower().replace(",", " ").split()) & M.SUBSTITUTE_WORDS, n
    assert desc("vegetarian chili").startswith("Vegetarian chili")                  # the query asks for it: rule off
    assert desc("meatless lasagna") and "meatless" in desc("meatless lasagna").lower()


@needs_fndds
def test_l1b_r2_dish_entries_for_single_ingredient():
    M.set_level("L1b")
    assert desc("squash") == "Winter squash, raw"                                   # L1: "Squash, winter, souffle"
    assert desc("sardines") == "Fish, sardines, canned"                             # L1: "Sardine sandwich"
    assert desc("ham sandwich").lower().find("sandwich") >= 0                       # the query names a dish: allowed
    assert "casserole" in desc("chicken casserole").lower() or "chicken" in desc("chicken casserole").lower()
    assert not M.ineligible({"ham", "sandwich"}, {"ham", "and", "cheese"}, single=False)     # composite query: R2 off
    assert M.ineligible({"ham", "sandwich"}, {"ham"}, single=True)
    assert not M.single_ingredient("ham and cheese", ["ham", "and", "cheese"], set())
    assert M.single_ingredient("corn on the cob", ["corn", "on", "the", "cob"], set())


@needs_fndds
def test_l1b_r3_function_words_are_not_head_nouns():
    M.set_level("L1")
    assert desc("corn on the cob") == "Ham sandwich on white"                       # the bug at L1
    M.set_level("L1b")
    assert desc("corn on the cob") == "Corn, raw"
    assert desc("apple on the")[:5] == "Apple"                                        # a trailing function word never becomes the head


@needs_fndds
def test_l1b_r4_common_food_synonyms():
    M.set_level("L1")
    assert desc("bok choy") is None and desc("aubergine") is None
    M.set_level("L1b")
    assert desc("bok choy") == desc("Bok Choys") == desc("pak choi") == "Cabbage, Chinese, raw"
    assert desc("aubergine").startswith("Eggplant") and desc("coriander") == "Cilantro, raw"
    assert M.phrase_alias("fried rice") == "fried rice"                             # untouched names are returned as given


def test_l1b_keeps_l1_on_good_matches_and_rows():
    for n in ("apple", "broccoli", "hot dog", "french fries", "onion rings", "doughnut"):
        M.set_level("L1"); a = desc(n)
        M.set_level("L1b"); assert desc(n) == a, n
    assert dt.default_table().match("lobster tail")[0].food == "crab meat"          # L1 density fixes still active (RANK L1b = 1)
