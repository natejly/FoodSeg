# Main-path segmentation upgrade: v6 confirmatory pre-registration

> **FREEZE RECORD (2026-11-30).** In force from the freeze commit (the commit that adds this text; its hash and the deployed tree are recorded in `results/seg_upgrade/v6/FREEZE.json` and in the run record appended below). Append-only after this commit. CAND = C3 under option A (freeze rule applied as written, no amendment, no vt05). Plan: `docs/superpowers/plans/2026-11-27-seg-upgrade.md` (Task 3). Dev protocol and metric definitions: `results/seg_upgrade/DEV.md`.
> After the freeze commit this file is append-only. Plan: `docs/superpowers/plans/2026-11-27-seg-upgrade.md` (Task 3). Dev protocol and metric definitions: `results/seg_upgrade/DEV.md`.

Fields filled at freeze: CAND = C3, N = 150, leakage output, purge date, power numbers. The deployed commit is the freeze commit itself (a commit cannot contain its own hash): `git archive` of the freeze commit is deployed with a `COMMIT` file, the marker names that hash, and the run record below repeats it.

## 1. Question and hypotheses

Question: should the main path (`foodscan.main.SETTINGS`) change its segmentation configuration, on synthetic scenes with oracle names?

- **Test A (C1 vs C0).** H_A: the prompt config alone ("single food item" + `merge="none"`, stock SAM 3) raises the own-item rate and lowers strict median APE relative to the current main path (default prompts, `merge="name"`), without adding spurious items.
- **Test B (CAND vs C1).** H_B: the frozen candidate (a hybrid with the LoRA adapter as splitter, or another dev winner) raises the own-item rate relative to C1 and is not worse on mean strict APE (non-inferiority margin +2.0 points), without adding spurious items.

Origin. Both hypotheses come from the LoRA track's v5 and dev results (`results/sam3_lora/README.md`, `results/BEST_RESULTS.md` section 10): the stock "single food item" + `merge none` arm scored far better than the default config on v5 and dev (unpaired, different commits), and the adapter halved merged and missed items on v5 without improving volume. They were therefore formed after seeing v5 and are **post hoc relative to v5**; v5 is spent (`results/sam3_lora/PREREG.md` Amendment 10), which is why a fresh set (v6) is used. Dev (174 scenes) is exploratory and selects CAND only.

## 2. Arms

All three arms: oracle names, `poses="arkit"`, the harness geometry settings (`run_meal` defaults, volume auto), SAM 3 image mode (stock weights sha256 `9999e234...8c9e`, sam3 0.1.4, provenance gate in `scripts/bouchet/seg_upgrade_eval.sbatch`), TF32 on, fp16 inference, one deployed commit (the freeze commit, see the banner) for all dumps, replays and scores. Replay config is `pipeline/eval/seg_upgrade/arms.py` at that commit; copied here:

Shared base: `seg_mode="image"`, `linker="covote"`, `merge="name"`, `simplify_names=False`, `partition="columns"`.

| arm | generic prompt | adapter | merge | meaning |
|---|---|---|---|---|
| C0 | `"food"` | `"none"` (stock) | `"name"` | the current main path |
| C1 | `"single food item"` | `"none"` (stock) | `"none"` | prompt config alone |
| CAND = C3 | `"single food item"` | `"all"` (adapter R4 everywhere) | `"none"` | the one candidate frozen by the plan's Freeze rule on dev (C1, C2, C3, C4 or C4m); on v6 it runs under its `ARMS` name, with the frozen combiner parameters written into `SPLIT_DEFAULT` at the freeze commit |

If CAND = C1, v6 has two arms and only Test A is run. CAND = C3 is not a hybrid: the next two paragraphs and the hybrid dump check in section 11 do not apply (no `combine` stage, no `SPLIT_DEFAULT` values). If CAND were a hybrid (C4 / C4m): stock masks with the frozen adapter R4 (`adapter_r4_4ep_step4500.pt`, sha256 `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`) as splitter / adder through `foodscan.segment.combine_split`, parameters (TO FILL AT FREEZE): `min_frac = ___`, `min_px = ___`, `iou_same = ___`; `min_score = segment.NAME_THRESH = 0.2` (`SPLIT_DEFAULT["min_score"]`, not tuned); the 50 % outside-every-stock-mask rule for added instances is fixed in code (not tuned). Dev grid these were chosen from: `min_frac` in {0.15, 0.25, 0.40} x `min_px` in {500, 2000} x `iou_same` in {0.5, 0.8}.

