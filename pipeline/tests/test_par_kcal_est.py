"""Tests of pipeline/eval/par_kcal_est.py (stage K1 of track PAR/kcal): composition density, class medians and the 5-family back-off, the two protocols (no leak of the
held-out object or family, suspect objects never train), D and Dsh against closed forms, the paired word, the selection rule, and (real universe) the identity of the
reference lines with K0a."""
import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

from eval import par_kcal_est as E
from eval import par_kcal_truth as T

RHO = E.RHO


def obj(i, cat, d, kind="pieces", grp="5", susp=0, deff=0.5, c0=1.0, match="exact", vol=100.0, w=None, c0o=None, fam=None, name=None):
    return dict(id=i, category=cat, family=fam or cat, name=name or cat.lower(), kind=kind, grp=grp, mass_suspect=susp, d_true=d, d_eff=deff, C0=c0, C0o=c0o, W_dens=w,
                match_method=match, volume_ml=vol, mass_g=d * vol, mass_ship=deff * vol)


def world(n_fam=8, per=2):
    """n_fam families with one name each (distinct d_eff), `per` primary objects each; families 0-5 kind pieces / group 5, the rest single / group 6."""
    objs = []
    for f in range(n_fam):
        base = 0.30 + 0.09 * f
        for j in range(per):
            objs.append(obj(f"o{f}_{j}", f"Cat{f}", base * (1 + 0.05 * (j - 0.5)), kind="pieces" if f < 6 else "single", grp="5" if f < 6 else "6",
                            deff=0.4 + 0.05 * f, c0=0.9 + 0.1 * f))
    return sorted(objs, key=lambda o: o["id"])


def gm(objs):
    return math.exp(sum(math.log(o["d_true"]) for o in objs) / len(objs))


# ---------------------------------------------------------------------------------------------------------- composition density (C0)
def test_composition_density_formula():
    water = E.composition_density(0, 0, 0)
    assert water == pytest.approx(100 / (99 / RHO["water"] + 1 / RHO["ash"]), rel=1e-12)
    assert 0.99 < water < 1.01
    assert E.composition_density(0, 100, 0) == pytest.approx(RHO["fat"], rel=1e-12)                       # no ash, no water left
    p, f, c = 50.0, 25.0, 24.5                                                                              # total 99.5: ash reduced to 0.5, water 0
    assert E.composition_density(p, f, c) == pytest.approx(100 / (p / RHO["protein"] + f / RHO["fat"] + c / RHO["carb"] + 0.5 / RHO["ash"]), rel=1e-12)
    k = 100 / 110                                                                                           # above 100 g in total: scaled, no ash, no water
    assert E.composition_density(60, 30, 20) == pytest.approx(100 / (60 * k / RHO["protein"] + 30 * k / RHO["fat"] + 20 * k / RHO["carb"]), rel=1e-12)
    assert E.composition_density(None, 1, 1) is None and E.composition_density(float("nan"), 1, 1) is None


def test_group_of_uses_name_row_then_fndds_name_code():
    assert E.group_of({"nutr_group": "7", "fndds_name_code": "63000000"}) == "7"
    assert E.group_of({"nutr_group": "NA", "fndds_name_code": "63000000"}) == "6"
    assert E.group_of({"nutr_group": "NA", "fndds_name_code": ""}) is None


def test_mass_at_returns_the_shipped_mass_for_the_shipped_density():
    o = obj("a", "A", 0.7, deff=0.1 + 0.2, vol=3.0)                           # 0.30000000000000004 x 3.0 is not the stored mass_ship bit for bit
    o["mass_ship"] = 0.123456789
    o["d_eff"] = o["mass_ship"] / o["volume_ml"]
    assert E.mass_at(o, o["d_eff"]) == o["mass_ship"]
    assert E.mass_at(o, 0.5) == pytest.approx(0.5 * o["volume_ml"])


# ---------------------------------------------------------------------------------------------------------- fits and the 5-family back-off
def test_k_is_the_median_of_family_geometric_means_and_classes_back_off():
    objs = world()
    fit = E.Fit(objs)
    by = {}
    for o in objs:
        by.setdefault(o["family"], []).append(o)
    gms = {f: gm(v) for f, v in by.items()}
    assert fit.K == pytest.approx(float(np.median(list(gms.values()))), rel=1e-12)
    pieces = [gms[f"Cat{i}"] for i in range(6)]                              # 6 families of kind pieces >= 5: the class median
    assert E.predict("Mk", fit, objs[0]) == pytest.approx(float(np.median(pieces)), rel=1e-12)
    single = next(o for o in objs if o["kind"] == "single")                  # 2 families of kind single < 5: back off to K
    assert E.predict("Mk", fit, single) == fit.K
    assert E.predict("Mg", fit, single) == fit.K                             # group 6 has 2 families
    fit4 = E.Fit([o for o in objs if o["family"] not in ("Cat0", "Cat1")])   # 4 pieces families left: back off
    assert E.predict("Mk", fit4, objs[0]) == fit4.K


