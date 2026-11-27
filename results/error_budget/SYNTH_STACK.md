# Synth stack: everything on, one piece at a time, and the harness-vs-`run_meal` gap

Scope: synth v4 (50 fresh scenes, 175 items) and v3 val+test (50 scenes, 142 items), the error-budget harness (`eval/posecorr_split_run`: GT dish support, GT instance masks, 24 views stride 1 at confidence >= 1, drifted exported poses). All constants frozen as shipped or fitted before this work; nothing tuned on v4; the order was written to `synth_stack/DECLARED.txt` before any combined result existed (only a one-scene smoke test had run). Code snapshot = `git archive HEAD` (fecafac1) of `pipeline/`, `scripts/`, `data/density` on the cluster at `$PROJ/resume_synthstack/` (md5 `volume.py` 32147b9c..., `run_meal.py` 4d3d2cc5...); the uncommitted working-tree edits of the other agent (carve defaults) are NOT in it. Tables are regenerated from `synth_stack/rows/*.json` by `pipeline/eval/synthstack_report.py` (`synth_stack/tables.md`, full) and `synthstack_gap_report.py` (`synth_stack/gap_tables.md`). APE = |est/GT - 1|, signed = est/GT - 1; CIs = paired bootstrap over scenes (10000, seed 0) of the change in median APE; worse / better = items whose APE rose / fell by more than 0.5 pp. Anything marked UNVERIFIED was not run.

## 0. Answer

1. **Full stack on v4 (declared order, solid GT): median APE 32.2 -> 23.9** (change -8.3 [-15.1, -3.0], 70 worse / 104 better items; signed -18.5 -> +2.9). With leafy greens scored against the generator envelope (reporting only): **22.6**. v3 val+test (in-sample for the amodal gate and the sauce constant): 30.8 -> 18.1 (17.3 envelope). Pooled 317 items: 31.8 -> 21.5 (20.2 envelope).
2. The pieces do **not** add up. Alone on v4: pose refinement -3.1, shell model -4.0, amodal add -4.4, sauce layer -0.3 (sum -11.8); together -8.3. Only the first rung is individually distinguishable from zero at the previous rung on v3 (-7.1 [-15.2, -0.9]); on v4 none of the later rungs is (R2 -4.1 [-6.3, +2.5], R3 -0.4 [-6.0, +1.8], R4 -0.7 [-2.7, +1.1]). After pose refinement the shell model's gain is gone (leave-one-out, section 3: R4 without the shell model is 21.3 on v4, i.e. better, -2.6 [-6.8, +1.1], not significant; reported, not adopted, because choosing it would be tuning on v4).
3. **< 5 % is not reachable on this benchmark and no subset of any size reaches it** (section 2): best subsets at the final rung: size-large items 11.2 % (v4), thick mostly-visible "rest" 14.4 % (v4; 8.3 % on v3, in-sample). Under 10 %: only v3 "rest" (8.3) and v3 / pooled size-large (7.0 / 9.6). All-oracle on the same items is 15.3 %, a perfect 2 mm column model 10.0 %.
4. **Harness vs `run_meal` gap (section 4).** On the same scans, real `run_meal` (GT masks, no container template) is 55.8 % median APE pooled against 27.5 % for the harness (matched items). One swap at a time out of the harness: fuse stride 2 / confidence >= 2: +12.9 [+6.9, +21.0] pp; GT dish support -> table plane: +11.8 [+6.0, +20.4] pp; carve views stride 2: -1.6 [-5.9, +2.1] (nothing); item-centred -> food-centred gate: 0.0; all together +22.2 [+14.1, +31.1] on the survivors; the emulation reproduces the real run on items it did not merge (median |emu/real - 1| 1.1 %). GT masks -> SAM 3 masks (oracle names): +1.0 [-2.7, +4.6] pp, not a term of the gap. **No outright bug found**; the two big terms are design assumptions of `run_meal` (a long real scan, no container model). A GT-free dish estimate (non-food points around the food, flat floor) removes about three quarters of the support term (+11.8 -> +2.9 [-2.2, +10.4]) and brings the whole emulated run_meal gap from +22.0 to +13.4 pp (section 4.3b); not applied to `pipeline/foodscan/`.

## 1. The composition (task 1)

Declared order, each rung adds one piece to the previous one:

| rung | what changes | flags / source |
|---|---|---|
| R0 shipped | drifted exported poses, `--volume auto`, constant 0.7 mm shell | `ship_auto_ml` of `posecorr_split_run` |
| R1 + pose refinement | poses replaced before fuse | `foodscan.pose_refine`, kw `{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}` (final setting of POSE_REFINE.md 2026-11-11) |
| R2 + derived shell model | `carve_shell_model_ml` replaces the constant shell (same gate, margin, views) | `--carve-shell-model`; all views: the harness already carves all 24 views stride 1, so `--carve-all-views` is a no-op here; hidden-model `frac` not used (inert on synth) |
| R3 + amodal fill | frozen U-Net ensemble adds the gated hidden columns | `data/amodal_v3/run3b/model.pt` (thr 0.3, kcal 0.8517), class gate skips kinds leaf / topping |
| R4 + sauce thin layer | topping-kind items (`infer_kind(name)`) get V = observed footprint x t | t = 8.189 mm (median over the 40 v3-TRAIN topping-kind items, `synth_hidden/sauce_layer.json`); not wired into `run_meal` |
| R5 (reporting) | R4 estimates, leafy items (GT source `procedural_leaves`) scored vs `volume_envelope_ml` | GT definition question of SYNTH_HIDDEN s.2b |

