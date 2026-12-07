"""c2_arms_mutants: hand-made mutants of the arm scorer of the second sealed plate test (pipeline/eval/c2_arms.py, parts 1 to 3, version 5 and 6 readings) and of its two job scripts
(scripts/bouchet/frz_c2_arms.sbatch, scripts/bouchet/frz_c2_arms_stage2.sh; track MAIN/confirm2), each of which must be killed by the tests.

    PYTHONPATH=pipeline:. python3 -m tools.c2_arms_mutants [--out results/confirm2/arms/arms_mutants.json] [--only ID,ID] [--check] [--workers 8] [--timeout S] [--skip-baseline]

Run it as ONE background unit under the memory rule (at most 8 workers):
    systemd-run --user --unit=c2arms_mut --collect --wait flock /tmp/main_heavy.lock env PYTHONPATH=pipeline:. python3 -m tools.c2_arms_mutants --workers 8

For every mutant ONE exact source replacement (`old` must occur exactly once in the file) is applied to a COPY of the file in a private tree of symlinks to the repository (the working tree is never
touched; the test files and the mutated file are real copies in the tree, so that the tests find the copy of the module through their own location); the tests of the mutant's group are run there
(`pytest -x`, the two calorie development tests left out for speed) and the mutant is CAUGHT when pytest ends with test failures (exit 1) and names a failing test.  A mutant that makes the tests
unrunnable (collection error, usage error, exit code other than 0 and 1) is INVALID and counts as not caught; so does a time-out.  The unmutated tree must pass first (`--skip-baseline` omits it).
`--check` only verifies that every `old` occurs once.  The result file lists every mutant, whether it was caught and the first failing test; the exit code is 0 iff every mutant is caught.
Every survivor is either killed by a new test or shown equivalent (EQUIVALENT: the proof; the result file lists those under `equivalent`, apart from `caught` and `survivors`)."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MOD = "pipeline/eval/c2_arms.py"
ARMS_SH, STAGE2_SH = "scripts/bouchet/frz_c2_arms.sbatch", "scripts/bouchet/frz_c2_arms_stage2.sh"
MOD_TESTS = ["pipeline/tests/test_c2_arms_v6.py", "pipeline/tests/test_c2_arms_v5.py", "pipeline/tests/test_c2_arms.py", "pipeline/tests/test_c2_arms_cli.py"]
SCRIPT_TESTS = ["pipeline/tests/test_c2_arms_scripts.py"]
SKIP = {".git", ".claude", "graphify-out", "__pycache__", ".pytest_cache", "node_modules"}


@dataclass
class Mutant:
    id: str
    desc: str
    file: str
    old: str
    new: str

    @property
    def tests(self) -> list:
        return MOD_TESTS if self.file == MOD else SCRIPT_TESTS


def M(id, desc, old, new, file=MOD):
    return Mutant(id, desc, file, old, new)


MUTANTS = [
    # ---- stage 1: limits, bands, identity of rows and plates
    M("limit_pass_ceil", "the pass limit rounds up", "return (PASS_PERCENT * n) // 100, (FALLBACK_PERCENT * n) // 100", "return (PASS_PERCENT * n + 99) // 100, (FALLBACK_PERCENT * n) // 100"),
    M("limit_fallback_ceil", "the fallback limit rounds up", "return (PASS_PERCENT * n) // 100, (FALLBACK_PERCENT * n) // 100", "return (PASS_PERCENT * n) // 100, (FALLBACK_PERCENT * n + 99) // 100"),
    M("status_fallback_limit_ge", "NOT TESTED already at the fallback limit", "if (not median_equal) or n_failed > lim_fallback:", "if (not median_equal) or n_failed >= lim_fallback:"),
    M("status_median_ignored", "a differing median of R0 does not end in NOT TESTED", "if (not median_equal) or n_failed > lim_fallback:", "if n_failed > lim_fallback:"),
    M("status_pass_lt", "PASSED only below the pass limit", "return ST_PASS if n_failed <= lim_pass else ST_FALLBACK", "return ST_PASS if n_failed < lim_pass else ST_FALLBACK"),
    M("bands_pass_3", "the pass band is 3 percent", "PASS_PERCENT, FALLBACK_PERCENT = 2, 10", "PASS_PERCENT, FALLBACK_PERCENT = 3, 10"),
    M("bands_fallback_15", "the fallback band is 15 percent", "PASS_PERCENT, FALLBACK_PERCENT = 2, 10", "PASS_PERCENT, FALLBACK_PERCENT = 2, 15"),
    M("limit_n_from_items", "n of the bands is the number of scored items", "lim_pass, lim_fallback = stage1_limits(len(p))", "lim_pass, lim_fallback = stage1_limits(len(j.items))"),
    M("above_pass_limit_ge", "above_pass_limit is true at the limit", '"above_pass_limit": bool(n_fail > lim_pass)', '"above_pass_limit": bool(n_fail >= lim_pass)'),
    M("k_on_fallback_always", "k is the failed plates also for PASSED roots", '"k_on_fallback": (n_fail if status == ST_FALLBACK else 0)', '"k_on_fallback": n_fail'),
    M("published_median_last", "the published median of R0 is the last value of the list", 'pub_med = float(published["absolute"][ARM_NAME]["median_ape"][0])', 'pub_med = float(published["absolute"][ARM_NAME]["median_ape"][-1])'),
    M("median_tolerance_loose", "the median of R0 may differ by 1e-3", "median_ok = bool(abs(med - pub_med) <= MEDIAN_ATOL)", "median_ok = bool(abs(med - pub_med) <= 1e-3)"),
    M("median_atol_1e6", "MEDIAN_ATOL is 1e-6", "MEDIAN_ATOL = 1e-9", "MEDIAN_ATOL = 1e-6"),
    M("item_rtol_1e5", "the item tolerance is 1e-5", "ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-6, 1e-6, 1e-12", "ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-5, 1e-6, 1e-12"),
    M("plate_rtol_1e5", "the plate tolerance is 1e-5", "ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-6, 1e-6, 1e-12", "ID_RTOL, PLATE_RTOL, ID_ATOL = 1e-6, 1e-5, 1e-12"),
    M("rel_equal_min", "the tolerance is set by the smaller value", "rtol * np.maximum(np.abs(a), np.abs(b))", "rtol * np.minimum(np.abs(a), np.abs(b))"),
    M("rel_equal_nonfinite_passes", "two infinite values are equal", "np.isfinite(a) & np.isfinite(b) & ((a == b)", "((a == b)"),
    M("plate_failed_more_rows_only", "a plate fails only with more rows than kept items", 'plates["plate_failed"] = (n_rows > n_pub) | ((n_rows == n_pub) & ~total_ok)', 'plates["plate_failed"] = (n_rows > n_pub)'),
    M("plate_failed_total_only", "a plate fails only on its total", 'plates["plate_failed"] = (n_rows > n_pub) | ((n_rows == n_pub) & ~total_ok)', 'plates["plate_failed"] = ((n_rows == n_pub) & ~total_ok)'),
    M("plate_failed_ge", "equal row counts fail the plate", 'plates["plate_failed"] = (n_rows > n_pub) | ((n_rows == n_pub) & ~total_ok)', 'plates["plate_failed"] = (n_rows >= n_pub) | ((n_rows == n_pub) & ~total_ok)'),
    M("fallback_needs_two_items", "a plate is a fallback plate from two unserved items", 'plates["fallback"] = plates["n_fallback_items"].to_numpy(int) > 0', 'plates["fallback"] = plates["n_fallback_items"].to_numpy(int) > 1'),
    M("rowfit_or", "a row is fit if the flag or the volume agrees", 'tv["rowfit"] = tv["id_pass"].to_numpy(bool) & tv["vhat_match"].to_numpy(bool)', 'tv["rowfit"] = tv["id_pass"].to_numpy(bool) | tv["vhat_match"].to_numpy(bool)'),
    M("rowfit_ignores_volume", "the comparison with R0 does not decide", 'tv["rowfit"] = tv["id_pass"].to_numpy(bool) & tv["vhat_match"].to_numpy(bool)', 'tv["rowfit"] = tv["id_pass"].to_numpy(bool)'),
    M("served_ignores_plate", "a failed plate still serves its rows", 'tv["served"] = tv["rowfit"].to_numpy(bool) & ~np.array([pf[s] for s in tv["scene"]], bool)', 'tv["served"] = tv["rowfit"].to_numpy(bool)'),
    M("vhat_match_with_itself", "v_stock is compared with itself", 'tv["vhat_match"] = rel_equal(tv["v_stock"].to_numpy(float), tv["r0v"].to_numpy(float))', 'tv["vhat_match"] = rel_equal(tv["v_stock"].to_numpy(float), tv["v_stock"].to_numpy(float))'),
    M("r0_missed_item_one", "a missed item has R0 volume 1", 'it["fallback"] = found & ~it["served"].to_numpy(bool)\n    it["V_R0"] = np.where(found, it["V_hat"].to_numpy(float), 0.0)', 'it["fallback"] = found & ~it["served"].to_numpy(bool)\n    it["V_R0"] = np.where(found, it["V_hat"].to_numpy(float), 1.0)'),
    M("published_total_minus", "the published plate total uses the wrong sign", 'published_total = plates["true_total"].to_numpy(float) * (1.0 + plates["tot_v_sgn"].to_numpy(float) / 100.0)', 'published_total = plates["true_total"].to_numpy(float) * (1.0 - plates["tot_v_sgn"].to_numpy(float) / 100.0)'),
    M("residual_plus", "the residual of a fallback plate is added", 'plates["residual"] = np.where(plates["fallback"].to_numpy(bool), published_total - served_vs, 0.0)', 'plates["residual"] = np.where(plates["fallback"].to_numpy(bool), published_total + served_vs, 0.0)'),
    M("plate_error_plus_one", "the recomputed plate error has the wrong sign", 'ape_re = 100.0 * np.abs(sum_vs / plates["true_total"].to_numpy(float) - 1.0)', 'ape_re = 100.0 * np.abs(sum_vs / plates["true_total"].to_numpy(float) + 1.0)'),
    M("plate_total_from_replay", "the plate total of R0 is summed from the replay's v_stock", 'served_vs = tv.assign(_v=np.where(tv["served"], tv["r0v"], 0.0))', 'served_vs = tv.assign(_v=np.where(tv["served"], tv["v_stock"], 0.0))'),
    M("is_row_inverted", "the rows are the kept items that are no rows", 'tv["is_row"] = tv["ref_gid"].notna()', 'tv["is_row"] = tv["ref_gid"].isna()'),
    M("r0_nonrow_volume_ml_first", "the run file's volume_ml before volume_pipeline_ml", 'pipe = np.where(np.isfinite(runs["volume_pipeline_ml"].to_numpy(float)), runs["volume_pipeline_ml"].to_numpy(float), runs["volume_ml"].to_numpy(float))',
      'pipe = np.where(np.isfinite(runs["volume_ml"].to_numpy(float)), runs["volume_ml"].to_numpy(float), runs["volume_pipeline_ml"].to_numpy(float))'),
    M("r0_row_from_replay", "R0 of a row item is the replay's v_stock", 'r0 = np.where(tv["is_row"].to_numpy(bool), tv["ref_vhat"].to_numpy(float), np.nan)', 'r0 = np.where(tv["is_row"].to_numpy(bool), tv["v_stock"].to_numpy(float), np.nan)'),
    M("crash_status_only_ok", "infra_rerun_ok counts as crashed", 'CRASH_FREE_STATUS = ("ok", "infra_rerun_ok")', 'CRASH_FREE_STATUS = ("ok",)'),
    M("crash_status_old_reading", "only pipeline_failure counts as crashed", '~plates["status"].isin(CRASH_FREE_STATUS)', 'plates["status"] == "pipeline_failure"'),
    # ---- the identity verdict of a replay row, amendment A1, the carve (R1, R2, R12)
    M("a1_envelope_strict", "an envelope of exactly 0 is not A1", "return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)", "return ~np.isfinite(vp) & np.isfinite(ve) & (ve < 0.0)"),
    M("a1_plane_volume_one", "an A1 row takes 1 mL as plane volume", "np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), ve, np.nan))", "np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), 1.0, np.nan))"),
    M('verdict_equality_on_every_path', 'the A1 equality with v_env is asked on the carve path too', 'a1 & other & (~plane_path | eq)', 'a1 & other & eq'),
    M('verdict_a1_ignores_flags', 'an A1 row passes whatever its status and conflict flags', 'a1 & other & (~plane_path | eq)', 'a1 & (~plane_path | eq)'),
    M('verdict_a1_plane_equality_dropped', 'no equality with v_env on the plane path', 'a1 & other & (~plane_path | eq)', 'a1 & other'),
    M('verdict_ignores_identity_pass', "a row with a plane volume passes whatever the replay's flag says", 'np.isfinite(vp) & status_ok & tv["identity_pass"].astype(bool).to_numpy())', 'np.isfinite(vp) & status_ok)'),
    M("verdict_finite_dropped", "a v_stock that is not finite passes", 'finite = np.isfinite(tv["v_stock"].to_numpy(float)) & np.isfinite(used)', "finite = np.ones(len(tv), bool)"),
    M("verdict_equality_with_carve", "the A1 equality compares v_stock with v_carve", 'eq = rel_equal(tv["v_stock"].to_numpy(float), ve)', 'eq = rel_equal(tv["v_stock"].to_numpy(float), vcarve)'),
    M("carve_ok_or", "the carve counts as computed if either condition holds", 'carve_ok = tv["carve_available"].astype(bool).to_numpy() & np.isfinite(vcarve)', 'carve_ok = tv["carve_available"].astype(bool).to_numpy() | np.isfinite(vcarve)'),
    M("carve_used_raw", "CV takes v_carve whatever carve_available says", '"v_carve_used": np.where(carve_ok, vcarve, used)', '"v_carve_used": vcarve'),
    M("stage2_cv_raw_carve", "the arms read the raw v_carve", 'tv.loc[srv, "r0v"], tv.loc[srv, "v_carve_used"], tv.loc[srv, "v_plane_used"]', 'tv.loc[srv, "r0v"], tv.loc[srv, "v_carve"], tv.loc[srv, "v_plane_used"]'),
    M("stage2_r0_from_replay", "the R0 arm reads the replay's v_stock", 'tv.loc[srv, "r0v"], tv.loc[srv, "v_carve_used"], tv.loc[srv, "v_plane_used"]', 'tv.loc[srv, "v_stock"], tv.loc[srv, "v_carve_used"], tv.loc[srv, "v_plane_used"]'),
    M("carve_substituted_served_or", "the count of substituted rows counts every row", '"carve_substituted_served": int((tv["carve_substituted"] & tv["served"]).sum())', '"carve_substituted_served": int((tv["carve_substituted"] | tv["served"]).sum())'),
    # ---- the arms
    M("blend_weight_swapped", "the blend weighs the carve volume by 0.75", "W_PLANE = 0.75", "W_PLANE = 0.25"),
    M("blend_arguments_swapped", "the blend takes the carve volume first", '"C1": log_blend(vp, vc, W_PLANE)', '"C1": log_blend(vc, vp, W_PLANE)'),
    M("cv_c2_swapped", "CV and C2 are swapped", 'return {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_PLANE)}', 'return {"R0": vs, "CV": vp, "C2": vc, "C1": log_blend(vp, vc, W_PLANE)}'),
    M("cap_area_height_swapped", "the cap reads the height as area", "FT.thin_arm(np.asarray(vx, float), np.asarray(area, float), np.asarray(height, float), cls, t, H, L, True)", "FT.thin_arm(np.asarray(vx, float), np.asarray(height, float), np.asarray(area, float), cls, t, H, L, True)"),
    M("cap_variant_s1", "the cap class is S1", 'CAP_VARIANT = "S2"', 'CAP_VARIANT = "S1"'),
    # ---- the kept table and path K
    M("kept_vstock_from_replay", "the kept table's denominator is the replay's v_stock", 'kept["v_stock"] = fallback_v', 'kept["v_stock"] = np.where(kept["has_row"], kept["tv_v_stock"], fallback_v)'),
    M("kept_fallback_swapped", "the published volumes of rows and non-rows are swapped", 'fallback_v = np.where(kept["is_row"].to_numpy(int) == 1, kept["V_hat"].to_numpy(float), pipe)', 'fallback_v = np.where(kept["is_row"].to_numpy(int) == 1, pipe, kept["V_hat"].to_numpy(float))'),
    # ---- labels, sentences, words, names
    M("min_changed_19", "HA3 needs 19 changed items", "MIN_CHANGED = 20", "MIN_CHANGED = 19"),
    M("min_changed_scenes_7", "HA3 needs 7 scenes", "MIN_CHANGED_SCENES = 8", "MIN_CHANGED_SCENES = 7"),
    M("not_supported_margin", "NOT SUPPORTED needs L above -1", "NOT_SUPPORTED_MARGIN = -2.0", "NOT_SUPPORTED_MARGIN = -1.0"),
    M("plates_word_k2", "the singular is for k = 2", "if int(k) == 1 else", "if int(k) == 2 else"),
    M("pair_tail_includes_0", "the clause is 'includes 0'", 'tail = "does not lie wholly below 0"', 'tail = "includes 0"'),
    M("pair_first_sentence_27", "the first fixed sentence names 27 families", "; the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0", "; the interval that treats the 27 food families as the unit also excludes 0"),
    M("pair_disagree_equal", "the pair disagrees when the positions are equal", 'out["disagree_about_0"] = bool(pos(L, U) != pos(LF, UF))', 'out["disagree_about_0"] = bool(pos(L, U) == pos(LF, UF))'),
    M("fallback_note_join", "several roots are joined by commas", '"; ".join(f"with {plates_on_fallback(k)} ({ctx.stage1[r][\'root\']})" for r, k in named)', '", ".join(f"with {plates_on_fallback(k)} ({ctx.stage1[r][\'root\']})" for r, k in named)'),
    M("fallback_note_zero_roots", "a root with k = 0 is named", "named = [(r, k) for r, k in named if k > 0]", "named = [(r, k) for r, k in named if k >= 0]"),
    M("first_test_name_fh3", "H3a is named FH3", '"H3a": "FH3a"', '"H3a": "FH3"'),
    # ---- the sealed layout and the refusals of score
    M("sealed_block_absent_accepted", "a manifest without the block is accepted without the option", "if not sm and not development_replay:", "if not sm and development_replay:"),
    M("sealed_no_manifest_accepted", "a roots file without a manifest is accepted without the option", "elif not development_replay:", "elif development_replay:"),
    M("sealed_exit_missing_accepted", "a block without the exit decision is accepted", "return [\"the replay's manifest has a sealed_mode block without the exit decision: the root is refused\"]", "return []"),
    M("score_output_exists_allowed", "score may write into an existing output directory", "if out.exists():", "if False:"),
    M("identity_inputs_unchecked", "an identity record for other inputs is accepted", 'if doc.get("inputs") != input_hashes(spec):', "if False:"),
    M("identity_recomputation_unchecked", "stage 1 recomputed in score may differ from its record", 'if rec["status"] != old["status"] or rec["failing_plates"] != old["failing_plates"] or rec["plates_failing"] != old["plates_failing"]:', "if False:"),
    M("d6t_r0_needs_scored_repeats", "D6t of R0 needs the arms of the repeats scored", 'ok = ctx.has_r0("main") and ctx.has_r0("rep2") and ctx.has_r0("rep3")', 'ok = ctx.has_r0("main") and ctx.has("rep2") and ctx.has("rep3")'),
    M("summary_json_first", "summary_arms.json is written before the markdown", '    (out / "summary_arms.md").write_text(render_md(_clean(summary)))\n    (out / "summary_arms.json").write_text(json.dumps(_clean(summary), indent=1))',
      '    (out / "summary_arms.json").write_text(json.dumps(_clean(summary), indent=1))\n    (out / "summary_arms.md").write_text(render_md(_clean(summary)))'),
    # ---- the batch script
    M("sh_gate_outcome_not_fail", "a gate record that is not PASS (exit 11 of c2_gate_record) does not refuse", '*) c2_refuse "the gate\'s record $f is not PASS', '*) true || c2_refuse "the gate\'s record $f is not PASS', ARMS_SH),
    M("sh_gate_fail_as_missing", "a FAIL record is treated like a missing one: env-check instead of a refusal", "    10)\n", "    10|11)\n", ARMS_SH),
    M("sh_started_not_recorded", "the record of the job does not say when it started", 'echo "started=$(date -Is)"; echo "stage=1"; echo "marker=taken', 'echo "started="; echo "stage=1"; echo "marker=taken', ARMS_SH),
    M("sh_marker_without_date", "the first line of the marker does not say when the job started", 'c2_once_take "$ONCE" "FIRST $(date -Is) job=', 'c2_once_take "$ONCE" "FIRST job=', ARMS_SH),
    M("sh_rerun_not_detected", "the job does not see that the kit's release was made", 'RERUN=""; if c2_stage2_released "$ONCE"; then', 'RERUN=""; if false; then', ARMS_SH),
    M("sh_rerun_note_dropped", "the job's record does not quote the release", '[ -z "$RERUN" ] || note "stage 2 RE-RUN', 'true || note "stage 2 RE-RUN', ARMS_SH),
    M("sh_stage2_start_not_noted", "the job of a second command does not record that it started", 'note "job ${SLURM_JOB_ID:-none} started (stage 2', 'true "job ${SLURM_JOB_ID:-none} started (stage 2', ARMS_SH),
    M("sh_gate_seal_unchecked", "the seal's sha256 is not handed to the kit's check", 'c2_gate_record "$BASE" "$want"', 'c2_gate_record "$BASE"', ARMS_SH),
    M("sh_envcheck_any_exit", "env-check exit codes up to 5 pass", '[ $rc -eq 0 ] || c2_refuse "the gate\'s record $f is missing', '[ $rc -le 5 ] || c2_refuse "the gate\'s record $f is missing', ARMS_SH),
    M("sh_envcheck_skipped", "env-check is not run when the gate's record is missing", '"$PY" -u -m eval.c2_seal env-check "$SEAL" --workers 8 --out "$GATE_TMP/GATE_ENV_CHECK.json"; rc=$?', "rc=0", ARMS_SH),
    M("sh_verdict_swapped", "exit 0 of identity means not every root passed", "case $rc in 0) V=all_pass;; 2) V=not_all_pass;;", "case $rc in 0) V=not_all_pass;; 2) V=all_pass;;", ARMS_SH),
    M("sh_marker_not_taken", "the marker is not taken", 'c2_once_take "$ONCE" "FIRST', 'true "$ONCE" "FIRST', ARMS_SH),
    M("sh_arms_exists_ok", "an existing arms directory does not refuse", '[ ! -e "$ARMS" ] || c2_refuse "$ARMS exists: it is the output of an earlier launch" 3', "true", ARMS_SH),
    M("sh_stage1_done_not_written", "the STAGE1_DONE line is not written", 'c2_stage1_done "$ONCE" "verdict=$V roots=$ST"', 'true "$ONCE" "verdict=$V roots=$ST"', ARMS_SH),
    M("sh_stage2_not_taken_in_job", "the lock of stage 2 is not taken in the job of stage 1", 'c2_stage2_take "$ONCE" "same job', 'true "$ONCE" "same job', ARMS_SH),
    M("sh_not_all_pass_inverted", "the stop after stage 1 is inverted: the job ends when every root passed", 'if [ "$V" != all_pass ] && [ "$V" != no_replay ]; then', 'if [ "$V" = all_pass ] || [ "$V" = no_replay ]; then', ARMS_SH),
    M("sh_not_all_pass_exit_2", "the job fails when stage 1 ended without every root passed", '[<repair record json>]"\n    exit 0\n', '[<repair record json>]"\n    exit 2\n', ARMS_SH),
    M("sh_no_replay_not_passed", "roots without their replay files are not named to layout", '${NOREP:+--no-replay "$NOREP"}', "", ARMS_SH),
    M("sh_main_input_unchecked", "a missing main output does not refuse", '[ -s "$BASE/main/score/summary.json" ] || c2_refuse', "true || c2_refuse", ARMS_SH),
    M("sh_summary_unchecked", "a stage 2 without summary file is a success", '[ -s "$ARMS/stage2/summary_arms.json" ] || fail', "true || fail", ARMS_SH),
    M("sh_identity_failure_continues", "a refused stage 1 goes on as not passed", '*) fail "identity (stage 1) exited $rc: it refused or failed" 1;;', "*) V=not_all_pass;;", ARMS_SH),
    M("sh_repair_identity_unchecked", "a failed stage 1 after the repair goes on", '{ [ $rc -eq 0 ] || [ $rc -eq 2 ]; } || fail "identity after the repair', 'true || fail "identity after the repair', ARMS_SH),
    M("sh_repair_record_dropped", "the repair record is not handed on", 'REPAIR="$ARMS_REPAIR_RECORD"', 'REPAIR=""', ARMS_SH),
    M("sh_stage2_output_exists_ok", "an existing stage 2 output does not refuse", '[ ! -e "$ARMS/stage2" ] || c2_refuse "the output of stage 2 ($ARMS/stage2) exists" 3', "true", ARMS_SH),
    M("sh_record_unchecked", "stage 2 by a person needs no written record", '[ -s "$RECORD" ] || c2_refuse "stage 2 needs the written record', 'true || c2_refuse "stage 2 needs the written record', ARMS_SH),
    M("sh_score_reads_old_identity", "score reads stage 1 before the repair", '--identity "$IDDIR"', '--identity "$ARMS/stage1"', ARMS_SH),
    M("sh_score_without_seal", "score is not given the seal", '--hold-list "$HOLD" --seal "$SEAL"', '--hold-list "$HOLD"', ARMS_SH),
    # ---- the second command
    M("s2_usage_unchecked", "no record argument is allowed", '[ -n "$RECORD" ] || c2_refuse "usage:', 'true || c2_refuse "usage:', STAGE2_SH),
    M("s2_record_file_unchecked", "a record that is not a file is allowed", '[ -f "$RECORD" ] && [ -s "$RECORD" ] || c2_refuse', "true || c2_refuse", STAGE2_SH),
    M("s2_verdict_unchecked", "stage 2 may be started after every root passed", "if grep -q '^STAGE1_DONE .*verdict=not_all_pass' \"$ONCE\"; then :", "if true; then :", STAGE2_SH),
    M("s2_release_not_admitted", "a stage 2 that died in the job of stage 1 is not admitted after the kit's release", 'elif c2_stage2_released "$ONCE"; then :', 'elif false; then :', STAGE2_SH),
    M("s2_all_pass_always_admitted", "stage 2 may be started after every root passed whether or not a release was made", 'elif c2_stage2_released "$ONCE"; then :', 'elif true; then :', STAGE2_SH),
    M("s2_stage1_done_unchecked", "stage 2 may be started before stage 1 finished", "grep -q '^STAGE1_DONE ' \"$ONCE\" || c2_refuse \"stage 1 did not finish", 'true || c2_refuse "stage 1 did not finish', STAGE2_SH),
    M("s2_lock_unchecked", "an existing lock does not refuse", '[ ! -e "$ONCE.STAGE2" ] ||', "true ||", STAGE2_SH),
    M("s2_output_exists_unchecked", "an existing stage 2 output does not refuse", '[ ! -e "$BASE/arms/stage2" ] ||', "true ||", STAGE2_SH),
    M("s2_stage_flag_1", "the job is submitted as stage 1", "ARMS_STAGE=2,", "ARMS_STAGE=1,", STAGE2_SH),
    M("s2_repair_not_forwarded", "the repair record is not forwarded", "${REPAIR:+,ARMS_REPAIR_RECORD=$REPAIR}", "", STAGE2_SH),
    M("s2_marker_unchecked", "no marker is needed", '[ -s "$ONCE" ] || c2_refuse "no marker', 'true || c2_refuse "no marker', STAGE2_SH),
    M("s2_comma_unchecked", "a comma in a path is allowed", "*,*) c2_refuse", "*,*) true", STAGE2_SH),
    M("s2_repair_file_unchecked", "a repair record that is not a file is allowed", 'if [ -n "$REPAIR" ]; then [ -f "$REPAIR" ] && [ -s "$REPAIR" ] || c2_refuse', 'if [ -n "$REPAIR" ]; then true || c2_refuse', STAGE2_SH),
    # ---- DECISIONS_10 (worker 6): a replay record that does not verify, no root with a replay, S13 beside the labels, the seal's lists
    M("split_probs_empty", "no replay record ever fails", '        probs = {k: list(p) for k, p in verify_root(s, development_replay, only=REPLAY_RECORDS).items() if p}', "        probs = {}"),
    M("split_tv_only", "a sealed_mode block without the exit decision is not a failed replay record", "verify_root(s, development_replay, only=REPLAY_RECORDS)", 'verify_root(s, development_replay, only=("tv_sha256",))'),
    M("split_reads_chain_record", "a chain root's rows.sha256 demotes the replay instead of refusing", "verify_root(s, development_replay, only=REPLAY_RECORDS)", "verify_root(s, development_replay)"),
    M("no_replay_statement_changed", "the statement of the no-replay record", 'NO_REPLAY_STATEMENT = "no root has a replay: the arithmetic arms are NOT TESTED"', 'NO_REPLAY_STATEMENT = "no root has a replay: the arithmetic arms are TESTED"'),
    M("identity_no_root_refuses", "stage 1 refuses when no root has a replay", "        return write_no_replay_record(roots, out_dir, mods, rep, log)", '        _fail("REFUSED: no root of the roots file has a replay")'),
    M("score_demoted_after_record_silent", "a replay that verified at stage 1 and fails at stage 2 is demoted without a refusal", "        if identity_path(ident_dir, n).exists():", "        if False:"),
    M("missing_reason_dropped", "the reason of a demoted root is not in not_scored", """for k, p in nc.items())})" if nc else "")""", """for k, p in nc.items())})" if False else "")"""),
    M("s13_all_key_dropped", "no `all` entry where several roots are on the fallback", "        if len(got) > 1:", "        if len(got) > 5:"),
    M("s13_items_kept", "S13 keeps the failed plates' items and drops the others", 'j.items[~j.items["scene"].isin(bad)]', 'j.items[j.items["scene"].isin(bad)]'),
    M("s13_plates_kept", "S13 leaves the failed plates in the plate totals", 'j.plates[~j.plates["scene"].isin(bad)].reset_index(drop=True)', "j.plates.reset_index(drop=True)"),
    M("s13_not_printed", "summary_arms.md has no S13 section", "    sl = s13_lines(summary)", "    sl = []"),
    M("s13_main_only", "S13 is computed for main only", '    fb = {r: set(ctx.J[r].facts["fallback_plates"]) for r in ctx.J if fallback_k(ctx, r) > 0 and ctx.J[r].facts["fallback_plates"]}', '    fb = {r: set(ctx.J[r].facts["fallback_plates"]) for r in ctx.J if r == "main" and fallback_k(ctx, r) > 0 and ctx.J[r].facts["fallback_plates"]}'),
    M("s13_keyed_by_role", "the S13 key is the role, not the root's name", '        sets = {ctx.stage1[r]["root"]: (r,) for r in got}', "        sets = {r: (r,) for r in got}"),
    M("s13_flags_read_main", "every flag's S13 reads root main", 'put(rec[fl["n"]], (fl["role"],), lambda', 'put(rec[fl["n"]], ("main",), lambda'),
    M("layout_list_ignored", "layout ignores the seal's per-root list", "            if own is not None and own.is_file():", "            if False:"),
    M("layout_default_t0", "the default list name is T0", 'lists_dir=None, list_name="T2") -> dict:', 'lists_dir=None, list_name="T0") -> dict:'),
    M("truth_error_propagates", "a gt.json that cannot be read stops the run", '        return None, f"not read ({type(e).__name__}: {str(e)[:200]})"', "        raise"),
    M("truth_status_not_recorded", "the truth status is not in the summary", '"truth_columns": truth_status,', '"truth_columns": {},'),
    M("sh_lists_dir_not_passed", "layout gets no lists directory", '${HAVE_LISTS:+--lists-dir "$LISTS" --list-name "$LIST_NAME"}', "", ARMS_SH),
    M("sh_list_name_t0", "the job names the T0 lists", "; LIST_NAME=T2", "; LIST_NAME=T0", ARMS_SH),
    M("sh_no_replay_all_pass", "the no-replay verdict is all_pass", 'V=no_replay; ST="none', 'V=all_pass; ST="none', ARMS_SH),
    M("sh_no_replay_stops_job", "the job stops after stage 1 when no root has a replay", 'if [ "$V" != all_pass ] && [ "$V" != no_replay ]; then', 'if [ "$V" != all_pass ]; then', ARMS_SH),
    M("sh_lists_note_dropped", "arms_job.txt does not name the scene lists", 'echo "scene_lists=$LISTNOTE"; ', "", ARMS_SH),
    M("deviations_dropped", "the deviations passed to score are not in the summary", '"deviations": [{"root": "all", "what": str(x)} for x in deviations],', '"deviations": [],'),
    M("plate_reasons_dropped", "stage 1's record has no reason per failed plate", '"failing_plate_reasons": j.facts["plate_fail_reasons"],', '"failing_plate_reasons": {},'),
    M("item_reasons_dropped", "stage 1's record has no reason per failed item", '"failing_item_reasons": [[d["scene"], d["gid"], d["reason"]] for d in j.facts["items_listed_failing"]],', '"failing_item_reasons": [],'),
    M("c1_label_old_text", "the C1 label reads F(v_carve) again", "0.25 ln F(CV)), CV = the forced carve volume", "0.25 ln F(v_carve)), CV = the forced carve volume"),
    M("sh_deviation_not_passed", "a lost gate is not passed to score as a deviation", '''${GATE_TMP:+--deviation "the gate's record was missing: the arm scorer's job made the weights and environment check itself and it passed (8.3)"}''', "", ARMS_SH),
    M("verdict_status_not_read", "a plain row's row and cell status are not read", 'np.isfinite(vp) & status_ok & tv["identity_pass"].astype(bool).to_numpy())', 'np.isfinite(vp) & tv["identity_pass"].astype(bool).to_numpy())'),
    M("verdict_cell_status_not_read", "the cell status is not read", '''status_ok = ((tv["row_status"].astype(str) == "ok") & (tv["cell_status"].astype(str) == "ok")).to_numpy()''', '''status_ok = ((tv["row_status"].astype(str) == "ok")).to_numpy()'''),
    M("verdict_a1_needs_carve", "an A1 row needs a finite v_carve again", "np.where(a1, a1 & other & (~plane_path | eq),", "np.where(a1, a1 & other & np.isfinite(vcarve) & (~plane_path | eq),"),
    M('consensus_two_found_in_one', 'an item found in one of two captures counts as found', '    return cons["found_n"].to_numpy(int) >= 2', '    return cons["found_n"].to_numpy(int) >= 1'),
    M('consensus_rule_for_three', 'an item counts as found only if found in ALL of three captures', '    return cons["found_n"].to_numpy(int) >= 2', '    return cons["found_all"].to_numpy(bool)'),
    M('consensus_two_half_volume_zeroed', 'an item found in one of two captures has volume 0 (the earlier reading of rule 3)', '    out["found_n"] = np.sum(np.stack([d["found"].to_numpy(int) == 1 for d in dfs], axis=1), axis=1)\n    return out\n', '    out["found_n"] = np.sum(np.stack([d["found"].to_numpy(int) == 1 for d in dfs], axis=1), axis=1)\n    if len(dfs) == 2:\n        for arm in arms:\n            out[f"C_{arm}"] = np.where(out["found_all"].to_numpy(bool), out[f"C_{arm}"].to_numpy(float), 0.0)\n    return out\n'),
    M('a1_row_needs_no_finite_vstock', 'an A1 row passes with a v_stock that is not finite', '    ok = finite & np.where(a1, a1 & other & (~plane_path | eq), np.isfinite(vp) & status_ok & tv["identity_pass"].astype(bool).to_numpy())', '    ok = np.where(a1, np.isfinite(used) & a1 & other & (~plane_path | eq), finite & np.isfinite(vp) & status_ok & tv["identity_pass"].astype(bool).to_numpy())'),
    M('s12_found_any_of_two', 'S12 takes the signed median over the items found in at least one capture', '        fn = consensus_found(cons)\n', '        fn = cons["found_n"].to_numpy(int) >= 1\n'),
    # ---- DECISIONS_13 d, e, f
    M("gp_disagree_takes_first_path", "a plate whose replay rows disagree about the gate path takes the first one (it is put in a stratum)", 'lambda x: x[0] if len(x) == 1 else GP_DISAGREE', 'lambda x: x[0]'),
    M("gp_no_row_in_a_stratum", "a plate with no replay row is put in the carve stratum", '.fillna(GP_NONE)', '.fillna("carve")'),
    M("s7_count_no_row_dropped", "S7 does not count the plates with no replay row", '"plates_without_replay_row": int((pp == GP_NONE).sum())', '"plates_without_replay_row": 0'),
    M("s7_count_disagree_dropped", "S7 does not count the plates whose rows disagree", '"plates_with_disagreeing_rows": int((pp == GP_DISAGREE).sum())', '"plates_with_disagreeing_rows": 0'),
    M("s7_count_items_all", "S7 counts every scored item as being in no stratum", '"n_scored_items": int(out_it.sum())', '"n_scored_items": int(len(gp))'),
    M("s7_count_plates_not_ored", "S7's plates in no stratum are only those with no row", '"n_plates": int(out_pl.sum())', '"n_plates": int((pp == GP_NONE).sum())'),
    M("s7_count_not_in_s7", "S7 carries no count", 'out["no_stratum"] = no_stratum_counts(it, ctx.plates("main"))', 'pass'),
    M("flag5_share_zero_without_item", "flag 5 prints 0.0 as the share when no item changed", 'share = (w / n) if n else None', 'share = (w / n) if n else 0.0'),
    M("flag5_no_reason_without_item", "flag 5 gives no reason when no item changed", '**({} if n else {"reason": "no changed found item: the share is not defined and flag 5 does not apply (7.3 item 5)"})', '**({})'),
    M("d4_shares_zero_without_item", "D4 prints 0.0 for its shares when no item changed", '{"median_of_item_diffs": None, "share_improved": None, "share_worse": None}', '{"median_of_item_diffs": 0.0, "share_improved": 0.0, "share_worse": 0.0}'),
    M("blocker_code_without_number", "a blocking flag's code does not name the flag number", '_blocker(f"F{n} of {name}"', '_blocker(f"F of {name}"'),
    M("blocker_unevaluated_reason_dropped", "a flag that cannot be evaluated gives the flag's own text as the reason", 'text[n] if ok(n) else "cannot be evaluated: counts as raised (7.4)"', 'text[n]'),
    M("blocked_codes_empty", "the codes of what blocked a ship are not in the summary", 'rec["blocked_by_codes"] = [b["code"] for b in blockers]', 'rec["blocked_by_codes"] = []'),
    M("blocked_reasons_are_codes", "the reasons repeat the codes", 'rec["blocked_by_reasons"] = [b["reason"] for b in blockers]', 'rec["blocked_by_reasons"] = [b["code"] for b in blockers]'),
    M("blocked_text_dropped", "the printed texts of earlier versions are gone", 'rec["blocked_by"] = [b["text"] for b in blockers]', 'rec["blocked_by"] = [b["code"] for b in blockers]'),
    M("blocker_h1_code_is_label", "the code of an H1 blocker is its label", '_blocker("H1", h1, f"H1 {h1}")', '_blocker(h1, h1, f"H1 {h1}")'),
    M("blocker_ha3_code_is_text", "the code of the HA3 blocker is its printed text", '_blocker("HA3", "REVERSED:', '_blocker("HA3 REVERSED", "REVERSED:'),
    M("component_codes_all_arms_listed_admitted", "the component codes of an admitted arm are not empty", 'codes[arm] = [] if admitted[arm] else [b["code"] for b in part]', 'codes[arm] = [b["code"] for b in part]'),
    M("component_code_is_text", "a component blocker's code is its text", '_blocker(hid, str(lab), f"{hid} {lab}")', '_blocker(f"{hid} {lab}", str(lab), f"{hid} {lab}")'),
    M("md_blocked_without_reason", "the markdown ship line prints the codes but not the reasons", 'f"{c} ({r})" for c, r in pairs', 'f"{c}" for c, r in pairs'),
    # ---- DECISIONS_13 a, b, c, g (the batch script and the second command)
    M('sh_marker_after_inputs', 'the inputs are checked before the marker is taken', 'esac\nif [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}', 'esac\ncheck_inputs\nif [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}', ARMS_SH),
    M('sh_marker_after_gate', "the gate's record is checked before the marker is taken", 'esac\nif [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}', 'esac\ngate_check\nif [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}', ARMS_SH),
    M('sh_marked_not_set', 'a refusal after the marker leaves no record', '  MARKED=1\n  CHECK=arms_directory', '  CHECK=arms_directory', ARMS_SH),
    M('sh_refusal_not_in_marker', 'a refusal is not written into the marker', 'echo "REFUSED $(date -Is) job=${SLURM_JOB_ID:-none} stage=$STAGE check=$CHECK exit=$rc: $msg" >> "$ONCE" 2>/dev/null || true', 'true', ARMS_SH),
    M('sh_refusal_not_in_job_record', 'a refusal is not written into arms_job.txt', 'if [ -n "$OWN_ARMS" ]; then note "REFUSED (check $CHECK, exit $rc): $msg"; fi', 'true', ARMS_SH),
    M('sh_refusal_check_name_blank', 'the record of a refusal does not name the check', 'check=$CHECK exit=$rc', 'check= exit=$rc', ARMS_SH),
    M('sh_refusal_writes_into_foreign_arms', 'a refusal because arms/ exists is written into that directory', '  CHECK=arms_directory\n', '  CHECK=arms_directory; OWN_ARMS=1\n', ARMS_SH),
    M('sh_refusal_creates_marker', 'a refusal in stage 2 creates a marker that is not there', 'if [ -s "$ONCE" ]; then echo "REFUSED', 'if true; then echo "REFUSED', ARMS_SH),
    M('sh_check_name_stage2_inputs', "the check of stage 2's inputs has the name of stage 1's", 'CHECK=stage2_inputs', 'CHECK=inputs', ARMS_SH),
    M('sh_check_name_env_check', "the failed env-check has the name of the gate's record", '      CHECK=gate_env_check\n', '      CHECK=gate_record\n', ARMS_SH),
    M('sh_check_name_inputs', 'the check of the inputs is not named', 'check_inputs() {\n  CHECK=inputs\n', 'check_inputs() {\n  CHECK=start\n', ARMS_SH),
    M('sh_check_name_gate_record', "the check of the gate's record has the name of the inputs", 'gate_check() {\n  CHECK=gate_record', 'gate_check() {\n  CHECK=inputs', ARMS_SH),
    M('sh_check_name_arms_directory', 'the refusal for an existing arms directory has the name of the marker', '  CHECK=arms_directory\n', '  CHECK=marker\n', ARMS_SH),
    M('sh_release_note_none', "the job's record never quotes the release", 'echo "arms_release=$RELNOTE"', 'echo "arms_release=none"', ARMS_SH),
    M('sh_release_required', 'the job refuses when ARMS.RELEASED is not there', 'RELNOTE="none: $BASE/ARMS.RELEASED is not there (the job was not released by frz_c2_arms_release.sh)"', 'RELNOTE="none"; [ -s "$BASE/ARMS.RELEASED" ] || c2_refuse "not released" 3', ARMS_SH),
    M('sh_time_limit_6h', 'the time limit is six hours', '#SBATCH --time=03:00:00', '#SBATCH --time=06:00:00', ARMS_SH),
    M('sh_mem_limit_32g', 'the memory limit is 32 GB', '#SBATCH --mem=8G', '#SBATCH --mem=32G', ARMS_SH),
    M('sh_cpus_4', 'the job asks for four CPUs', '#SBATCH --cpus-per-task=1', '#SBATCH --cpus-per-task=4', ARMS_SH),
    M('sh_threads_2', 'the math libraries use two threads on one CPU', 'export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1', 'export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2', ARMS_SH),
    M('s2_unstarted_any_state', 'the second command of a job that died between its markers needs no infrastructure state', '$1 == j && $2 ~ /^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/', '$1 == j', STAGE2_SH),
    M('s2_unstarted_extra_state_failed', 'a FAILED job counts as an infrastructure failure', "|TIMEOUT|DEADLINE)/'", "|TIMEOUT|DEADLINE|FAILED)/'", STAGE2_SH),
    M('s2_unstarted_state_node_fail_dropped', 'NODE_FAIL is not an infrastructure state of the second command', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", "/^(BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", STAGE2_SH),
    M('s2_unstarted_state_boot_fail_dropped', 'BOOT_FAIL is not an infrastructure state of the second command', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", "/^(NODE_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", STAGE2_SH),
    M('s2_unstarted_state_preempted_dropped', 'PREEMPTED is not an infrastructure state of the second command', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", "/^(NODE_FAIL|BOOT_FAIL|TIMEOUT|DEADLINE)/'", STAGE2_SH),
    M('s2_unstarted_state_timeout_dropped', 'TIMEOUT is not an infrastructure state of the second command', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|DEADLINE)/'", STAGE2_SH),
    M('s2_unstarted_state_deadline_dropped', 'DEADLINE is not an infrastructure state of the second command', "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/'", "/^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT)/'", STAGE2_SH),
    M('s2_unstarted_no_date_check', 'the written record need not begin with a date', '=~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\\  ]]', '=~ ^ ]]', STAGE2_SH),
    M('s2_unstarted_start_not_checked', "the job's start is not compared with STAGE1_DONE", 'a <= b && b <= c', 'b <= c', STAGE2_SH),
    M('s2_unstarted_end_not_checked', "the job's end is not compared with STAGE1_DONE", 'a <= b && b <= c', 'a <= b', STAGE2_SH),
    M('s2_unstarted_start_empty_ok', 'a job record with no start passes', 'a != "" && a != "Unknown" && c != ""', 'a != "Unknown" && c != ""', STAGE2_SH),
    M('s2_unstarted_end_unknown_ok', 'a job record with an unknown end passes', 'c != "" && c != "Unknown" && a <= b', 'c != "" && a <= b', STAGE2_SH),
    M('s2_unstarted_rerun_line_dropped', 'the admission writes no STAGE2_RERUN line', 'basis=no_STAGE2_line_after_STAGE1_DONE" >> "$ONCE"', 'basis=no_STAGE2_line_after_STAGE1_DONE" > /dev/null', STAGE2_SH),
    M('s2_unstarted_admitted_with_stage2_line', 'a stage 2 that was taken is treated as not started', 'elif ! grep -q \'^STAGE2 \' "$ONCE"; then ADMIT=1', 'elif true; then ADMIT=1', STAGE2_SH),
    M('s2_unstarted_job_check_dropped', 'a first line with no job id is not refused', '[ -n "$job" ] || c2_refuse "the first line of $ONCE names no job', 'true || c2_refuse "the first line of $ONCE names no job', STAGE2_SH),
    M('s2_unstarted_not_examined', 'the admission of a job that died between its markers is never examined', 'if [ -n "$ADMIT" ]; then', 'if false; then', STAGE2_SH),
    # the re-run of a stage-1 job that died of an infrastructure failure (frz_c2_arms.sbatch rerun_admit; frz_c2_arms_stage2.sh looks for the job that the marker names last)
    M("rr_switch_not_required", "ARMS_RERUN_JOB and ARMS_RERUN_LOG without ARMS_RERUN=1 start a re-run",
      r'''[ "${ARMS_RERUN:-}" = 1 ] || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB or''', r'''true || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB or''', ARMS_SH),
    M("rr_job_or_log_optional", "a re-run with only one of ARMS_RERUN_JOB and ARMS_RERUN_LOG is not refused for bad use",
      r'''[ -n "$dead" ] && [ -n "$src" ] || c2_refuse "a re-run needs''', r'''[ -n "$dead" ] || [ -n "$src" ] || c2_refuse "a re-run needs''', ARMS_SH),
    M("rr_marker_not_required", "a re-run without a marker is not refused for the missing marker",
      r'''[ -s "$ONCE" ] || c2_refuse "there is no marker $ONCE: the arm scorer was never started''', r'''true || c2_refuse "there is no marker $ONCE: the arm scorer was never started''', ARMS_SH),
    M("rr_refusals_not_recorded", "a refusal of a re-run is not recorded in the marker",
      r'''MARKED=1  ''', r'''MARKED=  ''', ARMS_SH),
    M("rr_job_mismatch_ok", "the job need not be the one that the marker names",
      r'''[ "$cur" = "$dead" ] || c2_refuse "job $dead is not the job that the marker names''', r'''true || c2_refuse "job $dead is not the job that the marker names''', ARMS_SH),
    M("rr_job_mismatch_exit_code", "the refusal of another job exits with 2",
      r'''only that job can be re-run" 3''', r'''only that job can be re-run" 2''', ARMS_SH),
    M("rr_last_rerun_ignored", "the job that the marker names is always the first run's (RERUN_START lines are ignored)",
      r'''$1 == "FIRST" || $1 == "RERUN_START" { j = ""; for (i = 2; i <= NF; i++) if ($i ~ /^job=/)''', r'''$1 == "FIRST" { j = ""; for (i = 2; i <= NF; i++) if ($i ~ /^job=/)''', ARMS_SH),
    M("rr_own_refusal_not_checked", "a job that ended by a refusal of its own may be re-run",
      r'''{ f = 1 } END { exit !f }' "$ONCE"; then''', r'''{ f = 1 } END { exit 1 }' "$ONCE"; then''', ARMS_SH),
    M("rr_own_refusal_of_any_job", "a REFUSED line of any job (a refused re-run attempt) blocks the re-run",
      r'''$1 == "REFUSED" && $3 == "job=" j {''', r'''$1 == "REFUSED" && $3 ~ /^job=/ {''', ARMS_SH),
    M("rr_stage1_done_ok", "a re-run is admitted after STAGE1_DONE",
      r'''! grep -q '^STAGE1_DONE ' "$ONCE" || c2_refuse "stage 1 was finished''', r'''true || c2_refuse "stage 1 was finished''', ARMS_SH),
    M("rr_gate_not_called", "the kit's c2_rerun_gate is not called (no scheduler evidence, no date, no count)",
      r'''c2_rerun_gate "$ONCE" "$dead" "$rlog"''', r'''TASKS=0; RECORD=none''', ARMS_SH),
    M("rr_record_file_not_read", "the written record is taken as the literal header (its first line is not read)",
      r'''if [ -f "$src" ]; then rlog=$(head -n 1 "$src" | cut -c1-400); else rlog=$src; fi''', r'''rlog=$src''', ARMS_SH),
    M("rr_record_all_lines", "the whole written record is quoted into the marker, not its first line",
      r'''rlog=$(head -n 1 "$src" | cut -c1-400)''', r'''rlog=$(cat "$src")''', ARMS_SH),
    M("rr_rerun_note_dropped", "the kit's RERUN line is not written (the attempts are not counted)",
      r'''c2_rerun_note "$ONCE" "$dead" "$rlog"''', r'''true''', ARMS_SH),
    M("rr_start_line_dropped", "the RERUN_START line (the job of this attempt) is not written",
      r'''echo "RERUN_START $(date -Is) job=${SLURM_JOB_ID:-none} attempt=$attempt replaces=$dead aside=${an:-none}" >> "$ONCE"''', r'''true''', ARMS_SH),
    M("rr_attempt_plus_two", "the attempt number is one too high",
      r'''grep -c '^RERUN ' "$ONCE") + 1 ))''', r'''grep -c '^RERUN ' "$ONCE") + 2 ))''', ARMS_SH),
    M("rr_attempt_counts_start_lines", "the attempts are counted over RERUN and RERUN_START lines",
      r'''grep -c '^RERUN ' ''', r'''grep -c '^RERUN' ''', ARMS_SH),
    M("rr_aside_not_moved", "the dead attempt's stage1, roots.json and env-check copy are left in place",
      r'''for e in $names; do mv -- "$ARMS/$e" "$ARMS/$e.aborted_$attempt" || c2_refuse "cannot move $ARMS/$e aside" 3; done''', r'''for e in $names; do true; done''', ARMS_SH),
    M("rr_aside_deleted", "the dead attempt's records are deleted, not moved aside",
      r'''mv -- "$ARMS/$e" "$ARMS/$e.aborted_$attempt" ||''', r'''rm -rf -- "$ARMS/$e" ||''', ARMS_SH),
    M("rr_roots_json_left_in_place", "roots.json of the dead attempt is neither refused nor moved aside",
      r'''arms_job.txt|stage1.aborted_*|''', r'''arms_job.txt|roots.json|stage1.aborted_*|''', ARMS_SH),
    M("rr_env_copy_left_in_place", "the env-check copy of the dead attempt is neither refused nor moved aside",
      r'''arms_job.txt|stage1.aborted_*|''', r'''arms_job.txt|GATE_ENV_CHECK_BY_ARMS.json|stage1.aborted_*|''', ARMS_SH),
    M("rr_stage2_directory_ignored", "a directory stage2 in arms/ does not refuse the re-run of stage 1",
      r'''arms_job.txt|stage1.aborted_*|''', r'''arms_job.txt|stage2|stage1.aborted_*|''', ARMS_SH),
    M("rr_aside_name_taken_ok", "an existing .aborted_N name is not refused (the move goes into it)",
      r'''for e in $names; do [ ! -e "$ARMS/$e.aborted_$attempt" ] || c2_refuse''', r'''for e in $names; do true || c2_refuse''', ARMS_SH),
    M("rr_unknown_entry_ok", "an unknown file or directory in arms/ is taken over silently",
      r'''*) c2_refuse "$ARMS holds $e, which the output of a stage 1 that died does not contain: nothing is taken over and nothing is moved" 3;;''', r'''*) :;;''', ARMS_SH),
    M("rr_foreign_directory_ok", "an arms/ whose arms_job.txt does not name the dead job is taken over",
      r'''grep -qx "job=$dead" "$ARMS/arms_job.txt" 2>/dev/null || c2_refuse''', r'''true || c2_refuse''', ARMS_SH),
    M("rr_lock_not_enforced", "an existing re-run lock does not refuse",
      r'''2>/dev/null || c2_refuse "the re-run lock''', r'''2>/dev/null || true # c2_refuse "the re-run lock''', ARMS_SH),
    M("rr_lock_not_per_attempt", "one lock for all attempts, so that the second re-run is refused",
      r'''> "$ONCE.RERUN$attempt" )''', r'''> "$ONCE.RERUN" )''', ARMS_SH),
    M("rr_own_directory_not_noted", "a re-run that is admitted and then refuses writes no note into arms_job.txt",
      """OWN_ARMS=1
  { echo "job=${SLURM_JOB_ID:-none}"; echo "started=$(date -Is)"; echo "stage=1"; echo "rerun=attempt""", """:
  { echo "job=${SLURM_JOB_ID:-none}"; echo "started=$(date -Is)"; echo "stage=1"; echo "rerun=attempt""", ARMS_SH),
    M("rr_moved_aside_not_recorded", "arms_job.txt does not say what was moved aside",
      r'''echo "moved_aside=${an:-none}";''', r''':;''', ARMS_SH),
    M("rr_stage_2_accepts_rerun_variables", "a stage 2 job started with the re-run variables is not refused",
      r'''[ -z "${ARMS_RERUN:-}${ARMS_RERUN_JOB:-}${ARMS_RERUN_LOG:-}" ] || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB and ARMS_RERUN_LOG belong''', r'''true || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB and ARMS_RERUN_LOG belong''', ARMS_SH),
    M("rr_branch_never_taken", "the re-run branch is never taken: the marker refuses every start",
      r'''if [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}${ARMS_RERUN_JOB:-}${ARMS_RERUN_LOG:-}" ]; then''', r'''if false; then''', ARMS_SH),
    M("rr_branch_taken_in_stage_2", "the re-run branch is taken in stage 2 as well",
      r'''if [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}''', r'''if [ -n "${ARMS_RERUN:-}''', ARMS_SH),
    M("rr_branch_needs_the_switch_only", "ARMS_RERUN_JOB and ARMS_RERUN_LOG alone do not select the re-run branch (the marker refuses with exit 3, not bad use)",
      r'''${ARMS_RERUN_JOB:-}${ARMS_RERUN_LOG:-}" ]; then''', r'''" ]; then''', ARMS_SH),
    M("rr_check_name_gate", "the kit's gate refuses under the name rerun_marker", r'''CHECK=rerun_gate''', r'''CHECK=rerun_marker''', ARMS_SH),
    M("rr_check_name_directory", "the directory check refuses under the name rerun_gate", r'''CHECK=rerun_arms_directory''', r'''CHECK=rerun_gate''', ARMS_SH),
    M("rr_check_name_lock", "the lock refuses under the name rerun_gate", r'''CHECK=rerun_lock''', r'''CHECK=rerun_gate''', ARMS_SH),
    M("rr_check_name_stage1_done", "the finished stage 1 refuses under the name rerun_gate", r'''CHECK=rerun_stage1_done''', r'''CHECK=rerun_gate''', ARMS_SH),
    M("rr_check_name_marker", "the job check and the refusal of its own refuse under the name rerun_gate", r'''CHECK=rerun_marker''', r'''CHECK=rerun_gate''', ARMS_SH),
    M("rr_check_name_stage_2", "the stage 2 refusal of the re-run variables is named rerun_gate", """CHECK=rerun_stage
  [ -z""", """CHECK=rerun_gate
  [ -z""", ARMS_SH),
    M("s2_rerun_first_job_only", "the second command looks for the job named in the first line only, not for the last re-run's",
      r'''$1 == "FIRST" || $1 == "RERUN_START" {''', r'''$1 == "FIRST" {''', STAGE2_SH),
    M("rr_started_not_recorded", "the record of a re-run does not say when it started",
      r'''echo "started=$(date -Is)"; echo "stage=1"; echo "rerun=attempt''', r'''echo "started="; echo "stage=1"; echo "rerun=attempt''', ARMS_SH),
    M("s2_rerun_job_not_numeric", "a job field that is not a number is taken as a job id",
      r'''if ($i ~ /^job=[0-9]+$/) j = substr($i, 5)''', r'''if ($i ~ /^job=/) j = substr($i, 5)''', STAGE2_SH),
]

# A survivor that is shown equivalent (no input separates the mutant from the original): the proof, in one sentence.  The run reports it under `equivalent` and does not count it as caught.
EQUIVALENT = {
    "component_codes_all_arms_listed_admitted": 'equivalent: `admitted[arm]` is `bool(lab == "SUPPORTED" and not bad)`, so an admitted arm has lab == "SUPPORTED" (then the label blocker of `part` is not added) and an empty list `bad` (the value of `_flag_blockers`, a list, as `blockers = _flag_blockers(...) + [...]` shows); hence `part == []` and `[b["code"] for b in part] == []`, which is what the original gives for an admitted arm: the conditional of the original is redundant and the two expressions are equal for every input',
}


def build_tree(td: Path, copies: dict) -> None:
    """A tree of symlinks to the repository in which every directory on the way to a file of `copies` is real, and the files of `copies` are real files (the text, or None for a copy of the original)."""
    dirs = {Path(".")}
    for rel in copies:
        dirs.update(Path(rel).parents)
    for d in sorted(dirs, key=lambda p: len(p.parts)):
        (td / d).mkdir(parents=True, exist_ok=True)
        for e in os.listdir(REPO / d):
            rel = d / e
            if e in SKIP or rel in dirs or str(rel) in copies:
                continue
            os.symlink(REPO / rel, td / rel)
    for rel, text in copies.items():
        (td / rel).write_text(text if text is not None else (REPO / rel).read_text())


def run_tests(td: Path, tests: list, timeout: int) -> tuple:
    env = {**os.environ, "PYTHONPATH": f"{td}/pipeline:{td}", "PYTHONDONTWRITEBYTECODE": "1"}
    cmd = [sys.executable, "-m", "pytest", *tests, "-x", "-q", "-p", "no:cacheprovider", "-k", "not calorie_readout_through"]
    try:
        p = subprocess.run(cmd, cwd=td, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    m = re.search(r"^(?:FAILED|ERROR) (\S+)", p.stdout, re.M)                                      # an error in the set-up of a test (exit 1) names the test like a failure; a collection error ends with exit 2 and stays INVALID
    return p.returncode, (m.group(1) if m else p.stdout[-300:].replace("\n", " "))


def all_files() -> dict:
    return {t: None for t in MOD_TESTS + SCRIPT_TESTS}


def run_one(m: Mutant, timeout: int) -> dict:
    text = (REPO / m.file).read_text()
    t0 = time.time()
    td = Path(tempfile.mkdtemp(prefix="c2arms_mut_"))
    try:
        build_tree(td, {**all_files(), m.file: text.replace(m.old, m.new, 1)})
        rc, first = run_tests(td, m.tests, timeout)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    caught = rc == 1 and first.startswith("pipeline/tests/")
    how = "failed test" if caught else ("survived" if rc == 0 else ("timeout" if rc == "timeout" else f"invalid (exit {rc})"))
    return {"id": m.id, "desc": m.desc, "file": m.file, "caught": bool(caught), "how": how, "first_failure": first if caught else None, "seconds": round(time.time() - t0, 1)}


def check(muts: list) -> list:
    bad = []
    for m in muts:
        n = (REPO / m.file).read_text().count(m.old)
        if n != 1 or m.old == m.new:
            bad.append(f"{m.id}: `old` occurs {n} times in {m.file}" + (" and equals `new`" if m.old == m.new else ""))
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "results" / "confirm2" / "arms" / "arms_mutants.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--skip-baseline", action="store_true")
    a = ap.parse_args(argv)
    muts = [m for m in MUTANTS if not a.only or m.id in set(a.only.split(","))]
    ids = [m.id for m in MUTANTS]
    assert len(ids) == len(set(ids)), "duplicate mutant ids"
    bad = check(muts)
    if bad or a.check:
        print("\n".join(bad) if bad else f"check: all {len(muts)} mutants apply exactly once")
        return 1 if bad else 0
    if a.workers > 8:
        a.workers = 8                                                                                  # the memory rule of the machine
    base = {}
    if not a.skip_baseline:
        for name, tests in (("module", MOD_TESTS), ("scripts", SCRIPT_TESTS)):
            td = Path(tempfile.mkdtemp(prefix="c2arms_base_"))
            try:
                build_tree(td, all_files() | {MOD: None, ARMS_SH: None, STAGE2_SH: None})
                rc, first = run_tests(td, tests, a.timeout)
            finally:
                shutil.rmtree(td, ignore_errors=True)
            base[name] = rc
            if rc != 0:
                print(f"the unmutated {name} tree does not pass (exit {rc}): {first}", file=sys.stderr)
                return 2
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(lambda m: run_one(m, a.timeout), muts))
    eq = {r["id"]: EQUIVALENT[r["id"]] for r in res if not r["caught"] and r["id"] in EQUIVALENT}
    surv = [r["id"] for r in res if not r["caught"] and r["id"] not in EQUIVALENT]
    doc = {"tool": "pipeline/tools/c2_arms_mutants.py", "n_mutants": len(res), "caught": sum(r["caught"] for r in res), "equivalent": eq, "survivors": surv, "baseline_exit": base,
           "module_mutants": sum(r["file"] == MOD for r in res), "script_mutants": sum(r["file"] != MOD for r in res), "wall_seconds": round(time.time() - t0, 1), "mutants": res}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(doc, indent=1))
    print(f"{doc['caught']} of {doc['n_mutants']} mutants caught, {len(eq)} shown equivalent ({', '.join(eq) or 'none'}); survivors: {', '.join(surv) or 'none'}; written to {a.out}")
    return 0 if not surv else 1


if __name__ == "__main__":
    sys.exit(main())