Provenance. Result rows carry `git_commit` (the commit of the SAM dump), `replay_commit` (the tree that ran the `run_meal` replay) and, for combined (`split`) arms, `combine_commit`. All arms of a comparison must share `replay_commit`, `pipeline_version`, numerics, weights sha256 and the dump `git_commit`; the scorer raises on any difference, on a missing `replay_commit`, and on a combined arm without `combine_commit`. Adapter rule: a stock arm's rows must have `adapter_sha256` null; an arm that loads the adapter must have it equal to the marker's `adapter_sha256`; the marker's commit check applies to every arm.

CAND = C3 needs no combine stage; v6 jobs: dumps `STAGE=dump GEN=food ARM=stock`, `GEN=single ARM=stock`, `GEN=single ARM=lora`; `STAGE=run ARMCFG=C0|C1|C3`; `STAGE=ov ARMCFG=...`; `STAGE=compare REF=C0 ARM=C1` and `REF=C1 ARM=C3` (`scripts/bouchet/seg_v6_submit.sh submit`). Only for a hybrid would these be needed (`NAME`, `DUMP`, `VARIANT`): `STAGE=combine NAME=<NAME> PARAMS='{"min_frac":..,"min_px":..,"iou_same":..}'` (writes `$SROOT/dump/split_<NAME>` from the `single_stock` and `single_lora` dumps), then `STAGE=run ARMCFG=<CAND> DUMP=split_<NAME> VARIANT=<CAND>`, `STAGE=ov VARIANT=<CAND>`, and `compare ... ARM=<CAND> REF=C1`. NAME = ___, DUMP = ___, VARIANT = ___ (VARIANT must be exactly `C4` or `C4m`, so that `compare.py` checks the generic prompt). The dump's recorded `split_params` must equal the frozen values (checklist item, section 11).

C0 is tied by a unit test (`tests/test_seg_upgrade.py::test_c0_matches_main_settings`) to `foodscan.main.SETTINGS` for the **segmentation settings only** (generic prompt, merge, linker, seg_mode, partition, simplify_names) and to what `main.run` passes to `run_meal.run`. It is not the full end-to-end main path (no VLM naming, no pose refinement from real ARKit noise, because names are oracle and poses are `arkit` for every arm).

## 3. Data

Set `v6h`: freshly generated synthetic scenes (v5 recipe, new seeds, asset pool held out of adapter training), scene list `results/seg_upgrade/splits/v6.txt`, registered in `eval.samlift_report.RESERVED`.

- Size: 150 scenes, extendable to at most 300 by the plan's pre-stated recipe (Task 2 Step 1): N is the smallest value in [150, 300] for which the interval half-widths of Test A's and Test B's bootstrap statistics, estimated from the dev paired SEs in `DEV.md`, are no larger than half the dev effects; the calculation is recorded in `V6.md`. **N is fixed before any v6 dump.** N = 150 (the recipe minimum; dev SEs scaled to 150 give half-widths below the dev effects, section 8). GT items in the 150 scenes: 483 (gt.json; the scored subset is fixed by the harness's `scored` flag and reported with the results). V6.md is committed in the freeze commit.
- Shared with v5: the held-out asset pool (meshes), the generator families and meal templates, and the generation recipe and scene code. New: scene seeds, scene instances (layouts, cameras, trajectories), the scene list. State in `V6.md` exactly which meshes, generators and templates v6 shares with v5; that sharing is a disclosure (section 9), not a violation, because v5 was never training data.
- Leakage requirement (fatal): zero mesh, generator and template overlap between v6 and train, val and dev (`pipeline/eval/sam3_lora/split_check.py`). Leakage check (PASS: zero mesh, generator and template overlap v6 vs train, val and dev; no seed/scene-index overlap): verbatim output in `results/seg_upgrade/v6/readiness.txt` (copy of the run of `scripts/bouchet/seg_v6_prep.sh` on 2026-11-30), summary in `V6.md`; shared-with-v5 inventory in `results/seg_upgrade/v6/v5_sharing.txt`.
- Scratch purge: the cluster scratch holding v6 scenes is purged on a fixed date; purge date = about 2026-12-27 (30 days after generation). The scene list, the freeze marker and all JSON outputs that decide the tests are copied into the repo before that date.

## 4. Metrics

Definitions are copied from `DEV.md` "Metric definitions" and checked against the code at the pinned commit (`pipeline/eval/sam3_lora/score.py`, `pipeline/eval/seg_upgrade/compare.py`, `pipeline/eval/synthstack_report.py::boot`). All are per scored GT item unless noted. Bootstrap for every interval: **scene-clustered, paired, seed 0, 10,000 resamples, percentile 2.5 and 97.5** (`score.SEED`, `synthstack_report.N_BOOT`; the seed and resamples are written to the output JSON under `bootstrap`). Every difference is **arm minus reference** (negative = arm better for APE metrics; positive = arm better for own-item rate). Intervals are lists `[point, lo95, hi95]`.

