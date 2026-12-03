# Per-item volume with perfect labels (oracle item names and per-name counts)

Status 2026-12-02. Synthetic MetaFood3D plated scans only; everything here is DEV; the TEST scenes were not run (see "Splits"). Written by the volseg session; code `pipeline/eval/volseg_*.py`, cluster work dir `$P/volseg/` (P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36), run JSONs under `$S/volseg/out/` (S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36), the same text as `$P/volseg/RESULTS.md`.

## 0. Answers in short

1. **Where does the error come from when labels are perfect?** Not from segmentation and not from how volume is split between touching neighbours; from the sensor terms (camera poses together with depth noise) and from the total volume of each item. On the 25 scenes with a C1 SAM dump, the adopted pipeline (oracle names, "single food item" prompt, merge none, no learned correction) has per-item strict median APE **15.0 % [11.0, 23.3]** (79 items), per-name total **13.8 % [10.0, 21.7]** (67 scene-name cells) and per-scan total **10.0 % [5.0, 19.9]** (25 scans), signed item bias +4.1 %. Replacing the SAM masks by GT instance masks changes nothing (+0.7 [-4.5, 2.8]); the SAM arm loses 1 of 79 GT items under the strict rule. Giving noise-free depth AND GT poses together removes 7.6 [-15.8, -2.9] points (to 7.4 %); either one alone does not (poses -4.1 [-11.5, 1.3], depth +4.8 [-7.8, 11.1]). Oracle algebra: with the contact-component total set to GT the median is 3.1 %, with the component total kept and only the split between touching items set to GT it is 11.9 %: the total, not the split, is the large term. With **perfect sensing the per-item median is 7.1-7.4 % (< 10 %)**; with realistic sensing it is 15-17 % raw (13.4 % with the learned correction on 40 GT-mask scenes, 18.0 % on the 25 SAM scenes; neither change is significant).
2. **Does better segmentation translate to better volume?** Not here. The frozen geometric refinement fed into the unmodified volume code (through `run_meal`'s own `seg3d_ckpt` hook, labels identical on the same fused cloud) gives per-item +0.3 [-3.9, 2.9], per-name +1.4 [-3.2, 4.6], per-scan +1.0 [-2.4, 4.7] versus the baseline (paired, 25 scenes). What it does repair is the item NAME the pipeline attaches to each instance (per-name error by the pipeline's own item names 96.5 % -> 18.8 %); volume is already right because the volume code is blind to names.
3. **Cheap arms (names + counts only), DEV only: none helps.** Merge same-name instances before the carve: per-item -1.4 [-5.1, 0.0], per-name -0.1 [-2.4, 2.7], per-scan +0.8 [0.0, 3.1]. Carve touching groups as one body and split by the members' own volumes (3 mm and 6 mm contact): per-item +1.6 [-1.9, 3.3], per-name +2.2 [-1.5, 5.0]. Count-aware split/merge and K-constrained partition (the geometric count stage): see section 5, no volume change. The biggest lever in the ladder (sensing) has two non-oracle arms, both null or negative (turning pose refinement off costs +6.1 [0.6, 11.7]).
4. **The learned correction (stack_sam_v2) was trained on older, non-MetaFood3D synthetic renders** (820 pool scenes of the earlier generator). On these MetaFood3D plates it is neutral on average (-3.3 [-9.2, 1.5] with GT masks on 40 scenes, +3.0 [-3.6, 5.5] with SAM masks on 25 scenes), removes the +12 % overestimate bias, and when the sensor terms are fixed (NP) it HURTS (+7.5 [1.4, 12.8] vs raw NP) because it over-corrects a bias that no longer exists. Do not read the corrected numbers as in-distribution.
5. Nothing in the 10 % target is reached without fixing poses and depth noise together. The per-scan total (what a calorie total sums) is already 10.0 % raw on this DEV set, with wide CI.

## 1. Data, splits, conventions

* **Scenes (all DEV).** Pilot s901000-s901011 (12 sparse MetaFood3D plates/bowls, 30 scored items) and crowded DEV scenes of the segbench generator (scene number N % 4 in (0,1)). SAM arms (25 scenes, 79 scored items): the pilot 12 plus the geometric method's 13 DEV scenes that have a "single food item" SAM 3 dump (s902000,01,04,05,08,09,12,13,16,17,20,21,24). GT-mask arms (40 scenes, 122 items): those plus the scene3d agent's other 15 DEV scenes (s902028 ... s902057, N % 4 in (0,1)). **Dropped:** s902025 and s902037 (QA failed in round 0-3 and were regenerated after their dumps, scan mtime later than the dump). All kept scenes are in `$S/segbench/qa/passed.txt` as of 2026-12-02 ~21:00 (57 of 60 passing; `$P/segbench/DONE` did not exist, so the official `scenes.txt`/dump were not used).
* **TEST not run.** TEST scenes (N % 4 in (2,3)) have scans but no SAM 3 dump, and the brief forbids GPU jobs, so no TEST scene was processed by any arm. All selections below (G0 frozen by the geometric agent; joint-carve 3 mm vs 6 mm; merge name) are therefore DEV-only and are reported as DEV. The pilot is DEV by definition.
* **Pipeline = the adopted plated replay.** `eval.samlift_run` semantics (arm C1): SAM 3 "single food item" dump replayed through `foodscan.run_meal` with oracle names (unique names of `gt/masks/instances.json`), `seg_mode=image, linker=covote, merge=none, partition=columns`, poses `arkit`, `volume=auto`, other defaults; the learned correction is `run_meal(learned_correction=stack_sam_v2.pkl)` (frozen, sha256 verified by the fingerprint alias; `foodscan/` untouched). Driver `pipeline/eval/volseg_run.py` (a re-implementation of the old `plated_ladder_run` setup plus label hooks), one run gives both the raw volume (`volume_pipeline_ml`) and the corrected one (`volume_ml`).
* **Metrics.** Per-item = `eval.honest_metric` strict (one row per scored GT item, missed or merged away = 100 %, `pick="largest"` proxy for a blob). Per-NAME total = per (scene, GT name) cell: |sum of kept-item volumes carrying that name / sum of GT volumes of that name - 1|; kept items are credited to the name of the (largest) GT item they own (perfect item naming; isolates the volume stage), the variant crediting the pipeline's own item name is reported as "own names". Per-scan = all kept items against all scored GT. Signed bias = median of est/GT - 1. Medians with scene-clustered bootstrap (seed 0, 5000-10000 draws), paired changes = scene-clustered bootstrap of the median difference over the same units. N is the number of items / cells / scans.
* **Strata.** sparse = pilot, crowded = segbench scenes; plate / bowl = container kind; size tertiles from the pooled GT volumes (cuts printed in the reports); touching = member of a GT contact component (items whose GT surface points come within 4 mm, at least 2 scored items), isolated otherwise (`eval.volseg_gtinfo`).
* **Oracle algebra (never inside the pipeline).** compPart: keep the estimated total of each GT contact component, split by GT volume (a pair-level oracle: components hold 1.0-4 items, unlike the scene-wide groups of LADDER.md that average 1.09 per scene); compTot: set the component total to GT, keep the estimated proportions; scenePart / sceneTot: the same with the whole scene as one group (the LADDER.md algebra). In the isolated stratum compTot is exact by construction (component size 1), read it only for touching items.
* Reports (all tables below come from these): `/tmp/volseg/rep/R*/report.md` locally, copied to `$P/volseg/rep/`; regenerate with `bash scripts/bouchet/volseg_report.sh 5000`.

