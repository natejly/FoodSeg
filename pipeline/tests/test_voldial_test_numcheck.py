"""Tests of tools.voldial_test_numcheck (the number check of section 5 of docs/VOL_DIAL.md, the TEST scoring of A7): the committed section passes, and every deliberate mutation of a copy of the section is caught.

A mutant changes one thing in section 5 of a copy of the document (a table number, a sign, a label, an item count, a verdict, a gate value, a statement line, a prose decimal or interval, a counted claim, a file name, a marker, a post hoc cell, a verbatim line) and
the check must fail (exit 1) with the change reported.  The mutants after `marker_removed` are about the corrections made after the independent check (section 5.8a): the table of the seeds and the exact probabilities,
the label (primary), the claims about the log, the exposure of the TEST objects, the numbers of 5.8a.  About 80 s: each run reads the committed CSV / JSON files of results/voldial/test.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from tools import voldial_test_numcheck as N  # noqa: E402

DOC = ROOT / "docs/VOL_DIAL.md"

# (id, text in section 5, replacement); the first occurrence after the heading of section 5 is replaced
MUTANTS = [
    ("arms_number", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.3] |", "| C1 | BL/w0.75 | 28 / 11 | 10.3 [6.7, 20.3] |"),
    ("arms_interval_end", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.3] |", "| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.4] |"),
    ("arms_sign", "| +10.2 / +6.1 | 30.5 / 25.0 |", "| -10.2 / +6.1 | 30.5 / 25.0 |"),
    ("arms_count", "| C2 | plane/stock | 28 / 11 |", "| C2 | plane/stock | 28 / 10 |"),
    ("arms_label", "| C3 | BL/w0.5 | 28 / 11 |", "| C3 | BL/w0.75 | 28 / 11 |"),
    ("arms_g1", "| 10.8 / 10.9 | yes | 1 |", "| 10.8 / 10.9 | no | 1 |"),
    ("comparison_sign", "| all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-10.3, +0.1] |", "| all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-10.3, -0.1] |"),
    ("comparison_count", "| 20 mL and above | 24 / 10 | C1 - C2 |", "| 20 mL and above | 24 / 11 | C1 - C2 |"),
    ("comparison_population", "| 20 mL and above | 24 / 10 | C1 - C2 | -1.8 [-3.4, +3.2] |", "| all items | 24 / 10 | C1 - C2 | -1.8 [-3.4, +3.2] |"),
    ("caption_counts_swapped", "GT masks, 20 mL and above: 24 items in 24 scenes and 10 categories", "GT masks, 20 mL and above: 28 items in 28 scenes and 11 categories"),
    ("caption_counts_removed", "DEV scenes added after the freeze, GT masks, rung B, capture T0, all items: 5 items in 5 categories", "DEV scenes added after the freeze, GT masks, rung B, capture T0, all items"),
    ("prose_count_short_form", "on TEST (28 items, 11 categories)", "on TEST (28 items, 12 categories)"),
    ("statement_paragraph_count", "all items (28 items in 28 scenes and 11 categories) and 20 mL and above (24 items in 24 scenes and 10 categories).", "all items (28 items in 28 scenes and 12 categories) and 20 mL and above (24 items in 24 scenes and 10 categories)."),
    ("comparison_star", "-6.7 [-10.3, -0.1]* |", "-6.7 [-10.3, -0.1] |"),
    ("statement_verdict", "C1 - R0 = -6.8 [-10.3, +0.1]: **does not hold: the interval includes 0**", "C1 - R0 = -6.8 [-10.3, +0.1]: **holds: the interval of the score difference excludes 0 on the improving side**"),
    ("statement_number", "signed median +10.2 / +6.1: **not met**", "signed median +10.2 / +6.2: **not met**"),
    ("gates_count", "| cells in the lists (`inputs_check.json`) | 504 | 168 |", "| cells in the lists (`inputs_check.json`) | 505 | 168 |"),
    ("gates_string", "| code commit in every cell | 387daffa | 387daffa |", "| code commit in every cell | 387daffa | 387daffb |"),
    ("devtest_interval", "| T0 | C1 | in-sample | 46 / 21 | 7.0 [4.9, 14.8] |", "| T0 | C1 | in-sample | 46 / 21 | 7.0 [4.9, 14.9] |"),
    ("posthoc_category", "| avocado | 3 | 4.2 / 6.7 |", "| avocado | 3 | 4.3 / 6.7 |"),
    ("posthoc_object", "metafood3d_Bell Pepper_new_bell_pepper_5", "metafood3d_Bell Pepper_new_bell_pepper_6"),
    ("real_cells_verbatim", "| C1 | BL/w0.75 | +6.3 | -0.7 | -9.6 | -8.7 |", "| C1 | BL/w0.75 | +6.3 | -0.7 | -9.7 | -8.7 |"),
    ("prose_decimal", "the upper end is +0.066", "the upper end is +0.067"),
    ("prose_interval", "-6.7 [-10.3, -0.1]; the upper end is -0.146", "-6.7 [-10.3, -0.2]; the upper end is -0.146"),
    ("prose_lone_signed_number", "+0.7 [-2.8, +8.0] and -0.1 [-3.0, +3.4] on DEV", "+0.7 [-2.8, +8.0] and -0.2 [-3.0, +3.4] on DEV"),
    ("prose_triple_in_list", "that of R0 is 17.1 [8.9, 30.1] and 16.1", "that of R0 is 17.1 [8.9, 30.2] and 16.1"),
    ("claim_count", "4 of 48 intervals exclude 0 for iphone_v2", "5 of 48 intervals exclude 0 for iphone_v2"),
    ("export_check_claim", "1144 values, largest absolute difference 2.1e-14", "1145 values, largest absolute difference 2.1e-14"),
    ("devtest_basis", "| T0 | C1 | in-sample |", "| T0 | C1 | fixed |"),
    ("loco_figure", "8.5 [5.1, 14.8] and its in-sample value", "8.5 [5.1, 14.9] and its in-sample value"),
    ("mesh_exposure_count", "Of those 27, 18 were used as an item", "Of those 27, 17 were used as an item"),
    ("small_items", "(s998013, s998014) and both shrimp items (s998062, s998063)", "(s998013, s998015) and both shrimp items (s998062, s998063)"),
    ("sam_unscored_count", "The other 35 are chain detections", "The other 36 are chain detections"),
    ("signed_interval_claim", "those of R0 in four of the eight", "those of R0 in three of the eight"),
    ("g3_claim", "by more than 2 points of APE", "by more than 3 points of APE"),
    ("ip_rows_claim", "C2 - R0 with GT masks (all items), all at rung B", "C2 - R0 with GT masks (20 mL and above), all at rung B"),
    ("added_dev_categories_claim", "already had two DEV scenes each", "already had three DEV scenes each"),
    ("identity_scope_claim", "compares 28 of its tables with committed round tables (12 required, 16 informative)", "compares 52 of its tables with committed round tables (12 required, 16 informative)"),
    ("claim_text_changed", "all 168 GT-mask cells", "all 167 GT-mask cells"),
    ("unresolved_file", "`results/voldial/test/gates_before_scoring.json`, `results/voldial/test/report.md`.", "`results/voldial/test/gates_before_scoring2.json`, `results/voldial/test/report.md`."),
    ("marker_removed", "<MARKER>", ""),
    # ---- the corrections after the independent check: Table 5.8a (marked block `indep`)
    ("indep_table_exact_p", "| 6 of 20 | 98 of 200 | 0.02513 |", "| 6 of 20 | 98 of 200 | 0.02514 |"),
    ("indep_table_20_seeds", "| -6.829 [-10.260, +0.066] | 6 of 20 |", "| -6.829 [-10.260, +0.066] | 7 of 20 |"),
    ("indep_table_200_seeds", "| 6 of 20 | 98 of 200 |", "| 6 of 20 | 99 of 200 |"),
    ("indep_table_committed_end", "| -6.829 [-10.260, +0.066] |", "| -6.829 [-10.260, +0.067] |"),
    ("indep_table_exact_interval_sign", "| 0.02513 | [-10.260, +0.003] |", "| 0.02513 | [-10.260, -0.003] |"),
    ("indep_table_row_deleted", "| C2 - R0 | the chain's masks | 20 mL and above | 24 / 10 | -5.166 [-12.893, +2.983] | 0 of 20 | not run | 0.08924 | [-12.891, +2.983] |\n", ""),
    ("indep_table_200_seeds_for_another_comparison", "| 0 of 20 | not run | 0.43726 |", "| 0 of 20 | 0 of 200 | 0.43726 |"),
    ("indep_table_counts", "| C1 - C2 | GT masks | 20 mL and above | 24 / 10 |", "| C1 - C2 | GT masks | 20 mL and above | 24 / 11 |"),
    # ---- the label (primary): only the C1 - R0 rows with GT masks at rung B
    ("primary_added_chain_masks", "| all items | 28 / 11 | C1 - R0 | -6.7 [-10.3, -0.1]* |", "| all items | 28 / 11 | C1 - R0 (primary) | -6.7 [-10.3, -0.1]* |"),
    ("primary_removed_gt_masks", "| 20 mL and above | 24 / 10 | C1 - R0 (primary) | -9.1 [-10.3, +1.0] |", "| 20 mL and above | 24 / 10 | C1 - R0 | -9.1 [-10.3, +1.0] |"),
    ("primary_added_rung_p", "| P | all items | 28 / 11 | C1 - R0 | -6.8 [-12.8, +2.7] |", "| P | all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-12.8, +2.7] |"),
    ("primary_claim_text", "is true in all eight C1 - R0 rows", "is true in all seven C1 - R0 rows"),
    # ---- the sentence about the two all-items rows of statement (b), next to the registered verdicts
    ("edge_probability", "is 0.02513 with GT masks and 0.02501 with the chain's masks, against", "is 0.02514 with GT masks and 0.02501 with the chain's masks, against"),
    ("edge_tail_changed", "against the tail of 0.025 that a 95 % interval leaves on each side (`results/voldial/test/indep/exact_comparisons.csv`), and a fresh run", "against the tail of 0.05 that a 95 % interval leaves on each side (`results/voldial/test/indep/exact_comparisons.csv`), and a fresh run"),
    ("edge_seed_counts", "6 of 20 and 7 of 20 in the first 20 seeds", "6 of 20 and 8 of 20 in the first 20 seeds"),
    ("edge_200_seeds", "(98 of 200 further seeds with GT masks and 109 of 200", "(98 of 200 further seeds with GT masks and 119 of 200"),
    ("edge_about_half", "excludes 0 in about half of the seeds", "excludes 0 in about a third of the seeds"),
    ("indep_commit_scope", "The check only reports: it changed no result file, no scorer file and nothing in this document", "The check only reports: it changed no result file, no scorer file and nothing in section 4"),
    ("edge_missing_in_5_8", "and the registered verdicts stand. The two all-items rows of C1 - R0 (rung B, T0) are one borderline case", "and the registered verdicts stand. The two all-items rows of C1 - R0 (rung B, T0) are a contrast"),
    ("edge_ge20_not_borderline", "(their intervals include 0 in all 20 and all 200 seeds)", "(their intervals include 0 in all 20 and all 100 seeds)"),
    ("plain_reading_points", "scores about 7 points below the shipped gate R0", "scores about 8 points below the shipped gate R0"),
    ("plain_reading_edge", "which is at the edge of the 95 % threshold with both mask sources", "which is clearly beyond the 95 % threshold with both mask sources"),
    ("one_of_48_claim_back", "no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts. Among", "no interval of C1 - C2, C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the nine contexts. Among"),
    # ---- the exposure of the TEST objects
    ("exposure_with_plan", "and 26 if the train development plan is counted as well", "and 25 if the train development plan is counted as well"),
    ("exposure_plan_only", "8 of the 27 are in the plan only", "9 of the 27 are in the plan only"),
    ("exposure_listed", "Of the 28 TEST objects, 27 are listed in", "Of the 28 TEST objects, 26 are listed in"),
    ("exposure_set_size", "the validation set of 95 scenes", "the validation set of 96 scenes"),
    ("exposure_train_dev", "records that no pipeline arm had been run", "records that every pipeline arm had been run"),
    # ---- what rests on the log, and the order of events
    ("log_heading_window", "(for the window from 08:07 to 08:52 CST", "(for the window from 08:07 to 08:51 CST"),
    ("git_commit_time", "the scorer's last commit `6886ad12` at 08:07:24", "the scorer's last commit `6886ad12` at 08:07:25"),
    ("git_commit_hash", "the scoring commit `77e7ce37` at 08:57:01", "the scoring commit `77e7ce38` at 08:57:01"),
    ("done_marker_time", "done markers at 08:05:46 for tst_sam", "done markers at 08:05:47 for tst_sam"),
    ("collection_time", "(08:52:15 and 08:52:20, file times)", "(08:52:15 and 08:52:21, file times)"),
    ("numstat_changed", "29 lines added and 1 deleted", "28 lines added and 1 deleted"),
    ("gates_checked_at", "(`checked_at` 09:41:10 CST); the first run", "(`checked_at` 09:41:11 CST); the first run"),
    ("log_entry_claim", "and of 08:49 CST, which says that no TEST row was opened or scored", "and of 08:48 CST, which says that no TEST row was opened or scored"),
    ("post_scoring_commit_time", "`01b271e6` at 09:18:24", "`01b271e6` at 09:18:25"),
    ("first_gate_run_time", "the time of the first run of the gate checks (08:52)", "the time of the first run of the gate checks (08:53)"),
    ("nothing_changed_claim", "had changed the scorer, the run tool, `results/voldial/frozen.json`, the split table", "had changed the scorer, the run tool, `results/voldial/frozen.json`, the plan"),
    # ---- the independent check (5.8a)
    ("indep_points_difference", "is 2.1e-14, and no value differs by more than 1e-9", "is 2.2e-14, and no value differs by more than 1e-9"),
    ("indep_rows", "of all 208 (arm, sensor, context) rows", "of all 209 (arm, sensor, context) rows"),
    ("indep_replay_count", "reproduces all 2368 interval ends", "reproduces all 2367 interval ends"),
    ("indep_exact_count", "(352 716 for 11 categories", "(352 717 for 11 categories"),
    ("indep_calibration", "farther than 2.94 Monte-Carlo standard errors", "farther than 2.93 Monte-Carlo standard errors"),
    ("indep_mutants", "catches 13 of 13 deliberately broken copies", "catches 12 of 13 deliberately broken copies"),
    ("indep_imports", "imports none of `eval.voldial_test`, `eval.voldial_stats`,", "imports none of `eval.voldial_stats`,"),
    ("indep_commit", "committed in `a6171f95` (directory", "committed in `a6171f94` (directory"),
    ("indep_cells", "It also compared 3442 table cells", "It also compared 3443 table cells"),
    ("reading_end", "are +0.0031 and +0.0222", "are +0.0032 and +0.0222"),
    ("reading_fresh_run", "is 0.46 to 0.48 with GT masks and 0.49 to 0.51 with the chain's masks", "is 0.46 to 0.48 with GT masks and 0.49 to 0.52 with the chain's masks"),
    ("reading_ge20_probability", "the exact probability is 0.03691 with GT masks and 0.04180", "the exact probability is 0.03692 with GT masks and 0.04180"),
    ("seed_ranges", "(1000 to 1199, C1 - R0 only)", "(1000 to 1198, C1 - R0 only)"),
    ("sanity_scenes", "The rows are the 28 TEST scenes in 11 categories", "The rows are the 29 TEST scenes in 11 categories"),
    ("sanity_contexts", "(672 scene-context cells,", "(673 scene-context cells,"),
    ("sanity_volume_difference", "(largest absolute difference 4.9e-07 mL)", "(largest absolute difference 4.8e-07 mL)"),
    ("sanity_unscored", "The 35 rows outside every population", "The 36 rows outside every population"),
    ("sanity_f7_arm", "C5 at T0 for lidar_v3b in scene s998022", "C4 at T0 for lidar_v3b in scene s998022"),
    ("sanity_f7_scene", "C5 at T0 for lidar_v3b in scene s998022 (cauliflower", "C5 at T0 for lidar_v3b in scene s998023 (cauliflower"),
    ("sanity_f7_ape", "an APE of 78.3 %", "an APE of 78.4 %"),
    ("sanity_f7_volume", "where the C5 volume is 17.2 mL", "where the C5 volume is 17.3 mL"),
    ("sanity_f7_other_rows", "(scene s998011, baked potato, T6, both sensors)", "(scene s998011, baked potato, T2, both sensors)"),
    ("sanity_food_scene", "all belong to scene s998013 (bell pepper)", "all belong to scene s998014 (bell pepper)"),
    ("flagged_sentences", "The check flagged four sentences of the first version", "The check flagged five sentences of the first version"),
    ("statements_rows", "follow from the numbers by the registered rules in all 12 rows", "follow from the numbers by the registered rules in all 11 rows"),
]


def section_start(text: str) -> int:
    return text.index("\n## 5. ") + 1


def mutate(text: str, old: str, new: str) -> str:
    i = section_start(text)
    if old == "<MARKER>":
        m = re.search(r"<!-- numcheck arms [^\n]*-->\n", text[i:])
        assert m, "no arms marker"
        j = i + m.start()
        return text[:j] + text[j + len(m.group(0)):]
    j = text.find(old, i)
    assert j >= 0, f"mutation target not found in section 5: {old[:60]}"
    return text[:j] + new + text[j + len(old):]


def run(text: str, tmp_path: Path):
    p, out = tmp_path / "doc.md", tmp_path / "out.json"
    p.write_text(text)
    with pytest.raises(SystemExit) as e:
        N.main(["--doc", str(p), "--root", str(ROOT), "--base", str(ROOT / "results/voldial/test"), "--out", str(out)])
    return e.value.code, json.loads(out.read_text())


def test_committed_section_passes(tmp_path):
    code, res = run(DOC.read_text(), tmp_path)
    assert code == 0 and res["ok"], res["summary"]
    s = res["summary"]
    assert s["marked_blocks"] == 26 and s["table_errors"] == 0 and s["unmarked_table_lines"] == 0
    assert s["prose_not_found"] == 0 and s["claims_failed"] == 0 and s["claims_verified"] == s["claims_checked"] >= 30
    assert res["prose"]["allowed"] == [] and res["declared_values_masked"] == {"target of 0.1": 3, "tail of 0.025": 5}


@pytest.mark.parametrize("mid,old,new", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutant_is_caught(mid, old, new, tmp_path):
    code, res = run(mutate(DOC.read_text(), old, new), tmp_path)
    assert code == 1 and not res["ok"], f"mutant {mid} survived: {res['summary']}"