Output (confirmed against the tree at `6f53d43e`): each comparison is one `STAGE=compare` job of `scripts/bouchet/seg_upgrade_eval.sbatch` with `SET=v6` (list `$PROJ/seg_upgrade/splits/v6.txt`, sets `v6h`, root `$SROOT/v6`, `FREEZE_MARKER` set, `CODE` the deployed tree). It runs `python -m eval.seg_upgrade.compare --ref REF --arm ARM --list LIST --sets v6h --freeze FREEZE_MARKER --runs $SROOT/v6/runs --ov $SROOT/v6/ov --out $SROOT/v6/out/cmp_ARM_vs_REF.json`. Test A: `REF=C0 ARM=C1` -> `cmp_C1_vs_C0.json`. Test B: `REF=C1 ARM=<CAND>` -> `cmp_<CAND>_vs_C1.json` (CAND is the arm name from `ARMS`: C2, C3, C4 or C4m). Each file also records `bootstrap` {seed, n_boot}, `sets`, and per-arm `meta` (`git_commit` = SAM-dump commit, `replay_commit`, `combine_commit`, `pipeline_version`, numerics, weights sha256, `adapter_sha256`). The outputs are copied to `results/seg_upgrade/v6/` after the verdict (section 11).

| metric | exact definition | file and JSON field | sign |
|---|---|---|---|
| Own-item rate | `matched / n_gt` over scored GT items; `matched` = harness `gt_rows` status "matched" (the kept item owns exactly this one scored GT item). The plan's "1 - merged share - missed share" wording is superseded (controller ruling): it double counts blob members. | `own_item_rate` = `{REF: x, ARM: y}`; difference `own_item_rate_diff` = `[point, lo95, hi95]` (paired per-item indicator, scene bootstrap) | ARM - REF |
| Strict median APE | Strict APE of a GT item: the kept item that owns it (at most one GT item per kept item, best point-overlap) has its full volume scored, APE = 100 abs(est/gt - 1); every other scored GT item (merged-away, dropped, no lifted points) has APE 100. Median over all scored GT items. | `strict_median` = `{REF: [med, lo, hi], ARM: [...]}` | reported |
| Difference of strict medians | median strict APE(ARM) - median strict APE(REF) over the same items; the interval bootstraps the same statistic in every resample (`synthstack_report.boot`). | `paired_median_diff` = `[point, lo95, hi95]` | ARM - REF |
| Mean capped paired strict APE difference | mean over GT items of min(strict APE, 100)(ARM) - min(strict APE, 100)(REF); merged-away and missed items are 100; paired scene bootstrap of that mean. | `mean_capped_diff` = `[point, lo95, hi95]` | ARM - REF |
| Extra items per scene | per scene, the number of kept items (result `items`, after `run_meal`'s same-name merge and partition; `dropped_items` excluded) that own no scored GT item (`item_rows` orphan); mean over scenes. An item owning only an unscored tiny GT item counts as extra. | `extra_items_per_scene` = `{REF: x, ARM: y, "diff": [point, lo95, hi95]}`; the decision reads `diff[0]` | ARM - REF |
| Dish-total median APE | median over scenes of 100 abs(sum of kept item volumes / scored total - 1). Point estimates only are used in the rules (unrounded). | `dish_total_median` = `{REF: x, ARM: y, "diff": y - x}` (points, from `score.py` `dish_total_median_ape[0]`; `verdict.py` reads `diff`; the interval per arm is in `dish_total_median_ci`, not used in the rules) | ARM - REF |
| Reported, not decisive | merged share and missed share; `extra_items_no_owner_per_scene` (kept items owned by no GT item at all) | `merged_share_pct`, `missed_pct`, `extra_items_no_owner_per_scene` | - |

Strict APE is the unchanged `eval.honest_metric.scene_rows` convention of the LoRA track.

## 5. Decision rule

### 5.1 Verbatim from the plan

> **v6 rule (Task 3), fixed-sequence so no multiplicity correction is needed:**
>
> - **Test A, C1 vs C0.** Pass iff all hold: (a) own-item rate difference (C1 − C0) has its 95% lower bound above 0; (b) difference of strict medians (C1 − C0) has its 95% upper bound below 0; (c) extra items per scene, C1 − C0 ≤ +0.25 (unrounded point estimates); (d) dish-total median APE, C1 ≤ C0 (point).
>
> **Amendment 2026-11-27 (plan, before any dev or v6 result), supersedes the text above where it differs:** A(d) is dish-total median APE, C1 − C0 ≤ +1.0 point (unrounded points; same tolerance as B(d), set before any C0-vs-C1 result from this harness exists, so that a zero-tolerance comparison cannot fail A on noise). Own-item rate is `matched / n_gt` (the "1 − merged − missed" wording double counts blob members). Both comparisons are always computed and reported; if A fails, B is descriptive and cannot trigger adoption.
> - **Test B, CAND vs C1** (only if Test A passes and CAND ≠ C1). Pass iff all hold: (a) own-item rate difference (CAND − C1) has its 95% lower bound above 0; (b) mean paired strict APE difference (CAND − C1) has its 95% upper bound below +2.0 points (non-inferiority); (c) extra items per scene, CAND − C1 ≤ +0.25; (d) dish-total median APE, CAND − C1 ≤ +1.0 point.
> - **Adoption:** A and B pass → adopt CAND. Only A passes → adopt C1. A fails → the main path stays on C0. Any abort after a v6 score exists is final; a job that fails before any score is written may be rerun for infrastructure reasons only.

### 5.2 Mechanical read-off

**The decision of record is the output of `eval.seg_upgrade.verdict`**, run once after the compare jobs (on the cluster, or locally on the copied JSON). Exact commands (`--sets` defaults to `v6h` and **must not be passed** for the confirmatory run):

- CAND != C1: `python -m eval.seg_upgrade.verdict --a cmp_C1_vs_C0.json --b cmp_<CAND>_vs_C1.json --cand <CAND> --out verdict.json` (`--cand` is required with `--b` and must name the candidate arm, not C1).
- CAND = C1: `python -m eval.seg_upgrade.verdict --a cmp_C1_vs_C0.json --out verdict.json` (`--cand C1` is also accepted; any other `--cand` without `--b` raises).

Output `$SROOT/v6/out/verdict.json`, copied to `results/seg_upgrade/v6/verdict.json`. Fields: `sets`; `confirmatory` (true iff `sets` is exactly `["v6h"]`); `provenance` (the shared `git_commit`, `replay_commit`, `pipeline_version`); `test_A` and `test_B` (each `conditions` = list of `{name, value, op, threshold, pass}`, `arms` = [arm, ref], and `pass`; `test_B.descriptive` is true when A failed, `test_B` is null when CAND = C1); `units`; optional `note`; and the outcome **`adopt`**, one of `"C0"`, `"C1"` or the CAND arm name. **A v6 verdict is valid only with `confirmatory: true`.** Dev dry runs pass `--sets <dev set names>` (the dev compare files record `sets`); their output has `confirmatory: false` and they are not verdicts.

Guards enforced by the script (it raises, it does not warn): file A must be arm C1 / ref C0; file B must be ref C1 with arm equal to `--cand` (a swapped file would flip every sign); each file's `sets` must equal `--sets`; each file's `meta` must hold both arms; `git_commit` (SAM-dump commit), `replay_commit` and `pipeline_version` must be present (not null) and equal across the two arms of each file and between files A and B; non-finite (NaN or infinite), missing or null values fail their condition. Units: own-item rate is a fraction (0-1; its threshold is 0, so unit-free), APE metrics are percentage points, extra items are per scene. The table below is the specification the script is held to; if the script and this text disagree, the disagreement is reported and is not resolved silently.

`python -m eval.seg_upgrade.verdict --a cmp_C1_vs_C0.json --b cmp_CAND_vs_C1.json --cand CAND --out verdict.json` (omit `--b` and `--cand` when CAND = C1), output `$SROOT/v6/out/verdict.json`, copied to `results/seg_upgrade/v6/verdict.json`. Fields: `test_A` and `test_B` (each `conditions` = list of `{name, value, op, threshold, pass}`, and `pass`; `test_B.descriptive` is true when A failed) and **`adopt`**, one of `"C0"`, `"C1"` or the CAND arm name. Units: own-item rate is a fraction (0-1; its threshold is 0, so unit-free), APE metrics are percentage points, extra items are per scene. The table below is the specification the script is held to; if the script and this text disagree, the disagreement is reported and is not resolved silently.

Let `cA = cmp_C1_vs_C0.json`, `cB = cmp_CAND_vs_C1.json`. All values unrounded, as read from the JSON.

Test A passes iff all four are true:
- A(a): `cA["own_item_rate_diff"][1] > 0`
- A(b): `cA["paired_median_diff"][2] < 0`
- A(c): `cA["extra_items_per_scene"]["diff"][0] <= 0.25`
- A(d): `cA["dish_total_median"]["diff"] <= 1.0` (= C1 - C0)

Test B passes iff all four are true:
- B(a): `cB["own_item_rate_diff"][1] > 0`
- B(b): `cB["mean_capped_diff"][2] < 2.0`
- B(c): `cB["extra_items_per_scene"]["diff"][0] <= 0.25`
- B(d): `cB["dish_total_median"]["diff"] <= 1.0` (= CAND - C1)

Tie rule: comparisons use the unrounded point estimates and bounds; equality falls on the side the plan's inequality states. Strict: A(a) lower bound must be above 0 (equal to 0 fails), A(b) upper bound below 0 (equal fails), B(a) above 0 (equal fails), B(b) below 2.0 (equal fails). Non-strict: A(c), B(c) pass at exactly 0.25; A(d) and B(d) pass at exactly +1.0. Rule: every "<= +x" condition passes at equality; every "CI bound above / below 0" condition fails when the bound equals 0. A missing, null or NaN field fails its condition.

Sequence (implemented in `verdict.py`): both comparisons (C1 vs C0, and CAND vs C1 when CAND != C1) are always computed and reported. Test B counts as a test only if Test A passes and CAND != C1; if Test A fails, B's numbers are descriptive and cannot trigger adoption. Verdict: A and B pass -> adopt CAND; A passes and (B fails, or CAND = C1) -> adopt C1; A fails -> main path stays on C0. An inconclusive or failing result in either test is "no adoption for that test", written up as such.

## 6. Coverage and abort policy

- All arms must cover the identical scene and scored-GT-item sets, equal to the v6 list (`v6.txt`, N scenes); a missing, errored or extra run file, an arm pair differing in scene set, GT-item set, `git_commit` (the commit of the SAM dump), `replay_commit` (the tree that ran the replay; required on every row and equal across arms), numerics (TF32 / fp16), weights sha256 or pipeline version, rows mixing any of these within an arm, a combined (`split`) arm without `combine_commit`, a lora-source arm without an adapter sha256 (or a stock arm with one), or `paired_items` != scored GT items, makes the scorer raise. A raise aborts the test; it is never worked around by dropping scenes or items.
- A job that fails before any v6 score is written may be fixed and rerun for infrastructure reasons only (no config, parameter, or code change that touches segmentation, the combiner or the metrics); all arms are re-dumped if the evaluation commit changes.
- Once any v6 score exists (any `cmp_*.json` or scorer output), it is final: no rerun, no reselection, no second candidate, no change of N.
- No inspection of v6 SAM outputs, masks, overlays, per-scene or per-item numbers before the scores are written. Failure analysis is run only after the verdict is recorded and is descriptive.
- Every v6 stage of `seg_upgrade_eval.sbatch` (prov, dump, combine, run, overlap, compare) requires the freeze marker, validated before anything is written (exit 4); this is stricter than the minimum and consistent with it. The script refuses `SET=v5`. `--freeze` reaches `compare` only after that gate passed; `--look` is never passed. The v6 branch also refuses `LISTF`, `SROOT_OVERRIDE` and `LIMIT` (smoke-test overrides; exit 4), and requires `$CODE/COMMIT` to exist and equal the marker's commit (a stale or wrong tree aborts).

## 7. Freeze marker

`FREEZE.json` = `{"commit": "<full 40-char sha of the deployed commit>", "adapter_sha256": "aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f", "set": "v6h"}`. Required at every v6 stage. In the tree (`eval.sam3_lora.freeze.check_freeze(marker, commit, adapter_sha256, set_name="v5h")`): the marker must exist and hold `commit` and `adapter_sha256`; its `"set"` must equal `set_name` (a marker without a `"set"` field counts as `v5h` only, so a v5 marker cannot open v6); its commit must equal the code `COMMIT` about to run (every arm); `adapter_sha256` is compared only when the caller passes one (arms that load the adapter). The `sam3_lora_eval.sbatch` gate passes `--set v6h` for `SET=v6`. `eval.sam3_lora.score` repeats the check per arm for every reserved set in `--sets`, with `set_name` set to that set (seen at line ~151 of `score.py`). The marker is written only by the freeze commit. Marker contents and its copy in `results/seg_upgrade/v6/FREEZE.json` are written right after the freeze commit (marker commit = the freeze commit hash, adapter sha as above, set `v6h`). sha256 of `v6.txt`: `dab92425eeb0a2c6952195ddba1fac1badd840ddcb2402a675a91660338ba54c`.

Rule for stock arms: the commit check applies, the adapter-sha check does not; stock rows must carry `adapter_sha256` null (`score.arm_meta`), and an adapter-using CAND must carry the marker's sha.

Code state confirmed in the tree at `6f53d43e` (re-verify that the freeze commit contains it): `seg_upgrade_eval.sbatch` has `SET=v6` with the gate `python -m eval.sam3_lora.freeze --set v6h --marker $FREEZE_MARKER --commit <deployed COMMIT>` (plus `--adapter` for stages that use the adapter: dump `ARM=lora`, combine, adapter or split dumps, C3 / C4 / C4m / grid variants; stock-only stages check commit and set only); `compare.py --sets v6h --freeze`; the `score.py` per-set `check_freeze(..., set_name=s)` call and the `replay_commit` / `combine_commit` assertions; `v6h` in `RESERVED`; `verdict.py`.

Deploy requirement: the sbatch reads the list from the cluster at `$PROJ/seg_upgrade/splits/v6.txt`, while the committed list is `results/seg_upgrade/splits/v6.txt` (the `git archive` of the code tree does not carry `results/`). The list is copied to the cluster at deploy and the two copies compared with `cmp`; the list's sha256 is part of the freeze record.

## 8. Power statement

Dev paired SEs (174 scenes, 552 scored GT items; SE = CI width / 3.92 from `head_d98b8a25/out/cmp_*.json`), scaled to N = 150 by sqrt(174/150) = 1.077; MDD = 2.8 SE.

| statistic | dev effect | dev SE | SE at N=150 | MDD (2.8 SE) | expected 95% half-width | threshold |
|---|---|---|---|---|---|---|
| A: own-item diff C1-C0 | +0.290 | 0.0277 | 0.0298 | 0.083 | 0.058 | lo95 > 0 |
| A: strict-median diff C1-C0 | -13.70 | 3.73 | 4.02 | 11.2 | 7.9 | hi95 < 0 |
| A: extra/scene diff C1-C0 | +0.954 | 0.142 | 0.153 | 0.43 | 0.30 | point <= +0.25 |
| A: dish-total median diff C1-C0 | +1.15 (point only) | n/a | n/a | n/a | n/a | point <= +1.0 |
| B: own-item diff C3-C1 | +0.071 | 0.0175 | 0.0188 | 0.053 | 0.037 | lo95 > 0 |
| B: mean capped diff C3-C1 | -2.33 | 0.906 | 0.976 | 2.73 | 1.91 | hi95 < +2.0 |
| B: extra/scene diff C3-C1 | -0.845 | 0.142 | 0.153 | 0.43 | 0.30 | point <= +0.25 |
| B: dish-total median diff C3-C1 | -0.12 (point only) | n/a | n/a | n/a | n/a | point <= +1.0 |

N = 150 gives expected half-widths below half the dev effect for A(a), A(b), A(c) and B(a); B(b) is a non-inferiority bound far from the dev point (-2.33 vs +2.0). Stated before any v6 number: on the dev point estimates A(c) (+0.95 vs +0.25) and A(d) (+1.15 vs +1.0) fail, so Test A is expected to fail and Test B would then be descriptive. This is the consequence of applying the freeze rule as written (CAND = C3) and is not a reason to change the rule.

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
- [ ] `score.py` per-set `check_freeze(..., set_name=s)` call-site verified in the tree at the freeze commit, with a test.
- [ ] `replay_commit` / `combine_commit` provenance assertions in `score.py` verified in the tree, all arms of each comparison sharing `replay_commit` and `pipeline_version`.
- [ ] v6 harness support implemented: `SET=v6` branch with the freeze gate in `scripts/bouchet/seg_upgrade_eval.sbatch`, `compare.py --sets v6h --freeze`; exact commands and output paths in section 4 confirmed against it.
- [ ] v6 generation complete and sanity-checked (counts, no failed scenes) before any dump.
- [ ] Leakage check passed (zero mesh, generator, template overlap vs train, val, dev) and its output committed.
- [ ] v6 list copied to the cluster (`$PROJ/seg_upgrade/splits/v6.txt`), the two copies compared with `cmp`, and the list's sha256 written in the freeze record.
- [ ] If CAND is a hybrid: the combined v6 dump's recorded parameters equal the frozen values. Layout from `combine_dump.py`: one file `$SROOT/dump/split_<NAME>/<set>/<scene>.npz` per scene, each holding an `index` entry (JSON) with `split_params` (`min_frac`, `min_px`, `iou_same`, `min_score`), `split_counts` (`stock_kept`, `stock_split`, `lora_out`, `home_ties`), `combine_commit` and `arm: "split"`. Check, which must print `files N mismatched 0` with N equal to the scene count of `v6.txt`: `python -c "import numpy as np,json,glob,sys;P=json.loads(sys.argv[1]);C=sys.argv[3];fs=glob.glob(sys.argv[2]+'/*/*.npz');I=[json.loads(str(np.load(f)['index'])) for f in fs];bad=[1 for i in I if i['arm']!='split' or i['combine_commit']!=C or any(i['split_params'].get(k)!=v for k,v in P.items())];print('files',len(fs),'mismatched',len(bad));sys.exit(bool(bad))" '{"min_frac":..,"min_px":..,"iou_same":..,"min_score":0.2}' $SROOT/dump/split_<NAME> <deployed commit>`; also confirm `SPLIT_DEFAULT` at the frozen commit holds the same values. The command was written from the code and has not been run on a real dump: **to verify on the first dev dump when the cluster returns**.
- [ ] The hybrid dump `split_params` command above has been run once on a dev combined dump (`split_g..`) and printed `mismatched 0` (dry run of the check itself, before the freeze).
- [ ] This document's TO FILL fields filled (CAND, combiner parameters, N and item count, leakage output, scratch purge date, deployed commit, power numbers) and the DRAFT banner replaced by the freeze record.

## 12. After the verdict (checklist)

- [ ] `verdict.json` and every `cmp_*.json`, the scorer outputs, the provenance files and `FREEZE.json` copied from `$SROOT/v6/out/` to `results/seg_upgrade/v6/` and committed, before the scratch purge date.
- [ ] Verdict and run record appended to this file (append-only); failure analysis only after that, descriptive.

## Controller rulings (2026-11-27, applied above)

1. Marker set binding resolved in code (`check_freeze(..., set_name)`; a marker without `"set"` is `v5h` only); the `score.py` call-site is a precondition until verified at freeze.
2. Stock arms: commit check applies, adapter-sha check applies only to arms that load the adapter (section 7).
3. Own-item rate is `matched / n_gt`; the plan's "1 - merged - missed" wording is superseded.
4. A(d) is C1 - C0 <= +1.0 point; B(d) unchanged.
5. CAND runs under its `ARMS` name with frozen `SPLIT_DEFAULT`; v6 harness support is a precondition; commands are TO CONFIRM AT FREEZE.
6. Both comparisons always computed and reported; B is descriptive if A fails.
7. Ties: "<= +x" passes at equality; a CI bound exactly 0 fails.
8. Provenance: `git_commit`, `replay_commit`, `combine_commit`; arms must share `replay_commit` and `pipeline_version`.

## Open points for the controller

No contradiction between the code and the amended rule (fields, signs, thresholds, tie sides) was found; `verdict.py` at `7065a1fd` implements A(a)-(d) and B(a)-(d) as written. Remaining notes:
1. (Struck: an earlier note that `verdict.py` silently adopts C1 when `--b` is missing. It now raises unless `--cand` is absent or C1, and requires `--cand` with `--b`.)
2. The sbatch decides `USES_ADAPTER` by a glob over the concatenated stage, ARM, DUMP, VARIANT, REF and ARMCFG strings. A false positive only adds an adapter check (stricter, harmless). Recommend using the standard variant names only (C0, C1, C2, C3, C4, C4m).
3. The hybrid `split_params` check command is derived from the code and unrun; it is a precondition to verify on the first dev dump.

## Freeze record addendum (2026-11-30, appended at freeze)
- CAND = C3 (`arms.ARMS["C3"]`: generic "single food item", adapter "all", merge "none"); no combiner parameters. Dev numbers: `DEV.md` "Results" and "CAND frozen"; strict median C0 45.04, C1 31.34, C3 27.87; own-item 59.2 / 88.2 / 95.3 %; extra/scene 0.16 / 1.11 / 0.26.
- Checklist section 11, hybrid-only items (combiner parameters, `split_params` check, split smoke) are not applicable to C3. The `score.py` per-set `check_freeze` and the provenance assertions are covered by `tests/test_seg_upgrade.py` and the sam3_lora scorer tests (33 passed at freeze). "Branch seg-v6 merged" is moot: the work is on `nov-checkpoint`.
- Expected outcome stated before v6: Test A is expected to fail on A(c) and A(d) (section 8).

## Deviation 1 (2026-11-30): v6 deploy omitted `data/density`; replay, overlap and compare stages rerun
- **What happened.** `seg_v6_submit.sh deploy` ran `git archive $F pipeline scripts`, so `code_8ddfaac5/` had no `data/density/bulk_density.csv` (the earlier dev trees did). Every v6 replay scene (C0, C3 and the C1 array while it ran) raised `FileNotFoundError` in `foodscan.density_table.DensityTable` and wrote an error stub `<scene>.json` with no `.lift.npz`; the array elements still exited 0 (COMPLETED). Overlap jobs 35190957 (C0) and 35190959 (C3) then failed on the missing lift file for `s007000`; compares 35190960/35190961 were cancelled by the dependency. The three GPU dumps (35190951-53) are valid and untouched.
- **Classification.** Harness bug (deploy omitted a data file), not infrastructure. The tree content at the freeze commit `8ddfaac5` contains that file (`git ls-tree` confirms); the deployed tree simply lacked it.
- **No score existed at the time of the fix.** No `cmp_*.json`, scorer output or verdict was produced; no v6 metric was computed or seen from any arm, so the fix cannot be informed by the result.
- **Fix (no change to scoring logic, arm definitions, thresholds, list, marker or adapter).** (1) `data/density` from commit `8ddfaac5` was extracted into `code_8ddfaac5/`, byte-identical to what a correct deploy would have shipped; (2) `seg_v6_submit.sh deploy` now also archives `data/density`; (3) a `resubmit` case reruns only run -> ov -> compare with the same flags, `FREEZE=8ddfaac5` pinning the freeze commit; (4) the failed run and overlap output was moved aside to `$SROOT/v6/failed_20261130/` (not deleted) so the resume logic does not skip the error stubs. The sealed code tree, `COMMIT`, freeze marker, v6 list and dumps are unchanged. The replays are CPU-only, so no further GPU time is used.
- **Run record.** Original job IDs `35190954-61` are superseded; new IDs are recorded in `results/seg_upgrade/v6/jobids.txt`. Replays rerun for all three arms (C1's array was cancelled mid-run, 35190955 and its overlap 35190958 cancelled, because its outputs were equally invalid).

## v6 results and verdict (2026-11-30; single confirmatory run after Deviation 1)
Run record: dumps 35190951-53 (original, valid); replay arrays 35195411-13, overlaps 35195414-16, compares 35195417 (Test A) and 35195418 (Test B), all COMPLETED, 0 GPU-h in the rerun (CPU partition). 150 scenes, 481 GT items, sealed list v6h, commit `8ddfaac5` for git/replay, same `pipeline_version` across arms, bootstrap seed 0, 10000 resamples. Files: `results/seg_upgrade/v6/cmp_C1_vs_C0.json`, `cmp_C3_vs_C1.json`, `verdict.json`, `FREEZE.json`, provenance files. `verdict.py` ran with no `--sets`; `confirmatory` is true.

| Arm | strict median APE [95% CI] | own-item | merged | missed | extras/scene | dish-total median |
|---|---|---|---|---|---|---|
| C0 | 73.76 [61.32, 100.0] | 44.3 % | 54.9 % | 34.3 % | 0.06 | 15.66 |
| C1 | 34.81 [30.78, 42.73] | 80.5 % | 19.1 % | 11.0 % | 1.08 | 12.77 |
| C3 | 35.95 [29.45, 42.30] | 90.9 % | 8.9 % | 4.8 % | 0.16 | 13.63 |

- Test A (C1 - C0): own-item +0.362 [+0.298, +0.425]; paired median strict APE -38.95 [-64.99, -26.61]; mean capped -15.56 [-19.11, -12.10]; extras diff +1.02 [+0.70, +1.38] (bound +0.25: **FAIL**); dish-total median diff -2.89 (bound +1.0: pass). A(a), A(b), A(d) pass, A(c) fails, so **Test A fails**, as stated before the run (section 8).
- Test B (C3 - C1, descriptive because A failed): own-item +0.104 [+0.063, +0.146]; paired median strict diff +1.14 [-4.02, +4.34]; mean capped -1.29 [-3.29, +0.69]; extras diff -0.92 [-1.29, -0.59]; dish-total diff +0.85. All B conditions pass (B(a), B(b), B(c), B(d)).
- verdict.py output: `"adopt": "C0"`, note "Test A failed: B is descriptive only, the main path stays on C0". **Nothing is adopted; `foodscan.main.SETTINGS` is unchanged.** Strict-median APE improves for C1 over C0 and own-item and merge/miss improve, but the pre-registered extras bound is exceeded by C1's extra items, and C3 passes its descriptive comparison only because the adapter removes those extras (1.08 to 0.16). Adoption of C3 would have required Test A to pass; it did not. Synthetic-only, oracle-name result.
