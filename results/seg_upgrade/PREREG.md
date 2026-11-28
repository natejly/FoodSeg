# Main-path segmentation upgrade: v6 confirmatory pre-registration

> **DRAFT. Not in force until the freeze commit fills the fields marked TO FILL AT FREEZE and this banner is replaced by the freeze record.**
> After the freeze commit this file is append-only. Plan: `docs/superpowers/plans/2026-11-27-seg-upgrade.md` (Task 3). Dev protocol and metric definitions: `results/seg_upgrade/DEV.md`.

Fields still open (all marked in the text): CAND, combiner parameters, N and item count, leakage-check output, scratch purge date, deployed commit, power numbers.

## 1. Question and hypotheses

Question: should the main path (`foodscan.main.SETTINGS`) change its segmentation configuration, on synthetic scenes with oracle names?

- **Test A (C1 vs C0).** H_A: the prompt config alone ("single food item" + `merge="none"`, stock SAM 3) raises the own-item rate and lowers strict median APE relative to the current main path (default prompts, `merge="name"`), without adding spurious items.
- **Test B (CAND vs C1).** H_B: the frozen candidate (a hybrid with the LoRA adapter as splitter, or another dev winner) raises the own-item rate relative to C1 and is not worse on mean strict APE (non-inferiority margin +2.0 points), without adding spurious items.

Origin. Both hypotheses come from the LoRA track's v5 and dev results (`results/sam3_lora/README.md`, `results/BEST_RESULTS.md` section 10): the stock "single food item" + `merge none` arm scored far better than the default config on v5 and dev (unpaired, different commits), and the adapter halved merged and missed items on v5 without improving volume. They were therefore formed after seeing v5 and are **post hoc relative to v5**; v5 is spent (`results/sam3_lora/PREREG.md` Amendment 10), which is why a fresh set (v6) is used. Dev (174 scenes) is exploratory and selects CAND only.

## 2. Arms

All three arms: oracle names, `poses="arkit"`, the harness geometry settings (`run_meal` defaults, volume auto), SAM 3 image mode (stock weights sha256 `9999e234...8c9e`, sam3 0.1.4, provenance gate in `scripts/bouchet/seg_upgrade_eval.sbatch`), TF32 on, fp16 inference, one deployed commit (TO FILL AT FREEZE: commit) for all dumps, replays and scores. Replay config is `pipeline/eval/seg_upgrade/arms.py` at that commit; copied here:

Shared base: `seg_mode="image"`, `linker="covote"`, `merge="name"`, `simplify_names=False`, `partition="columns"`.

| arm | generic prompt | adapter | merge | meaning |
|---|---|---|---|---|
| C0 | `"food"` | `"none"` (stock) | `"name"` | the current main path |
| C1 | `"single food item"` | `"none"` (stock) | `"none"` | prompt config alone |
| CAND | TO FILL AT FREEZE | TO FILL AT FREEZE | TO FILL AT FREEZE | the one candidate frozen by the plan's Freeze rule on dev (C1, C2, C3, C4 or C4m) |

If CAND = C1, v6 has two arms and only Test A is run. If CAND is a hybrid (C4 / C4m): stock masks with the frozen adapter R4 (`adapter_r4_4ep_step4500.pt`, sha256 `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`) as splitter / adder through `foodscan.segment.combine_split`, parameters (TO FILL AT FREEZE): `min_frac = ___`, `min_px = ___`, `iou_same = ___`; `min_score = segment.NAME_THRESH = 0.2` (`SPLIT_DEFAULT["min_score"]`, not tuned); the 50 % outside-every-stock-mask rule for added instances is fixed in code (not tuned). Dev grid these were chosen from: `min_frac` in {0.15, 0.25, 0.40} x `min_px` in {500, 2000} x `iou_same` in {0.5, 0.8}.

C0 is tied by a unit test (`tests/test_seg_upgrade.py::test_c0_matches_main_settings`) to `foodscan.main.SETTINGS` for the **segmentation settings only** (generic prompt, merge, linker, seg_mode, partition, simplify_names) and to what `main.run` passes to `run_meal.run`. It is not the full end-to-end main path (no VLM naming, no pose refinement from real ARKit noise, because names are oracle and poses are `arkit` for every arm).

## 3. Data

