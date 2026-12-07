# Future work: what the measurements point to, what was already tried, and a first experiment for each direction

Part of the writeup kit (`docs/writeup/README.md`; the limits are in `docs/writeup/LIMITS.md`). Written for a reader who has not followed the project. Every number names the committed file it comes from. Each direction states (1) what was measured that motivates it, (2) what was already tried here and how it came out, so that nobody proposes again what failed, (3) a concrete first experiment, and (4) a label: **follows from a measured result** (a number in this repository points to it) or **suggestion** (no measurement behind it).

**What the evidence is.** Everything measured about the pipeline is on simulated plates, except two weighed real scans of two foods (four item-scan cells). Every direction below is a proposal; none has been run. The directions are ordered by expected value for the thesis' goal, accurate volume and calories of plated meals, and each carries one sentence on why it sits where it does.

**What waits.** Three results are not in the repository yet, and a direction that depends on one carries a slot: PENDING: `docs/FULL_PLATES_THIN.md` (the scoring of the thin-sheet prior, rows under `results/fullplates/thin/`); PENDING: `docs/S3D_FIT.md` (the fits of a single-image 3D shape to the scan, section on the development fits, rows under `results/s3dfit/stage2/`); PENDING: the result file of the second sealed test (not yet named). Nothing below anticipates their outcome.

**Names used** (the reader's name first, the project's internal label once in brackets):

* shipped gate [R0]: space carving when the scan's own noise estimate allows it, plane closing otherwise; the blend [C1]: 0.75 plane closing and 0.25 carving, in log volume (`docs/S3D_EASY.md`).
* frozen configuration 1 [FROZEN-1]: the configuration scored on the first sealed set; shipped pipeline [BASE]; standard capture [T0]; low-ring capture [T2] (`docs/CONFIRM_RESULTS.md`).
* pose ladder: shipped poses [rung B], true poses [P], true poses with clean depth [NP]; sensor models: iPhone LiDAR model [`iphone_v2`], second sensor model [`lidar_v3b`].
* first sealed set [A, CONFIRM-1, 285 plates; development data since it was scored], second sealed set [CONFIRM-2], held-out families [HOLD] (11 of the 27 family units of the first sealed set), validation plates [C, 95], train development plates [B] (`docs/SIZE_POLICY.md`).

**Labels of results.** Results quoted here carry one of **sealed test** (pre-registered, scored once), **development** (plates looked at before) or **exploratory** (post hoc). Unless a line says otherwise, an interval is a 95 % percentile bootstrap resampling whole scenes (`docs/CONFIRM_ANATOMY.md`).

## 1. Real validation on weighed plated meals

*Label: follows from a measured result. Why first:* every number of the project is simulated, so no tuned constant and no gain is a statement about real meals until a real measurement exists.

Sources: `docs/FULL_PLATES.md`, `docs/REAL_CHECK.md`, `docs/MADIMA23.md`, `docs/REAL_SESSION.md`, `docs/REAL_SESSION_PREREG.md`, `docs/VOLUME_MODEL.md`, `results/n5k_e2e/RESULTS.md`

**Motivating measurement.**

* On the four real item-scan cells the blend reads 6.3, 0.7, 9.6 and 8.7 % absolute error against the shipped gate's 9.2, 2.4, 1.3 and 0.5 % (`docs/FULL_PLATES.md`, section 0.6; development).
* A learned correction trained on simulation raised the median absolute volume error on those cells from 1.8 % to 24.2 %; the simulated tilt that makes the gravity gate fire on 12 of 25 scenes did not occur: the gate fired in 0 of 70 real runs (`docs/REAL_CHECK.md`, section 0).
* The simulated sensors "do not reproduce the real sensor's volume behaviour (real reads items too near, +22 points; simulated sensors -4 to -11 points)" on 20 real single-frame meals (`docs/MADIMA23.md`, section 0).

