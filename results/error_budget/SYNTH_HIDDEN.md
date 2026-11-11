# Synthetic plated benchmark: hidden volume, amodal prior, leafy-greens definition, reachability

Scope: synth v3 (142 items, val+test of nvpilot_v3, 50 scenes) and v4 (175 items, 50 fresh scenes of nvpilot_v4_test) at `--volume auto` as shipped. Medians of APE = |est/GT - 1|, signed = est/GT - 1, CIs are paired, scene-clustered bootstraps (10000 resamples, seed 0, resample the 50 / 100 scenes). "Default" is the harness default of the error budget (shipped carve, shell 0.7, drifted poses, GT dish support, GT masks, 24 views stride 1; NOT `run_meal` itself, which scores 56-60 % on the same scans, see `parts/synth.md` s.4).
Everything below is regenerated from CSV/JSON in `results/error_budget/synth_hidden/` and `results/error_budget/synth/` by the scripts listed at the end. Anything marked UNVERIFIED was not re-run.

## 0. Answer in ten lines

1. The frozen learned hidden-volume model (3-net U-Net, trained on v3 train only) scored once on v4: vs the shipped default the median APE goes 32.5 -> 28.4 (-4.0 [-11.0, +0.4], n = 175); stacked items 42.4 -> 31.2 (-11.2 [-16.1, -2.9], n = 98); isolated 20.9 -> 20.3 (-0.5 [-4.8, +8.8]). On v3 val+test (partly contaminated): 30.7 -> 21.0 (-9.7 [-14.7, -2.9]). It is not significant on all items of v4 and it only helps while the base estimate is biased low: on top of GT poses + noise-free depth it is +0.5 [-5.2, +7.1] (v4) / +2.5 [-2.8, +7.9] (v3), i.e. it mostly compensates the under-count that pose drift causes.
1b. SAM-stacked (G poses) on v4 does not replicate its v3 stacked gain (stacked -3.5 [-11.4, +5.0] vs its own base, not better than the hand p10 fill) and hurts isolated items when ungated; see s.3d.
2. Every non-oracle estimator lands at 23-32 % median APE on this benchmark (pooled v3+v4); the all-oracle point is 15.3 % (v3 15.1, v4 15.4), the perfect 2 mm column model is 10.0 %. **5 % is not reachable on synth** with any visible-surface estimator; even the 154 mostly-visible non-stacked items are at 9.2 % median with every oracle on.
3. Leafy greens: GT `volume_ml` is the solid volume of a 0.6 mm cloth sheet; GT envelope / solid = 11.3x (IQR 6.7-18.3). The pipeline measures the envelope (and under-measures it by 25-48 %). Against the generator envelope the leafy median APE is 29 % (all oracles) instead of 672 %. Pooled all-item medians move 32.1 -> 28.9 (default) and 15.3 -> 14.2 (all oracles); excluding leafy: 27.9 / 13.6. Reported both ways, neither is a headline.
4. The 15 worst items by APE are all leafy (definition); the worst non-leaf are draped sauces (+56 % median, +94 % even with all oracles because restoring hidden volume adds the neighbour under the sauce) and buried items (-43 % default, 14 % all-oracle).
5. Opt-in implementation: `run_meal --amodal-fill CKPT` (new `foodscan/amodal_fill.py`, 70 lines; defaults unchanged). No new fitted number; class gate (skip `leaf`, `topping` kinds) chosen on v3 val+test. Single-item sets with the flag on: MF3D held-out 63 4.86 -> 4.86, MF3D 125 4.07 -> 4.07, NV-3D clean 99 4.385 -> 4.385, 0 items with a non-zero add, 0.000000 mL max volume change.
6. Reportable synth target: not "<5 % median over all items". See s.6.

## 1. Inventory of hidden-volume / amodal models and heuristics, and the leakage check

Splits (computed from `gt.json` of the cluster scenes, not from the docs): v3 train 240 scenes / 60 distinct mesh assets, val 30 / 8, test 20 / 7, novel 10 / 4; v4 test 50 scenes / 10 assets, v4 novel 30 / 7. Soft pieces, toppings and leaves (103 of 185 v4 items, 46 % of v3 train) are procedural and carry no asset id.

