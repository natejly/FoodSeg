"""Tests of pipeline/eval/par_blindscore_compare.py (the comparison of the official summary with the blind records)."""
import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("par_blindscore_compare", REPO / "pipeline" / "eval" / "par_blindscore_compare.py")
pc = importlib.util.module_from_spec(_spec)
sys.modules["par_blindscore_compare"] = pc
_spec.loader.exec_module(pc)


def mini(spread=None):
    rec = dict(quantity_id="q1", section="3.2", arm_or_contrast="BASE", subset="all", statistic="x", value=1.0, ci_low=0.5,
               ci_high=2.0, n_scenes=3, n_items=9, p_boot=0.1)
    lab = dict(quantity_id="q2", section="4 / 7", arm_or_contrast="H1", subset="all", statistic="label", value="SUPPORTED",
               ci_low=None, ci_high=None, n_scenes=3, n_items=None)
    return pc.Cmp({"records": [rec, lab], "summary": {}}, spread), rec, lab


def test_verdicts_exact_mc_different():
    spread = {"q1": {"lo": [0.4, 0.6, 0.05, 21], "hi": [1.9, 2.2, 0.1, 21], "p": [0.05, 0.15, 0.02, 21]}}
    c, rec, lab = mini(spread)
    c.add("point equal", 1.0, rec, "value")
    c.add("point equal to 1e-12", 1.0 + 1e-12, rec, "value")
    c.add("point off", 1.1, rec, "value")
    c.add("point off but bootstrap flagged: still no MC for a point? it is judged like any bootstrap value", 1.1, rec, "value")
    c.add("lo inside the seed range", 0.45, rec, "ci_low", bootstrap=True)          # |diff| 0.05 <= range 0.2
    c.add("lo outside the seed range", 0.9, rec, "ci_low", bootstrap=True)          # |diff| 0.4 > 0.2
    c.add("hi inside", 2.15, rec, "ci_high", bootstrap=True)
    c.add("p inside", 0.14, rec, "p_boot", bootstrap=True)
    c.add("p outside", 0.5, rec, "p_boot", bootstrap=True)
    c.add("label equal", "SUPPORTED", lab, "value")
    c.add("label different", "INCONCLUSIVE", lab, "value")
    c.add("flag equal", True, mini()[1], "value") if False else None
    got = {r[0]: r[4] for r in c.rows}
    assert got["point equal"] == "EXACT" and got["point equal to 1e-12"] == "EXACT" and got["point off"] == "DIFFERENT"
    assert got["lo inside the seed range"] == "MC" and got["lo outside the seed range"] == "DIFFERENT"
    assert got["hi inside"] == "MC" and got["p inside"] == "MC" and got["p outside"] == "DIFFERENT"
    assert got["label equal"] == "EXACT" and got["label different"] == "DIFFERENT"
    # a non-bootstrap point never gets the MC verdict, and no spread means no MC either
    c2, rec2, _ = mini(None)
    c2.add("lo without spread", 0.45, rec2, "ci_low", bootstrap=True)
    assert c2.rows[0][4] == "DIFFERENT"
    c3, rec3, _ = mini({"q1": {"lo": [0.5, 0.5, 0.0, 21]}})
    c3.add("degenerate spread", 0.45, rec3, "ci_low", bootstrap=True)               # range 0 -> only equality counts
    assert c3.rows[0][4] == "DIFFERENT"
    # a missing blind record is listed, not compared
    c4, _, _ = mini()
    c4.add("nothing there", 1.0, None, "value")
    assert c4.unmatched_official and not c4.rows


def test_n_of_scene_level_statistics_is_the_number_of_scenes():
    c, rec, _ = mini()
    node = dict(point=1.0, lo=0.5, hi=2.0, p=0.1, n=3, n_scenes=3)
    c.point_lo_hi_p("scene level", node, rec, scene_level=True)                       # official n = 3 scenes, blind n_scenes = 3
    node_i = dict(point=1.0, lo=0.5, hi=2.0, p=0.1, n=9, n_scenes=3)
    c.point_lo_hi_p("item level", node_i, rec, scene_level=False)                     # official n = 9 items, blind n_items = 9
    assert all(r[4] == "EXACT" for r in c.rows), [r for r in c.rows if r[4] != "EXACT"]


