# Limits: what a thesis built on this work cannot claim

Part of the writeup kit (`docs/writeup/README.md`). Written for a reader who has not followed the project: the owner months from now, an advisor, a committee member. Every number names the committed file it comes from; where a project document contradicts a limit one might expect here, or does not say, this file says so. A claim that has no row in the claims ledger of the kit's README, and that this file says the evidence does not carry, should not appear in the thesis.

**What the evidence is.** Everything measured about the pipeline is on simulated plates: renders of scanned food meshes with a simulated LiDAR depth channel and simulated camera pose drift. The pipeline has been run on real data only for two scans of two foods (four item-scan cells, section 1). The second sealed test, which would be the next confirmatory result, is not scored yet.

**Names used** (the reader's name first, the project's internal label once in brackets):

* shipped gate [R0]: space carving when the scan's own noise estimate allows it, plane closing otherwise; space carving [CV]; plane closing [C2]; the blend [C1]: 0.75 plane closing and 0.25 carving, in log volume (`docs/S3D_EASY.md`).
* shipped pipeline [BASE]; frozen configuration 1 [FROZEN-1]: the configuration scored on the first sealed set (an extra low ring of camera frames, better segmentation and better naming).
* standard capture [T0]: 24 frames; low-ring capture [T2]: 32 frames, the standard ones plus a low ring of about 8 frames (`docs/CONFIRM_RESULTS.md`).
* sensor models: iPhone LiDAR model [`iphone_v2`]; second sensor model [`lidar_v3b`], nominal and high.
* sets: older development plates [D, 21 plates]; validation plates [C, 95]; train development plates [B]; first sealed set [A, CONFIRM-1, 285 plates; development data since it was scored]; second sealed set [CONFIRM-2, 200 primary plates]; single-food sets (46 development items, 28 held-out objects) (`docs/writeup/tables/dataset_sets.csv`, `docs/S3D_FIT.md`, `docs/FULL_PLATES.md`).
* held-out families [HOLD]: 11 of the first sealed set's 27 family units, chosen by a hash rule and never used to fit or select (`docs/SIZE_POLICY.md`).
* pose ladder: shipped poses [rung B], true poses [P], true poses with clean depth [NP].
* thin-sheet prior [T, and T2 for its changed class]: footprint times a thickness taken from the food's name.

**Labels.** Each result carries one of three labels: **sealed test** (pre-registered, scored once), **development** (the plates were looked at before; selection may have used them), **exploratory** (post hoc, no rule declared before). Unless a line says otherwise, an interval is a 95 % percentile bootstrap that resamples whole scenes (B = 10 000, `docs/CONFIRM_ANATOMY.md`); "family-clustered" resamples food families.

**How to read an entry.** Each limit gives what the project documents state or measure, what cannot be claimed because of it, and what would carry the claim. The limits are ordered by how much they restrict the thesis' claims, the most restrictive first. The last section collects the claims one might be tempted to make in a table, and lists what the documents do not record.

## 1. Everything is simulated; the real evidence is four item-scan cells

Sources: `docs/REAL_CHECK.md`, `docs/COV_GAP.md`, `docs/FULL_PLATES.md`, `docs/S3D_EASY.md`, `docs/VOL_DIAL.md`, `docs/VOLUME_MODEL.md`, `docs/REAL_SESSION_PREREG.md`, `docs/MADIMA23.md`, `results/n5k_e2e/RESULTS.md`, `docs/CONFIRM_RESULTS.md`

**What the documents state.**

* The first sealed test and every development study score simulated plates. The first sealed result's own summary ends: "This is a simulation: it says nothing about real phones" (`docs/CONFIRM_RESULTS.md`, summary).
* The pipeline has been run on two real scans: a kiwi (weighed 95 g) and a sweet potato (weighed 270 g), scanned once on a white plate (292 frames) and once on a paper towel (207 frames), with an iPad's rear LiDAR (`docs/REAL_CHECK.md`). That is four scan-item pairs. The volume truth is the weighed mass divided by a handbook density (1.0 and 1.1 g/mL), which gives 90.5 mL and 252 mL; the document states that it "is not a measured volume (no water displacement was done)". The towel scan is not a plated scene; the plate scan "remains the only real plated evidence so far (two foods)" (`docs/COV_GAP.md`, section 6, item 6).
* The simulated sensor is named after the phone (`iphone_v2`), but its profiles were "fitted on 7 real iPad scans" (`docs/VOLUME_MODEL.md`, section 6), and the two real scans above are iPad scans too (`docs/REAL_CHECK.md`, section 1, inventory: iPad14,3). No iPhone orbit scan with a weighed truth is among the usable real scans of that inventory.
* On those four cells the blend [C1] reads 6.3, 0.7, 9.6 and 8.7 % absolute error against the shipped gate's 9.2, 2.4, 1.3 and 0.5 %, worse than the gate by more than 2 points on two cells. The project's documents require every report of the blend to carry the sentence: "the only weighed real foods do not support the blend over the shipped gate" (`docs/FULL_PLATES.md`, section 0.6). In mean absolute error over the four cells the arms rank shipped gate 3.3 %, the blend 6.3 %, plane closing 7.6 % (`docs/S3D_EASY.md`, section 3.6), and "four item-scans of two foods say nothing about the simulated set".
* A learned correction that was trained on simulated scans did not transfer: on the four cells the median absolute volume error is 1.8 % without it and 24.2 % with it (`docs/REAL_CHECK.md`, section 0).
* The simulated tilt of the fused frame, which makes the gravity gate fire on 12 of 25 simulated scenes, did not appear on real scans: the gate fired in 0 of 70 pipeline runs (`docs/REAL_CHECK.md`, section 0).
* A weighed real session was designed (12 plates of 2 items, 24 items, displacement-measured volume) and rehearsed on the two scans only. A dated note records that it "will not be held, and the thesis is evaluated on simulated data only"; no scan of it exists, and "nothing in it may be cited as a result on real data" (`docs/REAL_SESSION_PREREG.md`, note of 2026-12-06). So a constant tuned on simulation stays "a simulator-fitted constant until the real weighed session confirms it" (`docs/VOL_DIAL.md`, section 0.10), and no session will confirm it. The project's own estimate is that "at least 100 real weighed plated items (about 30 scans) are needed before a real-scan claim" (`docs/VOLUME_MODEL.md`, section 6).
* Two public real datasets were used earlier, for other questions and with older pipeline versions. On 506 real Nutrition5k test dishes (one overhead frame, no orbit) the then-current zero-shot pipeline had a median dish calorie error of 46.9 % (95 % interval 41.5 to 51.6) (`results/n5k_e2e/RESULTS.md`). On Madima23 (20 meals of single-frame iPhone LiDAR captures with photogrammetry geometry) the simulated sensors "do not reproduce the real sensor's volume behaviour (real reads items too near, +22 points; simulated sensors -4 to -11 points)" (`docs/MADIMA23.md`, section 0). Both are development checks of earlier code; neither tests the first frozen configuration and neither can be pooled with the simulated results.

