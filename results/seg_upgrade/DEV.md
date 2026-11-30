# Seg-upgrade, Task 1: dev exploration, combiner tuning, candidate freeze (2026-11-27)

**Dev is exploratory.** Nothing here confirms anything; v6 is the confirmatory set and has not been touched (no dump, no score), v5 is spent and was never opened in this task. All numbers below are on the 174 dev scenes of the LoRA track (552 scored GT items; dev shares assets with the adapter's training set, `results/sam3_lora/PREREG.md` Amendments 1 and 3, so the adapter arms are flattered on dev). Written in two parts: the pre-run protocol (committed before the grid was run) and the results.

## Protocol (written before the grid was run)

Harness: `scripts/bouchet/seg_upgrade_eval.sbatch` on the LoRA track's dump, CPU replay and strict scorer (`eval/sam3_lora/score.py`, all assertions on). Oracle names, poses arkit, volume auto, image mode, as in the LoRA benchmark.

Arms (`pipeline/eval/seg_upgrade/arms.py`): C0 = `foodscan.main.SETTINGS` (generic "food", merge name; tested against `main.run`'s call to `run_meal.run`), C1 = "single food item" + merge none, C2 = "single food item" + merge name, C3 = C1 with adapter R4 everywhere, C4 = hybrid (stock masks, adapter R4 as splitter / adder, `segment.combine_split`) + merge none, C4m = C4 + merge name. Adapter: the frozen R4 (`adapter_r4_4ep_step4500.pt`, sha256 `aa54f267...`).

Provenance and commits (see the Provenance section below for the final rule): every dump (stock "food", stock "single food item", adapter "single food item") was made fresh at one commit and replayed and scored at that same deployed tree; the rows carry the dump's commit, which therefore equals the replay commit. The LoRA track's older dumps (commit `60f38ba6`) are used only for a CPU smoke test.

Metrics (scorer additions, additive JSON keys; old keys unchanged, tested):
- **own-item rate**: share of scored GT items whose owner kept item owns that GT item alone (harness `gt_rows` status "matched"; = 1 - merged share - missed share without the double count of blob-merged items that the older `missed_pct` includes).
- **mean capped paired difference**: mean over GT items of strict APE(arm) - strict APE(ref), each APE capped at 100 first (a missed or merged-away item is 100).
- **extra items per scene**: kept items in the result JSON (`items`, i.e. after `run_meal`'s own same-name merge and the partition step, the rows a user would see; `dropped_items` are excluded) that own no *scored* GT item (harness `item_rows` "orphan"), mean over scenes. Ambiguity: an item that owns only an unscored (tiny) GT item counts as extra under this rule. A second number, `extra_items_no_owner_per_scene`, counts only kept items that no GT item at all (scored or not) owns; it is reported but the freeze guard uses the first (it is the harness's existing convention and the stricter one).
- strict median APE and the paired difference of strict medians (`paired_strict_*`, unchanged), dish-total median APE. All CIs: scene-clustered paired bootstrap, seed 0, 10,000 resamples.

Combiner (`segment.combine_split`, applied per prompt per frame; plate/bowl/cup/fork/knife/spoon/napkin/phone stay stock): an adapter instance counts toward splitting stock mask S if S is its largest-overlap stock mask and its area inside S is >= max(`min_frac` * |S|, `min_px`); a split needs >= 2 such instances and none of the adapter instances may be the same object as S (IoU >= `iou_same` keeps S). An adapter instance not used and with at least 50 % of its area outside every stock mask (fixed, not tuned) and >= `min_px` pixels is added. Instances below 0.2 (the lowest threshold `segment_scan` applies) are dropped first in both lists, so the offline replay equals what the live `lora_mode="split"` backend does.

Grid (12 combinations, all with merge none, tuned on dev only): `min_frac` in {0.15, 0.25, 0.40} x `min_px` in {500, 2000} x `iou_same` in {0.5, 0.8}, named g01..g12 in that nesting order (min_frac slowest, iou_same fastest). Selection: among the combinations that pass the freeze rule's two guards (mean paired strict APE vs C1 <= +1.0 point at the point estimate; extra items per scene <= C0's + 0.25), the highest dev own-item rate; ties within 0.5 points: lower mean capped diff vs C1. C4m is then run with the chosen parameters.

Freeze rule (plan, applied as written): among C1, C2, C3, C4, C4m drop any candidate with mean paired strict APE vs C1 worse than +1.0 (point) or extra items per scene above C0's by more than 0.25; of the rest CAND = highest dev own-item rate; within 0.5 points prefer the one that needs no adapter, then the lower strict median. None survives -> CAND = C1. C1 worse than C0 on dev is reported prominently.

## Status (2026-11-27, session interrupted: Bouchet unreachable, DNS for bouchet.ycrc.yale.edu returned NXDOMAIN)

Results are NOT yet in this file. Submitted at deployed tree `06ff8224` (`$PROJ/seg_upgrade/code_06ff8224`, outputs under `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seg_upgrade/06ff8224/`): the three fresh dumps (jobs 34897882 food/stock, 34897884 single/stock, 34897885 single/adapter), the C0..C3 replays (34897886-34897889) and overlaps (34897890-34897893), and the 12 grid points g01..g12 (combine + replay + overlap chains 34897894-34897929). Checked so far: CPU chain (combine, replay, overlap, compare) on 3 scenes with the LoRA track's old dumps; GPU smoke of `lora_mode="split"` on 168 prompt-frames (3 scenes x 4 frames x 14 prompts, RTX 5000 Ada, 1.1 min): output identical to `combine_split` of two separate runs in 168 / 168, 23 of them changed by the splitter, max score difference 0.0 (`$PROJ/seg_upgrade/logs/split_smoke.json`).
Plan when the cluster is reachable (fix round 2, supersedes the earlier plan; see the Provenance section): ONE clean pass at a single tree. (1) Deploy the then-current HEAD to a fresh code dir; confirm by `git diff 06ff8224 HEAD -- pipeline/eval/sam3_lora/dump.py pipeline/eval/samlift_dump.py pipeline/foodscan/sam_replay.py` (and `segment.Sam3ImageBackend`'s non-split path) that the dump-stage code is unaffected, then REUSE the three existing SAM dumps. (2) Recombine the 12 grid points from those dumps and replay ALL arms (C0, C1, C2, C3, g01..g12, then C4 and C4m at the picked parameters) from that one tree, CPU only. (3) The outputs of the jobs queued at `06ff8224` are not used for reported numbers; they are a cross-check (do C0..C3 strict medians agree between the two passes?). (4) Re-run the GPU split smoke with production settings. (5) Grid pick, freeze rule, ceiling diagnostic, tables. Expected cost: CPU-hours only (about 16 variants x 4 CPU-h of replay as before, a few CPU-hours of combine) plus about 0.05 GPU-h for the smoke; no new dump.

## Metric definitions (exact; Task 3's PREREG copies from here)

All per scored GT item unless noted; bootstrap = scene-clustered, paired, seed 0, 10,000 resamples, percentile 2.5 / 97.5.
- **Strict APE of a GT item** (`eval/honest_metric.scene_rows`, unchanged): a kept item that owns >= 1 scored GT item is assigned to at most one of them, its best match by point overlap (IoU of the lift-point sets); its FULL volume is scored against that one GT item's volume, APE = 100 |est/gt - 1|. Every other scored GT item (the other members of a merged blob, dropped, no lifted points) has no prediction: APE 100.
- **Mean capped paired difference** (`paired_mean_capped_*`, `mean_capped_diff`): for each GT item, min(strict APE, 100) of the arm minus the same for the reference; the point is the mean over all GT items, the CI the paired scene bootstrap of that mean. So a merged blob's chosen member is scored by the strict convention above, the other members and missed items are 100, and the cap applies per item. (The wording "a missed or merged item is 100" in the task brief was looser than this.) Orientation: arm minus reference, negative = arm better.
- **Difference of strict medians** (`paired_median_diff`): median strict APE of the arm minus that of the reference over the same items, the LoRA track's decision statistic (`eval.synthstack_report.boot`); arm minus reference.
- **Own-item rate**: `matched / n_gt` over scored GT items, where `matched` is `gt_rows` status "matched" (the owner kept item exists and owns exactly this one scored GT item). The literal "1 - merged share - missed share" would double count: the scorer's `missed_pct` includes the GT items inside a blob that are not the chosen member (why "blob"), and the same items are in `merged_share_pct`; subtracting both removes them twice. Difference: arm minus reference, paired scene bootstrap of the per-item indicator.
- **Extra items per scene**: mean over scenes of the number of kept items (result `items`, after run_meal's merge and partition) that own no scored GT item (`item_rows` orphan); `extra_items_no_owner_per_scene` counts only kept items that no GT item, scored or not, owns. Both are means over scenes, not sums; the paired difference is the bootstrap of the per-scene mean difference.
- **Dish-total median APE**: median over scenes of 100 |sum of kept item volumes / scored total - 1|.

## Notes added in fix round 1

- **Scope of "C0 is the main path"**: C0 is tied (test) to `foodscan.main.SETTINGS` for the segmentation settings (generic prompt, merge, linker, seg_mode, partition, simplify_names) and to what `main.run` passes to `run_meal.run`. The replay uses oracle names, `poses="arkit"` and the harness geometry settings (`run_meal` defaults, volume auto) for EVERY arm, so it is the main path's segmentation, not the full end-to-end pipeline (no VLM naming, no pose refinement from real ARKit noise).
- **Score floor, live vs offline**: the offline combiner (`combine_dump`) always passed `min_score = 0.2` (`segment.NAME_THRESH`). The live `lora_mode="split"` backend previously used no floor, so instances scored in [`min_thresh`, 0.2) could create or block a split before `segment_scan` dropped them. Fixed: `SPLIT_DEFAULT["min_score"] = NAME_THRESH` is now the single source (live backend and `combine_dump` default), with a unit test on the live path. Dev numbers are unaffected: the offline path passed the floor explicitly. The GPU smoke predates the fix (and ran with `min_thresh` 0.2 and no `min_score`); it must be re-run after the fix with production settings (now in `split_smoke.py`).
- **Combiner tie-breaking and documented behaviours**: an adapter instance's home stock mask is the one it overlaps most; ties are now broken by higher stock score, smaller area, top-left pixel (previously first in input order), and the output order is canonical (score, area, top-left). In real data ties of equal pixel counts between two stock masks are expected to be vanishingly rare; the number of such events is counted (`split_counts.home_ties`, recorded by the fixed `combine_dump`) and will be reported after the dev runs. Known behaviours: (1) when a stock mask is split, the part not covered by the qualifying pieces is dropped; (2) near-duplicate adapter instances among split pieces or added instances are NOT removed. A dedup at `iou_same` was left out: it is a small code change but would alter the offline hybrid arms in a way that cannot be checked without the dumps, and the adapter's own NMS already limits duplicates; documented as known.
- **Optimism of C4 / C4m on dev**: the combiner parameters are picked from 12 combinations on the same dev scenes the arms are reported on, so C4 and C4m dev numbers are optimistic (selection effect on top of the shared-assets flattering of the adapter). v6 is the only unbiased read.

## Provenance fields (fix round 2)

- `git_commit` in a row = the commit of the **SAM dump** (copied from the dump index by `samlift_run.dump_meta`); it is NOT the commit of the combiner or the replay. Name kept for compatibility with the LoRA track.
- `replay_commit` = tree that ran `samlift_run` (`SAM3_LORA_COMMIT`, else a COMMIT file at the tree root, else `git rev-parse HEAD`). The scorer requires it in benchmark mode and requires it to be equal across all arms of a comparison, in addition to `pipeline_version` (hash of the foodscan source in the replaying tree, which changes whenever `segment.py` changes) and the dump's `git_commit`.
- `combine_commit` = tree that built a combined (`arm == "split"`) dump (`combine_dump`; it raises if it cannot be determined). The scorer requires it for split arms; it is not required to match across arms.
- All of these go into the score / compare JSON `meta`. Legacy rows without `replay_commit` score only in the non-benchmark legacy scripts, never through `eval.sam3_lora.score`.
- Consequence: arms replayed from different trees cannot be paired. Hence the single clean pass above; the dump files themselves (inputs, made at `06ff8224`) are tree-independent as long as the dump-stage code is unchanged.

## Results: clean dev pass at d98b8a25 (2026-11-30)

Exploratory dev, nothing confirmed; adapter arms flattered (shared assets); the g-grid numbers carry selection optimism. v6 and v5 untouched. CAND not frozen (skipped on purpose; the candidate pool may still grow). C4 / C4m were not run (they wait for a grid pick). Raw outputs: `results/seg_upgrade/head_d98b8a25/` (`out/` score JSON, `logs/`, `table.md`).

Run: HEAD `d98b8a25` deployed to `$PROJ/seg_upgrade/code_d98b8a25` (git archive + COMMIT), outputs `<scratch>/seg_upgrade/d98b8a25/` with `dump/{food_stock,single_stock,single_lora}` symlinked to the three 06ff8224 dumps (no new GPU dump). Dump-stage check: `git diff 06ff8224 HEAD -- pipeline/eval/sam3_lora/dump.py pipeline/eval/samlift_dump.py pipeline/foodscan/sam_replay.py` is empty; the only `segment.py` hunks are `SPLIT_DEFAULT`, `_canon`, `combine_split` (tie-breaking, stats), so `Sam3ImageBackend`'s non-split path is unchanged. Jobs (CPU, partition day): replay C0 35146018, C1 35146020, C2 35146022, C3 35146024; overlaps 35146019/21/23/25; combine g01..g12 35146026, 29, 32, 35, 38, 41, 44, 47, 50, 53, 56, 59; replays 35146027, 30, 33, 36, 39, 42, 45, 48, 51, 54, 57, 60; overlaps +1 each; compares 35146062..35146076; GPU split smoke 35146149; ceiling 35149142. All COMPLETED, no failures. Scorer: all assertions on; `replay_commit` = `d98b8a25...` in every row, `git_commit` (dump) = `06ff8224...`, `combine_commit` = `d98b8a25...` for the g arms.

### Per arm

| arm | strict median APE [CI] | own-item % | merged % | missed % | extra/scene | extra no-owner/scene | dish-total median APE [CI] |
|---|---|---|---|---|---|---|---|
| C0 | 45.04 [38.33,55.47] | 59.2 | 39.1 | 24.3 | 0.16 | 0.13 | 15.24 [12.67,17.60] |
| C1 | 31.34 [27.29,36.06] | 88.2 | 10.1 | 6.9 | 1.11 | 1.09 | 16.39 [14.20,18.72] |
| C2 | 42.32 [34.58,50.50] | 62.9 | 35.9 | 22.5 | 0.21 | 0.19 | 15.02 [12.56,17.86] |
| C3 | 27.87 [23.66,31.98] | 95.3 | 2.9 | 3.3 | 0.26 | 0.24 | 16.28 [14.15,19.03] |
| g01 (mf,px,iou=0.15,500,0.5) | 30.46 [26.05,33.31] | 94.4 | 4.0 | 3.6 | 1.09 | 1.06 | 15.66 [13.40,17.96] |
| g02 (mf,px,iou=0.15,500,0.8) | 29.67 [25.37,33.57] | 94.7 | 3.6 | 3.4 | 1.05 | 1.02 | 15.78 [13.87,18.50] |
| g03 (mf,px,iou=0.15,2000,0.5) | 30.27 [25.87,32.83] | 94.4 | 4.0 | 3.6 | 1.07 | 1.05 | 15.66 [13.40,17.96] |
| g04 (mf,px,iou=0.15,2000,0.8) | 29.30 [25.48,33.67] | 94.7 | 3.6 | 3.4 | 1.04 | 1.02 | 15.90 [13.87,18.50] |
| g05 (mf,px,iou=0.25,500,0.5) | 30.30 [26.24,33.57] | 94.2 | 4.2 | 3.8 | 1.08 | 1.06 | 15.66 [13.37,17.85] |
| g06 (mf,px,iou=0.25,500,0.8) | 29.57 [25.65,34.44] | 94.4 | 4.2 | 3.6 | 1.03 | 1.01 | 15.66 [13.53,18.28] |
| g07 (mf,px,iou=0.25,2000,0.5) | 30.15 [26.05,33.51] | 94.2 | 4.2 | 3.8 | 1.07 | 1.05 | 15.66 [13.37,17.85] |
| g08 (mf,px,iou=0.25,2000,0.8) | 29.21 [25.67,34.14] | 94.4 | 4.2 | 3.6 | 1.03 | 1.01 | 15.80 [13.53,18.27] |
| g09 (mf,px,iou=0.4,500,0.5) | 30.17 [26.15,33.48] | 94.4 | 4.0 | 3.6 | 1.08 | 1.06 | 15.66 [13.85,18.01] |
| g10 (mf,px,iou=0.4,500,0.8) | 29.78 [25.71,33.07] | 94.6 | 4.0 | 3.4 | 1.06 | 1.04 | 15.78 [13.90,18.41] |
| g11 (mf,px,iou=0.4,2000,0.5) | 29.70 [25.80,33.07] | 94.4 | 4.0 | 3.6 | 1.07 | 1.05 | 15.66 [13.85,18.01] |
| g12 (mf,px,iou=0.4,2000,0.8) | 29.78 [25.80,32.49] | 94.6 | 4.0 | 3.4 | 1.06 | 1.03 | 15.78 [13.90,18.41] |

### Paired (arm minus ref; negative = arm better; own-item diff in fraction)

| comparison | strict-median diff [CI] | mean capped diff [CI] | own-item diff [CI] | extra/scene diff [CI] | dish-total median diff (point) |
|---|---|---|---|---|---|
| C1 vs C0 | -13.70 [-22.57,-7.95] | -13.18 [-16.13,-10.24] | 0.290 [0.234,0.343] | 0.95 [0.69,1.25] | 1.15 |
| C2 vs C1 | 10.99 [4.66,18.38] | 11.41 [8.33,14.50] | -0.254 [-0.310,-0.198] | -0.90 [-1.18,-0.64] | -1.37 |
| C3 vs C1 | -3.47 [-7.07,-0.55] | -2.33 [-4.11,-0.56] | 0.071 [0.037,0.105] | -0.84 [-1.14,-0.58] | -0.12 |
| g01 vs C1 | -0.88 [-4.06,0.29] | -2.30 [-3.63,-1.04] | 0.062 [0.035,0.090] | -0.02 [-0.10,0.06] | -0.73 |
| g02 vs C1 | -1.67 [-4.85,0.08] | -2.32 [-3.74,-0.93] | 0.065 [0.038,0.094] | -0.06 [-0.19,0.04] | -0.62 |
| g03 vs C1 | -1.07 [-4.32,0.12] | -2.46 [-3.82,-1.16] | 0.062 [0.035,0.090] | -0.03 [-0.11,0.05] | -0.73 |
| g04 vs C1 | -2.04 [-4.76,0.00] | -2.35 [-3.77,-0.95] | 0.065 [0.038,0.094] | -0.07 [-0.20,0.03] | -0.49 |
| g05 vs C1 | -1.03 [-4.00,0.03] | -1.91 [-3.33,-0.55] | 0.060 [0.033,0.089] | -0.03 [-0.11,0.05] | -0.73 |
| g06 vs C1 | -1.77 [-4.41,0.04] | -1.86 [-3.30,-0.44] | 0.062 [0.034,0.090] | -0.07 [-0.20,0.03] | -0.74 |
| g07 vs C1 | -1.18 [-4.40,-0.02] | -2.07 [-3.55,-0.68] | 0.060 [0.033,0.089] | -0.04 [-0.12,0.03] | -0.73 |
| g08 vs C1 | -2.13 [-4.41,0.04] | -1.88 [-3.32,-0.45] | 0.062 [0.034,0.090] | -0.08 [-0.21,0.03] | -0.60 |
| g09 vs C1 | -1.16 [-4.26,-0.01] | -2.00 [-3.28,-0.79] | 0.062 [0.035,0.090] | -0.03 [-0.10,0.05] | -0.73 |
| g10 vs C1 | -1.56 [-4.33,-0.09] | -2.15 [-3.46,-0.92] | 0.063 [0.037,0.092] | -0.05 [-0.12,0.03] | -0.61 |
| g11 vs C1 | -1.63 [-4.44,-0.11] | -2.13 [-3.45,-0.91] | 0.062 [0.035,0.090] | -0.04 [-0.11,0.03] | -0.73 |
| g12 vs C1 | -1.56 [-4.33,-0.08] | -2.17 [-3.48,-0.93] | 0.063 [0.037,0.092] | -0.05 [-0.13,0.02] | -0.61 |

Mean capped diff, own-item diff: arm minus ref (negative capped diff = arm better).

### Reading the dev table
- C1 (prompt alone) vs C0 (main path): strict median -13.70 [-22.57,-7.95], own-item +29 points, but extra items per scene rise 0.16 -> 1.11 (merge none leaves duplicates) and dish-total median APE is +1.15 points worse (16.39 vs 15.24; Test A(d) tolerance is +1.0, so by the point estimate A(d) would FAIL on dev).
- C2 (prompt + merge by name) is worse than C1 on every item metric; the C1 gain needs merge none.
- C3 (adapter everywhere) vs C1: -3.47 [-7.07,-0.55] strict median, own-item +7.1 points, extra/scene 0.26.
- g01..g12 vs C1: strict-median diffs -0.9 to -2.1, CIs reach or touch 0 (upper bounds 0.29, 0.08, 0.12, 0.00, 0.03, 0.04, -0.02, 0.04, -0.01, -0.09, -0.11, -0.08); mean capped diff about -1.9 to -2.5 with CIs below 0; own-item about 94.2-94.7 %; extra/scene 1.03-1.09 (about C1's, no reduction).
- Freeze-rule guards, descriptive only (no freeze done): extra/scene must be <= C0 + 0.25 = 0.405. All g arms (about 1.05) and C1 (1.11) fail it; C2 (0.21) and C3 (0.26) pass. Mean capped diff vs C1 <= +1.0 passes for all. So the rule as written would leave C2/C3 and drop C1 and the whole grid: the extra-items guard conflicts with C1 being the best no-adapter config. Flagged for the controller; not resolved here. Grid pick by own-item (ties within 0.5 points, then lower mean capped diff vs C1, ignoring the failed guard) would be g03 (own-item 94.4, capped diff -2.46); used only to choose the ceiling diagnostic arm.

### Ceiling diagnostic (descriptive; GT-mask replay root `samlift/gtnew/gt`, older code)
Freed = scored GT items not matched alone under C1 and matched alone under the arm.

| arm | n freed | freed: C1 strict median | freed: arm median | freed: GT-mask median | share <=20 arm / GT masks | clean-both arm / GT-mask median | all items C1 / arm / GT-mask |
|---|---|---|---|---|---|---|---|
| C3 | 47 | 100.0 | 39.35 | 63.03 | 0.36 / 0.23 | 24.73 / 23.71 | 31.34 / 27.87 / 26.15 |
| g03 | 35 | 100.0 | 37.92 | 55.34 | 0.31 / 0.29 | 26.63 / 24.08 | 31.34 / 30.27 / 26.15 |

Freed items are no better under perfect GT masks than under the arm's masks (GT-mask median 55-63 vs 38-39): their error is set by geometry (stack, hidden volume), not by the mask. Mask quality is not the binding limit for them.

### home_ties (combiner, adapter instance with equal-overlap stock masks)
Identical across g01..g12: 166 ties over 174 scenes (about 106k adapter instances per grid point, so ~0.15 %). Not zero, so the deterministic tie-break (higher stock score, smaller area, top-left) is exercised in real data. Other counts (stock_kept / stock_split / lora_out) range from 94881 / 130 / 8724 (g11) to 92671 / 2340 / 14597 (g02).

### GPU split smoke, production settings (job 35146149, RTX 6000)
`Sam3ImageBackend(lora_mode="split")` with `min_thresh` 0.2, params min_frac 0.25, min_px 500, iou_same 0.7, min_score 0.2 (`SPLIT_DEFAULT`): 168 / 168 prompt-frames identical to `combine_split` of two separate runs, 23 changed by the splitter, max score difference 0.0. Log: `head_d98b8a25/logs/split_smoke_d98b8a25.json`.

### Cross-check against the 06ff8224-tree pass (`cluster_pull_2026-11-29/crosscheck_scores`)
C0..C3 strict medians agree exactly: 45.04, 31.34, 42.32, 27.87. All 15 comparisons: strict medians, paired median diffs, own-item rates and diffs, merged/missed shares, extra/scene identical to float equality; only differences are the new `diff` key in `dish_total_median`, 1e-14 rounding in one dish-total value, and mean-capped-diff CI endpoints for g01..g04 that differ by about 5e-5 (point estimates identical). So the replay and scorer changes between the two trees did not move any number.

## CAND frozen (2026-11-30, option A: freeze rule applied as written)

`eval.seg_upgrade.freeze_cand` run mechanically on the clean d98b8a25 dev outputs (`head_d98b8a25/out/`, raw output `head_d98b8a25/freeze_cand.json`), no guard amendment, no vt05. Result: **CAND = C3** (adapter R4 everywhere, "single food item", merge none; no combiner, so no `min_frac` / `min_px` / `iou_same` apply).

Guards (extra/scene <= C0 + 0.25 = 0.405; mean capped diff vs C1 <= +1.0): C1 fails extras (1.109), C2 passes (0.213, but own-item 62.9%, capped diff +11.41), C3 passes (0.264, capped diff -2.33). Survivors by the code: C2 and C3 pass the extras guard, C2 fails the capped-diff guard, leaving only C3 (own-item 95.29%, strict median 27.87). C4 and C4m were not run on dev (no grid pick under the failed guard; the hybrid grid arms all fail the extras guard at about 1.05); the freeze call used the pool present (C1, C2, C3). `freeze_cand.py`'s CLI also demands `cmp_<arm>_vs_C0.json`, which was never produced, so `load(..., need_c0=False)` was called directly (that file is only existence-checked, never read). This is a mechanical call of the unmodified code, not a rule change.

Expected v6 consequence, stated before any v6 number: Test A's conditions A(c) (extra diff C1-C0 <= +0.25; dev +0.95 [0.69, 1.25]) and A(d) (dish-total diff <= +1.0; dev +1.15) both fail on dev point estimates, so Test A is expected to fail and the verdict is then "main path stays on C0" with Test B descriptive. CAND = C3 is the arm that failed v5.
