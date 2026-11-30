# Zero-shot density improvements (Z2 packing, Z3 multi-source table, Z4 global scale): NULL, nothing adopted

Pre-registration `ZEROSHOT_PREREG.md` (commit 7b04e8e5, before any fit). Code: `pipeline/eval/zeroshot.py` (all arms, `tune` / `test` / `coverage` / `posthoc` / `report`), `pipeline/eval/fndds_cup_density.py` (Z3 source builder), `pipeline/foodscan/multisource.py` (Z3 lookup, opt-in matching levels). Outputs: `zeroshot_tune.json` (TUNE out-of-fold, fitted parameters, decision arm), `zeroshot_test.json` (TEST, scored once), `zeroshot_coverage.json` (every Z3 name change with provenance), `zeroshot_posthoc_z3w.json`. Data added: `data/density/fndds_cup_density.csv` (4,133 FNDDS codes, per-code portion strings and gram weights), `data/density/ausnut_density.csv` (3,609 AUSNUT 2023 density rows), `data/density/fndds_cup_density_wb.csv` (post-hoc corrected variant). CPU only, `OMP_NUM_THREADS=4`.

## Answer

**No zero-shot arm helps. The pre-registered decision rule picked no decision arm: on TUNE (out of fold, VLM names, M endpoint) every single arm was no better than L1 on (median + mean) / 2 (L1 27.9; Z2 28.6, Z2s 27.9 (the fit collapsed to the identity), Z3f 30.5, Z3m 30.6, Z4g 28.1, Z4k 28.1), so no combination was built and nothing was adopted.** Defaults are unchanged (`SETTINGS["matching"]` = "L1"); nothing was wired as a default. TEST was then scored once for all arms, for the record: no arm has a CI that excludes 0 in the good direction on the deployed endpoint (M, VLM names), and Z4k is significantly WORSE on the mean and p90 there (+6.4 [+2.1, +11.6] mean). The only significant improvements anywhere are Z2 / Z2s on the MEAN of mass at oracle names (M, TEST: -2.6 [-5.0, -0.6] and -2.9 [-5.6, -0.8]), which TUNE does not support (Z2 median and mean on TUNE oracle M: -1.3 [-4.2, +1.7] / -1.2 [-2.4, -0.1], but with VLM names the same fitted rule is the identity) and which comes with a point-estimate median regression (+1.3 / +1.0); not eligible, not adopted.

Baselines reproduce earlier work: L1 TEST VLM M 19.9 / 31.4 / 67.6 (median / mean / p90; matches mass_model 19.9 and E1 H0 19.6 / 30.5); TEST oracle D 13.4 (MASS_BUDGET 14.2 over both halves).

## What each arm is (frozen in the PREREG)

- **Z2** (packing-conditioned density): gate kind in {pieces, pile}; cue = fill ratio = carved volume / (footprint x height) = `hull_feat.fullness` (the pipeline stores it as `fill_ratio`; the MF3D eval recomputes it from the stored geometry because `items_F.json` does not keep `hull_feat`); ln factor = clip(a + b (ln fill - ln fill0), +-0.4), b in [0, 1.5], grid-fit on TUNE to minimise mean |ln error| at the M target. Z2 = a, b free; Z2s = a = 0. Fitted on all TUNE: oracle names a = -0.05, b = 0.20 (Z2) and b = 0.30 (Z2s); VLM names a = 0, b = 0 for both (the best monotone rule was "do nothing", so VLM-name Z2 rows are exactly the table).
- **Z3** (multi-source table): L1 table + USDA FNDDS household-measure portion weights with a volume unit (grams per cup / tbsp / tsp / fl oz / cubic inch -> g/mL, median per FNDDS code) + AUSNUT 2023 density column, matched only through the existing L1 FNDDS matcher's exact-head rule; exact-named table rows are averaged geometrically with the external value, proxy / fuzzy / median rows are replaced by it. Z3f = L1 + FNDDS + AUSNUT; Z3m = L1d (FAO/INFOODS rows) + FNDDS + AUSNUT; Z3o = FNDDS only (sensitivity, added, not decision-eligible). No MF3D value read to build or match.
- **Z4** (offline global scale): ln s = median of (ln w - ln table) over TUNE M-target rows; Z4g one global scale (oracle -0.039, VLM -0.013, i.e. x0.96 / x0.99), Z4k one per kind (kinds with < 10 TUNE rows fall back to global). Per-kind fits (ln s), oracle: pile +0.134, solid -0.180, single +0.006, pieces -0.084, puree +0.062; VLM: pile +0.334, single -0.001, pieces -0.118 (solid / puree fall back to global).
- Endpoints: **D** = density APE at the measured volume = end-to-end mass APE at the measured volume (identical quantity; plausible objects only), **M** = end-to-end mass APE at the pipeline's stored carved volume (all objects). Paired category-cluster bootstrap, 5,000 resamples, arm minus L1, negative = better. Tables show median / mean / p90 APE and the three differences with 95 % CIs, and the point estimates with the 35-38 alias-shaped categories removed from scoring.

