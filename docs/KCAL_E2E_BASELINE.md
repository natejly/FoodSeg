# End-to-end plated-scan baseline (volume first, then mass and kcal)

Measured 2026-12-02/03 on 69 synthetic plated scenes built only from scanned MetaFood3D meshes: 12 sparse pilot scenes (s901000-s901011) and the 57 crowded scenes that passed the round-0 QA gate (s902xxx, `$S/segbench/qa/passed.txt`). Dev/test split of the segbench benchmark not applied (no tuning was done; nothing here is tuned). No official segbench dump existed, so SAM 3 ran live.

## What was run
The shipped main path `foodscan.main.run` (commit `5ff762fd` deployed; foodscan fingerprint `ff8cacd5195d...` in all 138 SAM runs, frozen `stack_sam_v2.pkl` sha256 `f190d385eb2d...` accepted, learned correction applied in 68 of 69 scenes per arm, 1 scene had < 2 kept items), plated stack forced on (`plated_stack=True`: SAM 3 "single food item", merge none, learned correction), L1b matching, density table, kcal fallback via vLLM. Arms (`pipeline/eval/kcal_e2e_run.py`):
- `vlm` (headline): Qwen3-VL-8B names + live SAM 3, work dir without any ground truth. Auto gate would have turned the stack on for 55/69 scenes; it was forced on for all (documented intent for plated scans).
- `gtnames`: the VLM answer replaced by the scene's ground-truth names (same SAM 3 prompts and pricing).
- `gtmasks`: ground-truth instance masks + ground-truth names (no SAM 3, no VLM).
Offline swaps (scorer): ground-truth volume V, density D (true m/v), kcal per gram K, applied per matched item on top of an arm.

## Truth (step 1) and caveats
`gt.json` mass_g = real MF3D sheet Weight x s^3, kcal = sheet Energy x s^3, volume_ml = mesh volume x s^3, s = serving scale 0.95-1.05 (`pipeline/synth/spec_hard.py:1364-1380`); meshes are rigid, mesh unit chosen to match the sheet Volume. `truth.json` (`pipeline/eval/kcal_e2e_truth.py`, 223 items in 69 scenes): all 223 are `mass_source=asset`; implied s in [0.95, 1.05]; gt kcal/g equals sheet kcal/g; mesh volume / sheet volume = 1.0 exactly; true bulk density mass/volume median 0.83 g/mL (0.35-1.15). Scenes with a scored GT item lacking mass/kcal: 0 of 69 (rule in the scorer: such scenes are excluded from mass/kcal numbers, kept for volume).
Circularity: the sheet kcal/100 g equals the FNDDS row of the sheet's own food code (199 items with a row found: median 0 %, max 1.8 % apart), and our table is FNDDS, so the kcal-per-gram stage is optimistic; with a PERFECT name our L1b lookup is a median 5.1 % (p95 12.8 %) from the sheet over 194 items and 29/223 true names find no table row (kcal fallback). True volume is the mesh volume (no envelope/air), the same quantity the strict volume scorer uses.
Training overlap: `stack_sam_v2.pkl` was trained on the 820-scene pool (`results/plated_volume/stack/split.json`); the gt_source tally of those runs is nv3d 1324 items, procedural 1194, **metafood3d 0**, so none of these 69 scenes' meshes (all MF3D) were in the correction's training data (category names such as apple or broccoli can still occur as NV-3D / procedural items; assets do not).

## Scoring rules (`pipeline/eval/kcal_e2e_plated.py`)
Strict one-prediction-per-GT-item matching (honest_metric rule; fragments: the row is the largest-overlap fragment, others absorbed; absorbed fragments stay in the scan total with no swap and are dropped under V/D swaps); missed GT item = 100 %; extras are not rows but their volume/kcal is in the scan total; scan total = every kept item. Observed: 0 missed GT items and 0 absorbed fragments in all arms, 0.25 extras per scene (vlm). Medians with scene-clustered bootstrap CIs (2000 draws); deltas = difference of medians, paired, scene-clustered.

## Headline: VOLUME (median APE %, [95 % CI], N = 69 scans / 223 items)
VOLUME ladder (no oracle swap on volume itself; arms swap the upstream stages).  median APE % [95 % scene-clustered CI]; deltas are vs V0 (difference of medians)

| config | N scans / items | per-scan total volume APE | per-item volume APE | per-item signed median | delta scan | delta item |
|---|---|---|---|---|---|---|
| V0 baseline (VLM names, SAM 3) | 69 / 223 | 11.6 [9.2, 14.3] | 13.8 [11.0, 17.4] | -2.0 [-5.8, +1.4] | - | - |
| V1 GT names | 69 / 223 | 12.3 [9.1, 14.4] | 13.9 [11.5, 17.8] | -2.4 [-4.9, +1.8] | +0.7 [-0.6, +2.2] | +0.0 [-0.5, +1.8] |
| V2 GT names + GT masks | 69 / 223 | 10.0 [8.2, 13.5] | 11.9 [9.7, 15.2] | -0.2 [-2.8, +3.2] | -1.6 [-4.2, +0.8] | -2.0 [-4.5, +1.2] |