## 2. Q1: the ladder (SAM C1 masks, 25 scenes, 79 items; reference row = SAM C1 baseline raw)

Letters: N = noise-free depth (`gt/depth_clean`, carve forced), P = GT camera poses (pose refinement off), raw = learned correction off, corr = on.

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM baseline, raw | 79 | 15.0 [11.0, 23.3] | n/a | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] |
| SAM baseline, corrected | 79 | 18.0 [11.4, 21.8] | 3.0 [-3.6, 5.5] | 17.3 [11.9, 23.3] | 3.5 [-2.1, 7.1] | 14.2 [8.2, 17.2] | 4.3 [-4.1, 9.2] | -3.8 [-9.5, 3.5] |
| SAM +P | 79 | 11.0 [8.8, 16.5] | -4.1 [-11.5, 1.3] | 11.1 [9.7, 16.4] | -2.7 [-8.3, 2.7] | 10.2 [6.7, 14.7] | 0.2 [-8.5, 5.5] | 7.6 [2.1, 15.9] |
| SAM +N | 79 | 19.8 [9.3, 25.4] | 4.8 [-7.8, 11.1] | 17.4 [7.0, 25.1] | 3.6 [-7.1, 10.6] | 20.6 [4.3, 25.4] | 10.6 [-5.7, 17.0] | 6.4 [-0.1, 21.6] |
| SAM +N+P | 79 | 7.4 [5.3, 13.6] | -7.6 [-15.8, -2.9] | 5.7 [4.5, 9.9] | -8.1 [-14.1, -3.6] | 6.5 [3.5, 8.6] | -3.4 [-12.5, 1.6] | 0.1 [-2.8, 9.0] |
| SAM +N+P, corrected | 79 | 14.9 [12.0, 18.9] | -0.1 [-7.7, 4.3] | 14.5 [10.8, 16.4] | 0.7 [-6.8, 4.9] | 13.6 [7.9, 16.3] | 3.7 [-7.0, 9.9] | -9.2 [-14.4, -3.2] |
| SAM +P, corrected | 79 | 13.7 [10.7, 16.1] | -1.3 [-10.0, 2.7] | 13.7 [11.1, 15.5] | -0.1 [-7.5, 4.4] | 11.4 [7.6, 15.0] | 1.4 [-8.2, 7.2] | 0.7 [-5.2, 6.0] |
| SAM +N, corrected | 79 | 18.7 [14.5, 24.7] | 3.7 [-4.8, 9.6] | 18.6 [13.9, 27.8] | 4.9 [-2.7, 11.8] | 14.4 [10.5, 23.7] | 4.4 [-6.7, 13.7] | -2.7 [-11.5, 9.8] |
| GT masks | 79 | 15.7 [10.5, 24.0] | 0.7 [-4.5, 2.8] | 14.1 [9.6, 20.4] | 0.3 [-3.0, 4.3] | 12.5 [6.5, 29.1] | 2.5 [-1.4, 9.2] | 11.1 [2.2, 16.9] |
| GT masks +P | 79 | 10.7 [7.5, 16.7] | -4.3 [-12.2, 1.2] | 10.3 [8.8, 16.6] | -3.5 [-10.1, 2.2] | 9.6 [6.6, 14.6] | -0.3 [-9.4, 6.0] | 9.2 [2.5, 16.6] |
| GT masks +N | 79 | 16.5 [6.3, 25.5] | 1.4 [-10.3, 10.6] | 15.4 [9.0, 26.7] | 1.6 [-7.0, 11.9] | 20.5 [3.7, 25.8] | 10.5 [-3.2, 15.9] | 13.7 [1.2, 22.6] |
| GT masks +N+P (cumulative) | 79 | 7.1 [4.6, 11.2] | -7.9 [-16.6, -3.8] | 6.8 [4.5, 8.4] | -7.0 [-14.7, -3.0] | 4.5 [2.9, 9.5] | -5.4 [-14.5, 1.9] | 1.0 [-2.3, 9.8] |
| GT masks, corrected | 79 | 16.2 [10.9, 24.1] | 1.2 [-6.7, 7.8] | 16.2 [10.9, 25.5] | 2.4 [-4.1, 10.7] | 13.9 [8.1, 18.5] | 3.9 [-5.5, 10.1] | 1.4 [-3.4, 11.7] |
| GT masks +N+P, corrected | 79 | 15.6 [11.9, 19.1] | 0.5 [-7.6, 5.0] | 15.6 [11.9, 18.2] | 1.8 [-5.7, 6.9] | 14.8 [6.8, 17.5] | 4.8 [-8.1, 11.1] | -9.6 [-14.5, -1.9] |

Reading (change vs the SAM baseline row; single swaps are rows 3-4 and 9; the cumulative path is baseline -> GT masks -> +P -> +N+P):

