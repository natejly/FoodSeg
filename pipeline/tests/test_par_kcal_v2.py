"""Tests of pipeline/eval/par_kcal_v2.py (stage K7a of track PAR/kcal): version 2 of the re-pricing function, developed after the look.

Everything here runs on SYNTHETIC fixtures (a fake pool, fake split file, made-up objects and residuals); the one test on real data reads only the sanctioned loader of the
earlier stages and the metadata file heldout_ids.json (ids), never a held-out weight.  Names that are priced are development foods (apple, banana, ...), so the development
guard stays on except where a test lifts it on purpose.
"""
import csv
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

NAMES = ["apple", "banana", "broccoli", "carrot"]


# ------------------------------------------------------------------------------------------------------------------------------ fixtures
def rec(i, cat, name, mass, vol, susp=False, flags=None):
    return {"id": i, "category": cat, "name": name, "mass_g": mass, "volume_ml": vol, "kcal": mass * 1.1, "protein_g": 1.0, "fat_g": 1.0, "carb_g": 1.0, "fndds_code": 123,
            "density_g_ml": mass / vol, "mass_suspect": susp, "status": "ok", "source": "fake", "audit_flags": flags, "extra_field": "never kept"}


def fake_world(tmp_path):
    """16 pool records: 12 development objects (4 foods x 3), G1 = 2 kiwis, G2 = 1 mango, G3 = 1 kiwi; three of them carry flags in the three formats of the real index."""
    recs, dev = [], []
    for fi, nm in enumerate(NAMES):
        for k in range(3):
            vol = 100.0 + 20 * fi + 5 * k
            mass = vol * (0.55 + 0.1 * fi + 0.03 * k)
            flags = ["cat_density"] if (nm == "apple" and k == 2) else ("atwater;fill" if (nm == "banana" and k == 0) else None)
            r = rec(f"dev_{nm}_{k}", nm.capitalize(), nm, mass, vol, susp=flags is not None, flags=flags)
            recs.append(r)
            dev.append(r["id"])
    ho = {"G1": [{"id": "g1_kiwi_0"}, {"id": "g1_kiwi_1"}], "G2": [{"id": "g2_mango_0"}], "G3": [{"id": "g3_kiwi_0"}]}
    recs += [rec("g1_kiwi_0", "Kiwi", "kiwi", 90.0, 100.0), rec("g1_kiwi_1", "Kiwi", "kiwi", 95.0, 100.0), rec("g2_mango_0", "Mango", "mango", 110.0, 120.0, susp=True, flags={"cat_density": True, "fill": False}),
             rec("g3_kiwi_0", "Kiwi", "kiwi", 93.0, 102.0)]
    recs.append(rec("other_held_out_mesh", "Peach", "peach", 80.0, 100.0))               # a record of the pool that is on no list
    pool = tmp_path / "pool.jsonl"
    with open(pool, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
            if r["id"] == "dev_apple_0":
                f.write("\n")
    meshes = [{"id": r["id"], "split": "test" if r["id"].startswith(("g1", "g2", "other")) else "train"} for r in recs]
    sp = tmp_path / "split.json"
    sp.write_text(json.dumps({"meshes": meshes, "families": [["Kiwi", "Mango"], ["Apple", "Banana"]]}))
    return pool, sp, dev, ho


@pytest.fixture
def vfreeze(tmp_path):
    (tmp_path / "f1.txt").write_text("a")
    d = tmp_path / "results" / "par_kcal" / "frozen"
    d.mkdir(parents=True)
    (d / "FREEZE.json").write_text(json.dumps({"files": {"f1.txt": H.sha256_file(tmp_path / "f1.txt")}}))
    return H.validate_freeze(root=tmp_path, required=())


@pytest.fixture
def union(tmp_path):
    pool, sp, dev, ho = fake_world(tmp_path)
    V.reset_requests()
    u = V.assemble_union(dev, ho, pool_path=pool, split_path=sp, expected=None)
    yield u, pool, sp, dev, ho
    V.reset_requests()


def mk(i, cat, name, fam, d_true, d_eff, susp=0, ok=None, vol=100.0):
    o = dict(id=i, category=cat, family=fam, name=name, kind="pieces", grp="5", mass_suspect=susp, d_true=d_true, d_eff=d_eff, C0=1.0, C0o=None, W_dens=None,
             match_method="exact", volume_ml=vol, mass_g=d_true * vol, mass_ship=d_eff * vol)
    o["mass_ok"] = int(not susp) if ok is None else ok
    o["primary_v1"] = int(not susp)
    return o


# ------------------------------------------------------------------------------------------------------------------------------ the allow-list
def test_reader_returns_only_requested_allowed_ids_and_refuses_any_other(tmp_path):
    pool, sp, dev, ho = fake_world(tmp_path)
    V.reset_requests()
    allowed = set(dev) | {"g1_kiwi_0"}
    recs = V.read_pool_v2(["dev_banana_1", "dev_apple_0"], allowed, pool)
    assert [r["id"] for r in recs] == ["dev_apple_0", "dev_banana_1"]                                  # exactly the requested ones, sorted
    assert set(recs[0]) == set(T._KEEP) | {"audit_flags"} and "extra_field" not in recs[0]
    assert V.requested_ids() == {"dev_apple_0", "dev_banana_1"}
    with pytest.raises(PermissionError):
        V.read_pool_v2(["dev_apple_0", "other_held_out_mesh"], allowed, pool)                          # one id off the list refuses the whole request
    with pytest.raises(PermissionError):
        V.read_pool_v2(["g2_mango_0"], allowed, pool)                                                  # a real pool id that is not allowed
    assert V.requested_ids() == {"dev_apple_0", "dev_banana_1"}                                        # a refused request is not logged
    with pytest.raises(KeyError):
        V.read_pool_v2(["nope"], allowed | {"nope"}, pool)                                             # allowed but not in the file
    V.reset_requests()


def test_assemble_union_builds_with_the_development_helpers_and_never_requests_another_id(union):
    u, pool, sp, dev, ho = union
    objs = u["objects"]
    assert len(objs) == 16 and V.requested_ids() == set(dev) | {"g1_kiwi_0", "g1_kiwi_1", "g2_mango_0", "g3_kiwi_0"}
    assert "other_held_out_mesh" not in {o["id"] for o in objs} and "other_held_out_mesh" not in V.requested_ids()
    o = {x["id"]: x for x in objs}
    assert o["g1_kiwi_0"]["origin"] == "G1" and o["g2_mango_0"]["origin"] == "G2" and o["g3_kiwi_0"]["origin"] == "G3" and o["dev_apple_0"]["origin"] == "development"
    assert o["g1_kiwi_0"]["mesh_split"] == "test" and o["g3_kiwi_0"]["mesh_split"] == "train"
    assert "mass_ship" in o["dev_apple_0"] and "kind" in o["dev_apple_0"] and o["dev_apple_0"]["d_true"] == pytest.approx(o["dev_apple_0"]["mass_g"] / o["dev_apple_0"]["volume_ml"])
    # the family map of U2: the declared merge groups of the categories PRESENT (Kiwi + Mango; Apple + Banana), a category outside every group is its own family
    assert o["g1_kiwi_0"]["family"] == o["g2_mango_0"]["family"] == "Kiwi+Mango" and o["dev_apple_0"]["family"] == o["dev_banana_0"]["family"] == "Apple+Banana"
    assert o["dev_broccoli_0"]["family"] == "Broccoli"


def test_assemble_union_refuses_wrong_counts_a_wrong_hash_and_an_object_in_two_groups(tmp_path):
    pool, sp, dev, ho = fake_world(tmp_path)
    V.reset_requests()
    with pytest.raises(ValueError, match="expected"):
        V.assemble_union(dev, ho, pool_path=pool, split_path=sp, expected={"development": 184, "G1": 27, "G2": 19, "G3": 13})
    with pytest.raises(ValueError, match="sha256"):
        V.assemble_union(dev, ho, pool_path=pool, split_path=sp, expected=None, allowed_sha="0" * 64)
    with pytest.raises(ValueError, match="two groups"):
        V.assemble_union(dev, dict(ho, G3=[{"id": "g1_kiwi_0"}]), pool_path=pool, split_path=sp, expected=None)
    assert V.requested_ids() == frozenset()                                                         # every refusal came before any pool access
    ok_sha = V.ids_sha256(set(dev) | {"g1_kiwi_0", "g1_kiwi_1", "g2_mango_0", "g3_kiwi_0"})
    assert V.assemble_union(dev, ho, pool_path=pool, split_path=sp, expected=None, allowed_sha=ok_sha)["counts"]["total"] == 16
    assert V.ids_sha256(["b", "a"]) == V.ids_sha256(["a", "b"])                                     # order does not matter
    V.reset_requests()


def test_the_real_allow_list_is_the_243_ids_bound_to_the_hard_coded_hash():
    u = T.load_universe(verbose=False)                                                               # the sanctioned loader of every earlier stage
    ho = H.load_heldout_ids()
    ids = {r["id"] for r in u["objects"]} | {e["id"] for g in ("G1", "G2", "G3") for e in ho[g]}
    assert len(u["objects"]) == 184 and len(ids) == 243 == V.EXPECTED_TOTAL
    assert V.ids_sha256(ids) == V.ALLOWED_SHA256
    spl = V.split_labels()
    test_ids = {i for i, s in spl.items() if s == "test"}
    assert len(test_ids) == 135 and len(test_ids & ids) == 33 and len(test_ids - ids) == 102      # the 102 other held-out meshes are on no list


def test_source_names_no_scene_range_no_c2_file_and_parses_the_pool_in_one_place():
    code = Path(V.__file__).read_text().split('"""', 2)[2]                                            # the code without its docstring
    assert "s996" not in code and "s997" not in code and "c2_" not in code and "bowl" not in code.lower() and "train_dev" not in code
    assert code.count("open(") == 1                                                                   # the pool is parsed in one place (`_read_flags`); records come from par_kcal_heldout


# ------------------------------------------------------------------------------------------------------------------------------ the flags and the populations
def test_mass_ok_is_the_absence_of_the_cat_density_flag(union):
    u, *_ = union
    o = {x["id"]: x for x in u["objects"]}
    assert (o["dev_apple_2"]["mass_ok"], o["dev_apple_2"]["flag_cat_density"], o["dev_apple_2"]["primary_v1"]) == (0, 1, 0)                       # list format
    assert (o["dev_banana_0"]["mass_ok"], o["dev_banana_0"]["flag_atwater"], o["dev_banana_0"]["flag_fill"], o["dev_banana_0"]["primary_v1"]) == (1, 1, 1, 0)   # string format: atwater and fill
    assert (o["g2_mango_0"]["mass_ok"], o["g2_mango_0"]["flag_cat_density"], o["g2_mango_0"]["flag_fill"]) == (0, 1, 0)                          # dict format, a False entry is no flag
    assert (o["dev_carrot_1"]["mass_ok"], o["dev_carrot_1"]["primary_v1"], o["dev_carrot_1"]["audit_flags"]) == (1, 1, "")
    assert V.parse_flags(None) == set() and V.parse_flags("a, b;c") == {"a", "b", "c"} and V.parse_flags(["x"]) == {"x"}
    with pytest.raises(TypeError):
        V.parse_flags(3)
    rows = {r["origin"]: r for r in V.flag_counts(u["objects"])}
    assert rows["all"]["objects"] == 16 and rows["all"]["cat_density"] == 2 and rows["all"]["atwater"] == 1 and rows["all"]["both"] == 0 and rows["all"]["fill"] == 1
    assert rows["all"]["mass_suspect"] == 3 and rows["all"]["mass_ok"] == 14 and rows["development"]["objects"] == 12 and rows["G2"]["mass_ok"] == 0


def test_views_set_the_population_in_the_key_that_the_k1_functions_read():
    objs = [mk("a", "A", "apple", "A", 0.6, 0.5, susp=0, ok=1), mk("b", "A", "apple", "A", 0.7, 0.5, susp=1, ok=1), mk("c", "B", "banana", "B", 0.9, 1.0, susp=1, ok=0)]
    assert [o["mass_suspect"] for o in V.view_pop(objs, "mass_ok")] == [0, 0, 1]
    assert [o["mass_suspect"] for o in V.view_pop(objs, "primary_v1")] == [0, 1, 1]
    assert [o["mass_suspect"] for o in V.view_pop(objs, None)] == [0, 0, 0]
    tv = V.view_train(objs, "mass_ok")
    assert [o["name"] for o in tv] == ["A", "A", "B"] and objs[0]["name"] == "apple" and objs[2]["mass_suspect"] == 1      # names replaced in the copies only
    fit = V.fit_on(objs, "mass_ok")                                                                  # does not raise although a family may hold several names
    assert sorted(o["id"] for o in fit.train) == ["a", "b"]


# ------------------------------------------------------------------------------------------------------------------------------ the guard
def test_guards_lifted_lifts_the_test_name_guard_and_restores_it(vfreeze):
    E100.check_name("apple")
    old = E100._GUARD["g"]
    with pytest.raises(ValueError):
        E100.check_name("bagel")
    with V.guards_lifted(vfreeze):
        E100.check_name("bagel")
        assert P.price_modes("bagel", 100.0, {"rows": {}})["s"]["density_source"] == "shipped rule"
    assert E100._GUARD["g"] is old
    with pytest.raises(ValueError):
        E100.check_name("bagel")
    with pytest.raises(RuntimeError, match="boom"):
        with V.guards_lifted(vfreeze):
            raise RuntimeError("boom")
    assert E100._GUARD["g"] is old                                                                    # restored after an exception too
    with pytest.raises(ValueError):
        E100.check_name("bagel")
    with pytest.raises(PermissionError):
        with V.guards_lifted(object()):
            pass                                                                                      # only a validated FREEZE.json lifts it


# ------------------------------------------------------------------------------------------------------------------------------ the table builder
def test_hand_computed_table_with_a_family_that_holds_two_categories():
    objs = [mk("a1", "CatA", "apple pie", "famA", 0.55, 0.5), mk("a2", "CatA", "apple pie", "famA", 0.60, 0.5), mk("b1", "CatB", "plain rice", "famB", 0.90, 1.0),
            mk("c1", "CatC1", "oat bar", "famC", 0.40, 0.5), mk("c2", "CatC2", "rye bar", "famC", 0.60, 0.5)]
    tab = V.build_table_v2(objs)
    y = {"famA": [math.log(0.55 / 0.5), math.log(0.60 / 0.5)], "famB": [math.log(0.9)], "famC": [math.log(0.4 / 0.5), math.log(0.6 / 0.5)]}      # ln(true / S) by FAMILY
    n = np.array([len(v) for v in y.values()], float)
    S = np.array([sum(v) for v in y.values()])
    Q = np.array([sum(a * a for a in v) for v in y.values()])
    N, k, Tt = n.sum(), len(n), S.sum()
    ssw, ssb = (Q - S * S / n).sum(), (S * S / n).sum() - Tt * Tt / N
    n0 = (N - (n * n).sum() / N) / (k - 1)
    t2, s2 = max(0.0, (ssb / (k - 1) - ssw / (N - k)) / n0), ssw / (N - k)
    assert tab["t2"] == pytest.approx(t2, rel=1e-12) and tab["s2"] == pytest.approx(s2, rel=1e-12)
    assert set(tab["rows"]) == {"apple pie", "plain rice", "oat bar", "rye bar"} and tab["n_categories"] == 4 and tab["n_objects"] == 5
    r = tab["rows"]["apple pie"]
    m = sum(y["famA"]) / 2
    w = 2 * t2 / (2 * t2 + s2)
    assert (r["n"], r["category"]) == (2, "CatA") and r["m"] == pytest.approx(m) and r["w"] == pytest.approx(w) and r["d_row"] == pytest.approx(math.sqrt(0.55 * 0.60))
    assert r["d_s"] == 0.5 and r["d_shrunk"] == pytest.approx(0.5 * math.exp(w * m))
    assert tab["rows"]["oat bar"]["n"] == 1 and tab["rows"]["oat bar"]["w"] == pytest.approx(t2 / (t2 + s2))                       # a category of one object, its own mean
    assert tab["version"].startswith("par_kcal_price table version 2 CANDIDATE, developed after the look") and tab["estimator"] == "Dsh(S)"
    json.dumps(tab)


def test_exclude_ids_and_the_population_flag_act_before_anything_is_fitted():
    objs = [mk("a1", "CatA", "apple pie", "famA", 0.55, 0.5), mk("a2", "CatA", "apple pie", "famA", 0.60, 0.5), mk("a3", "CatA", "apple pie", "famA", 0.70, 0.5, susp=1, ok=0),
            mk("b1", "CatB", "plain rice", "famB", 0.90, 1.0), mk("b2", "CatB", "plain rice", "famB", 0.95, 1.0), mk("d1", "CatD", "date bar", "famD", 0.7, 0.5)]
    full = V.build_table_v2(objs)
    assert full["n_objects"] == 5 and "a3" not in full["object_ids"] and full["rows"]["apple pie"]["n"] == 2                          # not mass-ok: never trains
    no_a1 = V.build_table_v2(objs, exclude_ids=["a1"])
    assert no_a1["excluded_ids"] == ["a1"] and no_a1["rows"]["apple pie"]["n"] == 1 and no_a1["rows"]["apple pie"]["d_row"] == pytest.approx(0.60)
    assert V.build_table_v2(objs, exclude_ids=["d1"])["n_categories"] == 2 and "date bar" not in V.build_table_v2(objs, exclude_ids=["d1"])["rows"]
    assert V.build_table_v2(objs, exclude_ids=[o["id"] for o in objs])["rows"] == {}
    only_v1 = V.build_table_v2(objs, flag="primary_v1")
    assert only_v1["n_objects"] == 5                                                                                                      # same population here: a3 is suspect in both
    with pytest.raises(ValueError, match="duplicate"):
        V.build_table_v2(objs + [objs[0]])
    with pytest.raises(ValueError, match="more than one name"):
        V.build_table_v2([mk("x1", "CatX", "foo", "famX", 0.5, 0.5), mk("x2", "CatX", "bar", "famX", 0.5, 0.5)])
    with pytest.raises(ValueError, match="same key"):
        V.build_table_v2([mk("x1", "CatX", "Pie", "famX", 0.5, 0.5), mk("y1", "CatY", "pies", "famY", 0.5, 0.5)])


def test_with_the_same_population_the_builder_equals_the_version_1_builder():
    objs = [mk(f"{c}{k}", f"Cat{c}", f"food {c}", f"fam{c}", d + 0.03 * k, s, susp=int(c == "D" and k == 0), vol=100.0 + 10 * k)
            for c, d, s in (("A", 0.55, 0.5), ("B", 0.90, 1.0), ("C", 0.40, 0.5), ("D", 0.70, 0.6)) for k in range(3)]
    prim = [o for o in objs if not o["mass_suspect"]]
    t1 = P.build_table(prim)
    t2 = V.build_table_v2(objs, flag="primary_v1")
    assert set(t1["rows"]) == set(t2["rows"]) and t1["object_ids"] == t2["object_ids"] and (t1["n_objects"], t1["n_categories"]) == (t2["n_objects"], t2["n_categories"])
    for k, r in t1["rows"].items():
        for f in P.ROW_FIELDS:
            assert t2["rows"][k][f] == r[f] or t2["rows"][k][f] == pytest.approx(r[f], rel=1e-15)
    assert t1["t2"] == t2["t2"] and t1["s2"] == t2["s2"]
    assert set(t1) == set(t2)                                                                                                             # the schema of version 1
    for ex in (["A1"], ["B0", "B1"]):
        a, b = P.build_table(prim, exclude_ids=ex), V.build_table_v2(objs, exclude_ids=ex, flag="primary_v1")
        assert a["rows"] == b["rows"] and a["t2"] == b["t2"] and a["excluded_ids"] == b["excluded_ids"]


def test_a_v2_table_prices_through_the_unchanged_function(tmp_path):
    objs = [mk(f"a{k}", "Apple", "apple", "famA", 0.9 + 0.01 * k, 0.85) for k in range(3)] + [mk(f"b{k}", "Banana", "banana", "famB", 0.9, 0.98) for k in range(3)]
    tab = V.build_table_v2(objs)
    res = P.price("apple", 100.0, tab)
    assert res["density_source"] == "row" and res["row_n"] == 3 and res["density_g_ml"] == pytest.approx(tab["rows"]["apple"]["d_shrunk"])
    assert P.price("carrot", 100.0, tab)["density_source"] == "shipped rule"
    sha = P.write_table(tab, tmp_path / "table.json", tmp_path / "table.sha256.txt")
    assert P.load_table(tmp_path / "table.json", tmp_path / "table.sha256.txt") == json.loads(json.dumps(tab)) and len(sha) == 64


# ------------------------------------------------------------------------------------------------------------------------------ residuals, half-widths, coverage
def test_residual_records_new_food_is_the_shipped_rule_and_seen_food_uses_the_table_without_the_object(union):
    u, *_ = union
    objs = [o for o in u["objects"] if o["origin"] in ("development", "G3")]
    recs = V.residual_records(objs, flag="mass_ok")
    assert len(recs) == len(objs)
    for r in recs:
        assert r["_new_modes_equal_diff"] == 0.0 and r["_new_all_shipped"] and r["_new_s_minus_mass_ship"] == 0.0
        assert r["r_mass_new"] == pytest.approx(math.log(r["d_s"] / r["d_true"]), abs=1e-12)
    by = {r["id"]: r for r in recs}
    assert by["dev_carrot_0"]["seen_source"] == "row" and by["dev_carrot_0"]["seen_row_n"] == 2                                             # two category mates train
    assert by["g3_kiwi_0"]["seen_source"] == "shipped rule" and by["g3_kiwi_0"]["seen_row_n"] is None                                      # the only Kiwi object here
    assert by["dev_apple_2"]["mass_ok"] == 0 and by["dev_apple_2"]["seen_row_n"] == 2                                                       # not mass-ok: priced with the full table
    tab = V.build_table_v2(objs, exclude_ids=["dev_carrot_0"])
    want = P.price_modes("carrot", by["dev_carrot_0"]["volume_ml"], tab)["dsh"]["density_g_ml"]
    assert by["dev_carrot_0"]["dens_seen_dsh"] == pytest.approx(want, rel=1e-15)


def fake_recs(seed=3, n_fam=6, per=5):
    rs = np.random.RandomState(seed)
    recs = []
    for f in range(n_fam):
        for k in range(per):
            r = {"id": f"f{f}_{k}", "family": f"fam{f}", "mass_ok": int(rs.rand() > 0.15), "mass_suspect": int(rs.rand() > 0.8), "seen_source": "row" if k else "shipped rule",
                 "kcal_true": None if (f == 2 and k == 0) else 100.0}
            for q in ("mass", "kcal_e0", "kcal_e1"):
                for tag in ("seen_dsh", "seen_d", "new"):
                    r[f"r_{q}_{tag}"] = None if (q != "mass" and r["kcal_true"] is None) else float(rs.normal(0, 0.2))
            recs.append(r)
    return recs


def test_half_widths_and_coverage_against_brute_force_loops():
    recs = fake_recs()
    V.set_populations(recs, "v2")
    assert all(r["pop_mass"] == bool(r["mass_ok"]) and r["pop_kcal"] == (not r["mass_suspect"]) for r in recs)
    hw, cov = V.halfwidths_from_records(recs, B=200)
    assert list(hw["half_widths"]) == ["mass|row", "mass|shipped rule", "kcal_e0|row", "kcal_e0|shipped rule", "kcal_e1|row", "kcal_e1|shipped rule"]
    for (q, src, col, _, pk) in V.SPECS:
        vals = sorted(abs(r[col]) for r in recs if r[pk] and r[col] is not None)
        k = math.ceil((len(vals) + 1) * Fraction(4, 5))
        e = hw["half_widths"][f"{q}|{src}"]
        assert (e["n"], e["quantile_index_k"]) == (len(vals), k) and e["h"] == vals[k - 1]
    # coverage on the declared population equals par_kcal_price.cv_coverage; on all weighed objects it is the brute-force share with the half-width of the other families
    for c in cov:
        q, src = c["quantity"], c["source"]
        col = next(s[2] for s in V.SPECS if s[0] == q and s[1] == src)
        pk = "pop_mass" if q == "mass" else "pop_kcal"
        build = [(abs(r[col]), r["family"]) for r in recs if r[pk] and r[col] is not None]
        ev = [r for r in recs if r[col] is not None] if c["basis"] == "all weighed objects" else [r for r in recs if r[pk] and r[col] is not None]
        covered = 0
        for r in ev:
            h = P.halfwidth([a for a, f in build if f != r["family"]], c["nominal"])
            covered += abs(r[col]) <= h
        assert c["n_covered"] == covered and c["n_objects"] == len(ev)
        if c["basis"] == "declared population":
            ref = P.cv_coverage([a for a, _ in build], [f for _, f in build], c["nominal"], 200)
            assert (c["n_covered"], c["covered_share"]) == (ref["n_covered"], ref["share"]) and c["ci_lo"] == ref["ci"][0] and c["ci_hi"] == ref["ci"][1]


def test_cv_coverage_eval_equals_the_version_1_function_when_build_and_evaluation_sets_are_one():
    rs = np.random.RandomState(7)
    a = np.abs(rs.normal(0, 0.3, 60))
    fam = [f"f{i % 7}" for i in range(60)]
    for lv in (0.5, 0.8, 0.9):
        mine, ref = V.cv_coverage_eval(a, fam, a, fam, lv, 300), P.cv_coverage(a, fam, lv, 300)
        assert (mine["n"], mine["n_families"], mine["n_covered"], mine["share"], mine["ci"]) == (ref["n"], ref["n_families"], ref["n_covered"], ref["share"], ref["ci"])


def test_set_populations_modes():
    r = [{"mass_ok": 0, "mass_suspect": 1}, {"mass_ok": 1, "mass_suspect": 1}, {"mass_ok": 1, "mass_suspect": 0}]
    V.set_populations(r, "v2")
    assert [(x["pop_mass"], x["pop_kcal"]) for x in r] == [(False, False), (True, False), (True, True)]
    V.set_populations(r, "v1")
    assert all(x["pop_mass"] and x["pop_kcal"] for x in r)
    with pytest.raises(ValueError):
        V.set_populations(r, "v3")


# ============================================================================================================================== stage K7b: names and the function of version 2
def mkrow(cat, name, d_shrunk=0.9, d_row=0.8, n=3):
    return {"category": cat, "name": name, "n": n, "d_row": d_row, "d_s": 0.7, "m": 0.1, "w": 0.7, "d_shrunk": d_shrunk}


def mktab(*specs):
    """A table {norm(name): row} from (category, name[, d_shrunk]) tuples."""
    rows = {}
    for s in specs:
        rows[P.norm_name(s[1])] = mkrow(s[0], s[1], *s[2:])
    return {"version": "test table", "rows": rows}


ALL_STEPS = ("a", "b", "c")


def test_describing_words_are_exactly_the_list_of_amendment_a4_and_form_words_are_not_in_it():
    assert V.DESCRIBING_WORDS == ("raw", "fresh", "ripe", "whole", "plain", "cooked", "baked", "roasted", "grilled", "boiled", "steamed", "small", "medium", "large", "red", "green",
                                  "yellow", "white", "brown", "golden", "purple")
    assert len(set(V.DESCRIBING_WORDS)) == 21
    assert set(V.FORM_WORDS) == {"slice", "sliced", "diced", "chopped", "shredded", "mashed", "piece", "chunk", "floret", "half", "wedge", "strip", "fried", "dried", "juice"}
    assert not set(V.FORM_WORDS) & set(V.DESCRIBING_WORDS)
    assert V.STEPS_ALL == ("a", "b", "c") and set(V.STEPS_IN_FORCE) <= set(V.STEPS_ALL) and V.STEPS_IN_FORCE[0] == "a"


def test_step_a_is_equality_of_the_normalised_strings_and_stops_there():
    t = mktab(("Apple", "apple"), ("Chicken_breast", "chicken breast"), ("Green_Bean", "green bean"), ("Sweet Potato", "sweet potato"))
    for name, cat in (("Apples", "Apple"), ("chicken_breast", "Chicken_breast"), ("Green Beans", "Green_Bean"), ("SWEET-POTATO", "Sweet Potato")):
        row, step = V.resolve_row(name, t, steps=("a",))
        assert step == "a" and row["category"] == cat
        assert V.resolve_row(name, t, steps=ALL_STEPS)[1] == "a"                                  # (a) comes first whatever else is in force
    assert V.resolve_row("apple pie", t, steps=("a",)) == (None, None)
    assert V.resolve_row("potato", t, steps=ALL_STEPS) == (None, None)                             # a part of a row's name is not enough


def test_step_b_alias_by_normalised_strings_priority_and_missing_target():
    t = mktab(("Yeast_bread", "yeast bread"), ("Apple", "apple"), ("Pork_Chop", "pork chop"), ("Chicken_breast", "chicken breast"))
    row, step = V.resolve_row("Bread Slices", t, aliases={"bread slice": "Yeast_bread"})             # both sides normalised: the plural is cut, '_' is a space
    assert step == "b" and row["category"] == "Yeast_bread"
    assert V.resolve_row("x food", t, aliases=[("X Food", "unknown food")]) == (None, None)       # the target has no row: step (b) does not apply
    assert V.resolve_row("apple", t, aliases={"apple": "pork chop"})[1] == "a"                      # (a) before (b)
    row, step = V.resolve_row("grilled chicken breast", t, aliases={"Grilled Chicken Breast": "pork chop"})
    assert (step, row["category"]) == ("b", "Pork_Chop")                                            # (b) before (c)
    assert V.resolve_row("grilled chicken breast", t)[1] == ("c" if "c" in V.STEPS_IN_FORCE else None)        # the default steps are the ones in force
    assert V.resolve_row("grilled chicken breast", t, steps=ALL_STEPS)[1] == "c"
    assert V.resolve_row("Bread Slices", t, aliases={"bread slice": "Yeast_bread"}, steps=("a", "c")) == (None, None)       # (b) switched off
    with pytest.raises(ValueError):
        V.resolve_row("x", t, aliases=[("x", "apple"), ("X ", "pork chop")])                         # one alias, two rows
    with pytest.raises(ValueError):
        V.resolve_row("x", t, steps=("a", "z"))


def test_step_c_describing_words(monkeypatch):
    monkeypatch.setattr(V, "shipped_kind", lambda n: "k")                                          # the guard is tested on its own below
    t = mktab(("Chicken_breast", "chicken breast"), ("Tomato", "tomato"), ("Sweet Potato", "sweet potato"), ("Green_Bean", "green bean"), ("Bell Pepper", "bell pepper"))
    cases = {"grilled chicken breast": "Chicken_breast", "Roasted Sweet Potatoes": "Sweet Potato", "grilled tomato": "Tomato", "fresh green beans": "Green_Bean",
             "raw red bell pepper": "Bell Pepper", "large ripe tomato": "Tomato", "cooked chicken breasts": "Chicken_breast"}
    for name, cat in cases.items():
        row, step = V.resolve_row(name, t, steps=ALL_STEPS)
        assert step == "c" and row["category"] == cat, name
    for name in ("tomato soup", "stuffed tomato", "grilled chicken", "potato", "pepper", "grilled eggplant", "red", "raw"):
        assert V.resolve_row(name, t, steps=ALL_STEPS) == (None, None), name                        # an extra word that is not a describing word, or a word of the row missing
    tr = V.resolve_trace("grilled chicken breast", t, steps=("a", "b"))
    assert tr["step"] is None and tr["candidate"] is None                                           # (c) switched off


def test_step_c_most_words_wins_and_a_tie_gives_no_row(monkeypatch):
    monkeypatch.setattr(V, "shipped_kind", lambda n: "k")
    t = mktab(("Green_Bean", "green bean"), ("Bean", "bean"))
    row, step = V.resolve_row("fresh green beans", t, steps=ALL_STEPS)                              # both rows match, the one with two words is taken
    assert (step, row["category"]) == ("c", "Green_Bean")
    assert V.resolve_trace("fresh green beans", t, steps=ALL_STEPS)["n_matching_rows"] == 2
    row, step = V.resolve_row("fresh bean", t, steps=ALL_STEPS)
    assert (step, row["category"]) == ("c", "Bean")
    t2 = mktab(("Red_Onion", "red onion"), ("Green_Onion", "green onion"), ("Onion", "onion"))
    tr = V.resolve_trace("red green onion", t2, steps=ALL_STEPS)                                    # two rows with two words each: a tie, even though a row with one word also matches
    assert tr["step"] is None and tr["tie"] and tr["n_matching_rows"] == 3 and V.resolve_row("red green onion", t2, steps=ALL_STEPS) == (None, None)
    assert V.resolve_row("red onion", t2, steps=ALL_STEPS)[1] == "a"
    row, step = V.resolve_row("yellow onion", t2, steps=ALL_STEPS)
    assert (step, row["category"]) == ("c", "Onion")


def test_guard_blocks_a_row_of_another_shipped_kind_for_b_and_c(monkeypatch):
    kinds = {"grilled tomato": "pile", "tomato": "single", "jelly": "liquid", "peach": "single", "whole peach": "single"}
    monkeypatch.setattr(V, "shipped_kind", lambda n: kinds.get(n, "single"))
    t = mktab(("Tomato", "tomato"), ("Peach", "peach"))
    tr = V.resolve_trace("grilled tomato", t, steps=ALL_STEPS)
    assert tr["step"] is None and tr["blocked"] and tr["blocked_step"] == "c" and tr["candidate_key"] == "tomato" and (tr["kind"], tr["row_kind"]) == ("pile", "single")
    assert V.resolve_row("grilled tomato", t, steps=ALL_STEPS) == (None, None)                      # no row, and no later step is tried
    tr = V.resolve_trace("jelly", t, aliases={"jelly": "peach"}, steps=ALL_STEPS)
    assert tr["step"] is None and tr["blocked"] and tr["blocked_step"] == "b"
    assert V.resolve_row("whole peach", t, steps=ALL_STEPS)[1] == "c"                               # same kind: the row is used
    assert V.resolve_row("tomato", t, steps=ALL_STEPS)[1] == "a" and not V.resolve_trace("tomato", t, steps=ALL_STEPS)["blocked"]       # the guard is for (b) and (c) only


def test_words_that_change_the_form_are_not_describing_words(monkeypatch):
    monkeypatch.setattr(V, "shipped_kind", lambda n: "k")
    t = mktab(("Tomato", "tomato"), ("Cucumber", "cucumber"))
    for w in V.FORM_WORDS:
        assert w not in V.DESCRIBING_WORDS
        for name in (f"{w} tomato", f"tomato {w}", f"{w} cucumber"):
            assert V.resolve_row(name, t, steps=ALL_STEPS) == (None, None), name
    assert V.resolve_row("sliced cucumber", t, steps=ALL_STEPS) == (None, None) and V.resolve_row("fried tomato", t, steps=ALL_STEPS) == (None, None)


def test_the_kind_helper_is_the_kind_of_the_frozen_shipped_call():
    for n in ("apple", "grilled chicken breast", "tomato slice", "food", "bread roll", "cucumber sliced"):
        assert V.shipped_kind(n) == T.price_true_volume(n, 100.0)["kind"]


def test_price_v2_takes_the_density_from_the_row_and_the_kcal_from_the_name_as_given():
    t = mktab(("Sweet Potato", "sweet potato", 1.2, 1.1))
    name = "roasted sweet potato"
    assert V.shipped_kind(name) == V.shipped_kind("sweet potato")                                   # the guard passes for this pair of real names
    res = V.price_v2(name, 200.0, t, steps=ALL_STEPS)
    assert res["resolve_step"] == "c" and res["row_name"] == "sweet potato" and res["density_source"] == "row" and res["row_category"] == "Sweet Potato"
    assert res["mass_g"] == pytest.approx(200.0 * 1.2) and res["density_g_ml"] == pytest.approx(1.2) and res["row_n"] == 3
    given, row_name = E100.lookup(name, "E1"), E100.lookup("sweet potato", "E1")
    assert given["kcal"] != row_name["kcal"], "the test needs two names whose lookups differ"        # under E1 these two names have different kcal per 100 g
    assert res["kcal100_e1"] == given["kcal"] and res["kcal_e1"] == pytest.approx(res["mass_g"] * given["kcal"] / 100.0)     # the name AS GIVEN, never the row's name
    assert res["kcal100_e0"] == E100.lookup(name, "E0")["kcal"] and res["kcal_e0"] == pytest.approx(res["mass_g"] * res["kcal100_e0"] / 100.0)
    assert V.price_v2(name, 200.0, t, mode="d", steps=ALL_STEPS)["mass_g"] == pytest.approx(200.0 * 1.1)
    s = V.price_v2(name, 200.0, t, mode="s", steps=ALL_STEPS)                                        # mode s: the shipped rule even when the name has a row
    assert s["density_source"] == "shipped rule" and s["mass_g"] == T.price_true_volume(name, 200.0)["mass_ship"]
    with pytest.raises(ValueError):
        V.price_v2(name, 200.0, t, mode="x")
    with pytest.raises(ValueError):
        V.price_v2(name, -1.0, t)


def test_a_name_without_a_row_is_priced_by_the_shipped_rule():
    t = mktab(("Chicken_breast", "chicken breast", 1.2))
    res = V.price_v2("food", 150.0, t, steps=ALL_STEPS)
    ref = P.price("food", 150.0, t)
    assert res["resolve_step"] is None and res["row_name"] is None and res["density_source"] == "shipped rule" and res["mass_g"] == ref["mass_g"] == res["shipped_mass_g"]


def test_exact_match_gives_the_numbers_of_the_version_1_function():
    t = mktab(("Apple", "apple", 0.85, 0.84), ("Carrot", "carrot", 0.95, 0.9), ("Chicken_breast", "chicken breast", 1.2, 1.1))
    extra = {"resolve_step", "row_name"}
    for name in ("apple", "Apples", "chicken_breast", "carrot", "broccoli", "food"):
        for mode in P.MODES:
            a, b = V.price_v2(name, 123.0, t, mode=mode, steps=ALL_STEPS), P.price(name, 123.0, t, mode=mode)
            assert {k: v for k, v in a.items() if k not in extra} == b, (name, mode)
            assert a["resolve_step"] == ("a" if P.norm_name(name) in t["rows"] else None)           # (mode s ignores the row, the step is still 'a')


def test_names_of_test_categories_are_priced_inside_the_sanctioned_lift_only():
    t = mktab(("Avocado", "avocado", 0.9))
    with pytest.raises(ValueError):
        V.price_v2("avocado", 100.0, t)                                                             # the guard of the earlier stages refuses before any lookup
    with V.guards_lifted(H.validate_freeze()):
        res = V.price_v2("avocado", 100.0, t)
        assert res["resolve_step"] == "a" and res["mass_g"] == pytest.approx(90.0)
    with pytest.raises(ValueError):
        V.price_v2("avocado", 100.0, t)                                                             # restored on exit


def test_price_rows_version_1_and_version_2_fields_and_ranges():
    t = mktab(("Chicken_breast", "chicken breast", 1.2, 1.1))
    hw = {"half_widths": {"mass|row": {"h": 0.1}, "mass|shipped rule": {"h": 0.3}}}
    rows = [{"name": "grilled chicken breast", "volume_ml": "200", "id": "x1"}, {"name": "food", "volume_ml": "150", "id": "x2"}]
    p2 = V.price_rows(rows, 2, t, hw, steps=ALL_STEPS)
    assert [p["resolve_step"] for p in p2] == ["c", ""] and [p["density_source"] for p in p2] == ["row", "shipped rule"]
    assert float(p2[0]["mass_lo"]) == pytest.approx(240.0 * math.exp(-0.1)) and float(p2[0]["mass_hi"]) == pytest.approx(240.0 * math.exp(0.1))
    assert float(p2[1]["mass_hi"]) == pytest.approx(float(p2[1]["mass_g"]) * math.exp(0.3)) and p2[0]["version"].startswith("version 2")
    p1 = V.price_rows(rows, 1, t, hw)
    assert [p["resolve_step"] for p in p1] == ["", ""] and p1[0]["density_source"] == "shipped rule" and p1[0]["version"] == V.V1_LABEL
    assert set(p1[0]) == set(V.OUT_COLS)
    with pytest.raises(ValueError, match="row 2"):
        V.price_rows([rows[0], {"name": "apple", "volume_ml": "-5"}], 2, t, hw)
    with pytest.raises(ValueError, match="row 1"):
        V.price_rows([{"name": " ", "volume_ml": "5"}], 2, t, hw)


def test_price_csv_version_1_passes_columns_through_is_deterministic_and_refuses_clashes(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("id,name,volume_ml,note\nr1,apple,240.5,keep me\nr2,Broccoli,300,\"a, b\"\nr3,food,100,\n")
    out1, out2 = tmp_path / "o1.csv", tmp_path / "o2.csv"
    info = V.price_csv(src, out1, 1)
    V.price_csv(src, out2, 1)
    assert out1.read_bytes() == out2.read_bytes() and info["rows"] == 3
    rows = list(csv.DictReader(out1.read_text().splitlines()))
    assert [r["id"] for r in rows] == ["r1", "r2", "r3"] and rows[1]["note"] == "a, b" and rows[0]["note"] == "keep me"
    assert list(rows[0])[:4] == ["id", "name", "volume_ml", "note"] and list(rows[0])[4:] == V.OUT_COLS
    ref = P.price("apple", 240.5, json.loads(H.TABLE_JSON.read_text()))
    assert float(rows[0]["mass_g"]) == ref["mass_g"] and rows[0]["density_source"] == "row" and rows[0]["resolve_step"] == "a" and rows[2]["density_source"] == "shipped rule"
    assert rows[0]["version"] == V.V1_LABEL and rows[0]["row_category"] == ref["row_category"] and int(rows[0]["row_n"]) == ref["row_n"]
    bad = tmp_path / "clash.csv"
    bad.write_text("name,volume_ml,mass_g\napple,100,5\n")
    with pytest.raises(ValueError, match="mass_g"):
        V.price_csv(bad, tmp_path / "o3.csv", 1)
    nocol = tmp_path / "nocol.csv"
    nocol.write_text("name,vol\napple,100\n")
    with pytest.raises(ValueError, match="volume_ml"):
        V.price_csv(nocol, tmp_path / "o4.csv", 1)
    al = tmp_path / "al.csv"
    al.write_text("alias,row_name\nx,apple\n")
    with pytest.raises(ValueError, match="version 1"):
        V.price_csv(src, tmp_path / "o5.csv", 1, aliases_path=al)
    assert not (tmp_path / "o3.csv").exists() and not (tmp_path / "o5.csv").exists()               # a refusal writes nothing


def fake_v2_root(tmp_path):
    files = {}
    for rel in V.V2_REQUIRED + ("results/par_kcal/v2/extra.txt",):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"content of {rel}\n")
        files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    rec = {"files": files, "describing_words": list(V.DESCRIBING_WORDS), "steps_in_force": list(V.STEPS_IN_FORCE)}
    fp = tmp_path / "results" / "par_kcal" / "v2" / "FREEZE_V2.json"
    fp.write_text(json.dumps(rec))
    return fp, rec


def test_verify_v2_checks_every_hash_the_required_files_the_words_and_the_steps(tmp_path):
    fp, rec = fake_v2_root(tmp_path)
    assert V.verify_v2(fp, tmp_path)["files"] == len(V.V2_REQUIRED) + 1
    target = tmp_path / "results/par_kcal/v2/extra.txt"
    target.write_text("changed\n")
    with pytest.raises(H.FreezeError, match="extra.txt"):
        V.verify_v2(fp, tmp_path)
    target.write_text("content of results/par_kcal/v2/extra.txt\n")
    V.verify_v2(fp, tmp_path)
    (tmp_path / "pipeline/eval/par_kcal_v2.py").unlink()
    with pytest.raises(H.FreezeError, match="missing"):
        V.verify_v2(fp, tmp_path)
    fp, rec = fake_v2_root(tmp_path)
    for key, val, text in (("describing_words", rec["describing_words"][:-1], "describing"), ("steps_in_force", ["a"] if V.STEPS_IN_FORCE != ("a",) else ["a", "b"], "steps")):
        fp.write_text(json.dumps(dict(rec, **{key: val})))
        with pytest.raises(H.FreezeError, match=text):
            V.verify_v2(fp, tmp_path)
    fp.write_text(json.dumps(dict(rec, files={k: v for k, v in rec["files"].items() if not k.endswith("table.json")})))
    with pytest.raises(H.FreezeError, match="required"):
        V.verify_v2(fp, tmp_path)
    with pytest.raises(H.FreezeError, match="not frozen"):
        V.verify_v2(tmp_path / "nowhere.json", tmp_path)


def test_load_resid_v2_populations_and_the_convolved_half_width(tmp_path):
    p = tmp_path / "resid.csv"
    p.write_text("id,mass_ok,mass_suspect,r_mass_seen_dsh,r_kcal_e0_seen_dsh\n"
                 "a,1,0,0.1,0.2\nb,0,1,0.5,0.6\nc,1,1,-0.3,0.7\nd,1,0,,\ne,0,0,0.9,-0.4\n")
    r = V.load_resid_v2(p)
    assert sorted(r["r_mass_seen_dsh"]) == [-0.3, 0.1] and sorted(r["r_kcal_e0_seen_dsh"]) == [-0.4, 0.2]    # mass: mass_ok = 1; kcal: mass_suspect = 0; empty cells left out
    hw = {"half_widths": {"mass|row": {"residual_column": "r_mass_seen_dsh"}}}
    L = np.array([0.0, 0.1, -0.2])
    volerr = {("C1", "ip", "gt"): L}
    want = P.halfwidth(np.abs(L[:, None] + r["r_mass_seen_dsh"][None, :]).ravel(), 0.8)
    assert V.conv_h_v2(hw, r, volerr, "ip", "mass", "row") == want
    assert V.conv_h_v2(hw, r, {("C1", "ip", "gt"): np.array([0.0])}, "ip", "mass", "row") == P.halfwidth(np.abs(r["r_mass_seen_dsh"]), 0.8)


def test_steps_in_force_are_the_outcome_of_the_rule_of_the_freeze_text():
    rule = json.loads((T.ROOT / "results" / "par_kcal" / "k7" / "b_names_rule.json").read_text())
    assert list(V.STEPS_IN_FORCE) == rule["steps_in_force"]
    assert rule["step_c_removed"] == (rule["c_to_row_of_another_category_items"] > rule["c_to_row_of_true_category_items"]) == ("c" not in V.STEPS_IN_FORCE)


def test_price_csv_version_2_is_refused_when_the_freeze_check_fails(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise H.FreezeError("a hash differs")
    monkeypatch.setattr(V, "verify_v2", boom)
    src, out = tmp_path / "in.csv", tmp_path / "out.csv"
    src.write_text("name,volume_ml\napple,100\n")
    with pytest.raises(H.FreezeError):
        V.price_csv(src, out, 2)
    assert not out.exists()
