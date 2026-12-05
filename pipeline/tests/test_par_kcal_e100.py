"""Tests of pipeline/eval/par_kcal_e100.py (stage K2 of track PAR/kcal): the word rule, the paired family bootstrap against brute force, cells on tiny synthetic
input, the TEST-name guard of the lookups, the three lookups against direct calls of the frozen functions (development names only), the E0 identity with the K0a
rows, the class table, the between-table and Atwater statistics, the mechanical selection."""
import math
import os
import statistics

import numpy as np
import pytest

from eval import par_kcal_e100 as E
from eval import par_kcal_truth as T

DEV_NAMES = ["apple", "broccoli", "kiwi", "doughnut", "omelet", "tomato slice", "salmon grill", "cookies"]      # names of the development universe (K0a rows)


def _have_data():
    return (T.ROOT / "data/fndds/fndds_2019_2020_per100g.csv").exists() and (T.ROOT / "data/nutrition_local.csv").exists()


needs_data = pytest.mark.skipif(not _have_data(), reason="nutrition tables (gitignored data/) not present in this checkout")


# ------------------------------------------------------------------------------------------------------- word rule
def test_word_rule():
    assert E.word(-5.0, [-9.0, -1.0], -2.0) == "BETTER"
    assert E.word(5.0, [1.0, 9.0], 2.0) == "WORSE"
    assert E.word(-5.0, [-9.0, -1.0], 0.0) == "NO RESOLVABLE DIFFERENCE"          # the median of the per-object differences is not negative
    assert E.word(-5.0, [-9.0, 2.0], -1.0) == "NO RESOLVABLE DIFFERENCE"          # the interval reaches 0
    assert E.word(5.0, [-1.0, 9.0], 2.0) == "NO RESOLVABLE DIFFERENCE"
    assert E.word(-5.0, [-9.0, -1.0], 3.0) == "DISAGREE"                           # opposite signs of the two point estimates
    assert E.word(5.0, [1.0, 9.0], -3.0) == "DISAGREE"
    assert E.word(0.0, [0.0, 0.0], 0.0) == "NO RESOLVABLE DIFFERENCE"


# ------------------------------------------------------------------------------------------ paired bootstrap, brute force
def test_paired_intervals_equal_brute_force_on_the_same_draws():
    rng = np.random.default_rng(7)
    sizes = [3, 2, 4, 1, 3, 2, 5]
    fam = [f"f{i}" for i, n in enumerate(sizes) for _ in range(n)]
    n = len(fam)
    ape_x, ape_0 = np.round(rng.uniform(0, 30, n), 3), np.round(rng.uniform(0, 30, n), 3)
    ape_0[:4] = ape_x[:4]
    inv, F = T._factorize(fam)
    counts = T._draw_counts(F, 300, 20261205)
    got = E.paired(ape_x, ape_0, ape_x, ape_0, inv, counts)             # predictions stand in for themselves: n_same_value counts equal entries
    dm, md = [], []
    for b in range(counts.shape[0]):
        idx = np.concatenate([np.where(inv == f)[0].repeat(counts[b, f]) for f in range(F)])
        dm.append(np.median(ape_x[idx]) - np.median(ape_0[idx]))
        md.append(np.median((ape_x - ape_0)[idx]))
    assert got["diff_of_medians"]["ci"] == pytest.approx([np.percentile(dm, 2.5), np.percentile(dm, 97.5)], abs=1e-9)
    assert got["median_of_differences"]["ci"] == pytest.approx([np.percentile(md, 2.5), np.percentile(md, 97.5)], abs=1e-9)
    assert got["diff_of_medians"]["point"] == pytest.approx(np.median(ape_x) - np.median(ape_0))
    assert got["median_of_differences"]["point"] == pytest.approx(np.median(ape_x - ape_0))
    assert got["n_same_value"] == int(np.sum(ape_x == ape_0))


