{{T2}}

Reading (N = 4 scan-item pairs, one run each): the adopted pipeline with the learned correction OFF is within 1.3 % of the handbook-density volume for three of four items and +9.2 % for the kiwi on the plate; median absolute error 1.8 % (mean 3.3 %). With the correction ON all four volumes are 21-31 % low. Mass with the adopted whole-item rule (kind `single`, material density 1.0 / 1.1 g/mL times the volume) is within +5.1 % / -5.2 % of the weighed mass (raw). This is consistent with the earlier real-scan result (2.1-3.5 % median over 4 items, REAL_AND_DEFAULTS.md, quoted) and says nothing new about accuracy: the truth volume is a handbook-density quotient and N = 4.

### 2.2 Frame subsets: precision of a single volume (T3)

{{T3}}

Reading: the spread over frame-grid phases (a label-free measure of how much a volume depends on which frames are used) is about 1 % CV (0.1-3.0 %, N = 4 phases per cell, 4 scan-item pairs), largest at 12 frames. The subset mean approaches the full-frame run from above: median absolute deviation 4.0 / 2.8 / 0.8 / 1.1 % at 12 / 24 / 48 / 96 frames (N = 4 pairs). So volume precision from frames is **about 1 % at 48 frames and does not improve at 96**; 12-24 frames cost a 3-4 % upward bias. The learned-correction output depends strongly on the frame count (kiwi, plate scan: 86.5 mL at 12 frames, 66.9 mL at all frames), another sign that it is not a stable function of the real geometry.

### 2.3 Repeat scans (T4)

{{T4}}

Reading (N = 2 scans): the same item volume differs between the two scans by 9.3 % (kiwi) and 3.7 % (sweet potato) at all frames (10-12 % and 5-8 % at fewer frames). The frame-subset noise (about 1 %) cannot explain this; the scans differ in support (plate 5-6 mm vs towel 5.0 mm dish lift, ring 8.5-10.2 vs 4.4-5.3 mm), camera distance (0.26 vs 0.40 m median), elevation (62 vs 77 deg) and azimuth coverage (376 vs 213 deg, 147 deg hole). Between-scan SD estimate (|difference| / sqrt 2, RMS over the two items) = 5.0 % (N = 2 differences, so itself very uncertain): this, not the 1 % phase CV, is the run-to-run precision a validation must be sized from (section 6).

## 3. The simulated findings on the real scans (step 3)

### 3(a) Gravity / up direction