**Already tried here.** A weighed session was designed in detail (12 plates of 2 items, 24 items, 56 scans, volume by displacement, the first frozen configuration as primary pipeline, a primary claim of average volume bias within ±5 % and a secondary within ±3 %; `docs/REAL_SESSION.md`, `docs/REAL_SESSION_PREREG.md`), rehearsed on the two existing scans, and not held: a note records the decision that the thesis is evaluated on simulated data only. Real public data were used earlier with older code: 506 Nutrition5k dishes, median dish calorie error 46.9 % (95 % interval 41.5 to 51.6) on one overhead frame (`results/n5k_e2e/RESULTS.md`), and Madima23 single frames. The project's own estimate of what a real-scan claim needs is "at least 100 real weighed plated items (about 30 scans)" (`docs/VOLUME_MODEL.md`, section 6).

**First experiment.** Run the registered session as written: 12 plates of 2 foods each, weighed, volume by water displacement, three guided scans and one free scan per plate, the first frozen configuration masks first. Add packaged foods so that the calorie truth is independent of the nutrition table; the design had none and "cannot detect an error of the table". The measurement that decides is the interval of the signed volume bias, plate-clustered; at the error spread measured on four earlier pairs its expected half-width is 2.4 % (`docs/REAL_SESSION_PREREG.md`, section 7).

## 2. A real calibration with known solids

*Label: follows from a measured result. Why second:* it needs no food, no weighing and no mesh, and it targets the one error source that the simulator and the real sensor disagree on and that no arm has explained.

Sources: `docs/SURFACE_BIAS.md`, `docs/MADIMA23.md`

**Motivating measurement.**

* Under the calibrated sensor, the shipped poses keep +5.6 [4.7, 7.8] of the +7.7-point gap to true poses when only their global frame error is removed (0.73 [0.45, 1.03] of the gap), as 1.9 points of "hidden" and 1.9 of "far" unseen volume that the carve fails to remove; random jitter of the same size does not reproduce it (gap closed -0.06 [-0.43, 0.37]). The document's own verdict: "the real-residual structure behind PA not identified" (`docs/SURFACE_BIAS.md`, section 3b; development).
* Against real iPhone depth the persistent low-frequency error at the plate is about 5 mm, and only the highest simulated level (4.8 mm) is consistent (`docs/MADIMA23.md`, section 0).

**Already tried here.** Only simulation. The specification of the real measurement exists and was not run (`docs/SURFACE_BIAS.md`, section 7).

**First experiment.** Scan, on a plate and with the usual orbit of 24 to 48 frames, a machined 50 mm cube and a 40 mm by 40 mm cylinder (5 placements each, flat and on a wedge), a 60 mm sphere alone and on a 3 mm spacer ring, an empty plate with a 5 mm gauge block, and a 3 mm by 80 mm disc as a thin-food stand-in. The truth is analytic, so no weighing is needed; score each component (top offset, side offset, hidden volume, support height, thin regime) against the known solid. The decision is whether the simulator's constants for those components fall inside the intervals of the real ones.

## 3. Naming, and what the user can add

*Label: follows from a measured result. Why third:* naming is the largest calorie lever that the oracle rows measure, and the open questions here can be answered without new hardware.

Sources: `docs/CONFIRM_ANATOMY.md`, `docs/NAMER2.md`, `docs/AGENT_SYSTEM_DESIGN.md`, `docs/AGENT_SYSTEM_DESIGN_VAL.md`, `docs/TRAIN_DEV.md`

**Motivating measurement.**

* On the first sealed set, with exact calories per mL the first frozen configuration's per-plate calorie error would be 14.6 [9.7, 17.5] instead of 23.3 [20.7, 28.6], with exact volume 22.0 [17.7, 29.2] (98 plates; exploratory; `docs/CONFIRM_ANATOMY.md`, section 4).
* With every item under its true name the median per-plate calorie error is 11.7 [8.9, 14.7] against 26.6 [22.7, 32.0] for the shipped naming, on 167 development plates (`docs/NAMER2.md`, section 2.3; development). A perfect choice over the top-10 shortlist would give only -3.6 [-11.5, -0.0] points on validation, against -18.8 [-26.0, -14.6] with perfect names, so the names that are not on the list matter more than the choice among those that are.
* User input as a ceiling: two questions to the user lower the per-plate error by 10.1 points with the best rule and 12.4 with truth-chosen items (21 plates), and, once the names are right (16 plates), a scale reading of the total mass gives 6.0 [3.8, 10.9] from 11.5 [5.7, 21.9] (the reading uses the truth, so it is a ceiling; `docs/AGENT_SYSTEM_DESIGN.md`, section 3.4; development). On the validation plates two questions reach -20.4 [-27.8, -15.9] against -18.8 for perfect names (`docs/AGENT_SYSTEM_DESIGN_VAL.md`, conclusion).