| # | method | where | fitted / selected on | v3 result (paired, n = 142 val+test unless stated) | v4 | status |
|---|---|---|---|---|---|---|
| 1 | p10 hull fill (hand rule: fill the hull of the visible footprint at the 10th-percentile visible height where a neighbour is above) | `eval/sam3d_synth_stack_oracle.py` `amodal_p10` | designed on v3, no parameter fitted; "tuned" variant fitted on 264 v3 train items | -1.6 [-8.0, +2.1] vs B2 auto | -3.8 [-7.8, +1.5] vs B2 (error budget); here 28.2 vs default 32.5 (-4.2 [-10.5, +1.2]) | opt-in analysis code only |
| 2 | lowest-height hull fill (`amodal`) | same | designed on v3 | -3.6 [-9.7, +0.3] | -6.3 [-9.4, +0.9] | same |
| 3 | oracle stacked restore (GT top of every lost cell) | same | none (GT) | -4.7 [-11.1, +0.8] | -11.6 [-18.5, -6.0] vs default (here) | diagnostic bound |
| 4 | learned amodal U-Net, 1.10 M params x 3 seeds, neighbour-gated add | `pipeline/amodal/`, frozen `results/sam3d_synth/v3/amodal_frozen.json` | v3 TRAIN 772 items / 232 scenes (weights, kcal); v3 VAL 82 items / 30 scenes (epoch, threshold 0.3, neighbour weight, gate); design iterated after a first look at v3 TEST (its own caveat) | -6.3 [-11.7, -0.8] vs B2 auto (val 22.0, test 21.5 vs B2 26.0 / 32.7) | **not scored before this work**: s.3 | now wired opt-in (s.4) |
| 5 | SAM 3D as stacked-cell prior (A / B / C), condition G (GT poses) | `eval/sam3d_synth_stack_sam.py` | thresholds (tau, gate) on v3 train 264 items | stacked -11.4 [-19.9, -1.5] vs its own G base 19.4 (all -4.0 [-11.7, +0.6]) | s.3d | needs GT poses and a GPU SAM 3D pass |
| 6 | boosted-regressor volume head | `results/volume_head/` | older synth hard batches, category-CV | category-disjoint 51 -> 19, batch hold-out 51 -> 81 | not run | not shipped |
| 7 | leaf envelope mass rule / detector | `leafy.md`, `density_table.py` | name only | volume unchanged; leaf mass APE 475 % -> 48 % after GT-mass fix | n/a | mass only |
| 8 | plane-path underside correction (shipped), carve shell 0.7 mm, 12 mm gate | `foodscan/volume.py` | MF3D dev categories (shell), v3 TRAIN (12 mm gate) | not hidden-volume models | n/a | shipped |

Leakage check (v4 scenes and their assets against every fit):