**Cannot be claimed.** Any real-world accuracy of volume, mass or calories; that the ranking of volume policies, or the size of any gain, carries from simulated plates to real ones; that a component trained on simulation works on real scans.

**What would carry it.** Real plated meals with a measured volume and an independent calorie truth. The designed session (`docs/REAL_SESSION_PREREG.md`, section 7) states what it could decide: an interval estimate of the volume bias with a half-width of about 1.5 to 3.7 % depending on the error spread (2.4 % at the spread measured on four earlier pairs), and a verdict on a ±3 % claim only if the pipeline is nearly unbiased.

## 2. The simulated sensor and pose models rest on few real scans, and the headline depends on them

Sources: `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_ANATOMY.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/MADIMA23.md`, `docs/TRUEDEPTH_SIM.md`, `docs/VOLUME_MODEL.md`, `docs/SIM_V2.md`

**What the documents state.**

* **Pose drift.** The simulated poses carry a random-walk error of 7.8 mm and 2.3 deg per frame. Against the two real scans their rotation inconsistency is about twice the real one, their translation inconsistency about the real one (ratio 1.13 [0.93, 1.41]) and their global tilt (about 2 deg) is 3 to 10 times the real up deviation; real drift accrues per unit time and is gravity-anchored (`docs/CONFIRM_PREREG.md`, section 9, quoting `docs/POSE_DEPTH_REFINE.md`, section 8.3; N = 2 real scans, upper bounds). Because the simulated drift grows with the frame count, the low-ring capture (32 frames) is penalised against the standard one (24 frames) relative to a pose model matched to the two real scans (`docs/CONFIRM_RESULTS.md`, section 8; development evidence on 21 scenes). So the size of the capture effect depends on a drift model that rests on two scans, in a direction the documents think understates it.
* **Depth sensor.** The second sensor model's "calibration is calibration, not validation" (`docs/CONFIRM_RESULTS.md`, section 8). Against real iPhone depth the persistent low-frequency error at the plate is about 5 mm; only the highest simulated level (4.8 mm) is consistent and the low and nominal levels are 2 to 10 times too small; real items also read 4.8 mm nearer than the plate, which no simulated preset reproduces (`docs/MADIMA23.md`, section 0; upper bounds). An independent check "did not confirm the `iphone_v2` tilt / edge tuning" (`docs/VOLUME_MODEL.md`, section 6, quoted from the project's research history).
* **The headline moves with the sensor model.** On the first sealed set the volume gain of the first frozen configuration over the shipped pipeline is -5.1 [-6.7, -3.2] points on `iphone_v2` (sealed test) and -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] on the two second-sensor-model variants, whose intervals include 0 (`docs/CONFIRM_RESULTS.md`, section 1; pre-registered sensitivity rows, exploratory). An exploratory anatomy finds that the gain on plates that carve in both captures is "gone" on both other models (-0.9 and -0.9 against -5.5) (`docs/CONFIRM_ANATOMY.md`, conclusion 3).
* **Frame count.** The simulated scans have 24 views, 12 to 17 degrees apart; real scans have 100 to 300 frames at 0.2 to 1.5 degrees. The study that measured this concludes that "the simulated frame-count conclusions do not transfer to video-rate scans" (`docs/TRUEDEPTH_SIM.md`, section "More views?", item 5).
* **Front sensor.** The simulated front (TrueDepth) sensor has no real data behind it: "every parameter is from the literature or assumed" (`docs/TRUEDEPTH_SIM.md`, section "Limitations").
* **Users.** Whether people accept the low ring, and whether the real sensor behaves like the simulator at grazing angles (the simulator uses 1.9 times the noise amplitude at 70 deg incidence), are not tested (`docs/CONFIRM_PREREG.md`, section 9).

