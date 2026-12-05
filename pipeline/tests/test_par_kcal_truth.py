"""Tests of pipeline/eval/par_kcal_truth.py (stage K0a of track PAR/kcal): the TEST guards of the loader, family labels, the bootstrap, the identity of the
priced mass with direct calls of the frozen functions, table cells and reference lines on tiny synthetic input, the variance split."""
import json
import math

import numpy as np
import pytest

from eval import par_kcal_truth as T

TEST_MARK = "987.654"        # a weight that only TEST-category objects carry in the fake pool
HELD_MARK = "876.543"        # a weight that only held-out meshes carry


# ----------------------------------------------------------------------------------------------- loader guards
def _fake(tmp_path, extra=()):
    pool = [
        ("a1", "Apple", "apple", "111.1", "train", None), ("a2", "Apple", "apple", HELD_MARK, "test", None),      # held-out mesh of a DEV category
        ("t1", "Tomato", "tomato", TEST_MARK, "train", None), ("s1", "Tomato_slice", "tomato slice", "55.5", "val", None),
        ("e1", "Egg", "egg", TEST_MARK, "val", None), ("f1", "Fried_egg", "fried egg", "66.6", "train", None),
        ("b1", "Bagel", "bagel", TEST_MARK, "train", None),
        ("c1", "Apple", "apple", TEST_MARK, "train", "Egg"),                                                      # mesh entry says TEST category
    ] + list(extra)
    meshes = [{"id": i, "category": mc or c, "new_category": mc or c, "split": s} for i, c, n, m, s, mc in pool]
    pool_rows = [{"id": i, "category": c, "name": n, "mass_g": float(m), "volume_ml": 100.0, "kcal": 50.0, "mass_suspect": False} for i, c, n, m, s, mc in pool]
    pool_rows.append({"id": "n1", "category": "Apple", "name": "apple", "mass_g": float(HELD_MARK), "volume_ml": 100.0})      # no mesh entry
    (tmp_path / "pool.jsonl").write_text("\n".join(json.dumps(r) for r in pool_rows) + "\n")
    (tmp_path / "split.json").write_text(json.dumps({"meshes": meshes, "families": [["Tomato", "Tomato_slice"], ["Egg", "Fried_egg"]]}))
    (tmp_path / "guard.json").write_text(json.dumps({"test_raw": ["Tomato", "Egg", "Bagel"], "test_friendly": ["tomato", "egg", "bagel"]}))
    return dict(pool_path=tmp_path / "pool.jsonl", split_path=tmp_path / "split.json", guard_path=tmp_path / "guard.json", easy_path=None)


def test_loader_never_returns_test_categories_or_heldout_meshes(tmp_path, capsys):
    u = T.load_universe(**_fake(tmp_path))
    assert sorted(o["id"] for o in u["objects"]) == ["a1", "f1", "s1"]          # Tomato_slice and Fried_egg stay, Tomato / Egg / Bagel / held-out go
    c = u["counts"]
    assert (c["pool_records"], c["removed_total"], c["kept"]) == (9, 6, 3)
    assert (c["removed_heldout_mesh"], c["removed_test_category"], c["removed_no_mesh_entry"]) == (1, 4, 1)     # t1, e1, b1 by pool category, c1 by mesh category
    blob = json.dumps(u, default=str) + capsys.readouterr().out
    assert TEST_MARK not in blob and HELD_MARK not in blob               # no weight of a removed object in anything returned or printed
    assert all(f'"category": "{x}"' not in blob for x in ("Tomato", "Egg", "Bagel"))
    assert "removed 6 of 9" in blob


def test_loader_prints_counts_only(tmp_path, capsys):
    T.load_universe(**_fake(tmp_path))
    out = capsys.readouterr().out
    assert out.strip() == "loader: removed 6 of 9 pool objects before any computation; 3 kept"


def test_leak_check_refuses_spelling_variant_of_a_test_name(tmp_path):
    kw = _fake(tmp_path, extra=[("z1", "Bagels", "bagel", "12.3", "train", None)])          # not an exact TEST name, reads like one
    with pytest.raises(RuntimeError, match="TEST guard"):
        T.load_universe(**kw)