def test_a_node_without_a_blind_record_lists_all_its_leaves():
    c, _, _ = mini()
    node = dict(point=1.0, lo=0.5, hi=2.0, p=0.1, n=9, n_scenes=3)
    c.point_lo_hi_p("missing", node, None)
    assert [x[0] for x in c.unmatched_official] == ["missing point", "missing lo", "missing hi", "missing p", "missing n", "missing n_scenes"]
    assert sum(pc.count_leaves(x[1]) for x in c.unmatched_official) == pc.count_leaves(node) == 6
    # the leaf count: numbers, strings, bools and nulls are one leaf each, a list of numbers one per element, an empty dict none
    assert pc.count_leaves({}) == 0 and pc.count_leaves([1.0, 2.0, 3.0]) == 3 and pc.count_leaves([]) == 1
    assert pc.count_leaves({"a": {"b": [1, 2], "c": "x", "d": None, "e": True, "f": {}}}) == 5


def test_coverage_catches_a_leaf_that_is_neither_compared_nor_listed():
    c, rec, _ = mini()
    c.add("x", 1.0, rec, "value")
    off = {"B": 1, "arms": ["BASE"], "mismatches": ["prose"], "absolute": {"BASE": {"a": 1.0, "b": 2.0}}}
    assert pc.coverage(off, c) == (2, 1, 0)                     # one leaf compared, one neither compared nor listed: gap 1
    c.unmatched_official.append(("y", 2.0, "no blind record"))
    assert pc.coverage(off, c) == (2, 1, 1)


DEV = REPO / "results" / "frozen" / "dev" / "summary.json"
BLIND = REPO / "results" / "par_blindscore" / "dev" / "blind.json"
MC = REPO / "results" / "par_blindscore" / "dev" / "mc_spread.json"


@pytest.mark.skipif(not (DEV.exists() and BLIND.exists() and MC.exists()), reason="the DEV comparison files are not present")
def test_committed_dev_comparison_is_all_exact(tmp_path):
    def load(p):
        with open(p) as fh:
            return json.load(fh)
    off, blind, mc = load(DEV), load(BLIND), load(MC)
    extra = pc.c9_records(str(REPO / "results" / "frozen" / "dev"), 0, off.get("B", 10000))
    c = pc.run_compare(off, blind, mc["spread"], extra)
    counts = pc.write_md(c, str(DEV), str(BLIND), str(tmp_path / "compare.md"), len(mc["seeds"]) - 1, "DEV", off)
    assert counts == {"EXACT": 940}, [r for r in c.rows if r[4] != "EXACT"]      # 939 until the S7 n_scenes leaf was compared too
    n_off, n_rows, n_unm = pc.coverage(off, c)
    assert n_off - n_rows - n_unm == 0 and n_rows == 940 and n_unm == 0       # the two empty S3 nodes have no leaf
    # the official quantities that were not matched are the two empty S3 rows (no manifest on DEV)
    assert [x[0] for x in c.unmatched_official] == ["sens S3_fresh_families", "sens S3_seen_families"]
    text = (tmp_path / "compare.md").read_text()
    assert "Counts: EXACT 940, MC 0, DIFFERENT 0" in text and "940 - 940 - 0 = 0" in text
    # nothing of the official summary is skipped silently: keys without a mapping are listed
    off["s9"] = {"BASE": [1.0, 0.5, 2.0]}
    off["hypotheses"]["H4"]["exact_hi"] = -0.01
    off["contrasts"]["C1"]["median_ape"]["new_field"] = 3.0
    c2 = pc.run_compare(off, blind, mc["spread"], extra)
    why = {x[0]: x[2] for x in c2.unmatched_official}
    assert why["top level s9"] == "no mapping in the compare tool" and why["H4 exact_hi"] == "no mapping in the compare tool"
    assert why["C1 median_ape new_field"] == "no mapping in the compare tool"