**Cannot be claimed.** That the capture gain of -5.1 points (or any simulated gain) holds on real phones; that the second sensor model's results validate the first; anything about scans of video length or about the front sensor.

**What would carry it.** Sensor and pose models fitted on many real scans (the project estimates about one week to refit on a public real-LiDAR dataset, `docs/SIM_V2.md`, backlog) and a real paired test of the two captures.

## 3. The composition of a test set decides its headline

Sources: `docs/CONFIRM_ANATOMY.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_NOISE.md`, `docs/VAL_DEV_TABLE.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/writeup/tables/dataset_bands.csv`

**What the documents state.**

* The first sealed set is drawn family-balanced (families equally likely, cap 10 %, 2 to 7 items per plate) from small scanned objects: 53 % of its items are below 20 mL, against 12 % on the validation plates and 6 % on the older development plates; 78 % are concave, against 17 % and 50 % (`docs/CONFIRM_ANATOMY.md`, conclusion 1; `docs/writeup/tables/dataset_bands.csv`). The validation plates hold no item below 10 mL and only five families (`docs/FULL_PLATES.md`, section 0.8; `docs/VAL_DEV_TABLE.md`, section 4).
* The same estimator scores about twice as high on the sealed-type rows: the blend has a median item error of 7.549 on the validation plates. Its score on the fitting rows (the first sealed set outside the held-out families plus the train development set; the larger of the two sensor models' medians) is 14.10, which is 2.80 points below the shipped gate's (`docs/FULL_PLATES.md`, section 3, decision record; development). An exploratory anatomy attributes most of it to who the items are: convex items err alike in all three sets (10.6, 10.3, 10.2) and, at the validation set's size-and-shape mix, the sealed errors of the shipped pipeline and of the first frozen configuration would be 15.5 and 11.4 against 10.9 and 9.6 on validation, which is 67 % and 83 % of the gap (`docs/CONFIRM_ANATOMY.md`, conclusion 1; exploratory).
* Five thin families (27 % of the items) carry 50 % of the first frozen configuration's summed error and 60 % of its over-estimate; items below 20 mL carry 73 % and 81 % (`docs/CONFIRM_ANATOMY.md`, conclusion 1). Of the 88 development items below 10 mL, 75 are tortilla chips, and every volume arm over-estimates them by 145.7 to 186.7 % in the median (`docs/FULL_PLATES_NOISE.md`, the reading at the end of the document, point 1). So the "small-item problem" on the development families is one thin food.
* The validation plates' calorie population is dominated by two foods: falafel and crab cake make up 70 % of the true calories (`docs/VAL_DEV_TABLE.md`, section 4).

**Cannot be claimed.** One number as "the" error of the pipeline; a comparison of a sealed-type headline with a validation headline, with an older table or with the literature; a statement about meals as people eat them (the draw is by family, not by meal).

**What would carry it.** Every headline reported by stratum (size, convexity, family) next to the pooled number, and a test set drawn to a stated meal distribution (suggestion; no document designs one).

## 4. Selection on development data; the held-out families and the second sealed set share their foods

Sources: `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_ANATOMY.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/SIZE_POLICY.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/FULL_PLATES_THIN.md`, `docs/S3D_EASY.md`, `docs/NAMER2.md`, `docs/STATE_OF_WORK.md`, `docs/writeup/tables/dataset_overlap.csv`, `docs/writeup/tables/dataset_sets.csv`

**What one sealed result licenses.** The first sealed test's own licence sentence: "FROZEN-1 improves on the shipped pipeline in median per-item volume error on simulated `iphone_v2` plate scans of held-out foods: H1 SUPPORTED, N = 285, -5.1 [-6.7, -3.2] points, no harm flag." The document adds: "Nothing else follows from them." (`docs/CONFIRM_RESULTS.md`, section 1; sealed test). The family-clustered interval of the same estimate is [-7.62, -2.51] (27 family clusters), with the same sign.

**What the documents state.**

* **Development data is spent.** Since it was scored, the first sealed set is development data: "no threshold, margin, factor, family list or gate rule chosen after looking at it can be confirmed on it" (`docs/CONFIRM_ANATOMY.md`, section 5). Many studies used the same development plates (validation, older development, train development). The documents flag the winner's curse: a naming configuration that was the best of about 380 development configurations shrank from +13.1 to +5.0 on the test it was later scored on (`docs/CONFIRM_PREREG.md`, threat 10). The constants of the shipped geometry stage were fitted on development data (an audit of 2026-12-01 lists the underside constant 0.20, the shell constant 0.7 mm and a bulk-kind scale of 0.87, and says the reported held-out numbers are "optimistic by an unknown amount", `docs/STATE_OF_WORK.md`, section 7.1; quoted, not re-checked here).
* **The held-out families were read four times.** Eleven of the first sealed set's 27 family units were set aside by a hash rule and hold 514 of its 1209 scored items (42.5 %); the document calls it "a weakened hold-out: an exploratory note has already looked at every sealed row" (`docs/SIZE_POLICY.md`, section 0.4). Their rows were read by the size-policy study, by the first full-plate stage, by the third full-plate stage ("third use") and by the chain stage ("fourth use"), each after its decision record was committed and with nothing chosen after the reading (`docs/FULL_PLATES.md`, section 13; `docs/FULL_PLATES_CHAIN.md`, section 0). A fifth use is declared for the thin-sheet stage (`docs/FULL_PLATES_THIN.md`, sections 0.4 and 0.6). Each later decision was made knowing the earlier readings. The naming study also read the held-out plates once, for the shipped naming and the oracle rows only (`docs/NAMER2.md`, section 2.5).
* **The second sealed set reuses the held-out foods.** Its 200 primary plates (829 items in the lists) draw from the same 135 held-out meshes of 27 families, and "all 27 held-out families were used by the first sealed set"; the six food families that no earlier set used cannot be included, because they belong to the train or validation splits and no mesh of them passes the plate rule (`docs/CONFIRM2_CAPTURE.md`, sections 1.1 and 1.4; `docs/writeup/tables/dataset_sets.csv`, `docs/writeup/tables/dataset_overlap.csv`). The thin-sheet declaration says the consequence: it can confirm a rule "on new plates of the same chips, not on new thin foods" (`docs/FULL_PLATES_THIN.md`, section 0.9). PENDING: the result file of the second sealed test (not yet in the repository, not yet named).
* **Single-food sets.** The 28 held-out single-food objects (11 categories) were scored by two studies; the second one is labelled apart from the registered held-out result (`docs/S3D_EASY.md`, section 7.8).

**Cannot be claimed.** That a configuration chosen on development plates has a stated error on new foods; that the second sealed test measures generalisation to new foods, to a new generator or to real scenes; that the held-out families are untouched.

**What would carry it.** A new sealed set with new scanned foods (new families, thin and small ones included), scored once after a pre-registration; the existing pool has no unused plate-eligible family.

## 5. The volume-policy results use true masks

Sources: `docs/FULL_PLATES.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/FULL_PLATES_THIN.md`

**What the documents state.**

* The full-plate stages that compare space carving, plane closing and the blend use the true object masks: "The masks are the true ones. The numbers are the ceiling of the estimator on plates, not the pipeline as it runs" (`docs/FULL_PLATES.md`, section 6; development).
* With the chain's own masks on the first sealed set and the validation plates, the picture changes. Neither the blend nor plane closing holds all five conditions of the stage's rule: the blend fails the first only (score difference to the shipped gate -2.05, family-clustered interval [-5.24, +0.38]) and plane closing fails the third and fifth, both narrowly (`docs/FULL_PLATES_THIN.md`, amendment A3, quoting `docs/FULL_PLATES_CHAIN.md`, sections 3 to 5; development). In that stage the family-clustered and scene-clustered intervals of the blend's first condition disagree about excluding 0, and plane closing's margin on the third condition is smaller than a hundredth of a point (`docs/FULL_PLATES_CHAIN.md`, section 7).
* For the shipped gate alone, the chain's masks and the true masks give median item errors of 19.57 and 19.64 on the first sealed set under `iphone_v2`, 21.69 and 19.88 under the second sensor model, and 9.62 and 9.19 on the validation plates (`docs/FULL_PLATES_CHAIN.md`, section 0, the reference-arm read).

**Cannot be claimed.** That the blend (or plane closing) beats the shipped gate in the running pipeline; the blend's carry-over to plates is a ceiling result.

**What would carry it.** The pending second sealed test, run with the chain's own masks and a declared volume arm (PENDING: the second sealed test's result file).