## Z3 sources and coverage added

| source | what was used | rows | licence / access |
|---|---|---|---|
| USDA FNDDS 2019-2020, FoodData Central survey CSV release 2022-10-28 (`food_portion.csv`, `survey_fndds_food.csv`; sha256 of the zip e9a10d13...b958) | portion strings of the form "<n> cup / tablespoon / teaspoon / fl oz / cubic inch[, modifier]" with gram weight; density = grams / mL; median per food code | 22,710 portion rows -> 4,133 codes with at least one accepted volume portion | public domain (USDA) |
| FSANZ AUSNUT 2023 Food measures (xlsx, rows with Descriptor 1 = "density") | density g/mL as published | 3,609 foods | public (FSANZ) |
| FAO/INFOODS Density DB v2.0 | the existing 15 L1d rows, unchanged (arm Z3m only) | 15 | public (FAO) |

Per-row provenance: `fndds_cup_density.csv` keeps the FNDDS description and every portion string with its gram weight; every changed name in `zeroshot_coverage.json` records which source(s) set it and whether the table value was averaged or replaced. Names whose density changes under Z3f (unique names): MF3D oracle 68 of 101 (40 replaced proxies, 28 averaged with an exact row), MF3D VLM 80 of 154, Nutrition5k ingredients 337 of 551 (267 replaced, 70 averaged; FNDDS only 126, AUSNUT only 69, both 142). Z3m adds 1-15 names (FAO rows). MF3D objects whose price changes: 157 of 290 (83 TUNE, 71 TEST). That is far more reach than the FAO rows had (2-4 MF3D names), and is the reason the effect is measurable at all.

## TUNE (146 objects / 45 categories; fitted arms out of fold, grouped 10-fold; Z3 has no fitted parameter)

**TUNE, oracle names, D: density APE at the measured volume (= mass APE at measured volume); n = 124, 45 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 15.3 / 22.5 / 40.4 | | | | |
| Z2 | 15.9 / 22.6 / 39.9 | +0.7 [-1.9, +3.4] | +0.2 [-0.9, +1.2] | -0.5 [-7.2, +3.9] | -0.2 / +0.1 |
| Z2s | 17.2 / 22.9 / 44.2 | +2.0 [-0.4, +3.8] | +0.4 [-0.6, +1.5] | +3.8 [-4.6, +7.8] | +0.0 / -0.2 |
| Z3f | 21.3 / 25.7 / 48.8 | +6.0 [+0.7, +11.6] | +3.2 [+0.8, +6.0] | +8.4 [+0.0, +12.1] | +7.5 / +4.1 |
| Z3m | 21.3 / 25.7 / 48.8 | +6.0 [+0.7, +11.6] | +3.2 [+0.8, +6.0] | +8.4 [+0.0, +12.1] | +7.5 / +4.1 |
| Z4g | 16.1 / 22.2 / 41.5 | +0.8 [-1.5, +2.7] | -0.3 [-1.2, +0.6] | +1.1 [-8.4, +2.6] | +1.3 / -0.2 |
| Z4k | 15.5 / 21.6 / 41.3 | +0.2 [-3.3, +4.5] | -0.9 [-2.9, +1.3] | +0.9 [-17.0, +5.3] | +0.7 / -0.4 |
| Z3o | 21.3 / 25.7 / 48.8 | +6.0 [+0.7, +11.6] | +3.2 [+0.8, +6.0] | +8.4 [+0.0, +12.1] | +7.5 / +4.1 |