* masks: +0.7 [-4.5, 2.8]. SAM 3 with oracle names loses 1 of 79 GT items (strict) on these plates; 8 of 86 kept items are orphan fragments, they carry volume but the per-item score ignores them (per-scan and per-name do not: 25 scans, bias +4.1 raw).
* P alone -4.1 [-11.5, 1.3]; N alone +4.8 [-7.8, 11.1] (noise-free depth with drifted poses does not help, the coupling LADDER.md found on the earlier data); **N+P -7.6 [-15.8, -2.9]**, per-name -8.1 [-14.1, -3.6]. The sensor terms are the dominant error.
* The 40-scene GT-mask ladder says the same with tighter CIs (section 3).

Oracle algebra on the same scenes:

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM baseline | 79 | 15.0 [11.0, 23.3] | n/a | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] |
| SAM +compPart (GT split, est. total per contact component) | 79 | 11.9 [6.6, 22.9] | -3.1 [-7.3, 2.5] | 11.9 [6.0, 21.9] | -1.8 [-7.0, 3.8] | 6.9 [5.0, 19.0] | -3.0 [-8.2, 0.7] | 0.4 [-6.4, 11.7] |
| SAM +compTot (GT total, est. split) | 79 | 3.1 [0.0, 6.6] | -12.0 [-22.0, -5.5] | 4.6 [0.0, 7.5] | -9.1 [-17.8, -4.5] | 0.0 [0.0, 0.0] | -10.0 [-19.9, -5.0] | 0.0 [0.0, 0.0] |
| SAM +scenePart (LADDER.md algebra) | 79 | 9.4 [5.1, 19.0] | -5.6 [-14.2, -1.5] | 9.4 [5.0, 16.2] | -4.4 [-9.7, -0.2] | 6.9 [5.0, 19.0] | -3.0 [-8.2, 0.7] | 0.4 [-6.6, 5.9] |
| SAM +sceneTot | 79 | 9.0 [6.6, 14.1] | -6.1 [-13.1, -2.9] | 8.0 [6.3, 12.9] | -5.8 [-10.8, -1.7] | 0.0 [0.0, 0.0] | -10.0 [-19.9, -5.0] | 2.2 [-1.1, 5.6] |
| GT masks +N+P | 79 | 7.1 [4.6, 11.2] | -7.9 [-16.6, -3.8] | 6.8 [4.5, 8.4] | -7.0 [-14.7, -3.0] | 4.5 [2.9, 9.5] | -5.4 [-14.5, 1.9] | 1.0 [-2.3, 9.8] |
| GT masks +N+P +compPart | 79 | 4.7 [3.2, 9.8] | -10.4 [-18.2, -4.8] | 4.5 [3.2, 8.8] | -9.2 [-15.7, -3.1] | 4.5 [2.9, 9.5] | -5.4 [-14.5, 1.9] | 1.1 [-2.3, 9.8] |
| GT masks +N+P +compTot | 79 | 1.1 [0.0, 3.7] | -13.9 [-22.9, -8.6] | 1.2 [0.0, 4.1] | -12.6 [-20.2, -7.1] | 0.0 [0.0, 0.0] | -10.0 [-19.9, -5.0] | 0.0 [0.0, 0.0] |

The allocation oracle (compPart) is worth -3.1 [-7.3, 2.5] at the baseline and does not move the N+P row (4.7 vs 7.1). Setting each contact component's TOTAL to GT removes -12.0 [-22.0, -5.5]. The ceiling of "perfect partition" quoted in LADDER.md (-6.6 [-10.4, -3.3] on the older synthetic data) does not reproduce on these scenes; the scene-wide version here is -5.6 [-14.2, -1.5] and it is the scene total, not the split, that is doing the work (sceneTot -6.1).

## 3. Q1 continued: GT masks on 40 scenes, strata, and the touching decomposition

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| GT masks, raw | 122 | 16.7 [12.6, 22.6] | n/a | 16.1 [12.6, 20.4] | n/a | 12.9 [7.1, 26.4] | n/a | 12.0 [4.8, 17.7] |
| GT masks, corrected | 122 | 13.4 [9.9, 17.6] | -3.3 [-9.2, 1.5] | 13.6 [9.4, 17.6] | -2.4 [-9.0, 2.2] | 9.8 [7.6, 16.7] | -3.1 [-14.3, 6.2] | 0.9 [-3.6, 5.8] |
| +P | 122 | 10.9 [9.2, 16.7] | -5.8 [-9.9, -0.2] | 10.9 [9.2, 16.7] | -5.2 [-9.3, 0.3] | 11.1 [7.5, 16.0] | -1.8 [-14.1, 3.6] | 9.6 [5.1, 16.2] |
| +N | 122 | 16.6 [9.2, 24.5] | -0.1 [-7.8, 7.5] | 17.6 [9.7, 25.5] | 1.5 [-6.1, 9.1] | 21.0 [8.7, 27.8] | 8.1 [-6.9, 15.9] | 14.9 [7.0, 22.0] |
| +N+P | 122 | 7.1 [5.3, 9.4] | -9.7 [-15.3, -5.8] | 6.8 [5.0, 8.7] | -9.3 [-14.3, -6.0] | 7.3 [4.0, 8.8] | -5.6 [-18.5, -0.5] | 3.0 [-1.0, 8.6] |
| +P, corrected | 122 | 12.8 [10.2, 16.3] | -4.0 [-9.6, 1.4] | 13.6 [11.1, 16.0] | -2.4 [-7.7, 1.6] | 12.2 [8.4, 15.2] | -0.7 [-13.0, 5.9] | -1.6 [-6.0, 2.6] |
| +N, corrected | 122 | 15.9 [12.5, 19.4] | -0.8 [-7.3, 4.5] | 16.6 [13.2, 19.6] | 0.5 [-5.8, 5.2] | 14.0 [10.1, 18.5] | 1.1 [-12.8, 10.1] | 0.3 [-5.9, 8.2] |
| +N+P, corrected | 122 | 14.7 [11.2, 18.3] | -2.1 [-8.2, 3.5] | 14.7 [11.3, 17.6] | -1.4 [-7.5, 3.9] | 13.7 [8.5, 16.6] | 0.8 [-13.6, 7.3] | -8.6 [-11.9, -3.1] |
| compPart | 122 | 13.5 [11.0, 24.1] | -3.2 [-5.8, 4.6] | 13.0 [10.5, 24.0] | -3.0 [-5.7, 4.6] | 12.9 [7.1, 26.4] | -0.0 [-0.0, 0.0] | 10.8 [2.9, 17.1] |
| compTot | 122 | 1.7 [0.0, 4.3] | -15.1 [-22.1, -10.0] | 1.8 [0.0, 5.2] | -14.2 [-19.4, -9.5] | 0.0 [0.0, 0.0] | -12.9 [-26.4, -7.1] | 0.0 [0.0, 0.0] |
| +N+P +compPart | 122 | 7.2 [4.1, 8.9] | -9.5 [-15.8, -5.6] | 5.7 [4.1, 8.8] | -10.4 [-15.2, -5.3] | 7.3 [4.0, 8.8] | -5.6 [-18.5, -0.5] | 3.4 [-1.4, 8.8] |
| +N+P +compTot | 122 | 0.9 [0.0, 3.2] | -15.9 [-22.4, -10.9] | 0.9 [0.0, 3.8] | -15.2 [-20.1, -10.3] | 0.0 [0.0, 0.0] | -12.9 [-26.4, -7.1] | 0.0 [0.0, 0.0] |
| scenePart | 122 | 12.9 [7.3, 26.2] | -3.8 [-6.8, 4.7] | 11.8 [7.1, 20.5] | -4.2 [-7.8, 2.4] | 12.9 [7.1, 26.4] | -0.0 [-0.0, 0.0] | 7.6 [4.2, 18.8] |