**Already tried here (do not repeat).**

* Multi-view crop naming, point-cloud scene models (0.8 to 16 % at the price level), more views, votes and size text (+0.8 to +2.5, intervals contain 0), a scene prompt (-10.7 [-20.9, -1.6]); the 8B chooser ignores a list that holds the truth (54.9 against 56.6) (`docs/NAMER2.md`, "Already tested").
* GPT zero-shot naming raised micro recall from 0.179 to 0.330 on older plated scenes but was never priced end to end; a GPT agent over candidate table rows gave names +9.9 points and kcal per item +4.6 [-5.6, +14.2], and 17 of its 37 density adjustments were closer, 19 further (`docs/NAMER2.md`).
* The naming study's seven arms: the open chooser lowered the pooled error by -7.6 [-13.7, -2.3] and the paid chooser by -5.4 [-11.2, -0.7], both broke the guard on the 21-plate set, the free-naming arms have intervals that include 0, and name accuracy does not follow the calorie error (open chooser 37.0 % of names accepted against 46.8 % for the shipped naming); decision: the shipped naming stays (`docs/NAMER2.md`, sections 2.1 and 2.4; development).

**First experiment.** The train development plates (118 listed plates, 29 families, `docs/TRAIN_DEV.md`) have no naming result yet (`docs/NAMER2.md`, section 2.10, "Not done"). Run the shipped naming, the open chooser and the paid chooser on them, and a variant that asks the user two questions with the design study's trigger; hold out whole families for the choice of rule. Measure the per-plate calorie error with family-clustered intervals, the guard per set, and a name metric that tracks the price level; decide by the rule the naming study declared, now with out-of-family evidence for every arm.

## 4. Seeing the unseen: shape knowledge by name, thin foods first

*Label: follows from a measured result (PENDING results decide the first step). Why fourth:* thin families carry half of the measured error and the part that no camera sees cannot be fixed by sensing, but the first test is already waiting for its scoring.

Sources: `docs/CONFIRM_ANATOMY.md`, `docs/FULL_PLATES_NOISE.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_THIN.md`, `docs/LOW_RING.md`, `docs/S3D_FIT.md`, `docs/S3D_EASY.md`, `docs/SPLAT_FUSION.md`

PENDING: `docs/FULL_PLATES_THIN.md` (scoring of the thin-sheet prior) and PENDING: `docs/S3D_FIT.md` (fitted single-image 3D candidates).

**Motivating measurement.**

* Five thin families (27 % of the items) carry 50 % of the first frozen configuration's summed error and 60 % of its over-estimate (`docs/CONFIRM_ANATOMY.md`, conclusion 1; exploratory). Of the 88 development items below 10 mL, 75 are tortilla chips, over-estimated by 145.7 to 186.7 % in the median by every arm (`docs/FULL_PLATES_NOISE.md`, the reading at the end of the document, point 1).
* After complete coverage, the unseeable residual has a median of 3 % with a heavy tail up to about 55 % on piles, rolls and wings, "a shape-prior problem, not a coverage problem" (`docs/LOW_RING.md`, section 1.9).
* A correction from the scan alone cannot serve both thin and ordinary foods: the best layer arms tie plane closing on the development rows (12.44, 12.66 and 12.45 against 12.70) and cost on the validation plates (9.41, 9.69 and 10.09 against 7.55); the stage's reading is "the name can say what the scan cannot see" (`docs/FULL_PLATES.md`, section 14).

**Already tried here.**

