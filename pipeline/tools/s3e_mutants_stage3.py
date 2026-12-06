"""s3e_mutants_stage3: deliberate-defect run on the code of the second TEST event (docs/S3D_EASY.md A4.w 7): the TEST rows builder, the scorer with its identity gates, the TEST mode of the fit runner and of the fits, the TEST
patterns of the leak guard, the replay identity tool and the TEST fit gates.

    PYTHONPATH=pipeline:. python3 -m tools.s3e_mutants_stage3 [--out results/s3deasy/checks/mutants_stage3.json] [--only ID,ID]

The method of `tools.s3deasy_mutants` (one exact source replacement in a temporary copy of `pipeline/`, the working tree is never touched; the tests that guard that code are run on the copy; CAUGHT when they fail; a selection
that already fails unmutated stops the run), with `scripts/`, `results/`, `docs/` and `.git` linked into the copy because the tests of this stage read them.  The defects include those the planner named: a wrong join key, a sensor
swap, a mask-source swap, the weight 0.25 instead of 0.75, the minimum-meshes rule off, the population threshold moved, the category taken from the row instead of the scene, the sign of a difference flipped.  Exit code 0 iff
every mutant is caught; the file lists the survivors.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from tools.s3deasy_mutants import Mutant, run_tests

REPO = Path(__file__).resolve().parents[2]
ROWS_F, SCORE_F, FIT_F, RUN_F, LEAK_F, ID_F, GATES_F = ("pipeline/eval/s3deasy_test_rows.py", "pipeline/eval/s3deasy_test_score.py", "pipeline/eval/s3deasy_fit.py", "pipeline/eval/s3deasy_fit_run.py", "pipeline/eval/s3deasy_leak.py",
                                                         "pipeline/tools/s3e_test_identity.py", "pipeline/tools/s3e_test_fit_gates.py")
T_ROWS, T_SCORE, T_FIT, T_ID = ["pipeline/tests/test_s3deasy_test_rows.py"], ["pipeline/tests/test_s3deasy_test_score.py"], ["pipeline/tests/test_s3deasy_test_fit.py"], ["pipeline/tests/test_s3e_test_identity.py"]
M = Mutant
MUTANTS = [
    # ---- the TEST rows builder
    M("rows_join_key_without_masks", "the fits are indexed without the mask source", ROWS_F, 'k = (j["scene"], j["masks"], j["sensor"], int(j["iid"]))', 'k = (j["scene"], "gt", j["sensor"], int(j["iid"]))', T_ROWS),
    M("rows_join_key_without_item_id", "the join ignores the item id (always 1)", ROWS_F, "by_fit.get((r.scene, r.masks, r.sensor, int(r.item_id)))", "by_fit.get((r.scene, r.masks, r.sensor, 1))", T_ROWS),
    M("rows_sensor_swap", "the ip row takes the v3b fit and vice versa", ROWS_F, "by_fit.get((r.scene, r.masks, r.sensor, int(r.item_id)))", 'by_fit.get((r.scene, r.masks, "v3b" if r.sensor == "ip" else "ip", int(r.item_id)))', T_ROWS),
    M("rows_mask_source_swap", "a gt row takes the chain-mask fit and vice versa", ROWS_F, "by_fit.get((r.scene, r.masks, r.sensor, int(r.item_id)))", 'by_fit.get((r.scene, "sam" if r.masks == "gt" else "gt", r.sensor, int(r.item_id)))', T_ROWS),
    M("rows_weight_025_instead_of_075", "T1 puts the weight 0.25 on plane closing", ROWS_F, "float(R.log_blend(np.array([c2], float), np.array([v], float), float(w))[0])", "float(R.log_blend(np.array([c2], float), np.array([v], float), 1.0 - float(w))[0])", T_ROWS),
    M("rows_blend_arguments_swapped", "the weight of T1 sits on S_mid", ROWS_F, "float(R.log_blend(np.array([c2], float), np.array([v], float), float(w))[0])", "float(R.log_blend(np.array([v], float), np.array([c2], float), float(w))[0])", T_ROWS),
    M("rows_t2_is_t1", "T2 is formed with the definition of T1", ROWS_F, 'row[t] = t_arm_volume(freeze["arms"][t], row["C2"], s)', 'row[t] = t_arm_volume(freeze["arms"]["T1" if t == "T2" else t], row["C2"], s)', T_ROWS),
    M("rows_min_meshes_rule_off", "an item with fewer than 3 usable meshes keeps its S values", ROWS_F, 'row["has_S"] = bool(nm is not None and nm >= MIN_MESHES)', 'row["has_S"] = bool(nm is not None)', T_ROWS),
    M("rows_min_meshes_boundary", "exactly 3 usable meshes are not enough", ROWS_F, "nm >= MIN_MESHES", "nm > MIN_MESHES", T_ROWS),
    M("rows_min_meshes_constant", "the minimum becomes 2 meshes", ROWS_F, "MIN_MESHES = 3 ", "MIN_MESHES = 2 ", T_ROWS),
    M("rows_category_from_the_row", "the category is the row's, not the scene's", ROWS_F, '"category": sc["category"], "C1"', '"category": str(r.category), "C1"', T_ROWS),
    M("rows_s_mid_is_s_fuse", "S_mid is S_fuse instead of the mean of S_fuse and f", ROWS_F, 'row["S_mid"] = (row["S_fuse"] + row["f"]) / 2.0', 'row["S_mid"] = row["S_fuse"]', T_ROWS),
    M("rows_s_fuse_and_s_hid_swapped", "S_fuse and S_hid are read from each other's entry", ROWS_F, 'row["S_fuse"], row["S_hid"] = _vol(arms.get("S_fuse")), _vol(arms.get("S_hid"))', 'row["S_fuse"], row["S_hid"] = _vol(arms.get("S_hid")), _vol(arms.get("S_fuse"))', T_ROWS),
    M("rows_truth_column_read", "the first event's file is read with its true volume", ROWS_F, '"R0"]      # NO true_vol_ml', '"R0", "true_vol_ml"]', T_ROWS),
    M("rows_carve_tolerance_loose", "the 1e-6 mL identity of v_carve becomes 1e-3", ROWS_F, "TOL_MATCH = 1e-6", "TOL_MATCH = 1e-3", T_ROWS),
    M("rows_leak_audit_always_ok", "every receipt counts as clean", ROWS_F, 'chk["leak_receipts"]["ok"] += int(aud["ok"])', 'chk["leak_receipts"]["ok"] += 1', T_ROWS),
    M("rows_forbidden_outputs_not_checked", "S_raw / S_ext in a fit JSON do not stop the build", ROWS_F, 'if bad:\n            chk["forbidden_outputs_found"]', 'if False:\n            chk["forbidden_outputs_found"]', T_ROWS),
    M("rows_dev_scene_allowed", "a DEV scene is accepted among the TEST scenes", ROWS_F, 'if scenes.get(s, {}).get("split") != "TEST":', "if False:", T_ROWS),
    M("rows_sam_item_ids_unchecked", "the chain's item id is not compared with the item file", ROWS_F, "elif sam_items.get(r.scene) != int(r.item_id):", "elif False:", T_ROWS),
    M("rows_freeze_hash_unchecked", "fits of another freeze are accepted", ROWS_F, 'if j.get("freeze_sha256") != freeze_sha:', "if False:", T_ROWS),
    M("rows_s_hid_kept_without_first_carve", "S_hid stays where the first event has no forced-carve volume", ROWS_F, 'if np.isfinite(row["S_hid"]) and not np.isfinite(float(r.v_carve)):', "if False:", T_ROWS),
    M("rows_s_mid_check_off", "S_mid of the fit is not compared with (S_fuse + f) / 2", ROWS_F, 'chk["s_mid_max_rel_diff"] = max(chk["s_mid_max_rel_diff"], abs(sm - row["S_mid"]) / max(abs(row["S_mid"]), 1.0))', 'chk["s_mid_max_rel_diff"] = chk["s_mid_max_rel_diff"]', T_ROWS),
    M("rows_missing_fit_not_a_failure", "a first-event row without a fit does not fail the build", ROWS_F, 'chk["category_mismatch"] == 0 and not chk["first_rows_without_fit"] and', 'chk["category_mismatch"] == 0 and', T_ROWS),
    # ---- the scorer
    M("score_population_threshold_moved", "the population of 20 mL and above starts at 10 mL", SCORE_F, "SMALL_ML = R2A.SMALL_ML", "SMALL_ML = 10.0", T_SCORE),
    M("score_population_threshold_exclusive", "an item of exactly 20 mL is left out", SCORE_F, 'sel &= (fr["true_vol_ml"].to_numpy(float) >= SMALL_ML)', 'sel &= (fr["true_vol_ml"].to_numpy(float) > SMALL_ML)', T_SCORE),
    M("score_better_sensor", "the score is the better sensor's median", SCORE_F, '"score": float(max(per[s]["median_ape"] for s in per))', '"score": float(min(per[s]["median_ape"] for s in per))', T_SCORE),
    M("score_sign_of_the_difference_flipped", "every paired difference is second minus first", SCORE_F, "VT.paired_scores(M, st, M.name_idx[a], M.name_idx[b])", "VT.paired_scores(M, st, M.name_idx[b], M.name_idx[a])", T_SCORE),
    M("score_statement_sides_flipped", "the statement holds when the interval is above 0", SCORE_F, '    if hi < 0:\n        return "holds', '    if lo > 0:\n        return "holds', T_SCORE),
    M("score_statement_inclusive", "an interval ending at 0 counts as excluding 0", SCORE_F, '    if hi < 0:\n        return "holds', '    if hi <= 0:\n        return "holds', T_SCORE),
    M("score_statement_against_plane_closing", "the statement uses T_k - C2", SCORE_F, 'c["kind"] == "T" and c["b"] == "C1" and c["pop"] == "all"', 'c["kind"] == "T" and c["b"] == "C2" and c["pop"] == "all"', T_SCORE),
    M("score_chain_masks_decide", "the chain's masks decide the statement as well", SCORE_F, '"decides": c["masks"] == "gt"', '"decides": True', T_SCORE),
    M("score_cluster_by_scene", "the bootstrap clusters are the scenes, not the categories", SCORE_F, 'meta = sub[keep][["scene", "gt_id", "sensor", "category", "true_vol_ml"]].reset_index(drop=True)',
      'meta = sub[keep][["scene", "gt_id", "sensor", "category", "true_vol_ml"]].assign(category=sub[keep]["scene"].to_numpy()).reset_index(drop=True)', T_SCORE),
    M("score_loss_rule_off", "an item without an S value stays in the contexts", SCORE_F, 'keep = pd.Series(ok).groupby(key.to_numpy()).transform("all").to_numpy() if need else np.ones(len(sub), bool)', "keep = np.ones(len(sub), bool)", T_SCORE),
    M("score_loss_rule_per_row", "an item missing under one sensor stays in under the other", SCORE_F, 'keep = pd.Series(ok).groupby(key.to_numpy()).transform("all").to_numpy() if need else np.ones(len(sub), bool)', "keep = ok if need else np.ones(len(sub), bool)", T_SCORE),
    M("score_f_not_needed", "an item without f stays in the contexts", SCORE_F, 'NEEDED = ("S_fuse", "f", "S_hid", "S_mid")', 'NEEDED = ("S_fuse", "S_hid", "S_mid")', T_SCORE),
    M("score_readout_weight", "RO_f075 and RO_fuse075 use the weight 0.25", SCORE_F, "W_RO = 0.75", "W_RO = 0.25", T_SCORE),
    M("score_readouts_swapped", "RO_f is S_fuse and RO_fuse is f", SCORE_F, 'V["RO_f"], V["RO_fuse"] = s["f"], s["S_fuse"]', 'V["RO_f"], V["RO_fuse"] = s["S_fuse"], s["f"]', T_SCORE),
    M("score_t1_plane_is_c1", "T1 is blended with the owner's blend instead of plane closing", SCORE_F, 'R2A.log_blend(V["C2"], v, float(w))', 'R2A.log_blend(V["C1"], v, float(w))', T_SCORE),
    M("score_t1_weight_on_the_arm", "the weight of T1 sits on S_mid", SCORE_F, 'R2A.log_blend(V["C2"], v, float(w))', 'R2A.log_blend(v, V["C2"], float(w))', T_SCORE),
    M("score_groups_swapped", "group I and group II exchange their categories", SCORE_F, 'grp.update({"I": freeze["groups"]["I_hollow_or_irregular"], "II": freeze["groups"]["II_compact"]})',
      'grp.update({"II": freeze["groups"]["I_hollow_or_irregular"], "I": freeze["groups"]["II_compact"]})', T_SCORE),
    M("score_first_all_rows_dropped", "the references on all items are not scored", SCORE_F, 'if basis == "first_all" and (not has_s or g != "all"):', "if True:", T_SCORE),
    M("score_seed_changed", "another seed", SCORE_F, 'seed = int(iv["seed"])', "seed = 1", T_SCORE),
    M("score_default_B_changed", "B = 5000 when none is given", SCORE_F, 'B = int(iv["B"]) if B is None else int(B)', "B = 5000 if B is None else int(B)", T_SCORE),
    M("score_truth_join_without_masks", "the truth is joined without the mask source", SCORE_F, "m = r.merge(t, on=KEY, how=\"inner\", suffixes=(\"\", \"_first\"), validate=\"one_to_one\")",
      "m = r.merge(t, on=[\"scene\", \"gt_id\", \"sensor\"], how=\"inner\", suffixes=(\"\", \"_first\"), validate=\"one_to_one\")", T_SCORE),
    M("score_refs_tolerance_loose", "the rows' C1, C2, R0 may differ from the first event's file by 1 %", SCORE_F, "rtol: float = 1e-12", "rtol: float = 1e-2", T_SCORE),
    M("score_single_use_off", "the event can be scored again", SCORE_F, "if (a.out / SINGLE_USE_FILE).exists():", "if False:", T_SCORE),
    M("score_independent_check_off", "the event is scored without the independent check", SCORE_F, '        if not chk["ok"]:\n            print(f"REFUSED: the independent check', '        if False:\n            print(f"REFUSED: the independent check', T_SCORE),
    M("score_independent_check_one_key", "only the first key of the independent check is required", SCORE_F, 'bad = [k for k in ("t1_choice_reproduced", "frozen_arm_point_scores_reproduced") if j.get(k) is not True]', 'bad = [k for k in ("t1_choice_reproduced",) if j.get(k) is not True]', T_SCORE),
    M("score_gate_first_tolerance_loose", "G-first accepts differences up to 1e-3", SCORE_F, "def gate_first(truth: pd.DataFrame, arms_ref: pd.DataFrame, cmp_ref: pd.DataFrame, freeze: dict | None = None, tol: float = 1e-9",
      "def gate_first(truth: pd.DataFrame, arms_ref: pd.DataFrame, cmp_ref: pd.DataFrame, freeze: dict | None = None, tol: float = 1e-3", T_SCORE),
    M("score_gate_dev_rounding_check_off", "G-dev accepts any value within the relative tolerance (no exact equality at the committed digits)", SCORE_F, 'return float(f"{b:.{digits}g}") == a and abs(a - b) <= tol * max(1.0, abs(a))', "return abs(a - b) <= tol * max(1.0, abs(a))", T_SCORE),
    M("score_gate_dev_digits", "G-dev compares at 6 significant digits", SCORE_F, "COMMITTED_DIGITS = 10 ", "COMMITTED_DIGITS = 6 ", T_SCORE),
    M("score_wide_table_c1_c2_swapped", "the wide table's d_c1 and d_c2 columns hold the differences to the other reference", SCORE_F, 'PAIR_REFS = (("c1", "C1"), ("c2", "C2"), ("r0", "R0"), ("t1", "T1"))', 'PAIR_REFS = (("c1", "C2"), ("c2", "C1"), ("r0", "R0"), ("t1", "T1"))', T_SCORE),
    M("score_wide_table_sensors_swapped", "the wide table's ip median is the v3b one", SCORE_F, 'row.update({f"n_{s}": p["n"], f"median_{s}": p["median_ape"],', 'row.update({f"n_{s}": p["n"], f"median_{s}": r["per_sensor"]["v3b" if s == "ip" else "ip"]["median_ape"],', T_SCORE),
    M("score_outputs_write_the_long_table", "tables.csv is the long (per sensor) table", SCORE_F, 'wide_table(res).to_csv(out / "tables.csv", index=False, float_format="%.10g")', 'arms_table(res).to_csv(out / "tables.csv", index=False, float_format="%.10g")', T_SCORE),
    # ---- the TEST mode of the runner and of the fits
    M("run_dev_cell_accepted_in_test_mode", "a DEV cell runs in the TEST mode", RUN_F, '        if c["split"] != "TEST":', "        if False:", T_FIT),
    M("run_test_mode_without_freeze", "the TEST mode runs without the freeze", RUN_F, "if a.freeze is None:", "if False:", T_FIT),
    M("run_test_mode_allows_oext", "the oracle mode runs in the TEST mode", RUN_F, 'if a.mode != "fit" or a.no_hid:', "if a.no_hid:", T_FIT),
    M("run_test_mode_allows_no_hid", "S_hid may be skipped in the TEST mode", RUN_F, 'if a.mode != "fit" or a.no_hid:', 'if a.mode != "fit":', T_FIT),
    M("run_test_rung_unchecked", "a rung other than B runs in the TEST mode", RUN_F, 'if c["rung"] != "B" or c["sensor"] not in ("ip", "v3b"):', "if False:", T_FIT),
    M("run_needed_not_passed", "the TEST cells keep every arm", RUN_F, '**({"needed": tuple(a.freeze_needed)} if test else {}))', "**{})", T_FIT),
    M("run_log_prints_volumes", "the job log of a TEST cell prints the volumes", RUN_F, 'summ = {k: ("none" if v.get("volume_ml") is None else "ok") for k, v in res.get("arms", {}).items()}',
      'summ = {k: (None if v.get("volume_ml") is None else round(v["volume_ml"], 1)) for k, v in res.get("arms", {}).items()}', T_FIT),
    M("run_freeze_needed_changed", "the freeze may need S_ext as well", RUN_F, 'TEST_NEEDED = ("S_fuse", "f", "S_hid")', 'TEST_NEEDED = ("S_fuse", "f", "S_hid", "S_ext")', T_FIT),
    M("fit_restrict_keeps_per_view_raw", "the per-view raw volumes are written on TEST", FIT_F, "        for k in PER_VIEW_NEVER_WRITTEN_ON_TEST:\n            rec.pop(k, None)\n", "        pass\n", T_FIT),
    M("fit_restrict_keeps_s_ext", "S_raw and S_ext are written on TEST", FIT_F, 'out["arms"] = {k: v for k, v in (out.get("arms") or {}).items() if k in keep}', 'out["arms"] = {k: v for k, v in (out.get("arms") or {}).items()}', T_FIT),
    M("fit_restrict_keeps_aligned", "the per-view aligned volume (= raw in pm mode) is written on TEST", FIT_F, 'PER_VIEW_NEVER_WRITTEN_ON_TEST = ("raw", "extent_matched", "aligned")', 'PER_VIEW_NEVER_WRITTEN_ON_TEST = ("raw", "extent_matched")', T_FIT),
    M("fit_restrict_loses_the_usable_flag", "the usable flag of the views is not written", FIT_F, 'rec["usable"] = "extent_matched" in rec', 'rec["usable"] = True', T_FIT),
    # ---- the leak guard
    M("leak_test_cells_pattern_dead", "the TEST harness cell JSONs are not in the TEST patterns", LEAK_F, 'r"/s3deasy/test/stock/cells(/|$)"', 'r"/s3deasy/XXtest/stock/cells(/|$)"', T_FIT),
    M("leak_first_event_dir_pattern_dead", "results/voldial/test is not in the TEST patterns", LEAK_F, 'r"/results/voldial/test(/|$)"', 'r"/results/voldial/XXtest(/|$)"', T_FIT),
    M("leak_arm_volume_files_pattern_dead", "the per-item files of the first event are not in the TEST patterns", LEAK_F, 'r"/(test|dev|dev_added)_arm_volumes[^/]*$"', 'r"/(test|dev|dev_added)_XXarm_volumes[^/]*$"', T_FIT),
    M("leak_test_patterns_checked_last", "the TEST patterns come after the general ones", LEAK_F, "for why, rx in TRUTH_TEST + TRUTH_ALWAYS:", "for why, rx in TRUTH_ALWAYS + TRUTH_TEST:", T_FIT),
    M("leak_test_patterns_not_used", "the TEST patterns are not consulted", LEAK_F, "for why, rx in TRUTH_TEST + TRUTH_ALWAYS:", "for why, rx in TRUTH_ALWAYS:", T_FIT),
    # ---- the replay identity and the fit gates
    M("identity_tolerance_loose", "the 1e-6 mL tolerance becomes 1e-3", ID_F, "TOL_ML = 1e-6", "TOL_ML = 1e-3", T_ID),
    M("identity_ids_unchecked", "the views' item ids are not compared", ID_F, 'if ids != [want] or (c["masks"] == "sam" and sam_items.get(c["scene"]) != want) or (c["masks"] == "gt" and int(r.gt_id) != want):', "if False:", T_ID),
    M("identity_carve_from_run1_only", "the forced-carve volume is run 1's even when run 2 exists", ID_F, "it, carve = r1.get(ids[0]), (r2 or r1).get(ids[0])", "it, carve = r1.get(ids[0]), r1.get(ids[0])", T_ID),
    M("identity_nan_equals_anything", "a NaN agrees with any volume", ID_F, "        return math.isnan(a) and math.isnan(b)\n    return abs(a - b) <= tol", "        return True\n    return abs(a - b) <= tol", T_ID),
    M("identity_stock_volume_without_zero_rule", "v_stock of an item without a volume is not 0", ID_F, 'v_stock=float(it.get("volume_ml") or 0.0)', 'v_stock=float(it.get("volume_ml"))', T_ID),
    M("gates_ignore_forbidden_outputs", "S_raw / S_ext in a cell JSON do not fail the gate", GATES_F, "and not forbidden and not extra_arms", "and not extra_arms", T_ID),
    M("gates_fail_on_hid_errors", "S_hid errors fail the gate", GATES_F, "n_error_files == 0 and not base", 'n_error_files == 0 and out["hid_errors"] == 0 and not base', T_ID),
    M("gates_ignore_freeze_hash", "cells of another freeze pass", GATES_F, "and not not_test and not bad_hash and", "and not not_test and", T_ID),
    M("gates_ignore_usable_flags", "usable flags that do not add up pass", GATES_F, "and not bad_hash and not usable_bad)", "and not bad_hash)", T_ID),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    for d in ("results", "scripts", "docs", ".git"):
        if (REPO / d).exists():
            os.symlink(REPO / d, dst / d)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/s3deasy/checks/mutants_stage3.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--shard", default="", help="i/n: run the mutants i, i + n, ... (parallel processes; each writes its own --out)")
    ap.add_argument("--merge", nargs="*", default=None, help="partial result files of the shards: write their union, in the order of MUTANTS, to --out")
    a = ap.parse_args(argv)
    if a.merge is not None:
        parts = [json.loads(Path(f).read_text()) for f in a.merge]
        by_id = {m["id"]: m for part in parts for m in part["mutants"]}
        missing = [m.id for m in MUTANTS if m.id not in by_id]
        if missing:
            print("missing in the parts:", missing)
            return 2
        res = [by_id[m.id] for m in MUTANTS]
        n_caught = sum(r["caught"] for r in res)
        out = {"n_mutants": len(res), "n_caught": n_caught, "caught_over_total": f"{n_caught}/{len(res)}", "survivors": [r["id"] for r in res if not r["caught"]], "mutants": res}
        a.out.write_text(json.dumps(out, indent=1))
        print(f"{n_caught} of {len(res)} mutants caught (merged) -> {a.out}")
        return 0 if n_caught == len(res) else 1
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    if a.shard:
        i, n = (int(x) for x in a.shard.split("/"))
        todo = todo[i::n]
    ids = [m.id for m in MUTANTS]
    assert len(ids) == len(set(ids)), "duplicate mutant ids"
    results, base_ok = [], {}
    for m in todo:
        key = " ".join(m.tests)
        if key not in base_ok:
            tmp = Path(tempfile.mkdtemp(prefix="s3e_mut3_"))
            try:
                copy_tree(tmp)
                rc, tail = run_tests(tmp, m.tests)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            base_ok[key] = rc == 0
            print(f"baseline [{key}]: {'pass' if rc == 0 else 'FAIL'}", flush=True)
            if rc != 0:
                print(tail)
                return 2
        tmp = Path(tempfile.mkdtemp(prefix="s3e_mut3_"))
        t0 = time.time()
        try:
            copy_tree(tmp)
            f = tmp / m.file
            src = f.read_text()
            if src.count(m.old) < m.nth:
                raise RuntimeError(f"mutant {m.id}: the old text occurs {src.count(m.old)} times in {m.file}, nth = {m.nth}")
            parts = src.split(m.old)
            f.write_text(m.old.join(parts[:m.nth]) + m.new + m.old.join(parts[m.nth:]))
            rc, tail = run_tests(tmp, m.tests)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        caught = rc != 0 and rc != 5
        failed = next((ln for ln in tail.splitlines() if ln.startswith("FAILED") or ln.startswith("ERROR")), tail.splitlines()[-1] if tail else "")
        results.append({"id": m.id, "desc": m.desc, "file": m.file, "tests": key, "caught": bool(caught), "returncode": rc, "first_failure": failed[:200], "seconds": round(time.time() - t0, 1)})
        print(f"{'CAUGHT ' if caught else 'MISSED '} {m.id}: {failed[:120]}", flush=True)
    n_caught = sum(r["caught"] for r in results)
    out = {"n_mutants": len(results), "n_caught": n_caught, "caught_over_total": f"{n_caught}/{len(results)}", "survivors": [r["id"] for r in results if not r["caught"]], "mutants": results}
    if not a.only or a.shard:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(out, indent=1))
    print(f"{n_caught} of {len(results)} mutants caught" + ("" if a.only else f" -> {a.out}"))
    return 0 if n_caught == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