Per-item volume APE of the adopted pipeline is 13.8 [11.0, 17.4] % and per-scan total volume APE 11.6 [9.2, 14.3] %, signed median about -2 % (no systematic bias, large per-name bias). GT names change nothing for volume (+0.0 [-0.5, +1.8]); GT masks help by -2.0 [-4.5, +1.2] (not significant). So even with perfect names and masks the residual volume error is 11.9 % per item: the geometry/volume stage itself (carve + correction) is the limit for volume, not naming or segmentation. Plates 12.5 vs bowls 16.3 % per item; sparse pilot 19.0 vs crowded 12.6 %.

Per GT name (baseline arm; full table below, n small for most names): worst are pizza (+56), waffle (+84, n=1), gyoza (+22 signed, 25.6 APE, n=24), chicken nugget/tender (+15/+26), cauliflower (-19), tomato (-18), strawberry (-15).

Per GT name, baseline arm (volume):

| name | n items | median APE % | median signed % |
|---|---|---|---|
| muffin | 27 | 7.9 | -6.8 |
| gyoza | 24 | 25.6 | +22.4 |
| falafel | 21 | 9.6 | -9.2 |
| chicken nugget | 20 | 24.0 | +14.6 |
| broccoli | 14 | 13.6 | +5.4 |
| tomato slice | 12 | 7.7 | -3.3 |
| strawberry | 12 | 15.7 | -15.0 |
| tofu | 12 | 12.1 | +3.6 |
| crab cake | 10 | 10.9 | +9.9 |
| egg | 10 | 14.3 | -14.3 |
| cauliflower | 8 | 19.4 | -19.4 |
| cookies | 8 | 4.8 | -3.0 |
| sausages | 6 | 10.6 | +8.3 |
| tomato | 6 | 18.1 | -18.1 |
| quickbread | 5 | 18.0 | -18.0 |
| melons | 5 | 2.3 | +1.9 |
| chicken tender | 5 | 26.2 | +26.2 |
| avocado | 3 | 11.4 | +7.5 |
| chicken wings | 3 | 15.6 | -15.6 |
| meatloaf | 3 | 13.2 | +1.2 |
| pizza | 2 | 56.1 | +56.1 |
| apple | 1 | 27.0 | -27.0 |
| peach | 1 | 23.8 | -23.8 |
| kiwi | 1 | 27.6 | -27.6 |
| cinnamon roll | 1 | 22.1 | -22.1 |
| salmon grill | 1 | 7.0 | -7.0 |
| waffle | 1 | 84.1 | +84.1 |
| doughnut | 1 | 1.4 | -1.4 |

MASS / KCAL ladder:

| config | N scans / items | per-scan total kcal APE % | per-item kcal APE % | delta scan vs A0 | delta item vs A0 |
|---|---|---|---|---|---|
| A0 baseline (VLM names, SAM 3) | 69 / 223 | 39.4 [31.6, 47.8] | 48.3 [41.3, 55.0] | - | - |
| single: GT names | 69 / 223 | 28.6 [16.0, 33.4] | 34.6 [28.4, 39.3] | -10.8 [-24.7, -1.0] | -13.7 [-21.2, -7.0] |
| single: GT volume | 69 / 223 | 33.4 [29.0, 41.4] | 38.4 [31.4, 44.6] | -6.0 [-10.6, +2.0] | -9.9 [-15.6, -5.7] |
| single: GT density | 69 / 223 | 28.7 [23.2, 38.6] | 30.9 [25.4, 38.7] | -10.8 [-17.4, +0.8] | -17.4 [-23.8, -9.9] |
| single: GT kcal/g | 69 / 223 | 24.8 [18.7, 31.7] | 31.3 [27.4, 36.4] | -14.6 [-23.0, -5.0] | -17.0 [-23.8, -10.2] |
| cum 1: GT names | 69 / 223 | 28.6 [16.0, 33.4] | 34.6 [28.4, 39.3] | -10.8 [-24.7, -1.0] | -13.7 [-21.2, -7.0] |
| cum 2: + GT masks | 69 / 223 | 13.9 [9.8, 17.2] | 28.2 [22.8, 31.9] | -25.5 [-34.4, -16.4] | -20.2 [-27.9, -13.1] |
| cum 3: + GT volume | 69 / 223 | 10.7 [7.3, 14.1] | 16.5 [14.7, 19.0] | -28.7 [-37.3, -19.3] | -31.9 [-38.6, -24.4] |
| cum 4: + GT density | 69 / 223 | 4.1 [3.2, 6.1] | 5.1 [5.1, 6.4] | -35.3 [-43.1, -26.8] | -43.3 [-50.0, -36.0] |
| cum 5: + GT kcal/g (all oracle) | 69 / 223 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | -39.4 [-47.8, -31.6] | -48.3 [-55.0, -41.3] |
| all-oracle except masks | 69 / 223 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | -39.4 [-47.8, -31.6] | -48.3 [-55.0, -41.3] |
| all-oracle except volume | 69 / 223 | 10.4 [7.0, 13.4] | 11.9 [9.7, 15.2] | -29.0 [-37.3, -20.3] | -36.5 [-42.3, -29.2] |
| all-oracle except density | 69 / 223 | 12.2 [8.9, 14.4] | 13.7 [11.7, 16.9] | -27.3 [-35.6, -18.5] | -34.7 [-41.7, -26.6] |
| all-oracle except kcal/g | 69 / 223 | 4.1 [3.2, 6.1] | 5.1 [5.1, 6.4] | -35.3 [-43.1, -26.8] | -43.3 [-50.0, -36.0] |