def test_ratio_estimators_use_the_median_of_family_ratios_and_the_all_family_back_off():
    objs = world()
    fit = E.Fit(objs)
    by = {}
    for o in objs:
        by.setdefault(o["family"], []).append(o)
    rs = {f: gm(v) / v[0]["d_eff"] for f, v in by.items()}                   # gm_f / S density of the family's name
    rc = {f: gm(v) / v[0]["C0"] for f, v in by.items()}
    assert E.predict("Sg", fit, objs[0]) == pytest.approx(objs[0]["d_eff"] * float(np.median([rs[f"Cat{i}"] for i in range(6)])), rel=1e-12)   # group 5: 6 families
    single = next(o for o in objs if o["kind"] == "single")
    assert E.predict("Sk", fit, single) == pytest.approx(single["d_eff"] * float(np.median(list(rs.values()))), rel=1e-12)                     # < 5: all-family factor
    assert E.predict("C1a", fit, objs[0]) == pytest.approx(objs[0]["C0"] * float(np.median(list(rc.values()))), rel=1e-12)
    assert E.predict("C1k", fit, single) == E.predict("C1a", fit, single)    # back-off to C1a
    c1g = E.predict("C1g", fit, objs[0])
    assert E.predict("Bsc", fit, objs[0]) == pytest.approx(math.sqrt(objs[0]["d_eff"] * c1g), rel=1e-12)
    assert E.predict("Bsm", fit, objs[0]) == pytest.approx(math.sqrt(objs[0]["d_eff"] * E.predict("Mg", fit, objs[0])), rel=1e-12)


def test_gsc_and_w_rules():
    o = obj("a", "A", 0.7, grp="6", w=0.85, match="fuzzy", deff=0.46)
    fit = E.Fit(world())
    assert E.predict("W", fit, o) == 0.85
    o2 = dict(o, W_dens=None)
    assert E.predict("W", fit, o2) == o2["d_eff"]
    assert E.predict("Gsc", fit, dict(o, match_method="exact")) == o["d_eff"]
    assert E.predict("Gsc", fit, dict(o, match_method="synonym")) == o["d_eff"]
    assert E.predict("Gsc", fit, o) == E.predict("C1g", fit, o)


# ---------------------------------------------------------------------------------------------------------- protocols
def test_new_food_excludes_the_family_and_seen_food_only_the_object():
    objs = world(per=3)
    objs.append(obj("zs", "Cat0", 5.0, susp=1, deff=0.4, c0=0.9))             # a suspect object of family Cat0: never trains
    objs.append(obj("zone", "Lone", 0.8, deff=0.7, c0=1.0))                   # a category with one primary object
    objs = sorted(objs, key=lambda o: o["id"])
    new, info_new = E.run_protocol(objs, "NEW", ["K", "S"])
    seen, info_seen = E.run_protocol(objs, "SEEN", ["K", "F", "D(S)", "S"])
    assert info_new["folds"] == len({o["family"] for o in objs}) and info_seen["folds"] == len(objs)
    prim = [o for o in objs if not o["mass_suspect"]]
    for i, o in enumerate(objs):
        others = {}
        for p in prim:
            if p["family"] != o["family"]:
                others.setdefault(p["family"], []).append(p)
        assert new["K"][i] == pytest.approx(float(np.median([gm(v) for v in others.values()])), rel=1e-12)      # NEW: family excluded, suspect never counted
        mates = [p for p in prim if p["category"] == o["category"] and p["id"] != o["id"]]
        if mates:
            assert seen["F"][i] == pytest.approx(sum(m["d_true"] for m in mates) / len(mates), rel=1e-12)
            assert seen["D(S)"][i] == pytest.approx(gm(mates), rel=1e-12)
        else:
            assert seen["F"][i] is None and seen["D(S)"][i] == o["d_eff"]                                           # no mate: F undefined, D falls back to X = S
    assert seen["F"][[o["id"] for o in objs].index("zs")] == pytest.approx(sum(p["d_true"] for p in prim if p["category"] == "Cat0") / 3, rel=1e-12)
    assert E.predict("S", E.Fit(prim), objs[0]) == objs[0]["d_eff"]


def test_a_leak_is_caught_by_the_fold_check():
    objs = world()
    with pytest.raises(AssertionError):
        E._check_fold(objs, [objs[0]], "SEEN")                                # the held-out object is among the training objects
    with pytest.raises(AssertionError):
        E._check_fold([o for o in objs if o["id"] != objs[0]["id"]], [objs[0]], "NEW")      # a member of the held-out family trains
    sus = dict(objs[1], mass_suspect=1)
    with pytest.raises(AssertionError):
        E._check_fold([sus], [objs[3]], "SEEN")                               # a suspect object trains