* **Weights, kcal scalar, epoch, threshold of #4: clean.** The 10 mesh assets of v4 test occur in 0 of 60 v3-train assets and 0 of 8 v3-val assets. The checkpoint was frozen at 16:30Z (`amodal_frozen.json`) before any v4 scene was rendered (sha256 of model, `features.py`, `train.py` match the cluster files, re-verified here; the pinned repoB2 foodscan tree hash bf1554d8... is unchanged; on the v4 prep the oracle script's base volume equals the feature script's auto volume to 0.000 mL on every item).
* **Design-level leak, 7 of 10 v4 assets: v4 test draws from the SAME 10-model "test" pool as v3 test (`splits_nv.json`: 77/10/10/8), 7 of whose models appear in v3-test scenes (0 in train/val).** Every design decision taken while looking at v3 test (the U-Net's gate and ensemble design iterated after a first test look, the p10 rule, the 12 mm gate evaluation, shell/pose 2x2, my class gate uses v3 val+test) has seen those 7 objects. The 3 other v4 assets (nv3d id-11 red apple, id-14 salad beef strip 7 g, id-69 chicken leg) and all v4 scenes are new. So v4 is object-disjoint from everything that was *fitted*, not from everything that was *looked at*.
* **Generator-level overlap, by design:** the split is by asset, not by category. 47 of 52 v4 item names occur in v3 train; soft pieces / toppings / leaves come from the same procedural generators with shared parameter ranges. Only the separate "novel" sets (5 held-out categories) are category-disjoint, and they are not part of the 175.
* **v4 used for decisions, not fits:** error-budget diagnostics, the shell x pose 2x2 (`posecorr_split.md`) and this report. `scripts/bouchet/carvefix_synth.sbatch` (another agent, in progress) also evaluates on v4: if variants are selected on it, v4 stops being held-out for the carve family (UNVERIFIED which way it is used).
* **No v4 item was used to fit any constant in this report.** The class gate is a two-kind list chosen from v3 val+test (12 of 13 leafy and 6 of 7 topping-kind items got worse with the add); I had already seen v4 per-kind rows of the ungated model when I implemented it (they show the same pattern), so the gate is not a blind test on v4. It changes the v4 median by 0.0 (28.4 with and without), it only removes the leafy damage from the mean.

## 2. What is left of the 15.3 % when every oracle is on

Rung definitions (items.csv / `parts/synth.md`): shipped default = drifted poses, noise, shell 0.7; GT poses + clean depth (carve forced, shell 0); ALL oracles = that plus GT hidden volume of stacked cells restored (`SOGNF_stacked`). Within 5 % column is the share of items.

| set | rung | n | median APE | median signed | within 5 % |
|---|---|---|---|---|---|
| pooled | shipped default | 317 | 32.1 | -17.3 | 10 % |
| pooled | GT poses + clean depth | 317 | 18.3 | -0.1 | 16 % |
| pooled | ALL oracles | 317 | 15.3 | +12.0 | 17 % |
| v3 | default / GT+clean / ALL | 142 | 30.7 / 16.7 / 15.1 | -14.6 / +1.4 / +12.0 | 8 / 20 / 15 % |
| v4 | default / GT+clean / ALL | 175 | 32.5 / 20.2 / 15.4 | -18.5 / -5.1 / +11.9 | 11 / 12 / 18 % |

Exclusive first-match cause groups (GT geometry only; leafy; draped = >= 50 % of the height-map column is a neighbour; buried = >= 25 % of the solid under a neighbour; thin = mean thickness < 5 mm; rest). Median APE of default | GT poses + clean | ALL oracles (signed for ALL):

| cause | v3 n | v3 default / GT+clean / ALL (signed) | v4 n | v4 default / GT+clean / ALL (signed) |
|---|---|---|---|---|
| leafy greens | 13 | 542 / 649 / 672 (+672) | 14 | 670 / 684 / 684 (+684) |
| draped (sauces, curry, cheese, granola over another item) | 21 | 79.5 / 53.8 / 141 (+141) | 37 | 63.1 / 48.7 / 90.7 (+90.7) |
| buried (>= 25 % hidden) | 33 | 36.5 / 19.2 / 21.6 (+14.9) | 39 | 43.5 / 26.2 / 13.0 (+8.0) |
| thin film | 2 | 72.6 / 26.6 / 31.5 | 4 | 27.7 / 18.0 / 26.9 |
| rest (thick, mostly visible) | 73 | 16.5 / 9.3 / 9.9 (+5.2) | 81 | 13.5 / 9.0 / 8.6 (+5.3) |

Cumulative drop on the ALL-oracle rung (n kept): v3 15.1 -> drop leafy 14.1 (129) -> drop draped 12.1 (108) -> drop buried 10.3 (75) -> drop thin 9.9 (73). v4 15.4 -> 13.6 (161) -> 10.5 (124) -> 8.6 (85) -> 8.6 (81). Pooled: 15.3 / 13.6 / 11.4 / 9.7 / 9.2.

Reading: even the 154 items with nothing above them and a normal thickness are at 9.2 % (signed +5.2) with oracle poses, clean depth and the oracle hidden restore: this is the geometric floor of a carved visual hull from a 30-50 degree orbit (`parts/ladder.md`: ideal hull +5.7 % on MF3D), not a stacking effect. The draped group is made worse by the oracle restore (+94 %): restoring "hidden volume" under a draped item adds the neighbour's volume.

Subsets, ALL-oracle rung | default rung (non-exclusive; v3 and v4 in `synth_hidden/breakdown.md` s.3):

| subset (pooled) | n | ALL median / signed / within 5 % | default median / signed |
|---|---|---|---|
| stacked (>= 10 % footprint under a neighbour) | 172 | 20.0 / +15.2 / 12 % | 39.1 / -35.2 |
| not stacked | 145 | 12.1 / +7.7 / 23 % | 21.9 / -4.8 |
| topping / sauce item | 28 | 156 / +156 / 0 % | 62.8 / +48.7 |
| item in a scene that has a sauce | 85 | 13.0 / +6.1 / 20 % | 30.1 / -25.5 |
| bowl | 133 | 17.0 / +12.4 / 17 % | 36.3 / -25.5 |
| plate | 184 | 14.2 / +11.6 / 16 % | 27.7 / -12.9 |
| thin (< 5 mm), non-leaf | 26 | 48.3 / +48.3 / 4 % | 57.7 / -40.0 |
| hidden share >= 25 % | 98 | 20.6 / +16.6 / 11 % | 50.8 / -48.5 |
| hidden share < 5 % | 138 | 12.3 / +8.4 / 21 % | 22.5 / -1.3 |
| hidden share >= 50 % | 46 | 31.2 / +15.3 / 11 % | 70.7 / -70.7 |
| non-leaf | 290 | 13.6 / +9.9 / 18 % | 27.9 / -22.1 |

Volume no view sees (non-leaf items, median [p25, p75] % of item GT volume; v3 / v4): hidden solid under a neighbour 6.9 [0.4, 31.0] / 12.9 [0.5, 35.2]; neighbour volume under the item's own height-map column 2.2 / 4.9 (p75 24.1 / 41.4, the draped tail); air under the item inside its column (underside, undercut) 4.5 / 5.7; GT visible surface fraction 51.5 / 57.2; contact surface fraction (touching dish or neighbour) 38.5 / 18.9. Items with >= 25 % of their solid hidden: 40 of 129 (v3), 56 of 161 (v4). The carve loses stacked cells worth 10.1 / 13.7 % of GT median, edge cells ~0.1-0.3 %, cross-label cells ~0.5 %.

### 2b. Leafy greens: GT definition, both ways

GT for the 27 leafy items (13 v3, 14 v4): `volume_ml` = closed-mesh volume of the cloth-sheet leaves (median 6.3 mL); `volume_envelope_ml` median 86.8 mL; envelope / solid 11.3x (IQR 6.7-18.3), hull / solid 12.5x, ideal height map (support to own top) / solid 11.3x. The generator itself defines leaf mass as envelope x bulk density (`mass_source = density_envelope`, bulk 0.15 g/mL median; mass / (envelope x bulk) = 1.00, mass / (solid x bulk) = 11.3), after the earlier GT-mass fix (`leafy.md`). So the question "is the GT the solid and the pipeline the envelope" is answered yes on both counts.

Leafy items only, median APE % / signed % of the pipeline estimate against each definition (envelope = labelled alternative):

| rung (set) | vs SOLID (shipped GT) | vs ENVELOPE (alt) | vs hull | vs ideal height map |
|---|---|---|---|---|
| default, pooled n = 27 | 568 / +568 | 40 / -40 | 50 / -43 | 40 / -40 |
| GT poses + clean depth, pooled | 655 / +655 | 32 / -32 | 37 / -32 | 32 / -32 |
| ALL oracles, pooled | 672 / +672 | 29 / -25 | 31 / -24 | 29 / -25 |
| default, v3 / v4 | 542 / 669 | 39 / 40 | 43 / 63 | 39 / 40 |
| ALL oracles, v3 / v4 | 672 / 684 | 21 / 50 | 24 / 52 | 21 / 50 |

Pooled medians over all items under the two definitions (alt = leafy items vs envelope, all other items unchanged; "excl" = leafy dropped):

| rung | shipped (solid) | ALT (leafy -> envelope) | excl leafy |
|---|---|---|---|
| shipped default | 32.1 | 28.9 | 27.9 |
| GT poses + clean depth | 18.3 | 17.7 | 15.6 |
| ALL oracles | 15.3 | 14.2 | 13.6 |
| v3 default / v4 default | 30.7 / 32.5 | 29.1 / 28.9 | 27.3 / 28.0 |

Which definition is right downstream: mass = volume x BULK density (`density_table.py` docstring: bulk density = "mass / volume of the pile including the air between pieces, which is what an envelope volume measures"). For porous leaves the envelope with a bulk density is the correct target; solid volume APE is meaningless there. For non-porous items (MF3D, NV-3D meshes, soft pieces) the solid mesh volume is the target and the envelope is NOT (nv3d envelope / solid median 1.63 here because the envelope counts undercut air). So the alternative definition applies to leafy items only (and arguably to sauces, envelope / solid 4.0, below). I did not redefine GT for any headline.

What the density table assumes (`pipeline/foodscan/density_table.py`, `data/density/bulk_density.csv`): leaf rows are bulk (lettuce 0.199, mixed greens 0.118, spinach 0.127, kale 0.089, cabbage shredded 0.296, herbs 0.254 g/mL; USDA cup weights, +-40 %), but `RULE_BY_KIND["leaf"] = "solid"` with `ENVELOPE_RATIO["leaf"] = 15.0` and a material density of 1.0 g/mL: mass = envelope / 15 x 1.0 = 0.067 g per envelope mL (thin-layer rule below 4 mm height, 2 mm of solid). With the GT envelope (no volume error) this rule gives a median signed mass error of -55.6 % on the 30 leafy items of val/test/v4 (computed here), whereas envelope x the table's own bulk density gives -15.3 % (APE 32.7 %, the generator's per-instance bulk 0.09-0.18 differs from the table row). The synth GT ratio is 11.3 (median) and the earlier refit gave 14.2 (`history.md` #13), so the 15.0 constant is about right as a ratio but the rule then multiplies by the wrong density (1.0 solid instead of a bulk-consistent 0.15). Same structure for toppings (`ENVELOPE_RATIO` 3.5, GT median 4.0, rule solid). `leafy.md` measured -70.7 % leaf mass for the shipped rule on the carve volume. Recommendation (not applied, `density_table.py` is not in my scope): switch `leaf` to the bulk rule (envelope x bulk row) or set the leaf material density to the bulk-consistent value.

## 3. The existing learned model on v4 (held-out), exactly as trained

Pipeline: pinned repoB2 prep on the 50 v4 scenes (job 32872195), stack-oracle rows (32872420), features (32872421), frozen checkpoint scoring (`amodal.heldout`, 32872762), checkpoint sha256 1854714f..., threshold 0.3, kcal 0.8517. Nothing retuned. 176 items scored by the training code (175 match the harness default rows).

### 3a. Training-code table (baseline = repoB2 auto carve, no shell; `synth_hidden/heldout_v4_test.md`)

| subset | n | B2 auto | p10 fill | oracle stacked | learned hybrid | hybrid - B2 [CI] |
|---|---|---|---|---|---|---|
| all | 176 | 32.3 (signed -16.5) | 28.3 | 21.0 | 28.5 (-4.9) | -3.8 [-9.7, +0.8] |
| stacked | 101 | | | | | -6.2 [-13.7, -0.9] |
| isolated | 75 | | | | | -2.0 [-5.3, +6.5] |
| soft | 67 | 26.8 | 21.7 | 9.9 | 14.4 | -12.3 [-19.0, -1.4] |
| rigid | 109 | | | | | +2.3 [-6.9, +14.9] |
| leafy excluded | 150 | | | | | -7.9 [-11.7, -1.6] |

hybrid - p10: +0.2 [-7.3, +4.6] (all): the learned model is not distinguishable from the hand p10 rule on v4 either. Mean APE is worse than B2 (123 vs 115) because of leafy items. Mean mL added: isolated items +3.8 (oracle +3.6), stacked +12.4 (oracle +25.5, p10 +13.3).

### 3b. vs the shipped default (what was asked), v4 n = 175, class gate on (`run_meal --amodal-fill` as shipped)

Estimate = shipped default volume + the gated hidden columns (the add depends only on the height-map features, not on the base estimate). Paired scene-cluster bootstrap on 50 scenes. better / worse = items with lower / higher APE than the default by > 0.5 pp.

| subset | n | default med APE / signed | + learned add | delta vs default [95 % CI] | better / worse | oracle stacked restore (GT) |
|---|---|---|---|---|---|---|
| all | 175 | 32.5 / -18.5 | 28.4 / -6.0 | -4.0 [-11.0, +0.4] | 96 / 34 | 20.8 |
| all, leafy excluded | 161 | 28.0 / -24.4 | 25.4 / -8.1 | -2.6 [-10.5, +0.0] | 96 / 34 | 19.1 |
| stacked | 98 | 42.4 / -35.1 | 31.2 / -14.7 | -11.2 [-16.1, -2.9] | 67 / 18 | 21.7 |
| isolated | 77 | 20.9 / -3.4 | 20.3 / -0.4 | -0.5 [-4.8, +8.8] | 29 / 16 | 20.0 |
| soft | 86 | 33.3 / -24.3 | 19.4 / -6.1 | -13.9 [-21.6, -3.0] | 50 / 11 | 21.0 |
| rigid (nv3d) | 75 | 26.2 / -24.5 | 25.7 / -13.5 | -0.4 [-6.7, +8.9] | 46 / 23 | 18.1 |
| leafy (skipped by the gate) | 14 | 669.5 | 669.5 | 0 | 0 / 0 | 707 |
| topping / sauce (source) | 19 | 62.4 / +43.1 | 59.7 / +58.0 | -2.7 [-14.7, +26.0] | 3 / 5 | 79.6 |
| bowl | 80 | 39.0 / -28.0 | 32.2 / -16.3 | -6.8 [-11.8, +1.3] | 49 / 15 | 23.0 |
| plate | 95 | 27.2 / -12.9 | 20.3 / -0.9 | -6.9 [-12.2, +1.2] | 47 / 19 | 19.3 |

Without the class gate: all 28.4 (-4.0 [-11.0, +0.5], 100 / 56), leafy 755.9 (+86.4 [+44.2, +180.4], 0 better / 12 worse). v3 val+test (n = 142, the contaminated set): all 30.7 -> 21.0 (-9.7 [-14.7, -2.9], 75 / 28); stacked 37.2 -> 27.9 (-9.4 [-21.4, -2.8]); isolated 23.0 -> 20.2 (-2.8 [-8.8, +3.6]).

### 3c. Does the add survive better bases? (class gate; same added columns on other bases, delta vs the SAME base without them)

| base | set | all | stacked | isolated |
|---|---|---|---|---|
| shipped default | v4 | -4.0 [-11.0, +0.4] | -11.2 [-16.1, -2.9] | -0.5 [-4.8, +8.8] |
| shipped default | v3 | -9.7 [-14.7, -2.9] | -9.4 [-21.4, -2.8] | -2.8 [-8.8, +3.6] |
| pose-correct + shell 0 (`Don_sh0`, the other agents' opt-ins) | v4 | -4.6 [-10.8, -0.7] | -9.9 [-15.4, -3.0] | +3.4 [-1.4, +9.7] |
| pose-correct + shell 0 | v3 | -2.4 [-8.0, +4.2] | -5.0 [-21.2, +3.0] | +3.0 [-5.1, +7.4] |
| GT poses + clean depth (oracle) | v4 | +0.5 [-5.2, +7.1] | -1.2 [-11.6, +9.0] | +2.6 [-1.0, +8.4] |
| GT poses + clean depth (oracle) | v3 | +2.5 [-2.8, +7.9] | +2.4 [-8.4, +9.1] | +3.7 [-1.9, +9.3] |

The benefit is on stacked items of biased bases (drift), ~0 or slightly negative on isolated items and on unbiased bases. The model's add is mostly bias compensation, not hidden-volume recovery: with oracle poses the base is unbiased (-5.1 % median signed) and the add pushes it to +7.2 %.

### 3d. SAM-stacked on v4

Run: `eval/sam3d_synth_stack_sam.py` unchanged through the wrapper `eval/synth_hidden_stack_sam_v4.py` (v3 code, condition G = GT camera poses, GT masks, SAM 3D `pm` on 6 even views per item; 168 of 175 items have clean views), tau = 0.275 and the gates (p10 0.25, A 0.30, B 0.25, C 0.25) re-derived from the 264 v3 train items exactly as the v3 report does, applied once to the 175 v4 items (SAM 3D GPU job 32875491 on an H200, 990 views; stack runs 32882075-78, 32883880-81, 32890938/50-54). Table (`synth_hidden/stack_sam_v4.md`): median APE, delta vs the same items' G-pose baseline (auto carve, B2 gate, GT poses) [CI], paired scene-cluster bootstrap.

| subset | n | G-pose base | p10 | A (SAM) | B | A gated | p10 gated | B gated |
|---|---|---|---|---|---|---|---|---|
| all | 175 | 22.9 | 25.6 (+2.7 [-3.0, +4.4]) | 24.6 (+1.7 [-4.5, +4.3]) | 25.8 (+2.8 [-4.3, +5.0]) | 22.2 (-0.7 [-4.8, +2.2]) | 22.9 (-0.0 [-4.8, +0.9]) | 22.2 (-0.7 [-5.5, +0.7]) |
| stacked | 98 | 31.2 | 28.4 (-2.8 [-10.3, +3.4]) | 27.6 (-3.5 [-11.4, +5.0]) | 29.2 (-2.0 [-11.9, +5.1]) | 28.5 (-2.6 [-10.3, +4.7]) | 27.3 (-3.8 [-9.5, +1.4]) | 28.2 (-3.0 [-10.6, +3.0]) |
| isolated | 77 | 16.1 | 21.2 (+5.0 [-0.5, +10.1]) | 21.0 (+4.9 [-1.3, +8.3]) | 21.2 (+5.0 [-0.1, +10.1]) | 16.1 (0.0) | 16.1 (0.0) | 16.7 (+0.6 [0.0, +3.2]) |

Reading: on the fresh scenes SAM-stacked does not replicate the v3 stacked gain (-11.4 [-19.9, -1.5] on v3; -3.5 [-11.4, +5.0] ungated, -2.6 [-10.3, +4.7] gated on v4), it is not better than the hand p10 fill (stacked p10 gated -3.8 [-9.5, +1.4]), and ungated it hurts isolated items (+4.9). Versus the shipped drifted default it looks like -7 to -10 pp, but that is the GT-pose oracle (G-pose base alone is -9.5 [-15.4, -3.9]). It needs GT poses, GPU SAM 3D, and gives nothing beyond p10 or the learned add: not a candidate.

## 4. Implementation (opt-in, defaults unchanged)

Evidence used: s.3b (stacked items, shipped base, v3 and v4 same sign), s.3c (no gain on unbiased bases, so it is opt-in and not a default), the per-kind pattern on v3 (leaf 1 of 13 and topping 1 of 7 items improved) for the class gate.

* `pipeline/foodscan/amodal_fill.py` (new, 70 lines): loads the frozen checkpoint (torch imported lazily), builds each item's 128 x 128 table-plane height-map crop with `amodal.features.crop_inputs`, adds the neighbour-gated hidden columns to `volume_ml` (and `mass_volume_ml` when present), records `amodal_added_ml` and `volume_ml_before_amodal`; kinds `leaf` and `topping` (`density_table.infer_kind`) are skipped. An item with no neighbour in its crop gets exactly 0 mL.
* `pipeline/foodscan/run_meal.py`: `amodal_fill` parameter (line 70), call block after the item loop (lines 258-261), `--amodal-fill CKPT` (lines 421-422), pass-through (line 445; line numbers drift as the other agents edit the file). Minimal edits; the working-tree changes of the other agents in this file were left alone (re-read from disk before each edit).
* `pipeline/tests/test_amodal_fill.py` (2 tests, random-weight checkpoint): zero add without a neighbour, non-negative add and skip-kind behaviour with one. Suite (`cd pipeline && python -m pytest tests -q`, run at ~22:00 on the shared working tree): 228 passed, 22 skipped, 2 failed (`test_pose_refine.py::test_refine_recovers_drift` and `::test_deterministic`, the other agents' in-flight pose-refinement module; an earlier run of the same tree failed `test_pose_drift.py::test_anchor_removes_injected_drift` instead and passed it on the second run, so that area is unstable independently of this change; not re-verified against a clean tree).
* Fitted / trained: nothing new. Network weights (3 x 1.10 M = 3.3 M parameters), kcal (1 scalar) and the hidden-cell threshold (1 scalar) were fitted/selected on v3 train / v3 val before v4 existed. The class gate has 0 numeric parameters (2 kinds listed from v3 val+test).
* Module vs training code: `synth_hidden_repro` on the 50 v4 prep scenes gives max |added_new - added_training| = 0.00000 mL over 176 items (job 32873967), so the v4 numbers of s.3 are the numbers of the shipped module.
* End-to-end through `run_meal` on a multi-item v4 scene (s001003, GT masks, `--up z`): flag off volumes dal 50.2 / white rice 4.8 / sour cream 3.1 / 0.4 mL, flag on +2.82 / +2.11 / +1.09 / +0.81 mL (all four items touch a neighbour; sour cream is `puree` kind, not skipped). Note `run_meal` volumes on that scene are far below GT (dal 133 mL), see the harness vs `run_meal` gap in `parts/synth.md`.
* One-shot v4 result: s.3b (the frozen model is scored once; the class gate was applied afterwards to the same predictions, see the leakage note).

Single-item safety (flag on vs off, same code snapshot of this worktree on the cluster copy `$PROJ/resume_synth`, `run_meal --volume auto`, oracle names + GT masks, jobs 32873968-71; `synth_hidden/single_item_safety.txt`):

| set | n | median APE off | on | max abs volume change | items with add > 0 |
|---|---|---|---|---|---|
| MF3D held-out | 63 | 4.860 | 4.860 | 0.000000 mL | 0 |
| MF3D watertight | 125 | 4.073 | 4.073 | 0.000000 mL | 0 |
| NV-3D clean | 99 | 4.385 | 4.385 | 0.000000 mL | 0 |

(All 125 + 105 scans passed through the amodal block: `amodal_added_ml` present on every item, `added_ml_total` 0.0.) Side experiment, not shipped: sauce as a thin layer (V = observed footprint x t, t = 8.2 mm fitted on the 40 v3-train items the pipeline's own `infer_kind` calls topping; 1 parameter): v4 topping-kind items (n = 14) median APE 46.3 -> 30.9 (signed +24 -> +2), v3 val+test (n = 7) 30.8 -> 20.4. Small n, moves the all-item median by < 0.5 pp; not wired.

## 5. Where the remaining gap comes from (pooled v3 val+test + v4, n = 317 items, 100 scenes; `synth_hidden/verdict.md`)

Median APE %, solid GT / alt GT (leafy vs envelope) / non-leaf / isolated non-leaf / stacked non-leaf; within 5 %:

| estimator | all (solid) | alt GT | non-leaf | isolated non-leaf | stacked non-leaf | within 5 % |
|---|---|---|---|---|---|---|
| shipped default | 32.1 | 28.9 | 27.9 | 16.2 | 36.7 | 10 % |
| default + learned add | 25.2 | 21.7 | 20.7 | 17.3 | 28.7 | 11 % |
| pose-correct + shell 0 | 27.1 | 25.7 | 23.0 | 13.6 | 34.5 | 12 % |
| pose-correct + shell 0 + learned add | 23.2 | 22.1 | 20.1 | 13.6 | 26.9 | 15 % |
| GT poses + clean depth (oracle) | 18.3 | 17.7 | 15.6 | 9.3 | 22.8 | 16 % |
| GT poses + clean depth + learned add | 20.3 | 19.1 | 16.8 | 11.9 | 22.0 | 16 % |
| ALL oracles (GT hidden restored) | 15.3 | 14.2 | 13.6 | 9.6 | 18.4 | 17 % |
| perfect 2 mm column model (top + bottom per cell, `parts/synth.md`) | 10.0 | | | | | 23 % |

Paired (pooled): default + add vs default -6.9 [-11.3, -2.9]; pose-correct + shell 0 + add vs without -3.9 [-7.8, +0.1]; GT-poses + add vs GT-poses +2.0 [-2.4, +5.6]. (v3 val+test is part of the pooled set and is the contaminated half.)

## 6. Reachability verdict for synth (<5 % median APE over all items)

**Not reachable on this benchmark, with or without a prior.** Numbers:

* (a) geometry only: shipped 32.1; with the available software opt-ins (pose-correct + shell 0) 27.1; with oracle poses and noise-free depth 18.3; with additionally the GT hidden volume restored 15.3; a perfect 2 mm column model 10.0. The GT-free headroom that exists (pose drift) is already owned by the pose agents.
* (b) learned prior: 25.2 on the shipped base (23.2 on the pose-corrected base); it does not stack with oracle poses (20.3 vs 18.3). Even a perfect hidden-volume oracle (15.3) is 3x above 5 %, so a better prior cannot close the gap: the unobservable share alone has median 10.7 % (non-leaf; 6.9 v3, 12.9 v4), already above 5 %.
* (c) alternative leafy GT: -3.2 pp at default (32.1 -> 28.9), -1.1 pp at all-oracle (15.3 -> 14.2). It fixes the worst-15 list and the mean, it does not bring the median near 5.
* What the remaining gap is made of (ALL-oracle 15.3): 154 items (49 %) "rest" at 9.2 % (visual-hull floor, +5.2 signed); 72 buried items at 14.4 %; 58 draped at 94 % (the restore adds neighbour volume; needs a lower boundary that no view sees); 27 leafy at 672 % (definition); 6 thin films at 27 %. Only 17 % of items are within 5 % even with every oracle.
* Where 5 % is approached: isolated, non-touching items with oracle poses and clean depth (n = 37, 5.0 %, `parts/synth.md`); isolated non-leaf with oracle poses 9.3 % pooled (8.3 on v4).

Right reportable target for synth, and why: the quantity that matters downstream is mass (envelope x bulk for porous items, solid for rigid ones), and the all-item solid-volume median mixes a leafy definition artefact, draped sauces and 30 % hidden volume that no top-down estimator can see. Report instead (i) the ladder of s.5 as a diagnostic, (ii) median APE on non-leaf items with a stated floor: currently 27.9 default / 20.1-20.7 with the learned add (pose-correct / not), 13.6 all-oracle, and (iii) the isolated non-leaf subset, which is the MF3D-like regime, where the realistic target is ~10 % with oracle poses and the 14-17 % band without. A "<5 %" claim belongs to MF3D / NV-3D clean (isolated single objects, 4.1-4.9 %); for synth plated scenes the defensible statement is "within 25 % median for non-leaf items, 10-15 % when items are visible and poses are good". Also note: all numbers use the harness, which carries oracles (GT dish support and height, GT masks, 24 views stride 1); real `run_meal` is 56-60 % on the same scans, so no synth number above is a `run_meal` number.

## 7. Reproduce, jobs, files

* Jobs: v4 prep 32872195 (4 shards), oracle 32872420, features 32872421, heldout 32872762, module reproduction 32873967, single-item runs 32873968 (mf3d off) / 32873969 (mf3d on) / 32873970 (nv off) / 32873971 (nv on), run_meal check 32874877, SAM views 32874568, SAM 3D GPU 32875491 (H200; 32875123 on an RTX 5000 Ada was cancelled as too slow, 32875483/32875489 cancelled while pending), SAM-stack runs 32877970 (pilot), 32882075-78, 32883880-81, 32890938, 32890950-54, report 32893116. Cluster dir: `$PROJ/resume_synth/` (own copy of the worktree `pipeline/` at ~21:55, md5 volume.py 8f4c973b..., run_meal.py 7381b987...).
* Scripts (new, all under `pipeline/eval/`): `synth_hidden_breakdown.py` (s.2), `synth_hidden_score.py` (s.3), `synth_hidden_verdict.py` (s.5), `synth_hidden_single.py`, `synth_hidden_repro.py`, `synth_hidden_stack_sam_v4.py`, `synth_sauce_layer.py`; sbatch `scripts/bouchet/synth_hidden.sbatch`, `synth_hidden_sam.sbatch`. Pulled data: `results/error_budget/synth/gt_items.csv` (gt.json fields of 1148 items), `results/error_budget/synth_hidden/*`.
* Commands: `cd pipeline; python -m eval.synth_hidden_breakdown ../results/error_budget/synth_hidden/breakdown.md; python -m eval.synth_hidden_score v4 ../results/error_budget/synth_hidden/rows_v4_test.json ../results/error_budget/synth_hidden/score_v4_learned.md; python -m eval.synth_hidden_verdict ../results/error_budget/synth_hidden/verdict.md`.
* Not done / UNVERIFIED: v4 "novel" scenes (30, category-disjoint) not scored; the container-support oracle is still on in the harness; the 3 v4 assets unseen by v3 test are too few (13 of 185 items) to score separately; `RULE_BY_KIND["leaf"]` change is recommended, not made; SAM-stacked ran on the GT-pose root only (as in v3), its CPU stage reuses the v3 code unchanged; the v4 `carvefix` agent's use of v4 not checked.