# ------------------------------------------------------------------------------------------------------------- cells
def _row(fam, own, e0, e1, e2, susp=0, src="fndds", group="5", easy_cat=0, easy_obj=0):
    return {"id": f"{fam}-{own}-{susp}-{e0}", "family": fam, "kcal100_own": own, "mass_suspect": susp, "e0_kcal100": e0, "e1_kcal100": e1, "e2_kcal100": e2,
            "o_kcal100": own, "oall_kcal100": own, "e0_table": src, "food_group": group, "easy_dev_cat": easy_cat, "easy_dev_obj": easy_obj}


def _synthetic(n_fam):
    rows = []
    for i in range(n_fam):
        for own in (100.0, 200.0):
            rows.append(_row(f"F{i}", own, own * 1.1, own, own * 1.5))
    rows.append(_row("F0", 100.0, 150.0, 100.0, 100.0, susp=1))                  # a suspect object: only in the second line
    rows.append(_row("F1", None, 150.0, 100.0, 100.0))                           # no kcal value: left out everywhere
    return rows


def test_cell_points_words_and_lines():
    rows = _synthetic(6)
    c = E.make_cell(rows, "all", "all objects", None, "primary", 200)
    assert (c["n"], c["n_fam"], c["n_suspect_in_cell"]) == (12, 6, 0)
    assert c["lookups"]["E0"]["point"]["median_ape"] == pytest.approx(10.0)
    assert c["lookups"]["E1"]["point"]["median_ape"] == pytest.approx(0.0)
    assert c["lookups"]["E2"]["point"]["median_ape"] == pytest.approx(50.0)
    assert c["paired"]["E1_minus_E0"]["diff_of_medians"]["point"] == pytest.approx(-10.0)
    assert c["paired"]["E1_minus_E0"]["word"] == "BETTER" and c["paired"]["E2_minus_E0"]["word"] == "WORSE"
    c2 = E.make_cell(rows, "all", "all objects", None, "with_suspect", 200)
    assert (c2["n"], c2["n_suspect_in_cell"]) == (13, 1)                         # the suspect object joins, the object without a kcal value never does
    ce = E.make_cell(rows, "src", "x", {"col": "e0_table", "vals": ["local"]}, "primary", 50)
    assert ce is None                                                             # empty cell


def test_cell_with_fewer_than_five_families_gets_no_word():
    c = E.make_cell(_synthetic(3), "all", "all objects", None, "primary", 100)
    assert c["n_fam"] == 3
    assert c["paired"]["E1_minus_E0"]["word"].startswith("NOT ASSESSED") and c["paired"]["E1_minus_E0"]["rule_word"] == "BETTER"
    assert E._nf(c) == "3†"


def test_cells_use_the_same_family_draws_for_every_lookup():
    rows = _synthetic(6)
    c = E.make_cell(rows, "all", "all objects", None, "primary", 100)
    # E1 equals the truth, E0 is 10 % above for every object: with identical draws the paired interval of the difference is exactly the difference of the points
    assert c["paired"]["E1_minus_E0"]["diff_of_medians"]["ci"] == pytest.approx([-10.0, -10.0])
    assert c["lookups"]["E0"]["ci"]["median_ape"] == pytest.approx([10.0, 10.0])


# ------------------------------------------------------------------------------------------------- guard and isolation
def test_lookup_refuses_test_names_before_any_lookup():
    if not T.GUARD_JSON.exists():
        pytest.skip("guard file absent")
    g = T.load_guard()
    for nm in list(sorted(g.raw))[:3] + list(g.friendly)[:3]:
        for w in E.LOOKUPS:
            with pytest.raises(ValueError, match="TEST guard"):
                E.lookup(nm, w)


def test_frozen_isolation_and_matching_level():
    _, matching, M = E._frozen_n()
    assert matching.LEVEL["v"] == M.SETTINGS["matching"] == "L1b"
    assert "OPENAI_BASE_URL" not in os.environ and "OPENAI_API_KEY" not in os.environ
    assert not T.KCAL_CACHE_UNUSED.exists() and os.environ["KCAL_FALLBACK_CACHE"] == str(T.KCAL_CACHE_UNUSED)