**TUNE, oracle names, M: mass APE at the pipeline's stored carved volume; n = 127, 45 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 20.6 / 32.8 / 58.6 | | | | |
| Z2 | 19.3 / 31.6 / 54.6 | -1.3 [-4.2, +1.7] | -1.2 [-2.4, -0.1] | -4.0 [-18.3, +3.8] | -0.7 / -1.9 |
| Z2s | 20.7 / 32.4 / 60.5 | +0.0 [-3.0, +3.2] | -0.4 [-1.7, +0.9] | +1.9 [-12.1, +10.4] | -0.2 / -1.6 |
| Z3f | 25.8 / 35.9 / 56.2 | +5.2 [+0.4, +11.5] | +3.1 [+0.7, +5.7] | -2.4 [-6.6, +8.4] | +7.9 / +4.0 |
| Z3m | 25.8 / 35.9 / 56.2 | +5.2 [+0.4, +11.5] | +3.1 [+0.7, +5.7] | -2.4 [-6.6, +8.4] | +7.9 / +4.0 |
| Z4g | 19.5 / 32.1 / 56.0 | -1.1 [-3.2, +2.3] | -0.7 [-1.6, +0.2] | -2.6 [-8.2, +2.0] | -0.1 / -0.5 |
| Z4k | 19.6 / 33.0 / 59.6 | -1.0 [-4.5, +3.9] | +0.2 [-2.8, +3.8] | +1.1 [-15.1, +11.5] | +2.2 / +2.4 |
| Z3o | 25.8 / 35.9 / 56.2 | +5.2 [+0.4, +11.5] | +3.1 [+0.7, +5.7] | -2.4 [-6.6, +8.4] | +7.9 / +4.0 |

**TUNE, vlm names, D: density APE at the measured volume (= mass APE at measured volume); n = 124, 45 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 19.7 / 27.9 / 59.7 | | | | |
| Z2 | 20.1 / 28.0 / 61.1 | +0.4 [+0.0, +2.8] | +0.1 [-0.2, +0.5] | +1.3 [+0.0, +2.2] | +1.5 / +0.1 |
| Z2s | 19.7 / 27.9 / 59.7 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z3f | 23.4 / 28.4 / 57.3 | +3.7 [-1.7, +10.1] | +0.6 [-1.4, +2.9] | -2.4 [-8.8, +4.9] | +2.6 / +0.6 |
| Z3m | 23.4 / 28.6 / 57.3 | +3.7 [-1.7, +10.1] | +0.8 [-1.2, +3.0] | -2.4 [-8.5, +11.9] | +2.6 / +0.9 |
| Z4g | 19.4 / 27.9 / 60.8 | -0.3 [-1.7, +1.9] | +0.0 [-0.4, +0.4] | +1.1 [-2.7, +1.1] | +0.7 / +0.2 |
| Z4k | 15.5 / 27.1 / 64.8 | -4.2 [-12.6, +1.8] | -0.7 [-4.5, +3.8] | +5.1 [-8.2, +18.5] | -1.6 / +1.6 |
| Z3o | 23.4 / 28.4 / 57.3 | +3.7 [-1.7, +10.1] | +0.6 [-1.4, +2.9] | -2.4 [-8.8, +4.9] | +2.6 / +0.6 |

**TUNE, vlm names, M: mass APE at the pipeline's stored carved volume; n = 127, 45 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 20.7 / 35.1 / 66.6 | | | | |
| Z2 | 22.0 / 35.2 / 67.8 | +1.4 [-0.8, +3.0] | +0.1 [-0.3, +0.5] | +1.2 [+0.0, +2.0] | +1.8 / +0.1 |
| Z2s | 20.7 / 35.1 / 66.6 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z3f | 24.6 / 36.3 / 75.0 | +4.0 [-2.8, +10.1] | +1.2 [-0.8, +3.4] | +8.4 [-8.0, +13.9] | +1.1 / +1.5 |
| Z3m | 24.6 / 36.5 / 75.8 | +4.0 [-2.8, +10.1] | +1.4 [-0.6, +3.6] | +9.3 [-7.0, +15.5] | +1.1 / +1.7 |
| Z4g | 21.0 / 35.2 / 67.2 | +0.4 [-1.0, +1.8] | +0.0 [-0.4, +0.5] | +0.6 [-2.9, +1.1] | +1.2 / +0.3 |
| Z4k | 18.1 / 38.2 / 66.9 | -2.6 [-12.1, +2.4] | +3.0 [-3.4, +11.7] | +0.3 [-10.3, +28.4] | -3.1 / +7.4 |
| Z3o | 24.6 / 36.3 / 75.0 | +4.0 [-2.8, +10.1] | +1.2 [-0.8, +3.4] | +8.4 [-8.0, +13.9] | +1.1 / +1.5 |