## 6. The size of the error, and what a median hides

Sources: `docs/CONFIRM_RESULTS.md`, `docs/STATE_OF_WORK.md`, `results/confirm/main/summary.md`, `docs/VOLUME_ORACLE_LABELS.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/FULL_PLATES.md`

**What the documents state.**

* On the first sealed set the first frozen configuration has a median per-item volume error of 19.6 [17.8, 21.8] %, against 24.7 [22.6, 26.5] % for the shipped pipeline; the signed median is +15.2 [+13.0, +17.6] %, an over-estimate; per-plate calorie error is 23.3 [20.7, 28.6] % on the 98 plates that carry a calorie truth (`docs/CONFIRM_RESULTS.md`, section 4.1; sealed test for the volume row).
* The whole volume effect is carried by the capture change (-5.5 [-7.1, -3.7] points); the segmentation and naming package changes volume by +0.2 [-0.2, +1.3] (`docs/CONFIRM_RESULTS.md`, section 4.1).
* A median hides the tail: the 90th percentile of the per-item error is 83.8 % for the first frozen configuration and 100.0 % for the shipped pipeline, and 30 % and 24 % of their items are within 10 % (`results/confirm/main/summary.md`; `docs/CONFIRM_RESULTS.md`, section 11).
* Sensing is not the only limit. On 25 development scenes the per-item median is 15.0 [11.0, 23.3] % with shipped poses, 11.0 [8.8, 16.5] % with true poses and 7.4 [5.3, 13.6] % with true poses and noise-free depth; "with perfect sensing the per-item median is 7.1-7.4 %" (`docs/VOLUME_ORACLE_LABELS.md`, section 0; `docs/POSE_DEPTH_REFINE.md`, section 7; development). Both the blend and the shipped gate over-estimate: their signed medians are +7.54 % and +12.95 % on the fitting rows under `iphone_v2` (`docs/FULL_PLATES.md`, section 3).

