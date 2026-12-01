# N5k single-view dish-mass scatter: diagnosis and fix

2026-12-01, branch nov-checkpoint. Pre-registration `SCATTER_PREREG.md` (committed before any arm was scored; one amendment, a control arm, added after the first S1 look). Code `pipeline/eval/n5k_scatter.py` (diagnostics `diag`, arms `arms`), `n5k_scatter_report.py` (tables, PNGs). Raw: `scatter/tune_diag.json`, `scatter/tune_arms.json`, `scatter/tune_report.json`, `scatter/scatter_tables.json`, figures `scatter/fig1..3_*.png`. CPU only, stored SAM 3 label maps (B0, Qwen3-VL-8B names) and stored depth, no GPU, no OpenAI, nothing fit on N5k.

## Verdict

**The mass scatter is mostly the support surface under the food, not calibration, not density, not the masks.** B0 measures food height above a plane through a ring of pixels around the food. N5k plates and trays are not flat (concave, sagging), so that plane sits above or below the real floor by a few millimetres that change from dish to dish. A 12 mm median-thick food layer (true mass / density / area) turns a +-6 mm height error into a +-50 % mass error, worst on thin dishes. Replacing the plane by a floor interpolated through the same ring pixels (S1, zero-shot, no new constant) cuts the median mass error on TUNE from 31.9 % to 21.0 % (paired median CI excludes 0) and the robust SD of the log mass ratio from 0.42 to 0.34. Median dish kcal APE goes 52.5 to 42.3 on TUNE, but that kcal gain is not significant at n = 100 (paired median CI [-21.5, +6.3]) because the kcal/g and composition floor (30.6 % with true mass on TUNE) now dominates.

**TEST was NOT scored.** The pre-registered pick is S1 (it meets the TUNE rule), but the Bouchet session returned `Permission denied (keyboard-interactive)` after TUNE seg + depth and only 163 of 507 TEST depth frames had been copied, and the TEST SAM label maps (`runs/test/seg`, 9.7 MB) were never copied. Per the rules I stopped at the first denial. The B0 TEST number (46.9 %) stands; there is no TEST number for S1. Command to finish it is at the end.

## 1. Depth and geometry sanity (TUNE, 100 dishes; median [p10, p90])

| check | value | reading |
|---|---|---|
| raw depth, median over valid pixels | 3538 [3434, 4011] units | 1e-4 m per unit gives 35 cm, the rig height. Units correct (no mm-stored dish in TUNE). |
| camera to counter plane (border band fit) | 40.9 [40.6, 40.9] cm | stable rig, plane RMS 1.3 mm, tilt 0.5 deg |
| ring plane height above the counter | 53 [48, 63] mm | the support is the tray / plate about 5 cm up |
| camera to ring plane | 35.5 [34.6, 36.0] cm | **matches the paper's 35.9 cm to the dish plane within 1 %**, which is the distance the paper's 5.957e-3 cm2/pixel refers to; so f = 465 px is consistent with the rig geometry. A remaining pixel-area error would be a global scale (a few %), not scatter. |
| ring pixel RMS about the ring plane | 1.6 [1.4, 1.8] mm | depth noise level |
| ring pixels within 3 mm of the ring plane | 46 % [27, 75] | **the surface around the food is often not a plane** |
| ring plane tilt | 0 [0, 1.8] deg | |
| food pixels without depth | 3.8 % [1.3, 7.4] | small; glossy cups up to about 50 % (see tails) |
| detected "dish" component | 36.7 [27.7, 38.5] cm diameter | this is the square tray, not the plate. `dish_volume`'s rim (86 mm) is the tray plus heaped food, which is why the earlier container volume (V2) did not help. A plate diameter check against 25-27 cm could not be done (no RGB copy local; the camera-distance check above is the one used). |

Correlation of log(pred/true mass) with the geometry columns (Spearman, B0): counter-plane distance +0.01, counter tilt -0.12, counter RMS +0.07, ring tilt -0.02, ring RMS -0.01, invalid-depth fraction of food -0.06. **No calibration or sensor quantity explains the scatter** (fig1). What does correlate: median food height over the ring plane +0.48, fraction of food pixels below the ring plane -0.37, ring height over the counter -0.33, fraction of SAM pixels within 10 mm of the plane -0.43, i.e. the surface reference.