Item set = the 142 / 175 items of `synth/items.csv`; every item had all rungs (0 dropped). Sanity: R0 here vs the earlier default column of `items.csv` differs by > 0.5 mL on 57 items (max 12 mL) because HEAD now has the deterministic numpy RANSAC plane (earlier rows used Open3D's unseeded one); medians 32.2 vs 32.45 (v4), 30.8 vs 30.7 (v3). Pose error vs GT after rigid alignment (median over scenes): v4 4.20 mm / 1.20 deg -> 0.80 mm / 0.17 deg; v3 4.67 / 1.34 -> 0.76 / 0.19.

### 1a. v4 (50 fresh scenes, 175 items), solid GT as shipped

| rung | n | median APE | median signed | mean APE | p90 | < 5 / 10 / 20 % | d vs R0 [95 % CI] | worse / better | d vs previous [95 % CI] | worse / better |
|---|---|---|---|---|---|---|---|---|---|---|
| R0 shipped | 175 | 32.2 | -18.5 | 113.2 | 113.6 | 11 / 17 / 34 | | | | |
| R1 + pose refinement | 175 | 29.1 | -13.7 | 108.7 | 135.4 | 10 / 22 / 39 | -3.1 [-9.8, +0.5] | 66 / 90 | -3.1 [-9.8, +0.5] | 66 / 90 |
| R2 + shell model | 175 | 25.0 | -7.5 | 119.8 | 151.5 | 9 / 23 / 39 | -7.1 [-12.6, -1.3] | 66 / 105 | -4.1 [-6.3, +2.5] | 61 / 98 |
| R3 + amodal fill | 175 | 24.6 | +4.4 | 120.2 | 206.6 | 14 / 25 / 41 | -7.5 [-14.6, -2.4] | 73 / 101 | -0.4 [-6.0, +1.8] | 57 / 73 |
| R4 + sauce layer | 175 | **23.9** | +2.9 | 117.5 | 182.2 | 14 / 26 / 42 | **-8.3 [-15.1, -3.0]** | 70 / 104 | -0.7 [-2.7, +1.1] | 5 / 9 |
| R5 R4, leafy vs envelope GT (R0 also vs envelope: 30.5) | 175 | **22.6** | -1.1 | 33.8 | 69.8 | 14 / 27 / 45 | -7.8 [-13.6, -2.6] | 65 / 109 | | |
| R4 with the 14 leafy items dropped (R0: 28.2) | 161 | 22.1 | +0.6 | 33.6 | 71.2 | 16 / 28 / 46 | -6.1 [-12.7, -2.7] | 60 / 100 | | |

Mean APE and p90 rise with the rungs because of the 14 leafy items (R4 968 % median against the solid GT: the pipeline measures the envelope, SYNTH_HIDDEN s.2b) and the draped sauces; under the envelope definition the mean is 33.8 and p90 69.8.

### 1b. v3 val+test (142 items). In-sample flags: the amodal model is trained on v3 train and its class gate was chosen on v3 val+test; the sauce t was fitted on v3 train; pose refinement and the shell model were designed on MF3D / NV-3D (v3 is not held out for any component in the strict sense, only for the network weights)

| rung | n | median APE | median signed | mean APE | p90 | < 5 / 10 / 20 % | d vs R0 [95 % CI] | worse / better | d vs previous [95 % CI] | worse / better |
|---|---|---|---|---|---|---|---|---|---|---|
| R0 shipped | 142 | 30.8 | -14.7 | 98.9 | 228.0 | 8 / 23 / 36 | | | | |
| R1 + pose refinement | 142 | 23.7 | -10.1 | 96.0 | 228.0 | 17 / 25 / 46 | -7.1 [-15.2, -0.9] | 52 / 79 | -7.1 [-15.2, -0.9] | 52 / 79 |
| R2 + shell model | 142 | 21.1 | -3.0 | 103.3 | 271.9 | 21 / 32 / 46 | -9.7 [-16.1, -2.0] | 48 / 91 | -2.6 [-5.3, +3.0] | 48 / 78 |
| R3 + amodal fill (in-sample gate) | 142 | 20.0 | +6.0 | 103.8 | 294.2 | 15 / 38 / 50 | -10.8 [-19.6, -1.8] | 53 / 87 | -1.1 [-8.0, +3.2] | 47 / 55 |
| R4 + sauce layer (in-sample t) | 142 | **18.1** | +5.4 | 102.1 | 294.2 | 15 / 40 / 54 | **-12.7 [-21.7, -4.9]** | 50 / 90 | -1.9 [-6.9, +0.0] | 1 / 6 |
| R5 leafy vs envelope (R0 also: 28.6) | 142 | **17.3** | +1.5 | 36.9 | 70.6 | 15 / 42 / 55 | -11.3 [-20.1, -3.9] | 46 / 94 | | |

Pooled (317): 31.8 -> 25.6 -> 24.9 -> 22.6 -> **21.5** (-10.3 [-15.1, -5.3]); envelope GT 28.6 -> **20.2**. The v4 / v3 difference (23.9 vs 18.1) is mostly pose refinement (-3.1 vs -7.1) and the amodal gate / sauce constant being in-sample on v3; v4 shares 7 of its 10 mesh assets with v3 test (SYNTH_HIDDEN s.1), so v4 is object-disjoint from everything fitted but not from everything looked at.

### 1c. Components alone and leave-one-out (diagnostics, not part of the declared chain; median APE, [delta vs R0 / vs R4])

| variant | v4 | v3 | pooled |
|---|---|---|---|
| shipped R0 | 32.2 | 30.8 | 31.8 |
| pose refine alone | 29.1 (-3.1 [-9.8, +0.5]) | 23.7 (-7.1 [-15.2, -0.9]) | 25.6 (-6.2 [-10.5, -1.7]) |
| shell model alone | 28.1 (-4.0 [-9.2, -0.1]) | 26.0 (-4.8 [-9.3, +1.6]) | 27.5 (-4.3 [-7.8, -0.9]) |
| amodal add alone | 27.8 (-4.4 [-10.5, +0.0]) | 21.1 (-9.7 [-14.5, -3.2]) | 24.4 (-7.5 [-11.0, -3.1]) |
| sauce layer alone | 31.8 (-0.3 [-5.4, +1.3]) | 30.4 (-0.4 [-3.7, +1.2]) | 30.9 (-0.9 [-3.6, +0.7]) |
| full stack R4 | 23.9 | 18.1 | 21.5 |
| R4 without refinement | 24.4 (+0.5 [-2.2, +5.5]) | 23.4 (+5.3 [+0.1, +13.0]) | 24.3 (+2.8 [-0.6, +6.6]) |
| R4 without shell model | 21.3 (-2.6 [-6.8, +1.1]) | 17.0 (-1.1 [-5.3, +3.4]) | 19.1 (-2.3 [-5.5, +0.6]) |
| R4 without amodal add | 25.0 (+1.1 [-1.6, +5.3]) | 19.8 (+1.7 [-1.9, +7.9]) | 24.1 (+2.6 [-1.4, +4.8]) |
| R4 without sauce layer | 24.6 (+0.7 [-1.1, +2.7]) | 20.0 (+1.9 [+0.0, +6.9]) | 22.6 (+1.2 [-0.2, +3.3]) |

The single-component v4 numbers reproduce the earlier ones within the RANSAC change (earlier: 29.2 / 28.0 / 28.4 / sauce n/a). The pieces overlap: refinement removes the pose drift that the shell model's margin and the amodal add were partly compensating (pose drift -> inflated sigma_hat -> over-carving -> under-count; SYNTH_HIDDEN s.3c: the add only helps while the base is biased low). Signed bias after R3 is +4.4 (v4) / +6.0 (v3): the stack has moved from under- to slight over-count, which is why the median stops falling. Which single piece to drop is not decidable on this data (every leave-one-out CI includes 0 except refinement on v3).

## 2. Subsets at the final rung (task 2)

Median APE of R4 (solid GT = shipped definition) and, in the last data column, the same estimates with leafy items scored against the envelope GT (R5 definition; only the leaf row and subsets containing leaves change). Subsets overlap except the cause groups, which are exclusive first-match (leafy, draped, buried, thin, rest; `synth_hidden_breakdown.py` definitions). "Terciles" are pooled GT-volume terciles (<= 17.7 mL, <= 94.4 mL, larger). Full per-set tables (v4, v3, pooled) are in `synth_stack/tables.md`.

v4 (50 fresh scenes):

| subset | n | R0 median APE | R4 median APE (solid GT) | R4 signed | R4 < 5 / 10 / 20 % | R4 median APE, leafy vs envelope GT | median < 5 % ? | < 10 % ? |
|---|---|---|---|---|---|---|---|---|
| all | 175 | 32.2 | 23.9 | +2.9 | 14 / 26 / 42 | 22.6 | no | no |
| isolated | 77 | 20.0 | 19.6 | +12.4 | 18 / 34 / 51 | 16.5 | no | no |
| stacked (>= 10 % footprint under a neighbour) | 98 | 41.4 | 27.6 | -5.4 | 11 / 19 / 36 | 27.2 | no | no |
| rigid (nv3d meshes) | 75 | 26.2 | 24.9 | +1.3 | 8 / 20 / 37 | 24.9 | no | no |
| soft / pile (procedural pieces) | 67 | 26.2 | 12.4 | -1.1 | 27 / 43 / 64 | 12.4 | no | no |
| leaf | 14 | 671.1 | 968.8 | +968.8 | 0 / 0 / 0 | 39.8 | no | no |
| topping / sauce | 19 | 60.7 | 50.4 | +24.2 | 5 / 5 / 16 | 50.4 | no | no |
| in a bowl | 80 | 39.2 | 26.3 | -4.9 | 11 / 21 / 36 | 25.9 | no | no |
| on a plate | 95 | 26.2 | 22.4 | +7.6 | 17 / 29 / 47 | 19.6 | no | no |
| size small (<= 17.7 mL) | 71 | 60.7 | 49.3 | +30.3 | 4 / 10 / 15 | 37.7 | no | no |
| size mid | 50 | 22.7 | 16.4 | +7.0 | 18 / 28 / 56 | 16.4 | no | no |
| size large | 54 | 22.1 | 11.2 | -8.5 | 24 / 44 / 65 | 11.2 | no | no |
| non-leaf | 161 | 28.2 | 22.1 | +0.6 | 16 / 28 / 46 | 22.1 | no | no |
| cause: draped (>= 50 % of column is a neighbour) | 37 | 62.6 | 34.1 | -9.3 | 3 / 11 / 19 | 34.1 | no | no |
| cause: buried (>= 25 % hidden) | 39 | 43.8 | 27.4 | -12.1 | 13 / 21 / 41 | 27.4 | no | no |
| cause: thin (< 5 mm) | 4 | 25.8 | 42.4 | +42.4 | 0 / 25 / 25 | 42.4 | no | no |
| **"rest": thick, mostly visible (the 81-item subset)** | 81 | 13.4 | **14.4** | +5.6 | 23 / 40 / 62 | 14.4 | no | no |

Pooled 317 (v3 in-sample parts): all 21.5 (envelope 20.2); isolated 16.9; stacked 25.2; rigid 22.2; soft / pile 12.3; topping / sauce 42.5; leaf 815 (envelope 33.4); bowl 25.5; plate 19.7; size large **9.6**; draped 43.1; buried 24.6; "rest" 154 items 10.9 (all-oracle 9.2). v3 alone: "rest" 8.3 and size large 7.0, both in-sample for the add and the sauce constant.

**For which subsets is the median under 5 %? None, on any of v4 / v3 / pooled, with or without the envelope definition. Under 10 %: only v3 "rest" (73 items, 8.3 %) and size-large items (v3 7.0 %, pooled 9.6 %; v4 11.2 %, so not on the fresh scenes).** The "thick, mostly visible" subset, whose all-oracle value is 8.6 % (v4), is at 14.4 % after the whole stack and was 13.4 % before it: the stack does nothing for the items that are already visible. Its signed error is +5.6 %, the geometric floor of the carved hull (SYNTH_HIDDEN s.2), not an estimation problem the stack addresses.

## 3. What the remaining error is made of at the final rung (task 4, per cause, as SYNTH_HIDDEN s.2 but for R4)

Median APE (signed for R4); oracle columns are the earlier items.csv rows on the same items (GT poses + clean depth with shell 0; the same plus the gated learned add and the sauce layer; ALL oracles = + GT hidden volume restored).

| cause | v4 n | R0 | R4 / signed | GT poses + clean | + add + sauce layer | ALL oracles | pooled n | pooled R0 | pooled R4 / signed | pooled ALL |
|---|---|---|---|---|---|---|---|---|---|---|
| leafy greens | 14 | 671 | 969 / +969 | 684 | 684 | 684 | 27 | 572 | 816 / +816 | 672 |
| draped (sauces, curry, cheese over another item) | 37 | 62.6 | 34.1 / -9.3 | 48.7 | 37.3 | 90.7 | 58 | 71.6 | 43.1 / -5.4 | 94.5 |
| buried (>= 25 % hidden) | 39 | 43.8 | 27.4 / -12.1 | 26.2 | 23.8 | 13.0 | 72 | 42.6 | 24.6 / -10.0 | 14.4 |
| thin film | 4 | 25.8 | 42.4 / +42.4 | 18.0 | 55.5 | 26.9 | 6 | 41.1 | 26.9 / +26.9 | 26.9 |
| rest (thick, mostly visible) | 81 | 13.4 | 14.4 / +5.6 | 9.0 | 11.1 | 8.6 | 154 | 14.8 | 10.9 / +5.0 | 9.2 |
| all items | 175 | 32.2 | 23.9 / +2.9 | 20.2 | 20.8 | 15.4 | 317 | 31.8 | 21.5 / +4.5 | 15.3 |

Headroom: the median APE of R4 if one group were estimated perfectly (estimate := GT; pooled / v4): leafy (definition) 15.6 / 19.7; draped 12.1 / 14.1; buried 10.6 / 14.7; all topping / sauce items 16.5 / 19.2; thin films 21.1 / 23.0. The remaining error is therefore carried by the three groups together, roughly equally: no single fix gets near 5 %.

What is left, in order of what each would buy (all numbers from the rows above and from the earlier oracle ladder, pooled median APE; "buys" = median-APE reduction from the 21.5 of R4):

* **Hidden volume / buried items (72 items, 24.6 % at R4, -10 % signed): per-class amodal completion.** The oracle restore of the GT stacked cells takes the pooled median from 20.0 (GT poses + clean + add + sauce) to 15.3 (ALL oracles): about 5 pp, and the buried group to 14.4 %. The learned add took about 2 pp here and is not significant on v4 (-0.4 [-6.0, +1.8] after refinement). The unobservable share alone is 10.7 % median (non-leaf), so the ceiling of any visible-surface estimator is about 11 %.
* **Draped sauces (58 items, 43.1 %): a lower boundary no view sees, i.e. a segmentation of sauce as a layer over the neighbour (neighbour top = sauce bottom).** Perfect draped items would move the pooled median 21.5 -> 12.1 (the largest single headroom of the three). The hand-fitted thin-layer rule moved the median only -0.7 [-2.7, +1.1] (v4) / -1.9 (v3, in-sample) because it touches 14 + 7 items and the footprint is still the pipeline's mask; the topping group is still at 42.5 % pooled (50.4 % v4). The ALL-oracle restore makes draped items worse (94 %), as it adds the neighbour under them.
* **Leafy greens (27 items): a definition, not a capability.** Scoring against the generator envelope instead of the 0.6 mm cloth-sheet solid takes the leafy median from 816 % to 33 % and the pooled median 21.5 -> 20.2 (v4 23.9 -> 22.6); mean APE 110.6 -> 35.2.
* **Pose drift: already harvested.** GT poses + clean depth + add + sauce is 20.0 pooled against 21.5 at R4, so at most 1.5 pp is left; refinement leaves 0.8 mm / 0.17 deg (v4) against 4.2 mm / 1.2 deg exported.
* **The hull / carve floor on visible items (154 "rest" items, 10.9 % pooled, +5 % signed; oracle 9.2 %):** reached only by capture geometry, i.e. low-elevation views (all views here are at 30-50 degrees plus two overhead; the ideal hull floor is +5.7 % with those views and +3.0 % with 100 views over a hemisphere, as quoted in CARVE_FIXES.md from `README.md` s.2 for MF3D, not re-checked here) or a per-cell top-and-bottom column model (perfect 2 mm column model: 10.0 % overall, 7.3 % rigid, 8.6 % isolated). The synth cameras are fixed, so low elevation cannot be measured on this benchmark; the numbers above are the only estimate of its value (UNVERIFIED for synth).

**Verdict.**

(a) Best achievable median APE on v4 with everything on, shipped GT definition: **23.9 %** (95 % CI of the change from the shipped 32.2: -8.3 [-15.1, -3.0]); 21.3 % for the post-hoc leave-one-out without the shell model, not adopted (selected on v4, CI includes 0). (b) with leafy scored against the envelope: **22.6 %**. v3 val+test (in-sample): 18.1 / 17.3. Under 5 %: the all-item median cannot reach it on this benchmark by any estimator that sees only the visible surface: the all-oracle point is 15.3 %, the perfect column model 10.0 %, and the unobservable share of the volume alone has median 10.7 %. No subset is under 5 % either (section 2). 5 % belongs to isolated single objects (MF3D / NV-3D clean 4.1-4.9 %, 2.0-3.2 % with the hull-excess constant).

The honest reportable claim: "On the NVSynth-style plated synthetic benchmark, in the error-budget harness (ground-truth masks, dish geometry and 24 views), the opt-in stack (pose refinement, derived shell model, learned amodal add, sauce layer) lowers the median volume error of 175 fresh items from 32 % to 24 % (22.6 % if leafy greens are scored against their envelope), paired CI of the change [-15, -3] pp; soft and large items are at 11-12 %; the floor with every oracle is 15 %." The same scans through the real `run_meal` are at 55.8 % (section 4); no synth number here is a `run_meal` number and the stack was not evaluated through `run_meal` on this benchmark (UNVERIFIED).

## 4. Harness vs `run_meal`: where 27 % becomes 56 % (task 3)

Code paths diffed: harness = `eval/posecorr_split_run.run_scene` -> `eval/sam3d_synth_prep.gt_run` + `shipped`; `run_meal` = `foodscan/run_meal.py::_run` (HEAD, no container, GT masks as `--masks`, oracle names). `eval/synthstack_gap.py` is a lean copy of the run_meal volume path with the harness settings as knobs; its V0 reproduces the stack run's R0 on 323 of 323 items to 0.0000 mL, and its last cumulative row is validated against the real run below. Differences found, and what each costs:

| # | harness | `run_meal` | where | swapped alone? |
|---|---|---|---|---|
| 1 | fuse all 24 views, confidence >= 1 | `fuse(scan, voxel, stride=2)`, default confidence >= 2 (`CONF_HIGH`) | `run_meal.py` `fuse(scan, voxel=voxel, stride=2)` vs `gt_run` `stride=1, min_conf=1` | yes (V1) |
| 2 | carve views stride 1, conf >= 1 | `depth_views(scan, stride=carve_view_stride)` = 2, conf >= 2 at HEAD | `run_meal.py:137` | yes (V2) |
| 3 | GT dish top envelope (GT dish points, ICP-registered by GT), carve plane lowered to the dish height under each item | no container: support = fitted table plane, carve plane = table plane (dish counted as food volume) | `gt_run` / `sam3d_synth_prep.gt_support` vs `run_meal.py` `above = points_above_plane(...)` | yes (V3) |
| 4 | carve gate per item at the item centre | one scan-level gate at the food centre (`regate`) | `run_meal.py` `regate` | yes (V4) |
| 5 | GT instance masks (no container class) | GT masks in the RM0 run; SAM 3 masks in the mask swap | | yes, section 4.3 (+1.0 pp, ns) |
| 6 | items = lift ids, no merge | `merge_contiguous` joins touching same-name instances (several carrots, sour-cream blobs) into one item | `run_meal.py` `MERGE_ITEMS` | not a volume term: changes the item definition (31 of 317 items disappear into a neighbour) |
| 7 | harness `shipped` passes `kind=None`; run_meal passes the mask meta kind | same name rule | `item_volume_result` | no effect on `volume_ml` (kind only feeds mass) |
| 8 | plane RANSAC, up hint, labels (`lift_for_meal`, `repair=True`, `weighting="cos"`), `crop_radius` 3 mm, 50-point item filter | identical | | none |

### 4.1 GT masks, one swap at a time (items present in every row; V0 = harness default)

| row | v4 median APE / signed (n = 152) | change [95 % CI] | v3 (n = 128) | change | pooled (n = 280) | change |
|---|---|---|---|---|---|---|
| V0 harness default | 27.6 / -13.2 | | 28.6 / -13.5 | | 27.8 / -13.3 | |
| swap 1: fuse stride 2, conf >= 2 | 40.0 / -25.7 | +12.4 [+6.0, +20.6] | 41.4 / -28.2 | +12.8 [+2.3, +30.5] | 40.7 / -27.1 | +12.9 [+6.9, +21.0] |
| swap 2: carve views stride 2, conf >= 2 | 26.2 / -6.8 | -1.4 [-6.2, +3.0] | 26.4 / -4.6 | -2.2 [-9.2, +5.1] | 26.2 / -5.5 | -1.6 [-5.9, +2.1] |
| swap 3: GT dish support -> table plane | 39.1 / +29.6 | +11.5 [+3.6, +22.4] | 43.6 / +36.5 | +15.0 [+3.3, +26.1] | 39.6 / +33.5 | +11.8 [+6.0, +20.4] |
| swap 4: food-centred scene gate | 27.6 / -13.2 | 0.0 [0.0, 0.0] | 28.6 / -13.5 | 0.0 | 27.8 / -13.3 | 0.0 |
| cumulative: 1 + 2 | 36.5 / -17.4 | +8.9 [+0.7, +18.0] | 31.1 / -19.0 | +2.5 [-4.9, +23.0] | 35.7 / -18.2 | +7.9 [+1.2, +16.2] |
| cumulative: + 3 (table plane) | 45.9 / +20.5 | +18.3 [+8.6, +28.7] | 61.6 / +29.6 | +33.0 [+14.3, +46.1] | 50.1 / +25.7 | +22.2 [+14.1, +31.1] |
| cumulative: + 4 (= emulated run_meal) | 45.9 / +20.5 | +18.3 | 61.6 / +29.6 | +33.0 | 50.1 / +25.7 | +22.2 [+14.1, +31.1] |

The harness medians here (27.8 pooled) are lower than the 31.8 of section 1 because stride-2 / conf-2 fusion drops the smallest items (19 of 317 lost at V0, 32 lost with run_meal's fuse: under 50 points) and the block keeps only items present in all rows; the swaps are paired on the same items. The effects are not additive (12.9 + 11.8 = 24.7 vs 22.2 together) and the sign structure is informative: swap 1 turns the harness from under- to a larger under-count (signed -13 -> -27: too few views at conf >= 2 to see the surface), swap 3 flips it to over-count (+34: the dish is carved as food).

### 4.2 Validation against the real run

Real `run_meal` RM0 (GT masks, no container, HEAD defaults) pooled on the same scans: median APE 55.8 (n = 269 items matched by lift id), against the emulation C4 52.6 on the same items. Restricting to items run_meal did not merge (point count within 3 %): emulation 55.4 vs real 55.2 median APE, signed +33.2 vs +34.0, median |emu / real - 1| = 1.08 %, p90 6.6 %, 49 % of items within 1 %. So the four swaps (and not a fifth hidden term) account for the gap on unmerged items; the residual difference is item merging (a merged item is the sum of several GT instances, so its APE against one instance is not comparable; this is a benchmark-definition artefact, not a pipeline error). Whole-set numbers of the earlier report (RM0 56.2, harness fuse-only +17.9 vs the harness default) agree in size with the +22.2 here.

### 4.3 GT masks -> SAM 3 pipeline masks

SAM 3 (`foodscan.segment`, image mode, covote linker, prompts = the scene's oracle item names; GPU jobs 32918016 v3, 32918992 v4) replaces the GT masks; real `run_meal` is run on them, and the lean harness is run on the same masks (`masks_sam`). SAM ids are not GT ids: each SAM item is matched to a GT item by the majority GT surface label of its points (within 4 mm), several SAM items on one GT item are summed, GT items with no SAM item are lost. Items of the 317 with no matching pipeline item: 41 with harness settings (19 without SAM), 45 with run_meal settings (32 without SAM): SAM misses or merges 22 (harness settings) / 13 (run_meal settings) more items than the GT masks. Median APE of the matched items:

| row | v4 (n = 141) | v3 (n = 123) | pooled (n = 264) |
|---|---|---|---|
| V0 harness, GT masks | 26.5 / -13.0 | 28.6 / -13.8 | 27.4 / -13.2 |
| harness settings, SAM masks | 25.4 / -12.0, change -1.0 [-6.7, +3.1] | 31.4 / -14.2, +2.8 [-2.0, +9.1] | 28.4 / -12.5, **+1.0 [-2.7, +4.6]** |
| run_meal settings (emulated), GT masks | 45.5 / +18.5, +19.0 [+9.9, +27.8] | 55.1 / +29.0, +26.5 [+12.9, +45.5] | 49.2 / +24.6, +21.8 [+14.3, +29.7] |
| run_meal settings (emulated), SAM masks | 46.8 / +15.0, +20.3 [+9.2, +28.4] | 64.9 / +32.3, +36.3 [+17.8, +47.8] | 51.4 / +22.4, **+24.0 [+17.1, +33.1]** |

(median APE / median signed; change vs the harness default on the same items.) **Swapping GT masks for SAM 3 masks costs +1.0 pp [-2.7, +4.6] under the harness's own settings and +2.2 pp more under run_meal's settings (49.2 -> 51.4); it is not significant in either case.** The mask quality is therefore not a term of the gap (with oracle names; with VLM names it would be larger, not measured). Check that the emulation is the real thing with SAM masks too: per-scene sum of item volumes, emulation / real `run_meal` with SAM masks: median 0.996 (v3), 0.994 (v4), p10-p90 0.91-1.03 (the per-item comparison is not possible because the real run's ids are SAM ids after merging). The real `run_meal` scene totals are 1.50 (v3) / 1.28 (v4) times the GT food volume (median): the dish counted as food.

### 4.3b A GT-free dish support estimate (tested, cheap, opt-in only in my copy)

Swap 3 is the only oracle with a cheap, general counter-move, so I tested one: `synthstack_gap.dish_support` = a support height field built from the fused cloud alone, with no mask class and no template: the dish is every fused point that is above the table (2-150 mm), not labelled food, and within 14 cm of the food centroid; the support is that visible top envelope (2 mm cells) where seen and, inside the dish footprint (95th percentile radius about the bbox centre), the 10th percentile of the visible dish heights as a flat floor under the food. Two a priori constants (14 cm, 10th percentile), not fitted, not tuned; one earlier version that used a container class (label 254) was a no-op because neither the GT masks nor the SAM 3 output carry a container class (the lift has labels 0-5 only), so it was replaced once by this version before looking at any outcome of it other than "identical to the table plane". Results (items present in every row; V3 = table plane, V6 = estimated dish, C3 / C5 = the same with run_meal's fuse / carve settings; median APE / signed, change vs the harness default):

| row | v4 (n = 152) | v3 (n = 127) | pooled (n = 279) |
|---|---|---|---|
| V0 harness (GT dish) | 27.6 / -13.2 | 28.6 / -13.8 | 27.8 / -13.3 |
| V3 table plane | 39.1 / +29.6, +11.5 [+3.6, +22.4] | 43.5 / +36.4, +15.0 [+3.2, +26.0] | 39.5 / +33.4, +11.8 [+6.1, +20.3] |
| **V6 estimated dish** | 35.3 / -6.0, +7.8 [-2.0, +13.1] | 29.6 / +10.9, +1.1 [-7.7, +10.4] | 30.7 / -1.1, **+2.9 [-2.2, +10.4]** |
| C3 run_meal settings + table | 45.9 / +20.5, +18.3 [+8.6, +28.7] | 61.4 / +29.0, +32.8 [+13.9, +45.8] | 49.7 / +25.5, +22.0 [+14.1, +31.0] |
| **C5 run_meal settings + estimated dish** | 40.0 / -9.4, +12.4 [+3.7, +21.5] | 42.5 / -13.1, +14.0 [+0.2, +33.5] | 41.1 / -11.6, **+13.4 [+5.5, +22.0]** |

The estimate removes about three quarters of the support term under harness settings (+11.8 -> +2.9, the remainder is not distinguishable from 0) and about 40 % of the whole run_meal gap (+22.0 -> +13.4) with run_meal's fuse settings. Caveats: synth scenes have an empty table around one dish (a real table with cups or a second plate within 14 cm would be counted as dish); a flat floor under the food is wrong for bowls (the bias is visible as the sign change on v4, -6 %); both sets are the same generator that I also used for everything else. Not wired into `pipeline/foodscan/` (not mine); a patch would be a `Support.from_points` built from those points plus the plane-closing path (as the container path does), UNVERIFIED on real scans.

### 4.4 Is any of it a bug?

No outright bug (no wrong call, units or missing step) was found in the path diff. What the diff shows instead:

1. Without `--container`, `run_meal` uses the fitted table plane as support and carves against it, so on a plated meal the dish height is counted as food (+34 % signed, +11.8 [+6.0, +20.4] pp). Its lift has no container class in practice (labels 254 / 253 are zeroed after `lift_for_meal` in `run_meal.py`, and neither the GT masks nor SAM 3 produce them here), so there is no dish information in the run unless a template is given. Section 4.3b tests a template-free estimate from the fused cloud; it recovers about three quarters of this term on synth. Proposal only (no diff, UNVERIFIED on real scans, clutter and bowls are the risks): when no container template is passed, build `Support.from_points` from the above-table non-food points near the food footprint (flat floor at their 10th percentile under the food), use it for `points_above`, the prism volume and the carve plane exactly as the harness does with `gt_support`. This is a modelling change to `run_meal`, not an outright bug, so it was not patched.
2. `fuse(stride=2, min_conf=2)` and `depth_views(stride=2, min_conf=2)` are fixed constants for 100+ frame scans; on a 24-view scan they discard half the views and every confidence-1 pixel (+12.9 pp). One-line proposal (not applied, `pipeline/foodscan/` is not mine): choose the stride from the frame count (`stride = 1 if len(scan.frames) < 40 else 2`) and pass `min_conf=1` for scans with fewer than ~40 good frames. The real iPad scans of this project have 100-300 frames, so this term is a benchmark property, not a deployed-pipeline cost; it should not be read as a measure of real-scan accuracy.
3. The scene-level food-centred gate and the 2-vs-1 carve stride are neutral here (0.0, -1.6 [-5.9, +2.1]).

## 5. Not done, caveats, reproduce

* Not done: the stack (refinement, shell model, amodal add, sauce layer) was not run through the real `run_meal` or on top of the estimated dish support (only the harness; the combination of the estimated dish with the stack is UNVERIFIED); no v4 "novel" scenes; low-elevation capture is not testable on this camera set; the per-item SAM comparison uses the emulation, the real `run_meal` with SAM masks only as a per-scene volume-total check; VLM names instead of oracle names were not tested; the dish estimate was tested only with GT or SAM item masks on clutter-free synth tables.
* Caveats: v3 results are in-sample for the amodal gate and the sauce constant (and designed-on for refinement and shell model); v4 shares 7 of 10 assets with v3 test; all synth numbers carry the harness oracles; the leave-one-out and component rows are post-hoc diagnostics; `R5` is reporting only; one run per rung (deterministic since the numpy RANSAC); bootstrap resamples scenes (50 per set).
* Jobs (cluster `$PROJ/resume_synthstack/`): smoke 32917144; stack rows 32917333 (drift v3), 32917334 (refine v3), 32917335 (drift v4), 32917336 (refine v4); gap variants 32917723 (v3), 32917724 (v4) (a first launch 32917628 / 32917631 was cancelled before writing anything and re-run after adding the `gt_id` matching field); real RM0 32917629 (v3), 32917632 (v4); SAM 3 masks 32918016 (v3), 32918992 (v4) (earlier submissions 32917378 smoke, 32917627 / 32917630 / 32918017 / 32918943 cancelled while pending); mask-swap gap jobs 32919446 (v3), 32920613 (v4); dish-estimate variants 32919666 / 32919676 (container-class version, no-op, discarded) and 32920030 / 32920031 (final).
* Files: `pipeline/eval/synthstack_{run,collect,report,gap,gap_collect,gap_report,sam}.py`, `scripts/bouchet/synthstack_{run,rm,sam,smoke}.sbatch`, `results/error_budget/synth_stack/{DECLARED.txt,tables.md,gap_tables.md,rows/}`. Reproduce: `sbatch --array=0-9 --export=ALL,DS=v4,COND=refine,NSHARDS=10 scripts/bouchet/synthstack_run.sbatch` (and `drift`, `v3`), `python -m eval.synthstack_collect`, then `cd pipeline; python -m eval.synthstack_report ../results/error_budget/synth_stack/rows ../results/error_budget/synth_stack/tables.md`.