**Cannot be claimed.** "Within 10 %" for volume or calories, or the level of "about 13%" that the thesis question took from published 2D RGB-D work on Nutrition5k (`docs/STATE_OF_WORK.md`, section 1); that the typical plate sits near the median; that better sensing alone would reach the project's goal in this simulator.

**What would carry it.** A per-plate error distribution (quantiles, share within 10 %) reported with every median; for the goal itself, a shape prior for what no camera sees (see the future-work file).

## 7. The truths: mesh volume, a nutrition table, handbook density

Sources: `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_PREREG.md`, `docs/VAL_DEV_TABLE.md`, `docs/MF3D_SINGLE.md`, `docs/REAL_CHECK.md`, `docs/REAL_SESSION_PREREG.md`, `docs/AGENT_SYSTEM_DESIGN_VAL.md`

**What the documents state.**

* The simulated volume truth is the mesh volume. Mass and calorie truth are sheet values of the scanned objects, and the same food-composition table prices the pipeline's output: "the kcal errors are lower bounds for real food" (`docs/VAL_DEV_TABLE.md`, section 4), and with the right name the calorie-per-gram error is "near zero at right names by construction" (`docs/AGENT_SYSTEM_DESIGN_VAL.md`, section 4). The sealed test lists this as threat 13 and uses 98 of the 285 scenes for its calorie test; the paired difference in per-plate calorie error between the first frozen configuration and the shipped pipeline is -13.9 [-23.2, -1.6] points on those 98 scenes and -8.0 [-14.0, -2.4] on all 278 scenes with a usable calorie truth (`docs/CONFIRM_RESULTS.md`, section 11; pre-registered sensitivity row, exploratory). Meshes with suspect weights are excluded from the calorie population (`docs/CONFIRM_PREREG.md`, threat 13).
* On the validation plates 46 items in 40 scenes carry a mass-suspect flag and are out of the per-plate calorie populations (`docs/VAL_DEV_TABLE.md`, section 4).
* The real truth is weaker too: the two real scans' volumes are weighed mass over a handbook density (section 1). The designed real session would again have used the nutrition table for calories, so it "cannot detect an error of the table or a food matched to the wrong table row" (`docs/REAL_SESSION_PREREG.md`, section 7).
* Five development objects are open-licence foods with no sheet weight and no calorie value; the mass and calorie populations of the single-food set are smaller than the volume population (`docs/MF3D_SINGLE.md`, section 3.9).

**Cannot be claimed.** That calorie errors measured here are the errors of real meals; that mass or calories are right "in the world"; that the table's rows are right for the food on a real plate.

**What would carry it.** Weighed meals with an independent calorie truth (packaged foods); the designed session had none.

## 8. Naming: one chain, and the calorie error it causes

Sources: `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_PREREG.md`, `docs/CONFIRM_ANATOMY.md`, `docs/NAMER2.md`, `docs/AGENT_SYSTEM_DESIGN.md`, `docs/AGENT_SYSTEM_DESIGN_VAL.md`, `docs/REAL_CHECK.md`, `docs/MADIMA23.md`, `docs/NAME_3D.md`

**What the documents state.**

* There is one segmentation-and-naming chain: SAM 3 masks, a SigLIP 2 shortlist of 10 names and a MiniCPM-V choice (`docs/NAMER2.md`, "Already tested"). The naming study's selection rule found no better arm: "decision `n0_stays`" (`docs/NAMER2.md`, section 2.1). So nothing here says how any other chain would behave.
* Naming accuracy is low. On the first sealed set the right name on the right item at the price level (same table row, or calories per gram and density within 15 %) is 39.0 [36.1, 41.9] % for the first frozen configuration, against 18.0 [15.5, 20.7] % for the shipped pipeline and 95.1 % with oracle names (`docs/CONFIRM_RESULTS.md`, sections 4.1 and 11; sealed test). The shipped pipeline is a weak namer, so the naming tests against it "are easy" (`docs/CONFIRM_PREREG.md`, threat 15).
* Names now cost more calorie error than volume does, but only on the sealed rows: with exact calories per mL the first frozen configuration's per-plate error would be 14.6 instead of 23.3, with exact volume 22.0 (98 plates; exploratory; `docs/CONFIRM_ANATOMY.md`, section 4). On the 21 older development plates the two are about equal: true volume alone gives 11.3 [4.2, 21.4] and true calories per mL alone 10.1 [5.7, 15.7], from 21.8; with true names and counts 9.4 (`docs/AGENT_SYSTEM_DESIGN.md`, section 1; development). On the 55 validation plates true names reach 7.5 from 26.3, and "after them volume and density weigh the same" (`docs/AGENT_SYSTEM_DESIGN_VAL.md`, conclusion).
* On the 98 calorie plates the arm with the new segmentation and naming but the standard capture (18.0 %) beats the first frozen configuration (23.3 %) on per-plate calorie error; the anatomy calls this "a cancellation, within noise": both arms over-estimate volume and under-estimate calories per mL, the first more so on volume, and with exact calories per mL the order flips (`docs/CONFIRM_ANATOMY.md`, section 4; exploratory).
* The naming study's best open arm lowered the pooled per-plate calorie error (19.1 [16.8, 23.3] against 26.6 [22.7, 32.0] on 167 development plates) but broke its guard on the older development plates (+5.8 [-7.3, +28.4], 21 plates), has lower name accuracy than the shipped naming at every level, and has no out-of-family evidence (`docs/NAMER2.md`, sections 2.1, 2.4 and 2.8; development).
* Real naming evidence is small: the adopted scan-level namer names the four real item-scan cells right (4 of 4), which the document limits to "2 very common, visually distinct foods on a plain plate", and one study ran 34 items of the public Madima23 captures (`docs/REAL_CHECK.md`, section 0; `docs/NAME_3D.md`, Madima23 section).
* The 8B namer changes about 3 % of its names between identical runs (4 of 129); this is not in any interval and was not measured for the sealed run's namer (`docs/CONFIRM_PREREG.md`, threat 14; `docs/CONFIRM_RESULTS.md`, section 11).
* On the validation plates falafel alone is 49 % of the true calories and 96 % of its items are misnamed, so per-plate results there say how badly one food is named (`docs/AGENT_SYSTEM_DESIGN_VAL.md`, conclusion and section 4).

