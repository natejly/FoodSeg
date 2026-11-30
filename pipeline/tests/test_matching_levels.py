"""Food-matching levels (foodscan/matching.py, results/food_matching/PREREG.md): L0 is the old behaviour, L1 fixes the audited bugs."""
import pytest

from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import nutrition as N


@pytest.fixture(autouse=True)
def _level():
    yield
    M.set_level("L0")


def desc(name):
    f = N.fndds_per100g(name)
    return f["matched"] if f else None


def test_l0_keeps_the_known_bugs():
    M.set_level("L0")
    assert desc("french fries") == "French toast, NFS"        # alias output not re-singularised
    assert dt.default_table().match("vegetables")[0].food == "garlic"
    assert dt.default_table().match("onion rings")[0].food == "burrito"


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


def test_l1_does_not_move_good_matches():
    for L in ("L0", "L1"):
        M.set_level(L)
        assert desc("apple").startswith("Apple") and desc("broccoli") == "Broccoli, raw" and desc("hot dog") == "Hot dog, NFS"
        assert dt.default_table().match("white rice cooked")[1] == "exact"


def test_l3_containment_beats_proxy_synonym():
    M.set_level("L3")
    assert dt.default_table().match("asparagus")[0].food == "asparagus cooked"      # was the green beans proxy (0.53 vs 0.76 g/mL)


def test_l4_composite_only_when_no_entry_explains_the_name():
    M.set_level("L4")
    assert N.composite_per100g("macaroni and cheese") is None                       # FNDDS has it
    c = N.composite_per100g("scrambled eggs with bell peppers")
    assert c and c["source"].startswith("composite of")


def test_density_rank_lists_the_matched_row_first():
    M.set_level("L1")
    rows = dt.default_table().rank("french fries", 5)
    assert rows and rows[0][0].food == "french fries"


def test_settings_switch_reaches_price(monkeypatch):
    from foodscan import main as fm
    it = dict(name="french fries", volume_envelope_ml=100.0, mass_volume_ml=100.0, footprint_cm2=30.0, height_mm=30.0, warnings=[])
    assert fm.SETTINGS["matching"] == "L0"                    # not adopted: L1 did not beat L0 on the held-out half
    out = {}
    for lvl in ("L0", "L1"):
        monkeypatch.setitem(fm.SETTINGS, "matching", lvl)
        d = dict(it); fm._price(d); out[lvl] = d["nutrition_source"]
    assert "French toast" in out["L0"] and "french fries" in out["L1"]
