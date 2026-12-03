import json

from eval import poolwide_split as S


def row(cat, ext=(0.07, 0.07, 0.07), vol=150.0, name=None):
    return {"id": f"m_{cat}", "category": cat, "name": name or cat.lower(), "extent_m": list(ext), "volume_ml": vol}


def test_existing_assignment_kept_and_new_balanced():
    existing = {"A": "train", "B": "val", "C": "test", "D": "train"}
    uk = {u: "bulky" for u in existing}
    uk.update({f"N{i}": "bulky" for i in range(16)})
    out = S.assign_new(existing, uk, seed=1)
    assert all(out[u] == s for u, s in existing.items())
    cnt = {s: sum(v == s for v in out.values()) for s in ("train", "val", "test")}
    assert cnt["test"] >= 3 and cnt["val"] >= 2 and cnt["train"] >= 10
    assert S.assign_new(existing, uk, seed=1) == out          # deterministic


def test_chicken_family_is_one_unit():
    rows = [row("Chicken_breast"), row("Chicken_wings"), row("Apple")]
    uk = S.unit_kinds(rows)
    assert len(uk) == 2


def test_kind_stratification_each_kind_reaches_test():
    uk = {f"U{i}": ("flat" if i % 2 else "bulky") for i in range(40)}
    out = S.assign_new({}, uk, seed=3)
    for k in ("flat", "bulky"):
        assert any(out[u] == "test" for u in uk if uk[u] == k)
        assert any(out[u] == "val" for u in uk if uk[u] == k)


def test_new_families_follow_the_existing_member():
    rows = [row("Chicken_breast"), row("Chicken_thighs"), row("Green_Bean"), row("Green_beans"), row("Apple")]
    uk = S.unit_kinds(rows)
    assert len(uk) == 3
    ex = {S.unit_of("Chicken_breast"): "test"}
    out = S.assign_new(ex, uk, seed=2)
    assert out[S.unit_of("Chicken_thighs")] == "test"
