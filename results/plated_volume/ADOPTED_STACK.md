# Adopted plated stack (C1 segmentation + learned volume correction) 2026-11-30

Adopted as the default for PLATED scans in the main path after the v7 confirmation (`results/v7/V7_RESULTS.md`, corrected strict table). The stack and its checkpoint are the frozen ones in `FROZEN_STACK.md` (sha256 `3c4b7ecd96396b9d09ac527d1ca7c2b3107bf2a5d823d584d32235fc171e25f4`). Nothing was retrained or re-tuned.

## What changed
- `foodscan/main.py`: `SETTINGS["plated_stack"] = "auto"` (was `False`). `auto` turns the stack on when the scan's `meta.json` declares `"scanMode": "plated"` (or `"meal"`; `is_plated_scan`), off otherwise. `True` / `False` still force it; CLI `--plated-stack` forces on, new `--no-plated-stack` forces off. The stack overlay is unchanged (`PLATED_STACK`: SAM 3 prompt "single food item", `merge none`, learned correction).
- The resolved switch is written to `result.json` as a bool, so a non-plated scan's `config.settings` is identical to before. The checkpoint's sha256 is verified on every plated run (`PLATED_STACK_SHA256`; a mismatch or a missing file is an error, never a silent skip).
- **Gate.** The capture app's mode (`capture_mode` in result.json) is the depth source (`lidar` / `truedepth`), not a plated / meal mode; no such mode exists in the app or server. So the gate is the `scanMode` field in `meta.json`, which the capture app does not write yet: until the app (or the demo operator) sets it, every app scan stays on the unchanged default path. Single-item scans are never routed through the stack: the "single food item" prompt with `merge none` was never validated on single-item scans, and the correction is a no-op below 2 items.
- `synth_learn/rm_features.py`, `synth_learn/apply.py`: fingerprint resolution below.

## Evidence
v7h confirmatory test (120 sealed synthetic scenes, 355 GT items, one look, oracle names), per-item strict median: default 39.5 -> stack 32.0; paired A2 - A1 (correction effect) -7.6 [-13.5, -1.2]; dish totals tied (A0 15.9 vs A2 16.5). The dev prediction (24 %) was not met (32.0), and the < 10 % claim failed. Dev TEST: 30.7 -> 24.2 per item, dish 16.3 -> 11.1.

## The fingerprint (no `--force`)
The checkpoint carries pipeline fingerprint `ab7f5761...` (the foodscan files of commit 8764833e). Later commits added `multisource.py`, `name_hedge.py`, `semantic_match.py` and edited `density_table.py` and `matching.py` (already skipped), so HEAD refused the checkpoint.

**Check (a), feature vectors under both trees.** 22 pool scenes (v3val set; 96 items, 15 scenes with >= 2 items) were replayed on the cluster with `eval.samlift_run` (C1 settings, the same SAM 3 dump) from a `git archive` of HEAD (9dd5f0db; foodscan identical at the final commit), and compared with the stored 8764833e runs that trained the checkpoint (`$SCR/stack/runs/sam/v3val`). `synth_learn.rm_features.item_table` was run from each tree's own checkout. Result: 2960 feature columns compared, **0 differ, bit for bit**, except the wall-clock columns `s_rf_timing_*` and `s_rf_total_s` (runtime seconds; they differ between any two runs, here the HEAD node ran about 2x slower). Swapping only the stored run's timings into the HEAD result makes the corrected volumes identical (89 of 89 items, difference 0.0).
**Code trace.** `density_table.lookup` is reached only from `estimate_mass` (mass = envelope volume x density; the volume goes in, it does not come out). The new branch runs only when `matching.ext_sources()` is non-empty (levels `L1z/L1dz/L1zf/L1zw`); the app's level is `L1`, where it is empty. `multisource.py` is imported only from that branch; `name_hedge.py` and `semantic_match.py` are imported by nothing in `foodscan`. `rm_features` excludes mass, density and nutrition keys from the features (`SKIP_PREFIX`). `matching.py` was already skipped.

**Resolution.** `multisource.py`, `name_hedge.py`, `semantic_match.py` are added to `FINGERPRINT_SKIP`. `density_table.py` cannot be skipped: the checkpoint's hash includes its old bytes, so a skip list could never reproduce `ab7f5761...`. Instead `FINGERPRINT_ALIASES` records the verified later tree (`e1e47703...`) against the checkpoint's fingerprint, and `apply.check_version` accepts it. A further edit to any non-skipped foodscan file (or to `density_table.py`) changes the fingerprint, and the checkpoint is refused again until someone re-verifies. `apply_learned` on HEAD now accepts the checkpoint without `--force` (checked on real run results; test `test_frozen_checkpoint_is_accepted_on_this_tree_and_a_geometry_edit_is_not`).