## TEST (155 objects / 48 categories; parameters fitted on all TUNE and frozen; scored once)

**TEST, oracle names, D: density APE at the measured volume (= mass APE at measured volume); n = 134, 48 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 13.4 / 20.6 / 45.5 | | | | |
| Z2 | 13.3 / 19.7 / 44.9 | -0.1 [-1.8, +2.2] | -0.9 [-2.8, +0.7] | -0.6 [-13.9, +5.3] | -1.1 / -1.2 |
| Z2s | 14.3 / 19.4 / 42.5 | +0.9 [-1.5, +3.0] | -1.2 [-3.3, +0.5] | -3.0 [-16.6, +4.4] | +0.4 / -1.5 |
| Z3f | 14.1 / 20.9 / 40.0 | +0.7 [-2.3, +4.4] | +0.2 [-2.4, +2.4] | -5.5 [-18.8, +2.2] | +0.9 / -0.5 |
| Z3m | 14.3 / 21.6 / 46.9 | +0.9 [-2.0, +6.2] | +1.0 [-2.1, +4.1] | +1.4 [-16.1, +15.0] | +3.1 / +1.2 |
| Z4g | 12.8 / 20.7 / 45.5 | -0.6 [-2.7, +3.0] | +0.1 [-0.9, +0.9] | +0.1 [-5.7, +2.4] | -1.3 / -0.2 |
| Z4k | 16.4 / 23.6 / 54.6 | +3.0 [-1.0, +8.7] | +3.0 [+0.7, +5.2] | +9.1 [+0.7, +15.2] | +0.9 / +1.4 |
| Z3o | 14.1 / 20.9 / 40.0 | +0.7 [-2.3, +4.4] | +0.2 [-2.4, +2.4] | -5.5 [-18.8, +2.2] | +0.9 / -0.5 |

**TEST, oracle names, M: mass APE at the pipeline's stored carved volume; n = 139, 48 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 18.2 / 28.9 / 65.1 | | | | |
| Z2 | 19.5 / 26.3 / 58.0 | +1.3 [-2.5, +4.1] | -2.6 [-5.0, -0.6] | -7.0 [-20.8, +0.8] | +1.9 / -2.4 |
| Z2s | 19.2 / 26.0 / 55.8 | +1.0 [-2.4, +5.0] | -2.9 [-5.6, -0.8] | -9.2 [-20.6, +0.6] | +2.1 / -2.9 |
| Z3f | 17.9 / 27.9 / 57.2 | -0.3 [-4.3, +3.9] | -1.0 [-4.2, +1.3] | -7.9 [-26.8, +3.0] | -1.4 / -1.5 |
| Z3m | 19.2 / 28.6 / 57.2 | +1.0 [-4.0, +6.1] | -0.4 [-3.9, +2.8] | -7.9 [-26.1, +7.2] | +1.5 / +0.0 |
| Z4g | 16.8 / 28.3 / 59.3 | -1.3 [-3.3, +3.0] | -0.6 [-1.7, +0.3] | -5.8 [-7.2, +1.7] | -2.7 / -0.8 |
| Z4k | 19.0 / 30.5 / 72.3 | +0.8 [-6.1, +6.4] | +1.6 [-1.4, +4.4] | +7.3 [-12.2, +19.3] | -3.6 / +0.8 |
| Z3o | 17.9 / 27.9 / 57.2 | -0.3 [-4.3, +3.9] | -1.0 [-4.2, +1.3] | -7.9 [-26.8, +3.0] | -1.4 / -1.5 |

