"""Offline FNDDS lookup returns the known kcal/100 g; density-class sanity (bakery is not a dense 'single').

    pytest tests/test_fndds_density.py     or     python3 tests/test_fndds_density.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from foodscan import density_table as dt  # noqa: E402
from foodscan.nutrition import fndds_by_code, fndds_per100g, local_per100g  # noqa: E402
from _data_gate import needs_fndds  # noqa: E402


@needs_fndds
def test_fndds_by_code_known_kcal():
    assert fndds_by_code(11000000)["kcal"] == 70.0                      # Milk, human
    assert fndds_by_code(63101000)["kcal"] == 61.0                      # Apple, raw
    assert fndds_by_code("75107000")["kcal"] == 25.0                    # Cauliflower, raw
    assert abs(fndds_by_code(42100100)["kcal"] * 1.87 - 1118.26) < 1.0  # MF3D sheet: 187 g almonds = 1118.26 kcal
    assert fndds_by_code(1) is None


@needs_fndds
def test_fndds_name_lookup_offline():
    m = fndds_per100g("apple")
    assert m["food_code"] == "63101000" and m["kcal"] == 61.0
    assert fndds_per100g("Tomato_slice")["matched"].startswith("Tomatoes")   # shape word dropped
    assert fndds_per100g("cauliflower")["food_code"] == "75107000"
    assert fndds_per100g("unobtainium zzyzx") is None
    # local table still has priority, FNDDS is the fallback for foods it lacks
    assert local_per100g("kiwi")["matched"] == "kiwi"
    assert local_per100g("cauliflower")["source"].startswith("offline FNDDS")


def test_bakery_is_not_a_dense_single():
    for name in ("bagel", "muffin", "cinnamon roll", "bun"):
        kind, _ = dt.infer_kind(name)
        assert kind != "single", name
        assert dt.estimate_mass(name, None, 100.0)["density_used_g_ml"] < 0.7, name   # porous, whole-item 0.3-0.6
    assert dt.infer_kind("kiwi")[0] == "single"                                     # whole fruit stays single


def test_breaded_pieces_not_intact_muscle():
    row, method, _ = dt.default_table().match("chicken nuggets")
    assert row.food == "fried chicken" and method == "synonym"
    assert dt.default_table().match("chicken breast")[0].food == "chicken piece"
    b = dt.estimate_mass("steak", None, 100.0)                      # kind 'solid': table 1.06 x BULK_KIND_SCALE
    assert abs(b["density_used_g_ml"] - 1.06 * dt.BULK_KIND_SCALE["solid"]) < 1e-9
    assert dt.estimate_mass("sandwich", None, 10.0)["density_used_g_ml"] < 0.6      # bread-based, not burrito 0.8


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("fndds/density checks ok")