# ---- the validation rows (2026-12-04): official summary of results/frozen/val at commit a8683386 (byte copy), blind freeze 9805fb61
VAL_OFF = REPO / "results" / "par_blindscore" / "val" / "official_summary.json"
VAL_BLIND = REPO / "results" / "par_blindscore" / "val" / "blind.json"
VAL_MC = REPO / "results" / "par_blindscore" / "val" / "mc_spread.json"
VAL_OK = VAL_OFF.exists() and VAL_BLIND.exists() and VAL_MC.exists()
N_C9_ROWS_OF_VAL = 75        # compared rows of C9 = NAM8 - BASE (with the extra records); they need the row files, not in this work tree
N_C9_UNMATCHED_OF_VAL = 75   # the same leaves, listed as not computed when the extra records are not given
N_LEAVES_OF_VAL = 1214       # leaves of the official validation summary (without B, arms, mismatches)


def _load(p):
    with open(p) as fh:
        return json.load(fh)


def _tampered(blind, arm, subset, stat, field, delta, section):
    """blind.json with exactly one record's field moved by delta"""
    recs, hit = [], 0
    for r in blind["records"]:
        r = dict(r)
        if r["arm_or_contrast"] == arm and r["subset"] == subset and r["statistic"] == stat and r["section"].startswith(section):
            r[field] = r[field] + delta
            hit += 1
        recs.append(r)
    assert hit == 1, (arm, subset, stat, section, hit)
    return dict(blind, records=recs)


@pytest.mark.skipif(not VAL_OK, reason="the validation comparison files are not present")
def test_committed_validation_comparison_is_all_exact(tmp_path):
    off, blind, mc = _load(VAL_OFF), _load(VAL_BLIND), _load(VAL_MC)
    c = pc.run_compare(off, blind, mc["spread"], [])        # without the C9 records (they need the validation row files)
    assert len(c.rows) == N_LEAVES_OF_VAL - N_C9_ROWS_OF_VAL and {r[4] for r in c.rows} == {"EXACT"}, [r for r in c.rows if r[4] != "EXACT"]
    # nothing else is left out: the C9 rows (no blind record without the extra records) and the empty S3 fresh row
    assert sum(1 for x in c.unmatched_official if x[0].startswith("C9 ")) == N_C9_UNMATCHED_OF_VAL
    assert [x[0] for x in c.unmatched_official if not x[0].startswith("C9 ")] == ["sens S3_fresh_families"]
    # every leaf of the official summary is compared or listed: nothing is dropped silently (with the C9 records: 1214 compared, 0 listed
    # but the empty S3 node; without them the 75 C9 leaves are listed)
    n_off, n_rows, n_unm = pc.coverage(off, c)
    assert n_off == N_LEAVES_OF_VAL and n_off - n_rows - n_unm == 0, (n_off, n_rows, n_unm)
    # the title of compare.md names the row set (default DEV)
    pc.write_md(c, str(VAL_OFF), str(VAL_BLIND), str(tmp_path / "v.md"), 20, "VAL", off)
    pc.write_md(c, str(VAL_OFF), str(VAL_BLIND), str(tmp_path / "d.md"), 20)
    assert (tmp_path / "v.md").read_text().splitlines()[0] == "# compare: official VAL summary against the blind recomputation"
    assert (tmp_path / "d.md").read_text().splitlines()[0] == "# compare: official DEV summary against the blind recomputation"