Per-item median APE by stratum (40 scenes, 122 items, GT masks; reference row 1; full table with all arms in `rep/R2_ladder_gt/report.md`):

| arm | all | sparse (n=30) | crowded (n=92) | plate (n=66) | bowl (n=56) | touching (n=74) | isolated (n=48) | size <= 32 mL | 32-51 | > 51 |
|---|---|---|---|---|---|---|---|---|---|---|
| raw | 16.7 | 18.5 | 16.6 | 13.6 | 20.2 | 15.0 | 21.4 | 22.4 | 16.9 | 12.0 |
| raw + P | 10.9 | 13.5 | 10.5 | 10.3 | 15.3 | 10.8 | 13.1 | 16.7 | 10.0 | 10.0 |
| raw + N | 16.6 | 22.1 | 14.3 | 11.8 | 20.6 | 15.9 | 19.0 | 25.1 | 17.6 | 6.2 |
| raw + N + P | 7.1 | 8.8 | 6.9 | 5.6 | 9.5 | 6.9 | 7.9 | 10.3 | 6.6 | 5.8 |
| raw + compPart | 13.5 | 22.2 | 12.5 | 12.1 | 28.0 | 11.9 | 21.4 | 22.4 | 13.0 | 11.9 |
| raw + compTot | 1.7 | 0.0 | 2.5 | 0.0 | 2.4 | 5.6 | 0.0 | 1.9 | 2.6 | 0.9 |
| corrected | 13.4 | 16.0 | 12.4 | 12.1 | 15.1 | 12.4 | 14.7 | 23.2 | 7.8 | 10.1 |

(CIs are in the report files; most strata cells have n of 26-92 items and CIs of +-5-10 points. Cells copied from `rep/R2_ladder_gt/report.md`.)