def test_real_universe_has_no_test_category_and_only_train_val_meshes():
    if not (T.POOL_INDEX.exists() and T.SPLIT_V2.exists() and T.GUARD_JSON.exists()):
        pytest.skip("inputs absent")
    u = T.load_universe(verbose=False)
    g = T.load_guard()
    sp = json.loads(T.SPLIT_V2.read_text())
    split = {m["id"]: m["split"] for m in sp["meshes"]}
    assert len(g.friendly) == 11 and u["objects"]
    assert all(o["category"] not in g.raw for o in u["objects"])
    assert all(split[o["id"]] in ("train", "val") for o in u["objects"])
    assert not g.leaks(o["category"] for o in u["objects"])
    assert u["counts"]["kept"] + u["counts"]["removed_total"] == u["counts"]["pool_records"]


def test_family_labels():
    lab = T.family_map({"Tomato_slice", "A", "B", "Z"}, [["Tomato", "Tomato_slice"], ["A", "B", "C"]])
    assert lab == {"Tomato_slice": "Tomato_slice", "A": "A+B", "B": "A+B", "Z": "Z"}     # absent members (TEST or held out) never appear in a label


# ------------------------------------------------------------------------------------------------ bootstrap
def test_bootstrap_deterministic_and_equals_naive_expansion():
    rng = np.random.default_rng(1)
    ape = rng.gamma(2.0, 8.0, size=23)
    sg = rng.normal(0, 15, size=23)
    fam = ["f%d" % (i // 3) for i in range(23)]
    a = T.boot_cell(ape, sg, fam, B=300)
    assert a == T.boot_cell(ape, sg, fam, B=300)                       # same seed, same intervals
    assert a != T.boot_cell(ape, sg, fam, B=300, seed=7)
    inv, F = T._factorize(fam)
    counts = T._draw_counts(F, 40, T.SEED)
    st = T.stats_from_counts(ape, sg, inv, counts)
    for b in range(counts.shape[0]):                                   # every resample against numpy on the explicitly expanded sample
        w = counts[b][inv]
        x, y = np.repeat(ape, w), np.repeat(sg, w)
        assert st["median_ape"][b] == pytest.approx(np.median(x), abs=1e-9)
        assert st["mean_ape"][b] == pytest.approx(np.mean(x), abs=1e-9)
        assert st["p90_ape"][b] == pytest.approx(np.percentile(x, 90), abs=1e-9)
        assert st["median_signed"][b] == pytest.approx(np.median(y), abs=1e-9)
    ones = np.ones((1, F), dtype=np.int32)                             # each family once = the point estimate
    p, s1 = T.point_stats(ape, sg), T.stats_from_counts(ape, sg, inv, ones)
    assert all(s1[k][0] == pytest.approx(p[k], abs=1e-9) for k in p)


# ---------------------------------------------------------------------------- identity with the frozen calls
def _have_data():
    return (T.ROOT / "data/fndds/fndds_2019_2020_per100g.csv").exists() and (T.ROOT / "data/nutrition_local.csv").exists()


@pytest.mark.skipif(not _have_data(), reason="nutrition tables (gitignored data/) not present in this checkout")
def test_price_equals_direct_frozen_calls_for_hand_made_items():
    from foodscan import main as M, matching
    from foodscan.density_table import estimate_mass, infer_kind
    from foodscan.nutrition import generic_per100g, local_per100g
    from foodscan.volume import carved_mass_volume
    for name, V in [("apple", 100.0), ("grilled chicken breast", 180.0), ("cooked rice", 250.0), ("unobtainium zzyzx", 50.0)]:
        p = T.price_true_volume(name, V)
        matching.set_level(M.SETTINGS["matching"])
        kind, _ = infer_kind(name, None)
        it = {"name": name, "volume_envelope_ml": V, "mass_volume_ml": float(carved_mass_volume(V, kind)), "footprint_cm2": None, "height_mm": None, "warnings": []}
        M._price(it)                                                   # the frozen call, built here independently of the module
        d = estimate_mass(name, None, float(carved_mass_volume(V, kind)), None, None)
        assert p["mass_ship"] == it["mass_g"] == d["mass_g"] and p["kind"] == kind == it["kind"]
        per = local_per100g(name)
        if per is None:
            per = generic_per100g()                                    # no LLM endpoint: the flagged generic median
            assert p["nutr_table"] == "generic" and p["nutr_prov"] == "generic"
        assert p["nutr_kcal100"] == per["kcal"] and p["kcal_ship"] == pytest.approx(per["kcal"] * d["mass_g"] / 100.0, rel=1e-12)
        assert p["gk1_dmass"] == 0.0
    assert T.price_true_volume("apple", 100.0)["mass_ship"] == pytest.approx(100.0 * 0.85, rel=1e-12)      # single: carved x 1.28 / 1.28 x material density


# ---------------------------------------------------------------------------------- cells and lines on tiny input
def _row(**kw):
    base = dict(mass_suspect=0, family="f1", kind="pile", mass_g=100.0, mass_ship=100.0, F_mass=None, K_mass=None, nutr_kcal100=None, kcal100_own=None,
                kcal_ship=None, kcal=None, kcal_truemass=None)
    base.update(kw)
    return base


def test_cell_statistics_on_a_tiny_input():
    rows = [_row(mass_ship=110.0, family="f1"), _row(mass_ship=90.0, family="f1"), _row(mass_ship=150.0, family="f2"), _row(mass_ship=100.0, family="f3"),
            _row(mass_ship=300.0, family="f4", mass_suspect=1), _row(mass_ship=1.0, kind="pieces", family="f5")]
    flt = {"col": "kind", "vals": ["pile"]}
    c = T.make_cell(rows, "kind", "pile", flt, "primary", "mass_S", 200)
    assert (c["n"], c["n_fam"]) == (4, 3)                              # the suspect object and the other kind are out
    assert c["point"]["median_ape"] == pytest.approx(10.0) and c["point"]["mean_ape"] == pytest.approx(17.5)
    assert c["point"]["p90_ape"] == pytest.approx(38.0) and c["point"]["median_signed"] == pytest.approx(5.0)
    w = T.make_cell(rows, "kind", "pile", flt, "with_suspect", "mass_S", 200)
    assert (w["n"], w["n_fam"], w["n_suspect_in_cell"]) == (5, 4, 1) and w["point"]["median_ape"] == pytest.approx(10.0)
    lo, hi = c["ci"]["median_ape"]
    assert lo <= hi and 0.0 <= lo
    assert T.make_cell(rows, "kind", "none", {"col": "kind", "vals": ["nope"]}, "primary", "mass_S", 50) is None


def test_reference_lines_on_a_tiny_input():
    cats = ["A", "A", "A", "A", "B", "B", "C"]
    d = [1.0, 0.8, 0.6, 5.0, 0.5, 0.7, 0.9]
    susp = [0, 0, 0, 1, 0, 0, 0]                                       # the 5.0 object is mass_suspect: it never trains anything
    F = T.line_F(cats, d, susp)
    assert F[0] == pytest.approx(0.7) and F[1] == pytest.approx(0.8) and F[2] == pytest.approx(0.9)
    assert F[3] == pytest.approx((1.0 + 0.8 + 0.6) / 3)                # a suspect object is predicted from all clean objects of its category
    assert F[4] == pytest.approx(0.7) and F[5] == pytest.approx(0.5) and F[6] is None      # a category with one object: blank
    K = T.line_K(cats, d, susp)
    gA, gB, gC = (1.0 * 0.8 * 0.6) ** (1 / 3), math.sqrt(0.5 * 0.7), 0.9
    assert K[0] == pytest.approx((gB + gC) / 2) and K[4] == pytest.approx((gA + gC) / 2) and K[6] == pytest.approx((gA + gB) / 2)
    assert K[0] == K[1] == K[2] == K[3]                                # constant within a family (leave-one-family-out)


def test_variance_split_known_example():
    y, g = [1.0, 3.0, 5.0, 7.0], ["a", "a", "b", "b"]
    r = T.anova_split(y, g, g, B=100)["point"]
    assert r["mean"] == pytest.approx(4.0) and r["s2_within"] == pytest.approx(2.0) and r["s2_between"] == pytest.approx(7.0)
    assert r["icc"] == pytest.approx(7.0 / 9.0) and r["naive_between_share"] == pytest.approx(0.8)
    assert (r["n"], r["groups"], r["families"]) == (4, 2, 2)
    one = T.anova_split([1.0, 2.0, 3.0, 4.0], ["a", "b", "c", "d"], ["a", "b", "c", "d"], B=50)       # every group a singleton: no within variance can be estimated
    assert math.isnan(one["point"]["s2_within"]) and all(math.isnan(v) for v in one["ci"]["s2_within"])