## 2. Volume versus density (diagnostic: uses GT ingredient lists and masses)

Density oracle = table density of the TRUE ingredient mix (same `estimate_mass` rules, L1) times our B0 envelope volume.

| quantity (B0, TUNE, 99 dishes with volume) | value |
|---|---|
| SD of log(pred / true mass), B0 | 0.57 |
| SD of log(V_union x true-mix density / true mass), i.e. **perfect density, our volume** | **0.51** |
| median mass APE, B0 / with perfect density | 31.9 % / 32.7 % |
| SD of log(our density / true-mix density) | 0.42 |
| median true mean thickness (true volume / mask area) | 12.2 mm; ours 15.1 mm |
| corr of log true thickness with log our thickness | **0.35** (height barely informs; mask area alone correlates 0.72 with log true mass, our volume 0.77) |
| additive height residual (V_union - true vol) / area | median +2.4 mm, SD 6.6 mm |

Perfect density removes almost none of the scatter (0.57 to 0.51, median APE unchanged); the volume (height) channel is the error. This agrees with the earlier oracle finding that correct names do not help. By food type (GT ingredients, at least 50 % of mass; B0 robust SD of the log ratio): fruit 0.21 (n 10), mixed 0.28 (31), grain 0.49 (10), meat/fish/egg 0.50 (21), veg 0.63 (17), leafy 0.68 (7), liquid/dairy 1.19 (2, n too small). By mass tercile: high 0.31, mid 0.40, **low 0.68**: scatter is additive-height driven, so it is largest on thin and light dishes. Ring surface class: ring at tray level (85 dishes) 0.36, ring at counter level (8) 0.88, ring on a rim or raised (7) 1.11. Tails that no geometry rule fixes from a top view: a glossy juice cup sitting on the counter with the liquid surface 11 cm above the ring (liquid floor invisible, half its pixels have no depth; mass APE 313 % B0, 882 % S1), and an oatmeal bowl with food below the rim (volume 0). Two dishes in 100; they drive the mean APE but not the median.

## 3. Mask coverage

Compared with "everything more than 10 mm above the ring plane inside the tray" (R10): SAM food covers 94 % of R10 (median; p10 48 %), 21 % of SAM pixels lie outside R5 (37 % outside R10, thin or flat food). The volume above R10 but outside the SAM masks is 2.7 % of V_union (median; p75 16 %, p90 63 %); the large cases are bowl and plate rims and other containers, which a plate-plane mask counts as food. So SAM is not missing food in the typical dish, and a plane-based mask would add rims, not food. This agrees with MASS_RESULTS (bookkeeping fixes did not move kcal). A plate-plane food mask was therefore **not** tested as an arm.

## 4. Fix tested on TUNE (pre-registered S1; control and sensitivity runs listed)

S1 = floor under the food interpolated linearly from the same ring pixels B0 uses (5-25 px outside the food, within +-20 mm of the B0 plane), per-pixel thickness, same pricing. Control S1n = S1 code with the floor left at the plane (isolates the floor from the per-pixel volume code). S1r15, S1r40 = ring width sensitivity.

| arm | kcal APE median | kcal mean | within 10 % | mass APE median | mass mean | mass within 10 % | mass bias | O-mass (true mass) | zero-volume items |
|---|---|---|---|---|---|---|---|---|---|
| S0 = B0 | 52.5 | 73.3 | 13 | 31.9 | 48.5 | 23 | +10.6 | 31.6 | 103 |
| S1n (control) | 52.6 | 82.7 | 15 | 28.5 | 52.5 | n/a | +9.3 | 31.4 | 95 |
| **S1 (pick)** | **42.3** | 77.0 | 16 | **21.0** | 44.2 | 22 | +11.6 | 30.6 | 25 |
| S1r15 | 40.6 | 75.4 | 15 | 22.6 | 42.9 | n/a | +8.8 | 31.2 | 28 |
| S1r40 | 42.8 | 77.7 | 14 | 22.3 | 44.5 | n/a | +12.2 | 31.1 | 27 |