**TEST, vlm names, D: density APE at the measured volume (= mass APE at measured volume); n = 134, 48 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 15.9 / 24.3 / 55.1 | | | | |
| Z2 | 15.9 / 24.3 / 55.1 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z2s | 15.9 / 24.3 / 55.1 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z3f | 17.7 / 24.2 / 54.0 | +1.8 [-2.5, +4.2] | -0.0 [-1.9, +1.6] | -1.0 [-9.7, +3.9] | +1.3 / -0.6 |
| Z3m | 18.3 / 25.0 / 55.3 | +2.4 [-2.3, +6.3] | +0.8 [-1.7, +3.3] | +0.2 [-7.3, +9.4] | +4.1 / +1.1 |
| Z4g | 15.3 / 24.1 / 54.7 | -0.6 [-1.4, +1.1] | -0.2 [-0.5, +0.1] | -0.3 [-2.0, +0.7] | -1.0 / -0.3 |
| Z4k | 18.0 / 29.1 / 61.5 | +2.1 [-2.0, +9.0] | +4.8 [+1.3, +9.0] | +6.4 [+1.0, +31.9] | +0.3 / +2.9 |
| Z3o | 17.7 / 24.2 / 54.0 | +1.8 [-2.5, +4.2] | -0.0 [-1.9, +1.6] | -1.0 [-9.7, +3.9] | +1.3 / -0.6 |

**TEST, vlm names, M: mass APE at the pipeline's stored carved volume; n = 139, 48 categories**

| arm | median / mean / p90 | diff median [CI] | diff mean [CI] | diff p90 [CI] | alias-removed diff median / mean (point) |
|---|---|---|---|---|---|
| L1 | 19.9 / 31.4 / 67.6 | | | | |
| Z2 | 19.9 / 31.4 / 67.6 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z2s | 19.9 / 31.4 / 67.6 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 / +0.0 |
| Z3f | 19.5 / 31.2 / 67.6 | -0.5 [-3.5, +4.3] | -0.2 [-2.3, +1.7] | +0.0 [-6.4, +3.1] | -2.3 / -1.4 |
| Z3m | 20.3 / 31.9 / 67.6 | +0.4 [-2.9, +5.9] | +0.4 [-2.1, +3.2] | +0.0 [-5.5, +4.3] | -0.9 / +0.1 |
| Z4g | 20.4 / 31.1 / 65.6 | +0.5 [-1.5, +1.0] | -0.3 [-0.7, +0.0] | -2.1 [-2.4, +0.6] | -1.5 / -0.4 |
| Z4k | 20.4 / 37.8 / 85.1 | +0.5 [-5.7, +8.8] | +6.4 [+2.1, +11.6] | +17.5 [-0.1, +50.3] | -6.0 / +4.1 |
| Z3o | 19.5 / 31.2 / 67.6 | -0.5 [-3.5, +4.3] | -0.2 [-2.3, +1.7] | +0.0 [-6.4, +3.1] | -2.3 / -1.4 |


Z3f, Z3m and Z3o share TUNE oracle rows (the FAO rows touch no TUNE oracle name) and Z3f = Z3o on TEST (AUSNUT changes the same names as FNDDS).

## Per-arm reading