def test_universe_names_are_never_test_names():
    if not (T.POOL_INDEX.exists() and T.SPLIT_V2.exists() and T.GUARD_JSON.exists()):
        pytest.skip("inputs absent")
    u = T.load_universe(verbose=False)
    g = T.load_guard()
    names = {(o.get("name") or o["category"]) for o in u["objects"]}
    assert names and not any(nm in g.raw or T.norm_cat(nm) in g.norms for nm in names)


# ---------------------------------------------------------------------------------- lookups against the frozen functions
@needs_data
@pytest.mark.parametrize("name", DEV_NAMES)
def test_lookups_equal_direct_calls_of_the_frozen_functions(name):
    e0, e1, e2 = E.lookup(name, "E0"), E.lookup(name, "E1"), E.lookup(name, "E2")        # sets the frozen matching level first
    N, _, _ = E._frozen_n()
    d0, d1, rk = N.local_per100g(name), N.fndds_per100g(name), N.fndds_ranked(name, 5)
    assert e0["kcal"] == d0["kcal"] and e0["matched"] == d0["matched"] and e0["table"] == T._nutr_table(d0["source"])
    assert e1["kcal"] == d1["kcal"] and e1["food_code"] == str(d1["food_code"]) and e1["table"] == "fndds"
    assert e2["kcal"] == pytest.approx(float(np.median([r["nutr"]["kcal"] for r in rk]))) and len(e2["rows"]) == len(rk) <= 5
    assert e1["food_code"] == str(rk[0]["code"])                                            # E1 is the top of the ranked list
    if d0["source"].startswith("offline FNDDS"):
        assert (e0["kcal"], e0["food_code"]) == (e1["kcal"], e1["food_code"])                # E1 = E0 where E0's row is already FNDDS


@needs_data
def test_e1_skips_the_local_table_and_e0_does_not():
    e0, e1 = E.lookup("apple", "E0"), E.lookup("apple", "E1")
    assert e0["table"] == "local" and e0["food_code"] == ""
    assert e1["table"] == "fndds" and e1["food_code"] != ""


@needs_data
def test_a_name_with_no_row_gets_the_flagged_generic_median_under_all_lookups():
    N, _, _ = E._frozen_n()
    g = N.generic_per100g()
    for w in E.LOOKUPS:
        r = E.lookup("unobtainium zzyzx", w)
        assert r["table"] == "generic" and r["kcal"] == g["kcal"]


@needs_data
def test_e0_reproduces_the_k0a_column_for_every_development_name():
    if not E.K0A_ROWS.exists():
        pytest.skip("K0a rows absent")
    import csv
    seen = {}
    for r in csv.DictReader(open(E.K0A_ROWS, newline="")):
        seen[r["name"]] = r
    assert len(seen) >= 30
    for nm, r in seen.items():
        d = E.lookup(nm, "E0")
        assert d["kcal"] == float(r["nutr_kcal100"]) and d["matched"] == r["nutr_matched"] and d["food_code"] == r["nutr_food_code"]


# ----------------------------------------------------------------------------------------- classes, tables, selection
def _fam(f, name, n, own, e0, e1, e2):
    rec = {"family": f, "name": name, "n_primary": n, "n_suspect": 0, "own_median": own, "own_code_median": own, "own_codes": "x", "e0_table": "fndds"}
    for L, v in (("E0", e0), ("E1", e1), ("E2", e2)):
        rec[L] = v
        rec[f"ape_{L}"] = 100 * abs(v / own - 1)
        rec[f"signed_{L}"] = 100 * (v / own - 1)
    return rec


def _nt(table0="fndds", table1="fndds", table2="fndds", rows=None):
    mk = lambda t, k: {"table": t, "matched": "m", "food_code": "1", "kcal": k, "protein_g": 1.0, "carb_g": 1.0, "fat_g": 1.0, "rows": rows}      # noqa: E731
    return {"E0": mk(table0, 1.0), "E1": mk(table1, 1.0), "E2": mk(table2, 1.0)}