# ---------------------------------------------------------------------------------------------------------- variance components, D and Dsh
def test_variance_components_match_the_textbook_balanced_example():
    t2, s2 = E.variance_components({"a": [1.0, 2.0, 3.0], "b": [2.0, 3.0, 4.0], "c": [10.0, 11.0, 12.0]})
    assert (t2, s2) == (pytest.approx(24.0), pytest.approx(1.0))
    assert E.variance_components({"a": [1.0], "b": [2.0]}) is None            # no replication: not estimable
    assert E.variance_components({"a": [1.0, 2.0]}) is None                   # one group
    t0, _ = E.variance_components({"a": [1.0, 3.0], "b": [1.0, 3.0]})          # between variance would be negative: not below 0
    assert t0 == 0.0


def test_shrink_weight_formula():
    class Stub:
        def variance(self, X):
            return (24.0, 1.0)
    assert E.shrink_weight(Stub(), "S", 3) == pytest.approx(72.0 / 73.0)
    assert E.shrink_weight(Stub(), "S", 0) == 0.0

    class Stub0:
        def variance(self, X):
            return None
    assert E.shrink_weight(Stub0(), "S", 3) == 0.0


def test_dsh_matches_a_closed_form_on_an_unbalanced_set():
    train = []
    spec = {"A": [0.50, 0.55, 0.60], "B": [0.80, 0.70], "C": [0.30, 0.34, 0.36, 0.33], "D": [1.0, 1.2]}
    for k, (cat, ds) in enumerate(spec.items()):
        for j, d in enumerate(ds):
            train.append(obj(f"{cat}{j}", cat, d, deff=0.45 + 0.1 * k))
    held = obj("A9", "A", 0.58, deff=0.45)
    fit = E.Fit(train)
    groups = {c: [math.log(o["d_true"] / o["d_eff"]) for o in train if o["category"] == c] for c in spec}
    N, k = sum(len(v) for v in groups.values()), len(groups)
    gmean = sum(sum(v) for v in groups.values()) / N
    ssb = sum(len(v) * (sum(v) / len(v) - gmean) ** 2 for v in groups.values())
    ssw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in groups.values())
    n0 = (N - sum(len(v) ** 2 for v in groups.values()) / N) / (k - 1)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    t2, s2 = max(0.0, (msb - msw) / n0), msw
    n = len(groups["A"])
    w = n * t2 / (n * t2 + s2)
    m = sum(groups["A"]) / n
    assert E.predict("Dsh(S)", fit, held) == pytest.approx(0.45 * math.exp(w * m), rel=1e-9)
    assert E.predict("D(S)", fit, held) == pytest.approx(gm([o for o in train if o["category"] == "A"]), rel=1e-12)
    assert 0 < w < 1
    assert E.predict("Dsh(S)", fit, obj("Z", "Nowhere", 0.5, deff=0.77)) == 0.77       # no training object of the category: X


# ---------------------------------------------------------------------------------------------------------- paired word and selection rule
def test_paired_word_cases():
    w = E.paired_word
    assert w(-3.0, [-5.0, -1.0], -2.0) == "BETTER"
    assert w(-3.0, [-5.0, 0.5], -2.0) == "NO RESOLVABLE DIFFERENCE"          # interval touches 0
    assert w(3.0, [1.0, 5.0], 2.0) == "WORSE"
    assert w(3.0, [1.0, 5.0], -2.0) == "DISAGREE"                            # opposite signs: no better or worse word
    assert w(-3.0, [-5.0, -1.0], 0.0) == "NO RESOLVABLE DIFFERENCE"          # the per-object median is not negative
    assert w(0.0, [-1.0, 1.0], 0.0) == "NO RESOLVABLE DIFFERENCE"


def _fake_pairs(words):
    d = {e: {"diff_median": {"point": 0.0, "ci": [0.0, 0.0]}, "median_of_diffs": {"point": 0.0, "ci": [0.0, 0.0]}, "word": "NO RESOLVABLE DIFFERENCE"} for e in E.CANDIDATES}
    for e, word in words.items():
        d[e]["word"] = word
    return d


def test_selection_rule_returns_s_unless_a_candidate_is_better_then_lowest_score_then_fewest_constants():
    score = {e: 20.0 for e in E.CANDIDATES}
    nconst = {e: 3 for e in E.CANDIDATES}
    assert E.apply_rule(_fake_pairs({}), score, nconst)["X"] == "S"
    assert E.apply_rule(_fake_pairs({"K": "WORSE", "Mg": "DISAGREE"}), score, nconst)["X"] == "S"
    score.update(Mg=9.0, Sg=8.0, W=7.0)
    r = E.apply_rule(_fake_pairs({"Mg": "BETTER", "Sg": "BETTER", "W": "DISAGREE"}), score, nconst)
    assert r["X"] == "Sg" and r["better"] == ["Sg", "Mg"] and r["n_candidates_compared"] == len(E.CANDIDATES) == 13
    score["Mg"] = 8.0
    nconst.update(Mg=5, Sg=3)
    assert E.apply_rule(_fake_pairs({"Mg": "BETTER", "Sg": "BETTER"}), score, nconst)["X"] == "Sg"      # equal score: fewer fitted constants


