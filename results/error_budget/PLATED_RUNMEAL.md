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


## 9. Part 1 read-back, final no-flag numbers (2026-11-11)

Read-back of the runs left by section 7 (only login-node tables were computed; no code was edited). Code states: `code_base` = 5429157b (committed baseline before the bowl work), `code_final` = wall guard OFF, no clip gate (section 3 / 5 "final"), `code_final2` = wall guard ON, no clip gate (jobs 33004084-89 regression, 33004090-93 synth), `code_final3` = wall guard + clip gate = repo HEAD behaviour (jobs 33010968-73 regression, 33010974-77 synth). Tools: `$PROJ/resume_plated/scratch/part1_reg.py` (three-way, paired, bit-identity tolerance 1e-4 pp; output `out/part1_reg_table.txt`), `final_stats` on code_final3 (`out/reg3_stats/`), `scratch/p1_synth.sh` (`eval.plated_report`, scene-clustered paired bootstrap 10000, seed 0; `out/p1_v3.md`, `out/p1_v4.md`; combined symlink roots `out/p1_v3|v4/`: B = `base_v?/R2`, R0/R1/R1b = `final_v?`, R2/R2s/R3 = `fin3_v?`, `wg_*` = `fin2_v?`, `off_*` = `final_v?`, S = `fin3_v?_status/B`). Local copies of the tables: `/tmp/p1_real/tables/`. No threshold was fitted; v4 is not pristine held-out (see top).

### 9.1 Plate-clip gate: three-way regression (median APE %, final no-flag; "differ" = scans whose per-scan estimate differs from the baseline by > 1e-4 pp; CI = paired bootstrap over items)

| set | n | (1) baseline code_base | (2) wall guard, no clip gate (code_final2) | (3) guard + clip gate = HEAD (code_final3) | (2) - (1) | (3) - (1) | differ (2) vs (3) | reference: guard off (code_final) |
|---|---|---|---|---|---|---|---|---|
| MF3D held-out | 63 | 3.37 | 3.37 | 3.37 | 0.00, 0 differ | 0.00, **0 differ** | 0 | 3.49 (5 differ) |
| MF3D watertight | 125 | 3.08 | 3.08 | 3.08 | 0, 0 differ | 0, **0** | 0 | 3.10 (9) |
| MF3D non-watertight | 165 | 5.51 | 5.51 | 5.51 | 0, 0 differ | 0, **0** | 0 | 5.97 (12) |
| MF3D all scans | 290 | 3.92 | 3.92 | 3.92 | 0.00 [0.00, 0.00], 0 worse / 0 better, 0 differ | 0.00 [0.00, 0.00], 0 / 0, **0 differ** | 0 | 4.35 (+0.42 [-0.01, +1.06], 14 worse / 7 better, 21 differ) |
| NV-3D clean | 99 | 2.17 | 2.17 | 2.17 | 0 differ | **0** | 0 | 2.17 (1) |
| NV-3D drifted | 99 | 4.21 | 4.21 | 4.21 | 0 differ | **0** | 0 | 4.21 (1) |
| NV-3D drifted test half | 41 | 4.81 | 4.81 | 4.81 | 0 | **0** | 0 | 5.06 (1) |
| NV-3D drifted dev half | 58 | 4.10 | 4.10 | 4.10 | 0 | 0 | 0 | 4.10 |
| MF3D held-out with drift | 63 | 4.41 | 4.41 | 4.41 | 0 differ | **0** | 0 | 4.41 (4) |
| MF3D 5 mm-corr held-out | 63 | no base re-run (committed 5.04) | 5.04 | 5.04 | | | 0 | 5.04 (4 differ vs HEAD) |
| analytic 2 mm | 18 | 3.59 (committed appendix A 3.68) | 3.68 | **3.59** | +0.09 [-0.03, +0.22], 3 worse / 2 better, 5 shapes differ | 0.00, 0 / 0, **0 shapes** | 5 | 4.12 (6) |
| analytic 5 mm-corr | 18 | 1.84 (committed 1.93) | 1.93 | **1.84** | +0.09 [-0.18, +0.57], 3 / 2, 5 shapes | 0.00, 0 / 0, **0 shapes** | 5 | 2.16 (6) |

Reading. (a) Bit-identity: HEAD is bit-identical to the baseline re-run on all 551 MF3D / NV-3D scans that have one (290 + 99 + 99 + 63; 0 differ) and on the 36 analytic shape runs. The wall guard alone (code_final2) already gives 0 differing scans on every MF3D / NV-3D set; guard-only vs HEAD differ only on analytic shapes (5 of 18 per set). MF3D 5 mm-corr has no base re-run, but guard-only and HEAD agree on all 63. (b) Analytic: the expectation "back to 3.68 / 1.93" is **refuted as stated**: HEAD gives **3.59 / 1.84**, equal bit for bit to the `code_base` re-run (0 shapes differ). 3.68 / 1.93 are the guard-only values (code_final2) and the committed appendix A values; HEAD is 0.09 better than those. Why the committed appendix A differs from the base re-run by 0.09 was not investigated. Shapes that differ between guard-only and HEAD / baseline (same five in both sets): cyl_r4_h4, sphere_r3, sphere_r4.5, torus_R4_r1.5, torus_R5_r2 (signed error 2 mm set, baseline -> guard-only: -3.13 -> -3.31, -4.08 -> -4.19, -1.72 -> -1.66, -4.88 -> -4.86, -3.01 -> -3.24 %; 5c set -2.34 -> -1.98, -1.71 -> -2.34, -0.16 -> -0.28, -1.81 -> -2.41, +0.88 -> +0.86 %). (c) Correction to section 7: its table gives the analytic medians "guard on" as 4.12 / 2.16; on disk those are the guard-OFF numbers (`code_final`); guard-on (`code_final2`) is 3.68 / 1.93. Guard-off differs from baseline on 6 analytic shapes, the extra one being `sphere_r7` (-0.1 -> -6.8 %), which the wall guard fixes; the other five are the clip, which the gate fixes.