def test_flagged_pairs_and_class_counts():
    fams = [_fam("A", "a", 3, 100.0, 120.0, 100.0, 105.0), _fam("B", "b", 2, 100.0, 100.0, 100.0, 100.0), _fam("C", "c", 4, 100.0, 50.0, 50.0, 100.0)]
    nt = {"a": _nt(), "b": _nt(), "c": _nt(table0="generic", table1="generic")}
    nt["a"]["E0"]["rows"] = None
    read = {("E0", "A"): ("c", "reason A")}
    fl = E.flagged_pairs(fams, nt, read)
    got = {(x["lookup"], x["family"]): x["class"] for x in fl}
    assert got == {("E0", "A"): "c", ("E0", "C"): "a", ("E1", "C"): "a"}            # B is within 10 %, E2 of C is right, generic rows are class a mechanically
    cc = E.class_counts(fl, fams)
    assert cc["by_lookup"]["E0"]["families_over_10pct"] == 2 and cc["by_lookup"]["E0"]["objects_over_10pct"] == 7
    assert cc["by_lookup"]["E0"]["classes"] == {"a": {"families": 1, "objects": 4}, "c": {"families": 1, "objects": 3}}
    missing = E.flagged_pairs(fams, nt, {})
    assert [x["class"] for x in missing if x["family"] == "A"] == ["TODO"]


def test_between_table_statistics():
    fams = [_fam("A", "a", 2, 61.0, 52.0, 61.0, 61.0), _fam("B", "b", 2, 100.0, 90.0, 100.0, 100.0), _fam("C", "c", 2, 40.0, 40.0, 40.0, 40.0)]
    nt = {n: _nt(table0="local") for n in "abc"}
    for n, (loc, fn) in {"a": (52.0, 61.0), "b": (90.0, 100.0), "c": (40.0, 40.0)}.items():
        nt[n]["E0"]["kcal"], nt[n]["E1"]["kcal"] = loc, fn
    b = E.between_tables(fams, nt)
    v = [math.log(52 / 61), math.log(90 / 100), 0.0]
    s = b["ln_local_over_fndds_top"]
    assert s["n"] == 3 and s["median"] == pytest.approx(statistics.median(v)) and s["median_abs"] == pytest.approx(statistics.median(abs(x) for x in v))
    assert s["sd"] == pytest.approx(statistics.stdev(v)) and s["n_below_zero"] == 2
    assert b["ln_local_over_own_code"]["median"] == pytest.approx(statistics.median([math.log(52 / 61), math.log(90 / 100), 0.0]))
    flagged = [{"lookup": "E1", "family": "A", "class": "b"}]
    b2 = E.between_tables(fams, nt, flagged)
    assert b2["ln_local_over_fndds_top_same_food"]["n"] == 2                          # the name whose FNDDS top match is another food is left out of this series


def test_local_summary_and_pairs_on_the_line():
    fams = [_fam("A", "a", 2, 100.0, 90.0, 100.0, 100.0), _fam("B", "b", 2, 100.0, 130.0, 100.0, 100.0), _fam("C", "c", 2, 100.0, 100.0, 100.0, 100.0),
            _fam("D", "d", 2, 100.0, 105.0, 160.0, 100.0), _fam("X", "x", 2, 100.0, 120.0, 120.0, 100.0)]
    nt = {n: _nt(table0="local") for n in "abcd"}
    nt["x"] = _nt()
    s = E.local_summary(fams, nt)
    assert s["families"] == ["A", "B", "C", "D"] and s["n_names"] == 4
    assert (s["e0_over_10"], s["e1_over_10"], s["e1_exact"], s["e1_closer_than_e0"], s["e1_same_as_e0"], s["e1_further_than_e0"]) == (1, 1, 3, 2, 1, 1)
    assert [(x["lookup"], x["family"]) for x in E.on_the_line(fams)] == [("E0", "A")]                          # A is 10 % low exactly: on the line, not above it
    assert "not counted as above it" in E._line_text({"on_the_10pct_line": E.on_the_line(fams)}) and "No pair" in E._line_text({})


