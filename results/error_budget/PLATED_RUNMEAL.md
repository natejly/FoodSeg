# Plated scenes through the real `run_meal`: attribution of the harness gap, two fixes, held-out check

Scope: synth v3 val+test (50 scenes, 142 items; development set) and v4 (50 scenes, 175 items). No-flag `run_meal`, GT instance masks, oracle names, poses `arkit`. APE = |est/GT - 1|; CIs are paired bootstrap over scenes (10000, seed 0) of the change in median APE (pp). "Matched" = GT items that have a pipeline item with that id (items present in every compared column unless stated). Cluster copies in `$PROJ/resume_plated/` (`code_base` = HEAD 5429157b, `code_attr` = attribution copy with oracle hooks, `code_final` = HEAD + my files only, so other agents' uncommitted edits to `pose_refine.py` / `density_table.py` are not in any number). Tables are produced by `pipeline/eval/plated_report.py` and `final_stats.py`; the driver is `pipeline/eval/plated_attr_run.py`.

**v4 caveat:** v4 was used in earlier gap diagnostics (SYNTH_STACK.md section 4) and shares assets with v3 test, so it is not pristine held-out. It was run once with the frozen code below; nothing was fitted on it, and I looked at it only in aggregate for baseline reproduction before freezing.

## 0. Answer

1. Baseline reproduces item for item (0.0 pp difference, same JSONs): v3 R2 36.7 % median APE (135 matched, 37.0 on the 130 matched in all rungs), v4 R2 45.8 % (162 matched; 44.6 on 154 in all rungs).
2. The 20-point gap is mostly one term: **the dish**. Giving `run_meal` the GT dish support moves bowls 62.2 -> 26.0 % (-36.2 pp [-57.1, -15.5]) and the scene total error 45.1 -> 13.7 % (-31.4 [-51.0, -21.0]). All other single substitutions are within noise (section 1). All harness values together: 36.7 -> 16.3 % (-20.4 [-41.1, -8.0]).
3. Fix: a **surface-of-revolution dish model for bowls** (`dish_surface.revolution_surface`), plus a **5 mm dish-floor prior** on the existing plate surface, plus an **opt-in sauce thin layer**. Final no-flag `run_meal`: **v3 (dev) 36.7 -> 23.8 %** (-12.9 [-34.0, -2.4]), scene total 45.1 -> 16.1 %; **v4 (one shot) 45.4 -> 39.3 %** on 161 matched items (-6.1 [-17.8, -0.4]), scene total 23.2 -> 19.1 % (-4.1 [-18.4, +1.1]). The v4 gain is much smaller than the v3 gain (plates and stacked items did not move).
4. Regression guard: unchanged on NV-3D clean / drifted dev half / MF3D drifted / 5 mm, but **+0.4 pp on MF3D (all 290 scans, 14 worse / 7 better, CI [-0.02, +1.05]) and +0.3..+0.5 on the analytic shapes** (CIs include 0): the bowl model fires on MF3D scans that sit in bowls with only the prior profile (28 of 299) and on one NV-3D hamburger. A one-line guard (`REV_NEED_WALL`, default OFF, i.e. not in the v4 run) removes it (section 5). Not significant, but I did not change the default after the v4 run.

## 1. Attribution on v3 (substitutions INTO a copy of `run_meal`, one at a time)

Hooks live only in `$PROJ/resume_plated/code_attr/pipeline/foodscan/run_meal.py` (env `ATTR`; source copy `scratch/run_meal_attr.py`), not in the repo. Baseline B = committed `run_meal`. 134 items matched in every row; 50 scenes. Median APE %, change vs B [95 % CI, scene-clustered].

| # | substitution (harness value given to run_meal) | median APE | signed | change vs B | scene total APE (change) |
|---|---|---|---|---|---|
| B | committed no-flag | 35.9 | +0.2 | | 45.1 |
| a | GT dish support (ICP-registered top envelope; prism, footprint, carve plane at dish height) | 27.1 | -9.8 | -8.8 [-28.9, +2.1] | 13.7 (-31.4 [-51.0, -21.0]) |
| b1 | no `merge_contiguous` | 31.9 | -2.0 | -4.0 [-13.8, +1.9] | 45.1 (0.0) |
| b2 | per-point GT labels (nearest GT surface point <= 4 mm), no merge | 38.9 | -2.5 | +3.0 [-9.3, +14.6] | 45.6 (+0.5 [-14.0, +6.1]) |
| c | sauce thin layer V = a_obs x 8.189 mm (topping kind) | 31.9 | -1.8 | -4.0 [-13.0, +0.2] | 45.1 (0.0) |
| d | amodal fill (frozen U-Net, existing `--amodal-fill`) | 38.1 | +8.4 | +2.2 [-11.4, +9.5] | 40.1 (-5.0 [-17.5, +7.7]) |
| e | fuse + carve views at confidence >= 1 (harness) | 33.3 | +4.9 | -2.6 [-15.8, +6.7] | 36.8 (-8.3 [-21.7, +0.4]) |
| f | no hidden-volume `frac` model (harness has none) | 36.5 | +7.6 | +0.6 [-4.9, +6.8] | 50.3 (+5.2 [-4.5, +7.2]) |
| a+b1 | GT dish + no merge | 25.7 | -11.0 | -11.0 [-31.0, +1.1] (135 items) | |
| a+b2 | GT dish + GT labels | 26.9 | -14.5 | -9.8 [-30.8, +3.3] | |
| all | a + b1 + c + d + e + f | **16.3** | +5.8 | **-20.4 [-41.1, -8.0]** | 10.6 (-34.2) |
| all (GT labels) | a + b2 + c + d + e + f | 18.8 | +4.6 | -17.9 [-39.8, -3.5] | 11.0 |

(e) the view policy already makes stride 1 on these scans; the item gate (carve gate per item vs food-centred) was not re-run: 0.0 pp in SYNTH_STACK 4.1. (f) "anything else": the code-path diff against the harness leaves only e, f, plus that the harness has no container class and 14 more views of nothing; no further difference was found. Subsets, B -> a: bowls 62.2 -> 26.0, plates 24.0 -> 27.4 (GT dish does not help plates: median signed -10.9 with GT dish; the estimated dish was already as good), isolated 58.2 -> 18.5, stacked 28.5 -> 38.4 (worse, signed -28.8), size large 43.1 -> 16.5. The terms do not add: a alone is -8.8 on the item median because the table-plane over-count in B had been cancelling an under-count from other terms (signed +0.2 -> -9.8); only after the dish is fixed do d, e, f, c show (all: -9.4 further).

Unmatched items (B, v3, 142 GT items): **7 not matched**: 6 merged into a neighbour by `merge_contiguous` (median GT volume 33.8 mL; same-name touching instances), 1 dropped for fewer than `min_item_points` = 50 points above the support (48.4 mL); 0 labelled clutter/container, 0 with no lifted points. v4 (final code): 14 not matched = 11 merged (median 11.2 mL), 3 dropped (21.3 mL). The merge is a deliberate item-definition rule and does not change a scene's total (b1: scene total 0.0 pp); I did not change it.

## 2. Fixes

| # | change | where | constants (what they were set on) |
|---|---|---|---|
| 1 | Bowl as surface of revolution: rim ring (dish points within 4 mm of the 95th percentile height) -> circle (centre, rim radius, rim height H); wall points between the food edge and the rim, binned by radius (3 mm, 70th percentile of height) -> z(r) = f + (H - f)(r/R)^q with f in [3, 12] mm and q in [1, 8] by least squares; default f = 6 mm, q = 3 when fewer than 100 wall points; used as the curved support (prism, footprint, carve floor) | `foodscan/dish_surface.py:131-205` (`revolution_surface`, `dish_surface(..., revolution=True)` `:96`), `foodscan/run_meal.py:371-378,396` (`dcurved`) | a priori: rim band 4 mm, rim radius 40-160 mm, circle MAD <= 5 mm, arc >= 8 of 12 sectors, wall gap 2 mm, prior f 6 mm / q 3. Set on synth v3 (dev; offline against GT support under the items): `REV_BOWL_H` = 30 mm (plate rims <= 28 mm, bowl rims >= 35 mm), `REV_ENV_PCT` = 70 (30 / 50 / 70 -> median support error 2.8 / 2.3 / 1.8 mm; band fit before: 9.4 mm and falling back on half the bowls). |
| 2 | Dish floor prior: the polynomial dish surface is clipped at >= 5 mm (a dish is never below its base thickness) | `dish_surface.py:31` (`DISH_MIN_M`), `:92` | 5 mm = middle of the measured plate floor 4-6 mm (generator constants measured on Nutrition5k / MetaFood3D plates). v3 plate support error 3.8 mm -> 1.6 mm (clip 3 / 4 / 5 / 6 / 7 mm: 2.8 / 2.2 / 1.6 / 1.5 / 1.4). 5 is not the optimum. |
| 3 | Sauce thin layer, **opt-in** `sauce_layer_mm` / `--sauce-layer-mm T`: topping-kind items get volume_ml = min(estimate, footprint_cm2 x T); mass is not touched. Kind = `density_table.infer_kind(name)` (already computed per item; in a real run the name comes from the naming stage / VLM) | `run_meal.py:126,418-423`, flag in `main` | T = 8.189 mm fitted by another agent on 40 v3-train sauces (`synth_hidden/sauce_layer.json`; v3 val+test and v4 not used for it). Not validated on real sauces. No topping-kind item exists in MF3D / NV-3D / the real scans, so it cannot change those. Not default: n = 9 / 18 items, CI includes 0 on the all-item median. |
| 4 | `fill_ratio` per item (carve `hull_feat.fullness`, a packing cue for the mass stage) exposed read-only; no volume depends on it | `run_meal.py` (carve_diag loop) | none. Added after the frozen runs; suite green, no volume path touched |
| 5 | `REV_NEED_WALL` (default False) | `dish_surface.py` | see section 5 |

Tests: `pipeline/tests/test_view_policy_dish.py` (revolution bowl recovers the floor under the food within 3 mm, declines plates and a bare table, dish floor never below 5 mm; the old bowl test now passes `revolution=False`).

## 3. Synth v3 (dev) and v4 (one shot), final code

Rungs: R0 previous default, R1 view policy, R1b + refine + ring support, R2 = final no-flag (these four use `--dish-surface off` or the unchanged path, so R0-R1b equal FINAL_DEFAULTS), R2s = R2 + `--sauce-layer-mm 8.189` (opt-in), R3 = R2 + `--amodal-fill` (opt-in). Same matched-item convention as FINAL_DEFAULTS section 8 (items matched in all of R0-R3).

| set | R0 | R1 | R1b | **R2 (final)** | R3 (+amodal) | n |
|---|---|---|---|---|---|---|
| v3 all, median APE / signed | 64.9 / +30.2 | 47.6 / +36.4 | 42.2 / +23.1 | **22.9 / -9.4** | 18.7 / -0.1 | 130 |
| v4 all | 52.8 / +26.2 | 48.4 / +31.8 | 46.2 / +11.0 | **37.1 / -11.6** | 27.6 / -0.5 | 153 |

(v4 R0-R2 here are over 153 items matched in all rungs including R2/R3 of the new code; the committed baseline was 44.6 on 154.)

Subsets, median APE (R2 final vs baseline B on the items matched in B, R2, R2s, R3):

| subset | v3 n | v3 B | v3 R2 | v3 R2s | v3 R3 | v4 n | v4 B | v4 R2 | v4 R2s | v4 R3 |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 135 | 36.7 | 23.8 | 23.7 | 19.0 | 161 | 45.4 | 39.3 | 33.8 | 28.8 |
| isolated | 67 | 58.6 | 18.2 | 18.2 | 16.2 | 76 | 43.5 | 22.0 | 19.5 | 25.1 |
| stacked | 68 | 28.5 | 28.8 | 28.5 | 21.7 | 85 | 47.3 | 47.2 | 47.8 | 31.0 |
| rigid | 43 | 21.2 | 21.6 | 21.6 | 16.3 | 64 | 32.4 | 25.7 | 25.7 | 28.0 |
| soft/pile | 69 | 34.9 | 16.3 | 17.3 | 13.5 | 65 | 34.0 | 26.1 | 26.9 | 16.3 |
| leaf (GT-definition issue, out of scope) | 13 | 865.6 | 639.3 | 639.3 | 639.3 | 14 | 1055 | 893 | 893 | 893 |
| topping/sauce | 9 | 78.4 | 65.5 | 47.8 | 65.5 | 18 | 87.1 | 86.6 | 62.5 | 79.2 |
| bowl | 50 | 62.7 | 20.3 | 20.3 | 16.2 | 75 | 47.5 | 36.7 | 37.1 | 27.6 |
| plate | 78-84 | 24.0 | 24.6 | 24.2 | 21.8 | 86 | 41.6 | 40.3 | 32.4 | 32.5 |
| size small | 47 | 66.2 | 59.9 | | | 52 | 88.3 | 87.8 | 82.7 | 88.2 |
| size mid | 41 | 26.6 | 15.3 | | 13.4 | 51 | 30.0 | 19.7 | 19.7 | 12.8 |
| size large | 46 | 43.1 | 16.4 | | 14.3 | 58 | 33.0 | 26.8 | 27.7 | 21.1 |

Both conventions for unmatched GT items (all items, median APE of B -> R2 -> R2s -> R3):

| set | dropped (matched only) | counted as 100 % error |
|---|---|---|
| v3 | 36.7 -> 23.8 -> 23.7 -> 19.0 (n 135) | 42.4 -> 24.8 -> 24.6 -> 20.9 (n 142) |
| v4 | 45.4 -> 39.3 -> 33.8 -> 28.8 (n 161) | 48.8 -> 42.0 -> 40.6 -> 34.6 (n 175) |

Scene-level TOTAL volume error (sum over all pipeline items of a scene vs sum over all GT items, 50 scenes; insensitive to merging), median APE / median signed / mean signed:

| set | B | R2 final | R2s | R3 |
|---|---|---|---|---|
| v3 | 45.1 / +8.4 / +25.3 | **16.1 / -11.3 / -0.9** (-29.0 [-46.7, -17.6]) | 16.3 / -11.3 | 14.1 / -2.1 |
| v4 | 23.2 / -0.7 / +35.1 | **19.1 / -16.0 / +14.8** (-4.1 [-18.4, +1.1]) | 19.1 / -16.5 | 14.9 / -5.0 |

Readings. (i) The v3 bowl gain is large (62.7 -> 20.3) and holds on v4 bowls (47.5 -> 36.7); (ii) plates and stacked items did not improve (v4 plate 41.6 -> 40.3, stacked 47.3 -> 47.2), and every later column is now biased low (v4 R2 signed -13 %, scene totals -16 %): what remains is under-count, not the dish; (iii) with the dish fixed the amodal fill helps (v3 23.8 -> 19.0, v4 39.3 -> 28.8, scene total v4 19.1 -> 14.9, CI [-21.8, -2.3] vs B), which it did not before (+2.2): it is trained on v3 train and still opt-in, v4 shares assets with v3; (iv) the other harness terms on top of the final code (v3, residual run `final_v3_resid`, 135 items): conf >= 1 -1.5 [-6.1, +3.2], no hidden `frac` -2.0 [-5.6, +1.4], amodal -4.8 [-8.3, +1.0]; none significant, none adopted. Small items (v4 88 %), toppings and leaves are not fixed: small items are +76 % over-count dominated by sauces, draped pieces and items whose GT volume is far below their envelope (items in bowls with a neighbour below them); the leaf rows are the envelope-vs-solid definition.

## 4. View policy cost on clean single items (verifier question)

NV-3D clean (99): final 2.17 with fuse stride 1 vs 2.00 with `--fuse-stride 2` (+0.18 [-0.06, +0.34]); MF3D held-out 3.49 vs 3.36, watertight 3.10 vs 3.02, non-watertight 5.97 vs 5.41 (the MF3D rows also carry the bowl effect of section 5). On synth the view policy is worth -17 pp (FINAL_DEFAULTS). I did not find a setting that keeps the synth gain and removes the clean cost: fusing all 26 views is the only thing the policy changes there and the cost is inside the CI; I did not test a stride-2-fuse / stride-1-carve split. Default unchanged.

## 5. Regression guard (final code vs the committed baseline, re-run by me on `code_base` to separate my change from other drift)

Median APE %. "committed" = FINAL_DEFAULTS appendix A, "base" = `code_base` re-run today (identical to committed on NV-3D / MF3D drifted; MF3D and analytic differ by 0.0-0.07 from committed), "final" = `code_final`, "guard" = final + `REV_NEED_WALL`.

| set | n | committed | base re-run | **final** | final - base [paired 95 % CI] | guard |
|---|---|---|---|---|---|---|
| MF3D held-out | 63 | 3.37 | 3.37 | 3.49 | (see all-MF3D row) | |
| MF3D watertight | 125 | 3.08 | 3.08 | 3.10 | | |
| MF3D non-watertight | 165 | 5.51 | 5.51 | 5.97 | | |
| MF3D all scans | 290 | | 3.92 | 4.35 | +0.42 [-0.02, +1.05], 14 worse / 7 better | 3.92 |
| NV-3D clean | 99 | 2.17 | 2.17 | 2.17 | 0.00 [0.00, 0.00] | 2.17 |
| NV-3D drifted | 99 | 4.21 | 4.21 | 4.21 | 0.00 [0.00, +0.52] | |
| NV-3D drifted test half | 41 | 4.81 | 4.81 | 5.06 | one item (hamburger, false bowl) | |
| NV-3D drifted dev half | 58 | 4.10 | 4.10 | 4.10 | | |
| MF3D held-out drifted | 63 | 4.41 | 4.41 | 4.41 | 0.00 [-2.02, +1.69] | |
| MF3D 5 mm-corr held-out | 63 | 5.04 | | 5.04 | | |
| analytic 2 mm | 18 | 3.68 | 3.59 | 4.12 | +0.53 [-0.01, +2.05] | 3.68 |
| analytic 5c | 18 | 1.93 | 1.84 | 2.16 | +0.32 [-0.13, +1.49] | 1.93 |
| real scans (4 items, local, final code) | 4 | 3.53 | | **2.14** | 212836 identical (+11.5 / +2.9 %); 213105 -1.3 / -0.2 % instead of +1.1 / +4.1 % | |

Cause of the MF3D / analytic cost: `revolution_surface` fires where there is no real bowl evidence (MF3D: 28 of 299 scans, rim 34-51 mm, `n_wall` = 0 so the prior q = 3 profile is used; NV-3D: one hamburger whose own un-labelled edge pixels form a "rim"). The guard declines when fewer than 100 wall points are visible; it is OFF in the code that produced section 3 (I did not change anything after the v4 run), its v3 cost is nil (R2 23.8 -> 24.3, scene total 16.1 -> 16.1), and it restores MF3D (3.92), NV-3D clean and the analytic shapes to the base values (analytic 3.68 / 1.93). Recommended: turn it on (`REV_NEED_WALL = True`) and re-run v4. The 5 mm dish floor does not act on these sets (no dish found). The real-scan change (3.53 -> 2.14) comes from the dish floor on scan 213105 and is n = 4, not evidence.

## 6. What remains, not done, caveats

* Plates (v3 24 %, v4 40 %) and stacked / draped items (v4 47 %, signed -27 %) are the largest remaining groups; the harness gives nothing for plates (GT dish is worse), so it is the stacked / hidden-volume and carve terms. Small items and sauces are mostly item-definition / draped-neighbour effects. Leafy greens remain a GT-definition issue.
* Bowl model priors (f = 6 mm, q = 3, rim >= 30 mm) are synthetic-dinnerware numbers; the profile is a power law, real bowls may differ; the rim-height threshold would misclassify a deep plate or a shallow pasta bowl near 30 mm. Not tested on a real bowl scan (the two real scans are a plate and a bare table).
* The attribution is on v3 only (v4 per-item attribution was not looked at); scene-clustered CIs are wide at n = 50 scenes.
* Test suite via the shared wrapper, twice: 276 passed, 22 skipped (249.8 s and 259.0 s) after all edits except the last `REV_NEED_WALL` flag, followed by the dish and carve test files alone (21 passed). An earlier run showed one failure in `test_mass_step.py::test_leaf_rule_is_bulk_not_solid` that came from another agent's in-flight `density_table.py` edit and was gone in later runs.
* Jobs (`$PROJ/resume_plated/jobs.txt`): baseline repro v3 32978132, v4 32978135; attribution 32978806 (smoke 32978129); dumps 32979052; dev runs 32980057, 32981070; frozen: regression mf3d 32981647, nvc 32981663, nvd 32981664, mf3dd 32981665, mf3dn5 32981666, analytic 32981667; synth rungs v3 32981668, v4 32981670; status v3 32981669, v4 32981671; residual v3 32982233; stride-2 check nvc 32983610, mf3d 32983619; base re-runs 32992971-83; guard 32996654-57.
* Files: `pipeline/foodscan/dish_surface.py`, `run_meal.py`, `pipeline/tests/test_view_policy_dish.py`, `pipeline/eval/{plated_attr_run,plated_report,final_synth_run}.py`, `scripts/bouchet/plated_{synth,reg,reg_analytic}.sbatch`. Attribution hooks: cluster only.

## 7. Wall guard on (final) - partial, 2026-11-12 (cluster login expired mid-way)

Decision: `REV_NEED_WALL = True` (the bowl model only fires when >= 100 wall points are visible). Done and verified; one further gate and the v3/v4 re-run are run but NOT analysed (the Bouchet ControlMaster expired and `ssh -o BatchMode=yes bouchet` now answers "Permission denied (keyboard-interactive)": it needs a fresh Duo login that I cannot do).

Regression with the guard on (`code_final2` = HEAD + my files + guard; jobs 33004084-89), median APE %, committed baseline before my work / guard off / guard on:

| set | committed | guard off | guard on |
|---|---|---|---|
| MF3D held-out 63 | 3.37 | 3.49 | **3.37** |
| MF3D watertight 125 | 3.08 | 3.10 | **3.08** |
| MF3D non-watertight 165 | 5.51 | 5.97 | **5.51** |
| MF3D all 290 | (3.92 base re-run) | 4.35 (+0.42 [-0.02, +1.05], 14 / 7) | **3.92, 0 scans differ from base, 0 / 0** |
| NV-3D clean 99 | 2.17 | 2.17 | 2.17, 0 scans differ |
| NV-3D drifted 99 | 4.21 | 4.21 | 4.21, 0 scans differ |
| NV-3D drifted test half 41 | 4.81 | 5.06 | **4.81** |
| MF3D drifted held-out 63 | 4.41 | 4.41 | 4.41, 0 scans differ |
| analytic 2 mm | 3.68 (base re-run 3.59) | 4.12 | 4.12 (5 of 18 shapes differ from base: cyl_r4_h4, sphere_r3, sphere_r4.5, torus_R4_r1.5, torus_R5_r2) |
| analytic 5c | 1.93 (base re-run 1.84) | 2.16 | 2.16 (same 5 shapes) |
| real scans | 3.53 | 2.14 | 2.14 (212836 identical; 213105 -1.3 / -0.2 % instead of +1.1 / +4.1 %) |

So the guard makes every MF3D / NV-3D scan bit-identical to the baseline (0 scans differ in 551). The analytic shapes and real scan 213105 are NOT affected by the guard (guard on == guard off per shape): the cause is the 5 mm plate floor clip (`DISH_MIN_M`), which acts where the dish fit is "valid": on a 213105 plate legitimately, on the five analytic round shapes through a 2-4 mm halo skin around the object. Fix applied in the repo after those runs: the clip is gated to dishes whose visible band median is >= 5 mm (`fit_surface`, `dish_surface.py`: `lo = DISH_MIN_M if median(h) >= DISH_MIN_M else 0`), test updated. Its runs (`code_final3`: regression 33010968-73, synth v3 33010974-75, v4 33010976-77, outputs `out/reg_code_final3`, `out/fin3_v3`, `out/fin3_v4`, `out/fin3_v?_status`) have FINISHED on the cluster but are unanalysed: expected = analytic back to 3.68 / 1.93 (unverified), v3 / v4 tables and the two-convention medians still to be produced with `scratch/stats6.sh` and `plated_report.py` (commands as in section 3). Real scan 213105 will keep differing if its plate band is >= 5 mm (a real dish; not a regression).

Tests (shared wrapper): with the guard on, before the last two edits, 276 passed / 22 skipped twice, plus one failure of my own new wall-less test (the test removed too little wall; fixed, `tests/test_view_policy_dish.py` 13 passed afterwards); new test `test_revolution_surface_needs_a_visible_wall` (a wall-less bowl never triggers the model, `dish_surface` never returns a curved support for it). After the clip gate the full suite was re-run twice (see message).

## 8. Instance-aware merging

Not started: the cluster login expired before the merge study could be pulled. Prepared (not run): `scratch/merge_dump.py` (pre-merge labels + fused cloud with GT and SAM 3 masks, `code_dump`, job 33011156 FINISHED, `out/mdump_v3/cache/`) and `scratch/merge_study.py` (per touching same-name pair: contact, valley depth at the seam, normal break, truth = same GT instance). Observation so far: with GT masks every lift id is one GT instance, so every merge there is a wrong merge (6 of 7 unmatched on v3, 11 of 14 on v4); the signal has to be measured on the SAM 3 run, where fragmentation exists.