**Touching versus isolated, and the decomposition the coordinator asked for.** Touching items are NOT worse here: 15.0 [10.0, 22.6] (n=74) against 21.4 [13.8, 24.7] (n=48) isolated, with GT masks (the earlier synthetic set's 42.5 vs 21.0 does not appear on these plates). Using the arms as a decomposition of the touching-item error with GT masks (medians, strictly an approximation):

* (a) visible-surface volume (what the sensor terms perturb): B -> N+P removes 8.1 points for touching items (15.0 -> 6.9) and 13.5 for isolated (21.4 -> 7.9).
* (b) hidden / underside / shell model: what remains for ISOLATED items at N+P, 7.9 [4.8, 12.6]; this is the floor of the volume model with perfect sensing.
* (c) the contact region between neighbours: touching minus isolated at N+P = 6.9 vs 7.9, i.e. no measurable extra error from contact once sensing is clean (CIs overlap fully), and at the baseline contact is not the larger error either. The allocation part (compPart oracle, touching only) takes 15.0 -> 11.9, the total part (compTot) 15.0 -> 5.6: of the residual touching error, total ~ 11.9, split ~ 5.6 (medians do not add).
* The strict-pair statistics agree: with SAM masks 93.8 % of different-name touching GT pairs (n=48) and 100 % of same-name pairs (n=6) end up as two separate kept items; SAM's 2D merge of touching items is not the bottleneck on these scenes (it was on the older ones: 44 % of frame-items merge in 2D, but the 3D lift separates them here).

Not decomposed directly (not measured): per-voxel visible / hidden / contact GT volumes. The numbers above are differences between pipeline arms and GT-algebra oracles, not a voxel accounting of GT meshes.

## 4. Per-name versus per-item, and what the pipeline calls an item (names)

Per-NAME cells with at least two instances (n=7 on the 25-scene set, n=10 on the 40-scene set) have the largest per-name errors (24.6 [7.2, 31.2] vs 13.6 [9.8, 19.3] single-instance, SAM baseline raw; 24.9 [5.9, 34.0] vs 15.0 [12.0, 19.2] with GT masks), and the same-name merge is where per-name should gain. It does not (section 5), n is small. The pipeline's own item names are unreliable even with oracle prompt names: crediting each kept item to the name `run_meal` gives it, SAM C1 per-name median is **96.5 % [32.5, 100.0]** (in 20 of 48 crowded-scene kept items the name differs from the GT item they own, 8 of 30 in sparse). This is the name-assignment of "single food item" masks to the oracle names, not the volume stage; the owner-named variant is the one used as the per-name headline. The geometric method's count stage renames to the oracle names and counts, and brings the pipeline-named per-name error to 18.8 [11.1, 30.7] (section 5).

## 5. Q2: frozen geometric refinement into the volume stage

**How per-point labels drive the volume code (no edit to `foodscan/`).** `run_meal` has a documented hook: with `seg3d_ckpt` set it calls `seg3d.eval.refine(lift.npz path, pts)` and takes the returned per-fused-point labels as the instance labelling, then runs the same carve per label (items are `split_by_label`). `eval.volseg_run --masks seg` installs a replacement for that function at runtime (fake `pipeline.seg3d.eval` module in `sys.modules`, no file touched), the replacement returns the `<scene>.seg.npz` labels. `geom_refine` works on the baseline replay's `lift.npz` (same scan, same code, same cloud): for all 25 scenes the segmentation's `xyz` equals the cloud `run_meal` fuses to < 0.1 mm (log field `map: exact` in every run JSON), so labels map one to one and nothing is projected or approximated. Caveat: item NAMES inside `run_meal` for this arm come from the lift's concept table by label id, so ids created by geom's split/renumbering can carry a wrong name; the raw volume does not depend on the name (`volume_ml` = carved volume), but the learned correction uses the name as a feature, so the corrected seg rows carry that caveat. Per-name (owner-named) is unaffected; the pipeline-named variant uses geom's own names (`label_names`).

Frozen config G0 (`$P/segbench/methods/geom/STATUS.md`): `{"stages":["count","complete","boundary"],"split":"watershed","count_mode":"total","complete":{"radius_mm":6,"above_mm":3}}`. Ablations G1-G4 (declared before scoring, DEV): G1 concave splitter, G2 complete only, G3 count only (total mode), G4 count+complete (no boundary).

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM baseline, raw | 79 | 15.0 [11.0, 23.3] | n/a | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] |
| SAM baseline, corrected | 79 | 18.0 [11.4, 21.8] | 3.0 [-3.6, 5.5] | 17.3 [11.9, 23.3] | 3.5 [-2.1, 7.1] | 14.2 [8.2, 17.2] | 4.3 [-4.1, 9.2] | -3.8 [-9.5, 3.5] |
| G0 frozen, raw | 79 | 15.3 [8.7, 23.2] | 0.3 [-3.9, 2.9] | 15.2 [8.7, 21.8] | 1.4 [-3.2, 4.6] | 10.9 [5.4, 20.7] | 1.0 [-2.4, 4.7] | 7.0 [-0.4, 15.2] |
| G0 frozen, corrected | 79 | 13.9 [9.1, 22.4] | -1.1 [-8.2, 3.6] | 13.4 [9.4, 21.3] | -0.3 [-5.2, 4.9] | 11.6 [10.2, 17.4] | 1.6 [-5.7, 9.5] | 0.0 [-4.2, 7.8] |
| G1 concave split | 79 | 15.3 [8.7, 23.2] | 0.3 [-3.9, 2.9] | 15.2 [8.7, 21.8] | 1.4 [-3.2, 4.6] | 10.9 [5.4, 20.7] | 1.0 [-2.4, 4.7] | 7.0 [-0.4, 15.2] |
| G2 complete only | 79 | 18.2 [12.7, 23.6] | 3.2 [-0.8, 4.6] | 14.8 [10.0, 23.6] | 1.0 [-0.8, 4.3] | 9.8 [5.5, 20.6] | -0.1 [-2.2, 4.0] | 5.9 [-1.2, 14.8] |
| G3 count only | 79 | 13.7 [9.3, 22.0] | -1.4 [-5.1, 0.0] | 13.5 [8.5, 21.7] | -0.3 [-3.2, 2.7] | 10.8 [5.0, 19.9] | 0.8 [0.0, 3.1] | 5.6 [-2.8, 12.2] |
| G4 no boundary | 79 | 15.1 [8.8, 23.6] | 0.1 [-3.7, 3.4] | 14.8 [8.8, 23.6] | 1.0 [-3.0, 5.3] | 10.7 [5.5, 20.6] | 0.7 [-2.2, 4.4] | 7.0 [-0.3, 14.8] |

With oracle sensing (the segmentation is recomputed on the N+P cloud, `samL` replay; paired against SAM N+P, not the baseline):

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM N+P raw | 79 | 7.4 [5.3, 13.6] | n/a | 5.7 [4.5, 9.9] | n/a | 6.5 [3.5, 8.6] | n/a | 0.1 [-2.8, 9.0] |
| G0 on N+P raw | 79 | 6.4 [4.1, 11.3] | -1.0 [-3.4, 1.3] | 6.1 [3.7, 8.6] | 0.4 [-2.6, 1.7] | 6.1 [2.3, 8.8] | -0.4 [-2.9, 1.1] | 2.2 [-2.3, 10.3] |
| SAM N+P corrected | 79 | 14.9 [12.0, 18.9] | 7.5 [1.4, 12.8] | 14.5 [10.8, 16.4] | 8.8 [3.0, 11.0] | 13.6 [7.9, 16.3] | 7.1 [1.4, 11.7] | -9.2 [-14.4, -3.2] |
| G0 on N+P corrected | 79 | 13.0 [9.3, 17.6] | 5.6 [0.3, 10.7] | 12.7 [7.5, 17.1] | 7.0 [0.7, 11.5] | 14.4 [6.8, 16.0] | 7.9 [-0.3, 11.9] | -5.2 [-10.2, 4.5] |
| GT masks N+P raw | 79 | 7.1 [4.6, 11.2] | -0.3 [-3.4, 1.3] | 6.8 [4.5, 8.4] | 1.1 [-2.2, 1.8] | 4.5 [2.9, 9.5] | -2.0 [-3.6, 1.3] | 1.0 [-2.3, 9.8] |