def test_atwater_statistics():
    arows = [{"table": "x", "key": "1", "desc": "a", "rel_diff_pct": 2.0}, {"table": "x", "key": "2", "desc": "b", "rel_diff_pct": -10.0},
             {"table": "x", "key": "3", "desc": "c", "rel_diff_pct": 4.0}, {"table": "y", "key": "4", "desc": "d", "rel_diff_pct": 11.0}]
    s = E.atwater_stats(arows)
    assert s["x"]["n_rows"] == 3 and s["x"]["median_abs_pct"] == 4.0 and s["x"]["max_abs_pct"] == 10.0 and s["x"]["max_row"] == "2: b"
    assert s["x"]["median_signed_pct"] == 2.0 and s["y"]["median_signed_pct"] == 11.0
    assert s["x"]["n_sum_above_kcal"] == 2 and s["y"]["n_sum_above_kcal"] == 1


@needs_data
def test_atwater_row_of_a_real_fndds_entry_is_consistent_with_its_own_arithmetic():
    N, _, _ = E._frozen_n()
    r = N.fndds_by_code(63101000)                                                         # the own code of an apple object of the development set
    arows = E.atwater_rows({"x": {"E0": E.lookup("apple", "E0"), "E1": E.lookup("apple", "E1"), "E2": E.lookup("apple", "E2")}}, [{"fndds_code": "63101000"}])
    own = [a for a in arows if a["table"] == "fndds_own"][0]
    assert own["atwater"] == pytest.approx(4 * r["protein_g"] + 4 * r["carb_g"] + 9 * r["fat_g"]) and own["kcal"] == r["kcal"]
    assert {a["table"] for a in arows} >= {"local", "fndds_e0_e1", "fndds_e2", "fndds_own"}


def _cell(better_e1=False, better_e2=False, m1=5.0, m2=6.0):
    def pv(b, md):
        return {"word": "BETTER" if b else "NO RESOLVABLE DIFFERENCE", "diff_of_medians": {"point": -1.0, "ci": [-2.0, -0.1]}, "median_of_differences": {"point": md, "ci": [-1, 0]},
                "n_same_value": 10, "n_same": 10}
    return {"table": "all", "line": "primary", "label": "all objects", "n": 100, "n_fam": 30,
            "lookups": {"E0": {"point": {"median_ape": 8.0}}, "E1": {"point": {"median_ape": m1}}, "E2": {"point": {"median_ape": m2}}, "O": {"point": {"median_ape": 0.0}}},
            "paired": {"E1_minus_E0": pv(better_e1, -1.0), "E2_minus_E0": pv(better_e2, -1.0)}}


def test_selection_is_mechanical():
    assert E.selection([_cell()])["selected"] == "E0"
    assert E.selection([_cell(better_e1=True)])["selected"] == "E1"
    assert E.selection([_cell(better_e2=True)])["selected"] == "E2"
    assert E.selection([_cell(better_e1=True, better_e2=True, m1=6.5, m2=5.5)])["selected"] == "E2"        # the lowest median APE among those that are BETTER
    assert E.selection([_cell(better_e1=True, better_e2=True, m1=5.0, m2=5.0)])["selected"] == "E1"        # then E1 before E2
    s = E.selection([_cell()])
    assert "E0 stays" in s["sentence"] and "same table" in s["sentence"] and "not accuracy" in s["sentence"]
    assert "not accuracy" in E.selection([_cell(better_e1=True)])["sentence"]


def test_class_read_table_names_only_known_classes_and_lookups():
    for (lk, fam), (cl, why) in E.CLASS_READ.items():
        assert lk in E.LOOKUPS and cl in E.CLASS_NAMES and cl != "a" and why and fam
        assert cl != "f" or lk == "E2"                                                      # class f exists for E2 only