Method (`eval.realcheck_gravity`, cluster job, all frames, N = 292 and 207 per-frame fits): for the raw ARKit poses and for the shipped refinement (`pose_refine` with run_meal's default kwargs and the stored food masks): fused cloud as run_meal fuses it, ungated table-plane fit (`gate_mode="fit"`), the shipped hard-gated plane (2 deg) and the forced gravity-horizontal plane through the lowest band (what the fallback uses); per frame the dominant plane of the frame's own depth points; support height under each item at its centre for the gravity plane, the gate-selected plane, the local ring estimate and the dish-rim up estimate (`posefix_arm_level` g2, tilt shift across the item radius).

{{T6}}

Reading (N = 2 scans, 4 item centres):
* **Up error.** The fused table normal is 0.79 / 0.35 deg from ARKit +Y with the raw poses and 0.18 / 0.28 deg after refinement. With no ground truth for "true up" this is an upper bound on the frame's up error if the table is level, so ARKit's gravity frame is within about 0.8 deg here, against about 2 deg (quoted) in the simulator. The shipped refinement does not worsen it (it uses +Y only inside a 2 deg gate that never fired).
* **Gate.** The 2-deg gravity fallback fired in 0 of 70 pipeline runs (34 base: tilt 0.12-0.40 deg; 6 each of `nosl`, `maskev`, `dish_a_p70`, `dish_s`: 0.14-0.37 deg; 6 `norefine`: 0.35-0.90 deg; 6 `noup` have no gate). The mechanism "refined frame rotated by about 2 deg, correct fit looks tilted, a horizontal plane is cut through a tilted table" is therefore **not active** on these real captures. With `up_hint=None` (no gravity at all, tag `noup`) the volumes are identical to base to 0.1 mL at all frames and within 1.1 % at 48 frames (T5, N = 12 matched runs: mean delta -0.13 %, SD 0.70 %).
* **Per-frame consistency.** Table height at the item centre across frames: with raw poses SD 6.9 mm and range 22.5 mm in the plate scan (the ARKit translation drift that REAL_AND_DEFAULTS.md quoted), 0.8 mm in the towel scan; after refinement 0.58 / 0.80 mm. Table-normal trend along the scan is -0.23 to +0.14 deg per 100 frames (no systematic rotation drift). Per-frame normals scatter (median 0.3-1.1 deg after refinement, p90 up to 1.7 deg) because a single frame sees a small patch; the fused value is the better estimate.
* **Support under the food for the three surfaces** (mm above the fused fitted plane, item centres): the gravity-horizontal plane is -1.2 to +0.5 mm, the gate-selected plane is the fit itself (0 by definition, the gate did not fire); the rim-normal plane shifts the support across the item radius by <= 1.7 mm (raw poses, N = 2 item centres with a rim estimate) and <= 0.43 mm (refined, N = 4); the plane-fit-versus-gravity shift across the radius is <= 0.7 mm. Even if the gate had fired, the volume effect of the 1.2 mm gravity-plane offset is about 1.2 mm x footprint (33 cm2) = 4 mL on the kiwi (4 %), less with refined poses. The dish-centre height error of the simulation is therefore not seen at a size that matters; what changes the support by millimetres is the **lift** (local ring 8.5-10.2 mm on the plate, 4.4-5.3 mm on the towel), which the adopted `dish_surface=flat` step already estimates (6.3 / 5.4 mm; 5.0 / 5.0 mm).
* **Ring support-local on the plate scan falls back** (status `fallback: ring spread 8.7 / 8.2 mm` raw, `views disagree 2.2 mm` / `ring spread 4.7 mm` refined; towel scan: `ok`). In the adopted configuration `support_local` and `dish_surface=flat` coexist and base equals `nosl` bit for bit at all frames (T5: delta +0.0 mL in all four pairs), i.e. the ring support has **no effect** in the shipped default on these scans; the effective lift correction is the flat dish step.
* **Caveats.** (i) Two scans, one device, one session; the table was assumed level (no spirit level), so 0.18-0.79 deg also contains the table's own tilt and plane-fit error. (ii) The third real scan (20261002) has no images; its stored fused cloud (96,609 points, fused from the raw ARKit poses of that session) gives a table normal 0.74 deg (coarse RANSAC, 25,105 inliers) and 0.69 deg (lowest 2 cm band, 25,292 inliers) from +Y, in line with the raw-pose values of the two imaged scans (0.79 / 0.35 deg; `results/realcheck/plytilt.json`, N = 1 cloud). (iii) Whether real ARKit rotation drift could reach 2 deg in a long handheld scan is not excluded by 19 s and 14 s scans.

### 3(b) Frozen dish-fit arm vs the adopted support surface

Run: `eval.realcheck_run --dish-arm a_p70` (the arm pre-declared as `a_pXX`, percentile 70, handed to run_meal through `dish_fn`) and `--dish-arm s` (the stock fit through the same hook, control); frames n = 48 (2 phases) and all; rows in T5 (tags `dish_a_p70`, `dish_s`).

* The hook control `dish_s` reproduces base to within 1.1 % in every cell (N = 12 matched runs: mean delta -0.54 %, SD 0.75 %; plate scan at all frames -0.7 / -0.5 %, because the hook always uses the curved form of the stock fit, towel scan +0.0 / -0.1 %).
* **Plate scan (white dish, N = 1 plate):** the arm found no clean rim circle (log: `axis: no clean rim circle (R 68 mm, mad 11.0 mm, arc 12/12)`), fell back to the stock surface, and the volumes equal the hook control (both 98.1 / 256.8 mL at all frames) and the base ones within 1.0 % (kiwi 98.8, sweet potato 258.0 mL). So on the only real plate the arm cannot be compared: it did not produce a different surface (0 of 1 plate scans fitted).
* **Paper-towel scan (not a dish):** the arm fitted a surface of revolution with a rim at 17.9 mm height, radius 70.3 mm, rim MAD 3.0 mm, 8 of 12 sectors, 25 radial bins, isotonic profile. The support under the food is raised by about 2.1 mm (kiwi: 7.0 mL / 32.8 cm2 = 2.1 mm) and 2.3 mm (sweet potato: 15.7 mL / 67.6 cm2 = 2.3 mm), the volumes fall 7.8 % and 6.3 % (kiwi 83.0 vs 90.0 mL, sweet potato 233.0 vs 248.7 mL, all frames, N = 1) and end at -8.3 % / -7.5 % from the handbook-density truth, against -0.5 % / -1.3 % for the adopted surface. The towel has creases and a slightly raised border; the arm's rim detector accepts them. (The difference is larger than the 1 % run-to-run CV but the truth is a handbook quotient: this is evidence that the arm *changes* the result on a non-dish, not that the adopted value is right.)
* Surface difference under the food: stock-vs-arm 0.0 mm (plate; same surface), 2.1-2.3 mm (towel); stock flat step 6.3 / 5.4 mm (plate), 5.0 / 5.0 mm (towel; identical values for both items suggest a lower bound in the flat model, not checked).
* Verdict: the real-scan evidence does not support adopting the arm and shows a failure mode (non-dish surface read as a dish). N = 2 scans; the simulated gain cannot be confirmed or refuted on a plate until a real plate is fitted.

### 3(c) Pose / depth arms and COLMAP SfM

Setup (`eval.realcheck_posearms`, N = 2 scans, one 48-frame subset each, phase 0): R0 = the shipped in-run refinement run explicitly (accepted in both scans); arms of the posefix harness registry run from R0 (a_icp, e_dn, b_pg; the arm modules `posefix_arm_{dn,pg,col,bias}.py` are uncommitted work of another agent, the exact files are listed by md5 in `results/realcheck/posefix_md5.txt`) and g1 (table-ring level, `posefix_arm_level` without the GT-only g3). `E` = exported ARKit poses, in-run refinement OFF. Label-free consistency by `posefix_consist.consistency` on 24 of the frames, volume by `run_meal(poses="refined", pose_refine=False)`. `c_col` and `e_bias` were not run (not importable in the deployed tree or not needed for the question).

{{T7}}

Reading (N = 24 frames per consistency record, 1 subset per scan, 4 scan-item volumes per arm): (1) the shipped refinement is what matters: E -> R0 reduces the leave-one-out ICP translation correction from 3.29 to 1.43 mm (plate) and 2.58 to 0.94 mm (towel), the table-height SD from 7.36 to 0.42 mm (plate) and 1.07 to 0.79 mm (towel), and moves volume by +9.1 / +17.0 % (plate scan: kiwi 89.9 -> 98.1, sweet potato 223.6 -> 261.7 mL) and +14.4 / +10.1 % (towel scan). (2) Arms on top of R0 change the leave-one-out ICP translation by -0.74 to +0.24 mm (`e_dn` -0.74 / -0.51 mm and `b_pg` -0.55 / -0.13 mm lower; `e_dn`'s lower residual is a smoothing artefact by construction; `a_icp` +0.07 / +0.24 and `g1` +0.05 / +0.11 mm higher) and move volume by -1.3 to +4.2 % (kiwi) and -0.8 to +1.6 % (sweet potato), within about 3x the 1 % phase CV: no detectable benefit or harm (N = 4 volumes per arm). (3) The table-normal RMS (0.34-0.88 deg) improves by at most 0.03 deg (plate scan, `b_pg`) and 0.08 deg (towel scan, `e_dn`) over R0.

COLMAP SfM (`eval.realcheck_sfm`, `mvsgeo_sfm.process`, CPU SIFT, exhaustive matching, 48 frames per scan, 2 frame subsets (phases 0 and 1) per scan, N = 4 SfM runs x 2 arms; the volume runs log the gravity gate):

{{T8}}

Reading (N = 4 SfM runs, 2 scans x 2 phases): SfM **works on real food texture** here: 48 of 48 frames registered for the prior-triangulation arm and for the free mapper in all four runs, 82-83 % (plate) and 96-98 % (towel) of pairs geometrically verified, median 62-67 inlier matches, free-mapper mean reprojection 0.96-1.15 px (the prior arm's mean reprojection for towel phase 0 is a numerically degenerate 6e149 and is not used). Poses agree with ARKit to 0.9-3.4 mm (centre-aligned) and 0.33-0.77 deg (rotation-aligned) in the median; the larger "rotation difference to ARKit" of the centre-aligned plate-scan variants (2.2-3.2 deg) is a gauge effect of aligning a single orbit by camera centres only, not a pose error. Three things matter for volume: (i) the centre-alignment scale is 0.0-0.2 % (plate) and 1.8-2.0 % (towel, phase 0) off the LiDAR scale, about 6 % of volume (towel scan, phase 0: `centres` 86.4 / 242.3 mL vs `ls` 92.2 / 252.8 mL); (ii) **the simulated gate mechanism reproduces with SfM poses**: in the plate scan the free-mapper `centres` and `ls` poses put the table 2.87 deg from +Y (above the 2 deg gate); the gate fired in both phases (2 of 2 frame subsets, tilt 2.87 deg at phase 0) and the volumes are 107.3 / 292.1 and 109.0 / 291.5 mL (`centres`) against 98.1 / 261.7 mL for R0 at phase 0 (+9 / +12 %); the levelled variant (`lsl`, table made horizontal) and the rotation-aligned variant do not fire the gate (tilt 0.11-0.26 deg) and give 95.7-97.7 / 249.9-261.6 mL. No other SfM variant fired the gate (0 of 28 other variant runs); (iii) apart from that, SfM-pose volumes lie between -5.5 % and +3 % of R0 at phase 0 (N = 24 non-gate variant volumes; the towel-scan variants are 3-6 % low because of the scale), so SfM refinement of ARKit poses is feasible but gives no gain over R0 on these scans, and its frame must be levelled before the volume stage.

### 3(d) More views

See T3 (section 2.2): CV about 1 % at 48 and 96 frames, subset mean within 0.8-1.1 % of the full-frame run, 4.0 % at 12 frames. The two real scans have 292 and 207 frames at about 15 frames per second (median step 0.88 and 0.43 deg); 48 evenly spaced frames reproduce the full-frame volume within 1 %. N = 2 scans, 4 scan-item pairs; this says nothing about orbits with a hole or about occluded items (the towel scan has a 147 deg azimuth hole and shows the same precision).

### 3(e) SAM 3 name prompts and heatmap-style name assignment

Run (`eval.realcheck_gpu sam`, GPU job 35545140, then `eval.realcheck_gpu heat` on CPU): SAM 3 (stock, min score 0.05, image side 1008) with the prompts food, kiwi, sweet potato, kiwi fruit, potato, fruit, vegetable, plate, bowl on 48 evenly spaced frames of each scan; the two items are the stored instances of the original real run (ids mapped to kiwi / sweet potato and checked on `viz/summary.png`). This is a simplified, 2D version of the heatmap name assignment (`heat_*` needs a GT-mask manifest and the nightgen layout): evidence of name k for item i = share of the item's pixels covered by the prompt-k detections above score t, averaged over the frames; assignment by argmax and by the optimal one-to-one assignment. Not the `heat_name` code and not a fused-cloud heat field.

{{T9}}

Reading (N = 4 item-scan cells, 48 frames each): (i) the `sweet potato` prompt never covers the kiwi (0.00 in both scans at both thresholds) and covers its own item 0.71-0.94; the `kiwi` prompt covers the kiwi 0.58-0.83 and the sweet potato **0.42 / 0.46 at score 0.3 but 0.02 / 0.15 at 0.5**: a name prompt does fire on the neighbouring food at a permissive threshold, mostly on the part of the neighbour that looks like it; (ii) the `potato` prompt covers the sweet potato 0.81-0.98 and also the kiwi 0.85-0.96 / 0.40-0.62: a category-level prompt does not separate the two, so name prompts must be specific; (iii) with the specific names the argmax and the optimal assignment are right in all 4 cells, i.e. on a two-item plate with two different foods the name assignment works, and the cross-fire (up to 0.46) never exceeds the item's own coverage (0.71-0.94). Not tested: touching items of similar appearance, more than two items, the full heat field. Mask quality: the `food` prompt covers 0.999 of both items in all frames.

### 3(f) VLM naming of the two real foods

Run: Qwen3-VL-8B-Instruct served by vLLM, temperature 0 (`eval.realcheck_gpu name`, GPU job 35545140: adopted scan-level namer N0, run_meal's footprint-crop path RM with 6 frame-set repeats, an ad-hoc per-instance arm INST; and `eval.realcheck_bundle` + `eval.cropname_run`, GPU job 35588549: the frozen crop-naming configuration of `docs/CROP_NAMING.md`, 4 views per instance chosen by area x sharpness with 40 deg azimuth separation, dimmed rendering at 896 px, open name O-dim-j / O-dim-sc, then closed choice C-dim-a30 from 30 table labels shortlisted by bge-large retrieval from the open names, vocabulary file of the study; plain rendering as a control). Instances are the stored real SAM 3 masks (kiwi, sweet potato per scan). Scored by strict exact name (lower-case, singularised).

{{T10}}

Per-item answers (`results/realcheck/naming_summary.json`): N0 and RM return both names in both scans (12 RM repeats, always right, no extra wrong name); O-dim-j, O-dim-sc and the scene-list closed arm (C-dim-b) name all four items exactly; C-dim-a30 / a10 / c name the sweet potato `sweet potato` and the kiwi `kiwifruit` in both scans (the closed list held `kiwi` too, the shortlist contained the true name in 4 of 4 cases, and the model preferred the table synonym). The INST arm of job 35545140 used the multi-item scan-level prompt on single-item crops and therefore also appended the neighbouring food as a second name for the sweet potato crops (`sweet potato, kiwi`); it is not the frozen configuration and is not scored.

Real photos against the render numbers (quoted from `docs/CROP_NAMING.md` / `docs/KCAL_E2E_BASELINE.md`, Qwen3-VL-8B; render items are 3-5 per plate over 52 categories with look-alikes):

| | items N | adopted scan-level namer, exact | frozen crops, open (O-dim-j), exact | frozen crops, closed a30, exact |
|---|---|---|---|---|
| renders, 69 scenes (KCAL_E2E_BASELINE) | 223 | 23.3 % | - | - |
| renders, TEST 29 scenes (quoted) | 101 | 10.9 % [5.7, 16.8] | 22.8 % [13.0, 32.7] | 35.6 % [25.0, 46.7] |
| renders, DEV 40 scenes (quoted) | 122 | 35.2 % [24.8, 46.6] | 41.8 % [31.7, 52.1] | 41.0 % [30.5, 51.7] |
| **real photos, 2 scans** | **4** | **100 % (4 of 4; item counted when its name is in the answer list)** | **100 % (4 of 4)** | **50 % strict (2 of 4), 100 % by meaning (kiwi = kiwifruit)** |

The real result is much higher than any render number, but (i) N = 4 items (a 4 of 4 result has a 95 % lower confidence bound of about 40 % by the exact binomial), (ii) two common, visually distinct whole foods on a white plate or a towel, no look-alikes, so the renders are the harder test; (iii) the scan-level answer is a list of names and is scored as set recall (the render protocol scores names on instances), so N0 is not scored the same way as the render numbers; (iv) the closed-list arm lost points only to a label synonym. The render figure of 23 % therefore does not transfer as a real-photo estimate in either direction; a real validation needs 24+ items of 8+ foods (section 6).

### 3(g) Density and calories of the two foods

From the base runs, all frames (N = 4 scan-item pairs; `results/realcheck/tables_runs.csv`):
* The adopted rule classifies both names as `single` (kind source `name`) and uses material densities 1.0 (kiwi) and 1.1 g/mL (sweet potato) times the carved volume: mass ratio to weighed 1.04 / 1.05 (plate) and 0.95 / 1.01 (towel). Calories from the local table (`nutrition_local.csv`: kiwi 61 kcal/100 g, sweet potato (raw) 86 kcal/100 g): from the raw volumes the two-item total is 304.4 kcal (plate scan; kiwi 60.3, sweet potato 244.1) and 290.2 kcal (towel scan; 54.9 + 235.3) against 290.2 kcal (58.0 + 232.2) from the same table at the weighed masses, i.e. +4.9 % and 0.0 % (N = 2 scan totals); with the learned correction ON the totals are 206.3 and 231.6 kcal (-28.9 % and -20.2 %). The reference is the table applied to the weighed mass, not a measured kcal, and the table row (raw sweet potato) may not be the cooked food on the plate.
* If the same items were priced by the bulk `pieces` table instead (kiwi 0.761, sweet potato 0.845 g/mL times the envelope volume) the mass would be 0.92 / 0.92 (plate) and 0.77 / 0.81 (towel) of the weighed mass (median 0.86, N = 4): the Foodkit direction (under-prediction by the bulk table, quoted median 0.58) is reproduced but weaker, because these are whole items with a material density available. The old stored run priced the sweet potato as `pile` with 0.613 g/mL (176 g vs 270 g weighed, -35 %, N = 1, quoted from `results/real_meals/20261017_212836_scan/result.json`); that mis-kinding came from the fuzzy name table and is not present in the adopted runs.
* Generator's table: the simulator's per-item density table was not re-read for this check (not compared; no claim).

## 4. What each result can and cannot support

* Supports: the absence of the gravity-gate mechanism on three real ARKit scans (two with a full pipeline run, one cloud); that the gate mechanism does appear when the poses come from COLMAP (plate scan, 2 of 2 phases); the size of the real support lift; that the shipped pipeline is within a few percent of the handbook-density volumes on this one meal; that frame count beyond about 48 does not reduce the frame-subset spread; that SfM runs on real food frames; that the learned correction is harmful on these items.
* Does not support: any accuracy claim (N = 2 scans, 4 scan-item pairs, handbook-density truth, volume not measured); any claim about other foods, plates, bowls, lighting, phones; any claim about a gain of an arm smaller than about 4 % (the run-to-run CV is about 1 % but the between-scan SD is about 5 %).

## 5. Cannot conclude (explicit list)

1. Whether the simulated pose-drift model is quantitatively right: the real up-direction check bounds the frame error from above only if the tables were level (not measured).
2. Whether the gate would fire on longer, handheld, lower-elevation or less textured scans (N = 2, 14-19 s, 51-86 deg elevation, one device).
3. Whether the dish-fit arm helps on a real plate (it did not fit the only plate; 0 of 1).
4. Whether any pose or depth arm helps on real data: effects of -1.3 to +4.2 % at N = 4 volumes are inside the noise.
5. Real accuracy of the pipeline, including the +9.2 % kiwi on the plate (the truth volume is mass over a handbook density; kiwi density can be 0.95-1.05 g/mL, i.e. +-5 % of truth by itself).
6. Whether the learned correction is wrong in general or only for whole single items (it applied to both scans because each has two items; the real scans have no case where it should help).
7. Real-photo naming accuracy in general: N = 4 items of 2 distinct foods; the 100 % says nothing about look-alikes, mixed dishes or uncommon foods, and the scan-level and per-instance protocols are scored differently from the render protocol.
8. Anything about the 8 older captures: they are not on disk.
9. Whether the 5-8 % between-scan difference of the same items comes from support, geometry coverage or noise: the two scans differ in many ways at once.

## 6. Minimal real validation capture protocol (step 4)

Sizing inputs (`eval.realcheck_sizing`, `results/realcheck/sizing.json`; every s is an estimate from at most 12 numbers, the table also gives the answer for s x 1.5): signed volume error SD 4.8 % (N = 4 scan-item pairs; the mean +2.4 %); between-scan SD of the same item 5.0 % (N = 2 differences); frame-subset CV about 1 %; paired SD of variant-minus-base deltas 2.8 % (mean of the `maskev` and `dish_a_p70` SDs, 12 matched runs each).

| goal | statistic | needed N (items) at s / s x 1.5 |
|---|---|---|
| mean signed bias with 95 % CI half-width 5 % / 3 % / 2 % / 1 % | 4.8 % SD | 6 / 13 / 25 / 90 items; with s x 1.5: 11 / 25 / 52 / 199 |
| paired difference between two pipeline variants, power 80 %, alpha 0.05, effect 5 % / 3 % / 2 % / 1 % | paired SD 2.8 % | 5 / 9 / 18 / 64 items; with s x 1.5: 8 / 18 / 37 / 142 |
| precision of one item's volume between independent scans, half-width 3 % / 2 % / 1 % of the between-scan SD | 5.0 % | 14 / 27 / 98 scan pairs (not recommended: repeat each item only 3 times and use the frame CV) |

Recommended capture (one session, about 3 hours, 24 items on 12 plates, 3 repeats each = 36 scans; 36 more for the up-direction block):

1. **Items and plates.** 12 plates: 4 flat white dinner plates, 4 bowls (one dark, one glossy), 2 paper towels or trays, 2 empty-plate controls. 24 items, at least 8 different foods (include a thin item, a pile, a leafy item, a bright and a dark item), 2 items per plate touching or 1 cm apart. Rationale: 24 items give a mean-bias CI half-width of about 2-3 % and detect a paired 3 % effect (9 items needed, the rest covers strata); the CI must be computed with scene-clustered bootstrap over plates.
2. **What to weigh.** Kitchen scale 0.1 g: weigh every item separately (incremental weighing as in `docs/collection_protocol.md`, tare the plate first), re-weigh at the end (evaporation) and record both. Record plate type, diameter, rim height (ruler), and the surface (table, towel).
3. **Volume by water displacement** (the truth the real data lack): 500-1000 mL graduated cylinder with 1 mL resolution (or a scale-on-water Archimedes method with a 0.1 g scale: a submerged item raises the scale by its volume x 1 g/mL), water at room temperature, items in a thin zip bag with the air pressed out or coated with cling film for absorbent food; 3 readings per item, report the SD. A reading of +-1 mL is 1.1 % of a 90 mL kiwi and 0.4 % of a 252 mL sweet potato, i.e. at or below the 1 % frame CV; for items under 60 mL use the Archimedes balance (0.1 g).
4. **How to scan (rear LiDAR).** Distance 25-35 cm (the towel scan at 36-43 cm and the plate scan at 21-30 cm both worked; below 20 cm the LiDAR bias grows, `collection_protocol.md`), one full 360 deg orbit with no azimuth gap above 30 deg (the towel scan had a 147 deg hole), elevation 45-70 deg with a second pass at 25-40 deg to see side walls (no scan so far went below 51 deg), 20-40 s, at least 96 frames (48 evenly spaced frames already give the full-frame volume within 1 %; 96 leaves margin), tracking `normal` before pressing record. 3 repeat scans of each plate, re-lifting the phone between repeats (not the same orbit replayed), different start azimuth each time.
5. **Front TrueDepth mode** (`docs/TRUEDEPTH_CAPTURE.md`, never compiled or run so far): capture the same 12 plates once each in the new AVFoundation mode (no poses; poses come from offline depth odometry). Before relying on it, scan the empty-plate control and one calibration object (soda can, 355 mL) in both modes and compare the table-plane noise and the can volume. This also needs the app to build in Xcode first.
6. **Up-direction block (the most informative single block).** Put a digital level (0.1 deg) or a spirit-level-checked table surface under the plate; record the table tilt. 6 empty-plate scans on the level table, 6 with a wedge that tilts the table by 2 deg and 6 by 4 deg (the wedge sets the true up), orbit as above. Detect a 1 deg bias in the table-normal vs +Y angle with SD 0.3 deg: 3 scans per condition suffice; use 6. If the tilted scans do not trigger the 2 deg gate with the correct plane, the gate is never needed; if they do, the question of the gate in real use is answered, not argued.
7. **Repeats and analysis.** Use `eval.realcheck_run` (frame subsets) and `eval.realcheck_report` unchanged on the new scans: each hypothesis below gets a pre-registered effect size and the paired design above.

Hypotheses and what would confirm / refute (all on the 36-scan set unless stated):
* H1 gravity gate never fires on real ARKit data: refute if > 5 % of the scans (> 2 of 36) fire or if the fused table normal is more than 1 deg from the level reading.
* H2 the shipped pipeline has a real mean bias below 3 %: confirm if the clustered 95 % CI of the signed error lies within +-3 % (needs about 13-25 items).
* H3 the learned correction hurts on real items: paired difference of absolute error with the correction ON vs OFF (the effect here was 22 points, needs 5 items).
* H4 the dish-fit arm helps on plates and hurts on towels: stratified paired comparison, 4 plates + 4 bowls vs 2 towels; effect 3 % needs 9 items, so pool all dishes.
* H5 pose arms (ICP, pose graph, denoise, level) give no gain: needs a paired SD of 2.8 % to exclude a 3 % gain at 9 items.
* H6 frames: 48 frames match the full volume within 1 % (use the same grid of phases).

## 7. Rerun commands

Code: `pipeline/eval/realcheck_{inventory,run,agg,gravity,posearms,sfm,gpu,plytilt,report,sizing}.py`, cluster scripts `scripts/bouchet/realcheck_{sync.sh,job.sbatch,gpu.sbatch}`. Cluster: `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`. All jobs `realcheck_*`, partition `day` (CPU) except `realcheck_gpu`.

```
# local: inventory (numpy only, from frames.jsonl)
cd pipeline && python3 -m eval.realcheck_inventory /home/nate/Thesis/lidarsim_data/real2/20261017_212836_scan /home/nate/Thesis/lidarsim_data/real2/20261017_213105_scan <dir with 20261002 frames.jsonl + meta.json> --out ../results/realcheck/inventory.json
# deploy (prints the code dir; uses the working tree's realcheck_* and posefix_arm_* files)
bash scripts/bouchet/realcheck_sync.sh
# on the login node (no python): export CODE=<printed dir>; then, e.g. the 34 base runs
export CMD="python -u -m eval.realcheck_run run --scans $P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan --masks-from $P/geom_real/masks --out $S/realcheck/out --work $S/realcheck/work --ckpt $P/volseg/frozen/stack_sam_v2.pkl --shard \$SLURM_ARRAY_TASK_ID --nshards 6 --tag base --n 12,24,48,96,all --phases 4"
sbatch --export=ALL --array=0-5 --job-name=realcheck_base $CODE/scripts/bouchet/realcheck_job.sbatch
#   ablations: same command with --tag T --variant {norefine|nosl|noup|maskev} --n 48,all --phases 2 --nshards 3 (array 0-2); dish arms: --tag dish_a_p70 --dish-arm a_p70 (and --dish-arm s)
# gravity (all frames): python -u -m eval.realcheck_gravity <the two scans> --masks-from $P/geom_real/masks --out $S/realcheck/gravity/gravity.json
# pose arms:  python -u -m eval.realcheck_posearms --scans <two scans> --masks-from $P/geom_real/masks --out $S/realcheck/posearms --n 48 --arms a_icp,e_dn,b_pg,g1 --ckpt $P/volseg/frozen/stack_sam_v2.pkl
# SfM:        MVSGEO_CPU=1 MVSGEO_COLMAP="apptainer exec --bind $S:$S $S/mvsgeo/containers/colmap.sif colmap" python -u -m eval.realcheck_sfm --scans <two scans> --masks-from $P/geom_real/masks --out $S/realcheck/sfm48 --n 48 --phase 0 --volume --ckpt $P/volseg/frozen/stack_sam_v2.pkl
# GPU (SAM 3 dump + VLM naming): CODE=<dir> sbatch --export=ALL $CODE/scripts/bouchet/realcheck_gpu.sbatch
# local tables (after rsync of $S/realcheck/{out,gravity,posearms,sfm48} to /tmp/rc):
cd pipeline && python3 -m eval.realcheck_report --runs /tmp/rc/out --gravity ../results/realcheck/gravity.json --posearms ../results/realcheck/posearms --sfm ../results/realcheck/sfm48 --inventory ../results/realcheck/inventory.json --truth /home/nate/Thesis/data/demo_truth.json --out ../results/realcheck/tables
python3 -m eval.realcheck_sizing --tables ../results/realcheck/tables.json --runs-csv ../results/realcheck/tables_runs.csv --truth /home/nate/Thesis/data/demo_truth.json --out ../results/realcheck/sizing.json
```

## 8. Completion log (the pieces that were pending when this file was first committed)

Done after the cluster connection was restored (2026-12-03): GPU job 35545140 fetched (SAM 3 dump and scan-level naming); `eval.realcheck_gpu heat` run locally (`results/realcheck/heat.json`); `fused.ply` of 20261002_210342 fetched and processed by `eval.realcheck_plytilt` (`results/realcheck/plytilt.json`); the SfM job rerun with the gravity gate logged, phases 0 and 1 (`results/realcheck/sfm48/`); the frozen crop-naming configuration run on the real scans as GPU job 35588549 (the first attempt, job 35585879, failed because the `cropname_*` modules are not in `git archive HEAD`, the second, job 35586634, because the FNDDS data folder is not deployed; the deploy script now overlays `cropname_*.py` and the bundle script takes the study's own `vocab.json`). Outputs: `results/realcheck/{naming_summary.json,naming_scan_level.json,crops/}`. Both GPU jobs ran alone on the GPU at `--nice=300`.

## Appendix: ablation table

(The other tables above are generated copies of `results/realcheck/tables.md`; T5 is shown only here.)

{{T5}}