Paired dish bootstrap, S1 minus S0 (95 % CI): kcal APE median -10.2 [-21.5, +6.3], kcal APE mean +3.6 [-13.9, +30.7]; mass APE median -10.9 [-18.7, -1.9], mass APE mean -4.3 [-14.7, +9.2]. 54 % of dishes have a lower kcal APE, 55 % a lower mass APE. Robust SD of the log mass ratio: S0 0.42, S1n 0.41, S1 0.34. By true-mass tercile the median mass APE goes low 41 to 24 %, mid 38 to 20 %, high 23 to 20 %; by food type veg 41 to 16 %, leafy 48 to 24 %, grain 56 to 26 %, meat 42 to 31 %, mixed 21 to 19 %; fruit gets worse (16 to 24 %, n 10).
Post-hoc, labelled as such: the one juice-cup dish contributes 882 % to the S1 mean; without it (S1 minus S0, 99 dishes) mean kcal APE is 68.7 to 59.9, paired CI [-15.5, -1.8], median 52.3 to 42.2.

Reading: the floor is the cause of the mass gain (S1n unchanged at 52.6 kcal median; the same gain shows with three ring widths, 15 / 25 / 40 px). The earlier exploration (SCATTER_PREREG) found global quadric surfaces and wider rings worse, so it is the local interpolation that works, not "a better plane". Pick rule (gain at least 2 points on the median and the median not worse): met. Honest strength: mass gain significant on TUNE, kcal gain consistent in direction and size across ring widths but not significant at n = 100; no TEST confirmation.

S2 was not defined: the two remaining diagnosable failures (liquid or food below the rim in a deep container) occur in about 2 of 100 dishes, are not identifiable from the surface alone, and any rule for them would be fit on two examples. Not scored, not claimed.

## 5. Distance to < 10 % (TUNE for S1; TEST B0 oracle floors for reference)

| | median dish kcal APE |
|---|---|
| goal | < 10 % |
| B0, TEST (506 dishes) | 46.9 % (true mass 20.8 %, true kcal/g 35.0 %) |
| B0, TUNE (100) | 52.5 % (true mass 31.6 %, true kcal/g 31.9 %) |
| S1, TUNE | 42.3 % (true mass 30.6 %, true kcal/g = mass APE 21.0 %) |

After S1 the single-view mass error is about 21 % median on TUNE and the kcal/g plus composition floor is about 31 %. Both must fall below 10 % and neither is close: mass needs the thin-layer and bowl cases solved, and kcal/g needs per-segment pricing of mixed dishes solved. S1 does not change that composition floor (30.6 vs 31.6 on TUNE).

## What this does not show
- TUNE only, 100 dishes: the CI half-widths on paired kcal differences are 15-20 points. No TEST number; S1 may not carry over.
- One diagnostic uses GT (density oracle, thickness comparison); table-density noise is inside the "height residual" (a 0.3 log density error on 12 mm is about 4 mm), so the 6.6 mm SD is an upper bound on the surface error.
- Single overhead frame from the N5k rig; the orbit pipeline fits a support surface from many views, so the mapping is the lesson that a flat ring plane is a poor model of a plate floor, not these numbers.
- Food-type groups have 2-31 dishes each.
- The TRAIN-split dishes beyond TUNE were not used: they have no stored SAM output and SAM needs the GPU.

## Finish TEST (needs a fresh Duo login)
On Bouchet, from the pipeline dir with the cluster venv, CPU only (`OMP_NUM_THREADS=1`):
`python -m eval.n5k_scatter arms $N5K/ $N5K/imagery/realsense_overhead runs/test/seg results/n5k_e2e/test_ids.txt scatter/test_arms.json --keys S0,S1`
(the DEPTH_DIR argument is the directory holding `<dish>/depth_raw.png`), then score S1 minus S0 with `eval.n5k_mass_report.arm_stats` and `paired` (kcal APE mean and median, mass APE) and add the result here. This is the one pre-registered TEST look for S1.