Baseline (vlm arm) mass / kcal, median APE / signed median % [95% CI]:

| quantity | median APE | signed median |
|---|---|---|
| mass (per item) | 31.3 [27.4, 36.4] | -15.6 [-23.5, -6.3] |
| kcal (per item) | 48.3 [41.3, 55.0] | -25.9 [-36.3, -12.6] |
| kcal (per scan total) | see table | -30.0 [-35.5, -16.1] |

scans under 10 % kcal: 0.145; items under 10 % kcal: 0.112

missed GT items: 0.000; extras per scene: 0.25; absorbed fragments per scene: 0.00; failed scenes: []

| group (baseline arm) | N scans / items | per-scan volume APE | per-item volume APE | per-scan kcal APE | per-item kcal APE |
|---|---|---|---|---|---|
| plate | 36 / 123 | 10.6 [8.4, 13.7] | 12.5 [10.5, 16.0] | 33.9 [25.0, 41.7] | 47.7 [38.0, 54.2] |
| bowl | 33 / 100 | 14.1 [8.2, 18.0] | 16.3 [9.8, 20.7] | 44.5 [31.4, 58.1] | 48.9 [40.0, 62.5] |
| pilot_sparse | 12 / 30 | 15.6 [12.2, 19.2] | 19.0 [14.1, 25.4] | 49.5 [14.9, 70.1] | 54.3 [31.4, 68.3] |
| crowded | 57 / 193 | 10.2 [7.8, 13.9] | 12.6 [10.4, 16.3] | 35.5 [31.4, 47.8] | 48.3 [41.4, 54.0] |

## Which stage causes the kcal error
- The headline kcal result is far from the 10 % target: per-scan total 39.4 [31.6, 47.8] %, per-item 48.3 [41.3, 55.0] %, signed median -30 % per scan (under-estimation); only 14.5 % of scans and 11.2 % of items are under 10 %.
- Names: the VLM named only 23.3 % of items exactly right (52/223; scene name-set exact in 7/69); frequent confusions: tomato slice->tomato, muffin->cupcake, chicken nugget->fried tofu, falafel/gyoza->truffle. Even with ground-truth names SAM 3 + prompting attributes the right name to the right instance only for 64.4 % of items (143/222), which is why GT masks (which carry their own names) cut total kcal error 28.6 -> 13.9 % although volume barely moves.
- Cumulative ladder (per-scan total): 39.4 -> GT names 28.6 -> + GT masks 13.9 -> + GT volume 10.7 -> + GT density 4.1 -> + GT kcal/g 0.0. Leaving out one oracle (everything else oracle): volume 10.4, density 12.2, kcal/g 4.1 (masks 0.0: no missed items). Single swaps from the baseline: kcal/g -14.6, GT names -10.8, density -10.8, volume -6.0 points. To get under 10 % the name-to-instance assignment (VLM naming + attribution) must improve first, then density (mass per volume: median mass error -15.6 % signed) and volume (13.8 %); the table kcal/g is already near-oracle for a correct name (optimistic, circular with FNDDS).
- Unverified: sensitivity to the forced stack vs the auto gate (55/69 scenes would be on); the SAM 3 shared-model proxy is numerically the same model but was not compared to per-scene reloads; v7-style held-out status of these scenes for the correction is argued from asset overlap only (above); results are synthetic scenes of MF3D meshes only, not real scans.

## Files and rerun
- Code: `pipeline/eval/kcal_e2e_truth.py`, `kcal_e2e_run.py`, `kcal_e2e_plated.py`; tests `pipeline/tests/test_kcal_e2e_plated.py`; `scripts/bouchet/kcalgoal_{cpu,gpu,score}.sbatch`, `kcalgoal_README.md`. Deployed: `$P/kcalgoal/code_f94efc25` (runs), `code_5ff762fd` (scoring).
- Outputs: runs `$S/kcalgoal/e2e/runs/<arm>/kcalgoal/<scene>.json`, overlaps `$S/kcalgoal/e2e/ov/<arm>`, scores `$P/kcalgoal/score/results.{json,md}`, truth `$P/kcalgoal/truth.json`, status `$P/kcalgoal/STATUS.md`. Jobs: smoke 35518547, runs 35518548 + 35518935, scoring 35531022.
- Rerun: `export CODE=$P/kcalgoal/code_f94efc25; sbatch --export=ALL $CODE/scripts/bouchet/kcalgoal_gpu.sbatch` (twice for two workers), then `export CODE=<deployed HEAD>; sbatch --export=ALL $CODE/scripts/bouchet/kcalgoal_score.sbatch`.
