"""Tests of pipeline/eval/par_kcal_price.py (stage K3 of track PAR/kcal): the candidate re-pricing function (table, modes, the three guards), the half-width helpers
and the coverage of the half-width taken from the other families.  Real-universe tests use only the sanctioned loader (par_kcal_est.build_universe) and the K0a /
K1 result files of development objects."""
import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

from eval import par_kcal_est as E
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

K0A_ROWS = T.ROOT / "results" / "par_kcal" / "k0a" / "rows.csv"
K1_ALLDATA = T.ROOT / "results" / "par_kcal" / "k1" / "table_alldata.json"


def mk(i, cat, name, fam, d_true, d_eff, vol=100.0, susp=0):
    return dict(id=i, category=cat, family=fam, name=name, kind="pieces", grp="5", mass_suspect=susp, d_true=d_true, d_eff=d_eff, C0=1.0, C0o=None, W_dens=None,
                match_method="exact", volume_ml=vol, mass_g=d_true * vol, mass_ship=d_eff * vol)


@pytest.fixture(scope="module")
def uni():
    u, objs = E.build_universe(verbose=False)
    return objs, [o for o in objs if not o["mass_suspect"]]


@pytest.fixture(scope="module")
def table_all(uni):
    return P.build_table(uni[1])


@pytest.fixture(scope="module")
def k0a():
    with open(K0A_ROWS, newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


# ------------------------------------------------------------------------------------------------------------------------------ the table
def test_alldata_table_equals_the_k1_table_row_by_row(table_all):
    d = json.loads(K1_ALLDATA.read_text())["dsh"]["S"]
    assert len(table_all["rows"]) == len(d["rows"]) == 36
    assert table_all["t2"] == pytest.approx(d["t2"], rel=1e-12) and table_all["s2"] == pytest.approx(d["s2"], rel=1e-12)
    for r in d["rows"]:
        t = table_all["rows"][P.norm_name(r["name"])]
        assert (t["category"], t["name"], t["n"]) == (r["category"], r["name"], r["n"])
        for a, b in (("d_row", "gm_true_density"), ("d_s", "X_density"), ("m", "m_ln_true_over_X"), ("w", "w"), ("d_shrunk", "shrunk_density")):
            assert t[a] == pytest.approx(r[b], rel=1e-12, abs=1e-15)
    assert set(table_all["rows"]["apple"]) == set(P.ROW_FIELDS)
    json.dumps(table_all)                                                                  # plain, serialisable


def test_hand_computed_table_from_three_made_up_objects():
    objs = [mk("a1", "CatA", "apple pie", "famA", 0.55, 0.5), mk("a2", "CatA", "apple pie", "famA", 0.60, 0.5), mk("b1", "CatB", "plain rice", "famB", 0.90, 1.0)]
    tab = P.build_table(objs)
    yA, yB = [math.log(0.55 / 0.5), math.log(0.60 / 0.5)], [math.log(0.9 / 1.0)]      # ln(true / S) per object; one-way random effects by hand
    SA, QA, SB = sum(yA), sum(y * y for y in yA), yB[0]
    N, k, Tt = 3, 2, SA + SB
    ssw = (QA - SA ** 2 / 2) + (SB ** 2 - SB ** 2 / 1)
    ssb = SA ** 2 / 2 + SB ** 2 / 1 - Tt ** 2 / N
    n0 = (N - (2 ** 2 + 1 ** 2) / N) / (k - 1)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    t2, s2 = max(0.0, (msb - msw) / n0), msw
    assert t2 > 0 and s2 > 0
    assert tab["t2"] == pytest.approx(t2, rel=1e-12) and tab["s2"] == pytest.approx(s2, rel=1e-12)
    a, b = tab["rows"]["apple pie"], tab["rows"]["plain rice"]
    wa, wb = 2 * t2 / (2 * t2 + s2), 1 * t2 / (1 * t2 + s2)
    assert 0 < wb < wa < 1
    assert (a["n"], b["n"]) == (2, 1)
    assert a["d_row"] == pytest.approx(math.sqrt(0.55 * 0.60), rel=1e-12) and b["d_row"] == pytest.approx(0.9, rel=1e-12)
    assert a["d_s"] == 0.5 and b["d_s"] == 1.0
    assert a["m"] == pytest.approx(SA / 2, rel=1e-12) and b["m"] == pytest.approx(SB, rel=1e-12)
    assert a["w"] == pytest.approx(wa, rel=1e-12) and b["w"] == pytest.approx(wb, rel=1e-12)
    assert a["d_shrunk"] == pytest.approx(0.5 * math.exp(wa * SA / 2), rel=1e-12) and b["d_shrunk"] == pytest.approx(1.0 * math.exp(wb * SB), rel=1e-12)
    res = P.price_modes("apple pie", 200.0, tab)                                             # the reported volume times the table density, whatever S says
    assert res["dsh"]["mass_g"] == pytest.approx(200.0 * a["d_shrunk"], rel=1e-12) and res["d"]["mass_g"] == pytest.approx(200.0 * a["d_row"], rel=1e-12)
    assert res["s"]["mass_g"] == T.price_true_volume("apple pie", 200.0)["mass_ship"]
    assert (res["dsh"]["density_source"], res["dsh"]["row_n"], res["s"]["density_source"]) == ("row", 2, "shipped rule")


def test_build_table_guards_and_inputs_untouched():
    objs = [mk("a1", "CatA", "apple pie", "famA", 0.55, 0.5), mk("a2", "CatA", "apple pie", "famA", 0.60, 0.5), mk("b1", "CatB", "plain rice", "famB", 0.90, 1.0)]
    before = json.dumps(objs, sort_keys=True)
    P.build_table(objs, exclude_ids=["a1"])
    assert json.dumps(objs, sort_keys=True) == before
    with pytest.raises(ValueError):
        P.build_table(objs + [mk("s1", "CatC", "salad", "famC", 0.4, 0.4, susp=1)])
    with pytest.raises(ValueError):
        P.build_table(objs + [mk("a1", "CatA", "apple pie", "famA", 0.5, 0.5)])
    t = P.build_table(objs, exclude_ids=["a1", "a2", "b1"])
    assert t["rows"] == {} and t["t2"] is None and t["n_objects"] == 0
    only_b = P.build_table(objs, exclude_ids=["a1", "a2"])                                  # one category, no variance components: w = 0, the row is S
    assert only_b["t2"] is None and only_b["rows"]["plain rice"]["w"] == 0.0 and only_b["rows"]["plain rice"]["d_shrunk"] == 1.0


def test_exclude_ids_acts_on_its_category_and_on_the_variance_components_only(uni, table_all):
    _, prim = uni
    victim = next(o for o in prim if o["category"] == "Apple")
    tx = P.build_table(prim, exclude_ids=[victim["id"]])
    assert victim["id"] not in tx["object_ids"] and tx["excluded_ids"] == [victim["id"]] and tx["n_objects"] == len(prim) - 1
    kv = P.norm_name(victim["name"])
    mates = [o for o in prim if o["category"] == "Apple" and o["id"] != victim["id"]]
    assert tx["rows"][kv]["n"] == table_all["rows"][kv]["n"] - 1 == len(mates)
    assert tx["rows"][kv]["d_row"] == pytest.approx(math.exp(sum(math.log(o["d_true"]) for o in mates) / len(mates)), rel=1e-12)
    assert (tx["t2"], tx["s2"]) != (table_all["t2"], table_all["s2"])
    for key, row in tx["rows"].items():
        if key == kv:
            continue
        base = table_all["rows"][key]
        assert all(row[f] == base[f] for f in ("category", "name", "n", "d_row", "d_s", "m"))        # a category's own fields depend on its own objects only
        assert row["w"] == pytest.approx(row["n"] * tx["t2"] / (row["n"] * tx["t2"] + tx["s2"]), rel=1e-12)
        assert row["d_shrunk"] == pytest.approx(row["d_s"] * math.exp(row["w"] * row["m"]), rel=1e-12)


# ------------------------------------------------------------------------------------------------------------------------------ pricing
def test_mode_s_is_the_k0a_shipped_mass_for_every_development_object(uni, table_all, k0a):
    objs, _ = uni
    assert len(objs) == len(k0a) == 184
    for o in objs:
        r = P.price(o["name"], o["volume_ml"], table_all, "s")
        assert r["mass_g"] == pytest.approx(float(k0a[o["id"]]["mass_ship"]), rel=1e-12)
        assert r["density_source"] == "shipped rule" and r["row_n"] is None and r["shipped_mass_g"] == r["mass_g"]


def test_kcal_e0_is_mass_times_the_k0a_lookup_value(uni, table_all, k0a):
    objs, _ = uni
    for o in objs:
        k100 = float(k0a[o["id"]]["nutr_kcal100"])
        for mode, r in P.price_modes(o["name"], o["volume_ml"], table_all).items():
            assert r["kcal100_e0"] == pytest.approx(k100, rel=1e-12)
            assert r["kcal_e0"] == pytest.approx(r["mass_g"] * k100 / 100.0, rel=1e-12)
            assert r["kcal_e1"] == pytest.approx(r["mass_g"] * r["kcal100_e1"] / 100.0, rel=1e-12)
    r = P.price("apple", 100.0, table_all)
    assert r["kcal100_e0_source"].startswith(("local", "fndds")) and r["kcal100_e1_source"].startswith("fndds")


def test_a_name_without_a_row_is_priced_by_s_in_every_mode(uni, table_all):
    for name in ("zucchini bread", "dragon fruit", "food"):
        assert P.norm_name(name) not in table_all["rows"]
        s = T.price_true_volume(name, 250.0)["mass_ship"]
        for mode, r in P.price_modes(name, 250.0, table_all).items():
            assert r["mass_g"] == s and r["density_source"] == "shipped rule" and r["row_n"] is None and r["row_category"] is None
        assert P.price(name, 250.0, table_all, "dsh")["mass_g"] == s


def test_a_row_is_used_by_exact_normalised_equality_only(uni, table_all):
    d = table_all["rows"]["apple"]
    for spelled in ("apple", "Apple", "APPLES", "apple "):                                  # the frozen normaliser: case, plural and spaces
        assert P.norm_name(spelled) == "apple"
        assert P.price(spelled, 100.0, table_all, "dsh")["mass_g"] == pytest.approx(100.0 * d["d_shrunk"], rel=1e-12)
    for other in ("green apple", "apple pie", "appl"):                                      # no contained word, no fuzzy match: S
        assert P.price(other, 100.0, table_all, "dsh")["density_source"] == "shipped rule"


def test_the_three_modes_with_a_row_and_without_it(uni, table_all):
    objs, prim = uni
    lasagna = [o for o in prim if o["category"] == "Lasagna"]
    assert len(lasagna) == 1
    o = lasagna[0]
    r = table_all["rows"][P.norm_name(o["name"])]
    res = P.price_modes(o["name"], 300.0, table_all)
    assert res["dsh"]["mass_g"] == pytest.approx(300.0 * r["d_shrunk"], rel=1e-12) and res["d"]["mass_g"] == pytest.approx(300.0 * r["d_row"], rel=1e-12)
    assert res["s"]["mass_g"] == T.price_true_volume(o["name"], 300.0)["mass_ship"]
    assert (res["dsh"]["row_n"], res["d"]["row_category"]) == (1, "Lasagna")
    tx = P.build_table(prim, exclude_ids=[o["id"]])                                          # the only object of its category leaves: no row, S in every mode
    s = T.price_true_volume(o["name"], 300.0)["mass_ship"]
    assert all(v["mass_g"] == s and v["density_source"] == "shipped rule" for v in P.price_modes(o["name"], 300.0, tx).values())


def test_new_food_every_mode_equals_s_when_the_family_is_left_out(uni):
    _, prim = uni
    fam = [o for o in prim if o["family"] == "Pizza"]
    assert len(fam) >= 2
    tx = P.build_table(prim, exclude_ids=[o["id"] for o in fam])
    assert P.norm_name(fam[0]["name"]) not in tx["rows"]
    for o in fam:
        res = P.price_modes(o["name"], o["volume_ml"], tx)
        assert res["dsh"]["mass_g"] == res["d"]["mass_g"] == res["s"]["mass_g"] == o["mass_ship"]


def test_guards_test_name_bad_mode_bad_volume(table_all):
    raw = sorted(T.load_guard().raw)[0]
    with pytest.raises(ValueError):
        P.price(raw, 100.0, table_all)
    with pytest.raises(ValueError):
        P.price_modes(raw.lower(), 100.0, table_all)
    with pytest.raises(ValueError):
        P.price("apple", 100.0, table_all, "x")
    for bad in (0.0, -5.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            P.price("apple", bad, table_all)


def test_table_file_roundtrip_and_tamper_check(table_all, tmp_path):
    p, s = tmp_path / "table.json", tmp_path / "table.sha256.txt"
    sha = P.write_table(table_all, p, s)
    assert sha == P.table_sha256(table_all) and s.read_text().split()[0] == sha
    assert P.load_table(p, s) == json.loads(json.dumps(table_all))
    p.write_text(p.read_text().replace("apple", "appl3", 1))
    with pytest.raises(ValueError):
        P.load_table(p, s)
    assert "CANDIDATE" in table_all["version"]


# ------------------------------------------------------------------------------------------------------------------------------ ranges
def test_conformal_index_is_exact_rational_arithmetic():
    assert (P.conformal_index(4), P.conformal_index(9), P.conformal_index(164), P.conformal_index(166)) == (4, 8, 132, 134)
    assert (P.conformal_index(99, 0.9), P.conformal_index(19, 0.5), P.conformal_index(0)) == (90, 10, 1)


def test_halfwidth_is_the_kth_smallest_absolute_residual():
    r = np.arange(1, 10) / 10.0                                                              # n = 9, k = 8
    assert P.halfwidth(r) == pytest.approx(0.8)
    assert P.halfwidth(-r[::-1]) == pytest.approx(0.8)                                       # absolute values are taken inside
    info = P.halfwidth_info(np.array([0.5, -0.1, 0.9, np.nan, 0.3]))
    assert (info["n"], info["k"], info["h"]) == (4, 4, 0.9)                                  # NaN is dropped; n = 4, k = 4
    assert P.halfwidth([0.1, 0.2, 0.3]) == math.inf                                          # k = 4 > n = 3
    lo, hi = P.range_for(100.0, math.log(2.0))
    assert (lo, hi) == pytest.approx((50.0, 200.0))


def test_conv_halfwidth_against_a_brute_force_loop_and_the_degenerate_case():
    rng = np.random.default_rng(3)
    L, R = rng.normal(0, 0.2, 13), rng.normal(0, 0.15, 17)
    pairs = sorted(abs(l + r) for l in L for r in R)
    k = P.conformal_index(len(pairs))
    assert P.conv_halfwidth(L, R) == pairs[k - 1]
    assert P.conv_halfwidth([0.0], R) == P.halfwidth(np.abs(R))
    assert P.conv_halfwidth(L, R, 0.5) < P.conv_halfwidth(L, R, 0.9)                         # no ordering against the stage half-width alone is claimed: errors can cancel


def test_cv_coverage_against_a_brute_force_loop_with_the_same_family_draws():
    rng = np.random.default_rng(11)
    fam = np.repeat(list("ABCDEFGH"), [4, 5, 3, 6, 4, 5, 4, 5])
    a = np.abs(rng.normal(0, 0.3, len(fam)))
    cv = P.cv_coverage(a, fam, 0.8, B=200, seed=5)
    labs = sorted(set(fam))
    cov = {}
    for f in labs:                                                                          # for each family: the (k)-th smallest of the others, applied to its own objects
        oth = sorted(x for x, g in zip(a, fam) if g != f)
        k = math.ceil((len(oth) + 1) * 4 / 5)
        h = oth[k - 1] if k <= len(oth) else math.inf
        cov[f] = [x <= h for x, g in zip(a, fam) if g == f]
    n_cov = sum(sum(v) for v in cov.values())
    assert cv["n"] == len(a) and cv["n_families"] == 8 and cv["n_covered"] == n_cov and cv["share"] == pytest.approx(n_cov / len(a), rel=1e-12)
    draws = np.random.default_rng(5).integers(0, 8, size=(200, 8))
    shares = [sum(sum(cov[labs[j]]) for j in d) / sum(len(cov[labs[j]]) for j in d) for d in draws]
    assert cv["ci"] == pytest.approx([float(np.percentile(shares, 2.5)), float(np.percentile(shares, 97.5))], rel=1e-9)


def test_ranges_of_uses_the_half_width_of_the_density_source():
    hw = {"half_widths": {f"{q}|{s}": {"h": h} for q, h in (("mass", 0.1), ("kcal_e0", 0.2), ("kcal_e1", 0.3)) for s in ("row", "shipped rule")}}
    hw["half_widths"]["mass|shipped rule"]["h"] = 0.5
    res = {"density_source": "shipped rule", "mass_g": 100.0, "kcal_e0": 50.0, "kcal_e1": 60.0}
    out = P.ranges_of(res, hw)
    assert out["mass"]["range"] == pytest.approx([100 * math.exp(-0.5), 100 * math.exp(0.5)]) and out["kcal_e1"]["h"] == 0.3
    assert P.ranges_of(dict(res, density_source="row"), hw)["mass"]["h"] == 0.1 and P.half_width_of(hw, "kcal_e0", "row") == 0.2