### 9.2 Real scans (local, committed content via `git archive`, no flags, GT masks, `--no-nutrition`, 1 thread; GT kiwi 90.5 mL, sweet potato 252 mL from mass / handbook density, not measured)

Runs: baseline = `git archive 5429157b` (pre-bowl); HEAD = `git archive HEAD` (234e464d; the worktree itself holds other agents' uncommitted edits, so it was not used); "noclip" = HEAD with the clip forced to `lo = 0.0` (temp copy, `dish_surface.py` line 91 only). Code copies `/tmp/p1_real/{base,head,noclip}`; outputs `/tmp/p1_real/out/{base,head,noclip}_<scan>.json` (+ .log, .sec); scripts `/tmp/p1_real/run.sh`, `/tmp/p1_real/rep.py`. Item ids: 212836 id 1 kiwi, id 2 sweet potato; 213105 id 1 sweet potato, id 2 kiwi. The machine was loaded (load 6-16) when these ran (one process at a time).

| scan | item | GT mL | baseline mL (signed) | HEAD mL (signed) | noclip mL (signed) |
|---|---|---|---|---|---|
| 212836 | kiwi | 90.5 | 100.91 (+11.50 %) | 100.91 (+11.50 %) | 100.91 (+11.50 %) |
| 212836 | sweet potato | 252 | 259.41 (+2.94 %) | 259.41 (+2.94 %) | 259.41 (+2.94 %) |
| 213105 | sweet potato | 252 | 254.76 (+1.10 %) | 248.63 (-1.34 %) | 254.76 (+1.10 %) |
| 213105 | kiwi | 90.5 | 94.23 (+4.12 %) | 90.31 (-0.21 %) | 94.23 (+4.12 %) |
| median APE, 4 items | | | **3.53** | **2.14** | 3.53 |

Does the 5 mm clip fire? The gate quantity `dish_surface.info["h_med_mm"]` (open if >= 5 mm) is 12.4 mm on 212836 and 5.43 mm on 213105: the gate is open on both, but the clip changes volumes **only on 213105** (HEAD vs noclip: kiwi -3.9 mL, sweet potato -6.1 mL). noclip is bit-identical to the baseline on all four items; on 212836 HEAD = noclip = baseline (fitted floor 3.6 mm under a 12 mm band, nothing in the items reads below 5 mm). So the whole 3.53 -> 2.14 change is the clip on 213105 (n = 4, two scans, GT not measured: not evidence), and 213105's margin is thin (5.43 vs 5.0 mm). Baseline numbers for the other agents: 212836 kiwi +11.5 %, sweet potato +2.9 %, unchanged by HEAD. The wall guard is irrelevant here (plate and bare table, no revolution fit).

### 9.3 Synth v3 (dev) and v4 (one shot) with the final code

Matched = GT items that have a pipeline item. v3: 135 of 142 (130 in all of R0-R3); v4: 162 of 175 (154 in all of R0-R3). Unmatched in R2 (`fin3_v?_status`): v3 6 merged (median GT 33.8 mL) + 1 dropped (48.4 mL); v4 11 merged (11.2 mL) + 2 dropped (22.9 mL) (section 3 said 3 dropped; the final code matches one more item). Changes are median-APE differences vs B (committed baseline, `base_v?/R2`) with scene-clustered paired CIs.

Rungs (matched in all of R0, R1, R1b, R2, R3), median APE / median signed:

| set | R0 | R1 | R1b | **R2 (final)** | R3 (+amodal, opt-in) | scene TOTAL median APE R0 / R1 / R1b / R2 / R3 |
|---|---|---|---|---|---|---|
| v3 dropped (n 130) | 64.9 / +30.2 | 47.6 / +36.4 | 42.2 / +23.1 | **23.6 / -8.5** | 18.9 / +0.4 | 62.4 / 51.5 / 43.7 / 16.1 / 15.0 |
| v3 unmatched = 100 % (n 142) | 67.3 / +22.9 | 49.2 | 51.1 | **25.0 / -11.2** | 21.8 / -2.7 | (same: totals do not depend on matching) |
| v4 dropped (n 154) | 54.1 / +25.0 | 48.8 / +31.4 | 46.7 / +8.1 | **38.2 / -10.8** | 30.1 / +0.9 | 30.3 / 31.7 / 29.2 / 19.3 / 16.6 |
| v4 unmatched = 100 % (n 175) | 58.2 / +13.2 | 54.6 | 53.9 | **43.5 / -13.3** | 38.0 / -3.3 | (same) |

B vs R2 / R2s / R3 (R2s = + `--sauce-layer-mm 8.189`, R3 = + `--amodal-fill`, both opt-in), all items, both conventions:

| set | convention | n | B | **R2 final** [change vs B, CI] | R2s | R3 [change vs B, CI] |
|---|---|---|---|---|---|---|
| v3 | dropped | 135 | 36.7 | **24.3** [-12.3 (-33.7, -2.1)] | 23.8 | 19.7 [-17.0 (-36.9, -5.5)] |
| v3 | unmatched = 100 % | 142 | 42.4 | **25.0** [-17.4 (-34.7, -2.9)] | 24.8 | 21.8 [-20.6 (-38.2, -6.0)] |
| v4 | dropped | 162 | 45.8 | **39.7** [-6.1 (-16.9, -0.2)] | 35.2 | 31.6 [-14.2 (-21.6, -5.7)] |
| v4 | unmatched = 100 % | 175 | 48.8 | **43.5** [-5.3 (-16.5, 0.0)] | 40.9 | 38.0 [-10.8 (-23.5, -4.5)] |

Scene TOTAL volume error (50 scenes, median APE / median signed): v3 B 45.1 / +8.4, R2 16.1 / -11.1 [-29.0 (-46.7, -18.2)], R2s 16.3, R3 15.0 / -0.4 [-30.1 (-47.9, -15.8)]; v4 B 23.2 / -0.7, R2 19.3 / -11.1 [-3.9 (-17.8, +1.4)], R2s 19.1, R3 16.6 / -3.9 [-6.6 (-19.9, -0.8)].

Subsets, dropped convention, median APE (R2 change vs B with CI):

| subset | v3 n | B | R2 | R2s | R3 | R2 - B [CI] | v4 n | B | R2 | R2s | R3 | R2 - B [CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 135 | 36.7 | 24.3 | 23.8 | 19.7 | -12.3 [-33.7, -2.1] | 162 | 45.8 | 39.7 | 35.2 | 31.6 | -6.1 [-16.9, -0.2] |
| isolated | 68 | 58.6 | 18.2 | 18.2 | 16.2 | -40.4 [-53.4, -6.4] | 76 | 43.5 | 25.6 | 20.2 | 27.0 | -17.9 [-28.8, -5.7] |
| stacked | 67 | 28.5 | 28.8 | 28.5 | 21.8 | +0.4 [-10.9, +7.1] | 86 | 47.6 | 48.0 | 48.4 | 36.3 | +0.5 [-11.0, +5.1] |
| rigid | 43 | 21.2 | 21.6 | 21.6 | 16.3 | +0.4 [-2.1, +2.9] | 64 | 32.4 | 28.2 | 28.2 | 28.6 | -4.2 [-13.6, +2.3] |
| soft/pile | 70 | 34.9 | 17.3 | 18.7 | 13.5 | -17.6 [-43.1, -4.1] | 66 | 36.9 | 26.8 | 28.4 | 19.1 | -10.1 [-25.6, 0.0] |
| leaf (GT-definition issue) | 13 | 865.6 | 639.3 | 639.3 | 639.3 | -226 | 14 | 1055 | 946 | 946 | 946 | -109 |
| topping/sauce | 9 | 78.4 | 65.5 | 47.8 | 65.5 | -12.9 [-173.9, +125.4] | 18 | 87.1 | 86.6 | 62.5 | 79.2 | -0.5 [-30.8, +8.0] |
| bowl | 51 | 62.7 | 23.4 | 23.4 | 16.4 | -39.2 [-64.1, -24.5] | 76 | 47.9 | 36.9 | 38.9 | 31.2 | -11.0 [-26.6, -0.7] |
| plate | 84 | 24.0 | 24.6 | 24.2 | 21.8 | +0.6 [-5.2, +5.6] | 86 | 41.6 | 40.3 | 32.4 | 32.5 | -1.3 [-11.0, +3.7] |
| size small | 47 | 66.2 | 59.9 | 47.9 | 69.5 | -6.2 [-32.7, +22.1] | 53 | 87.9 | 87.7 | 80.9 | 87.9 | -0.2 [-26.6, +0.2] |
| size mid | 41 | 26.6 | 15.3 | 15.9 | 13.4 | -11.3 [-20.7, -1.1] | 51 | 30.0 | 19.5 | 19.7 | 17.1 | -10.5 [-23.0, +2.3] |
| size large | 47 | 45.7 | 16.9 | 16.9 | 14.6 | -28.8 [-47.4, -5.2] | 58 | 33.0 | 27.4 | 28.4 | 22.4 | -5.6 [-16.2, +1.5] |

The unmatched = 100 % versions of every subset are in `/tmp/p1_real/tables/p1_v?.md` (sections T3), cluster `out/p1_v?.md`.

Comparison with section 3 (guard OFF, `final_v?`) and section 7 expectations. (i) The clip gate has **zero effect on synth**: wall-guard-only (`fin2_*`) and HEAD (`fin3_*`) estimates are bit-identical (0 of 137 / 164 items, 0 scenes differ, in R2, R2s and R3, v3 and v4). (ii) The wall guard costs part of the bowl gain, as section 5 predicted for v3 (R2 23.8 -> 24.3 on the 135 matched, scene total 16.1 -> 16.1), but more on the opt-in amodal rung: v3 R3 19.0 -> 19.7; v4 R2 39.3 -> 39.7, v4 R3 28.8 -> 31.4 (change vs B -16.6 -> -14.0), v4 scene total R3 14.9 -> 16.6. Guard off vs HEAD differ on 4 items (v3) and 14 (v4). B on v4 reads 45.4 on 161 items (section 3) and 45.8 on 162 (now). So the section 7 expectation (no big change) holds for v3 and for R2; the v4 R3 rung loses about 2.6 pp to the guard. The unmatched = 100 % convention shifts all medians by 1-5 pp and changes no conclusion: bowls, isolated and soft/pile improve significantly; plates and stacked (R2) do not (CIs include 0).

### 9.4 Final no-flag numbers, every set (median APE %, HEAD behaviour = code_final3; synth = R2)

| set | n | final no-flag | baseline / reference | notes |
|---|---|---|---|---|
| MF3D held-out | 63 | 3.37 | 3.37 | 0 scans differ |
| MF3D watertight | 125 | 3.08 | 3.08 | |
| MF3D non-watertight | 165 | 5.51 | 5.51 | |
| MF3D all | 290 | 3.92 | 3.92 | change 0.00 [0.00, 0.00], 0 / 0 |
| MF3D 5 mm-corr held-out | 63 | 5.04 | committed 5.04 | |
| MF3D held-out with drift | 63 | 4.41 | 4.41 | |
| NV-3D clean | 99 | 2.17 | 2.17 | |
| NV-3D drifted | 99 | 4.21 | 4.21 | |
| NV-3D drifted test half | 41 | 4.81 | 4.81 | |
| analytic 2 mm | 18 | 3.59 | 3.59 base re-run (committed 3.68) | |
| analytic 5 mm-corr | 18 | 1.84 | 1.84 base re-run (committed 1.93) | |
| real scans (4 items) | 4 | 2.14 | 3.53 | 212836 kiwi +11.5 %, sweet potato +2.9 %; 213105 -1.3 / -0.2 % |
| synth v3 dev, dropped | 135 | 24.3 | B 36.7 | -12.3 [-33.7, -2.1]; scene total 16.1 vs 45.1 |
| synth v3 dev, unmatched = 100 % | 142 | 25.0 | B 42.4 | -17.4 [-34.7, -2.9] |
| synth v4 (not pristine), dropped | 162 | 39.7 | B 45.8 | -6.1 [-16.9, -0.2]; scene total 19.3 vs 23.2 |
| synth v4 (not pristine), unmatched = 100 % | 175 | 43.5 | B 48.8 | -5.3 [-16.5, 0.0] |

Unverified / open: the 0.09 pp committed-vs-base-re-run analytic difference is unexplained; MF3D 5 mm-corr has no base re-run (committed value only); the real-scan clip margin rests on one scan (213105, 5.43 vs 5.0 mm); the unmatched = 100 % convention was done for synth only (MF3D / NV-3D have no unmatched items); R0, R1, R1b were not re-run (taken from `final_v?`; the guard and the clip do not act on them); CIs are scene-clustered for synth, item-paired for MF3D / NV-3D / analytic.

## 10. Instance-aware merging (2026-11-11)

Part 3 (replaces the "not started" of section 8). Development on synth v3 only (50 scenes, 142 GT items); v4 NOT run. Opt-in `run_meal(merge="instance")` / `--merge instance`; the default (`merge="name"`) is byte-identical (section 10.5).

**10.0 A bug found on the way (affects earlier "SAM 3" rungs).** `run_meal` read `load_masks(scan_dir if masks_dir == scan_dir/"masks" else masks_dir.parent)`: a `masks_dir` that is not literally named `masks` under its own parent lifted `<parent>/masks` instead. `eval.final_synth_run --sam-masks` passes `<scan>/masks_sam`, so every earlier synth "R2sam" run lifted the GT masks (names `crispy-pork-rib` etc. in `lift.npz`) and used the SAM masks only for pose refinement; `eval.mf3d_e2e_run` (`gt/masks`) and the real scans (`masks`) were not affected. Fixed (`load_masks(scan_dir, masks_dir)`, two call sites in `run_meal.py`); identical for a dir named `masks`. The first merge dump of the previous agent (`out/mdump_v3`) was therefore GT-lifted in both kinds, and its "truth" column mostly measured GT-id mapping noise. All SAM numbers below are after the fix. Anyone who ran `--sam-masks` rungs before should re-run them (Part 2 / orchestrator: check).

**10.1 Signal (study on SAM 3 lifts of v3, run `m3_v3_sam/R2m0sam`, job 33052370; rule off, evidence logged).** Candidates: pairs of touching same-name items as `merge_contiguous` sees them (contact >= 0.3): **84 pairs, 48 truly the same GT instance (fragments), 36 distinct** (truth = majority GT id under each label's points <= 4 mm, `eval.merge_truth`; 42 pairs with both labels >= 80 % pure: 35 same / 7 distinct; GT used to label the study, not in the rule). Measured per pair: `labels.pair_evidence` = over the frames that see both labels (>= 5 visible mask-labelled points each, points within 3 mask px of a mask edge dropped), the share of frames in which ONE mask id (after the lift's repair map) is the mode of both labels' points and holds >= 50 % of each. Plus 3D seam features (valley depth at the contact, normal break, from GT plane, study only).

| signal | AUC same-instance > distinct (all 84) | clean 42 |
|---|---|---|
| **co-mask frame share (`co_frac`)** | **0.73** | **0.80** |
| same, edge points kept / share gate 0.3 instead of 0.5 | 0.70 / 0.74 | 0.74 / 0.83 |
| valley depth (mm) | 0.54 | 0.42 |
| valley depth relative | 0.50 | 0.36 |
| normal break at the seam | 0.51 | 0.30 |
| smaller fragment size / size ratio / frames seeing both | 0.43 / 0.55 / 0.46 | 0.27 / 0.49 / 0.43 |

Only the 2D co-mask signal carries information; 3D seam geometry does not separate (AUC ~ 0.5, inverted on the clean subset). Mechanism: SAM 3 sometimes returns one object whole (one mask covers both fragments: co_frac median 0.43 for same-instance pairs) while two real instances are mostly two masks (median 0.20, but SAM also merges touching same-class items in some frames: the overlap). Operating points (keep apart when >= 3 frames see the pair and `co_frac` < t; pairs, not items):

| t | same-instance pairs wrongly kept apart (new splits) | distinct pairs kept apart (merges avoided) |
|---|---|---|
| 0.05 | 1 / 48 | 6 / 36 |
| 0.10 | 1 / 48 | 8 / 36 |
| **0.15 (default `MERGE_CO_MIN`)** | **2 / 48** | **12 / 36** |
| 0.20 | 9 / 48 | 14 / 36 |
| 0.30 | 18 / 48 | 18 / 36 |

Thresholds and origin: `MERGE_CO_MIN` 0.15 (picked on these v3 SAM pairs: the last point before the split count jumps; 0.10 / 0.20 shown in 10.3), `MERGE_MIN_FRAMES` 3 (fewer frames seeing both: no evidence, the pair merges as today), `MERGE_MIN_PX` 5, `MERGE_EDGE_PX` 3 mask px (boundary points fall on the neighbour's mask under occlusion: without it GT-mask pairs, which are distinct by construction, showed 4 of 11 "joint" frames), `MERGE_SHARE` 0.5 (a priori, not swept). Only `MERGE_CO_MIN` was tuned on the data (the others were set before or after one look at the GT-mask pairs, see above). 36 distinct pairs is a small sample; the truth of tiny / impure fragments is itself uncertain.

**10.2 Implementation.** `labels.merge_contiguous(..., keep_apart=None)` (a same-name pair for which the callback is True is not linked; default None unchanged), `labels.pair_evidence`, `labels.make_keep_apart`; `run_meal(merge="name"|"instance", merge_co_min=None)`, CLI `--merge`, `--merge-co-min` (0 = rule off, evidence only); with `instance` the per-pair evidence and decision go to `support.merge.pairs`. Uses only the scan frames, the masks and the lift's repair map (no GT). Generic-"food" -> named merging (second rule in `merge_contiguous`) is NOT touched. Rungs `R2m`, `R2m15`, `R2m20`, `R2m0` and `--sam-rungs` in `eval.final_synth_run`; `--merge` in `eval.mf3d_e2e_run`; reports `eval.merge_report`, `eval.merge_truth`, `eval.merge_real`. Tests `pipeline/tests/test_instance_merge.py` (2: counts of joint frames incl. repair map; keep apart / merge / no-evidence-merge).

**10.3 v3 evaluation through the real `run_meal`** (code snapshot `resume_merge/code_m4`, jobs 33054414 GT masks, 33054415 SAM masks; earlier threshold sweep `code_m3` jobs 33052369/33052370/33053351/33053352). Rung R2 = default, R2m = `--merge instance` (0.15). "Split" = GT items carried by >= 2 pipeline items (fragmentation), measured with `eval.merge_report`.

| masks | rung | GT items matched / 142 | not matched: merged / other | split GT items | pipeline items | median APE dropped (own matched set) | median APE unmatched = 100 % (142) | common-set median, paired change [CI] | scene total median APE (signed) |
|---|---|---|---|---|---|---|---|---|---|
| GT | R2 | 135 | 6 / 1 | 0 | 137 | 23.8 | 24.8 | 23.8 | 16.1 (-11.1) |
| GT | R2m | **140** | 1 / 1 | 0 | 142 | 24.6 | 24.7 | 23.8, +0.0 [-2.7, +1.8] (n 135) | 16.6 (-11.1) |
| SAM 3 | R2sam | 101 | 16 / 25 | 7 | 120 | 26.6 | 58.1 | 26.6 | 14.7 (-6.9) |
| SAM 3 | R2msam | **110** | 7 / 25 | 9 | 131 | 26.4 | 42.2 | 25.4, -1.1 [-12.2, +2.8] (n 101) | 16.4 (-9.5) |

Threshold sweep, SAM (matched / merged / split): t 0.10 107 / 9 / 9; **0.15 110 / 7 / 9**; 0.20 111 / 6 / 12; GT masks 140 / 1 / 0 for all three. Newly matched items are poor: GT-mask run 5 items, APE 42 / 85 / 50 / 52 / 31 % (median 50.2); SAM run 9 items, APE 149 / 12 / 182 / 360 / 21 / 40 / 27 / 163 / 23 % (median 40.3): the dropped-convention median moves slightly the wrong way while the 100 %-convention improves (24.8 -> 24.7 GT, 58.1 -> 42.2 SAM; the SAM 25 "other" unmatched items are SAM misses, untouched). **Fragmentation: GT masks 0 -> 0; SAM runs 7 -> 9 of 142 GT items (6.9 % -> 8.2 % of matched items)**: the rule trades 9 merges (6 of them counted: 16 -> 7) for 2 new splits. **Scene totals do change** (mine to correct: they were expected unchanged): mean |change| 0.28 pp GT (5 of 50 scenes > 0.5 pp), 1.21 pp SAM (10 of 50 scenes), median scene error 16.1 -> 16.6 / 14.7 -> 16.4, signed -6.9 -> -9.5 on SAM: separately carved items lose the hidden volume that the merged union used to include. Baseline note: my R2 is 23.8 / 135 on the worktree snapshot (HEAD + Part 2's uncommitted partition files, default behaviour unchanged), Part 1's section 9 reports 24.3 on its snapshot; the comparison above is within one snapshot.

**10.4 Single-item regression** (mode A, GT masks, `--merge instance` vs no flag, jobs 33054400-08, `code_m4`; every scan in the set dir): MF3D held-out 63, NV-3D clean 105, NV-3D drifted 105: **0 scans differ** in item ids and `volume_ml` between the two, and **0 differ from the frozen `resume_plated/out/reg_code_final3`** with the default (so the default is unchanged on all three; note the two NV-3D dirs hold 105 scans, not 99). This is nearly a null test: a GT-mask single item has one id and no pair is ever evaluated. The case that matters (SAM 3 masks of single items, where fragmentation really occurs) was not run: I found no stored SAM 3 mask set for MF3D / NV-3D and SAM 3 needs the GPU job path; unverified.

**10.5 Real scans** (`eval.merge_real`, config F, masks read-only from `results/real_meals`, scratch dirs of symlinks in /tmp, local): stored `instances.json` names every item "fruit" (item names kiwi / sweet potato exist only in the harness's report), and `merge_contiguous` already keeps kiwi and sweet potato apart because their contact is 0.10 < `MERGE_CONTACT` 0.3. `merge=instance` therefore evaluates no pair (`pairs: []`) and the result is identical to the default: 212836 kiwi +11.5 %, sweet potato +2.9 % (100.9 / 259.4 mL; GT 90.5 / 252); 213105 sweet potato -1.3 %, kiwi -0.2 % (248.6 / 90.3). The real scans are therefore no test of the rule (it never fires).

**10.6 Recommendation: opt-in, not default.** Evidence for: matched items +5 (GT masks, the wrong merges are all undone) and +9 (SAM 3, 101 -> 110), 100 %-convention median -16 pp on SAM; evidence against: AUC only 0.73 on a small pair sample (84 pairs, 36 distinct), +2 new splits on SAM (fragmentation 6.9 -> 8.2 %), scene totals move (mean +1.2 pp, signed -2.6 on SAM runs), the newly separated items are estimated at 40-50 % median APE, and the rule's SAM-mask behaviour on single items is unverified. Default-on needs: no extra fragmentation (not met: +2) and nothing else moving (not met: scene totals). No default changed. Fixing the carve of newly separated touching items (Part 2's `--partition nearest` is the natural pair of this flag) is the logical next step: the two flags are composable (`merge` runs before `partition`).

**10.7 v4 readiness (NOT run).** On the final code (worktree with Part 2 and Part 3 flags), from `$PROJ/resume_merge/` with `synth.sbatch` (copy the code to a new `code_vN` first: `rsync -a --exclude __pycache__ data pipeline scripts $PROJ/resume_merge/code_vN/`):
`CODE=code_vN DS=v4 NSHARDS=25 OUT=v4_gt XARGS="--rungs R2,R2m" sbatch --array=0-24 --export=ALL -J mgv4_gt synth.sbatch`
`CODE=code_vN DS=v4 NSHARDS=25 OUT=v4_sam XARGS="--sam-masks $PROJ/resume_synthstack/out/sam_v4/scans --sam-rungs R2,R2m" sbatch --array=0-24 --export=ALL -J mgv4_sam synth.sbatch`
then `python -m eval.merge_report ROOT v4 R2,R2m --items results/error_budget/synth/items.csv` (ds v4) and `eval.plated_report ROOT v4 --variants R2,R2m [--unmatched100]` (outputs in `out/<OUT>/{R2,R2m}`, `R2sam`, `R2msam`); `sam_v4/scans` must exist (it does: `resume_synthstack/out/sam_v4/scans`). Combine with Part 2 by adding its flag to the rung dict in `final_synth_run.RUNGS` (e.g. `"R2mn": {"merge": "instance", "partition": "nearest"}`).

Jobs: study 33050266 (old dump, GT-lifted), 33051092 / 33051093 (first runs, SAM = GT masks, discarded), 33052144 (cancelled), 33052369 / 33052370, 33053351 / 33053352 (sweep), 33053052 / 33053161 (truth), 33054400-08 (regression), 33054414 / 33054415 (final v3). Outputs: `$PROJ/resume_merge/out/{m3_v3_gt,m3_v3_sam,m4_v3_gt,m4_v3_sam,reg_code_m4}`; small copies in `/tmp/p3` (not kept). Tests: full suite via the wrapper 292 passed / 22 skipped (baseline 290 + 2 new).


## 9. Scene partition (`--partition nearest`): v3 evaluation and pile rule (pointer)

See results/error_budget/PARTITION.md sections 9.1-9.8 (2026-11-11): v1 (contact-only) vs columns on this section 3 set, the diagnosis on v3 train + val/test, the frozen pile rule v2 (plan-overlap area >= 40 cells, `frac` kept for grouped items), regression identity, real scans. Result: opt-in, per-item APE neutral, bias and scene totals closer to GT; default unchanged.


## 11. v4 single look, partition and instance merge (2026-11-11)

**v4 is NOT pristine held-out** (FINAL_DEFAULTS.md section 8, VERIFY_FINAL.md: it was looked at before and shares assets with v3 test). This is its single look for the two opt-in flags: one plan, no iteration, nothing tuned on it, code frozen. Treat the numbers as a check on v3-dev conclusions, not as an unbiased estimate.

**11.1 Setup.** Code copy `$PROJ/resume_v4/code` = rsync of this worktree (Part 2 + Part 3 + the merge-mask fix of 10.0); md5 identical to the worktree: `partition.py` 2546c583cb59129956efd8278e33aedc, `labels.py` 5f261c2dd8bab53a056eec95c0bd3906, `run_meal.py` d92c7de1a984433a4ef4db622ff662f3, `final_synth_run.py` b069a9ba1e888a6e320da4b8c4eb4db7. Scripts (new, in `scripts/bouchet/`): `v4_single_look.sh` (guard file `$PROJ/resume_v4/v4_submitted`; a second run is refused, tested), `v4_synth.sbatch`, `v4_report.sbatch`. All 50 v4 scenes (175 GT items), poses arkit, oracle names, 25 shards per array. Jobs: **33065231** (GT masks, rungs R2, R2n, R2m, all 25 tasks COMPLETED), **33065232** (SAM 3 masks `resume_synthstack/out/sam_v4/scans`, rungs R2sam, R2msam, COMPLETED), **33065233** (afterany report job, wrote the tables below). No scene errors in any log (50/50 scenes per rung). Bulk output `~/scratch_cpsc4900/cpsc4900_njl36/resume_v4_out/{gt,sam}` (per-scene work dirs removed; 253 files), tables `$PROJ/resume_v4/tables/*.md`, archive `$PROJ/resume_v4/v4_results.tgz`. **R2mn (both flags together) was NOT run**: it needs a new entry in `final_synth_run.RUNGS` (code change; code frozen), so the combination and its fragmentation rate are unmeasured. The no-flag baseline R2 is reproduced from the same code copy.

**11.2 Headline (v4, GT masks; median APE %, change vs R2 = scene-clustered paired bootstrap on the items matched in all three rungs, 10000 resamples, seed 0).**

| rung | GT items matched / 175 | median APE, own matched set (dropped convention) | median signed | median APE, unmatched = 100 % (175) | common set (162): median APE, change vs R2 [95 % CI] | common set, unmatched = 100 % (175): change [CI] | scene total median APE / signed (50 scenes), change |
|---|---|---|---|---|---|---|---|
| R2 (default) | 162 | 38.0 | -11.8 | 44.7 | 38.0 | 44.7 | 19.2 / -11.6 |
| R2n `--partition nearest` | 162 | 35.6 | -6.2 | 40.4 | 35.6, -2.3 [-7.7, +1.1] | 40.4, -4.3 [-7.9, +0.5] | 17.0 / -5.8, -2.2 [-5.6, +0.2] |
| R2m `--merge instance` | **172** | 33.6 | -13.1 | **35.2** | 34.6, **-3.4 [-11.3, -0.4]** | 35.2, **-9.5 [-18.9, -2.5]** | 19.2 / -11.6, +0.0 [-1.0, +1.5] |

Subsets (common 162 set, dropped convention; median APE R2 / R2n / R2m, change vs R2 in brackets):

| subset | n | R2 | R2n | R2m |
|---|---|---|---|---|
| isolated | 76 | 26.4 | 29.7 (+3.3 [+0.0, +7.3]) | 24.4 (-2.0 [-9.5, +0.0]) |
| stacked | 86 | 49.0 | 42.0 (-7.0 [-11.8, +0.0]) | 44.1 (-4.8 [-13.3, +0.0]) |
| plate | 86 | 39.2 | 39.2 (+0.0 [-3.0, +4.2]) | 30.9 (-8.3 [-23.4, -1.1]) |
| bowl | 76 | 37.6 | 34.3 (-3.3 [-11.7, +1.9]) | 37.6 (+0.0 [+0.0, +2.2]) |
| rigid (nv3d) | 64 | 29.5 | 30.1 (+0.5 [+0.0, +4.9]) | 22.5 (-7.1 [-14.6, -0.1]) |
| soft / pile | 66 | 26.1 | 21.7 (-4.4 [-12.3, +3.0]) | 26.1 (+0.0) |
| non-leaf | 148 | 33.6 | 32.0 (-1.7 [-6.2, +2.3]) | 29.9 (-3.7 [-9.6, -0.2]) |

With unmatched = 100 % (175): isolated 26.5 / 29.9 / 25.5, stacked 54.6 / 53.1 / 42.0 (R2m -12.6 [-24.8, -1.9]), plate 51.0 / 51.0 / 30.7 (R2m -20.2 [-32.3, -2.7]), bowl 40.2 / 36.5 / 38.9, rigid 37.8 / 37.8 / 26.4 (R2m -11.4 [-31.5, -2.1]), soft 26.1 / 22.2 / 26.1. Leaf items (14, the GT-definition issue of 9.4) are 926 % APE in all rungs and are excluded in non-leaf. Full tables: `$PROJ/resume_v4/tables/{plated_gt,plated_gt_u100,partition_report}.md`.

**11.3 `--partition nearest` (R2n).** 15 of 50 scenes have a pile group (39 of 165 items in groups); items outside a group that differ from R2: 0; pile conservation: 0 groups differ. Per-item median APE -2.3 [-7.7, +1.1] (not significant), signed bias -11.8 -> -6.2, scene total median 19.2 -> 17.0 (signed -11.6 -> -5.8), the same picture as v3 dev (neutral median, bias and total closer to GT). Isolated items (no pile, but touched by a group scene) get worse, +3.3 [+0.0, +7.3] with 13 worse vs 4 better, rigid +0.5; stacked and soft improve (-7.0, -4.4). Grouped items by kind pair (median APE R2 -> R2n): all grouped 49.2 -> 34.0 (signed -12.4 -> +6.6), leaf+rigid+soft 67.8 -> 36.1 (n 4), rigid+soft 25.5 -> 17.8 (13), soft 7.5 -> 26.9 (2), sauce+soft 60.0 -> 61.4 (6), leaf+soft 249.5 -> 406.7 (14, leaf GT issue). Conclusion unchanged from PARTITION.md 9.8: opt-in; no default change.

**11.4 `--merge instance` (R2m / R2msam), fragmentation.** (`eval.merge_report`; split = GT items carried by >= 2 pipeline items.)

| masks | rung | GT items matched | split GT items | pipeline items | not matched: merged / dropped / other |
|---|---|---|---|---|---|
| GT | R2 | 162 | 0 | 165 | 11 / 0 / 2 |
| GT | R2n | 162 | 0 | 165 | 11 / 0 / 2 |
| GT | R2m | **172** | 0 | 176 | 0 / 0 / 3 |
| SAM 3 | R2sam | 117 | 13 | 134 | 15 / 0 / 43 |
| SAM 3 | R2msam | 125 | 14 | 144 | 13 / 0 / 37 |

GT masks: R2m evaluated 13 touching same-name pairs, kept 12 apart; all 11 wrongly merged GT items are recovered (matched 162 -> 172), fragmentation 0 -> 0. The recovered items are what moves the numbers: the 100 %-convention median falls 44.7 -> 35.2 (-9.5 [-18.9, -2.5]); on the common 162 items the change is -3.4 [-11.3, -0.4] with 1 worse / 10 better (the separately carved items change in volume, since the scene total is unchanged at 19.2 / -11.6). Own-matched-set median 38.0 -> 33.6 (not paired). Compared with v3 dev (GT masks: matched 135 -> 140, 100 % median 24.8 -> 24.7): the effect is larger on v4 (11 wrongly merged GT items vs 6 on v3); I did not investigate why. SAM 3 masks (fixed `load_masks`, 10.0): matched 117 -> 125, 100 %-convention median **76.4 -> 54.9 (-21.6 [-35.7, -0.0])**, but per-item median APE on the common 117 is flat (26.7 -> 26.6, -0.1 [-7.5, +2.4]; rigid -5.1 [-12.3, +0.0]) and the own-matched-set median rises 26.7 -> 30.1 because the newly matched items are poor; **fragmentation 13 -> 14 of 175 GT items (+1 split), pipeline items 134 -> 144**; R2msam evaluated 60 touching pairs, kept 12 apart; scene total median 19.0 -> 19.0, signed -8.5 -> -8.9 (+0.0 [-0.8, +1.7]). SAM subsets (common 117, R2sam -> R2msam): isolated 23.4 -> 22.3, stacked 38.1 -> 38.1, plate 21.4 -> 20.4, bowl 38.1 -> 38.9, soft 18.3 -> 18.3. The 43 -> 37 "other" unmatched are SAM misses and remain.

**11.5 Reading and caveats.** (1) Merge: the matched-count gain reproduces on v4 (GT +10, SAM +8; v3: +5 / +9) with essentially no added fragmentation (GT 0, SAM +1; v3: 0 / +2), and the per-item median on the common set improves with GT masks and is flat with SAM 3; the headline gain is the recovery of merged items. Still opt-in (not default): the SAM single-item behaviour is unverified (10.4), the newly matched items are estimated poorly, and v4 is not pristine. (2) Partition: v4 repeats the v3 pattern (neutral median, better bias and scene total) with no subset significantly worse (isolated +3.3 [+0.0, +7.3] is borderline); opt-in, unchanged default. (3) Not measured: the combination (needs a `RUNGS` entry), real stacked scans (none), a joint effect of merge then partition. (4) CIs with a bound at exactly +0.0 arise because few scenes carry an affected item (15 pile scenes for partition).