- **Z2 (packing).** No usable signal. With oracle names the fit is a weak slope (b = 0.2-0.3: denser when fuller); TUNE M improves slightly (median -1.3, mean -1.2 [-2.4, -0.1] for Z2), on TEST the M mean improves (-2.6 [-5.0, -0.6]) while the median moves the wrong way (+1.3 [-2.5, +4.1]); at D nothing. With VLM names (the deployed condition) the fit selected a = b = 0, so the arm is the table. The MASS_BUDGET bias ("whole produce 0.85-1.0 vs table 0.60-0.70", pile true/used 1.14-1.25) is a BETWEEN-name effect that the fill ratio need not separate: fill ranges 0.15-0.83 (median 0.59) inside pieces / pile. Post-hoc Spearman correlation of ln fill with the ln density error of the table (gated rows, M target): TUNE +0.04 (oracle, n = 89) / -0.09 (VLM, n = 96), TEST +0.40 (oracle, n = 73) / +0.35 (VLM, n = 74). So the sign the hypothesis predicts (fuller = denser than the table) shows up on the TEST categories but not on TUNE, and a rule fitted on TUNE cannot see it; fitting it on TEST would be using the held-out set, so it is a hypothesis for a fresh set, not a result. This matches the earlier mass_model null for shape features (compactness = this same cue).
- **Z3 (multi-source).** TUNE oracle names: significantly worse (D median +6.0 [+0.7, +11.6], mean +3.2 [+0.8, +6.0]; M +5.2 [+0.4, +11.5] / +3.1 [+0.7, +5.7]). TEST: no significant change on any statistic (best M VLM: median -0.5 [-3.5, +4.3], mean -0.2 [-2.3, +1.7]; oracle p90 improves by -7.9 [-26.8, +3.0], CI contains 0). Post-hoc, on the rows whose price changed (oracle names, plausible objects): TUNE 80 rows, median density APE 19.1 -> 26.0 (23 better, 46 worse); TEST 69 rows, 19.6 -> 24.7 (22 better, 30 worse). By kind (TUNE / TEST changed rows, median density APE L1 -> Z3): pieces 16.1 -> 27.6 / 23.0 -> 26.0, solid 13.3 -> 25.1 / 18.5 -> 22.1, pile 30.3 -> 27.6 / 29.0 -> 28.0, puree 13.3 -> 14.1 / 4.1 -> 3.1. The worst TUNE objects are pizza (36 -> 103 %; AUSNUT "Pizza, cheese, takeaway", a median of 14 tied rows, with `sandwich`, 74 -> 109 %), cabbage, croissant, nugget; the worst on TEST are taco / burrito (6-19 -> 27-37 %; FNDDS "Taco, NFS" 0.55 replacing the table's 0.80); the best are bacon (94 -> 37 %), papaya, chocolate. Reading: an external cup density of a raw / loose product (FNDDS "1 cup, sliced / chopped") is lower than the density at which MF3D plated pieces were weighed, which is exactly the packing effect Z2 was supposed to address, so Z3 pushes pieces the wrong way; and the exact-head match accepts entries whose composition differs from the scanned food (taco, pizza, sandwich).
- **Z4 (calibration).** Global scale is a no-op (x0.96 / x0.99): TEST VLM M median +0.5 [-1.5, +1.0], mean -0.3 [-0.7, +0.0]; oracle median -1.3 [-3.3, +3.0]. Per-kind scales fit on TUNE do not transfer across categories: pile +0.33 (VLM) is driven by TUNE categories and gives TEST M mean +6.4 [+2.1, +11.6], p90 +17.5 [-0.1, +50.3] (worse); same for D (mean +4.8 [+1.3, +9.0]). It reproduces the old finding that a constant per-kind scale on pile improved the median on the dev half and damaged the mean (MASS_BUDGET s.4).
- **Combinations**: none eligible by the pre-registered rule, so none built.

## Post-hoc: a parser bug and its correction (not decision-eligible)

The pre-registered modifier exclusion ("contains none of {... ice ...}") was run as a SUBSTRING test, which also excluded "diced", "sliced" and "juice" modifiers (the intent was whole words such as "with ice"). The pre-registered numbers above use the file as run (`fndds_cup_density.csv`, 4,133 codes). Corrected (whole-word) file: `fndds_cup_density_wb.csv`, 4,310 codes, matching level `L1zw`, evaluated post-hoc on TUNE and TEST (TEST had already been opened for the other arms, so this cannot be adopted). Z3w vs L1, median / mean / p90 APE (diff of median [CI]):

| split | names | endpoint | L1 | Z3w | diff median [CI] | diff mean [CI] |
|---|---|---|---|---|---|---|
| TUNE | oracle | D | 15.3 / 22.5 / 40.4 | 19.2 / 25.1 / 44.4 | +3.9 [-1.1, +10.6] | +2.7 [-0.3, +5.7] |
| TUNE | oracle | M | 20.6 / 32.8 / 58.6 | 24.3 / 34.9 / 56.2 | +3.7 [-1.4, +10.4] | +2.1 [-2.7, +6.6] |
| TUNE | VLM | D | 19.7 / 27.9 / 59.7 | 18.5 / 26.9 / 64.4 | -1.2 [-7.7, +6.5] | -0.9 [-4.3, +2.1] |
| TUNE | VLM | M | 20.7 / 35.1 / 66.6 | 23.4 / 34.9 / 75.8 | +2.7 [-7.3, +7.2] | -0.3 [-4.3, +3.4] |
| TEST | oracle | D | 13.4 / 20.6 / 45.5 | 14.1 / 20.9 / 40.0 | +0.7 [-2.3, +4.4] | +0.2 [-2.4, +2.4] |
| TEST | oracle | M | 18.2 / 28.9 / 65.1 | 17.9 / 27.9 / 57.2 | -0.3 [-4.3, +3.9] | -1.0 [-4.2, +1.3] |
| TEST | VLM | D | 15.9 / 24.3 / 55.1 | 17.7 / 24.2 / 54.0 | +1.8 [-2.5, +4.2] | -0.0 [-1.9, +1.6] |
| TEST | VLM | M | 19.9 / 31.4 / 67.6 | 19.5 / 31.2 / 67.6 | -0.5 [-3.5, +4.3] | -0.2 [-2.3, +1.7] |

The correction does not change the conclusion.

## Deviations from the PREREG

1. The substring "ice" bug above (as run; corrected variant reported post-hoc).
2. AUSNUT has no FNDDS code index. The PREREG said "mapping rule identical"; implemented as: rank AUSNUT food names with the same L1 scorer, take the median density of the rows tied at the top score, accept only if their head tokens equal the query's core tokens. With two external sources the external value is their geometric mean, which is then averaged (exact row) or substituted (proxy row) per the PREREG. AUSNUT densities are a food-level value, not always a cup-of-pieces bulk density (e.g. whole apple), so this mixes conventions; I did not test FNDDS-only versus AUSNUT-only separately beyond Z3o (FNDDS only), which gives identical TEST numbers to Z3f.
3. Z3o (FNDDS only) added as a non-eligible sensitivity.
4. A first call of `zeroshot test` crashed on a name-mapping bug before writing any file (no TEST number existed); fixed and rerun, TEST scored once.
5. `Z2`/`Z4` are applied in the eval as multiplicative factors on the table mass (identical to a density change at fixed volume); no switch was added to `estimate_mass` because no arm met even the TUNE bar. Z3 exists as opt-in matching levels `L1z`, `L1dz`, `L1zf`, `L1zw` (`SETTINGS["matching"]`), default unchanged.

## What this does NOT show

- Not that external density tables are useless: they are measured on "cup" conventions and MF3D weights were of plated pieces; the effect is measured on MF3D categories only, and Z3 changed 157 of 290 object prices, a few of them from poor exact-head matches (taco, pizza, sandwich, burrito) that a human-curated mapping (as with the 15 FAO rows) would avoid. A curated Z3 was not tested (the PREREG fixed an automatic rule so that no MF3D value could influence the choice).
- Not that packing does not matter: the TUNE-fitted rule is null, but the TEST categories show a positive fill-vs-error correlation (post-hoc, rho 0.35-0.40) that TUNE lacks, i.e. the cue may carry signal that 45 TUNE categories could not estimate; the cue was recomputed from the stored geometry (not the original `hull_feat` object); a cue that discriminates laid-out pieces from heaps (e.g. piece count or per-piece size) was not tried.
- Not that a global scale is useless on another dataset: Z4g is small because MF3D's median log error is near zero already; Z4k does not transfer across the TUNE / TEST category split.
- TUNE (146) and TEST (155) are small, 45 / 48 categories, 2-3 objects per category; CIs are wide (+-3-5 points on the median). A real 1-2 point effect would not be detectable.
- The L1 table was partly shaped on MF3D categories (alias tables), which flatters the baseline; the alias-removed point estimates are in the tables and do not reverse any conclusion.
- Nothing here uses user data; the arms are zero-shot by construction, but this study cannot say whether the pipeline would be better or worse on a new user's food.
- The PREREG's "mean-targeted" calibration was not run (Z4 is median-targeted); a mean-targeted scale could trim the tail (cf. mass_model post-hoc, mean -2 to -5 with GBM) but is not a Z4 result.

## Tests

Targeted: `pipeline/tests/test_multisource.py` (4 tests: default level untouched, proxy replacement with provenance, exact-head rejection of 'cinnamon roll' and 'food', portion parser incl. the substring deviation) pass. Defaults are unchanged (the only edits to existing modules are the new opt-in matching levels and a no-op branch in `DensityTable.lookup` when `matching.ext_sources()` is empty). The full laptop suite (`cd pipeline && OMP_NUM_THREADS=4 python -m pytest tests -q`) was started but did NOT finish: the laptop ran at load average about 125 from other processes (two unrelated pytest runs at 600+ CPU-minutes), and after about 50 minutes there was still no summary. A second run of the density / matching / mass / main-path subset (`test_density_table`, `test_matching_levels`, `test_mass_step`, `test_main_path`, `test_multisource`) was cut off by a 110 s timeout after 33 passing tests with no failure. So: no default changed, new tests pass, existing suite NOT re-verified in full; server tests not run (no server code touched).