**Cannot be claimed.** That naming works on real photographs of real meals; that a calorie gain from a better namer holds on new foods; a statement about "names" in general from one chain.

**What would carry it.** A naming benchmark with many foods, scored per family, on real plates; until then the sealed-set and validation numbers are simulation-only.

## 9. Few food families: intervals that are wide and rules decided at their edge

Sources: `docs/CONFIRM_RESULTS.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_CHAIN.md`, `docs/S3D_EASY.md`, `docs/MF3D_SINGLE.md`, `docs/VAL_REPEAT.md`, `docs/NAMER2.md`, `docs/writeup/tables/dataset_sets.csv`

**What the documents state.**

* The units of evidence across foods are few: 27 family units in the first sealed set (16 outside the held-out 11), 5 on the validation plates, 29 in the train development plates, 22 categories in the single-food development set and 11 in its held-out set (`docs/writeup/tables/dataset_sets.csv`; `docs/FULL_PLATES.md`, section 1; `docs/S3D_EASY.md`, section 7.8). "Five family clusters give no interval across foods" (`docs/AGENT_SYSTEM_DESIGN_VAL.md`, section 4); the repeat-capture study computed no family-clustered interval for that reason (`docs/VAL_REPEAT.md`, section 10.7, "Reading limits and what is not verified").
* A family-clustered interval is wider than a scene-clustered one: for the first sealed test's main contrast [-7.62, -2.51] against [-6.69, -3.19] (`docs/CONFIRM_RESULTS.md`, section 1).
* Several rules were decided at their edge. The blend's bias condition under the second sensor model passes by 0.63 points (8.89 against 9.52) and fails in 15.7 % of family replicates (`docs/FULL_PLATES.md`, section 6A). A volume arm's verdict at the chain stage turned on a margin smaller than a hundredth of a point, and for another arm the two kinds of cluster disagree about excluding 0 (`docs/FULL_PLATES_CHAIN.md`, section 7). On the single-food set the registered label WORSE rests on a lower interval end of +0.0125 and the interval includes 0 at 77 of 100 other seeds (`docs/S3D_EASY.md`, section 3.8). In the naming study the best arm qualifies on one rule and fails the other on a 21-plate set (`docs/NAMER2.md`, section 2.4).
* The intervals cover the sampling of scenes or families, not the pipeline's own run-to-run variation: "no replicate was run" (`docs/MF3D_SINGLE.md`, section 3.9).

**Cannot be claimed.** Any statement about a single food or family from a family table (they are descriptive); that two arms are equal because an interval includes 0 ("no gain was found" is the correct reading); that a rule that passed at its edge would pass again.

**What would carry it.** More food families in every test set, family-clustered intervals as the deciding ones, and replicate runs of the pipeline.

## 10. The thin-sheet prior

Sources: `docs/FULL_PLATES_THIN.md`, `docs/FULL_PLATES.md`, `docs/FULL_PLATES_NOISE.md`

PENDING: `docs/FULL_PLATES_THIN.md` (the scoring of the thin-sheet arms, planned after its prior table; the rows will be under `results/fullplates/thin/`). Nothing below anticipates its outcome.

**What the documents state before the scoring.**

* The prior rests on "one food family of one simulator (a few scanned chip meshes)"; the thickness is "general knowledge of two language models, not a measurement", and the simulated chips are photogrammetry meshes whose thickness may differ from real chips (`docs/FULL_PLATES_THIN.md`, section 0.9, "Limits known before the run"). No real scan of a thin food exists in the project; a heap of chips in one mask, "the usual way chips are served", is not tested.
* The class of foods the prior applies to was changed after its table was read, and before any volume was computed (amendment A3, `docs/FULL_PLATES_THIN.md`): the declared class holds four names given only by the chain, and "tortilla chips", the food the stage was declared for, is not among them, because the two models disagree about whether a chip lies flat (confidence 0.94 and 0.99, thickness 1.5 and 1.4 mm). The arm with the changed class is labelled as such; the arm with the class as first declared is scored too.
* A correction computed from the scan alone does not serve both thin and ordinary foods: the best layer arms tie plane closing on the development rows (12.44, 12.66 and 12.45 against 12.70) and lose on the validation plates (9.41, 9.69 and 10.09 against 7.55 for the blend), which hold no item below 10 mL (`docs/FULL_PLATES.md`, section 14, points 2 and 3; development).