Set `v6h`: freshly generated synthetic scenes (v5 recipe, new seeds, asset pool held out of adapter training), scene list `results/seg_upgrade/splits/v6.txt`, registered in `eval.samlift_report.RESERVED`.

- Size: 150 scenes, extendable to at most 300 by the plan's pre-stated recipe (Task 2 Step 1): N is the smallest value in [150, 300] for which the interval half-widths of Test A's and Test B's bootstrap statistics, estimated from the dev paired SEs in `DEV.md`, are no larger than half the dev effects; the calculation is recorded in `V6.md`. **N is fixed before any v6 dump.** TO FILL AT FREEZE: N = ___, scored GT item count = ___, V6.md commit = ___.
- Shared with v5: the held-out asset pool (meshes), the generator families and meal templates, and the generation recipe and scene code. New: scene seeds, scene instances (layouts, cameras, trajectories), the scene list. State in `V6.md` exactly which meshes, generators and templates v6 shares with v5; that sharing is a disclosure (section 9), not a violation, because v5 was never training data.
- Leakage requirement (fatal): zero mesh, generator and template overlap between v6 and train, val and dev (`pipeline/eval/sam3_lora/split_check.py`). TO FILL AT FREEZE: leakage-check output (verbatim, commit path) = ___.
- Scratch purge: the cluster scratch holding v6 scenes is purged on a fixed date; TO FILL AT FREEZE: purge date = ___. The scene list, the freeze marker and all JSON outputs that decide the tests are copied into the repo before that date.

## 4. Metrics

Definitions are copied from `DEV.md` "Metric definitions" and checked against the code at the pinned commit (`pipeline/eval/sam3_lora/score.py`, `pipeline/eval/seg_upgrade/compare.py`, `pipeline/eval/synthstack_report.py::boot`). All are per scored GT item unless noted. Bootstrap for every interval: **scene-clustered, paired, seed 0, 10,000 resamples, percentile 2.5 and 97.5** (`score.SEED`, `synthstack_report.N_BOOT`; the seed and resamples are written to the output JSON under `bootstrap`). Every difference is **arm minus reference** (negative = arm better for APE metrics; positive = arm better for own-item rate). Intervals are lists `[point, lo95, hi95]`.

Output: for each test one file written by `python -m eval.seg_upgrade.compare --ref REF --arm ARM --list v6.txt --sets v6h --runs ... --ov ... --freeze FREEZE.json --out cmp_ARM_vs_REF.json`. Test A reads `cmp_C1_vs_C0.json` (ref C0, arm C1); Test B reads `cmp_CAND_vs_C1.json` (ref C1, arm CAND, with CAND the arm name, e.g. `C4`).

