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
    counts = pc.write_md(c, str(DEV), str(BLIND), str(tmp_path / "compare.md"), len(mc["seeds"]) - 1)
    assert counts == {"EXACT": 939}, [r for r in c.rows if r[4] != "EXACT"]
    # the official quantities that were not matched are the two empty S3 rows (no manifest on DEV)
    assert [x[0] for x in c.unmatched_official] == ["sens S3_fresh_families", "sens S3_seen_families"]
    assert "Counts: EXACT 939, MC 0, DIFFERENT 0" in (tmp_path / "compare.md").read_text()
    # nothing of the official summary is skipped silently: keys without a mapping are listed
    off["s9"] = {"BASE": [1.0, 0.5, 2.0]}
    off["hypotheses"]["H4"]["exact_hi"] = -0.01
    off["contrasts"]["C1"]["median_ape"]["new_field"] = 3.0
    c2 = pc.run_compare(off, blind, mc["spread"], extra)
    why = {x[0]: x[2] for x in c2.unmatched_official}
    assert why["top level s9"] == "no mapping in the compare tool" and why["H4 exact_hi"] == "no mapping in the compare tool"
    assert why["C1 median_ape new_field"] == "no mapping in the compare tool"