Per-name by the pipeline's own item names (end to end): baseline 96.5 [32.5, 100.0], G0 18.8 [11.1, 30.7] (paired -77.7 [-85.7, -14.7]); G3 count only 17.8 [11.2, 30.7]. Concave and watershed are identical (G1 = G0 to the last digit, as the geometric agent's DEV found: no scene needs a split, the baseline over-segments); complete-only is slightly worse for per-item (+3.2 [-0.8, 4.6], n.s.); count-only is the best volume row (-1.4 [-5.1, 0.0]). Verdict: **segmentation quality (the geometric agent's DEV result: mIoU +0.057 aligned, PQ +0.114) does not translate to per-item or per-name volume on these scenes**, because the baseline already assigns 78 of 79 GT items to their own kept item and the volume error is a sensing/total error. The one real gain is the name attached to an instance (matters for density, not for volume).

## 6. Q3: arms, all pre-declared, DEV only

On SAM C1 masks (25 scenes). `mname` = `run_meal(merge="name")` (same-name contiguous instances become one item before the carve); `joint3` / `joint6` = touching items (observed point sets within 3 / 6 mm) relabelled to one body per contact component before the carve; the group volume is split between members in proportion to their own volumes from the baseline run, no GT used (`volseg_run --masks joint`).

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM baseline, raw | 79 | 15.0 [11.0, 23.3] | n/a | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] |
| baseline, corrected | 79 | 18.0 [11.4, 21.8] | 3.0 [-3.6, 5.5] | 17.3 [11.9, 23.3] | 3.5 [-2.1, 7.1] | 14.2 [8.2, 17.2] | 4.3 [-4.1, 9.2] | -3.8 [-9.5, 3.5] |
| (a) merge by name, raw | 79 | 13.7 [9.3, 22.0] | -1.4 [-5.1, 0.0] | 13.7 [8.5, 21.7] | -0.1 [-2.4, 2.7] | 10.8 [5.0, 19.9] | 0.8 [0.0, 3.1] | 5.6 [-3.3, 12.2] |
| merge by name, corrected | 79 | 16.0 [9.3, 20.0] | 1.0 [-6.0, 3.9] | 16.8 [11.4, 23.2] | 3.1 [-2.2, 6.2] | 14.4 [8.2, 17.2] | 4.4 [-3.8, 10.2] | -2.4 [-8.9, 2.0] |
| (c) joint carve 3mm, raw | 79 | 16.6 [11.0, 23.5] | 1.6 [-1.9, 3.3] | 16.0 [10.8, 23.0] | 2.2 [-1.5, 5.0] | 9.8 [5.0, 20.7] | -0.2 [-3.4, 6.7] | 6.0 [-3.1, 13.6] |
| joint 3mm, corrected | 79 | 16.4 [12.5, 23.0] | 1.3 [-4.5, 4.7] | 16.3 [11.4, 23.1] | 2.5 [-2.2, 6.2] | 13.6 [4.8, 16.8] | 3.6 [-5.6, 7.7] | 0.0 [-7.2, 8.6] |
| joint carve 6mm, raw | 79 | 16.7 [11.8, 23.5] | 1.6 [-1.8, 3.3] | 16.3 [11.8, 23.0] | 2.5 [-1.4, 5.1] | 9.8 [5.0, 20.7] | -0.2 [-2.6, 6.7] | 6.0 [-3.1, 13.6] |
| joint 6mm, corrected | 79 | 17.9 [12.1, 25.9] | 2.8 [-2.7, 6.0] | 17.7 [12.1, 23.6] | 4.0 [-0.9, 7.5] | 9.8 [5.0, 23.1] | -0.2 [-5.0, 9.7] | 4.4 [-4.4, 12.1] |
| N+P baseline, raw | 79 | 7.4 [5.3, 13.6] | -7.6 [-15.8, -2.9] | 5.7 [4.5, 9.9] | -8.1 [-14.1, -3.6] | 6.5 [3.5, 8.6] | -3.4 [-12.5, 1.6] | 0.1 [-2.8, 9.0] |
| N+P + merge by name | 79 | 6.1 [4.7, 11.3] | -9.0 [-16.4, -4.0] | 5.7 [4.3, 9.2] | -8.1 [-14.4, -3.5] | 5.2 [3.3, 8.6] | -4.7 [-13.7, 1.6] | 0.4 [-2.8, 8.7] |
| N+P + joint 3mm | 79 | 7.9 [4.7, 14.0] | -7.2 [-14.8, -2.2] | 6.0 [4.7, 11.8] | -7.7 [-13.7, -2.5] | 4.7 [2.4, 11.0] | -5.2 [-14.3, 2.6] | 4.9 [-0.7, 11.8] |
| N+P + joint 6mm | 79 | 7.9 [4.7, 14.0] | -7.2 [-14.8, -2.2] | 6.0 [4.7, 11.8] | -7.7 [-13.7, -2.5] | 4.7 [2.4, 11.0] | -5.2 [-14.3, 2.8] | 4.9 [-0.7, 11.8] |

Joint carve with GT masks on the 40-scene set (isolates the carve from the labels):

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| GT masks, raw | 122 | 16.7 [12.6, 22.6] | n/a | 16.1 [12.6, 20.4] | n/a | 12.9 [7.1, 26.4] | n/a | 12.0 [4.8, 17.7] |
| GT masks, corrected | 122 | 13.4 [9.9, 17.6] | -3.3 [-9.2, 1.5] | 13.6 [9.4, 17.6] | -2.4 [-9.0, 2.2] | 9.8 [7.6, 16.7] | -3.1 [-14.3, 6.2] | 0.9 [-3.6, 5.8] |
| joint 3mm, raw | 122 | 17.4 [13.9, 24.7] | 0.7 [-1.3, 5.0] | 17.0 [13.3, 24.2] | 0.9 [-1.2, 4.9] | 16.5 [7.5, 26.8] | 3.5 [-1.6, 5.6] | 13.6 [6.2, 23.7] |
| joint 3mm, corrected | 122 | 17.2 [13.4, 24.2] | 0.5 [-2.7, 4.8] | 16.3 [13.6, 24.2] | 0.2 [-2.7, 5.4] | 16.1 [8.7, 26.2] | 3.2 [-5.7, 7.5] | 10.1 [2.5, 17.1] |
| joint 6mm, raw | 122 | 17.4 [13.9, 24.7] | 0.7 [-1.3, 5.0] | 17.0 [13.3, 24.2] | 0.9 [-1.2, 4.9] | 16.5 [7.5, 26.8] | 3.5 [-1.6, 5.6] | 13.6 [6.2, 23.7] |
| joint 6mm, corrected | 122 | 17.7 [14.0, 25.5] | 0.9 [-2.0, 6.3] | 17.0 [13.9, 25.1] | 0.9 [-2.0, 6.6] | 16.5 [10.2, 28.2] | 3.6 [-2.9, 8.6] | 10.1 [2.6, 17.7] |
| N+P GT masks | 122 | 7.1 [5.3, 9.4] | -9.7 [-15.3, -5.8] | 6.8 [5.0, 8.7] | -9.3 [-14.3, -6.0] | 7.3 [4.0, 8.8] | -5.6 [-18.5, -0.5] | 3.0 [-1.0, 8.6] |
| N+P + joint 3mm | 122 | 7.3 [5.2, 11.1] | -9.5 [-14.4, -4.5] | 6.8 [4.8, 10.3] | -9.2 [-14.1, -4.8] | 7.7 [4.8, 10.8] | -5.2 [-17.5, 0.1] | 5.3 [0.6, 11.0] |
| N+P + joint 6mm | 122 | 7.3 [5.2, 11.1] | -9.5 [-14.4, -4.5] | 6.8 [4.8, 10.3] | -9.2 [-14.1, -4.8] | 7.7 [4.8, 10.8] | -5.2 [-17.5, 0.1] | 5.3 [0.6, 11.0] |