| metric | exact definition | file and JSON field | sign |
|---|---|---|---|
| Own-item rate | `matched / n_gt` over scored GT items; `matched` = harness `gt_rows` status "matched" (the kept item owns exactly this one scored GT item). Not "1 - merged share - missed share", which double counts blob members (see Open points). | `own_item_rate` = `{REF: x, ARM: y}`; difference `own_item_rate_diff` = `[point, lo95, hi95]` (paired per-item indicator, scene bootstrap) | ARM - REF |
| Strict median APE | Strict APE of a GT item: the kept item that owns it (at most one GT item per kept item, best point-overlap) has its full volume scored, APE = 100 abs(est/gt - 1); every other scored GT item (merged-away, dropped, no lifted points) has APE 100. Median over all scored GT items. | `strict_median` = `{REF: [med, lo, hi], ARM: [...]}` | reported |
| Difference of strict medians | median strict APE(ARM) - median strict APE(REF) over the same items; the interval bootstraps the same statistic in every resample (`synthstack_report.boot`). | `paired_median_diff` = `[point, lo95, hi95]` | ARM - REF |
| Mean capped paired strict APE difference | mean over GT items of min(strict APE, 100)(ARM) - min(strict APE, 100)(REF); merged-away and missed items are 100; paired scene bootstrap of that mean. | `mean_capped_diff` = `[point, lo95, hi95]` | ARM - REF |
| Extra items per scene | per scene, the number of kept items (result `items`, after `run_meal`'s same-name merge and partition; `dropped_items` excluded) that own no scored GT item (`item_rows` orphan); mean over scenes. An item owning only an unscored tiny GT item counts as extra. | `extra_items_per_scene` = `{REF: x, ARM: y, "diff": [point, lo95, hi95]}`; the decision reads `diff[0]` | ARM - REF |
| Dish-total median APE | median over scenes of 100 abs(sum of kept item volumes / scored total - 1). Point estimate only is used in the rules. | `dish_total_median` = `{REF: x, ARM: y}` (the point, taken from `score.py` `dish_total_median_ape[0]`) | compare the two values |
| Reported, not decisive | merged share and missed share; `extra_items_no_owner_per_scene` (kept items owned by no GT item at all) | `merged_share_pct`, `missed_pct`, `extra_items_no_owner_per_scene` | - |

Strict APE is the unchanged `eval.honest_metric.scene_rows` convention of the LoRA track.

## 5. Decision rule

### 5.1 Verbatim from the plan

> **v6 rule (Task 3), fixed-sequence so no multiplicity correction is needed:**
>
> - **Test A, C1 vs C0.** Pass iff all hold: (a) own-item rate difference (C1 − C0) has its 95% lower bound above 0; (b) difference of strict medians (C1 − C0) has its 95% upper bound below 0; (c) extra items per scene, C1 − C0 ≤ +0.25 (unrounded point estimates); (d) dish-total median APE, C1 ≤ C0 (point).
> - **Test B, CAND vs C1** (only if Test A passes and CAND ≠ C1). Pass iff all hold: (a) own-item rate difference (CAND − C1) has its 95% lower bound above 0; (b) mean paired strict APE difference (CAND − C1) has its 95% upper bound below +2.0 points (non-inferiority); (c) extra items per scene, CAND − C1 ≤ +0.25; (d) dish-total median APE, CAND − C1 ≤ +1.0 point.
> - **Adoption:** A and B pass → adopt CAND. Only A passes → adopt C1. A fails → the main path stays on C0. Any abort after a v6 score exists is final; a job that fails before any score is written may be rerun for infrastructure reasons only.

### 5.2 Mechanical read-off

Let `cA = cmp_C1_vs_C0.json`, `cB = cmp_CAND_vs_C1.json`. All values unrounded, as read from the JSON.

Test A passes iff all four are true:
- A(a): `cA["own_item_rate_diff"][1] > 0`
- A(b): `cA["paired_median_diff"][2] < 0`
- A(c): `cA["extra_items_per_scene"]["diff"][0] <= 0.25`
- A(d): `cA["dish_total_median"]["C1"] <= cA["dish_total_median"]["C0"]`

Test B passes iff all four are true:
- B(a): `cB["own_item_rate_diff"][1] > 0`
- B(b): `cB["mean_capped_diff"][2] < 2.0`
- B(c): `cB["extra_items_per_scene"]["diff"][0] <= 0.25`
- B(d): `cB["dish_total_median"][CAND] - cB["dish_total_median"]["C1"] <= 1.0`

Tie rule: comparisons use the unrounded point estimates and bounds; equality falls on the side the plan's inequality states. Strict: A(a) lower bound must be above 0 (equal to 0 fails), A(b) upper bound below 0 (equal fails), B(a) above 0 (equal fails), B(b) below 2.0 (equal fails). Non-strict: A(c), B(c) pass at exactly 0.25; A(d) passes on equality (C1 = C0); B(d) passes at exactly +1.0. A missing, null or NaN field fails its condition.

Sequence: Test B is evaluated only if Test A passes and CAND != C1. If Test A fails, Test B is not computed or reported as a test (its compare job is not run). Verdict: A and B pass -> adopt CAND; A passes and (B fails, or CAND = C1) -> adopt C1; A fails -> main path stays on C0. An inconclusive or failing result in either test is "no adoption for that test", written up as such.

## 6. Coverage and abort policy

- All arms must cover the identical scene and scored-GT-item sets, equal to the v6 list (`v6.txt`, N scenes); a missing, errored or extra run file, an arm pair differing in scene set, GT-item set, git commit, numerics (TF32 / fp16), weights sha256 or pipeline version, rows mixing any of these within an arm, a lora-source arm without an adapter sha256 (or a stock arm with one), or `paired_items` != scored GT items, makes the scorer raise. A raise aborts the test; it is never worked around by dropping scenes or items.
- A job that fails before any v6 score is written may be fixed and rerun for infrastructure reasons only (no config, parameter, or code change that touches segmentation, the combiner or the metrics); all arms are re-dumped if the evaluation commit changes.
- Once any v6 score exists (any `cmp_*.json` or scorer output), it is final: no rerun, no reselection, no second candidate, no change of N.
- No inspection of v6 SAM outputs, masks, overlays, per-scene or per-item numbers before the scores are written. Failure analysis is run only after the verdict is recorded and is descriptive.
- The v6 stages of every job (dump, combine, run, overlap, compare) require the freeze marker; v5 is never touched.

## 7. Freeze marker

`FREEZE.json` = `{"commit": "<full 40-char sha of the deployed commit>", "adapter_sha256": "aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f", "set": "v6h"}`. Required at every v6 stage (dump, combine, run, overlap, score), checked against the code `COMMIT` about to run, the adapter file's sha256 where an adapter is used, and the set being run. The scorer repeats the check on the rows for any reserved set. It is written only by the freeze commit. TO FILL AT FREEZE: the marker contents and its copy in `results/seg_upgrade/v6/FREEZE.json`.

Preconditions (code that must exist at the frozen commit; see also section 11):
1. `eval.sam3_lora.score` must pass `set_name` (the set being scored) to `check_freeze`, and `check_freeze` must reject a marker whose `"set"` is not that set. At the base of this draft neither exists: `check_freeze(marker, commit, adapter_sha256)` has no `set_name` argument and ignores a `"set"` field (see Open points).
2. `v6h` is in `eval.samlift_report.RESERVED`, with a test that scoring v6 without a marker raises.
3. `scripts/bouchet/seg_upgrade_eval.sbatch` supports `SET=v6`, with the marker check before every stage and `--freeze` / `--look` passed to `compare` only after it validates (the base script only knows `SET=dev`).

## 8. Power statement

TO FILL AT FREEZE: from the dev paired SEs (DEV.md): paired SE of `paired_median_diff`, `own_item_rate_diff`, `mean_capped_diff`, and `extra_items_per_scene.diff` for C1 vs C0 and CAND vs C1 on 174 dev scenes; scaled to N scenes (SE x sqrt(174/N)); the minimum detectable difference at 2.8 SE; and the resulting expected interval half-widths against the thresholds above.

Stated now, before the numbers: **an inconclusive result (an interval that does not clear its bound) means no adoption for that test.** It is not evidence of equivalence and is reported as inconclusive. The dev SEs may understate v6 variance (the LoRA track's v5 stock CI was much wider than dev's).

## 9. Disclosures

- Dev is exploratory: many arms and contrasts were examined with unadjusted intervals; dev selects CAND and nothing else.
- The "single food item" + `merge none` (fs+mn) configuration was first chosen on a 40-scene dev subset (LoRA track), before the 174-scene dev comparison.
- The 12-point combiner grid was tuned on the same dev scenes the hybrid arms are reported on, so hybrid dev numbers are optimistic.
- Dev shares assets and names with the adapter's training data, so adapter arms are flattered on dev (`results/sam3_lora/PREREG.md` Amendments 1 and 3).
- v6 shares the held-out asset pool, generator families and meal templates with v5 (exact lists in `V6.md`); v5 results were seen before the hypotheses were formed.
- Results are synthetic only, with oracle names and `arkit` poses; no VLM naming error and no real-scan noise is included.
- The real-food check is pending (LoRA PREREG section 11, parked) and is not part of this test; Task 4 adds a two-scan real regression check only as a block on adoption.
- The LoRA adapter alone (C3-like, adapter everywhere) failed its pre-registered v5 test (`PREREG` Amendment 10: +2.54 [-2.95, +5.80], not adopted).

## 10. What adoption means

Adoption changes `foodscan.main.SETTINGS` segmentation values (the generic prompt carried to the SAM 3 backend and `merge`; for a hybrid CAND also the adapter path and `lora_mode="split"` with the frozen combiner parameters) to equal the winning arm's replay config in `arms.ARMS[<adopted>]`, with a pointer to `results/seg_upgrade/README.md`; `test_settings_match_adopted_arm` asserts the equality. Only segmentation settings change; naming, geometry and the volume stack are untouched. Task 4 then redeploys and reruns the two real scans through `scripts/bouchet/main.sbatch` and reports item count, names, kcal and warnings next to the previous main-path results; an extra spurious item or a failed run blocks adoption and is reported. If the rule adopts nothing, `SETTINGS` is left alone and that is written up. Adoption is a synthetic-only, oracle-name conclusion and is worded that way.

## 11. Preconditions checklist before the freeze commit

- [ ] Dev results collected (DEV.md tables filled) and CAND frozen by the plan's Freeze rule (`python -m eval.seg_upgrade.freeze_cand`).
- [ ] Combiner parameters frozen by the grid rule, and `SPLIT_DEFAULT` set to them.
- [ ] GPU split smoke re-run with production settings (`split_smoke.py`, after the score-floor fix), output identical to `combine_split` of two separate runs.
- [ ] Branch `seg-v6` merged.
- [ ] `score.py` `set_name` call-site fix (and `"set"` check in `check_freeze`) in, with a test.
- [ ] v6 generation complete and sanity-checked (counts, no failed scenes) before any dump.
- [ ] Leakage check passed (zero mesh, generator, template overlap vs train, val, dev) and its output committed.
- [ ] This document's TO FILL fields filled (CAND, combiner parameters, N and item count, leakage output, scratch purge date, deployed commit, power numbers) and the DRAFT banner replaced by the freeze record.

## Open points for the controller

1. **`set_name` / `"set"` do not exist yet.** `freeze.check_freeze(marker, commit, adapter_sha256)` has no set argument and does not read `"set"`; its errors say "v5". Recommend: add `set_name` to `check_freeze`, require `m["set"] == set_name`, call it from `score.py` with the scored set (reserved sets only, one marker per set), and add the same check to the sbatch freeze step. Until then a v5 marker would validate for v6 if the commit matched.
2. **Stock arms skip the adapter check.** `score.py` passes the arm's `adapter_sha256`, which is `None` for C0 and C1, so only a hybrid / adapter CAND is checked against the marker's adapter sha. Recommend: accept (the adapter is irrelevant to stock arms) but check the marker's sha against the file in the sbatch freeze step at deploy time.
3. **Own-item rate wording.** The plan defines it as "1 - merged share - missed share"; DEV.md and code use `matched / n_gt`, because `missed_pct` already includes blob members that `merged_share_pct` counts. This draft pins the code definition. Recommend the controller confirm that this pin is acceptable.
4. **Dish-total APE has no interval, and its direction is asymmetric.** A(d) and B(d) use points of `dish_total_median` only (medians over scenes, N small). Recommended: keep as stated; it can fail A on a tiny point difference even when the other three conditions pass strongly. Decide now whether A(d) should have a tolerance. (No change made here.)
5. **Float equality at 0.25 / 1.0 / 0.0.** Ties are only reachable by the `extra_items` difference (integer count differences over N; exact 0.25 needs N divisible by 4, e.g. 300, not 150). `d.mean()` of integer-valued floats is exact, so equality is computable. No change needed; stated for completeness.
6. **Per-item key alignment.** Own-item pairing in `score.py` indexes `own[...][(scene, gid)]` over the keys from `per_item`; a mismatch raises KeyError (loud), not a silent drop. Fine.
7. **Test B when CAND is named differently.** `compare.py` validates `generic_prompt` only for arm names whose prefix before `_` is in `ARMS`; the CAND replay variant must be named exactly `C2`, `C3`, `C4` or `C4m` (not a grid name `g07`) at v6, or its generic prompt is not checked. Recommend: run CAND under its `ARMS` name, and record the combiner parameters from the dump's `split_params` index.
8. **Dev-only `compare`/sbatch.** `compare.py` defaults `--sets` to the dev sets and the sbatch only knows `SET=dev`; v6 needs `--sets v6h --freeze` and a `SET=v6` branch (precondition 3 in section 7). Not a rule ambiguity, but without it the rule cannot be read off.
9. **Test B skipped on A-fail.** The plan says B is evaluated "only if A passes"; this draft makes that mechanical (B's compare job is not run if A fails, so no v6 B number exists). Recommend keeping it, so a failed A cannot be followed by a "look" at B.