* Scan-only layers (above) and the midterm's SAM 3D methods: no gain over plane closing; the best blend scored 5.8 [3.9, 11.1] against 7.7 [4.1, 12.1], paired -1.8 [-3.2, 1.0], and on 28 held-out objects no arm passed (the arm fixed on development, -1.5 [-6.8, +2.2] against the blend) (`docs/S3D_EASY.md`, sections 3.5 and 7.2; development).
* The shape ceiling: with the exact true shape, exactly placed, "the scan where it saw the food, the shape where it did not" scores 7.0 [4.3, 12.3] against plane closing 7.7 [4.1, 12.1] at shipped poses (paired -0.7 [-4.8, 3.9]), and 2.4 [1.3, 5.8] against 5.7 [3.3, 8.8] at true poses with clean depth (paired -3.3 [-5.6, 0.3]) (`docs/S3D_FIT.md`, section 1.2; development). So a shape prior pays fully only when pose and depth are good (direction 5).
* SAM 3D's mesh used as the volume was worse by +11.8 points on a test with true masks, and as extra features of a learned correction it was null (`docs/SPLAT_FUSION.md`, section 0, quoting earlier results).
* The thin-sheet prior (footprint times a thickness from the food's name) and the fitted single-image 3D shapes: PENDING, see above.

**First experiment.** After the pending scoring: build a new sealed-type plate set whose thin and small foods are not tortilla chips (leaves, crisps of other kinds, shells, crackers; the existing pool has no unused plate-eligible family, so new scanned foods are needed). Arms: the shipped gate, the blend, and the name-based prior with its declared class. The measurement is the median item error on the thin items with a family-clustered interval, together with a harm check on ordinary items (the blend's 7.55 on the validation plates must not rise) and the share of items the class touches.

## 5. The structure of pose and depth error

*Label: follows from a measured result. Why fifth:* perfect sensing halves the error, but every attempt to lower pose or depth error left the volume unchanged, so the next step is to find what in the error matters, not to try another correction.

Sources: `docs/VOLUME_ORACLE_LABELS.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/SURFACE_BIAS.md`, `docs/GS_RECON.md`, `docs/VOLE_MVS.md`, `docs/TRUEDEPTH_SIM.md`, `docs/SPLAT_FUSION.md`, `docs/BAYES_FUSION.md`

**Motivating measurement.** On 25 development scenes the per-item median is 15.0 [11.0, 23.3] % with shipped poses, 11.0 [8.8, 16.5] % with true poses and 7.4 [5.3, 13.6] % with true poses and noise-free depth; poses alone change it by -4.1 [-11.5, 1.3], depth alone by +4.8 [-7.8, 11.1], both by -7.6 [-15.8, -2.9] points (`docs/VOLUME_ORACLE_LABELS.md`, section 0; `docs/POSE_DEPTH_REFINE.md`, section 7; development). The structure of the shipped residual, not its size, carries the gap (direction 2).

**Already tried here (do not repeat).**

* Pose and depth arms (point-cloud registration, pose graph, colour consistency, bias correction, depth denoising): every paired interval against the shipped pipeline includes 0 on 79 items, no pose arm lowered the pose error the fusion used, and the frozen depth arm on a 29-scene test gave 11.1 [7.2, 16.1] against 11.3 [7.0, 15.8] (paired -0.2 [-3.3, 4.6]) (`docs/POSE_DEPTH_REFINE.md`, section 7). A gravity anchor closes 0.35 of the gap, with an interval that contains 0 and 1.
* A joint photometric and depth fit lowered the pose residual (1.31 to 0.84 mm) yet the item error went from 15.0 [11.0, 23.0] to 14.2 [10.4, 20.7] (paired -0.8 [-5.0, +1.8]); depth rendered from the reconstruction made volume worse (paired +2.2 [-3.3, +6.4]); on real scans the fit moved the poses by 4 to 5 mm and rotated the frame (`docs/GS_RECON.md`, section 0).
* Structure from motion gives far better relative poses (0.02 to 0.04 degrees against 0.4), yet true poses do not lower the volume error either (26.6 against 22.4 %, paired +4.3 [-10.5, +16.7]); stereo depth is 2.7 to 4.1 mm against 1.3 mm for LiDAR at 4 to 16 times the cost and no arm beat the baseline (`docs/VOLE_MVS.md`, section 5).
* A simulated front sensor changes the item error by -0.8 to +4.6 points (every interval includes 0); the resolution-only effect is -1.2 [-3.4, 1.7]; noise-free depth would remove at most 4 to 5 of 17 points (`docs/TRUEDEPTH_SIM.md`, "Results"). A Gaussian splat fused with the LiDAR keeps the scale but gave SAM no gain (`docs/SPLAT_FUSION.md`, the answer section). Greedy information-gain frame selection was not better than uniform (`docs/BAYES_FUSION.md`, section 5).

**First experiment.** On the 29 development scenes under the calibrated sensor, replace one component of the shipped pose residual at a time by the true value (global frame, scale, gravity direction, slow drift, per-frame jitter) and score the unseen-volume terms and the item error. The component whose replacement closes most of the 5.6 points is the one to model, calibrate (direction 2) and then correct. Decide by the closed share of the gap with its interval, on a second scene set.

## 6. Honest uncertainty per plate

*Label: follows from a measured result (the coverage numbers); the covariates are a suggestion. Why sixth:* it does not lower the error but makes every estimate usable, and the first calibrated range already exists.

Sources: `docs/KCAL_PATHS.md`, `docs/BAYES_FUSION.md`, `docs/FULL_PLATES_NOISE.md`, `docs/density.md`

**Motivating measurement.**

* A range built from the spread of three calorie paths covers the truth in 14 % of items; a split-conformal 80 % range covers 80.1 % on the test but is a factor 1.9 to 2.0 wide (half-width 0.63 to 0.68 in log calories); disagreement between paths does not flag errors (`docs/KCAL_PATHS.md`, finding 5).
* A displayed 95 % volume interval at the shipped rung covers 79 %, and a rescan flag from the belief's unseen share was null (`docs/BAYES_FUSION.md`, section 5).
* The scan carries its own signal: the carving layer grows with the scan's noise estimate by 0.231 to 0.696 mm per mm in six sets, every interval above 0, while plane closing's does not (`docs/FULL_PLATES_NOISE.md`, the reading at the end of the document, point 2). The density step propagates no interval at all (`docs/density.md`, "Limits").

**Already tried here.** The three-path range, the belief (a Bayesian fusion of views) as volume estimator and as error predictor, and stop rules (`docs/KCAL_PATHS.md`, `docs/BAYES_FUSION.md`); no result in the repository for the calibrated density range that `docs/DENSITY_AGENT.md` pre-registered.

**First experiment.** Fit split-conformal ranges per item on the development plates, family-grouped, with covariates taken from the scan itself (the noise estimate, the gap between space carving and plane closing, the size band, the table row's confidence), and propagate them to a per-plate calorie range. Score coverage and width on the held-out families; the target is the coverage band that the density study pre-registered (70 to 90 % for an 80 % range, `docs/DENSITY_AGENT.md`) at a width clearly below a factor of 1.9, the width already obtained without covariates.

## 7. Capture guidance

*Label: follows from a measured result for the low ring and the stop rule; suggestion for detecting a wrong support. Why seventh:* the low ring is the one gain confirmed on a sealed set, and what is left is to make it usable and safe.

Sources: `docs/CONFIRM_RESULTS.md`, `docs/LOW_RING.md`, `docs/BAYES_FUSION.md`, `docs/COV_GAP.md`, `docs/VAL_REPEAT.md`, `docs/COVERAGE_UI.md`, `docs/REAL_CHECK.md`

**Motivating measurement.**

* The extra low ring changes the volume error by -5.5 [-7.1, -3.7] points (sealed test, simulated), and going on to complete coverage adds -0.3 [-2.2, 1.2] points of error over it while the simulated drift of the longer walk costs 8 points at the shipped sensing (`docs/CONFIRM_RESULTS.md`, section 4.1; `docs/LOW_RING.md`, section 1.9).
* "Surface covered" is not "complete": with the display green, 28 of 51 odd-scene items still carried more than 1 % of unseen volume, and no stop rule qualified (`docs/BAYES_FUSION.md`, section 5).
* A support surface that is wrong by one millimetre moves plane closing by 1.8 to 2.8 %; the towel scan's plane-closing loss is reproduced with a support 5.89 and 5.45 mm lower (`docs/COV_GAP.md`, section 6), which another document calls "consistent with the data and not a proof" (`docs/FULL_PLATES.md`, section 14). The dish fit "fitted a rim to a paper towel" (`docs/REAL_CHECK.md`, section 0).

**Already tried here.** Complete-coverage rings, greedy view selection, belief stop rules, a coverage guide whose phone-side code "is not compiled and has never run" (`docs/COVERAGE_UI.md`), and the median over three captures, which changed the item error by -0.77 [-1.66, +0.04] points on 92 scenes with repeat errors correlated at 0.25 to 0.45 (`docs/VAL_REPEAT.md`, sections 7 and 10). The hypothesis that a coverage gap makes plane closing lose volume was rejected on the real plate scan (`docs/COV_GAP.md`, section 6).

**First experiment.** Build the coverage guide on a phone and run 10 scans each with and without it: record the stop time, the share of surface covered at the stop and whether people complete the low ring. In parallel, on simulated scans whose support is raised or lowered by 6 mm, test whether the gap between space carving and plane closing flags a wrong support; the measurement is the area under the ROC curve for flagging a support error above 3 mm.

## 8. Loosely packed and porous foods: predict mass

*Label: suggestion. Why eighth:* the simulator cannot pose the question, so there is no measurement of the pipeline on such foods, only the tables' own stated uncertainty.

Sources: `docs/density.md`, `docs/AGENT_SYSTEM_DESIGN.md`

**Motivating information.** The bulk densities rest on cup weights ("not plate packing"): about ±25 % for piles, ±40 % for leaves and ±20 % for pieces; 51 of 101 categories differ by more than 30 % between pooled mass over envelope volume and the table (`docs/density.md`). In the simulator the density step is not the lever: true density would lower the mean per-plate error by at most 3.6 points on 16 plates (`docs/AGENT_SYSTEM_DESIGN.md`, section 3.4); the simulator does not pose the question of how a heap packs (see the limits file).

**Already tried here.** A bulk-density table by food kind, and a language-model agent over candidate rows (17 of 37 density adjustments closer, 19 further, `docs/NAMER2.md`).

**First experiment.** Weigh five loosely packed foods (leafy greens, rice, shredded cheese, berries, popcorn) at three servings each, scan them on a plate, and compare the mass from the envelope volume times the table density with the weighed mass, and with a mass regressed directly on footprint and height. Decide by the median absolute mass error per food and its spread across servings.

## 9. A simulator fitted to many real scans, and a public benchmark

*Label: follows from a measured result for the sensor refit; suggestion for the benchmark. Why ninth:* it is the route to trustworthy simulated evidence, but the real measurements above come first.

Sources: `docs/SIM_V2.md`, `docs/MADIMA23.md`, `docs/CONFIRM_PREREG.md`, `docs/TRUEDEPTH_SIM.md`, `docs/MF3D_SINGLE.md`, `docs/CONFIRM2_CAPTURE.md`

**Motivating measurement.** The real pose model differs from the simulated one by a factor of about 2 in rotation and 3 to 10 in global tilt (`docs/CONFIRM_PREREG.md`, section 9); the real depth error at the plate is about 5 mm (`docs/MADIMA23.md`); and the simulated frame-count conclusions "do not transfer to video-rate scans" (`docs/TRUEDEPTH_SIM.md`). The project's backlog gives estimates: refit the sensor on a public real-LiDAR dataset, about 1 week; untidy plating, 2 to 3 days; soft bodies and sauces, 1 to 2 weeks (`docs/SIM_V2.md`).

**Already tried here.** A second sensor model calibrated at plate range, a front-sensor model, a mild-realism bundle (`docs/SIM_V2.md`), plating modes with piles of small rigid pieces, and open-licence foods (19 food records, 12 accepted, 6 pass the plate test, `docs/MF3D_SINGLE.md`).

**First experiment.** Refit the sensor and pose-noise parameters on the public real-LiDAR dataset, then repeat the Madima23 check: the simulated sensors must reproduce the real persistent depth error at the plate and the sign and size of the single-view volume bias within the real intervals. Then generate scans at video rate with the matched drift and test whether the capture effect of direction 7 survives. A public benchmark, with the pre-registered protocol as part of it, would follow (suggestion).

## 10. Repeat captures, and calibration by food

*Label: follows from a measured result. Why tenth:* the gains measured are small, but both proposals come from the project's own analysis and cost little.

Sources: `docs/CONFIRM_ANATOMY.md`, `docs/VAL_REPEAT.md`

**Motivating measurement.** The gate flips between space carving and plane closing on 11 % of plates between the standard and low-ring captures and on 6 to 13 % between sensor models; the gain on plates that carve in both captures is -5.5 and then -0.9 on both other sensor models (`docs/CONFIRM_ANATOMY.md`, section 5; exploratory). A single global density factor made the per-plate calorie error worse (23.3 to 27.5), while the calories-per-mL ratio differs by set (0.84, 0.88, 0.94).

**Already tried here.** The median of three captures (-0.77 [-1.66, +0.04] points) and the global factor as a what-if (`docs/VAL_REPEAT.md`, section 10; `docs/CONFIRM_ANATOMY.md`, section 4).

**First experiment.** The analysis' own design: a two-by-two on the train development set with family-wise cross-validation, a thin-item fix on or off against a food-conditional calories-per-mL calibration on or off, scoring signed and absolute per-plate error, with the validation plates as the no-harm check (their 9.6 must not rise).

## 11. Mixed dishes, sauces and occlusion

*Label: suggestion. Why eleventh:* the simulator shows no loss from splitting touching items, and the only real-dish measurement used a different pipeline, so there is little to build on yet.

Sources: `docs/VOLUME_ORACLE_LABELS.md`, `results/n5k_e2e/RESULTS.md`, `docs/PLATING.md`

**Motivating information.** With the contact component's total set to the truth the median item error is 3.1 %; with only the split between touching items set to the truth it is 11.9 %, so "the total, not the split, is the large term" (`docs/VOLUME_ORACLE_LABELS.md`, section 0). The plating study found that "neighbours and occlusion do not matter here" (`docs/PLATING.md`). On real Nutrition5k dishes, correct names did not help (51.0 [45.3, 58.3] % with true names against 46.9 [41.5, 51.6]) and a calories-per-gram floor of about 20 % remained even with the true mass (`results/n5k_e2e/RESULTS.md`).

**Already tried here.** Heat-map assignment of names to items, plating modes, mask prompts (`docs/NAMER2.md`, "Already tested").

**First experiment.** Collect or render twenty mixed dishes (a casserole, a stew, a salad), score whether the item-by-item assumption fails (share of true calories in unsegmented regions) and the error of treating the dish as one composite item with a name-based density. Suggestion.

## 12. On-device operation, latency, privacy and a dietary study

*Label: suggestion. Why last:* it is needed for a product, not for the thesis' question.

Sources: `docs/demo_runbook.md`, `docs/COVERAGE_UI.md`, `docs/TRUEDEPTH_SIM.md`

**Motivating information.** In the demonstration flow one scan takes about 12.5 minutes after upload, and the live coverage guide has never run on a phone (`docs/demo_runbook.md`; `docs/COVERAGE_UI.md`). A front-sensor scan costs 4 to 6 times a LiDAR scan in the pipeline (`docs/TRUEDEPTH_SIM.md`).

**Already tried here.** A demonstration path from phone to cluster and back; nothing on the device.

**First experiment.** Measure the latency of each stage on one phone and on a laptop for twenty plates, and fix a latency budget; then a dietary study in which participants log weighed meals for a week and the pipeline's estimates are compared with the weighed food records. Suggestion.

## 13. Summary table, and what is not recorded

Sources: `docs/CONFIRM_ANATOMY.md`, `docs/FULL_PLATES.md`, `docs/SURFACE_BIAS.md`, `docs/NAMER2.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/KCAL_PATHS.md`, `docs/S3D_FIT.md`, `results/n5k_e2e/RESULTS.md`

**Not recorded.**

* The cost of the first experiments in time and money: not recorded, except the estimates of the simulator backlog and the weighed session's duration (about 6.6 hours, `docs/REAL_SESSION.md`).
* The result of the thin-sheet scoring, of the fitted single-image 3D candidates and of the second sealed test: PENDING, none exists in the repository.
* Which of these directions the owner will take: not decided.

| direction | motivating measurement | already tried here | first experiment | label |
|---|---|---|---|---|
| 1. Real validation | Blend 6.3, 0.7, 9.6, 8.7 % against the gate 9.2, 2.4, 1.3, 0.5 % on four real cells (`docs/FULL_PLATES.md`) | Session designed, not held; Nutrition5k 46.9 % on 506 dishes with older code | 12 plates of 2 foods, displacement volume, independent calorie truth | follows |
| 2. Calibration with known solids | Shipped-pose residual keeps +5.6 of +7.7 points; structure not identified (`docs/SURFACE_BIAS.md`) | Specified, not run | Cube, cylinder, sphere, gauge block, disc, 5 placements each | follows |
| 3. Naming and user input | True names 11.7 against 26.6 per plate; exact calories per mL 14.6 against 23.3 (`docs/NAMER2.md`, `docs/CONFIRM_ANATOMY.md`) | Crop, 3D, GPT, agent and chooser arms | Train development plates, family hold-out, two questions to the user | follows |
| 4. Shape by name, thin foods | Thin families carry 50 % of the error; layers tie plane closing and cost on validation (`docs/CONFIRM_ANATOMY.md`, `docs/FULL_PLATES.md`) | Scan-only layers, SAM 3D methods; thin prior and fits PENDING (`docs/FULL_PLATES_THIN.md`, `docs/S3D_FIT.md`) | New thin foods in a new sealed set with a harm check | follows |
| 5. Structure of pose and depth error | 15.0, 11.0, 7.4 % up the pose ladder (`docs/POSE_DEPTH_REFINE.md`) | Pose and depth arms, joint fit, stereo, splats, front sensor: no volume change | Replace one residual component at a time by the truth | follows |
| 6. Honest uncertainty | Range covers 14 % of items; conformal range 1.9 to 2.0 wide (`docs/KCAL_PATHS.md`) | Three-path range, belief, stop rules | Family-grouped conformal ranges with scan covariates | follows (covariates: suggestion) |
| 7. Capture guidance | Low ring -5.5 points; one millimetre of support 1.8 to 2.8 % (`docs/CONFIRM_RESULTS.md`, `docs/COV_GAP.md`) | Complete coverage, view selection, repeat median | Run the guide on a phone; flag a wrong support | follows (support flag: suggestion) |
| 8. Loose and porous foods | Table spread ±25 % piles, ±40 % leaves (`docs/density.md`) | Table by kind, density agent | Weigh five foods at three servings | suggestion |
| 9. Simulator and benchmark | Real depth error about 5 mm; tilt 3 to 10 times (`docs/MADIMA23.md`, `docs/CONFIRM_PREREG.md`) | Second sensor model, front sensor, plating modes | Refit on public real LiDAR, repeat the Madima23 check | follows (benchmark: suggestion) |
| 10. Repeat captures and calibration by food | Gate flips on 11 % of plates; global factor 23.3 to 27.5 (`docs/CONFIRM_ANATOMY.md`) | Median of three captures | Two-by-two on the train development set | follows |
| 11. Mixed dishes and occlusion | Split not the large term: 3.1 against 11.9 % (`docs/VOLUME_ORACLE_LABELS.md`) | Heat-map assignment, plating modes | 20 mixed dishes as composites | suggestion |
| 12. Device, latency, dietary study | About 12.5 minutes after upload (`docs/demo_runbook.md`) | Cluster demonstration only | Latency per stage; weighed food records | suggestion |