def test_n_constants_counts_classes_with_five_families():
    fit = E.Fit(world())
    assert E.n_constants("S", fit) == E.n_constants("C0", fit) == E.n_constants("W", fit) == 0
    assert E.n_constants("K", fit) == 1 and E.n_constants("Mk", fit) == 2 and E.n_constants("Mg", fit) == 2     # one class of kind and of group reaches 5 families
    assert E.n_constants("Dsh(S)", fit) == 0


# ---------------------------------------------------------------------------------------------------------- source guard (test discipline)
def test_module_never_names_a_test_data_source():
    src = Path(E.__file__).read_text()
    for forbidden in ("pool_v2_index", "SPLIT_v2", "voldial/test", "mf3d/arms", "easy_objects.tsv", ".env.mac", "kcalpath"):
        assert forbidden not in src, forbidden
    assert "load_universe" in src


# ---------------------------------------------------------------------------------------------------------- real universe (development objects only)
@pytest.fixture(scope="module")
def real():
    u, objs = E.build_universe(verbose=False)
    with open(E.K0A_DIR / "rows.csv", newline="") as fh:
        k0 = {r["id"]: r for r in csv.DictReader(fh)}
    return u, objs, k0


def test_real_universe_matches_k0a_rows_and_has_one_name_per_family(real):
    u, objs, k0 = real
    assert {o["id"] for o in objs} == set(k0)
    assert all(float(k0[o["id"]]["mass_ship"]) == o["mass_ship"] for o in objs)
    assert all(math.isclose(float(k0[o["id"]]["d_eff"]), o["d_eff"], rel_tol=1e-15) for o in objs)
    fam_names = {}
    for o in objs:
        fam_names.setdefault(o["family"], set()).add(o["name"])
    assert all(len(v) == 1 for v in fam_names.values())
    test_names = json.loads((T.INPUTS / "test_raw_categories.json").read_text())["test_raw"]
    assert not {o["category"] for o in objs} & set(test_names)             # no TEST category survives in the universe


def test_real_reference_lines_equal_k0a(real):
    u, objs, k0 = real
    new, _ = E.run_protocol(objs, "NEW", ["K", "S", "D(S)", "C0", "W"])
    seen, _ = E.run_protocol(objs, "SEEN", ["F", "S", "C0", "W"])
    for i, o in enumerate(objs):
        r = k0[o["id"]]
        assert new["K"][i] == float(r["K_density"])
        assert (seen["F"][i] is None) == (r["F_density"] == "") and (seen["F"][i] is None or seen["F"][i] == float(r["F_density"]))
        assert new["D(S)"][i] == new["S"][i] == seen["S"][i] == o["d_eff"]
        assert new["C0"][i] == seen["C0"][i] and new["W"][i] == seen["W"][i]


def test_price_with_gives_the_shipped_mass_for_s_and_the_measured_row_for_d(real):
    u, objs, k0 = real
    prim = [o for o in objs if not o["mass_suspect"]]
    fit = E.Fit(prim)
    o = next(x for x in objs if x["category"] == "Apple")
    assert E.price_with("S", fit, o["name"], o["volume_ml"]) == o["mass_ship"]
    mates = [p for p in prim if p["category"] == o["category"]]
    assert E.price_with("D(S)", fit, o["name"], o["volume_ml"], prim_obj=o) == pytest.approx(gm(mates) * o["volume_ml"], rel=1e-12)
    assert E.price_with("K", fit, o["name"], o["volume_ml"]) == pytest.approx(fit.K * o["volume_ml"], rel=1e-12)


def test_smoke_run_writes_every_output_and_the_gates_pass(real, tmp_path):
    gates = E.run(tmp_path, B=100)
    for name in ("pred.csv", "tables.md", "tables.json", "selection.json", "table_alldata.json", "gates.json"):
        assert (tmp_path / name).exists()
    assert gates["all_pass"] is True
    sel = json.loads((tmp_path / "selection.json").read_text())
    assert sel["n_candidates_compared"] == 13 and sel["X"] in ["S"] + E.CANDIDATES
    pred = list(csv.DictReader(open(tmp_path / "pred.csv", newline="")))
    assert {r["protocol"] for r in pred} == {"NEW", "SEEN"}
    assert {r["mass_suspect"] for r in pred} == {"0", "1"}