(b) count-aware split/merge and (c) a count-respecting partition of the pipeline total are what the geometric count stage does (G3, section 5): no volume change. The 3D supervoxel agglomeration to exactly K labels (the coordinator's top-ranked untried idea) was **not built**: the ladder shows labels are not the constraint on these scenes, so it cannot move volume here by more than the oracle partition (-3.1, n.s.).

(d) The biggest lever by the ladder is sensing (poses + depth noise). Two non-oracle sensor arms with GT masks on 40 scenes and SAM masks on 25 (D1 pose refinement off, i.e. raw ARKit poses; D2 `noise_adapt` pose refinement, an existing opt-in that earlier work did not validate):

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| GT masks, default raw | 122 | 16.7 [12.6, 22.6] | n/a | 16.1 [12.6, 20.4] | n/a | 12.9 [7.1, 26.4] | n/a | 12.0 [4.8, 17.7] |
| default, corrected | 122 | 13.4 [9.9, 17.6] | -3.3 [-9.2, 1.5] | 13.6 [9.4, 17.6] | -2.4 [-9.0, 2.2] | 9.8 [7.6, 16.7] | -3.1 [-14.3, 6.2] | 0.9 [-3.6, 5.8] |
| D1 no pose refinement, raw | 122 | 22.8 [17.1, 28.5] | 6.1 [0.6, 11.7] | 20.6 [16.5, 26.6] | 4.5 [-0.2, 10.3] | 15.3 [12.5, 21.8] | 2.4 [-9.6, 9.0] | 5.0 [-6.6, 16.2] |
| D1, corrected | 122 | 20.8 [13.2, 25.0] | 4.1 [-4.1, 9.8] | 20.5 [12.8, 25.4] | 4.5 [-4.2, 10.4] | 15.2 [11.8, 23.2] | 2.3 [-9.0, 11.8] | -2.1 [-7.9, 7.7] |
| D2 noise_adapt, raw | 122 | 19.0 [14.9, 26.3] | 2.3 [-1.8, 8.2] | 17.3 [14.3, 25.9] | 1.3 [-2.2, 8.9] | 20.7 [13.6, 29.0] | 7.8 [-1.3, 13.5] | 15.4 [10.9, 23.0] |
| D2, corrected | 122 | 13.8 [9.8, 18.4] | -2.9 [-8.8, 2.3] | 14.0 [9.4, 18.9] | -2.1 [-7.8, 3.2] | 10.7 [7.3, 17.0] | -2.2 [-13.6, 4.9] | 6.7 [2.2, 12.9] |
| GT poses (oracle), raw | 122 | 10.9 [9.2, 16.7] | -5.8 [-9.9, -0.2] | 10.9 [9.2, 16.7] | -5.2 [-9.3, 0.3] | 11.1 [7.5, 16.0] | -1.8 [-14.1, 3.6] | 9.6 [5.1, 16.2] |

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| SAM, default raw | 79 | 15.0 [11.0, 23.3] | n/a | 13.8 [10.0, 21.7] | n/a | 10.0 [5.0, 19.9] | n/a | 4.1 [-5.9, 12.2] |
| default, corrected | 79 | 18.0 [11.4, 21.8] | 3.0 [-3.6, 5.5] | 17.3 [11.9, 23.3] | 3.5 [-2.1, 7.1] | 14.2 [8.2, 17.2] | 4.3 [-4.1, 9.2] | -3.8 [-9.5, 3.5] |
| D1 no pose refinement, raw | 79 | 19.7 [13.9, 28.9] | 4.7 [-1.3, 12.3] | 18.2 [13.0, 27.5] | 4.5 [-0.6, 11.9] | 13.4 [6.8, 17.5] | 3.4 [-5.6, 9.8] | -2.7 [-13.3, 7.6] |
| D1, corrected | 79 | 18.5 [12.5, 31.9] | 3.4 [-5.0, 13.1] | 18.7 [14.9, 27.0] | 4.9 [-0.5, 13.3] | 14.6 [7.8, 26.4] | 4.6 [-5.0, 13.0] | -4.4 [-12.4, 9.8] |
| D2 noise_adapt, raw | 79 | 17.8 [12.6, 28.8] | 2.8 [-1.5, 9.7] | 16.7 [12.6, 26.3] | 2.9 [-0.7, 9.5] | 13.5 [8.3, 28.0] | 3.6 [0.0, 13.2] | 10.1 [2.8, 16.6] |
| D2, corrected | 79 | 16.8 [10.6, 23.6] | 1.8 [-4.2, 6.4] | 18.8 [10.9, 23.6] | 5.1 [-1.8, 9.2] | 13.3 [7.7, 24.0] | 3.4 [-3.6, 12.4] | 1.4 [-5.9, 8.7] |
| GT poses (oracle), raw | 79 | 11.0 [8.8, 16.5] | -4.1 [-11.5, 1.3] | 11.1 [9.7, 16.4] | -2.7 [-8.3, 2.7] | 10.2 [6.7, 14.7] | 0.2 [-8.5, 5.5] | 7.6 [2.1, 15.9] |

The shipped pose refinement is worth about 6 points (D1 +6.1 [0.6, 11.7]); GT poses are worth another 5.8 [-9.9, -0.2]; `noise_adapt` is not an improvement (+2.3 [-1.8, 8.2] raw). The remaining gap to 10 % is the joint pose-drift x depth-noise term; no cheap arm moves it.

## 7. Sensitivity: the older "food" prompt (C0) on all 40 scenes

The scene3d agent's dump is the "food" prompt, giving SAM arms on 40 scenes (12 pilot + 28 crowded) with 122 items: merge none vs merge name (C0).

| arm | n items | per-item median APE | change vs ref | per-name total | change vs ref | per-scan total | change vs ref | item bias (signed median) |
|---|---|---|---|---|---|---|---|---|
| food prompt, merge none, raw | 122 | 15.6 [12.2, 20.6] | n/a | 14.7 [11.9, 20.3] | n/a | 10.4 [5.7, 18.4] | n/a | 6.0 [-0.5, 13.0] |
| merge none, corrected | 122 | 15.3 [11.0, 19.1] | -0.3 [-5.5, 3.2] | 16.9 [12.7, 19.8] | 2.2 [-2.5, 4.5] | 13.3 [9.3, 16.6] | 2.9 [-3.7, 8.2] | -0.6 [-5.3, 4.1] |
| C0 (merge name), raw | 122 | 15.2 [11.8, 22.0] | -0.4 [-2.3, 2.3] | 14.9 [11.8, 21.7] | 0.2 [-1.5, 3.7] | 11.0 [6.7, 22.0] | 0.6 [0.0, 5.2] | 6.6 [1.0, 12.6] |
| C0, corrected | 122 | 15.3 [12.2, 19.1] | -0.3 [-5.0, 2.9] | 16.0 [12.4, 19.2] | 1.3 [-3.5, 3.7] | 12.0 [7.5, 16.5] | 1.6 [-4.9, 8.0] | -0.4 [-4.4, 3.8] |
| C0 +N+P, raw | 122 | 6.6 [4.7, 9.8] | -8.9 [-13.8, -5.9] | 5.8 [4.5, 8.3] | -8.9 [-13.6, -6.1] | 7.1 [3.5, 8.4] | -3.3 [-11.1, 1.0] | 2.2 [-1.4, 7.8] |
| GT masks, raw | 122 | 16.7 [12.6, 22.6] | 1.2 [-1.8, 3.4] | 16.1 [12.6, 20.4] | 1.4 [-1.7, 4.0] | 12.9 [7.1, 26.4] | 2.5 [0.5, 9.9] | 12.0 [4.8, 17.7] |

Same conclusion on the larger set: merge-by-name is neutral (-0.4 [-2.3, 2.3] per item, +0.6 [0.0, 5.2] per scan), and the prompt choice does not matter for volume.

## 8. Commands (rerun)

```
# deploy (git archive of the volseg commit, then copy gitignored data from $P/kcalgoal/code_2efc7ed3/data and the checkpoint to $P/volseg/frozen/)
git archive <sha> pipeline scripts data | ssh bouchet 'mkdir -p $P/volseg/code_<sha8> && tar -x -C $P/volseg/code_<sha8>'      # + COMMIT file
# lists: $P/volseg/lists/{c1,all}.txt   (set<TAB>scan dir); dumps: $S/volseg/dump (single prompt, symlinks), $S/volseg/dump_food
export CODE=$P/volseg/code_<sha8> MOD=eval.volseg_run
ARGS="--list $P/volseg/lists/c1.txt --out $S/volseg/out --rungs B,N,P,NP --masks sam --dump $S/volseg/dump --ckpt $P/volseg/frozen/stack_sam_v2.pkl" sbatch --array=0-5 scripts/bouchet/volseg_run.sbatch   # (plus --masks gt on all.txt, --masks joint --joint-mm 3, --masks seg --seg-dir ...)
sbatch scripts/bouchet/volseg_geom.sbatch        # geom variants G0-G4 on the baseline lift -> $S/volseg/out/segs/<G>
MOD=eval.volseg_gtinfo ARGS="--list ... --out $P/volseg/gtinfo.json" SHARDED=0 sbatch scripts/bouchet/volseg_run.sbatch
bash scripts/bouchet/volseg_report.sh 5000       # rsync run JSONs, score locally (numpy only), writes /tmp/volseg/rep/R*/report.md|json
PYTHONPATH=pipeline python -m pytest pipeline/tests/test_volseg_score.py pipeline/tests/test_volseg_run.py
```
Run JSONs: `$S/volseg/out/<tag>/<rung>/segbench/<scene>.json` (tags gt, sam, samL, sam_mname, joint3_sam, joint6_sam, joint3_gt, joint6_gt, seg_G0..G4, seg_G0np, food_C0, food_none, gt_noref, gt_nadapt, sam_noref, sam_nadapt). Status log `$P/volseg/STATUS.md`. Job logs `$P/volseg/logs/`.

## 9. Unverified / limits

* DEV only, small N: 79 items in 25 scenes (SAM arms), 122 in 40 (GT arms); many CIs span 10 points. TEST (N % 4 in (2,3)) was not run (no dump, no GPU).
* Only 12 sparse + 13 crowded scenes have the adopted C1 prompt dump; the 15 extra crowded scenes use GT masks only, or the "food"-prompt dump (section 7).
* The scenes were generated by the segbench pipeline and QA-filtered but the benchmark was still finishing (`DONE` absent); the official 60-scene set may differ.
* Oracle algebra (compPart/compTot/scenePart/sceneTot) is arithmetic on the pipeline's estimates with GT contact components, not an in-pipeline GT partition; the in-pipeline per-voxel GT partition was not built.
* The visible/hidden/contact decomposition is an arm-difference approximation, not a voxel accounting.
* `stack_sam_v2` was trained on older non-MetaFood3D renders and uses wall-clock-free features, name-aware; the seg-arm corrected rows use mismatched item names (section 5 caveat).
* The seg hook is exact only because the geometric refinement ran on the same cloud; for the N+P arm the refinement was recomputed on the N+P cloud (`samL`, identical replay, verified identical to `sam` NP volumes to 0.0 mL).
* K-constrained 3D supervoxel clustering was not built. SAM 3D, LoRA, CRF, amodal U-Net etc. (RESEARCH_HISTORY rejected list) were not retried; joint carve differs from the rejected items in that it changes the carve unit (group body), not the mask.
* Per-scan 10.0 % raw is on 25 scans with a CI of [5.0, 19.9]; it is not a claim that the end-to-end calorie target is met (density, naming and lookup errors are outside this study).