**Cannot be claimed.** Any benefit of a thin-sheet prior; a rule for thin foods in general; that a name-based thickness works on real chips, leaves or shells.

**What would carry it.** After the pending scoring, new thin foods (not tortilla chips) in a new sealed set, and one real scan of a thin food.

## 11. What the simulator does not contain

Sources: `docs/SIM_V2.md`, `docs/PLATING.md`, `docs/CONFIRM2_CAPTURE.md`, `docs/CONFIRM_RESULTS.md`, `docs/TRUEDEPTH_SIM.md`, `docs/review_2026-10-14_synth_and_pipeline.md`, `docs/VAL_REPEAT.md`

**What the documents state.**

* **Plates only.** "No statement about bowls" (`docs/CONFIRM_RESULTS.md`, section 8); bowls were set out of scope by decision. On the older simulated scenes bowls (74 items) were the hard stratum: a median item error of 35.2 % against 17.1 [12.9, 22.2] % over all items for the iPhone LiDAR model (`docs/TRUEDEPTH_SIM.md`, headline table; development).
* **Soft and loose foods.** Sauces, soft bodies, liquids and translucent or glossy sauce films are listed as not done, with an estimate of 1 to 2 weeks; untidy plating (stacking, overlap, items resting on the rim) as 2 to 3 days (`docs/SIM_V2.md`, backlog). A separate plating study built piles of small rigid pieces and measured the heaped arm against the tidy one (22 scene pairs, +2.5 [0.0, 6.3] points); it states that heaps "in which items cover each other" need a different generator with soft food (`docs/PLATING.md`). The main sealed sets are mesh-only plate scenes (`docs/CONFIRM2_CAPTURE.md`, section 1.1).
* **Mixed dishes.** Two mixed-dish families are above the plate volume limit and are in no set (`docs/CONFIRM2_CAPTURE.md`, section 1.4).
* **Sensor and handling effects.** The front-sensor model leaves out temporal filtering, rolling shutter and frame-rate effects (`docs/TRUEDEPTH_SIM.md`, "Limitations"). The repeat captures hold the device and the person's scan-wide habits fixed, so a consensus gain measured on them "says nothing about error sources the simulator does not contain" (`docs/VAL_REPEAT.md`, section 10.7, "Reading limits and what is not verified"). An audit of the RGB generator records mild blur (0.5 to 4 px at 1920) and noise (`docs/review_2026-10-14_synth_and_pipeline.md`); no document lists a model of steam.
* **Foods.** The sets use scanned MetaFood3D objects (a non-commercial licence, `docs/DATA_ATTRIBUTION.md`) and a few open assets. The pool has 67 families (train 34, held-out 27, validation 6) (`docs/CONFIRM2_CAPTURE.md`, the section "Food families no earlier set used").

**Cannot be claimed.** Anything about heaps, piles that hide each other, sauces, soups, mixed dishes, bowls or glossy and translucent foods; that the pose-drift and noise models cover what a real person's handling produces.

**What would carry it.** The generator extensions of the project's own backlog (`docs/SIM_V2.md`) and real scans of those foods.

## 12. Density and nutrient values

Sources: `docs/density.md`, `docs/KCAL_FALLBACK.md`, `docs/KCAL_PATHS.md`, `docs/AGENT_SYSTEM_DESIGN.md`

**What the documents state.**

* The bulk densities come from cup weights, "measuring-cup packing, not plate packing": about ±25 % for piles, ±40 % for leaves, ±20 % for pieces; 32 rows are estimates and "confidence is not propagated to an interval in the pipeline yet"; "no real-meal check has been made" (`docs/density.md`, "Limits"). Of 101 categories, 51 differ by more than 30 % between pooled mass over envelope volume and the table (`docs/density.md`).
* Even with perfect names, spread inside a food floors a per-name density row near 10 % (a within-food spread of 31 %) (`docs/AGENT_SYSTEM_DESIGN.md`, section 1).
* When a name has no table row, calories come from a language model's ingredient list: matching can land on the wrong row (a cooked cactus pad on "Pad Thai, NFS" at 154 kcal per 100 g against about 22), a name with no resolution gets a generic median of 143 kcal per 100 g, and "no end-to-end calorie error on scans was measured" for this fallback (`docs/KCAL_FALLBACK.md`, "Known limits").
* A range built from the spread of three calorie paths covers the truth in 14 % of items, and disagreement between paths does not flag errors (`docs/KCAL_PATHS.md`, finding 5).

**Cannot be claimed.** Calories for foods outside the table, for loosely packed foods, or for a food whose row was found by the fallback; any uncertainty range from the density step.

**What would carry it.** Weighed real meals of loosely packed foods and a calibrated range (see the future-work file).

## 13. Engineering: not a product

Sources: `docs/demo_runbook.md`, `docs/COVERAGE_UI.md`, `docs/FROZEN_AUDIT.md`, `docs/TRUEDEPTH_SIM.md`

**What the documents state.**