@pytest.mark.skipif(not VAL_OK, reason="the validation comparison files are not present")
def test_keys_new_in_the_validation_summary_are_wired_and_a_wrong_value_is_caught():
    """B2 family-clustered intervals, B9.2 extra volume share, S3 seen, S4 (renamed), S6 v2, S8, S11: each official key is compared
    with the intended blind record; moving that record makes exactly the expected official rows DIFFERENT."""
    off, blind = _load(VAL_OFF), _load(VAL_BLIND)
    fam = "all/family-clustered"
    controls = [
        # (arm_or_contrast, subset, statistic, field, delta, section prefix, official rows that must turn DIFFERENT)
        ("BASE", fam, "vol_ape_median__family_clustered", "ci_high", 5.0, "B2", {"abs BASE median_ape_family_clustered hi"}),
        ("BASE", "all", "extra_volume_share_mean", "value", 0.01, "B9.2", {"abs BASE extra_volume_share_mean"}),
        ("C1: FROZEN1 - BASE", fam, "vol_ape_median_delta__family_clustered", "ci_low", 1.0, "B2 C1",
         {"C1 median_ape_family_clustered lo", "H1 family_clustered lo"}),
        ("C3: SEG - BASE", fam, "vol_ape_median_delta__family_clustered", "ci_high", 1.0, "B2 C3",
         {"C3 median_ape_family_clustered hi", "H3b upper_family_clustered"}),
        ("C3: SEG - BASE", fam, "rnri_price_delta__family_clustered", "value", 0.1, "B2 C3",
         {"C3 rnri_price_family_clustered point", "H3a family_clustered point"}),
        ("C6: GTM_T2 - GTM_T0", fam, "vol_ape_median_delta__family_clustered", "value", 0.5, "B2 C6",
         {"C6 median_ape_family_clustered point", "H2 family_clustered point"}),
        ("C7: FROZEN1 - NAM8", fam, "rnri_price_delta__family_clustered", "p_boot", 0.2, "B2 C7",
         {"C7 rnri_price_family_clustered p", "H4 family_clustered p"}),
        ("C5: FROZEN1 - SEG", fam, "rnri_exact_delta__family_clustered", "ci_high", 0.3, "B2 C5", {"C5 rnri_exact_family_clustered hi"}),
        ("FROZEN1", "S3_seen_families", "vol_ape_median", "value", 1.0, "5 S3", {"sens S3_seen_families FROZEN1 point"}),
        ("C1: FROZEN1 - BASE", "S4_scenes_without_old_pool_mesh", "vol_ape_median_delta", "value", 1.0, "5 S4",
         {"sens S4_scenes_without_an_old_pool_mesh paired point"}),
        ("FROZEN1", "S6_recipe_v2", "vol_ape_median", "ci_high", 1.0, "5 S6", {"sens S6_recipe_v2 FROZEN1 hi"}),
        ("BASE", "S8_welded_only_scenes", "vol_ape_median", "value", 1.0, "5 S8", {"sens S8_volume_source_mesh_weld BASE point"}),
        ("BASE", "S8_scenes_with_repaired_mesh_item", "vol_ape_median", "ci_low", 1.0, "5 S8",
         {"sens S8_volume_source_mesh_repaired_meshfix BASE lo"}),
        ("FROZEN1", "S11_identity_roundoff_only_scenes", "vol_ape_median", "ci_low", 1.0, "5 S11",
         {"sens S11_identity_roundoff_only_scenes FROZEN1 lo"}),
        ("C1: FROZEN1 - BASE", "S11_identity_bit_exact_scenes", "vol_ape_median_delta", "value", 1.0, "5 S11",
         {"sens S11_identity_bit_exact_scenes paired point"}),
    ]
    for arm, subset, stat, field, delta, section, expect in controls:
        c = pc.run_compare(off, _tampered(blind, arm, subset, stat, field, delta, section), {}, [])     # no spread: no MC allowance
        bad = {r[0] for r in c.rows if r[4] != "EXACT"}
        assert bad == expect, (arm, subset, stat, bad)
    # every official key of these families produced a compared row (none of them is among the unmatched ones)
    c = pc.run_compare(off, blind, {}, [])
    labels = {r[0] for r in c.rows}
    for needle in ("abs CAP median_ape_family_clustered", "abs ORN_T2 extra_volume_share_mean", "H3b upper_family_clustered",
                   "H3a family_clustered p", "sens S11_identity_bit_exact_scenes paired n", "sens S8_volume_source_mesh_weld paired n_scenes",
                   "C7 rnri_exact_family_clustered n_scenes"):
        assert any(l.startswith(needle) for l in labels), needle