## Limits
- Synthetic scenes only; no real-scan validation. Validation used oracle names; the per-item gain on dev was not mainly the name (no-name arm 24.3 vs 24.2).
- v7 meshes were novel (7 meshes, about half pork feet, sushi / rice rolls) and the gain shrank there (32.0 vs the 24 % predicted); generators were shared with the dev pool.
- Single-item scans: unchanged by construction (gate off, correction needs >= 2 items); the stack was never validated for them.
- **Wall-clock features in the checkpoint (found here, pre-existing).** The frozen models use `s_rf_timing_fit_solve_s`, `s_rf_timing_check_s`, `s_rf_timing_final_solve_s` and `s_rf_total_s` (the pose refinement's runtime) as inputs, in training and in v7. Re-running the same scene on a node about 2x slower changes the corrected item volumes by median 0.4 %, 90th percentile 8 %, maximum 25 % (89 items). The correction therefore depends a little on machine speed. A retrain without these four columns would remove it; that is a new checkpoint and a new decision, not done here.
- Unpickling the checkpoint locally needs numpy >= 2 (trained with numpy 2 / scikit-learn 1.9.1); on numpy 1.26 it cannot be loaded (the test skips). Plain laptop `python3` has no pandas, so the learned-correction tests skip there.


---

# Update 2026-11-30 (v2): automatic gate and timing-free checkpoint

## Gate (replaces the scanMode-only gate above)
The capture app never wrote `scanMode`, so `auto` never fired for real scans. Rule now (`foodscan/main.py: gate_decision`, first match wins): (1) `--plated-stack` / `--no-plated-stack` or SETTINGS True / False force it; (2) a `scanMode` in meta.json decides (plated / meal on, any other value off); (3) otherwise **the names decide: >= 2 distinct food items = plated, the stack is on; fewer = the unchanged single-item path.** Oracle `--names` are counted up front. With live VLM naming the decision is made right after the naming stage and before SAM 3, through an optional `plated_gate` hook in `run_meal._run` (default None; the SAM-miss fallback and the learned correction pick up the decision). Distinct item = a specific (non-GENERIC) name, de-duplicated after plural / case normalisation and when one name's words are a subset of another's, minus names whose last word is a sauce or garnish (`GARNISH_HEADS`: sauce, gravy, dressing, parsley, ... ; `GARNISH_NAMES`: green onion, ...). A steak with gravy and parsley is 1 item. Not covered: a VLM that lists a sauce under a non-garnish word triggers the stack on a one-item scan (unmeasured; the rule has no real-scan validation). The checkpoint sha256 is checked when the stack turns on. result.json carries a top-level `plated_gate` (plated, source, names, distinct_items, min_items, reason); items and totals of single-item scans are identical to before (a spy test asserts identical run_meal kwargs), but the new key means the file is not byte-for-byte equal. `run_meal.py` is fingerprinted, so this edit moved HEAD's foodscan fingerprint to `3987048b...`.

## Wall-clock features removed; new checkpoint `stack_sam_v2.pkl`
Excluded columns (all found by grepping the 173 / 183 table columns for timing, elapsed, seconds, `_s`, total_s, wall, time; regex `rm_features.WALLCLOCK_RE`): `s_rf_timing_fit_solve_s`, `s_rf_timing_check_s`, `s_rf_timing_final_solve_s`, `s_rf_total_s`, and their class-level `sc_` copies. Not wall-clock and kept: `hf_s_over_v_cm` (surface / volume), `s_ds_n_wall` (a count). The filter is in `feature_columns` and `rm_pipeline.agg_cols`, so item, no-name, scene and class models are all timing-free; the tables still carry the columns (the old checkpoint needs them).

Retrain: same recipe, same 820-scene pool, same TUNE (433) / TEST (387) split (`split.json` and `runs_tune` copied), same R1 rule, same 54-config grid. Cluster: code `$PROJ/stack/code_9b02a9b3` (git archive of 9b02a9b3 with data/ and COMMIT; not sync.sh), jobs tune 35264908, rule 35264911, final 35264909, test 35264912, all COMPLETED; outputs `results/plated_volume/stack_v2/`. The runs themselves come from 8764833e and were stamped with HEAD's fingerprint (`rm_pipeline --pipeline-version`; features were verified bit-identical except timing, see below, but the one `run_meal.py` hook edit is argued from the diff, not re-run). Checkpoint: `results/plated_volume/frozen/stack_sam_v2.pkl`, sha256 `f190d385eb2d7a910e44f2646dc2f73f6639d343d760c18bd8e0f76a6c6906dc`, pipeline_version `3987048b...` natively (no alias needed). The old `stack_sam.pkl` stays on disk with its alias entries.

### Dev numbers, old vs new (per-item strict median %, [95 % CI]; dish = sum of corrected items; `eval/plated_v2_compare.py`)
| stage | masks | uncorrected | per item OLD | per item NEW | dish uncorrected | dish OLD | dish NEW |
|---|---|---|---|---|---|---|---|
| TUNE OOF | C1 SAM | 29.4 | 25.4 [22.6, 27.8] | 25.0 [23.1, 27.2] | 19.0 | 16.0 [13.4, 18.1] | 17.1 [14.8, 19.0] |
| TEST (second look at dev TEST) | C1 SAM | 30.7 | 24.2 [22.1, 25.8] | 25.2 [23.2, 27.1] | 16.3 | 11.1 [10.0, 13.4] | 12.3 [11.5, 14.7] |
| pooled OOF | C1 SAM | 30.9 | 23.2 [22.0, 24.8] | 23.2 [22.2, 24.9] | 18.0 | 13.9 [12.7, 15.1] | 14.4 [13.2, 15.4] |
| TUNE OOF | GT | 28.5 | 20.4 [18.7, 22.6] | 20.8 [18.7, 22.5] | 18.3 | 13.4 [11.6, 14.6] | 12.6 [10.9, 14.2] |
| TEST (second look) | GT | 29.6 | 19.4 [17.9, 21.0] | 20.2 [18.6, 21.8] | 16.6 | 9.7 [8.8, 10.9] | 9.2 [8.1, 10.7] |
| pooled OOF | GT | 29.8 | 19.5 [18.6, 21.0] | 19.7 [18.8, 21.0] | 17.9 | 10.4 [9.6, 11.3] | 11.0 [10.0, 12.3] |
R1 on TUNE passes (per-item change -4.5 [-6.9, -2.0]; dish not worse than uncorrected by > 1 pp: it is better by 1.9 pp). **The dev TEST split has now been looked at twice** (old checkpoint once, this one once); the second look is not independent of the first, nothing was tuned after either. All CIs overlap; the new model is about 1 pp worse on TEST per item (SAM) and 1.2 pp worse on TEST dish (SAM masks), better or equal on GT-mask dish. Judged within noise, the dependence on machine speed is removed, so it is adopted.

### Invariance (real data, v7 A1 run JSONs, 464 items, `v7_second_look/invariance.txt`; unit test `test_corrected_volumes_do_not_depend_on_wallclock_timings`)
Every wall-clock number multiplied by 2, 0.1 and 0: new checkpoint, 0.000000 % change, outputs identical. Old checkpoint: up to 1.9 % (x2), up to 24.4 % (x0.1 and 0).

### v7 post-hoc second look (NOT a confirmatory result; v7 is spent)
Existing v7h run outputs re-scored with the new checkpoint after a bug fix; no pipeline run. The numbers are not independent of the first look and were not pre-registered. Next to the original A2 (old checkpoint):
| scorer | A1 (uncorrected) | A2 original | A2 new ckpt | A2 - A1 original | A2 - A1 new |
|---|---|---|---|---|---|
| canonical strict (`eval/v7_rescore_strict.py`, 355 GT rows) | 39.5 | 32.0 | 31.8 [27.1, 38.1] | -7.6 [-13.5, -1.2] | -7.7 [-12.7, -0.7] |
| group-sum (`eval/v7_score.py --restamped-ckpt`, 314 rows) | 30.7 | 28.0 | 27.7 [22.9, 32.5] | -2.7 [-6.7, +2.9] | -3.0 [-7.8, +2.5] |
| dish total (120 scenes) | 15.0 | 16.5 | 16.1 [11.6, 19.6] | +1.5 | +1.1 [-4.6, +4.4] |
The conclusion is unchanged (removing the timing inputs did not move v7). Raw: `results/plated_volume/v7_second_look/`.

## Superseded statements above
The "Gate" paragraph (scanMode only, "every app scan stays on the default path"), the checkpoint sha `3c4b7ecd...`, and the "Wall-clock features in the checkpoint" limit are replaced by this section. Fingerprint: the new checkpoint carries HEAD's fingerprint natively; the aliases for the old checkpoint remain in `FINGERPRINT_ALIASES`.

## The fingerprint at c1a97dab (2026-12-02)
At c1a97dab the fingerprint was `b97b13ca...`, accepted by neither checkpoint, so a plated scan ran the whole pipeline and then died in `apply_learned` with `VersionMismatch` (no result). Two bookkeeping causes, no geometry change:
- `foodscan/gpt_assist.py` was added (a8b737cf, a4c78edd): the opt-in kcal/g helper, imported lazily by `main.py` and eval scripts, never by `run_meal` or a geometry module. It is now in `FINGERPRINT_SKIP`.
- Cleanup 28a5d322 deleted `calibrate.py`, `depth_upsample.py`, `underside.py`; no remaining foodscan module imports them.
With `gpt_assist.py` skipped, HEAD's fingerprint is `ff8cacd5...`; it is aliased in `FINGERPRINT_ALIASES` under both the v1 key (`ab7f5761...`) and the v2 key (`3987048b...`, `PLATED_STACK_V2_FP`).
Replay evidence (Bouchet, 2026-12-02, outputs `headrun_c1a97dab`): the stored SAM 3 dumps of the 120 v7h scenes replayed with a git-archive of c1a97dab give volumes identical to the stored 8764833e run for every item (A0 246/246, A1 464/464, max abs diff 0, all 120 dish totals identical); the strict per-item scores of both checkpoints reproduce (v1 31.96, v2 31.84).
Also: `main.py` now checks the checkpoint's fingerprint (`_check_version`) before SAM 3 / lifting / volume, so a mismatch fails at once with instructions (not after the pipeline), and `result.json` has a `learned` block (applied, checkpoint sha prefix, items corrected, reason if not). `eval/v7_score.py` honours aliases.