* The pipeline runs on a university GPU cluster. In the demonstration flow (phone, laptop server, cluster job, result back in the app), "one real scan takes about 12.5 minutes after upload" (`docs/demo_runbook.md`). Batch timings of the frozen chain are per stage and cell (about 115 to 178 s per cell, 257 s median for the last stage on the development scenes, `docs/FROZEN_AUDIT.md`, section 6); they are batch accounting, not a latency measurement of a product.
* The live coverage guide was "written without Xcode": its phone-side code "is not compiled and has never run" (`docs/COVERAGE_UI.md`, header).
* A front-sensor scan costs 4 to 6 times a LiDAR scan in the pipeline (`docs/TRUEDEPTH_SIM.md`, "Limitations").
* Nothing runs on the device, and privacy was not studied.

**Cannot be claimed.** On-device or real-time operation; a latency; that users accept the capture protocol.

**What would carry it.** An on-device build, a latency measured on a phone, and a user study (suggestion; no document designs one).

## 14. Claims the evidence does not carry, and what is not recorded

Sources: `docs/CONFIRM_RESULTS.md`, `docs/FULL_PLATES.md`, `docs/REAL_CHECK.md`, `docs/NAMER2.md`, `docs/BAYES_FUSION.md`, `docs/POSE_DEPTH_REFINE.md`, `docs/GS_RECON.md`, `docs/S3D_EASY.md`, `docs/FULL_PLATES_THIN.md`, `docs/CONFIRM2_CAPTURE.md`

**Open questions and what is not recorded.**

* Run time per plate as a product property: not recorded (see the section on engineering).
* How many real scans stand behind each simulator parameter: not recorded in one place (the documents give 2 scans for the pose-realism check and 7 iPad scans for the sensor profiles).
* The structure of the shipped poses' residual that keeps most of the gap to true poses: not identified (`docs/SURFACE_BIAS.md`, section 3b, "Not done").
* Whether the render GPU type changes RGB between captures: not examined (`docs/CONFIRM2_CAPTURE.md`, section 5).
* The cause of nine cancelled generation tasks of the second sealed set is "not known", and its generator logs were not read, because the set is sealed (`docs/CONFIRM2_CAPTURE.md`, section 5).
* The run-to-run change of the sealed run's namer: not measured (section 8).
* The result of the thin-sheet scoring, of the fitted single-image 3D candidates (PENDING: `docs/S3D_FIT.md`, the section on the fits, and the rows under `results/s3dfit/stage2/`) and of the second sealed test (PENDING: its result file, not yet named): none exists in the repository.

| claim one might be tempted to make | why the evidence does not carry it | what would |
|---|---|---|
| The pipeline measures plated food volume within 10 % | Simulated plates only; median 19.6 [17.8, 21.8] % on the first sealed set, and 7.4 % with true poses and clean depth (`docs/CONFIRM_RESULTS.md`, `docs/VOLUME_ORACLE_LABELS.md`) | Real weighed plates; a shape prior for the unseen part |
| The first frozen configuration beats the shipped pipeline on real phones | Sealed result is simulated; -1.6 [-3.3, +0.6] and -0.5 [-2.7, +1.7] on two other sensor models (`docs/CONFIRM_RESULTS.md`) | A real paired test of the two captures |
| The extra low ring helps in general | Gain depends on a drift model fitted on two real scans (`docs/CONFIRM_PREREG.md`) | Real scans with and without the low ring |
| The blend of plane closing and carving is the best volume estimator | True masks only; fails one rule with the chain's masks; real cells disagree (`docs/FULL_PLATES.md`, `docs/FULL_PLATES_THIN.md`) | The pending second sealed test, then real plates |
| The method generalises to new foods | Held-out families were read four times and the second sealed set reuses them (`docs/SIZE_POLICY.md`, `docs/CONFIRM2_CAPTURE.md`) | A sealed set of new scanned foods |
| Calories are within 13 % or 10 % | Median per-plate 23.3 [20.7, 28.6] % on 98 plates; the truth and the prices come from one table (`docs/CONFIRM_RESULTS.md`, `docs/VAL_DEV_TABLE.md`) | Weighed meals with an independent calorie truth |
| Naming works on real meals | 4 real cells and 34 items of public real captures; simulated naming accuracy 39.0 % at the price level against 95.1 % with oracle names (`docs/CONFIRM_RESULTS.md`, `docs/NAME_3D.md`) | A naming benchmark on real plates with many foods |
| A better namer lowers calorie error | The best open arm fails its guard on one set and has no out-of-family evidence (`docs/NAMER2.md`) | A larger naming benchmark by family |
| Better poses, fused splats, stereo or a front sensor would lower volume error | Every arm tried left the volume unchanged or worse, although some lowered pose or depth error (`docs/POSE_DEPTH_REFINE.md`, `docs/GS_RECON.md`, `docs/TRUEDEPTH_SIM.md`) | A change of what is modelled, not of its size (see the future-work file) |
| A thin-sheet prior fixes thin foods | PENDING: `docs/FULL_PLATES_THIN.md`; one family of one simulator | New thin foods and a real thin-food scan |
| A "scan complete" display or a volume interval can be shown to the user | A 95 % volume interval at the shipped rung covers 79 %; no stop rule qualified (`docs/BAYES_FUSION.md`, section 5) | A validated stop rule and a calibrated interval |
| The system works on a phone, on bowls, soups, heaps or mixed dishes | Nothing runs on a phone; the simulator lacks these foods (sections 11 and 13) | Generator extensions and real scans |
