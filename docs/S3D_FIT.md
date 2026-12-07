# S3D_FIT: fitting a SAM 3D shape to the scan and closing the part the scan misses (track MAIN/s3dfit)

## 0. Declared before any number of this track is computed (planner, 2026-12-06)

**0.1 The owner's question** (2026-12-06, verbatim): "for the sam3d can't we just do like the fitting we did for the midterm and then closing it with the pard missing? let's research that fitting method please". Context: `docs/S3D_EASY.md` scored the midterm's SAM 3D methods on the EASY-single DEV set at the standard capture and found no gain over plane closing (section 3.5 there). Two of its rows are the reason for this track. (a) The TRUE shape pushed through the midterm's scale step (O_ext) scores 19.8 [17.1, 31.2] with signed medians -12.8 / -19.8 (ip / v3b), about what SAM 3D's own mesh scores through the same step (S_ext 20.4 [10.0, 32.0], signed -9.7 / -20.4): on these scans the midterm method loses on the FIT, and what the SHAPE is worth cannot be read off. (b) The one arm that uses the shape only for what the scan did not see (S_hid, 7.2 [5.9, 11.4], plane closing 7.7) removes only the carve survivors under the shape's underside, not the rest of the unseen side.

**0.2 Questions.**
* Q1 (the composition): if a shape were the true one, exactly placed, how accurate is "the scan where it saw the food, the shape where it did not"?
* Q2 (the shape): how accurate is SAM 3D's shape when it is placed as well as the truth allows?
* Q3 (the fit): how accurately does a fit place a shape from the scan alone? (The true shape through a fit gives the fit's own error.)
* Q4 (the arm): SAM 3D's shape through the fit and the composition, against plane closing, the owner's blend, S_hid and the ceilings.
* Q5 (the midterm fit): which quantity of the extent step is off at the standard capture, and is it still off when the scan goes all the way round, as the midterm's real scans did?

**0.3 The volumes (compositions) of a placed shape M** on the item of a cell. C = the survivors of the forced carve of the same run (the capture S_hid uses), P = the observed item points, `v_carve` and `hidden_ml` as in `docs/S3D_EASY.md` 0.9.9.
* **V_close** = `v_carve` + `hidden_ml` - X_M, with X_M = the volume of the survivors that lie farther than 4 mm from every point of P and outside M (the same reach of 4 mm and the same clip to [0, 0.5 x survivors] as S_hid; the unclipped value is a read-out). The scan's own surface, with the pipeline's own correction of it, stays wherever the scan saw the food; M bounds everything the scan did not see. This is the owner's arm ("closing it with the part missing"); S_hid is the special case that removes only what lies under M.
* **V_tight** = the volume of C intersected with M: M also replaces the scan's surface where M is tighter.
* **V_mesh** = the volume of M above the item plane (the midterm's way of using a fitted shape, with the plane clip).

**0.4 Shapes and placements (the ladder).** Shapes: TRUE (the scene's true surface; an oracle) and SAM (each of the K = 12 SAM 3D meshes per item that `docs/S3D_EASY.md` produced; no new SAM 3D run at the standard capture). Placements: ORACLE (the true shape at its true pose; a SAM mesh under the similarity transform that maximises its overlap with the true shape: uses the truth) and FIT (a fit from the scan alone, 0.5). The item value of a SAM arm is the median over its views (the midterm's aggregate); read-out: the view with the lowest fit residual. The four cells: TRUE x ORACLE = the ceiling of the composition (Q1); SAM x ORACLE = the ceiling of SAM 3D's shape (Q2); TRUE x FIT = the fit's own error (Q3; the fit is started away from the true pose); SAM x FIT = the deployable arm (Q4).

**0.5 Fits.**
* E0: the midterm's extent step as ported (scale from the height and the long horizontal extent of the item points, SAM 3D's own pose): the reference.
* E0i: E0 followed by the rigid alignment S_hid uses (`s3d_icp.icp`, scale fixed): the literal reading of the owner's sentence.
* R1: a similarity fit (scale, rotation, translation: 7 parameters) that uses what the scan knows and nothing else: the observed points lie on the shape's surface (robust loss), the shape stays inside C (the scan saw the rest empty), the shape rests on the item plane; started from E0's placement and from re-scaled and turned copies of it; the lowest objective wins.
* R2: R1 with a separate vertical scale (8 parameters).
The exact objective, constants, starts and optimiser are fixed in a worker's reading (`docs/S3D_FIT_METHODS.md`) and validated on synthetic scenes of known volume BEFORE any fit is run on a DEV item. If the literature survey of this track (`docs/S3D_FIT_SURVEY.md`) shows a recipe clearly better suited, it may be added as R3 at that point, with the reason. No constant is tuned on DEV volumes: constants come from the midterm or S_hid (4 mm, the trim), from the run's own noise estimate, or from the synthetic validation.

**0.6 Data.** The 46 DEV scenes of EASY-single at the standard capture T0, both sensors, GT masks and the chain's masks, rung B (primary), rungs P and NP as read-outs: the cells, runs, captures and SAM 3D meshes of `docs/S3D_EASY.md` (cluster, read-only for this track). No TEST scene, no scene of s996000-s997999, nothing under `results/voldial/test`, `results/s3deasy/test_inputs`, `results/s3deasy/test_score` or `$S/s3deasy/test` is read or run by this track. For Q5 the extent quantities are also computed at the complete-coverage capture T6 (CPU only). SAM 3D views at T6 need a GPU job and are a later, separately declared step.

**0.7 Metrics and comparisons.** As `docs/S3D_EASY.md` 0.5: median absolute percentage error per sensor, score = the worse sensor's, signed medians, p90, populations all and 20 mL and above, category-clustered percentile intervals (B = 10 000, seed 20261206, the same draws). References on the same rows: plane closing (C2), the owner's blend (C1 = BL|w0.75), the shipped gate, S_hid, S_ext, O_ext, O_hid1, O_hid2. Paired differences of every arm to C1 and to C2.

**0.8 Candidates and verdict.** Candidates of the rule (12): {E0i, R1} x {V_close, V_tight, V_mesh} with SAM shapes and the median over views, and each of the six blended with plane closing at weight 0.75 on plane closing (the log-blend of `docs/VOL_DIAL.md`). R2 and the best-residual view are read-outs, unless the worker's reading, before any DEV fit, puts R2 in the place of R1 on the synthetic evidence. Selection by leave-one-category-out with the pick rule of `docs/VOL_DIAL.md` 0.7 (tolerance 0.3 points, fewest changed constants), guards off; the bias condition is reported separately (signed median of the pooled predictions within +-3 % under both sensors). Verdict on DEV, GT masks, rung B, T0, all items: **CANDIDATE** if the paired difference of the procedure's score to C1 excludes 0 on the improving side, the bias condition holds, and with the chain's masks the chosen arm is not worse than C1 by more than 1.0 point; **WORSE** if the interval excludes 0 on the other side; else **NULL**. A CANDIDATE is a reason to freeze at most two arms and test them on held-out foods; it is not a result. The oracle cells are never candidates.

**0.9 Checks.** (1) Truth enters only the cells named oracle; the FIT of a SAM shape reads no truth (the leak guard of s3deasy, extended to this track's code). (2) Synthetic scenes of known volume (compact, elongated, flat and concave shapes; cameras on an arc as at T0 and on a full ring; depth noise at the two sensors' levels; points missing near the outline): each fit's volume error and bias are reported before DEV. (3) Identities: E0's unclipped mesh volume equals S_ext of `docs/S3D_EASY.md` on every cell to 1e-6 mL; V_close with M = all of space equals `v_carve` + `hidden_ml`, and with M empty and no clip equals that minus the survivors farther than 4 mm from P; the TRUE x ORACLE value of X_M is compared with the unseen components of the budget (the inputs of O_hid1) and the difference explained. (4) Deliberate-defect tests of every new module. (5) An independent re-derivation of the headline table by a second agent. (6) Every number of the doc from a committed file, with a number check.

**0.10 Planner's expectation** (quoted in the result, not graded by the worker). Q1: with the true shape exactly placed, V_tight close to O_hid2 (2.5) and V_close close to O_hid1 (6.0). Q5 and Q3: the midterm's extent step loses because the extent of the observed points is smaller than the object's (points are missing near the outline and on the side the standard capture samples thinly; the largest azimuth gap of its frames is a median 82 degrees), more so under lidar_v3b; I expect it to be much smaller at the complete-coverage capture, and I expect R1 with the true shape to be below 5 % at rung B. Q2: I do not know, and this is the number the track exists for: if SAM 3D's shape at its best placement is within a few percent, the owner's arm can beat plane closing; if it is near 10 % it cannot. Q4: no confident expectation; my earlier expectation that no SAM 3D arm beats the owner's blend was about the midterm's fit, not about this one.

**0.11 Limits known before starting.** Simulated renders, not photographs; the SAM 3D pointmap used the iphone_v2 depth for both sensors; 46 items in 21 categories, so selection among candidates is weak evidence; the 28 TEST objects of EASY-single will have been used twice before this track could ask for a held-out test, so the held-out design (a third labelled event on those objects, or new single-food scenes from meshes never used) is the owner's decision when a CANDIDATE exists.

## A. Amendments (dated; planner's text, verbatim)

**A1 (2026-12-06, planner; written before any fit was run on a DEV item and before the planner had read any ceiling number of this track). Silhouette geometry: in the fit, in the choice among the meshes and in the composition. The owner, 2026-12-06: "can we lean into the silhouette geometry more also?"**

1. *What is known* (`docs/VOL_DIAL_F7.md`, round 2b; `docs/S3D_EASY.md` 3.3 and 3.6). Silhouette carving on its own does not beat plane closing at rung B at any capture (T0: 13.5 against 7.7): the simulated pose error erodes what the hull keeps, thin items lose most, and with exact poses the hull of the standard capture cuts too little (the silhouette cut of the plane-closed set at rung NP: 20.0 at T0, 11.5 at T2). It beats plane closing only with exact poses and on convex items. The hull x height-map estimate f over-estimates by +23.7 / +17.7 % at T0 on DEV and by +1.6 to +7.9 % on the four real item-scans. Silhouettes are therefore used here as a constraint on a fitted shape, not as an estimator of their own.
2. *In the fit.* The silhouette term (R3 of 0.5): the outline of the placed shape covers the item mask and stays inside it in every frame. It is the only observation that bounds the shape from the inside on the side the depth did not see. Because of item 1 the synthetic validation must include per-frame camera pose error (at least two levels, one of them of the size that item 5 measures at rung B), and the methods document must say how the silhouette term is made robust to it (a robust loss, a tolerance in pixels, or per-frame offsets).
3. *In the choice among the K meshes.* Silhouette agreement S_sil of a placed mesh = the mean, over the frames of the cell that have a valid item mask (all of them, not only the mesh's own view), of the intersection-over-union of the mesh's outline and the item mask. Aggregates of a SAM arm: MED = the median over all usable views (0.4, unchanged) and SIL = the median over the better half of the views by S_sil. S_sil is also an input the do-no-harm rule may use.
4. *In the composition.* V_sil = the volume of M intersected with F, where F is the occupancy of the hull x height-map estimate of `docs/S3D_EASY.md` 0.9.7 (outline from the masks of all frames, top from the LiDAR height map, constants unchanged): the outline and the top are measured, and everything the silhouettes and the height map do not bound comes from the shape.
5. *A diagnostic (Q6).* The per-frame misalignment between the item mask and the outline of the TRUE shape projected with the poses of the run: the shift in pixels that aligns them best and the boundary distance that remains, by capture, sensor, rung (B against P) and mask source (GT masks against the chain's). It says how much of the silhouette error is pose and how much is mask. It uses the truth and is a diagnostic only.
6. *Candidates of the rule, replacing the list of 0.8* (18): E0i x V_close x MED (the owner's first sentence read literally), and R (the fit that the methods document freezes) x {V_close, V_tight, V_mesh, V_sil} x {MED, SIL}; each pure and blended with plane closing at weight 0.75 on plane closing. Everything else of 0.8 stands (leave-one-category-out, the pick rule, guards off, the bias condition, the verdict against C1). The oracle cells get the same four compositions, computed from the saved oracle placements.
7. *Expectation (planner; quoted in the result, not graded by the worker).* V_sil of an exactly placed true shape close to V_tight. SIL better than MED only if the meshes of one item differ more among themselves than S_sil is noisy, which I do not know. The misalignment at rung B about 2 to 4 pixels at 960 px width (1 to 2 mm at the item), most of it pose; this is a guess.

**A2 (2026-12-06, planner; written after the ceilings of section 1 were committed and read, and BEFORE any fit was run on a DEV item and before the planner had seen any result of the synthetic validation of the fits). What the ceilings change in the plan of the fits.**

1. *What section 1 showed* (GT masks, rung B, T0, 46 items; `results/s3dfit/ceil/q1_tables.csv`, `q2_tables.csv`, `extent_summary.csv`, `placement_summary.csv`). (a) The composition "the scan where it saw the food, the shape where it did not" is capped by the scan's own surface: with the TRUE shape exactly placed V_close scores 7.0 [4.3, 12.3] (plane closing 7.7) and V_tight 16.6 [7.9, 24.3], because the carve survivors do not contain the whole object (signed -8.5 / -16.6). The shape's own volume above the item plane, V_mesh, loses 0.1. (b) SAM 3D's shape is good when it is well placed: the aligned mesh alone scores 6.8 [4.6, 10.2] as the median over the views, 2.7 [1.6, 6.0] for the best view and 2.5 [1.4, 3.7] with a separate vertical scale; the oracle stretches the meshes vertically (median ratio 1.05 per item, 90th percentile 1.63). (c) The midterm's extent step loses on the height (r_h 0.938 / 0.882), not on the horizontal extent (about 0.97), and not less at the complete-coverage capture; its placement is a median 17 to 19 degrees of tilt and 3 to 11 % of scale away from the oracle's. My expectation of 0.10 for Q5 (horizontal extent, coverage) was wrong.

2. *Consequences.* The fitted shape's OWN volume is the composition that can gain; the fit needs a vertical scale of its own and must be able to turn the shape; and which of the K meshes is used matters as much as how it is fitted.

3. *Fits that are candidates.* Both the 7-parameter fit (R7: scale, rotation, translation) and the 8-parameter fit (R8: R7 with a separate scale along the plane normal), each with the terms that the methods document freezes on the synthetic evidence (the silhouette term only if it survives the pose-error validation of A1 item 2). The choice between R7 and R8 is made by the rule of 0.8 inside the leave-one-category-out folds, not by the planner from section 1.

4. *Pruning of compositions by their ceiling (a rule, applied before any fit is scored).* A composition whose TRUE x ORACLE score (GT masks, rung B, T0, all items) is above plane closing's score on the same rows is not a candidate; it stays a read-out. By the committed tables V_tight is out (16.6 against 7.7); V_close (7.0) and V_mesh (0.1) stay. V_sil is decided the same way from its own TRUE x ORACLE cell, which is computed and committed before any fit is scored.

5. *Candidates of the rule, replacing A1 item 6.* E0i x V_close x MED (the owner's first sentence read literally); and for each of R7 and R8: V_mesh x MED, V_mesh x SIL, V_close x MED, and V_sil x MED if V_sil survives item 4. Each pure and blended with plane closing at weight 0.75 on plane closing: 18 candidates with V_sil, 14 without. Read-outs, never candidates: V_tight; SIL for the other compositions; the single view with the highest S_sil; the view with the lowest fit residual; every oracle cell. Everything else of 0.8 stands.

6. *The fit's own error (Q3), how it is measured.* TRUE x FIT: the true shape is given to each fit from starts that imitate what a SAM mesh gets: the true placement changed by a scale factor between 0.8 and 1.25, a rotation of up to 30 degrees about a random axis and a shift of up to 2 cm, three fixed seeds per cell; the item value is the median over the seeds. A fit whose TRUE x FIT score at rung B is above plane closing's is reported as such; its SAM arms stay candidates (the rule decides), and the result says which part of an arm's error is the fit's.

7. *The observed points.* If the item points of the run sit systematically inside the true surface (the other session, track PAR/recon, measures this on the same cells), a fit that puts the shape's surface on them is biased low. No correction is part of the fits of this amendment; a correction, if one is wanted after TRUE x FIT is seen, is a dated amendment with its own held-out caveat.

8. *Expectation (planner; quoted in the result, not graded by the worker).* TRUE x FIT at rung B between 3 and 8 %: the fit cannot be better than the points and silhouettes it is given, and section 1 says the scan's surface is where the error is. The best deployable arm (I expect R8 x V_mesh, with SIL or MED) between 5 and 9 %, so close to plane closing and the owner's blend, with the blended version a little lower; a clear gain over the owner's blend (an interval that excludes 0) I consider possible but not likely at rung B, and likely at rung NP.

### A3. Planner's amendment of 2026-12-06 15:42 CST: what the other session's anatomy of the scan changes, and a calibration read-out for all arms

Written by the planner at 15:42 CST by the clock read before writing, before any fit of this track on a DEV food, before any part file of the synthetic sweep was opened by anyone, and after reading the note of the parallel session named in item 1. Inserted verbatim by the stage-2a worker and committed alone.

1. *Source.* PAR/recon stage 2a, "the anatomy of the short extents" (`/home/nate/data/foodseg_par/coord/recon_anatomy_for_main.md`, sha256 `93d36f4890f2b73f23964326d27696cff9dacbb19a609b429187adf1c1501a03`; branch `par-tracks`, results commit `0d848874`). DEV, capture T0, 46 items, medians over items, measured against the true surface (in-sample, truth-based). MAIN has not re-derived these numbers; PAR's gate reproduces MAIN's `extent_rows.csv` on all 276 cells with relative difference 0. Its stated limit: at rung B the true samples are placed by MAIN's rigid registration of the whole cloud, so an offset common to all points cannot show.

2. *What it measured* (mm; iphone_v2 / lidar_v3b at rung B; NP for both sensors). Signed distance of the item's lift points to the true surface, top-facing / side-facing / all: NP 0.00 / -0.10 / -0.05; B iphone_v2 +0.17 / -0.21 / -0.07; B lidar_v3b -0.78 / +0.06 / -0.20. Vertical bias of the upper cap: NP -0.22, B +0.12 / -1.18. The item plane (the run's plane raised by the dish offset) above the true base: NP 0.12, B 0.79 / 1.21. Share of the true upper cap with a lift point within 2 mm: NP 1.00, B 0.88 / 0.66. Outline short on the long axis by 2.8 (NP), 2.6 / 3.1 (B), on one side (a hidden side, the same at NP and B). Median item height 39 mm.

3. *A2's decision stands.* There is no general inward shift of the points, so no point-offset correction is added to any fit (A2 said none would be).

4. *What a fit inherits, stated as a prediction before any fit.* A fit that rests the shape on the item plane and puts its surface on the seen points takes over the raised plane (0.8 / 1.2 mm) and, under lidar_v3b, the low upper cap (about 1.2 mm). With the TRUE shape the 8-parameter fit (free vertical stretch) should therefore lose about 0.8 mm of height under iphone_v2 and about 2.4 mm under lidar_v3b: about 2 % and 6 % of the volume of a 39 mm item in the median, more in per cent on flat items. The 7-parameter fit should lose less than that, because the side points hold its one scale. The synthetic scenes use the exact plane and cannot show this. The height read-out of TRUE x FIT (per sensor and fit: fitted height against true height, in mm and per cent) is the check of this prediction.

5. *Nothing of the fits, the candidates or the verdict changes.* The library, the candidate list of A2 (after its pruning) and the rule of 0.8 are as declared. The plain arms are the candidates.

6. *One read-out is added, for ALL arms alike* (every fitted arm, E0i, and the references C1, C2, R0; pure and blended): the leave-one-category-out multiplicative calibration. For an item of the held-out category the arm's volume is divided by b, the median over the items of the other categories of that arm's V / V_true, taken per sensor, mask source and rung. Scores and intervals as for the plain arms, in a separate table headed "calibrated (read-out)". It answers two questions: whether one factor per sensor removes the loss of item 4, and whether the ranking of the arms depends on it. No verdict is attached to it and it is not a candidate. If a calibrated arm is ever proposed for a held-out event, its factor is frozen from all DEV items first and stated in the proposal.

7. *Environment.* The fits of stage 2 run on this machine (the owner's rule of 2026-12-06, 14:15 CST) under the system python (3.10.12; numpy 2.2.6, scipy 1.15.3, trimesh 5.2.2), the same interpreter as the synthetic validation. The rows of section 1 were computed in the cluster's environment (python 3.12; numpy 2.5.3, scipy 1.18.1, trimesh 5.1.1). Before any new fit, E0 is recomputed here for every DEV cell and E0i for every eighth cell, and compared with the committed values; the largest absolute and relative differences are reported per quantity. If a volume differs by more than 0.5 % on any cell, the run stops and the planner decides.

8. *Expectation (the planner's).* The calibration read-out narrows the gap between the fitted arms and plane closing under lidar_v3b and changes little under iphone_v2; it does not by itself make a fitted arm better than the owner's blend.

### A3.1 Planner's note of 2026-12-06 16:33 CST: the owner removed the rule; the fits of stage 2 run on the cluster

Written by the planner at 16:33 CST (the clock was read right after writing), before any fit of this track on a DEV food. Inserted verbatim and committed alone.

1. *The owner's word.* At about 16:29 CST the owner wrote in MAIN's session: "wait nvm we can run on cpu in the cluster actualy", and a few minutes later: "remove that rule". The rule of 14:15 CST quoted in A3 item 7 is gone.

2. *Where the fits run.* The fits of stage 2 (TRUE x FIT and SAM x FIT on the 276 DEV cells) run on the cluster as arrays of CPU tasks, in the environment that computed section 1 (python 3.12; numpy 2.5.3, scipy 1.18.1, trimesh 5.1.1). Nothing else of A2, A3, 0.13 or 0.13.1 changes: cells, inputs, fits, starts, seeds, volumes, candidates, scorer, read-outs.

3. *The environment gate of A3 item 7 becomes two checks.* (a) In the fit job on the cluster, E0 for every DEV cell and E0i for every eighth cell must reproduce the committed values of stage 1a to within 1e-9 relative (the same environment computed them); a cell that does not stops the batch. (b) On this machine the same recomputation is kept as a read-out of how much the two environments differ (largest absolute and relative difference per quantity); it stops nothing.

4. *The synthetic validation* of the library ran partly on this machine and partly on the cluster (`docs/S3D_FIT_METHODS.md` 3.8); the comparison of the two environments on the scenes computed in both is reported there.

### A4. Planner's amendment of 2026-12-06 21:14 CST: the shape that the fits are given for SAM 3D's meshes; run 1 becomes a labelled record; run 2

Written after run 1 of the DEV fits was fetched and gated without truth, and before any fitted volume was compared with truth. Nothing in it uses an error of a fitted volume; the planner has seen none.

**1. What the truth-free check of run 1 showed.** The fit library (`eval.s3dfit_fit.Shape`) expects one closed surface. SAM 3D's meshes are two walls a fraction of a millimetre apart (wall gap 0.82 % of the longest extent in the median, 0.77 mm at SAM's pose scale; `results/s3dfit/stage2/dw_meshes_tables.md`). Of the 1101 meshes of the 46 DEV scenes the library reads 843 (76.6 %) as a solid that is 11 % too small (median ratio of the library's volume to the filled solid 0.887) and 207 (18.8 %) as a thin shell (median ratio 0.182): there the two walls leave an opening, and the library's flood fill enters between them. On the partial fetch of run 1 (158 of 276 cells) the pooled median ratio was 0.8406 and the gate's rule (median at least 0.85) tripped; the planner decided at 19:07 CST that run 1 is not the candidates' run. On the full fetch the pooled median is 0.8592 and the per-mesh median 0.8600, so the rule as coded does NOT trip (`results/s3dfit/stage2/fit_gates_run1.json`: computed field "passed"). The decision stands all the same, for the reason the rule was written for: 217 of 1101 meshes (19.7 %) are read at less than half of their filled volume, and the library's own closed volume is negative in about 88 % of the SAM fits. A median cannot see a second mode. The synthetic validation of the library (`docs/S3D_FIT_METHODS.md`) used single-wall shapes, so the freeze was decided for the input this amendment restores, not for the one run 1 was given.

**2. What a double wall does to the frozen fits, on synthetic scenes** (`results/s3dfit/stage2/dw_synth_tables.md`; 70 bench scenes, start as on DEV; outcome = the volume of the true solid at the fitted placement; difference to the same scene with a single wall, in points of volume): closed double wall +2.9 [2.6, 3.2] (R1) and +3.6 [3.1, 4.5] (R2) at 1 mm of depth noise, +4.6 [3.7, 5.3] and +4.6 [4.0, 5.5] at 3 mm; with an opening +2.5 to +4.3; the shift is above +1 point in 94 to 100 % of the scenes and grows where the wall gap reaches the library's grid pitch (+7.8 / +8.2 at 3 mm). For the meshes with an opening the library's diagnostics are those of a wrong shape (flagged by the frozen do-no-harm rule in 100 % of scenes, against 0 to 3 % for a single wall at 1 mm). The extent start (E0) is not affected.

**3. The shape input from now on.** For every FIT on a SAM 3D mesh (E0i, R7, R8) the library is given the single-wall surface of the SAME filled solid whose volume the candidates score (`cache.solid`): marching cubes of the smoothed solid at level 0.5, scaled uniformly to the solid's volume, which is how TRUE x FIT has built its shape all along; where that scaling would exceed 1.05 (a thin or hollow solid) the iso-level is chosen instead so that the surface encloses the solid's volume, without scaling (`eval.s3f_shapein.solid_mesh(match="auto")`, commit 78c3f927). Checked without truth on all 1101 meshes: library volume over solid volume 1.0004 in the median, 98.3 % within 1 %; distance to the raw outer wall 0.083 mm in the median of the per-mesh medians, signed +0.025 mm. On the synthetic scenes it brings the fits back to the single-wall result within 0.2 to 0.6 points. Not changed: E0 (the midterm extent placement, which is also the start of R7 and R8) is computed from the raw mesh exactly as before; TRUE x FIT; the fit library, its frozen constants and the do-no-harm rule; the 18 candidates and the scorer; the solids that are scored.

**4. Validity of a view (truth-free).** A view's corrected shape is VALID when the library's volume of it lies within 5 % of the solid's volume (ratio in [0.95, 1.05]). A view that is not valid is not fitted, is left out of every aggregate of the fitted candidates of its cell, and is counted in the record with its scene and category. Expected from the check on all meshes: 3 views (three thin bread slabs, where the library's sampling cap leaves holes). A cell that keeps fewer than 3 valid views has no fitted volume; run 2 stops if any cell is in that state or if more than 1 % of the views are not valid, and the planner decides. Known and not changed here: 22 meshes have a filled solid that is itself hollow (core fraction below 0.2: kiwi, pork chop and others, where the fill leaked); every SAM arm, old and new, scores those views low.

**5. Run 2.** SAM x FIT only (E0, E0i, R7, R8 on the 276 DEV cells), same frozen library, same specifications (`results/s3dfit/stage2/fit_specs.json` is not edited; the shape input is recorded in `results/s3dfit/stage2/shape_input.json` with the commit of `s3f_shapein.py` and is written into every cell file), on the cluster, in its OWN output and log folders. Run 1's TRUE x FIT rows stand as the TRUE x FIT rows of the stage (single-wall true shape; library over solid 1.0004 to 1.0005). Gates of run 2, all truth-free and declared here: (a) per-mesh ratio of the library's volume to the solid's: median within [0.99, 1.01], at least 98 % of the views within [0.97, 1.03], the rule of item 4 for the rest; (b) no share of views below 0.5 above 0.5 %; (c) identity I1 (E0 against the published S_ext) with a RELATIVE tolerance of 1e-6: run 1 failed the absolute tolerance of 1e-6 mL in 214 of 276 cells by at most 4.84e-07 relative, because SAM 3D stores its pose in single precision and the library's E0 volume goes through the determinant of the placement (`results/s3dfit/stage2/i1_diagnosis_run1.md`); run 1's record keeps its failed flag; (d) every cell file of run 2 is newer than the submission and carries the shape-input tag; (e) the environment gate of A3.1 (a) as before.

**6. Run 1.** Its SAM x FIT rows (`fit_rows_run1.csv`, committed c7986952 before any scoring) are scored ONCE, by the same scorer and in the same event as run 2, as a read-out labelled "first run, double-wall input". They name no candidate, enter no rule, and are shown next to run 2 so that the effect of the shape input on the scored volumes can be seen.

**7. Expectation, written before run 2 exists** (truth-free): the fitted volumes of R7 and R8 in run 2 are lower than in run 1 by 2 to 6 % in the median over cells (the synthetic shift was +3 to +5 points for the double wall); the do-no-harm flag, which fired on 97 % (R7) and 96 % (R8) of the SAM views in run 1, fires on fewer than half of them in run 2. No expectation about errors is added to those of A3.

### A4.1 Planner's note of 2026-12-06 22:11 CST: E0i in run 2, the gates added to A4, the commit cited in A4

Written while run 2 is running on the cluster, before any cell file of run 2 was fetched and before any fitted volume of either run was compared with truth. The planner has seen no error of a fitted volume.

1. **E0i.** A4 item 3 gives E0i the corrected surface. The stage-2d worker found, without truth, on the 20 views of two dry-run cells, that this also changes E0i's own extent step: the step takes the extent of 6000 samples of the surface it is given, and on the raw double wall about half of them lie on the inner wall. There E0i's extent scale differs from E0's by 1.06 % in the median (largest 2.9 %), and E0i's placed volume is -8 % to +9 % of run 1's. **A4 stands as written:** the E0i of the candidates (`E0i|V_close|MED` and its blend) is run 2's, on the corrected surface. Run 1's E0i (raw mesh) is scored in the read-out of A4 item 6 like every other row of run 1 and names no candidate. Neither is chosen over the other after their errors are seen. Added read-out, per cell: E0i's volume in run 2 over run 1, and E0i's extent scale over E0's (both truth-free), next to the two errors.

2. **Gates added by the stage-2d worker to those of A4 item 5** (each closes the run): the library ratio of every fit equals the ratio recorded for its view; completeness (every valid view has E0i, R7 and R8; no TRUE x FIT record; the counts of the cell file); no cell file of another run in the folder. Accepted: they are truth-free and only stricter.

3. **The commit cited in A4 item 3** for `eval/s3f_shapein.py` (78c3f927) and the last commit that changed the file (e7260895) hold the same blob (7f4074cc); `shape_input.json` records both.

4. **Known from the dry run of the two cells, and changing nothing:** on a thin bread slab R7 and R8 inflate the shape in both runs on the same views (a placed solid of 2 to 5 litres for a slab of about 100 mL), and the do-no-harm flag fires there. The frozen do-no-harm rule is what the candidates apply to such views; it is not changed. Two cells say nothing about the expectation of A4 item 7.

### A4.2 Planner's note of 2026-12-06 23:21 CST: the scoring event, its two runs, three read-outs added, and what I expect

Written after run 2 was fetched and gated without truth (commits 4baf8c9a, a381d471; every gate of A4 holds) and before any fitted volume of either run was compared with truth. What the planner knows of run 2 is truth-free: both expectations of A4 item 7 failed (the placed solid of R7 and R8 is 7.90 and 7.77 % lower than in run 1 in the median over cells, outside the expected 2 to 6 %; the do-no-harm flag fires on 96.06 and 94.36 % of the views, not on fewer than half); the median silhouette agreement of the fits is 0.816 (R7) and 0.863 (R8); R7 and R8 place a solid of more than 3 times E0's on 230 and 207 of 3296 views, 94.8 and 92.8 % of them in five categories (green bean, yeast bread, asparagus, melons, edamame). By the freeze the do-no-harm flag changes no volume (the fallback is "none"), so its firing rate does not alter the candidates.

1. **One event, two runs of the same scorer with the same settings.** (i) *The candidates' run:* the rows of run 2 (`fit_rows_run2.csv`: E0, E0i, R7, R8 on SAM 3D's shapes) with the TRUE x FIT rows of run 1 appended unchanged (the `TRUEfit-*` arms of `fit_rows_run1.csv`; A4 item 5: they are the TRUE x FIT rows of the stage) and `truefit_rows_run1.csv` for the height read-out. The 18 frozen candidates, the pick and the verdict of 0.8 are computed on this run and on no other. Before the run it is shown, on the scorer's own code path, that appending the `TRUEfit-*` rows cannot change a candidate's row, the pick or the verdict (the arms are no candidates); if that cannot be shown, the candidates' run uses run 2's rows alone and the TRUE x FIT read-out is taken from the second run. (ii) *The read-out run:* the rows of run 1 whole, every output labelled "first run, double-wall input". The scorer will print a pick and a verdict for it; they are a read-out, enter no rule, and are never quoted without the label.

2. **Read-outs added now (no decision; defined without truth).**
   a. *Where the fits inflate.* Every table of the candidates' run is also given for two groups of items: the five categories that hold most of the inflating views (green bean, yeast bread, asparagus, melons, edamame; the truth-free count of stage 2e) and all other categories.
   b. *A guard against inflation.* For R7 and R8, each composition and aggregate: the same arm with every view whose placed solid exceeds 3 times E0's placed solid on that view replaced by E0i's value on that view before the aggregate is taken. Labelled "guarded (read-out; defined after run 2's truth-free read-out)". It is no candidate.
   c. *E0i on the two shape inputs* (A4.1 item 1): run 2's and run 1's E0i rows side by side, with the paired difference.

3. **What I expect, written down so that it can fail.** The verdict is NULL or WORSE: no candidate's procedure score beats the owner's blend with an interval that excludes 0. The pure fitted arms that take the shape's own volume (R7 and R8 with V_mesh) are clearly worse than the blend (score above 15 %), because SAM 3D's shape at the fitted placement is too large on thin foods and its silhouette agreement is low; the compositions that keep the scan where it saw the food (V_close) land within 1.5 points of the blend, on either side; the blended candidates (weight 0.75 on plane closing) land within 1 point of plane closing. The guarded read-out improves R7 and R8 with V_mesh by more than 2 points and leaves the V_close arms within 0.5 points. In the five inflating categories every pure fitted arm is worse than plane closing.

4. **Nothing else changes:** the scorer, the candidates, the rule of 0.8, the calibration read-out of A3 item 6, the height read-out of A3 item 4, the independent re-derivation of 0.9 (5) afterwards.

## 0.12 Worker's reading: ceilings and diagnostics (stage 1a of MAIN/s3dfit; not part of the planner's text; committed BEFORE any number of this track was computed)

Written 2026-12-06 by the stage-1a worker after section 0 was committed alone (commit 3a0cc31d, 12:06:32 CST). When this was written no cell had been run, no alignment, no composition, no diagnostic: what I had looked at is file names, column names, file counts on the cluster and the run time of two stock captures of the earlier track (94 s and 14 s for two T0 cells). What I had read: docs/S3D_EASY.md 0.9.1, 0.9.2, 0.9.5 to 0.9.11, 0.10.1 to 0.10.5; the stage-2a / 2b blocks of the earlier track's STATUS.md; the code `eval.s3deasy_fit`, `s3deasy_oext`, `s3deasy_stock`, `s3deasy_leak`, `s3deasy_fit_run`, `s3deasy_score`, `splat_c_fit`, `splat_s3d.s3d_common`, `splat_s3d.s3d_icp`, `dishfit_gt`, `surfbias_truth`, `surfbias_budget`, `surfbias_run`, the columns of `results/s3deasy/item_rows.csv` and of `r1_items.csv`. Everything below is fixed by this commit; a later change is a dated note that says what was seen.

**(a) The cells and their inputs.**
* Items: the 46 DEV scenes of `results/s3deasy/inputs/cells_stock_T0.tsv` (one true item each), capture T0 (the stock capture, 24 frames), sensors `ip` (iphone_v2) and `v3b` (lidar_v3b nominal). 276 cells: GT masks at rung B (92), GT masks at rung NP (92), the chain's masks at rung B (92); cell tags `EASY_T0_{ip,v3b}_{B,NP}_gt_stock` and `EASY_T0_{ip,v3b}_B_sam_stock`. Rung P is not run (optional; its captures exist). The chain's masks exist at rung B only, so there is no NP cell of them.
* The run of a cell is the stock capture of the earlier track, `$S/s3deasy/stock/captures/<celltag>/<scene>/` (read-only): `run1` (the stock run) and `run2` (the forced carve, present when the stock gate chose plane closing). The CARVE RUN is `run2` if it exists, else `run1` (as `fit_cell`). Item id `iid` = the id in the names of the cell's views (`$S/s3deasy/views/<masks>__<scene>__i<iid>__f*.npz`: the true item with GT masks, the scored SAM instance with the chain's masks).
* The inputs of a cell exactly as S_hid takes them (`s3deasy_fit.load_hid_ctx`): the carve run's lift, plane (n, d) and poses; the item plane (n, d_item = d - dz, dz from `splat_c_fit.dz_of` of the item's `support_local` record); the alignment points P = `item_points` (lift points of the item more than 2 mm above the item plane and within 15 cm of their median); Pall = every lift point of the item in the carve run (the points of S_hid's 4 mm rule: `unseen_x` takes Pall, not P; "P" of 0.3 means Pall for the 4 mm rule and P for any alignment); the item's carve capture `cap` from `<carve run>/caps.npz` (`surfbias_run.load_caps`); `v_carve` = the item row's `volume_carved_ml` and `hidden_ml` of the carve run. They are compared with the `v_carve` and `hidden_ml` columns of `results/s3deasy/item_rows.csv` to 1e-6 mL in the rows step. A cell without a forced-carve volume or a capture has no V_close and V_tight (V_mesh is still defined); it is recorded with the reason and counted.
* The SAM 3D meshes of a group (scene, mask source): the K = 12 (or fewer) views `<masks>__<scene>__i<iid>__f<frame>.npz` with their meshes `$S/s3deasy/sam3d_out/<stem>__pm.npz`; a view whose mesh is missing or whose `baseline_row` fails is dropped; an item with fewer than 3 usable aligned meshes has no SAM arm value (as 0.9.5 of the earlier track) and is counted.
* The alignment of a mesh to the truth is a property of the mesh and the truth, not of the sensor, rung or capture noise. It is computed ONCE per (scene, mask source, view) in the true (ARKit) frame, and the compositions per cell carry the aligned mesh into the cell's frame.

**(b) The three volumes of a placed shape M, as voxel computations on the capture's grid.** M is a function occ_M(x) in [0, 1] of points x of the run's frame (1 inside, 0 outside, a fraction on the boundary). The survivors of the item's capture are the voxels of `splat_c_fit.survivor_cells` (2 mm, centres x_s); each has 27 sub-points (3 x 3 x 3 at +-(1/3) voxel along the capture's (u, v, n), `surfbias_truth.sub_offsets`, the budget's `sub = 3`) and m_s = the mean of occ_M over them; d_s = the distance from x_s to the nearest point of Pall (cKDTree); c = (2 mm)^3 in mL; surv = c x (number of survivors).
* X_M(raw) = c x sum over survivors with d_s > 4 mm of (1 - m_s); X_M = clip(X_M(raw), 0, 0.5 x surv).
* V_close(M) = `v_carve` + `hidden_ml` - X_M. Read-out: V_close(unclipped) with X_M(raw).
* V_tight(M) = c x sum over survivors of m_s (the volume of C intersected with M, literally: no shell term, no hidden model). Read-out, labelled: V_tight+shell = V_tight + (`v_carve` + `hidden_ml` - surv), the pipeline's own margin-shell correction added back.
* V_mesh(M) = the integral of occ_M(x) w(x) over the shape's own grid, w = clip(h(x) / p + 0.5, 0, 1), h = the height of the voxel centre above the item plane (n, d_item), p = the voxel size in the run's frame: the volume of M above the item plane, with a one-voxel soft clip at the plane.
* The two limiting shapes make exact identities: M = all of space (occ = 1): X = 0 and V_close = `v_carve` + `hidden_ml`, V_tight = surv; M empty (occ = 0), unclipped: V_close = `v_carve` + `hidden_ml` - c x #{s : d_s > 4 mm}, V_tight = 0. Both are asserted on every cell of the run (not only in the tests).

**(c) TRUE x ORACLE.** The true shape is the solid the budget builds: `surfbias_truth.build_solid` of the true item's samples of `gt/points.npz` (label = the one id below 252 of `gt.json`, as O_ext) with pitch 0.7 mm, closing radius 3, thresholded so that its volume equals the true volume of `gt.json`; it lives in the true (ARKit) frame. occ_TRUE(x_run) is the solid's value (nearest voxel, binary) at x_gt = x_run R^T + t, evaluated at the 27 sub-points of each capture voxel, so that m_s is the budget's `frac`. (R, t): rung B = `dishfit_gt.register(cloud.npz xyz of the cell's run, the run's plane, scan dir)`, the registration the budget and O_ext use; rungs NP and P = the identity (ground-truth poses). Oracle code reads of the truth set only `gt/points.npz` and `gt.json` (0.12 (f)).

**(d) SAM x ORACLE.**
* The solid of a mesh: `s3d_common.fill_voxels` (unchanged) of the cleaned mesh in its local frame; soft occupancy F = 0.5 x (the filled matrix + its 18-connected erosion) on that voxel grid (the mean of the two counts `voxel_volume` takes as the unbiased volume, so that sum(F) x pitch^3 = `voxel_volume`), read by trilinear interpolation (0 outside the grid). The volume of a placed mesh = (determinant of its linear map) x `voxel_volume` of the local solid.
* A placement is x_gt = A x_local + b (similarity: A = s R, 7 parameters: rotation vector 3, translation 3, log s 1). Read-out with a separate vertical scale (8 parameters): A = s (I + (k - 1) e e^T) R with e the true vertical (ARKit +y), k free.
* Objective: the volumetric IoU of the placed mesh and the true solid, I / (V_true + V_mesh - I) with I = V_true x the mean of F(A^-1 (a_i - b)) over fixed points a_i of the true solid (strided voxel centres of the 0.7 mm solid; at most 40 000 points during the search, at most 400 000 for the reported value).
* Starts (9): the midterm placement E0 (SAM 3D's own pose with the quaternion convention `baseline_row` picks, scaled about the sample mean by the extent step `ext_scale_rel`, taken in the (ip, B) run of the group and carried into the true frame by that run's registration) turned about the vertical (the plane normal) through its centroid by yaw 0, 90, 180 and 270 degrees, each upright and turned upside down (180 degrees about a horizontal axis) = 8 starts; and E0i (E0 followed by `s3d_icp.icp` onto P, S_hid's placement) = 1 start. "Both signs of a flip if the placement convention allows it" is read as the upright and upside-down signs of the vertical axis (the quaternion convention R / Rt is a proper rotation either way and stays the one `baseline_row` picks).
* Each start: a scale-aware trimmed ICP between the two FULL surfaces (6 000 mesh samples against 12 000 samples of the true surface, nearest neighbours in both directions, trim 0.85, Umeyama similarity with scale, 40 iterations, cumulative scale clipped to [0.5, 2] of the start), then its IoU; the three best starts by IoU are polished by maximising the IoU (Powell on the seven parameters in scaled units, the 40 000-point search set); the best IoU after the polish wins ("the best IoU over the starts wins"); the IoU of every start is recorded so that a local minimum is visible. The 8-parameter read-out continues the winner with k free.
* Per mesh: IoU; symmetric Chamfer = 0.5 x (mean distance mesh surface to true surface + mean distance true to mesh), 20 000 points each, mm; V_aligned / V_true; the placement; the compositions of 0.12 (b) of the aligned mesh in every cell of the group (clipped and unclipped). Item value = the median over the views (at least 3); read-outs: the best view by IoU, and the spread over views = (max - min) / median.

**(e) The extent diagnostics (Q5).** Per cell (the 276 cells at T0; at T6 the GT-mask cells at B and NP, both sensors, 184 cells) in the frame of `run1` (the frame of S_ext, as `extent_scale_rel` takes it): P = the item points of `run1`, the true shape = the true surface samples in the run's frame (registration as 0.12 (c)). Quantities, with the rules of `extent_scale_rel`: height above the item plane (observed: the 99th percentile of P; true: the range of the true samples along n), long horizontal extent (observed: the 2nd to 98th percentile range along the long axis of P divided by 0.96; true: the range along the same axis), short horizontal extent (the same two rules along the horizontal axis perpendicular to the long axis; the midterm's step does not use it); their three ratios observed / true; s_ext = sqrt(height ratio x long ratio) and s_ext^3 (the factor the step puts on the volume); the fraction of the true samples with a point of Pall within 2 mm; the largest azimuth gap (degrees) of the camera centres of the run's frames with normal tracking about the centre of the plan-projected item points (`poses.npz`); at T0 also the K = 12 picked frames' gap and the pool's from the committed `results/s3deasy/views/picks_summary.csv`. At T6 the captures come from stock runs of the T6 scans of the 46 DEV scenes with `eval.s3deasy_stock` (unchanged, `--split DEV`, cells file = the round-1 T6 cells with GT masks, rungs B and NP, stock knobs; outputs `$S/s3dfit/stock`).

**(f) Tables, statistics, identities and the leak guard.**
* Rows: one row per (scene, sensor, masks, rung, arm) in the format of `results/s3deasy/item_rows.csv` (meta columns copied from it) with the arms `TRUE|V_close`, `TRUE|V_tight`, `TRUE|V_mesh` (+ read-outs), `SAM|aligned`, `SAM|V_close`, `SAM|V_tight`, `SAM|V_mesh` (median over the views), the same for the best view by IoU (`SAMbest|...`) and for the 8-parameter placement (`SAM8|...`), per-item IoU / Chamfer / volume-ratio columns; references on the same rows from `results/s3deasy/item_rows.csv`: `plane|stock` (C2), `blend|w0.75` (C1), `stock|stock`, `S_hid`, `S_ext`, `O_ext`, `O_hid1`, `O_hid2`. Rows are committed before any table is made from them.
* Metrics: median absolute percentage error per sensor, score = the worse sensor's, signed medians, p90, populations all and 20 mL and above, category-clustered percentile intervals through `eval.voldial_stats` (`voldial_r2a.Matrix2 / Stats / score_summary / delta`, B = 10 000, seed 20261206, the same draws for every configuration), paired differences to C1 and to C2; comparisons are paired on the items every compared arm has; tables also without the six flagged scenes.
* Identities and checks (0.9 (3) of the declaration, as code): (I1) V_close with M = all space = `v_carve` + `hidden_ml`; (I2) with M empty, unclipped, = that minus c x #{d_s > 4 mm}; both on every cell of the run; (I3) the capture's surv equals `b2_survivors_ml` of `r1_items.csv` and `v_carve`, `hidden_ml` equal those of `item_rows.csv`, to 1e-6 mL; (I4) V_tight(TRUE) = `b2_survivors_ml` - the sum of the eight `b2_fp_*` components of the budget (the budget's own `frac`; expected to agree to float32 rounding of the saved cloud in the registration, the relative difference is reported); (I5) X_TRUE (clipped and raw) against the unseen components of the budget, `b2_fp_hidden` + `b2_fp_far` (the survivors the truth lacks) and `b2_hidden` + `b2_far` (the signed unseen volume U that O_hid1 uses), the difference explained (survivors outside the truth that the budget gives to the seen-face classes, or that lie within 4 mm of an observed point); (I6) s_ext^3 x V_true of my extent diagnostics equals the `O_ext` of `item_rows.csv` on every T0 cell (1e-6 relative); (I7) the volume of the true solid on its grid against the true volume of `gt.json`; (I8) the median over scenes of the pool azimuth gap of `picks_summary.csv` against the planner's 82 degrees.
* Leak guard (`eval.s3dfit_leak`, extends `eval.s3deasy_leak`): every cell runs inside it; an oracle cell may open `gt/points.npz` and `gt.json` and nothing else of the truth set (not `gt/underside.npz`, not `gt/masks`, not `stock/cells`, nothing under `results/voldial`, no `r1_items`, no item rows with true volumes); the receipt of every cell is stored and audited again offline; the T6 stock runs go through the harness as in the earlier track (the harness cell JSONs they write hold truth columns and are neither fetched nor read). The tables step reads `results/s3deasy/item_rows.csv` and `r1_items.csv` (DEV rows), outside any cell.
* What this stage does not do: no fit (E0, E0i, R1, R2 are not scored; E0 and E0i enter only as starts of the oracle search), no composition of any non-oracle placement, no TEST scene, nothing under `results/voldial/test`, `results/s3deasy/test_inputs`, `results/s3deasy/test_score`, `$S/s3deasy/test`, no scene s996000 to s997999.

**0.12.1 Dated addition (2026-12-06, planner's request received while the two-scene dry run of the code e45625f1 was running; no placement number of this track had been seen, nothing but gates and run times of the dry run had been looked at): the placements are saved and the distance between the midterm placement and the oracle placement is tabulated.** The request changes no definition above; it adds outputs.
* Saved per SAM 3D mesh (the alignment JSON, `views[frame]`): the midterm placement E0 (SAM 3D's own pose, extent-scaled about the sample mean) and E0i (E0 followed by `s3d_icp.icp` onto P, S_hid's placement), as affine maps local -> true frame, for each sensor of the group (each sensor's own (B) run gives its own extent scale and registration; the start of the search stays the (ip, B) one), with the item-plane normal `up` of each run carried into the true frame (n_true = R n_run), the local centroid of the mesh solid, and the registration (R, t) used; the oracle placements (7 and 8 parameters) are saved as before. The first batch of the code before this addition (the two-scene dry run) did not save E0 / E0i; its outputs are not results and are discarded, the full batch runs the code that saves them.
* Differences, per mesh, midterm placement (A_m = s_m R_m, b_m) to oracle placement (A_o = s_o R_o, b_o; the 7-parameter one), n = `up`: scale ratio = s_o / s_m (and, as a read-out, s_o / s_pose = s_o / s_m x `ext_scale_rel`, against SAM 3D's own pose scale); vertical / horizontal ratio of the 8-parameter read-out = k (A = s (I + (k - 1) e e^T) R, e = the true vertical +y); R_rel = R_o R_m^T; tilt = the angle between n and R_rel n (the angle between the two placements' up axes, "up" of the mesh = the local axis that E0 stands along n), in degrees; yaw = the angle of rotation about n that remains once the minimal rotation taking n to R_rel n is removed (R_rel = R_t R_y, R_y about n), |yaw| in [0, 180] degrees (undefined for a body of revolution: reported as it comes); shift = the placed mesh centroid of the oracle minus that of the midterm placement (A c_l + b, c_l = the F-weighted local centroid), split into its vertical component (along n, mm, positive when the oracle is higher) and its in-plane magnitude (mm).
* Statistics: medians and 90th percentiles over meshes by (mask source, sensor), the same over items (the median over an item's views first), and per category over items; category-clustered intervals of the medians through `eval.voldial_stats` (B = 10 000, seed 20261206). The same table for E0i is a labelled read-out. Written to `results/s3dfit/ceil/placement_rows.csv` (one row per mesh and sensor) and `placement_summary.csv`; code `eval.s3dfit_ceil_place`.

## 0.13 Worker's reading: the fits on DEV (stage 2a of MAIN/s3dfit; not part of the planner's text; committed BEFORE any number of this stage was computed)

Written 2026-12-06 by the stage-2a worker after the planner's amendment A2 (commit 1b02dfab) and the survey note (6dd90b38) were committed alone, and before any Q6, V_sil, composition or fit number of this stage existed. What I had looked at: file names, counts and sizes on the cluster scratch, the leak receipts stored with the outputs of stages 1a and of the earlier track (they list every data file the same code opened), the interfaces of `eval.s3dfit_data / s3dfit_ceil / s3dfit_ceil_run / s3dfit_ceil_rows / s3dfit_ceil_score / s3dfit_leak`, `eval.s3deasy_fusion / s3deasy_fit / s3deasy_leak / s3deasy_score`, `eval.voldial_r2a / voldial_score / voldial_stats`, the classes and signatures of the fit library `eval.s3dfit_fit` (not its results), `docs/S3D_FIT_METHODS.md` sections 0 to 3 and the stage-1b hand-off note. Where code runs (owner's rule of 14:15 CST, MAIN's plan change of 14:30 CST): everything of this stage and of the DEV fits runs on this machine, reading the cluster inputs from one read-only mirror below a root (option `--root` or environment variable `S3F_ROOT`, default `/home/nate/data/foodseg_main/mirror`; `$S/<p>` is `<root>/<p>`, the list of what is read is `/home/nate/data/foodseg_main/s3dfit/DEV_INPUTS.txt`); the cells file keeps its cluster paths and the code replaces the prefix `$S`. The fit library is not frozen and NO FIT IS RUN ON A FOOD in this stage. Everything below is fixed by this commit; a later change is a dated note that says what was seen. Files of this stage: `pipeline/eval/s3f_core.py` (geometry, wiring, guards), `s3f_q6.py`, `s3f_vsil.py` (V_sil oracle cells, the pruning rule), `s3f_fitrun.py` (the local fit runner and its rows), `s3f_score.py` (candidates, rule, verdict, tables), their tests `pipeline/tests/test_s3f_*.py`, the defect tool `pipeline/tools/s3f_mutants.py`, outputs under `results/s3dfit/stage2/`.

**(a) The cells and what a fit gets from a cell.**
* Cells: the 46 DEV scenes of `results/s3deasy/inputs/cells_stock_T0.tsv`, capture T0 (24 frames), both sensors: GT masks at rung B (92 cells, tags `EASY_T0_{ip,v3b}_B_gt_stock`) and at rung NP (92), the chain's masks at rung B (92, `EASY_T0_{ip,v3b}_B_sam_stock`): the 276 cells of stage 1a (`s3dfit_ceil_run.t0_cells`), in 92 groups (scene, mask source); rung P (92 cells) enters Q6 only. The primary context of every table is GT masks, rung B, all 46 items, population all (as 0.8). Only DEV cells are accepted; sealed scenes s996000-s997999 and any non-DEV cell stop a run.
* A cell's run: `s3dfit_data.load_cell`: run1 = the stock run, CARVE RUN = run2 if it exists else run1, item id = the one id of `view_item_ids` of the group. The earlier track recorded, for the 6 of its 368 T0 cells that have a run2, `carve_run_pose_maxdiff` 0.0 and equal lift: run1 and the carve run share one frame. This is asserted per cell (`same_frame`: the poses of every common frame, the lift and label arrays and the item plane (n, d_item) of run1 and the carve run are equal); a cell where it fails stops the batch at the gate (no cell is run on two frames).
* What every fit gets from a cell (units m, frame = the run's; nothing else; no file of the truth set is opened on this path):
  - P = `cell.item.P` (`splat_c_fit.item_points` of the run's lift: more than 2 mm above the item plane, within 15 cm of the median);
  - the item plane (n, d) = `cell.item.n`, `cell.item.d` (the run's plane raised by the item's own support offset, `d - dz`), height = x . n + d, positive for food (n points up): the library's convention;
  - sigma = `support.carve.sigma_mm` / 1000 of the carve run's `run.json` (the carve's own noise estimate; only that field of the file is kept, `gt_match` is not), None when absent (the library then takes its 1 mm floor);
  - C and its grid: the survivors of the carve run's capture (`cell.carve["cap"]`) resampled onto a regular boolean grid in the capture's plane frame (axes cap u, v, n; isotropic voxels of pitch vox / 2 = 1 mm, in-plane lattice nested in the capture's: its voxel (ii, jj) covers the sub-voxels 2 ii, 2 ii + 1 of uv0 + (. + 1/2) pitch). The 8 sub-voxels of every candidate voxel (`cap["cand"]`) take its survivor flag, placed at the height of the capture voxel (`splat_c_fit.survivor_cells`, the column's floor plus (k + 1/2) vox) +- vox / 4 on the nearest regular layer; every voxel that is not a candidate is True (unknown: never penalised), so "seen empty" = candidate and carved out; the grid spans the candidate columns and layers plus one voxel on each side. `C_affine` maps (i, j, k) to the world position of the voxel centre (library convention). The volume of the resampled survivors equals the capture's to 1e-9 relative at the capture's own lattice (test);
  - the frames: `s3deasy_fit.hull_views(run1, masks, cams)` (normal tracking, the run's pose, intrinsics, item mask of at least 0.2 x the median area), masks 960 x 720 from `item_masks` ('gt': `<scan>/gt/masks`; 'sam': `<run>/masks_sam`), K = `scan_cameras(scan_dir)` shifted to the library's convention (pixel centres at integer coordinates: cx - 0.5, cy - 0.5, as `s3deasy_fusion.project`), poses = the run's `T_cw` (camera to world, OpenCV); `make_silhouette(masks, Ks, Ts, iou_frames=24)`: the library's own defaults for rays, and every valid frame of the cell (at most 24 = all at T0) enters S_sil, not only the mesh's own view (A1 item 3);
  - per usable mesh (a view of the group whose midterm placement exists: `baseline_row` finite, `s3dfit_data.midterm_placement` not None): `Shape(mesh.vertices, mesh.faces)` of the cleaned mesh `f.sam('pm').mesh` (once per mesh and group), and the start `Placement` = the affine of `Frame.sam_to_world` (SAM 3D's own pose in the run frame, `make_frames(view_files, sam3d, run1)`); E0 = `fit_e0`, E0i = `fit_e0i`; R7 and R8 start from E0's placement and the extra starts and guards that the methods freeze names. The fit specifications (which library call is R7, which is R8, with which terms) are read from `results/s3dfit/stage2/fit_specs.json`, written by stage 2b from the frozen methods document before any submission; the default of the code (R7 = R1, R8 = R2 started from R7's solution, no silhouette term) is what the wiring tests run;
  - no truth: the SAM x FIT path runs inside `eval.s3deasy_leak.LeakGuard(masks)` ('gt': only the GT masks of `gt/` may be opened; 'sam': nothing of `gt/`) AND inside `s3f_core.NoTruth` (`s3dfit_data.true_shape`, `registration`, `s3deasy_oext.true_item` and `surfbias_truth.build_solid` raise `LeakError`); both receipts are stored in the cell JSON and audited again offline. Oracle parts (the true shape in TRUE x FIT, Q6, V_sil of oracle cells) run in a separate scope under `eval.s3dfit_leak.LeakGuard`, after the scan inputs have been built in the first scope.

**(b) Q6: the per-frame silhouette misalignment of the true shape against the item mask (A1 item 5; uses the truth; a diagnostic only).**
* Cells: the 368 T0 cells of the cells file (GT masks at rungs B, P, NP; the chain's masks at rung B; both sensors). As an optional read-out of the same code, the 184 T6 cells of `results/s3dfit/inputs/cells_stock_T6.tsv` (GT masks, rungs B and NP), if their inputs are in the mirror. Rungs: B = the scan's poses with the in-run refinement, P and NP = ground-truth poses (P and NP have the same poses and masks, so their Q6 values are equal: asserted to 1e-9 as a check, NP is then not tabulated separately).
* Frames: the valid frames of the cell (`hull_views` rule of (a)). A frame is EXCLUDED from the summaries (kept in the per-frame rows with `border` = 1) if the item mask or the rendered silhouette has a pixel within 2 px of the image border. A cell needs at least 6 summarised frames, else it is recorded with the reason.
* The true silhouette: the true solid of the budget (`s3dfit_data.true_shape`, 0.7 mm voxels, the volume of `gt.json`) in the run frame, x_run = (x_true - t) R with (R, t) = `s3dfit_data.registration` of the cell's run (rung B: the registration of O_ext and the budget, a residual of 1 to 2 mm; P, NP: the identity); rendered by projecting the centres of ALL occupied voxels with `s3deasy_fusion.project` (pixel centres at integers), marking the nearest pixel, one binary closing with a 3 x 3 element and filling the holes. A sphere of known size gives the analytic outline: the mean boundary error of the renderer is below 0.5 px (test; stated, not tuned).
* The shift: over integer shifts (dx, dy) in [-40, 40]^2 px (960-px units) the one that maximises the overlap (= the IoU, a shift keeps the areas) of the shifted true silhouette with the item mask, by FFT cross-correlation; the sub-pixel value by a parabola through the three IoU values around the best on each axis; `at_limit` = 1 if the best integer shift lies within 1 px of the window. Recorded per frame: dx, dy, |shift| = hypot (px), IoU before (shift 0) and after (the best integer shift), the mean boundary distance before and after (px; the mean over the mask's boundary pixels of the distance to the silhouette's boundary and the mean over the silhouette's boundary pixels of the distance to the mask's boundary, averaged; boundary pixel = in the set with a 4-neighbour outside it; Euclidean distance transform).
* Q6b (how much of the shift is one common offset): for the frames of a cell, the least-squares common 3-D translation tau (3 numbers, linear) of the true shape in the run frame that explains the per-frame shifts through the first-order pinhole model (the image motion of the shape's centroid, depth z_i of the centroid in frame i, camera rotation of frame i); recorded: |tau| (mm) and the per-frame residual |shift - model| (px). It says whether the rung-B misalignment is a global offset of the registration (which a fit in the run frame does not see) or per-frame inconsistency (which it does). Read-out only.
* Aggregation: per cell the median over its summarised frames of |shift|, IoU before and after, boundary distance after, |tau| and the residual; per (capture, sensor, rung, mask source) the median over the 46 items with a category-clustered percentile interval (`eval.voldial_stats.Boot`, B = 10 000, seed 20261206), and the paired differences per item: pose = rung B minus rung P (GT masks, same sensor), the chain's masks minus the GT masks (rung B, same sensor), with category-clustered intervals. "How much is pose, how much is mask" is read from these differences; the median |shift| at rung P (ground-truth poses) is the floor of mask and rendering conventions. The planner's expectation of A1 item 7 (2 to 4 px at rung B, mostly pose) is quoted, not graded.

**(c) The occupancy F and V_sil.**
* F per cell is recomputed with `eval.s3deasy_fusion` unchanged (constants unchanged: pitch 1.5 mm, margin 3 cm, top pad 2 cm, dilation 2 px, FRAC 0.10, at least 2 views, largest component, height-map fill radius 1 cm): `grid = Grid(item)` of run1's item, `views = hull_views(run1, masks, cams)`, `viol, seen = carve_counts(grid, views)`, `hull = largest_cc(hull_occ(grid, viol, seen))`, `ext = extrude_occ(grid, item)`, F = hull AND ext, exactly the body of `hull_x_heightmap`, returning the voxels. A cell with fewer than 2 valid frames has no F (counted; no V_sil). The grid's affine: world position of the centre of voxel (i, j, k) = p [u2 | v2 | n] (i, j, k) + (u2 (o0 + p/2) + v2 (o1 + p/2) + n (o2 + p/2 - d)) (equal to `grid.world` to 1e-9 m, test).
* V_sil(M) = (p^3 in mL) x the sum over the voxels of F of occ_M at their centres (the soft occupancy of a SAM solid by trilinear interpolation, the binary solid of the true shape by nearest voxel), the volume of M intersected with F.
* Checks (rows step, before any table): (c1) the recomputed volume of F, sum(F) p^3, equals the `f` row of `results/s3deasy/item_rows.csv` of the cell to 1e-6 mL on EVERY cell that has one; (c2) V_sil with F replaced by the whole grid equals V_mesh of the same shape to 1 % when the shape lies inside the grid and above the plane (tested on synthetic shapes; on DEV cells the ratio is stored as `grid_share`, never asserted); (c3) V_sil with F empty is 0 (test).

**(d) The oracle cells of V_sil and the pruning rule (A2 item 4).**
* TRUE x ORACLE: V_sil of the true solid in the run frame (registration of the carve run as stage 1a: `registered(scan_dir, rung, carve_dir, n, d)`); SAM x ORACLE: V_sil of every saved oracle placement of stage 1a (`ceil/align/<masks>/<scene>.json`, 7 parameters, and the 8-parameter read-out; local -> true frame, carried into the run frame by (R, t) as in `s3dfit_ceil_run.cell_record`), the solid from the solid cache (`MeshSolid`). Arms, in the format of the stage-1a rows (`kind` oracle, the references copied from the earlier rows): `TRUE|V_sil`, `SAM|V_sil` (median over the usable aligned views, at least 3), `SAMbest|V_sil` (the view that stage 1a's `SAMbest` uses: the highest IoU, ties to the higher frame id as in `s3dfit_ceil_rows.cell_arms`), `SAM8|V_sil`; rows file `results/s3dfit/stage2/vsil_rows.csv`; also `TRUE|F`, the volume of F itself (a read-out: what the hull x height map alone says).
* Tables (stage-1a format, `s3dfit_ceil_score` unchanged in its arithmetic): the primary context and the other contexts of Q1 / Q2 with the new arms next to `TRUE|V_close`, `TRUE|V_mesh`, `TRUE|V_tight` (from the stage-1a rows), `plane|stock`, `blend|w0.75` and the references; the planner's expectation (A1 item 7: V_sil of an exactly placed true shape close to V_tight) is quoted, not graded.
* THE PRUNING RULE as code (`s3f_vsil.pruning_rule`): a composition whose TRUE x ORACLE score (the worse sensor's median absolute percentage error, point estimate, GT masks, rung B, all 46 items, population all) is STRICTLY above the score of `plane|stock` on the same paired rows is not a candidate; it stays a read-out. Applied to the committed stage-1a rows the code must give V_tight out (16.6 against 7.7), V_close in (7.0) and V_mesh in (0.1) (a test and an identity of the run); V_sil is decided from its own cell. The decision is written to `results/s3dfit/stage2/pruning.json` together with the final candidate list of (g) and committed before any fit is scored; the doc says in one sentence "V_sil is / is not a candidate; the candidate list is final: ...".

**(e) TRUE x FIT (A2 item 6; an oracle row: the shape input is the truth).**
* The true shape as a mesh: marching cubes (level 0.5) of the Gaussian-smoothed (sigma 0.7 voxel) occupancy of the true solid of the budget, vertices in the true frame, rescaled uniformly about its volume centroid so that its volume equals the true volume of `gt.json` (the factor is recorded; it is below 1 %); `Shape` of it (a watertight mesh).
* Starts: the true placement of the cell (true frame -> run frame, x_run = R^T (x_true - t), (R, t) the registration of the carve run) changed about the true shape's volume centroid by a scale factor drawn log-uniformly in [0.8, 1.25], a rotation about a uniformly random axis by an angle uniform in [0, 30] degrees, and a shift of random direction (uniform on the sphere) and length uniform in [0, 2] cm; three seeds per cell, `numpy.random.default_rng([20261206, scene number, seed])` with seed 0, 1, 2 (the draws belong to the scene and seed, shared by the cell's sensors and rungs; every start is in the cell's own run frame). The scan inputs of the cell are those of (a) (no truth in them).
* Fits: E0i, R7, R8 as for SAM meshes (E0 is computed as part of them and stored); the four volumes of each placed shape as in (f); the item value of a volume = the median over the three seeds; arms `TRUEfit-<FIT>|<composition>` (oracle). A fit whose TRUE x FIT score at rung B is above plane closing's is reported as such; its SAM arms stay candidates (A2 item 6).

**(f) SAM x FIT: the arms of a cell.**
* Per usable mesh and fit (E0i, R7, R8; E0 for the identity only): the placement (A, t in the run frame), the objective parts, `res_med_mm`, `res_p90_mm`, `frac_out`, `s_sil`, the winning start, `kappa`, `failed`, `nfev`, time; the four volumes (V_close, V_tight, V_mesh, V_sil) with the arithmetic of the stage-1a oracle cells (`s3dfit_ceil.compositions` on the native carve capture with the 27 sub-points, the placed solid of the mesh from the solid cache, V_sil of (c)), so that fitted and oracle cells are the same function of a placement; the library's own `volumes()` on the resampled grid is called as a cross-check and its four numbers are stored (`lib_*`), never scored; the library's `s_sil` is S_sil (a read-out of the library's silhouette frames). A mesh whose fit raises is recorded with the error and counts as unusable for that fit.
* Aggregates of a (fit, composition) over the usable views of the item (at least 3, else the item has no value for that arm and is counted): MED = the median of the views' values; SIL = the median over the better half of the views by S_sil: n views, k = ceil(n / 2) (12 -> 6, 11 -> 6, 9 -> 5), sorted by S_sil descending with ties to the lower frame id, the median (numpy) of the k values; read-outs: the single view with the highest S_sil (BESTSIL) and the view with the lowest `res_med_mm` (BESTRES), ties to the lower frame id. S_sil used for SIL is that of the mesh under THAT fit's placement.
* Do-no-harm and fallback: the flag of a view is `eval.s3dfit_fit.do_no_harm(res_med_mm, frac_out)` called with the library's frozen thresholds (nothing is copied; the module's `DNH_*` values are recorded in the rows' metadata); `failed` also flags. The fallback is what section 5 / 6 of `docs/S3D_FIT_METHODS.md` states; the closed list of modes the code implements, the one named by the freeze being written to `fit_specs.json` before any scoring: `none` (the flags are read-outs; default if the freeze names no fallback), `e0i` (a flagged view takes the volumes of E0i's placement of the same mesh), `plane` (a flagged view takes plane closing's volume of the cell), `drop` (flagged views leave the aggregate; fewer than 3 left: the item takes plane closing's volume). The unmodified arms are always stored next to the modified ones. An item with fewer than 3 usable meshes has no SAM arm value (as 0.9.5 of the earlier track) and is counted.

**(g) Candidates, the rule and the verdict.**
* The list of A2 item 5, final after (d): in plan order (the order of that item, pure arms first, then the blends in the same order; one blend weight 0.75 on plane closing with `voldial_r2a.log_blend(plane, arm, 0.75)`, 1 mL floor): `E0i|V_close|MED`, `R7|V_mesh|MED`, `R7|V_mesh|SIL`, `R7|V_close|MED`, [`R7|V_sil|MED`], `R8|V_mesh|MED`, `R8|V_mesh|SIL`, `R8|V_close|MED`, [`R8|V_sil|MED`] (the bracketed ones only if V_sil survives the pruning), and the same arms with `|w0.75` appended: 18 candidates with V_sil, 14 without. Read-outs, never candidates: V_tight; SIL for the other compositions; BESTSIL and BESTRES; every oracle and TRUE x FIT row; E0 (the midterm's own step, = S_ext).
* Changed constants for the pick rule (the convention of `voldial_r2a.count_changes` and of the earlier track's scorer): a pure arm 1 (the estimator is changed from the shipped gate), a blend 2 (the estimator and the weight); distance 0; the plan order breaks every remaining tie, so R7 stands before R8, MED before SIL, V_mesh before V_close before V_sil within a fit, and pure before blended. R7 against R8, MED against SIL and the composition are therefore decided by the rule inside the folds, as A2 item 3 asks, with the plan order as the only preference.
* The rule: `voldial_r2a.loco(M, candidates, use_guards=False)` = for every held-out category `voldial_score.pick` (tolerance 0.3 points, fewest changed constants, guards off) chooses on the other categories and the winner is applied to the held-out items; pooled held-out predictions; the score is the worse sensor's median APE. The matrix of a context holds the items that have a value for every candidate under both sensors (the numbers dropped are counted). The bias condition: the signed median of the pooled predictions within +-3 % under both sensors (0.8; NOT the +-2 % of the earlier track's guards).
* The verdict (0.8, exactly): on GT masks, rung B, T0, all 46 items, d = the score of the pooled predictions minus the score of C1 = `blend|w0.75` on the same rows (paired, the same draws, category-clustered B = 10 000, seed 20261206). CANDIDATE if the interval excludes 0 on the improving side (upper end below 0), the bias condition holds, and with the chain's masks the chosen arm is not worse than C1 by more than 1.0 point (the arm the rule picks on all GT rows, guards off, fixed, scored on the chain-mask context against C1, point estimate); WORSE if the interval excludes 0 on the other side (lower end above 0); otherwise NULL. A result that improves on C1 but fails a side condition is labelled NULL by the letter of 0.8 and annotated `improves_but_side_condition_failed` with the failed condition; the label is never CANDIDATE then. The same quantities against plane closing C2, for the other contexts (GT masks rung NP, the chain's masks), the populations 20 mL and above, and without the six flagged scenes, are read-outs that decide nothing.

**(h) Per-sensor read-outs (the planner's request).**
* TRUE x FIT: per sensor, rung and fit, the fitted height of the true shape (the range of the placed mesh's vertices along the item-plane normal, as `hM` of the extent diagnostics) divided by its true height (the range of the true samples along the normal at the true placement): median, 10th and 90th percentile over items. SAM x FIT: per mesh the fitted horizontal scale s_h and vertical stretch kappa of each fit against the oracle placement's (7-parameter: s = |det|^(1/3); 8-parameter: s and k), with the closed forms s_h^2 = (tr(A A^T) - n^T A A^T n) / 2 and kappa^2 = n^T A A^T n / s_h^2 for a placement A (n the plane normal in the frame of A's target; for the oracle placement in the true frame n = the saved `up` of the cell's sensor); ratios fit / oracle by sensor: median and percentiles over meshes and over items.

**(i) Rows, tables, identities.**
* Rows: `results/s3dfit/stage2/fit_rows.csv` (the item-row format of `results/s3deasy/item_rows.csv`: the meta columns and the references copied from it for the same cell, plus `fit_specs` hash, `n_views`, `n_flagged`, `n_fallback`), one row per (scene, sensor, masks, rung, arm), arms `<FIT>|<composition>|<aggregate>` (FIT in E0i, R7, R8; composition in V_close, V_tight, V_mesh, V_sil, V_close_unclipped; aggregate in MED, SIL, BESTSIL, BESTRES), `E0|v_ext|MED` (the midterm's step, for the identity), the oracle arms of stage 1a and of (d); `mesh_rows.csv` (one per cell, mesh and fit with everything of the first bullet of (f) and the read-outs of (h)); `truefit_rows.csv` (per cell, fit and seed) and the `TRUEfit-<FIT>|<composition>` item rows; the Q6 files `q6_frames.csv`, `q6_cells.csv`, `q6_summary.csv`, `q6_paired.csv`; `vsil_rows.csv`, `vsil_checks.json`, `pruning.json`, `candidates.json`. Rows are committed before any table is made from them. The scorer is `s3f_score` (it imports `s3dfit_ceil_score.matrix / table` and `voldial_r2a`; no statistic is re-implemented).
* Tables of stage 2b: per context (GT B, GT NP, chain B) x population (all, 20 mL and above) x set (all46, without6): the references (plane|stock, blend|w0.75, S_hid, S_ext, O_ext, ...), E0i, the candidates (pure and blended) and the read-outs in the layout of Table 1.2a with the paired differences to C2 and to C1; the rule's line and the verdict; TRUE x FIT; the do-no-harm counts by fit; S_sil by arm; the per-sensor read-outs of (h); the planner's expectation of A2 item 8 is quoted, not graded.
* Identities and gates, as code, before any table: (I1) E0's unclipped mesh volume (the median over views of `v_ext_ml`) equals `S_ext` of `results/s3deasy/item_rows.csv` to 1e-6 mL on every cell that has one (the earlier track's value is a median over at least 3 meshes, so is E0's); (I2) V_close with M = all of space equals `v_carve` + `hidden_ml` and with M empty and no clip equals that minus the survivors farther than 4 mm from P, on every cell, to 1e-9 mL (stage 1a's I1 / I2, rerun on the cell the fit used); (I3) `v_carve` and `hidden_ml` equal the earlier track's to 1e-6 mL; (I4) the recomputed F equals the committed `f` row to 1e-6 mL (c1); (I5) the scorer run on the stage-1a rows reproduces every committed `q1_tables.csv` / `q2_tables.csv` row for the configurations both hold (same cells, same draws), to the last digit; (I6) every cell present, no error file, every leak receipt (both scopes) re-audited clean, counts of usable meshes per group (12, or 9 for one group), counts of flagged and fallback views, `same_frame` true on every cell.

## 0.13.1 Dated addition to the worker's reading (2026-12-06, stage-2a worker, after the planner's amendment A3 (commit cc1b1df3) and before any fit or any DEV number of this stage): how items 4, 6 and 7 of A3 are implemented

The addition changes no definition of 0.13; it fixes what A3 leaves to the worker.
* **The calibration read-out (A3 item 6)** (`s3f_score.calibrated_matrix`, `calibrated_table`). "All arms alike" = every configuration of a context's matrix: R0 = `stock|stock` (the shipped gate), C2 = `plane|stock`, C1 = `blend|w0.75`, the other baselines, E0i, every candidate pure and blended, every read-out and oracle row. In a context (mask source, rung, set, population) the volume of an arm for an item of the held-out category c under sensor s is divided by b = the median, over the items of the other categories under the same sensor, of that arm's V / V_true (the blends are formed from the plain volumes first and calibrated as arms of their own). Scores and category-clustered intervals as for the plain arms with the same draws; the paired differences are to the CALIBRATED C1 and C2; the table is headed "calibrated (read-out)" (column `table`), carries the factor of every arm per sensor over all items (`b_ip`, `b_v3b`: what a proposal would freeze, A3 item 6) and has no rule, no verdict and no candidate. The plain tables are computed from the untouched matrix (test).
* **The height read-out (A3 item 4)** (`s3f_score.height_readout`, file `fit_height_readout.csv`): per mask source, rung, sensor and fit of the TRUE x FIT rows, the fitted height of the true shape (the range of the placed mesh's vertices along the item-plane normal) against its true height (the range of the true samples along the normal at the true placement); the item value is the median over the three seeds; the median over items with a category-clustered interval, the 10th and 90th percentile, for the true height and the fitted height in mm, the difference in mm and in per cent of the true height (100 (ratio - 1)). The prediction of A3 item 4 (about 0.8 mm / 2 % under iphone_v2 and 2.4 mm / 6 % under lidar_v3b for the 8-parameter fit) is quoted next to it, not graded.
* **The environment gate (A3 item 7)** (`pipeline/tools/s3f_smoke.py`, before any fit; the same tool as the input smoke test): E0 (`baseline_row`, the existing midterm code) is recomputed for EVERY one of the 276 cells and E0i (`s3dfit_data.midterm_placement` = E0 + `s3d_icp.icp`) for every eighth cell of the cells sorted by (cell tag, scene) (indices 0, 8, 16, ...: 35 cells; selected before any filter), and the voxel fill of one mesh per group is recomputed without the solid cache (the solid cache of stage 1a would otherwise hide a change of `trimesh` or `scipy`). Compared with the committed values of stage 1a: `S_ext` and `S_raw` per cell (`results/s3deasy/item_rows.csv`), the observed points' `hP` and `LP` per cell (`results/s3dfit/ceil/extent_rows.csv`), the per-mesh `ext_scale_rel` and the E0i residual `e0i_resid_mm` and ICP success of the saved alignments of stage 1a, and the cached solid's local volume against the fresh fill. E0i's volume is E0's (the ICP is rigid, scale fixed), so its checked quantities are the residual and the success flag. Reported: the largest absolute and relative difference per quantity and the versions of python, numpy, scipy and trimesh as loaded. If a volume (`S_ext`, `S_raw` or the voxel fill) differs by more than 0.5 % (relative) on any cell the tool prints STOP and exits with 3: no fit is started and the planner decides.

## 1. Ceilings and the diagnosis of the extent step (stage 1a; written after the rows and the tables were committed)

Sources: `ceil/q1_tables.csv`, `ceil/q2_tables.csv`, `ceil/align_summary.csv`, `ceil/by_category.csv`, `ceil/by_convexity.csv`, `ceil/doc_placement.csv`, `ceil/doc_placement_category.csv`, `ceil/placement_summary.csv`, `ceil/doc_extent.csv`, `ceil/extent_summary.csv`, `ceil/extent_paired.csv`, `ceil/extent_corr.csv`, `ceil/picks_gap.csv`, `ceil/identities.json`, `ceil/rows_checks.json`, `checks/gates_ceil.json` (all under `results/s3dfit/`; the rows they are made from are `ceil/item_rows.csv`, `ceil/align_rows.csv`, `ceil/extent_rows.csv`, `ceil/placement_rows.csv`). Every row labelled oracle uses the truth and is an upper bound, never a candidate; nothing in this section is a fit and no verdict is given. Metrics are those of section 0.7: median absolute percentage error per sensor, score = the worse sensor's, intervals category-clustered (B = 10 000, seed 20261206), the same draws within a table; the primary context is GT masks, rung B, all 46 items, T0.

### 1.1 What ran

Sources: `checks/gates_ceil.json`, `ceil/rows_checks.json`, `ceil/align_summary.csv`

The oracle batch ran 276 cells (GT masks at rungs B and NP, the chain's masks at rung B, both sensors, 46 DEV scenes, T0) as 92 (scene, mask source) groups and aligned 1101 SAM 3D meshes to the true shape (91 groups with 12 meshes, one with 9); no mesh failed. The T6 stock captures (184 cells) were run with `eval.s3deasy_stock` and their extent diagnostics computed (184 cells). The gates before any table held: every cell present, no error file, 0 dirty leak receipts, the identities M = all of space and M = empty on every cell to 1e-9 mL (`checks/gates_ceil.json`). Three dry runs preceded the batch; the second (scenes s998003, s998004) found that the vendored ICP of S_hid raises an IndexError on thin items (as in the earlier track), which discarded the oracle alignment of 7 of 9 views of one scene: fixed so that E0i falls back to E0, flagged, and never decides the alignment (the third dry run aligned 12 of 12 and 9 of 9 meshes).

### 1.2 Q1: the composition with the true shape at its true pose (TRUE x ORACLE)

Sources: `ceil/q1_tables.csv`

Table 1.2a, GT masks, rung B, all 46 items, T0 (`ceil/q1_tables.csv`, context gt / B / all46 / all). The references are the earlier track's rows of the same cells; V_close and V_tight are the compositions of section 0.3, V_mesh the true shape above the item plane.

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend/w0.75 | baseline | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | baseline | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| S_hid | S | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | -0.5 [-4.4, 4.5] | 0.2 [-6.4, 4.6] |
| S_ext | S | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| O_ext | oracle | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| O_hid1 | oracle | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2 | oracle | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |
| TRUE/V_close | oracle | 7.0 [4.3, 11.9] | 5.7 [3.0, 9.8] | 7.0 [4.3, 12.3] | 1.1 / -2.6 | 29.6 / 39.1 | -0.7 [-4.8, 3.9] | 0.0 [-7.2, 4.1] |
| TRUE/V_tight | oracle | 8.5 [6.5, 14.8] | 16.6 [7.9, 24.3] | 16.6 [7.9, 24.3] | -8.5 / -16.6 | 45.8 / 54.7 | 8.9 [0.2, 16.1] | 9.6 [0.7, 15.8] |
| TRUE/V_mesh | oracle | 0.0 [0.0, 0.4] | 0.1 [0.0, 0.5] | 0.1 [0.0, 0.5] | -0.0 / -0.1 | 3.7 / 6.3 | -7.5 [-12.0, -4.0] | -6.9 [-14.8, -4.7] |
| TRUE/V_close_unclipped | oracle | 7.0 [4.3, 11.9] | 5.7 [3.0, 9.8] | 7.0 [4.3, 12.3] | 1.1 / -2.6 | 29.6 / 39.7 | -0.7 [-4.8, 3.9] | 0.0 [-7.2, 4.1] |
| TRUE/V_tight_shell | oracle | 5.0 [3.2, 7.2] | 11.9 [4.9, 15.9] | 11.9 [4.9, 16.2] | -5.0 / -11.9 | 35.8 / 51.3 | 4.3 [-3.1, 9.9] | 4.9 [-3.2, 9.5] |

With the exact true shape, V_close scores 7.0 [4.3, 12.3] (signed medians 1.1 / -2.6) against plane closing 7.7 [4.1, 12.1] and the owner's blend 7.0 [4.9, 14.8]; the paired difference to plane closing is -0.7 [-4.8, 3.9] and to the blend 0.0 [-7.2, 4.1]: both intervals include 0. The planner's expectation (section 0.10) was V_close close to O_hid1: O_hid1 scores 6.0 [4.8, 11.5], V_tight is far from its expectation (O_hid2 2.5 [1.3, 3.8]): V_tight scores 16.6 [7.9, 24.3] with signed medians -8.5 / -16.6, because the survivors cannot add volume the carve has lost inside the true shape; with the pipeline's own shell term added back (V_tight+shell) it scores 11.9 [4.9, 16.2]. V_mesh of the true shape scores 0.1 [0.0, 0.5]: the plane clip itself costs nothing. The clip of X_M never changes the median (V_close unclipped 7.0 [4.3, 12.3]).

At rung NP (ground-truth poses, clean depth; `ceil/q1_tables.csv`, context gt / NP / all46 / all) the same composition scores 2.4 [1.3, 5.8] against plane closing 5.7 [3.3, 8.8] and the blend 4.7 [2.9, 9.5], O_hid1 2.4 [1.8, 4.2] and O_hid2 0.7 [0.4, 1.4]; paired difference to plane closing -3.3 [-5.6, 0.3], to the blend -2.3 [-5.8, 1.0]. V_tight scores 4.7 [3.3, 7.2]. With the chain's masks at rung B (context sam / B / all46 / all) V_close scores 7.4 [4.5, 14.5] against plane closing 7.9 [3.8, 13.4] and the blend 8.1 [5.4, 15.4]; V_tight 20.3 [8.6, 26.2]. For items of 20 mL and above (37 items, context gt / B / all46 / ge20) V_close scores 6.4 [3.7, 9.2], plane closing 5.9 [3.1, 11.2], the blend 5.9 [4.4, 10.6], O_hid1 5.2 [4.1, 8.0]. Without the six flagged scenes (context gt / B / without6 / all) V_close scores 6.3 [3.7, 8.1], plane closing 8.1 [4.1, 13.7], the blend 7.0 [4.5, 16.1].

### 1.3 Q2: SAM 3D's shape at its best placement for the truth (SAM x ORACLE)

Sources: `ceil/q2_tables.csv`, `ceil/align_summary.csv`, `ceil/by_category.csv`, `ceil/by_convexity.csv`

Table 1.3a, GT masks, rung B, all 46 items (`ceil/q2_tables.csv`, context gt / B / all46 / all). SAM = the median over an item's views of the arm built from each mesh placed by the similarity that maximises its IoU with the true shape (7 parameters); SAMbest = the view with the highest IoU; SAM8 = the median over views with a separate vertical scale (8 parameters); `aligned` = the volume of the aligned mesh alone against the true volume.

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend/w0.75 | baseline | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | baseline | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| S_hid | S | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | -0.5 [-4.4, 4.5] | 0.2 [-6.4, 4.6] |
| S_ext | S | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| O_ext | oracle | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| O_hid1 | oracle | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2 | oracle | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |
| SAM/aligned | oracle | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | 58.3 / 58.3 | -0.9 [-5.5, 4.3] | -0.2 [-8.3, 3.8] |
| SAM/V_close | oracle | 7.3 [4.6, 12.4] | 7.0 [3.8, 13.8] | 7.3 [4.6, 13.8] | -0.2 / -3.7 | 25.3 / 32.2 | -0.4 [-4.9, 7.8] | 0.3 [-6.7, 7.1] |
| SAM/V_tight | oracle | 14.1 [11.2, 21.8] | 19.3 [14.5, 24.6] | 19.3 [14.5, 24.6] | -13.5 / -19.3 | 44.8 / 58.9 | 11.6 [7.1, 18.0] | 12.3 [6.8, 17.6] |
| SAM/V_mesh | oracle | 7.3 [3.3, 10.5] | 7.6 [3.4, 10.5] | 7.6 [3.5, 10.5] | -1.5 / -2.1 | 50.0 / 47.3 | -0.1 [-4.9, 4.5] | 0.6 [-7.3, 4.0] |
| SAMbest/aligned | oracle | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 2.7 [1.6, 6.0] | 0.1 / 0.1 | 58.6 / 58.6 | -4.9 [-8.8, -0.4] | -4.2 [-11.5, -1.0] |
| SAMbest/V_close | oracle | 7.4 [3.9, 12.1] | 6.1 [3.2, 9.4] | 7.4 [3.9, 12.1] | 3.4 / -2.1 | 18.1 / 24.7 | -0.3 [-5.2, 4.6] | 0.4 [-6.8, 4.4] |
| SAMbest/V_tight | oracle | 12.1 [8.8, 16.1] | 17.0 [10.6, 25.3] | 17.0 [10.6, 25.3] | -10.6 / -16.3 | 34.1 / 36.4 | 9.4 [3.4, 15.2] | 10.1 [3.5, 15.5] |
| SAMbest/V_mesh | oracle | 2.9 [1.5, 7.7] | 2.9 [1.6, 8.0] | 2.9 [1.6, 8.0] | -0.1 / -0.6 | 52.6 / 50.5 | -4.7 [-8.5, 1.2] | -4.0 [-10.8, 0.7] |
| SAM8/aligned | oracle | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 2.5 [1.4, 3.7] | 1.2 / 1.2 | 61.3 / 61.3 | -5.2 [-9.5, -2.2] | -4.5 [-12.2, -3.0] |
| SAM8/V_close | oracle | 6.7 [3.4, 11.7] | 5.1 [3.5, 10.3] | 6.7 [3.9, 11.7] | 2.4 / -2.2 | 21.7 / 33.6 | -1.0 [-5.0, 4.0] | -0.3 [-7.0, 3.7] |
| SAM8/V_tight | oracle | 11.7 [8.2, 14.9] | 15.2 [8.8, 24.1] | 15.2 [9.2, 24.1] | -9.8 / -14.2 | 38.0 / 56.0 | 7.5 [1.5, 14.5] | 8.2 [1.2, 14.3] |
| SAM8/V_mesh | oracle | 2.4 [0.9, 4.0] | 2.5 [1.1, 5.3] | 2.5 [1.1, 5.3] | 0.2 / 0.1 | 50.3 / 48.3 | -5.2 [-9.3, -2.0] | -4.5 [-12.2, -2.8] |
| SAM/V_close_unclipped | oracle | 7.3 [4.6, 12.4] | 7.0 [3.8, 13.8] | 7.3 [4.6, 13.8] | -0.2 / -3.7 | 25.3 / 32.2 | -0.4 [-4.9, 7.8] | 0.3 [-6.7, 7.1] |
| SAM/V_tight_shell | oracle | 13.0 [8.0, 18.3] | 16.0 [12.0, 20.8] | 16.0 [12.0, 20.9] | -10.1 / -15.4 | 33.9 / 49.5 | 8.3 [4.6, 12.8] | 9.0 [3.8, 13.4] |

The volume of SAM 3D's mesh at its best placement is off by 6.8 [4.6, 10.2] (signed medians -0.4 / -0.4, p90 58.3) for the median over views, by 2.7 [1.6, 6.0] for the best view by IoU (signed 0.1 / 0.1) and by 2.5 [1.4, 3.7] with the separate vertical scale. Composed with the scan, the median over views gives V_close 7.3 [4.6, 13.8] and V_tight 19.3 [14.5, 24.6]; the best view gives V_close 7.4 [3.9, 12.1]; the 8-parameter placement V_close 6.7 [3.9, 11.7]. The paired differences of V_close to plane closing are -0.4 [-4.9, 7.8] (median over views), -0.3 [-5.2, 4.6] (best view) and -1.0 [-5.0, 4.0] (8 parameters); to the blend 0.3 [-6.7, 7.1], 0.4 [-6.8, 4.4], -0.3 [-7.0, 3.7]. V_mesh scores 7.6 [3.5, 10.5], best view 2.9 [1.6, 8.0], 8 parameters 2.5 [1.1, 5.3]. With the chain's masks the aligned mesh alone scores 6.0 [3.4, 8.7] and V_close 9.3 [5.2, 14.4] (context sam / B); at rung NP 6.8 [4.6, 10.2] and 4.4 [3.0, 8.0].

The planner's expectation for Q2 (section 0.10) was open: if SAM 3D's shape at its best placement is within a few per cent in volume the owner's arm can beat plane closing, if it is near 10 per cent it cannot. The numbers above are quoted next to it, not graded.

Table 1.3b, IoU, symmetric Chamfer distance (mm) and volume ratio of the aligned meshes, GT masks (`ceil/align_summary.csv`): one row per level (mesh = 552 meshes, item = the median over an item's views, best view = the view with the highest IoU).

| level | quantity | n | median | p10 | p90 | median_lo | median_hi |
|---|---|---|---|---|---|---|---|
| mesh | iou | 552 | 0.676 | 0.405 | 0.888 | n/a | n/a |
| mesh | chamfer_mm | 552 | 1.97 | 0.92 | 4.39 | n/a | n/a |
| mesh | vol_ratio | 552 | 0.996 | 0.788 | 1.587 | n/a | n/a |
| item_median_over_views | iou | 46 | 0.683 | 0.443 | 0.899 | 0.621 | 0.737 |
| item_median_over_views | chamfer_mm | 46 | 1.95 | 0.95 | 3.69 | 1.46 | 2.82 |
| item_median_over_views | vol_ratio | 46 | 0.996 | 0.869 | 1.583 | 0.956 | 1.007 |
| item_best_view | iou | 46 | 0.762 | 0.524 | 0.935 | 0.709 | 0.846 |
| item_best_view | chamfer_mm | 46 | 1.42 | 0.82 | 3.06 | 1.00 | 1.87 |
| item_best_view | vol_ratio | 46 | 1.001 | 0.925 | 1.586 | 0.993 | 1.012 |

The IoU of a mesh at its best placement has a median of 0.676 over the 552 meshes (p10 0.405, p90 0.888); per item 0.683 [0.621, 0.737] for the median over views and 0.762 [0.709, 0.846] for the best view; the Chamfer distance 1.95 [1.46, 2.82] mm and 1.42 [1.00, 1.87] mm. The 8-parameter read-out has a median IoU of 0.737 (median difference to the 7-parameter IoU 0.020). The multi-start matters: the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes, and the winner is the E0i start in 30.6 % and the upright yaw-0 start of E0 in 30.8 %. The IoU of voxel solids has a noise floor of a few per cent (the lattices of the true solid and of the filled mesh); the share of meshes below an IoU of 0.8 is 0.710.

Table 1.3c, per category (GT masks, rung B, both sensors pooled; median absolute percentage error of the item; IoU and Chamfer over the category's meshes; sorted by the error of SAM V_close; `ceil/by_category.csv`).

| category | items | plane | S_hid | TRUE V_close | SAM aligned | SAM V_close | SAM V_tight | SAMbest V_close | IoU | Chamfer mm |
|---|---|---|---|---|---|---|---|---|---|---|
| kiwi | 2 | 1.3 | 1.8 | 1.4 | 2.9 | 1.5 | 9.4 | 1.9 | 0.846 | 1.8 |
| lemon | 1 | 1.7 | 4.5 | 0.4 | 1.0 | 2.3 | 8.5 | 0.8 | 0.882 | 1.6 |
| sweet potato | 3 | 1.6 | 7.6 | 1.3 | 2.6 | 2.5 | 10.8 | 1.9 | 0.827 | 2.0 |
| lime | 1 | 3.0 | 5.0 | 3.1 | 0.3 | 3.6 | 8.5 | 3.1 | 0.925 | 0.9 |
| apple | 3 | 6.0 | 5.4 | 3.9 | 0.2 | 3.9 | 7.0 | 3.6 | 0.910 | 1.3 |
| chicken breast | 3 | 12.0 | 5.5 | 11.3 | 7.5 | 4.1 | 13.6 | 10.4 | 0.607 | 3.7 |
| onion | 2 | 19.8 | 13.5 | 6.1 | 7.1 | 4.9 | 15.5 | 5.1 | 0.716 | 2.3 |
| broccoli | 3 | 27.7 | 13.2 | 6.4 | 4.1 | 4.9 | 23.2 | 6.4 | 0.659 | 1.7 |
| strawberry | 2 | 2.7 | 2.8 | 6.2 | 0.4 | 6.1 | 16.4 | 6.2 | 0.801 | 1.3 |
| chicken thighs | 3 | 12.9 | 2.8 | 6.8 | 10.2 | 6.9 | 23.8 | 2.0 | 0.624 | 3.3 |
| carrot | 1 | 10.5 | 10.0 | 7.4 | 5.3 | 7.5 | 11.5 | 7.4 | 0.808 | 1.0 |
| pork chop | 3 | 3.8 | 7.5 | 32.1 | 5.1 | 10.2 | 10.1 | 8.1 | 0.430 | 3.2 |
| tomato slice | 3 | 4.4 | 10.2 | 6.0 | 14.5 | 10.5 | 18.1 | 4.7 | 0.714 | 1.5 |
| peach | 2 | 4.4 | 3.9 | 27.7 | 40.4 | 11.3 | 20.8 | 12.2 | 0.540 | 4.2 |
| cucumber | 2 | 2.8 | 13.4 | 4.1 | 11.9 | 12.8 | 29.4 | 10.5 | 0.751 | 1.6 |
| yeast bread | 3 | 2.7 | 5.0 | 2.2 | 32.9 | 13.8 | 15.4 | 13.8 | 0.541 | 3.2 |
| melons | 2 | 12.1 | 10.8 | 8.4 | 18.8 | 14.7 | 31.4 | 9.1 | 0.553 | 2.6 |
| green bean | 3 | 17.4 | 20.7 | 21.4 | 9.0 | 21.3 | 38.6 | 20.8 | 0.691 | 0.9 |
| asparagus | 2 | 8.1 | 26.7 | 22.2 | 24.5 | 23.1 | 70.3 | 23.1 | 0.540 | 1.0 |
| lobster | 1 | 36.6 | 19.0 | 16.3 | 65.5 | 32.9 | 16.1 | 38.8 | 0.368 | 3.6 |
| edamame | 1 | 24.5 | 37.5 | 31.0 | 62.9 | 40.1 | 38.4 | 39.8 | 0.454 | 1.3 |

By the error of SAM V_close (`ceil/by_category.csv`) the best categories are kiwi 1.5, lemon 2.3, sweet potato 2.5 and the worst edamame 40.1, lobster 32.9, asparagus 23.1; by the volume of the aligned mesh alone the best are apple 0.2, lime 0.3, strawberry 0.4 and the worst lobster 65.5, edamame 62.9, peach 40.4. Convex items (19) against concave ones (27), same measure (`ceil/by_convexity.csv`): plane closing 3.0 / 9.7, SAM aligned 2.6 / 9.0, SAM V_close 3.6 / 12.2, median IoU 0.8 / 0.6.

### 1.4 How far the midterm placement is from the oracle placement (the planner's addition, section 0.12.1)

Sources: `ceil/doc_placement.csv`, `ceil/doc_placement_category.csv`, `ceil/placement_summary.csv`

Table 1.4a, item level (the median over an item's views first), E0 = SAM 3D's own pose with the midterm's extent scale, to the oracle placement of the same mesh; one row per mask source and sensor (`ceil/doc_placement.csv`; E0i, the rows with placement e0i, is a read-out). Scale ratio = oracle / midterm, scale ratio (pose) = oracle / SAM 3D's own pose scale, k = the vertical / horizontal ratio of the 8-parameter read-out, tilt and yaw in degrees, shifts in mm (vertical positive when the oracle is higher).

| placement | masks | sensor | n_items | med scale_ratio | p90 scale_ratio | med scale_ratio_pose | med k8 | p90 k8 | med tilt_deg | p90 tilt_deg | med yaw_deg | p90 yaw_deg | med shift_inplane_mm | p90 shift_inplane_mm | med shift_vertical_mm | p90 shift_vertical_mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e0 | gt | ip | 46 | 1.03 | 1.29 | 0.97 | 1.05 | 1.63 | 16.67 | 56.26 | 8.85 | 63.90 | 4.81 | 7.19 | -3.29 | 1.47 |
| e0 | gt | v3b | 46 | 1.11 | 1.38 | 0.97 | 1.05 | 1.63 | 19.23 | 81.20 | 9.39 | 79.33 | 5.38 | 8.44 | -3.43 | 1.95 |
| e0 | sam | ip | 46 | 1.03 | 1.30 | 0.97 | 1.04 | 1.55 | 17.08 | 84.50 | 8.15 | 71.46 | 4.95 | 7.66 | -2.65 | 0.20 |
| e0 | sam | v3b | 46 | 1.09 | 1.49 | 0.97 | 1.04 | 1.55 | 17.14 | 85.15 | 7.52 | 78.30 | 5.34 | 8.48 | -2.42 | 0.68 |
| e0i | gt | ip | 46 | 1.03 | 1.28 | nan | 1.05 | 1.63 | 14.59 | 51.92 | 6.68 | 73.21 | 2.68 | 4.99 | -2.21 | 0.35 |
| e0i | gt | v3b | 46 | 1.11 | 1.38 | nan | 1.05 | 1.63 | 13.67 | 86.93 | 8.44 | 64.00 | 2.85 | 6.03 | -2.46 | 0.79 |
| e0i | sam | ip | 46 | 1.03 | 1.30 | nan | 1.04 | 1.55 | 13.96 | 89.25 | 6.49 | 82.55 | 2.58 | 5.82 | -1.94 | 0.38 |
| e0i | sam | v3b | 46 | 1.09 | 1.48 | nan | 1.04 | 1.55 | 14.42 | 91.32 | 5.83 | 95.45 | 2.76 | 4.91 | -2.24 | 0.77 |

For GT masks the oracle scale is 1.03 (ip) and 1.11 (v3b) times the midterm's extent-scaled mesh, and 0.97 times SAM 3D's own pose scale for both: the extent step moves the scale away from the oracle's, more under lidar_v3b. The tilt between the two placements' up axes has a median of 16.7 degrees (ip) and 19.2 (v3b) with a 90th percentile of 56.3 and 81.2; the yaw a median of 8.8 and 9.4 degrees (90th percentile 63.9, 79.3); the in-plane shift 4.8 and 5.4 mm (90th percentile 7.2, 8.4); the vertical shift -3.3 and -3.4 mm (the oracle sits lower; 90th percentile 1.5, 2.0); k has a median of 1.05 and a 90th percentile of 1.63. Item-level intervals of the medians (ip, GT masks; `ceil/placement_summary.csv`): tilt 16.7 [11.7, 25.2], yaw 8.8 [4.9, 18.3], in-plane shift 4.8 [4.2, 5.7] mm. Tilt and yaw are not defined for a body of revolution, where the IoU does not fix the rotation, so the medians include arbitrary rotations of round items: the per-category medians (Table 1.4b, GT masks, ip, `ceil/doc_placement_category.csv`) show which items carry the tilt. The per-mesh values are in `ceil/placement_rows.csv`; the midterm and oracle placements themselves are in the alignment JSONs on the cluster (`$S/s3dfit/ceil/align`, fetched to `/home/nate/data/foodseg_main/s3dfit/ceil/align`).

| category | n_items | med scale_ratio | med k8 | med tilt_deg | med yaw_deg | med shift_inplane_mm | med shift_vertical_mm |
|---|---|---|---|---|---|---|---|
| pork chop | 3 | 1.13 | 1.09 | 3.32 | 3.51 | 4.37 | -3.23 |
| tomato slice | 3 | 1.06 | 0.94 | 6.83 | 70.05 | 3.21 | -1.31 |
| chicken thighs | 3 | 0.97 | 1.58 | 9.80 | 6.23 | 9.00 | -7.29 |
| lobster | 1 | 1.19 | 1.20 | 10.22 | 2.55 | 9.66 | -7.70 |
| yeast bread | 3 | 1.15 | 0.99 | 10.65 | 9.99 | 4.90 | -0.23 |
| apple | 3 | 1.01 | 1.05 | 13.28 | 50.13 | 4.23 | -5.67 |
| chicken breast | 3 | 1.01 | 1.43 | 14.31 | 4.49 | 7.09 | -5.21 |
| green bean | 3 | 1.31 | 1.00 | 14.94 | 4.80 | 5.54 | -3.99 |
| carrot | 1 | 1.11 | 0.90 | 21.32 | 5.13 | 7.02 | -4.05 |
| asparagus | 2 | 1.42 | 0.90 | 21.92 | 2.53 | 5.80 | 1.50 |
| sweet potato | 3 | 0.99 | 1.20 | 21.97 | 3.57 | 6.64 | -3.02 |
| lemon | 1 | 1.01 | 1.19 | 27.10 | 9.19 | 5.25 | -7.75 |
| peach | 2 | 1.10 | 1.51 | 29.88 | 19.17 | 2.78 | -2.79 |
| melons | 2 | 0.98 | 1.69 | 42.70 | 30.48 | 5.03 | -2.79 |
| edamame | 1 | 1.24 | 1.05 | 44.19 | 4.00 | 3.16 | -5.13 |
| broccoli | 3 | 1.00 | 1.02 | 44.26 | 17.35 | 5.05 | -1.40 |
| lime | 1 | 1.03 | 1.02 | 45.04 | 12.32 | 2.24 | -5.64 |
| cucumber | 2 | 1.03 | 1.37 | 48.63 | 9.96 | 3.63 | -2.50 |
| strawberry | 2 | 1.14 | 0.90 | 49.52 | 12.89 | 3.37 | -2.29 |
| kiwi | 2 | 1.00 | 0.97 | 60.26 | 50.93 | 3.50 | -2.50 |
| onion | 2 | 0.96 | 1.13 | 83.60 | 48.64 | 4.20 | -3.08 |

### 1.5 Q5: which quantity of the midterm's extent step is off, at T0 and at T6

Sources: `ceil/doc_extent.csv`, `ceil/extent_summary.csv`, `ceil/extent_paired.csv`, `ceil/extent_corr.csv`, `ceil/picks_gap.csv`, `ceil/q1_tables.csv`

Table 1.5a, per cell group (GT masks except the rows marked sam), medians over the 46 items of: the ratios observed / true of the height above the item plane (r_h), the long horizontal extent (r_L) and the short horizontal extent (r_W, not used by the midterm's step), their shares of the volume factor (the ratio to the power 3/2 minus one, in per cent; the step scales a volume by (sqrt(r_h r_L))^3), the factor itself (signed_cube_pct = s_ext^3 minus one, in per cent), the fraction of the true surface with an observed point within 2 mm (cover_2mm) and the largest azimuth gap of the frames in degrees (`ceil/doc_extent.csv`). At rung NP both sensors give the same numbers (the clean depth is the same).

| capture | masks | rung | sensor | n_items | r_h | r_L | r_W | height_cube_pct | long_cube_pct | signed_cube_pct | cover_2mm | az_gap_deg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | gt | B | ip | 46 | 0.938 | 0.971 | 0.969 | -9.1 | -4.3 | -12.8 | 0.549 | 67.6 |
| T0 | gt | B | v3b | 46 | 0.882 | 0.968 | 0.983 | -17.2 | -4.7 | -19.8 | 0.422 | 68.6 |
| T0 | gt | NP | ip | 46 | 0.953 | 0.973 | 0.967 | -7.0 | -4.0 | -10.0 | 0.618 | 68.5 |
| T0 | gt | NP | v3b | 46 | 0.953 | 0.973 | 0.967 | -7.0 | -4.0 | -10.0 | 0.618 | 68.5 |
| T0 | sam | B | ip | 46 | 0.940 | 0.971 | 0.960 | -8.9 | -4.4 | -13.7 | 0.538 | 67.9 |
| T0 | sam | B | v3b | 46 | 0.885 | 0.964 | 0.980 | -16.7 | -5.4 | -20.4 | 0.425 | 68.2 |
| T6 | gt | B | ip | 46 | 0.905 | 0.966 | 0.963 | -14.0 | -5.0 | -19.0 | 0.557 | 22.6 |
| T6 | gt | B | v3b | 46 | 0.881 | 0.972 | 0.980 | -17.2 | -4.1 | -20.9 | 0.343 | 22.2 |
| T6 | gt | NP | ip | 46 | 0.943 | 0.974 | 0.973 | -8.4 | -3.9 | -12.0 | 0.756 | 22.9 |
| T6 | gt | NP | v3b | 46 | 0.943 | 0.974 | 0.973 | -8.4 | -3.9 | -12.0 | 0.756 | 22.9 |

1. At the standard capture (T0, GT masks, rung B) the step scales the true shape's volume by a median of -12.8 [-16.5, -7.7] per cent (ip) and -19.8 [-31.2, -17.1] (v3b), which is the signed median of O_ext of the earlier track (-12.8 / -19.8). The height is the quantity that is off: r_h has a median of 0.938 (ip) and 0.882 (v3b), which is worth -9.1 and -17.2 per cent of volume; the long extent is about 3 per cent short in both sensors (-4.3 and -4.7 per cent of volume).
2. At the complete-coverage capture T6 the error does not shrink (`ceil/extent_summary.csv`): -19.0 [-24.7, -14.8] per cent (ip) and -20.9 [-28.5, -13.5] (v3b) at rung B, -12.0 [-16.1, -9.2] at rung NP (T0, NP: -10.0 [-14.0, -8.0]); the largest azimuth gap of the frames falls from 67.6 to 22.6 degrees. Paired on the same scenes (`ceil/extent_paired.csv`, T6 minus T0 of the median of s_ext^3): ip, rung B -0.051 [-0.071, -0.040]; v3b, rung B -0.014 [-0.032, 0.020]; rung NP -0.019 [-0.026, -0.013]; the height ratio r_h at rung B, ip: -0.026 [-0.050, -0.020].
3. Coverage is not what drives it: across the 46 scenes at T0 (GT masks, rung B, ip) the rank correlation of the largest azimuth gap with r_L is -0.09; the fraction of the true surface covered within 2 mm correlates with s_ext^3 at 0.35 under v3b (`ceil/extent_corr.csv`). The picked 12 frames of the earlier track have a median largest azimuth gap of 73.5 degrees with GT masks (96.2 with the chain's masks) and their candidate pool 73.5 (91.9) (`ceil/picks_gap.csv`, the medians over the 46 scenes of `results/s3deasy/views/picks_summary.csv`), the planner's figure being a median of 82 degrees for the frames of the standard capture; the figure of Table 1.5a is computed over all frames with normal tracking. The planner's expectation (section 0.10) that the extent of the observed points is much better at the complete-coverage capture is not what the numbers show.

### 1.6 Identities and gates

Sources: `ceil/identities.json`, `ceil/rows_checks.json`, `checks/gates_ceil.json`

(I1) and (I2) hold on every one of the 276 cells to 1e-9 mL (`checks/gates_ceil.json`). (I3): the capture's survivor volume equals `b2_survivors_ml` of the round-1 budget to 2.8e-14 mL, `v_carve` to 5.7e-14 mL and `hidden_ml` to 1.8e-15 mL on all 276 cells (`ceil/identities.json`); against the earlier track's item rows `v_carve` agrees to 5.0e-08 mL and `hidden_ml` to 4.8e-09 mL (`ceil/rows_checks.json`). (I4): V_tight of the true shape equals `b2_survivors_ml` minus the eight `b2_fp_*` components of the budget to a relative difference of at most 4.1e-16 of the true volume (median 8.0e-17): the true solid, its registration and the 27 sub-points reproduce the budget's `frac` exactly. (I5): the survivors outside the true shape and farther than 4 mm from the observed points (X_TRUE, raw) exceed the budget's survivors in its hidden and far classes by a median of -0.36 mL (negative: the 4 mm rule removes some of them) and the signed unseen volume U that O_hid1 subtracts by -0.03 mL; the truth voxels the carve removed in those classes have a median of -0.24 mL and the survivors the truth lacks under the seen-face classes 2.9 mL; V_close of the true shape minus O_hid1 has a median of 0.18 mL. (I6): s_ext^3 x V_true of the extent diagnostics equals the O_ext of the earlier track on every T0 cell to a relative 5.4e-10 (`ceil/rows_checks.json`).

### 1.7 Limits

Sources: `ceil/q1_tables.csv`

Simulated renders, not photographs; the SAM 3D pointmap used the iphone_v2 depth for both sensors (section 0.11); 46 items in 21 categories, so the intervals are wide and a category table is descriptive. The oracle placement maximises the IoU of voxel solids with the true solid rebuilt from dense samples (the mesh itself is not stored), so a different placement may give a smaller volume error, and the IoU carries a lattice noise floor; the search has 9 starts and the best is taken, so the IoU is a lower bound of the best placement. At rung B the true shape is carried into the run's frame by the registration the budget uses (a residual of 1 to 2 mm), which dominates V_tight of the true shape for thin items; rung NP has no registration and is the cleaner read of the ceilings. Tilt and yaw are undefined for bodies of revolution. The budget ceilings O_hid1 and O_hid2 exist for GT masks only. The T6 diagnostics use the stock runs of this track (the same harness); SAM 3D views at T6 were not run. No fit was scored: E0 and E0i enter only as starts of the oracle search and as the midterm placements of Table 1.4a.

## 1A. Independent check of section 1

Note of 2026-12-06 17:19 CST, written by a documentation worker from the independent report, with the planner's reading. Nothing of section 1 is changed; its tables and sentences stay as registered. Sources: `indep_report.md`, `verdict.json`, `part2_interval_robustness.csv`, `part2_A2_pruning_robustness.csv`, `part2_single_median_robustness.csv`, `part6_sentences.csv`, `part7_git_facts.json`, `mutation_check.json` and `tests_summary.json`, all under `results/s3dfit/indep_ceil/`.

**What was compared.** A second implementation (`pipeline/tools/s3dfit_ceil_indep.py`), written from the registered text without opening the scorer, rows or placement code, re-derived section 1 from the committed rows (`item_rows.csv`, `align_rows.csv`, `extent_rows.csv` and `placement_rows.csv` in `results/s3dfit/ceil/`). It compared 47269 numbers and checks: Q1 and Q2 point statistics, the item values rebuilt from the alignment rows and the references (33357), interval ends at the registered seed (4444), the category and convexity tables (735), the extent tables (3131), the placement tables (3868), every number of section 1 and of items 1 and 4 of A2 (1705) and the order of events (29). It found 0 disagreements. Its 42 tests passed and 93 of 93 deliberate defects were caught (55 in copies of the tool, 38 in copies of the data). Not covered: the geometry that made the rows (alignments, voxel volumes) was not re-run; the checks start from the committed rows.

**How firm the readings that exclude 0 are.** Primary context: GT masks, rung B, all 46 items; 200 other seeds of B = 10 000; "pooled" is the share of the 2 000 000 pooled replicates on the other side of 0. The classes are the report's: robust (excluded at 99 % or more of the seeds and at most 1 % pooled), thin margin (99 % or more of the seeds, 1 % to 2.5 % pooled), seed-sensitive (80 % to 99 % of the seeds), fragile (below 80 %). The report's prose calls the thin-margin and the seed-sensitive readings "on the edge".
* robust, 22 of 26 readings: both against plane closing and against the blend, for O_ext, O_hid2, S_ext, TRUE/V_mesh, stock/stock, SAM8/V_mesh, SAM8/V_tight, SAM8/aligned, SAMbest/V_tight, SAM/V_tight, SAM/V_tight_shell.
* thin margin, 3 readings: TRUE/V_tight minus the blend 9.6 [0.7, 15.8] (100.0 %; 1.27 %); SAMbest/aligned minus the blend -4.2 [-11.5, -1.0] (100.0 %; 1.19 %); SAMbest/aligned minus plane closing -4.9 [-8.8, -0.4] (100.0 %; 1.77 %).
* seed-sensitive, 1 reading: TRUE/V_tight minus plane closing 8.9 [0.2, 16.1] (94.5 %; 2.24 %).

Over all contexts 376 readings exclude 0: 314 robust, 53 thin margin, 6 seed-sensitive and 3 fragile.

**The planner's reading.**
* What stands. With SAM 3D's mesh at its best 8-parameter placement, the mesh's own volume (SAM8/aligned) beats plane closing, -5.2 [-9.5, -2.2], and the blend, -4.5 [-12.2, -3.0], at 100.0 % of the 200 seeds (0.02 % and 0.01 % pooled). "Closing the scan with the shape" (V_close of the true shape) is not distinguishable from plane closing, -0.7 [-4.8, 3.9], or from the blend, 0.0 [-7.2, 4.1]: the interval includes 0 at every one of the 200 seeds.
* Sentence S15 of 1.7 ("the registration ... dominates V_tight of the true shape for thin items") is withdrawn as written: rung B costs the nine items below 20 mL 13 to 26 points more than rung NP, but the V_tight error of those items at rung NP, which has no registration, is already 19 %, and B differs from NP in the depth noise and the pose error as well, so the rows cannot attribute the excess to the registration.
* Sentences that hold only with a qualification, and one that cannot be checked (the report's words, one line each):
  * S03 (1.2, "the plane clip itself costs nothing"): true at the median; at rung NP 7 of 46 items lose more than 1 % and the worst loses 4.3 %.
  * S07 (1.4, "the extent step moves the scale away from the oracle's, more under lidar_v3b"): clear at lidar_v3b (the distance of the scale to the oracle's, in absolute log ratio, goes from 0.027 to 0.102); at iphone_v2 it goes from 0.027 to 0.033, to the other side of the oracle's value, which is no movement away that the numbers can distinguish.
  * S10 (1.5, "Coverage is not what drives it"): true for the azimuth gap (rho at most 0.09 in absolute value at T0, GT masks, rung B); not for the 2 mm coverage under lidar_v3b, rho 0.35 (p 0.016) with s_ext^3 and 0.30 (p 0.040) with r_h.
  * S14 (1.7, "a residual of 1 to 2 mm"): typical, not a bound: the quartiles are 1.33 and 2.00 mm, a quarter of the cells exceed 2.0 mm and the largest is 4.47 mm.
  * S18 (1.5, "T6 minus T0 of the median of s_ext^3", -0.051 [-0.071, -0.040]): the printed number is the median over scenes of the paired difference; the difference of the two medians is -0.062.
  * S19 (1.0 and 0.4, "every row labelled oracle ... is an upper bound"): an oracle row is the best of one placement rule, not a bound on every placement; SAM8/V_close and SAM8/V_tight score below the TRUE rows in the primary context (6.68 against 6.98, 15.19 against 16.59), and the SAM oracle row is below the TRUE row in 20 of 108 cells.
  * S06 (1.3, "the polished E0 start alone misses the winning IoU by more than 0.02 in 18.7 % of the meshes"): the number is reproduced; that `iou_e0` is the IoU of the polished E0 start is not defined in the committed rows or in the registered text.
  * S16 (1.3, "The IoU of voxel solids has a noise floor of a few per cent"): not checkable from the rows; no repeated measurement of the same placement is committed.
* Amendment A2 item 1: two readings are weaker than worded. The vertical stretch ratio of the 8-parameter fit, 1.051 [1.000, 1.192] with GT masks (1.039 [0.999, 1.152] with the chain's masks), includes 1 at every one of the 200 seeds. The oracle scale ratio to SAM 3D's own pose scale, 0.973 [0.957, 0.998] with GT masks, excludes 1 at 85.0 % of the seeds (0.973 [0.958, 0.993] with the chain's masks: at 100.0 %). Neither was used in a rule.
* Amendment A2 item 4 (the pruning), by the share of the 2 000 000 pooled resamples of the categories in which the TRUE x ORACLE score is above plane closing's: V_tight 97.8 %, so V_tight out is stable; V_mesh 0.0 %, so V_mesh in is stable; V_close 40.1 %. V_close stays by the rule as written (6.98 against 7.67), but its place on the candidate list is close to a coin flip. The list is not changed: the rule was fixed before, and an extra candidate costs power, not validity.
* Order of events. It holds by commit time and by ancestry (all CST: declaration 12:06:32, reading 12:16:25, rows 13:12:16, tables 13:16:23, A1 13:19:14, section 1 13:23:26). Two limits. Commit 7c961f52 (13:23:20), after A1 and 6 seconds before section 1, renamed the interval columns of 4 table files (header only, every number identical) and committed 2 table files for the first time. And the repository cannot show that A1 was written before the planner read a ceiling number: the tables were committed at 13:16:23 CST, the planner's file of A1 is stamped 13:17:51 CST; that the planner had not read them is the planner's statement.

Checker after the report. On 2026-12-06, after the report, the checker was changed (commit 1750548c) so that section 1 ends at the next heading of its level instead of at the end of the file, because a note or a later section added after section 1 made its document-number check and its comparison with the commit of section 1 fail; a test for this was added. The 93 deliberate defects were run again on the changed checker: 93 of 93 caught, and `results/s3dfit/indep_ceil/mutation_check.json` is unchanged by the re-run.

## 2.0 Before the fits: the environment gate on the cluster, Q6, the V_sil ceiling and the final candidate list (stage 2a2 of MAIN/s3dfit; written after the rows and the tables were committed and before any fit of the new library on any food)

No row of any fit of the new library exists at the time of this section, and none was scored. It is registered before stage 2b by the instruction of A2 item 4 (the pruning decision and the candidate list are committed before any fit is scored). Metrics are those of section 0.7 (median absolute percentage error per sensor, score = the worse sensor's, category-clustered intervals, B = 10 000, seed 20261206, the same draws within a table); the primary context is GT masks, rung B, all 46 items, T0.

### 2.0.1 What ran, where, and on which commit

Sources: `stage2/q6_checks.json`, `stage2/vsil_checks.json`, `stage2/tests_cluster.json`, `checks/mutants_s3f.json`

After the planner's note A3.1 (the owner removed the rule against CPU jobs on the cluster) the jobs of stage 2 run on the cluster in the environment that computed section 1 (python v3.12.14, numpy v2.5.3, scipy v1.18.1, trimesh v5.1.1; one core per task, single-threaded BLAS, input root `$S`): the environment gate, the V_sil oracle cells, Q6, the seven test files of the stage-2 code and the deliberate-defect run (scripts `scripts/bouchet/s3f_fit_*`; the code of a job is a tree made by `git archive` of a committed state, in `$S/s3dfit/stage2/code_<commit>`, with no held-out material in it, checked on the cluster). The rows of Q6 (46 scenes, 368 cells, 8746 frames) and of the V_sil oracle cells (276 cells, 3680 rows) were made locally from the fetched cell files and committed (18c17c97) before any table of them was read; the Q6 tables were written by the same command as the Q6 rows and committed after them without having been opened (fcb5383a), the V_sil tables were made after the rows were committed (683fe8a1), and both were committed before the pruning rule was applied. The jobs ran on the commits d372cf9b (V_sil, Q6), 89ea5fdc (the gate) and cde00ee6 (tests, deliberate defects). Nothing of this section is a fit.

### 2.0.2 The environment gate of A3.1 (a), on the cluster

Sources: `stage2/gate_summary.json`

A3.1 (a): in the environment that computed section 1, E0 (`baseline_row`, the midterm code already run and committed in section 1) for every one of the 276 DEV cells and E0i (E0 and the ICP, `midterm_placement`) for every eighth cell of the sorted cell list must reproduce the committed stage-1a values to within 1e-9 relative, else the batch stops. The gate array (one task per (scene, mask source) group, no fit) passed: of all quantities compared on any cell the largest relative difference is 4.5e-10 (`rel_max_all`); the E0i residuals and the ICP success flags of the meshes compared, the extent scales of the meshes and the freshly filled voxel volume of one mesh per group are identical. E0i was recomputed for 35 cells; the per-mesh values (extent scale, E0i residual, ICP flag) exist in the saved alignments of stage 1a for the cells at rung B only, so they are compared there, and the cells at rung NP are compared through S_ext, S_raw, hP and LP, which exist for every cell. The first gate array (commit d372cf9b) compared the per-mesh values of the NP cells with the B placements and closed in every ground-truth-mask group on exactly those values (the extent scale and the E0i residual of the NP cells, one ICP flag): a flaw of the comparison, found and fixed (e081aa04), not a difference of environments; the quantities that exist for every cell agreed in that array as they do here. The recomputed F equals the committed `f` row on all 276 cells (largest difference 5.7e-14 mL), and `v_carve` and `hidden_ml` equal the earlier rows (largest difference 5.0e-08 mL). The cell files carry the versions they were computed with: python v3.12.14, numpy v2.5.3, scipy v1.18.1, trimesh v5.1.1.

| quantity | n compared | largest absolute difference | largest relative difference |
|---|---|---|---|
| S_ext (mL) | 276 | 4.9e-08 | 4.5e-10 |
| S_raw (mL) | 276 | 4.9e-08 | 3.6e-10 |
| hP (m) | 276 | 9.7e-17 | 1.4e-14 |
| LP (m) | 276 | 1.1e-16 | 2.3e-15 |
| ext_scale_rel (per mesh) | 2202 | 0.0e+00 | 0.0e+00 |
| E0i residual (mm, per mesh) | 276 | 0.0e+00 | 0.0e+00 |
| fresh voxel fill (m3, one mesh per group) | 92 | 0.0e+00 | 0.0e+00 |

(b) On this machine (python v3.10.12, numpy v2.2.6, scipy v1.15.3, trimesh v5.2.2) the same recomputation is kept as a read-out that stops nothing; its result is in section 2.0.7.

### 2.0.3 Q6: the per-frame misalignment between the item mask and the outline of the true shape (A1 item 5; uses the truth; a diagnostic only)

Sources: `stage2/q6_summary.csv`, `stage2/q6_paired.csv`, `stage2/q6_checks.json`

Definitions as section 0.13 (b): per cell the median over its summarised frames (a frame with an item mask or an outline within 2 px of the image border is left out of the summaries; 16 frames) of the shift |shift| (px at 960 px width) that aligns the rendered true silhouette best with the item mask (the largest overlap over integer shifts of up to 40 px, parabola for the sub-pixel part), of the IoU before and after the shift (`iou0`, `iou1`), of the mean boundary distance before and after (`bd0`, `bd1`, px) and of the common 3-D offset (Q6b: `tau_mm`, its size in mm; `tau_resid`, the per-frame residual after it, px); per (sensor, rung, mask source) the median over the 46 items with a category-clustered interval. Rung P is the ground-truth poses and rung NP has the same poses and masks: their per-frame values agree (largest difference of |shift| 0.0 px over 92 scene-sensor pairs), so NP is not tabulated. All 368 cells have a value, no leak receipt is dirty, no best shift lies at the edge of the search window. The planner's expectation of A1 item 7 (quoted, not graded): the misalignment at rung B about 2 to 4 pixels at 960 px width (1 to 2 mm at the item), most of it pose.

Table 2.0a, the shift and what remains of the outline after it (`stage2/q6_summary.csv`, capture T0, 46 items; mag = |shift| in px).

| quantity | sensor | rung | masks | n | median [95 %] | p10 | p90 |
|---|---|---|---|---|---|---|---|
| mag | iphone_v2 | B | gt | 46 | 2.5 [2.0, 3.1] | 0.5 | 5.0 |
| mag | iphone_v2 | B | sam | 46 | 2.6 [2.0, 3.2] | 0.4 | 6.1 |
| mag | iphone_v2 | P | gt | 46 | 0.4 [0.3, 0.5] | 0.0 | 0.6 |
| mag | lidar_v3b | B | gt | 46 | 4.0 [2.7, 4.6] | 0.5 | 7.4 |
| mag | lidar_v3b | B | sam | 46 | 3.9 [2.5, 4.7] | 0.5 | 7.9 |
| mag | lidar_v3b | P | gt | 46 | 0.4 [0.3, 0.5] | 0.0 | 0.6 |
| bd0 | iphone_v2 | B | gt | 46 | 2.1 [1.7, 2.4] | 1.3 | 6.3 |
| bd0 | iphone_v2 | B | sam | 46 | 2.1 [1.9, 2.4] | 1.2 | 7.3 |
| bd0 | iphone_v2 | P | gt | 46 | 0.9 [0.6, 1.5] | 0.5 | 6.8 |
| bd0 | lidar_v3b | B | gt | 46 | 3.0 [2.4, 3.2] | 1.5 | 6.2 |
| bd0 | lidar_v3b | B | sam | 46 | 3.1 [2.4, 3.6] | 1.5 | 7.6 |
| bd0 | lidar_v3b | P | gt | 46 | 0.9 [0.6, 1.5] | 0.5 | 6.8 |
| bd1 | iphone_v2 | B | gt | 46 | 1.1 [0.8, 1.6] | 0.6 | 6.2 |
| bd1 | iphone_v2 | B | sam | 46 | 1.0 [0.9, 1.3] | 0.7 | 7.3 |
| bd1 | iphone_v2 | P | gt | 46 | 0.9 [0.6, 1.5] | 0.5 | 6.8 |
| bd1 | lidar_v3b | B | gt | 46 | 1.1 [0.8, 1.7] | 0.7 | 6.1 |
| bd1 | lidar_v3b | B | sam | 46 | 1.0 [0.9, 1.6] | 0.7 | 7.6 |
| bd1 | lidar_v3b | P | gt | 46 | 0.9 [0.6, 1.5] | 0.5 | 6.8 |
| iou0 | iphone_v2 | B | gt | 46 | 0.934 [0.880, 0.953] | 0.769 | 0.971 |
| iou0 | iphone_v2 | B | sam | 46 | 0.928 [0.878, 0.952] | 0.755 | 0.976 |
| iou0 | iphone_v2 | P | gt | 46 | 0.969 [0.949, 0.977] | 0.871 | 0.990 |
| iou0 | lidar_v3b | B | gt | 46 | 0.922 [0.883, 0.935] | 0.767 | 0.959 |
| iou0 | lidar_v3b | B | sam | 46 | 0.913 [0.869, 0.934] | 0.748 | 0.963 |
| iou0 | lidar_v3b | P | gt | 46 | 0.969 [0.949, 0.977] | 0.871 | 0.990 |
| iou1 | iphone_v2 | B | gt | 46 | 0.960 [0.934, 0.973] | 0.878 | 0.986 |
| iou1 | iphone_v2 | B | sam | 46 | 0.969 [0.928, 0.978] | 0.856 | 0.985 |
| iou1 | iphone_v2 | P | gt | 46 | 0.970 [0.949, 0.978] | 0.871 | 0.990 |
| iou1 | lidar_v3b | B | gt | 46 | 0.959 [0.934, 0.974] | 0.867 | 0.986 |
| iou1 | lidar_v3b | B | sam | 46 | 0.966 [0.920, 0.975] | 0.852 | 0.985 |
| iou1 | lidar_v3b | P | gt | 46 | 0.970 [0.949, 0.978] | 0.871 | 0.990 |

At rung B with GT masks (all 46 items, T0) the median |shift| is 2.5 [2.0, 3.1] px under iphone_v2 and 4.0 [2.7, 4.6] px under lidar_v3b: inside the range of the expectation for iphone_v2 and at its upper end for lidar_v3b; with the chain's masks it is 2.6 [2.0, 3.2] and 3.9 [2.5, 4.7] px. At ground-truth poses (rung P, the floor of mask and rendering conventions) it is 0.4 [0.3, 0.5] px under both sensors.

Table 2.0b, how much is pose and how much is mask (`stage2/q6_paired.csv`, paired per item, capture T0; pose = rung B minus rung P with GT masks, chain = the chain's masks minus the GT masks at rung B).

| comparison | quantity | sensor | n | median difference [95 %] |
|---|---|---|---|---|
| pose_B_minus_P | mag | iphone_v2 | 46 | 2.0 [1.6, 2.8] |
| pose_B_minus_P | mag | lidar_v3b | 46 | 3.6 [2.3, 4.2] |
| pose_B_minus_P | bd0 | iphone_v2 | 46 | 0.8 [0.6, 1.0] |
| pose_B_minus_P | bd0 | lidar_v3b | 46 | 1.6 [0.9, 1.9] |
| pose_B_minus_P | bd1 | iphone_v2 | 46 | 0.1 [0.1, 0.2] |
| pose_B_minus_P | bd1 | lidar_v3b | 46 | 0.2 [0.1, 0.2] |
| pose_B_minus_P | iou0 | iphone_v2 | 46 | -0.017 [-0.036, -0.013] |
| pose_B_minus_P | iou0 | lidar_v3b | 46 | -0.039 [-0.050, -0.029] |
| pose_B_minus_P | tau_mm | iphone_v2 | 46 | 1.3 [0.7, 1.8] |
| pose_B_minus_P | tau_mm | lidar_v3b | 46 | 2.8 [2.0, 3.3] |
| pose_B_minus_P | tau_resid | iphone_v2 | 46 | 1.0 [0.8, 1.3] |
| pose_B_minus_P | tau_resid | lidar_v3b | 46 | 0.7 [0.6, 0.8] |
| chain_minus_gt_at_B | mag | iphone_v2 | 46 | 0.0 [-0.1, 0.1] |
| chain_minus_gt_at_B | mag | lidar_v3b | 46 | 0.0 [-0.2, 0.1] |
| chain_minus_gt_at_B | bd0 | iphone_v2 | 46 | 0.1 [-0.1, 0.2] |
| chain_minus_gt_at_B | bd0 | lidar_v3b | 46 | 0.1 [-0.1, 0.3] |
| chain_minus_gt_at_B | bd1 | iphone_v2 | 46 | 0.0 [-0.1, 0.1] |
| chain_minus_gt_at_B | bd1 | lidar_v3b | 46 | 0.0 [-0.1, 0.1] |
| chain_minus_gt_at_B | iou0 | iphone_v2 | 46 | -0.001 [-0.004, 0.005] |
| chain_minus_gt_at_B | iou0 | lidar_v3b | 46 | -0.003 [-0.006, 0.001] |
| chain_minus_gt_at_B | tau_mm | iphone_v2 | 46 | -0.2 [-0.3, -0.1] |
| chain_minus_gt_at_B | tau_mm | lidar_v3b | 46 | 0.0 [-0.2, 0.2] |
| chain_minus_gt_at_B | tau_resid | iphone_v2 | 46 | 0.0 [-0.0, 0.1] |
| chain_minus_gt_at_B | tau_resid | lidar_v3b | 46 | -0.1 [-0.1, 0.0] |

The pose part of the |shift| (all 46 items, T0, GT masks) is 2.0 [1.6, 2.8] px under iphone_v2 and 3.6 [2.3, 4.2] px under lidar_v3b, most of the shift at rung B; the part that the chain's masks add to the GT masks is 0.0 [-0.1, 0.1] px and 0.0 [-0.2, 0.1] px, a difference that the data cannot tell from none.

Table 2.0c, Q6b: how much of the shift is one common offset of the registration (`stage2/q6_summary.csv`, capture T0; tau_mm = size of the common 3-D translation in mm, tau_resid = the per-frame residual after it in px).

| quantity | sensor | rung | masks | n | median [95 %] | p10 | p90 |
|---|---|---|---|---|---|---|---|
| tau_mm | iphone_v2 | B | gt | 46 | 1.5 [1.1, 2.1] | 0.3 | 3.7 |
| tau_mm | iphone_v2 | B | sam | 46 | 1.3 [1.0, 2.0] | 0.2 | 3.4 |
| tau_mm | iphone_v2 | P | gt | 46 | 0.1 [0.1, 0.2] | 0.0 | 0.4 |
| tau_mm | lidar_v3b | B | gt | 46 | 3.0 [2.4, 3.5] | 0.4 | 5.0 |
| tau_mm | lidar_v3b | B | sam | 46 | 3.3 [2.2, 3.8] | 0.8 | 5.0 |
| tau_mm | lidar_v3b | P | gt | 46 | 0.1 [0.1, 0.2] | 0.0 | 0.4 |
| tau_resid | iphone_v2 | B | gt | 46 | 1.3 [1.1, 1.6] | 0.6 | 2.5 |
| tau_resid | iphone_v2 | B | sam | 46 | 1.4 [1.3, 1.8] | 0.4 | 2.8 |
| tau_resid | iphone_v2 | P | gt | 46 | 0.3 [0.3, 0.3] | 0.0 | 0.4 |
| tau_resid | lidar_v3b | B | gt | 46 | 1.0 [0.9, 1.1] | 0.4 | 2.2 |
| tau_resid | lidar_v3b | B | sam | 46 | 1.0 [0.8, 1.1] | 0.5 | 1.9 |
| tau_resid | lidar_v3b | P | gt | 46 | 0.3 [0.3, 0.3] | 0.0 | 0.4 |

At rung B with GT masks (all 46 items, T0) the common 3-D offset of the true shape that explains the per-frame shifts has median size 1.5 [1.1, 2.1] mm (iphone_v2) and 3.0 [2.4, 3.5] mm (lidar_v3b) and leaves a per-frame residual of 1.3 [1.1, 1.6] px and 1.0 [0.9, 1.1] px, against 0.3 [0.3, 0.3] px at ground-truth poses: under lidar_v3b most of the shift (4.0 px) is a common offset (a fit in the run frame does not see it), under iphone_v2 about half of it (2.5 px to a residual of 1.3 px) is, and the rest is inconsistency between frames, which a fit does see.

### 2.0.4 The V_sil ceiling (TRUE x ORACLE and SAM x ORACLE of V_sil)

Sources: `stage2/vsil_tables.csv`, `stage2/vsil_checks.json`

V_sil(M) = the volume of M intersected with F, F = the hull x height-map occupancy of the earlier track (section 0.13 (c)); the oracle cells use the saved oracle placements of stage 1a (section 1.3) and the true solid in the run frame. The recomputed F equals the committed `f` row on all 276 cells (largest difference 5.7e-14 mL; the volume of the whole grid against F: `grid_share`, minimum 0.94, median 1.00). The planner's expectation of A1 item 7 (quoted, not graded): V_sil of an exactly placed true shape close to V_tight.

Table 2.0d, Q1 with V_sil, GT masks, rung B, all 46 items, T0 (`stage2/vsil_tables.csv`, context gt / B / all46 / all, table Q1v; the references and the earlier compositions are the rows of Table 1.2a, reproduced by the same scorer).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane|stock | baseline | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend|w0.75 | baseline | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| TRUE|V_close | oracle | 7.0 [4.3, 11.9] | 5.7 [3.0, 9.8] | 7.0 [4.3, 12.3] | 1.1 / -2.6 | -0.7 [-4.8, 3.9] | 0.0 [-7.2, 4.1] |
| TRUE|V_tight | oracle | 8.5 [6.5, 14.8] | 16.6 [7.9, 24.3] | 16.6 [7.9, 24.3] | -8.5 / -16.6 | 8.9 [0.2, 16.1] | 9.6 [0.7, 15.8] |
| TRUE|V_mesh | oracle | 0.0 [0.0, 0.4] | 0.1 [0.0, 0.5] | 0.1 [0.0, 0.5] | -0.0 / -0.1 | -7.5 [-12.0, -4.0] | -6.9 [-14.8, -4.7] |
| TRUE|V_sil | oracle | 2.7 [1.4, 5.9] | 6.6 [3.4, 11.3] | 6.6 [3.4, 11.4] | -2.7 / -6.6 | -1.1 [-5.8, 3.7] | -0.4 [-7.1, 3.5] |
| f | baseline | 23.7 [17.1, 30.1] | 17.7 [14.6, 24.5] | 23.7 [17.1, 30.1] | 23.7 / 17.7 | 16.0 [8.3, 20.7] | 16.7 [9.7, 19.9] |

With the exact true shape (GT masks, rung B, all 46 items, T0) V_sil scores 6.6 [3.4, 11.4] (signed medians -2.7 / -6.6), against plane closing 7.7 [4.1, 12.1], the owner's blend 7.0 [4.9, 14.8], V_close 7.0 [4.3, 12.3] and V_tight 16.6 [7.9, 24.3]; the paired difference to plane closing is -1.1 [-5.8, 3.7] and to the blend -0.4 [-7.1, 3.5]: both intervals include 0. Its score lies next to V_close's and far from V_tight's. The hull x height map alone (`f`) scores 23.7 [17.1, 30.1] (signed medians 23.7 / 17.7), the over-estimate of the earlier track.

Table 2.0e, the V_sil read-outs of SAM 3D's shape at its best placement for the truth (`stage2/vsil_tables.csv`, context gt / B / all46 / all, table Q2v; SAM = the median over an item's views, SAMbest = the view with the highest IoU, SAM8 = with a separate vertical scale). A read-out of the ceiling of the composition, not a candidate.

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| SAM|aligned | oracle | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | 6.8 [4.6, 10.2] | -0.4 / -0.4 | -0.9 [-5.5, 4.3] | -0.2 [-8.3, 3.8] |
| SAM|V_close | oracle | 7.3 [4.6, 12.4] | 7.0 [3.8, 13.8] | 7.3 [4.6, 13.8] | -0.2 / -3.7 | -0.4 [-4.9, 7.8] | 0.3 [-6.7, 7.1] |
| SAM|V_mesh | oracle | 7.3 [3.3, 10.5] | 7.6 [3.4, 10.5] | 7.6 [3.5, 10.5] | -1.5 / -2.1 | -0.1 [-4.9, 4.5] | 0.6 [-7.3, 4.0] |
| SAM|V_sil | oracle | 13.7 [8.9, 20.5] | 14.6 [12.6, 19.6] | 14.6 [12.6, 20.5] | -10.4 / -13.8 | 6.9 [3.8, 11.7] | 7.6 [1.2, 11.5] |
| SAMbest|V_sil | oracle | 9.0 [5.5, 13.6] | 12.0 [5.9, 15.4] | 12.0 [6.1, 15.4] | -5.1 / -7.7 | 4.3 [-0.3, 7.9] | 5.0 [-1.9, 7.3] |
| SAM8|V_sil | oracle | 8.1 [5.7, 13.0] | 10.7 [7.4, 15.0] | 10.7 [7.4, 15.0] | -5.4 / -8.1 | 3.0 [-1.3, 7.3] | 3.7 [-2.9, 6.9] |

With GT masks at rung B (all 46 items, T0), SAM 3D's shape placed at the oracle placement and cut by F scores 14.6 [12.6, 20.5] as V_sil (SAMbest 12.0 [6.1, 15.4], SAM8 10.7 [7.4, 15.0]), against 7.3 [4.6, 13.8] as V_close and 7.6 [3.5, 10.5] as V_mesh: with the shape of SAM 3D the cut by F removes more volume than with the exact true shape (signed medians -10.4 / -13.8 against -2.7 / -6.6).

### 2.0.5 The pruning decision of A2 item 4 and the FINAL candidate list

Sources: `stage2/pruning.json`, `stage2/candidates.json`

The rule (A2 item 4, code `s3f_vsil.pruning_rule`): a composition whose TRUE x ORACLE score (GT masks, rung B, T0, all 46 items; the worse sensor's median error, point estimate) is strictly above the score of plane closing on the same rows is not a candidate; it stays a read-out. Applied to the committed stage-1a rows the code gives what A2 item 4 states (V_tight out, V_close and V_mesh in), and V_sil is decided from its own cell.

| composition | score | plane closing | n items | decision |
|---|---|---|---|---|
| TRUE x ORACLE V_close | 7.0 | 7.7 | 46 | stays |
| TRUE x ORACLE V_tight | 16.6 | 7.7 | 46 | pruned |
| TRUE x ORACLE V_mesh | 0.1 | 7.7 | 46 | stays |
| TRUE x ORACLE V_sil | 6.6 | 7.7 | 46 | stays |

V_sil is a candidate; the candidate list is final: 18 candidates, in plan order, `E0i|V_close|MED`, `R7|V_mesh|MED`, `R7|V_mesh|SIL`, `R7|V_close|MED`, `R7|V_sil|MED`, `R8|V_mesh|MED`, `R8|V_mesh|SIL`, `R8|V_close|MED`, `R8|V_sil|MED`, `E0i|V_close|MED|w0.75`, `R7|V_mesh|MED|w0.75`, `R7|V_mesh|SIL|w0.75`, `R7|V_close|MED|w0.75`, `R7|V_sil|MED|w0.75`, `R8|V_mesh|MED|w0.75`, `R8|V_mesh|SIL|w0.75`, `R8|V_close|MED|w0.75`, `R8|V_sil|MED|w0.75`. The read-outs that are never candidates: V_tight (pruned by its ceiling), SIL for the other compositions, BESTSIL and BESTRES, every oracle row and every TRUE x FIT row, and E0 (the midterm's own step, = S_ext). The list is the file `results/s3dfit/stage2/candidates.json`, committed with this section and before any fit is scored.

### 2.0.6 Identities, tests and the deliberate-defect run

Sources: `stage2/identity_i5.json`, `stage2/tests_cluster.json`, `checks/mutants_s3f.json`, `stage2/vsil_checks.json`, `stage2/q6_checks.json`

Identity I5 (section 0.13 (i), `stage2/identity_i5.json`): the scorer run on the committed stage-1a rows reproduces the 148 rows of the Q1 tables and the 256 rows of the Q2 tables of `ceil/q1_tables.csv` and `ceil/q2_tables.csv` to 7.1e-15 and the scores of the primary context through its own context matrix to 7.1e-15; the two arms that the matrix recomputes from `v_plane`, `v_carve` and the stock volume (plane|stock, blend|w0.75, stored to ten significant digits) differ by 9.1e-09 percentage points, and the check accepts 1e-6 for those two arms. The 7 test files of the stage-2 code (core, V_sil, scorer, fit runner and rows, smoke and gate tool, shards, defect tool) pass in the cluster environment: 61 tests, none failing, none erroring. The deliberate-defect run (`tools.s3f_mutants`, 64 mutants of the core, Q6, the wiring, the rows, the pruning rule, the scorer, the smoke and gate tool and the shards, in 8 parts on the cluster on commit cde00ee6) caught all 64; a first run on the commit before had left two survivors (the closing of the rendered silhouette, and the replacement of `true_shape` by the truth guard) which two new tests now catch. Four expectations were changed after their first runs, each with its reason in its commit message: the bound of the V_sil sphere test (widened because the height map of the sparse synthetic points under-reads the steep rim; an exact independent identity at rung NP was added), the exact-zero assertion of the F identity in the smoke test (now 1e-9 mL: the CSV reader of pandas is not round-trip exact), the bounds of the library's own volumes against the native compositions in the fit-runner test (now per composition: V_mesh and V_sil within one per cent, V_tight within ten, and V_close, which is a different function in the library, only below 1), and the tolerance of the second route of the identity I5 for the two arms it recomputes.

### 2.0.7 The local read-out of A3.1 (b): the same recomputation in this machine's environment

Sources: `stage2/gate_local_readout.json`, `stage2/gate_local_f_diff.csv`

A3.1 (b): the recomputation of E0 for every DEV cell and of E0i for every eighth cell was also made on this machine, in its own environment (python v3.10.12, numpy v2.2.6, scipy v1.15.3, trimesh v5.2.2, as recorded in the cell files), as a read-out of how much the two environments differ; it stops nothing. All 276 cells load and are recomputed (no fit); the largest differences from the committed stage-1a values, per quantity:

| quantity | n compared | largest absolute difference | largest relative difference |
|---|---|---|---|
| S_ext (mL) | 276 | 4.9e-08 | 4.5e-10 |
| S_raw (mL) | 276 | 4.9e-08 | 3.6e-10 |
| hP (m) | 276 | 9.7e-17 | 1.4e-14 |
| LP (m) | 276 | 1.8e-16 | 2.8e-15 |
| ext_scale_rel (per mesh) | 2202 | 1.8e-15 | 1.8e-15 |
| E0i residual (mm, per mesh) | 276 | 2.4e-13 | 2.0e-13 |
| fresh voxel fill (m3, one mesh per group) | 92 | 0.0e+00 | 0.0e+00 |

The two environments agree on E0 and E0i (`stage2/gate_local_readout.json`): the largest relative difference of the volumes, 4.5e-10, is the same as in the cluster's recomputation (section 2.0.2), so it lies in the committed values and not between the environments; the freshly filled voxel volume is identical and no ICP success flag differs. The recomputed F is not bit-identical: it differs from the committed `f` row on 2 of the 276 cells (Table 2.0g, `stage2/gate_local_f_diff.csv`), by one and by two voxels of the F grid and by at most 2.8e-05 of the volume, while the cluster reproduces F on every cell to 5.7e-14 mL (`stage2/gate_summary.json`); the cause was not investigated.

Table 2.0g, the cells whose locally recomputed F differs from the committed `f` row by more than 1e-6 mL (`stage2/gate_local_f_diff.csv`).

| cell | scene | F local (mL) | F committed (mL) | difference (mL) | difference (voxels of the F grid) | relative difference |
|---|---|---|---|---|---|---|
| EASY_T0_ip_B_gt_stock | s998026 | 202.8442 | 202.8476 | -0.0034 | -1.0 | 1.7e-05 |
| EASY_T0_v3b_B_sam_stock | s998061 | 237.8869 | 237.8936 | -0.0067 | -2.0 | 2.8e-05 |

### 2.0.8 Limits, and what was not done

Sources: `stage2/gate_summary.json`

No fit of the new library was run on any food and no DEV number of a fit exists. The planner's expectations quoted above (A1 item 7) are quoted, not graded. Q6 at T6 (the optional read-out of section 0.13 (b)) was not run. The gate of A3.1 (a) will be run again on the deployed tree of the stage-2b commit, before the fit array (which is submitted with a dependency on it).

## 2.1 The fits on the development foods: the scoring event (the scoring stage of MAIN/s3dfit; the record, written by a worker after the outputs of the event were committed; not part of the planner's text)

Sources: `stage2/fit_verdict.json`

This section is the record of the one event in which the fitted volumes of the 46 DEV foods (EASY-single, standard capture T0, both sensors) were compared with the true volumes: the scoring event of the planner's note A4.2. It says what ran and what the committed outputs state. It contains no reading of them and no recommendation; the planner's dated reading follows separately and is not part of this section. Metrics, populations, intervals and the verdict rule are those of section 0.7 and section 0.8: the median absolute percentage error per sensor, the score = the worse sensor's, category-clustered percentile intervals (B = 10 000 draws, seed 20261206, the same draws within a table); the primary context is GT masks, rung B, all 46 items, T0.

Conventions of the tables. A slash stands for the vertical bar of the committed configuration names: `R7/V_close/MED/w0.75` is the configuration `R7|V_close|MED|w0.75` (fit R7, composition V_close, aggregate MED over the views, blended with plane closing at weight 0.75 on plane closing). C2 = `plane|stock` (plane closing), C1 = `blend|w0.75` (the owner's blend), R0 = `stock|stock` (the shipped gate). "Score minus plane closing" and "score minus blend" are the scorer's paired differences on the same draws: a positive number is a higher error of the arm, a negative number a lower one. [95 %] is the category-clustered percentile interval. Numbers are written with two decimals (the files hold more). Unless a caption or a sentence says otherwise, every score is for GT masks, rung B, all 46 items, T0. Every table row is one row of the file named in the caption above its table (the scorer's own output; nothing is recomputed in this section). Every number that comes from run 1 and is not one of the TRUEfit rows of the stage carries the label "first run, double-wall input".

### 2.1.1 What ran

Sources: `stage2/readouts_a42/readouts_a42.json`, `stage2/fit_verdict.json`, `stage2/run1_readout/fit_verdict.json`, `stage2/candidates.json`, `stage2/run2_cells_manifest.csv`, `stage2/fit_rows_run1.csv`, `stage2/fit_rows_run2.csv`, `stage2/truefit_rows_run1.csv`, `stage2/fit_gates_run2.json`, `checks/mutants_s3f_readouts.json`, `checks/readouts_a42_precheck_pre_event.json`

**One event, three parts, each run once.** The event of A4.2 items 1 and 2 ran as three parts. Part A, the candidates' run: the frozen scorer on the rows of run 2 with the TRUE x FIT rows of run 1 appended unchanged. Part B, the read-out run: the same scorer with the same settings on the rows of run 1 whole. Part C, the three read-outs of A4.2 item 2 (the two groups of categories, the guard against inflation, E0i on the two shape inputs) and the mechanical judgement of the planner's expectations. Each part ran once, with no technical failure during it, no second run, and no input, setting or code changed between the commit of the read-outs module (b2706e58, 2026-12-06 23:58 CST by the git log) and the outputs. The outputs were copied into the repository as they came and committed (9ebf1320, 2026-12-07 00:01 CST by the git log) before any prose was written about them. The planner's note A4.2 had been inserted into this document verbatim and alone before that (22103611). The run times (2026-12-06 23:59 to 2026-12-07 00:00 CST) are from the scoring worker's hand-off file, which is outside the repository; no committed file holds them. Nothing of a sealed set was opened: the inputs are the committed row files of the 46 DEV foods and the 276 cell files of run 2 (`stage2/run2_cells_manifest.csv`).

**Inputs.** (i) The candidates' run scored the 19412 rows of run 2 (`stage2/fit_rows_run2.csv`: E0, E0i, R7 and R8 on SAM 3D's shapes, with the corrected single-wall shape input of A4) followed unchanged by the 4140 rows of the TRUEfit arms of run 1 (the rows of `stage2/fit_rows_run1.csv` whose arm begins with TRUEfit-: 15 arms in each of the 276 cells; A4 item 5 makes them the TRUE x FIT rows of the stage), 23552 rows in all; with them the scorer read `stage2/candidates.json` (the 18 frozen candidates) and `stage2/truefit_rows_run1.csv` (for the height read-out). The 18 candidates, the pick and the verdict of section 0.8 are computed on this run and on no other. (ii) The read-out run scored the 23552 rows of run 1 whole (its 15 TRUEfit arms per cell stay in) with the same scorer and settings; every output of it is a read-out labelled "first run, double-wall input" (the README of its folder, `stage2/run1_readout/README.md`, says so), names no candidate and enters no rule. Settings of both runs: B = 10 000, seed 20261206 (inside the scorer's statistics code), one process.

The inputs and their hashes (the staged copy of the candidates' input is outside the repository; the generator of this section rebuilt it from the two committed row files, run 2's file followed by the TRUEfit lines of run 1's file in their order, and found the sha256 that `stage2/readouts_a42/readouts_a42.json` records; the other hashes were checked against the same record):

| input | rows | sha256 |
|---|---|---|
| candidates' run: rows of run 2 followed unchanged by the TRUEfit lines of run 1 (staged copy outside the repository, reconstructed here from the two committed files) | 23552 | 11855fbbc2e39abc17821e9f48a4d9cdd80a652fd931d17a4c8e09f4db582afe |
| read-out run: `stage2/fit_rows_run1.csv` whole | 23552 | 216e65e31d25d853f98b9c63c5bc611a9a4ec74507f5a9034cf3d57d30698960 |
| `stage2/fit_rows_run2.csv` | 19412 | 011126f79875f3541de84fbab542aca0b5699bb46992979f884545bbe594ed0e |
| `stage2/candidates.json` (the 18 frozen candidates) | - | e352970fb72a742c2e34ccfecec56c320f00a02b61409dd4e1d07b11e6e50175 |
| `stage2/truefit_rows_run1.csv` (the height read-out) | 2484 | 87ce1654a3da9e01fc4b1f33ea34566f909c437861869949363416ed27690975 |
| `pipeline/eval/s3f_score.py` (the frozen scorer, unchanged since commit bcf8b5ef) | - | ec70f60ca4bda596fdc95ef79c2fe0968b1f039059bb40ac3625ea4bed8b882d |
| `pipeline/eval/s3f_score_readouts.py` (commit b2706e58) | - | aebd98a68ca5c1b7de2b2f7552e1cf73fcbcde596f9cc203eae2cf57d0061bbc |

**That appending the TRUEfit rows cannot change a candidate's row, the pick or the verdict** (A4.2 item 1 (i)) was shown before the event, on the scorer's own code path and on synthetic rows; the candidates' run therefore uses run 2's rows with run 1's TRUEfit arms appended. On the code path (`pipeline/eval/s3f_score.py`): the candidate list is built from constants alone (`pure_names`, `cand_names`, `analyse`); the rows a context keeps depend on the candidate arms alone (`context_matrix`, with `context_frames` and `paired_rows` of `eval/s3deasy_score.py`), so an arm outside the candidate list can neither add nor remove an item; an arm that is not a candidate enters the matrix only if it is finite on every kept row, and then only as an oracle row after the candidates; the pick is made among the candidates only (`cand_mask`, `procedure`); the draws of the statistics come from the categories of the matrix alone; the calibrated tables are column-wise. By test: `pipeline/tests/test_s3f_score_trueappend.py` (3 tests) runs the scorer twice on hand-made rows, with and without four extra TRUEfit arms (one exact, which would win every pick; one with no value on an item, which would drop the item from every context; two plain), through the function `analyse` and through the command line of the event, and compares bit for bit every candidate and reference row of the plain and calibrated tables, the procedures, the pick and the verdict: they are the same; the extra arms appear only as oracle rows of the tables, the one with a missing value not at all. Three deliberate defects of a copy of the scorer's path (the candidate mask lets the TRUEfit arms into the pick; an arm with no value on an item drops the item from the matrix; an arm that is not finite on the kept rows is added to the matrix) are all caught. `checks/mutants_s3f_readouts.json` records that 38 of 38 deliberate defects were caught (35 of the read-outs module and 3 of that copy of the scorer, by the file each defect changes), none missed and none undecided.

**The deviation: the scorer's command as it stands stops with a TypeError at its last step.** `python3 -m eval.s3f_score score ...` writes every plain table, every calibrated table, the height read-out and `stage2/fit_procedures.csv`, and then raises `TypeError: float() argument must be a string or a real number, not 'DataFrame'` before it writes `stage2/fit_verdict.json`: `main` serialises its result dictionary without the entries `tables` and `contexts`, but the entry `tables_calibrated` (a dictionary of data frames, already written as CSV files) stays in it (line 340 of `pipeline/eval/s3f_score.py`). The defect was found on synthetic rows before the event; no real row was involved. The scorer is frozen and was not edited. The event therefore ran through `eval.s3f_score_readouts score`, which calls the scorer's own `main(["score", ...])` unchanged, with the name `json` in the scorer's module namespace replaced for the duration of the call by a stand-in whose `dumps` drops the entries that are dictionaries of data frames and does nothing else; the verdict file then has the keys `vsil_ok`, `n_candidates`, `verdict` and `procedure_primary` (no `errors` key, since no context failed). **This is a deviation from "run the scorer's command as it stands", and is named as such.** The test `test_the_serialisation_stand_in_leaves_everything_else_of_the_scorers_main_as_it_is` (in `pipeline/tests/test_s3f_score_trueappend.py`) shows, on synthetic rows, that the plain `main` still raises and that every number of every file written is identical with and without the stand-in; a deliberate defect that makes the stand-in keep the frames is caught; if the scorer file is ever fixed, that test reports it (a deliberate tripwire). The worker chose this handling before the event, when the defect was found; it was accepted by the planner on 2026-12-07, about 00:05 CST, after the event had run (the event ran 2026-12-06 23:59 to 2026-12-07 00:00 CST). The acceptance came after the event, not before it. No committed file holds the time of the acceptance; it is from the planner's brief for this record, as corrected by the planner.

**The read-outs module and what its checks found.** `pipeline/eval/s3f_score_readouts.py` (commit b2706e58; the primary context throughout is GT masks, rung B, all 46 items, T0; modes `score`, `precheck` and `run`; 21 and 3 tests; the scorer, the candidates, the specifications, the row files and the library are only read) computes the three read-outs of A4.2 item 2 and the mechanical judgement of the planner's expectations; the rules of the judgement are in its code, written before the event, and are listed in section 2.1.9. Its truth-free preconditions were run before the event (`checks/readouts_a42_precheck_pre_event.json`, read without the true-volume column) and again inside part C (`stage2/readouts_a42/readouts_a42.json`, key `precheck`): the unguarded recomputation from the 276 cell files of run 2 reproduces all 16560 committed rows of E0i, R7 and R8 (5 compositions, 4 aggregates; the committed volumes are rounded to 16 decimals and the cells are not, so the agreement is to that rounding); the guard replaces 230 views of R7 and 207 views of R8 of the 3296 valid views of each (in 65 and 66 cells), the counts of stage 2e, and none of the replaced views lacks an E0i value. Of the 3306 views of the 276 cells, 10 are not valid by the rule of A4 item 4 (3 distinct meshes; all of them in scene s998076, category yeast bread; `stage2/fit_gates_run2.json`, key `validity`) and are in no fitted aggregate. In part C the guard run reproduced the 1156 rows of the scorer's own plain tables of the candidates' run to floating-point precision, no context failed, no guarded view lacked an E0i value, and the two groups hold 11 and 35 scenes.

### 2.1.2 The verdict of section 0.8

Sources: `stage2/fit_verdict.json`, `stage2/fit_procedures.csv`

**The verdict of the scorer is NULL.** On the 46 DEV foods (GT masks, rung B, all 46 items, T0, population all) the leave-one-category-out procedure of section 0.8 (the pick rule with its tolerance and the fewest changed constants, guards off) over the 18 candidates picked `R7|V_close|MED|w0.75` in all 21 folds (its pick on all items is the same arm). Its score is 7.61 [5.54, 13.08] against 6.97 for the owner's blend C1; the paired difference procedure minus blend is +0.64 [-4.29, 3.34] (`stage2/fit_verdict.json`). The interval includes 0: the procedure does not beat the blend with an interval that excludes 0, and it is not higher than the blend with an interval that excludes 0 either; the label of section 0.8 is NULL (`improves` false, `wrong_side` false). The bias condition holds: the signed medians of the pooled predictions are -1.06 under iphone_v2 and -2.89 under lidar_v3b (limit 3 % under both). The chain-mask condition holds: with the chain's masks the chosen arm's score minus C1's on the chain's masks is -0.27 (limit 1 point).

The verdict as `stage2/fit_verdict.json` states it (GT masks, rung B, all 46 items, T0; each row is one entry of the file, the last column names its keys):

| quantity | value | key in the file |
|---|---|---|
| label of section 0.8 | **NULL** | verdict/label |
| candidates scored | 18 | n_candidates |
| procedure's pick on all items | `R7/V_close/MED/w0.75` | verdict/chosen_on_gt |
| procedure's picks in the leave-one-category-out folds | `R7/V_close/MED/w0.75` in all 21 folds | procedure_primary/chosen_per_fold |
| procedure score [95 %] | 7.61 [5.54, 13.08] | procedure_primary/score, score_lo, score_hi |
| median error under iphone_v2 / lidar_v3b | 7.61 / 6.51 | procedure_primary/median |
| signed medians under iphone_v2 / lidar_v3b (bias condition; limit 3 % under both) | -1.06 / -2.89 | procedure_primary/signed |
| procedure score and the blend's score (C1) | 7.61 and 6.97 | verdict/score, verdict/c1_score |
| paired difference procedure minus blend [95 %] | +0.64 [-4.29, 3.34] | verdict/diff, diff_lo, diff_hi |
| improves (the interval excludes 0 on the improving side) | false | verdict/improves |
| wrong_side (the interval excludes 0 on the other side) | false | verdict/wrong_side |
| bias_ok | true | verdict/bias_ok |
| chain's masks: chosen arm's score [95 %]; C1's score; difference [95 %] (limit 1 point) | 7.81 [4.50, 14.65]; 8.07; -0.27 [-5.09, 2.48] | verdict/chain/score, score_lo, score_hi, ref_score, diff, diff_lo, diff_hi |
| chain_ok | true | verdict/chain_ok |
| improves_but_side_condition_failed | false | verdict/improves_but_side_condition_failed |
| in-sample choice and its score (a read-out, not the verdict) | `R7/V_close/MED/w0.75`, 7.61 | procedure_primary/insample_choice, insample_score |

The procedure was also run in every other context of the scorer (rung B and rung NP, GT masks and the chain's masks, all items and 20 mL and above, with and without the six flagged scenes) as a read-out: only the primary context carries a verdict, the others decide nothing. One row per context of `stage2/fit_procedures.csv` (the procedure's leave-one-category-out score and its paired difference to the blend of the same context; GT masks or the chain's masks as the first column says, T0):

| context (masks / rung / set / population) | items | folds | procedure score [95 %] | blend score (C1) | procedure minus blend [95 %] | signed ip / v3b | in-sample choice |
|---|---|---|---|---|---|---|---|
| gt / B / all46 / all | 46 | 21 | 7.61 [5.54, 13.08] | 6.97 | +0.64 [-4.29, 3.34] | -1.06 / -2.89 | `R7/V_close/MED/w0.75` |
| gt / B / all46 / ge20 | 37 | 18 | 6.43 [4.72, 8.21] | 5.85 | +0.58 [-3.45, 2.11] | -1.08 / -2.39 | `R7/V_close/MED/w0.75` |
| gt / B / without6 / all | 40 | 20 | 8.11 [5.67, 14.80] | 6.97 | +1.14 [-4.40, 4.12] | -1.31 / -4.97 | `R7/V_close/MED/w0.75` |
| gt / B / without6 / ge20 | 31 | 17 | 6.43 [5.18, 10.47] | 5.85 | +0.58 [-4.87, 3.16] | -2.05 / -3.01 | `R7/V_close/MED/w0.75` |
| gt / NP / all46 / all | 46 | 21 | 4.60 [2.96, 9.84] | 4.74 | -0.14 [-1.81, 2.99] | -0.51 / -0.51 | `R8/V_mesh/SIL/w0.75` |
| gt / NP / all46 / ge20 | 37 | 18 | 4.52 [1.87, 9.06] | 4.92 | -0.40 [-2.84, 2.50] | -0.61 / -0.61 | `R8/V_mesh/SIL/w0.75` |
| gt / NP / without6 / all | 40 | 20 | 4.60 [2.96, 10.88] | 4.84 | -0.24 [-2.76, 3.12] | -0.47 / -0.47 | `R8/V_mesh/SIL/w0.75` |
| gt / NP / without6 / ge20 | 31 | 17 | 8.04 [5.14, 11.92] | 4.93 | +3.12 [-1.44, 6.79] | -4.00 / -4.00 | `R8/V_mesh/SIL/w0.75` |
| sam / B / all46 / all | 46 | 21 | 10.45 [5.80, 15.09] | 8.07 | +2.38 [-3.79, 6.34] | -2.01 / -3.93 | `E0i/V_close/MED/w0.75` |
| sam / B / all46 / ge20 | 37 | 18 | 7.48 [5.01, 13.06] | 7.16 | +0.32 [-4.66, 4.64] | -3.87 / -4.21 | `R7/V_sil/MED/w0.75` |
| sam / B / without6 / all | 40 | 20 | 11.33 [7.38, 16.00] | 8.36 | +2.97 [-3.64, 7.46] | -2.77 / -1.72 | `R7/V_mesh/MED/w0.75` |
| sam / B / without6 / ge20 | 31 | 17 | 10.36 [5.56, 14.74] | 7.84 | +2.52 [-4.94, 7.78] | -3.22 / -4.21 | `R7/V_sil/MED/w0.75` |

### 2.1.3 The 18 candidates and the references

Sources: `stage2/fit_table_gt_B_all46_all.csv`, `stage2/fit_table_gt_B_all46_ge20.csv`, `stage2/fit_table_gt_B_without6_all.csv`, `stage2/fit_table_gt_B_without6_ge20.csv`, `stage2/fit_table_gt_NP_all46_all.csv`, `stage2/fit_table_gt_NP_all46_ge20.csv`, `stage2/fit_table_gt_NP_without6_all.csv`, `stage2/fit_table_gt_NP_without6_ge20.csv`, `stage2/fit_table_sam_B_all46_all.csv`, `stage2/fit_table_sam_B_all46_ge20.csv`, `stage2/fit_table_sam_B_without6_all.csv`, `stage2/fit_table_sam_B_without6_ge20.csv`

The tables below give, for each context, the 18 candidates of the rule in the file's order (the rows of kind `candidate`: nine pure arms and the same nine blended with plane closing at weight 0.75 on plane closing), then the references fixed in the layout of this section: plane closing C2, the owner's blend C1, the shipped gate R0, S_hid, S_ext and the oracle arms O_ext, O_hid1, O_hid2 (the oracle arms use the truth). The rows are the scorer's own, `kind` as the file states it. A reference that is not finite on every kept row of a matrix is absent from it; it is named and never filled in.

Table 2.1a, the primary context: GT masks, rung B, all 46 items, T0, population all (`stage2/fit_table_gt_B_all46_all.csv`; all 26 rows are present).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 9.62 [7.10, 14.97] | 16.38 [12.99, 20.50] | 16.38 [12.99, 20.50] | -8.14 / -16.38 | +8.72 [1.87, 14.92] | +9.41 [-0.73, 14.40] |
| E0i/V_close/MED/w0.75 | candidate | 8.54 [4.30, 12.44] | 9.49 [5.45, 11.73] | 9.49 [6.46, 12.44] | -2.96 / -5.26 | +1.83 [-1.75, 5.20] | +2.52 [-3.53, 5.00] |
| R7/V_close/MED | candidate | 7.75 [5.33, 12.11] | 10.87 [8.43, 15.69] | 10.87 [8.43, 15.69] | -4.99 / -10.23 | +3.21 [-2.44, 9.48] | +3.90 [-5.08, 9.07] |
| R7/V_close/MED/w0.75 | candidate | 7.61 [4.49, 13.08] | 6.51 [5.31, 9.53] | 7.61 [5.54, 13.08] | -1.06 / -2.89 | -0.05 [-2.78, 3.16] | +0.64 [-4.29, 3.34] |
| R7/V_mesh/MED | candidate | 9.33 [6.56, 11.86] | 12.49 [8.42, 20.18] | 12.49 [9.31, 20.18] | -4.43 / -4.99 | +4.82 [-2.00, 13.14] | +5.52 [-4.50, 12.97] |
| R7/V_mesh/MED/w0.75 | candidate | 8.45 [5.50, 12.53] | 6.44 [4.26, 8.06] | 8.45 [5.90, 12.69] | -2.29 / -0.37 | +0.78 [-2.60, 4.55] | +1.48 [-4.47, 4.50] |
| R7/V_mesh/SIL | candidate | 8.43 [6.47, 10.80] | 10.08 [7.26, 17.02] | 10.08 [8.42, 17.02] | -5.51 / -7.22 | +2.41 [-2.51, 10.02] | +3.11 [-4.95, 9.85] |
| R7/V_mesh/SIL/w0.75 | candidate | 8.22 [5.74, 14.32] | 6.27 [3.98, 7.16] | 8.22 [5.97, 14.32] | -1.62 / -1.71 | +0.55 [-2.58, 4.76] | +1.25 [-4.59, 4.48] |
| R7/V_sil/MED | candidate | 12.55 [10.01, 16.63] | 19.09 [15.54, 24.55] | 19.09 [15.54, 24.55] | -12.55 / -19.09 | +11.42 [5.28, 18.10] | +12.12 [3.86, 17.68] |
| R7/V_sil/MED/w0.75 | candidate | 7.83 [5.09, 13.55] | 8.08 [5.57, 10.68] | 8.08 [5.79, 13.55] | -3.93 / -5.07 | +0.41 [-2.94, 4.63] | +1.11 [-5.20, 5.41] |
| R8/V_close/MED | candidate | 8.20 [5.81, 12.98] | 10.69 [9.51, 14.52] | 10.69 [9.51, 14.56] | -3.91 / -10.24 | +3.02 [-1.18, 7.96] | +3.72 [-3.54, 7.38] |
| R8/V_close/MED/w0.75 | candidate | 7.79 [4.72, 13.47] | 6.05 [4.09, 9.86] | 7.79 [4.92, 13.47] | -0.79 / -3.02 | +0.12 [-2.03, 3.14] | +0.81 [-3.09, 3.26] |
| R8/V_mesh/MED | candidate | 10.54 [7.13, 12.63] | 13.40 [8.11, 16.06] | 13.40 [9.21, 16.06] | -5.53 / -6.50 | +5.74 [-0.64, 10.76] | +6.43 [-2.46, 9.89] |
| R8/V_mesh/MED/w0.75 | candidate | 8.56 [5.17, 12.47] | 6.46 [3.77, 8.85] | 8.56 [5.94, 12.47] | -1.34 / -1.23 | +0.89 [-1.85, 4.41] | +1.59 [-3.67, 4.13] |
| R8/V_mesh/SIL | candidate | 9.35 [6.65, 11.79] | 10.78 [8.51, 19.24] | 10.78 [8.68, 19.24] | -4.99 / -8.07 | +3.11 [-1.84, 10.97] | +3.80 [-3.65, 10.56] |
| R8/V_mesh/SIL/w0.75 | candidate | 7.78 [5.62, 12.54] | 5.89 [3.82, 7.76] | 7.78 [5.62, 12.54] | -1.52 / -2.15 | +0.12 [-2.26, 4.30] | +0.81 [-4.54, 4.11] |
| R8/V_sil/MED | candidate | 11.15 [8.83, 15.09] | 15.84 [11.64, 21.07] | 15.84 [11.64, 21.07] | -10.57 / -15.64 | +8.17 [2.49, 14.13] | +8.87 [0.88, 13.56] |
| R8/V_sil/MED/w0.75 | candidate | 8.58 [4.92, 12.20] | 7.33 [5.15, 9.67] | 8.58 [5.62, 12.20] | -3.68 / -4.31 | +0.91 [-2.36, 3.71] | +1.61 [-4.84, 3.76] |
| plane/stock | baseline | 7.67 [3.11, 12.10] | 5.83 [3.07, 8.94] | 7.67 [4.12, 12.10] | 0.65 / -0.12 | +0.00 [0.00, 0.00] | +0.70 [-3.27, 2.51] |
| blend/w0.75 | baseline | 6.97 [4.41, 14.82] | 6.04 [4.42, 9.85] | 6.97 [4.90, 14.82] | 3.59 / 2.29 | -0.70 [-2.51, 3.27] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 16.09 [10.70, 22.74] | 12.26 [10.39, 16.05] | 16.09 [10.92, 22.74] | 12.68 / 10.50 | +8.42 [3.52, 12.11] | +9.12 [4.37, 11.29] |
| S_hid | reference | 7.21 [3.91, 11.31] | 6.69 [4.83, 11.36] | 7.21 [5.89, 11.43] | 0.73 / -4.34 | -0.45 [-4.43, 4.47] | +0.24 [-6.37, 4.60] |
| S_ext | reference | 12.56 [5.46, 24.80] | 20.40 [9.96, 32.04] | 20.40 [10.02, 32.04] | -9.73 / -20.40 | +12.73 [1.98, 25.01] | +13.42 [1.95, 24.65] |
| O_ext | oracle | 12.75 [7.68, 16.52] | 19.79 [17.09, 31.25] | 19.79 [17.09, 31.25] | -12.75 / -19.79 | +12.12 [7.89, 23.60] | +12.81 [6.94, 23.83] |
| O_hid1 | oracle | 6.04 [4.53, 11.52] | 5.77 [4.06, 8.02] | 6.04 [4.82, 11.52] | 1.37 / -1.97 | -1.63 [-5.51, 3.10] | -0.93 [-8.00, 2.81] |
| O_hid2 | oracle | 1.25 [0.41, 2.40] | 2.49 [1.31, 3.78] | 2.49 [1.31, 3.78] | 0.02 / -0.38 | -5.18 [-9.84, -1.36] | -4.48 [-12.54, -2.10] |

Reading Table 2.1a (GT masks, rung B, all 46 items, T0; `stage2/fit_table_gt_B_all46_all.csv`). The owner's blend C1 scores 6.97 [4.90, 14.82], plane closing C2 7.67 [4.12, 12.10] and the shipped gate R0 16.09 [10.92, 22.74]. Against the blend (Table 2.1a), the interval of the paired difference lies wholly above 0 for 2 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 16 of the 18; a score below the blend (point estimate) for 0 of the 18. Wholly above 0: `R7|V_sil|MED` +12.12 [3.86, 17.68]; `R8|V_sil|MED` +8.87 [0.88, 13.56]. Against plane closing (Table 2.1a), the interval of the paired difference lies wholly above 0 for 3 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 15 of the 18; a score below plane closing (point estimate) for 1 of the 18. Wholly above 0: `E0i|V_close|MED` +8.72 [1.87, 14.92]; `R7|V_sil|MED` +11.42 [5.28, 18.10]; `R8|V_sil|MED` +8.17 [2.49, 14.13]. The nine pure candidates score between `R7|V_mesh|SIL` 10.08 [8.42, 17.02] and `R7|V_sil|MED` 19.09 [15.54, 24.55]; the nine blended candidates between `R7|V_close|MED|w0.75` 7.61 [5.54, 13.08] and `E0i|V_close|MED|w0.75` 9.49 [6.46, 12.44]. A score above the shipped gate (Table 2.1a): 2 of the 18 candidates (`E0i|V_close|MED` 16.38; `R7|V_sil|MED` 19.09).

Table 2.1b, GT masks, rung NP (exact poses, a read-out rung; section 2.0.3), all 46 items, T0 (a read-out; `stage2/fit_table_gt_NP_all46_all.csv`; all 26 rows are present).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 9.65 [8.89, 11.76] | 9.65 [8.89, 11.76] | 9.65 [8.89, 11.76] | -9.05 / -9.05 | +3.99 [0.51, 7.89] | +4.91 [-0.20, 7.72] |
| E0i/V_close/MED/w0.75 | candidate | 5.79 [3.31, 10.94] | 5.79 [3.31, 10.94] | 5.79 [3.31, 10.94] | -2.19 / -2.19 | +0.14 [-2.41, 3.01] | +1.05 [-1.49, 3.75] |
| R7/V_close/MED | candidate | 6.29 [4.54, 9.55] | 6.29 [4.54, 9.55] | 6.29 [4.54, 9.55] | -4.79 / -4.79 | +0.64 [-2.93, 4.13] | +1.55 [-2.76, 4.52] |
| R7/V_close/MED/w0.75 | candidate | 5.37 [3.63, 8.09] | 5.37 [3.63, 8.09] | 5.37 [3.63, 8.09] | -1.18 / -1.18 | -0.28 [-2.67, 1.92] | +0.63 [-2.23, 2.48] |
| R7/V_mesh/MED | candidate | 7.22 [6.24, 11.18] | 7.22 [6.24, 11.18] | 7.22 [6.24, 11.18] | -2.57 / -2.57 | +1.56 [-1.51, 6.75] | +2.47 [-1.77, 6.92] |
| R7/V_mesh/MED/w0.75 | candidate | 5.17 [3.49, 10.06] | 5.17 [3.49, 10.06] | 5.17 [3.49, 10.06] | -0.12 / -0.12 | -0.49 [-2.23, 3.15] | +0.42 [-1.22, 3.71] |
| R7/V_mesh/SIL | candidate | 5.96 [4.58, 9.23] | 5.96 [4.58, 9.23] | 5.96 [4.58, 9.23] | -3.85 / -3.85 | +0.30 [-3.42, 3.82] | +1.22 [-3.99, 4.54] |
| R7/V_mesh/SIL/w0.75 | candidate | 5.21 [3.28, 8.79] | 5.21 [3.28, 8.79] | 5.21 [3.28, 8.79] | -0.53 / -0.53 | -0.44 [-2.42, 2.56] | +0.47 [-2.33, 2.77] |
| R7/V_sil/MED | candidate | 11.65 [8.27, 15.20] | 11.65 [8.27, 15.20] | 11.65 [8.27, 15.20] | -11.53 / -11.53 | +6.00 [1.02, 10.57] | +6.91 [1.64, 10.68] |
| R7/V_sil/MED/w0.75 | candidate | 5.34 [3.90, 9.59] | 5.34 [3.90, 9.59] | 5.34 [3.90, 9.59] | -2.29 / -2.29 | -0.32 [-3.04, 2.26] | +0.59 [-2.27, 3.52] |
| R8/V_close/MED | candidate | 6.16 [4.02, 7.88] | 6.16 [4.02, 7.88] | 6.16 [4.02, 7.88] | -2.99 / -2.99 | +0.51 [-3.48, 3.32] | +1.42 [-3.40, 3.61] |
| R8/V_close/MED/w0.75 | candidate | 4.79 [3.30, 8.25] | 4.79 [3.30, 8.25] | 4.79 [3.30, 8.25] | -0.24 / -0.24 | -0.87 [-2.56, 1.21] | +0.05 [-2.01, 2.27] |
| R8/V_mesh/MED | candidate | 7.48 [5.67, 8.28] | 7.48 [5.67, 8.28] | 7.48 [5.67, 8.28] | -2.13 / -2.13 | +1.83 [-1.71, 4.45] | +2.74 [-2.06, 4.65] |
| R8/V_mesh/MED/w0.75 | candidate | 4.89 [3.71, 8.37] | 4.89 [3.71, 8.37] | 4.89 [3.71, 8.37] | -0.52 / -0.52 | -0.77 [-2.71, 1.55] | +0.14 [-2.02, 2.47] |
| R8/V_mesh/SIL | candidate | 6.59 [4.08, 8.17] | 6.59 [4.08, 8.17] | 6.59 [4.08, 8.17] | -2.22 / -2.22 | +0.93 [-2.61, 2.96] | +1.85 [-2.39, 3.48] |
| R8/V_mesh/SIL/w0.75 | candidate | 4.27 [2.44, 9.06] | 4.27 [2.44, 9.06] | 4.27 [2.44, 9.06] | -0.51 / -0.51 | -1.39 [-3.01, 0.69] | -0.47 [-2.28, 2.49] |
| R8/V_sil/MED | candidate | 9.33 [7.26, 12.51] | 9.33 [7.26, 12.51] | 9.33 [7.26, 12.51] | -8.51 / -8.51 | +3.67 [-0.86, 8.05] | +4.58 [-1.06, 8.13] |
| R8/V_sil/MED/w0.75 | candidate | 5.23 [3.42, 8.57] | 5.23 [3.42, 8.57] | 5.23 [3.42, 8.57] | -1.48 / -1.48 | -0.43 [-2.60, 1.77] | +0.48 [-2.11, 2.38] |
| plane/stock | baseline | 5.66 [3.31, 8.78] | 5.66 [3.31, 8.78] | 5.66 [3.31, 8.78] | 0.42 / 0.42 | +0.00 [0.00, 0.00] | +0.91 [-1.28, 2.58] |
| blend/w0.75 | baseline | 4.74 [2.88, 9.49] | 4.74 [2.88, 9.49] | 4.74 [2.88, 9.49] | 2.75 / 2.75 | -0.91 [-2.58, 1.28] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 9.43 [6.70, 17.39] | 9.43 [6.70, 17.39] | 9.43 [6.70, 17.39] | 9.22 / 9.22 | +3.77 [0.01, 8.61] | +4.68 [1.75, 7.86] |
| S_hid | reference | 6.27 [4.45, 8.76] | 6.27 [4.45, 8.76] | 6.27 [4.45, 8.76] | -0.63 / -0.63 | +0.62 [-2.59, 4.56] | +1.53 [-2.79, 4.56] |
| S_ext | reference | 10.88 [6.44, 21.71] | 10.88 [6.44, 21.71] | 10.88 [6.44, 21.71] | -8.79 / -8.79 | +5.23 [-0.35, 16.42] | +6.14 [0.45, 17.38] |
| O_ext | oracle | 9.98 [7.99, 13.95] | 9.98 [7.99, 13.95] | 9.98 [7.99, 13.95] | -9.98 / -9.98 | +4.33 [1.32, 8.04] | +5.24 [1.40, 8.86] |
| O_hid1 | oracle | 2.45 [1.78, 4.21] | 2.45 [1.78, 4.21] | 2.45 [1.78, 4.21] | -0.97 / -0.97 | -3.21 [-6.66, 0.09] | -2.30 [-7.44, 0.26] |
| O_hid2 | oracle | 0.68 [0.44, 1.42] | 0.68 [0.44, 1.42] | 0.68 [0.44, 1.42] | 0.19 / 0.19 | -4.98 [-8.29, -2.11] | -4.06 [-9.06, -1.97] |

Reading Table 2.1b (GT masks, rung NP, all 46 items, T0; `stage2/fit_table_gt_NP_all46_all.csv`). The owner's blend C1 scores 4.74 [2.88, 9.49], plane closing C2 5.66 [3.31, 8.78] and the shipped gate R0 9.43 [6.70, 17.39]. Against the blend (Table 2.1b), the interval of the paired difference lies wholly above 0 for 1 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 17 of the 18; a score below the blend (point estimate) for 1 of the 18. Wholly above 0: `R7|V_sil|MED` +6.91 [1.64, 10.68]. Against plane closing (Table 2.1b), the interval of the paired difference lies wholly above 0 for 2 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 16 of the 18; a score below plane closing (point estimate) for 8 of the 18. Wholly above 0: `E0i|V_close|MED` +3.99 [0.51, 7.89]; `R7|V_sil|MED` +6.00 [1.02, 10.57]. The nine pure candidates score between `R7|V_mesh|SIL` 5.96 [4.58, 9.23] and `R7|V_sil|MED` 11.65 [8.27, 15.20]; the nine blended candidates between `R8|V_mesh|SIL|w0.75` 4.27 [2.44, 9.06] and `E0i|V_close|MED|w0.75` 5.79 [3.31, 10.94]. A score above the shipped gate (Table 2.1b): 2 of the 18 candidates (`E0i|V_close|MED` 9.65; `R7|V_sil|MED` 11.65).

Table 2.1c, the chain's masks (SAM masks), rung B, all 46 items, T0 (a read-out; `stage2/fit_table_sam_B_all46_all.csv`; the rows `O_hid1`, `O_hid2` are absent from this matrix (not finite on every kept row) and are not filled in).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 10.09 [8.14, 11.81] | 17.12 [11.26, 19.09] | 17.12 [11.26, 19.09] | -8.61 / -16.74 | +9.22 [0.98, 13.81] | +9.05 [0.94, 12.68] |
| E0i/V_close/MED/w0.75 | candidate | 7.40 [4.52, 12.56] | 6.80 [5.43, 11.05] | 7.40 [5.44, 12.56] | -3.03 / -4.65 | -0.49 [-3.13, 3.32] | -0.67 [-4.92, 3.57] |
| R7/V_close/MED | candidate | 8.59 [6.11, 11.36] | 9.98 [8.04, 16.17] | 9.98 [8.11, 16.17] | -5.19 / -9.13 | +2.08 [-3.40, 8.57] | +1.91 [-5.34, 7.80] |
| R7/V_close/MED/w0.75 | candidate | 7.81 [4.28, 14.65] | 4.99 [3.99, 7.18] | 7.81 [4.50, 14.65] | -1.50 / -2.81 | -0.09 [-3.37, 2.49] | -0.27 [-5.09, 2.48] |
| R7/V_mesh/MED | candidate | 8.21 [5.46, 10.94] | 11.57 [6.56, 21.81] | 11.57 [6.82, 21.81] | -4.80 / -6.51 | +3.67 [-3.70, 12.69] | +3.49 [-5.82, 11.61] |
| R7/V_mesh/MED/w0.75 | candidate | 8.00 [4.84, 11.99] | 6.36 [4.23, 9.78] | 8.00 [5.32, 11.99] | -1.67 / 0.58 | +0.10 [-4.08, 3.98] | -0.07 [-5.72, 3.79] |
| R7/V_mesh/SIL | candidate | 7.61 [4.95, 11.08] | 10.10 [6.51, 18.47] | 10.10 [7.26, 18.47] | -4.85 / -6.75 | +2.20 [-3.70, 11.17] | +2.03 [-5.72, 10.82] |
| R7/V_mesh/SIL/w0.75 | candidate | 8.69 [5.20, 12.55] | 6.45 [3.96, 9.27] | 8.69 [5.36, 12.55] | -2.20 / -0.43 | +0.79 [-3.46, 3.46] | +0.61 [-5.84, 3.47] |
| R7/V_sil/MED | candidate | 14.16 [11.67, 16.55] | 20.28 [15.37, 26.75] | 20.28 [15.37, 26.75] | -14.16 / -20.28 | +12.38 [6.24, 18.93] | +12.21 [4.67, 18.16] |
| R7/V_sil/MED/w0.75 | candidate | 7.69 [4.76, 14.74] | 6.29 [5.01, 9.04] | 7.69 [5.37, 14.74] | -4.37 / -4.75 | -0.21 [-4.76, 5.12] | -0.39 [-6.56, 5.27] |
| R8/V_close/MED | candidate | 8.74 [5.73, 13.94] | 9.52 [7.39, 15.27] | 9.52 [7.66, 15.27] | -2.03 / -8.27 | +1.63 [-3.11, 7.49] | +1.45 [-4.55, 6.70] |
| R8/V_close/MED/w0.75 | candidate | 8.82 [5.24, 14.18] | 4.49 [3.88, 9.23] | 8.82 [5.24, 14.18] | -1.43 / -1.88 | +0.92 [-2.14, 2.99] | +0.74 [-4.00, 2.80] |
| R8/V_mesh/MED | candidate | 10.72 [6.23, 13.93] | 10.81 [9.57, 17.11] | 10.81 [10.11, 17.11] | -4.25 / -7.36 | +2.92 [-1.90, 8.86] | +2.74 [-3.92, 8.23] |
| R8/V_mesh/MED/w0.75 | candidate | 9.71 [6.17, 13.04] | 5.97 [4.12, 9.60] | 9.71 [6.17, 13.04] | -1.58 / -0.57 | +1.81 [-2.14, 5.20] | +1.64 [-4.03, 4.88] |
| R8/V_mesh/SIL | candidate | 8.02 [6.16, 10.68] | 9.73 [7.84, 14.49] | 9.73 [7.84, 14.49] | -4.70 / -7.49 | +1.83 [-3.78, 7.85] | +1.65 [-5.20, 7.14] |
| R8/V_mesh/SIL/w0.75 | candidate | 8.24 [4.70, 11.94] | 4.93 [3.87, 8.39] | 8.24 [4.81, 11.94] | -1.77 / -1.17 | +0.35 [-2.39, 3.06] | +0.17 [-4.56, 2.96] |
| R8/V_sil/MED | candidate | 10.53 [8.64, 13.70] | 16.06 [11.93, 21.94] | 16.06 [11.93, 21.94] | -10.53 / -16.06 | +8.17 [1.79, 13.28] | +7.99 [0.28, 12.26] |
| R8/V_sil/MED/w0.75 | candidate | 8.55 [5.06, 13.76] | 6.40 [4.93, 9.59] | 8.55 [5.40, 13.76] | -3.97 / -3.88 | +0.65 [-3.41, 4.58] | +0.47 [-5.81, 4.75] |
| plane/stock | baseline | 7.90 [3.55, 13.41] | 5.59 [3.30, 11.83] | 7.90 [3.77, 13.41] | -0.17 / 0.43 | +0.00 [0.00, 0.00] | -0.18 [-3.66, 2.46] |
| blend/w0.75 | baseline | 8.07 [5.21, 15.38] | 5.67 [4.85, 9.29] | 8.07 [5.36, 15.38] | 2.99 / 3.17 | +0.18 [-2.46, 3.66] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 18.22 [10.87, 23.90] | 13.59 [10.41, 18.76] | 18.22 [11.16, 23.90] | 12.55 / 10.39 | +10.32 [3.15, 14.35] | +10.15 [4.11, 12.83] |
| S_hid | reference | 8.74 [6.45, 12.57] | 7.56 [6.92, 10.68] | 8.74 [6.99, 12.57] | 1.34 / -5.25 | +0.84 [-4.39, 6.05] | +0.67 [-6.04, 5.53] |
| S_ext | reference | 12.26 [6.53, 21.65] | 19.94 [11.38, 29.98] | 19.94 [11.88, 29.98] | -9.95 / -19.94 | +12.04 [2.07, 23.57] | +11.87 [2.48, 23.06] |
| O_ext | oracle | 13.75 [8.85, 16.59] | 20.35 [16.68, 31.30] | 20.35 [16.68, 31.30] | -13.75 / -20.35 | +12.45 [6.39, 23.32] | +12.28 [5.74, 23.30] |

Reading Table 2.1c (the chain's masks, rung B, all 46 items, T0; `stage2/fit_table_sam_B_all46_all.csv`). The owner's blend C1 scores 8.07 [5.36, 15.38], plane closing C2 7.90 [3.77, 13.41] and the shipped gate R0 18.22 [11.16, 23.90]. Against the blend (Table 2.1c), the interval of the paired difference lies wholly above 0 for 3 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 15 of the 18; a score below the blend (point estimate) for 4 of the 18. Wholly above 0: `E0i|V_close|MED` +9.05 [0.94, 12.68]; `R7|V_sil|MED` +12.21 [4.67, 18.16]; `R8|V_sil|MED` +7.99 [0.28, 12.26]. Against plane closing (Table 2.1c), the interval of the paired difference lies wholly above 0 for 3 of the 18 candidates, wholly below 0 for 0 of the 18 and includes 0 for 15 of the 18; a score below plane closing (point estimate) for 3 of the 18. Wholly above 0: `E0i|V_close|MED` +9.22 [0.98, 13.81]; `R7|V_sil|MED` +12.38 [6.24, 18.93]; `R8|V_sil|MED` +8.17 [1.79, 13.28]. The nine pure candidates score between `R8|V_close|MED` 9.52 [7.66, 15.27] and `R7|V_sil|MED` 20.28 [15.37, 26.75]; the nine blended candidates between `E0i|V_close|MED|w0.75` 7.40 [5.44, 12.56] and `R8|V_mesh|MED|w0.75` 9.71 [6.17, 13.04]. A score above the shipped gate (Table 2.1c): 1 of the 18 candidates (`R7|V_sil|MED` 20.28).

The same rows in the three other populations and sets of each context. The item counts are in the `items` column of `stage2/fit_procedures.csv`: 37 items of 20 mL and above, 40 items without the six flagged scenes of the earlier track (the rows whose `flagged` mark is set), and 31 items for both. Tables 2.1d to 2.1f give the score [95 %] and the paired difference to the blend of each row; a row is one row of the file of its population and set, named in the caption.

Table 2.1d, GT masks, rung B, T0, the three other populations and sets (items of 20 mL and above, without the six flagged scenes, and both; `stage2/fit_table_gt_B_all46_ge20.csv`, `stage2/fit_table_gt_B_without6_all.csv`, `stage2/fit_table_gt_B_without6_ge20.csv`; all 26 rows are present).

| population / set | config | score [95 %] | score minus blend [95 %] |
|---|---|---|---|
| 20 mL and above | E0i/V_close/MED | 14.13 [11.61, 20.30] | +8.28 [3.07, 14.68] |
| 20 mL and above | E0i/V_close/MED/w0.75 | 8.39 [5.07, 10.96] | +2.54 [-2.74, 4.63] |
| 20 mL and above | R7/V_close/MED | 10.86 [8.32, 15.51] | +5.01 [-1.21, 9.97] |
| 20 mL and above | R7/V_close/MED/w0.75 | 6.43 [4.72, 8.21] | +0.58 [-3.45, 2.11] |
| 20 mL and above | R7/V_mesh/MED | 11.50 [7.94, 16.83] | +5.65 [-1.32, 11.61] |
| 20 mL and above | R7/V_mesh/MED/w0.75 | 7.86 [5.18, 10.89] | +2.01 [-2.22, 3.78] |
| 20 mL and above | R7/V_mesh/SIL | 9.44 [8.03, 13.53] | +3.59 [-1.39, 8.09] |
| 20 mL and above | R7/V_mesh/SIL/w0.75 | 7.86 [5.24, 10.61] | +2.01 [-2.48, 4.63] |
| 20 mL and above | R7/V_sil/MED | 18.11 [11.47, 21.67] | +12.26 [4.28, 16.00] |
| 20 mL and above | R7/V_sil/MED/w0.75 | 6.96 [5.04, 12.27] | +1.11 [-3.64, 4.35] |
| 20 mL and above | R8/V_close/MED | 10.61 [8.61, 13.21] | +4.76 [-0.20, 7.54] |
| 20 mL and above | R8/V_close/MED/w0.75 | 6.59 [4.65, 9.72] | +0.74 [-3.07, 2.33] |
| 20 mL and above | R8/V_mesh/MED | 10.26 [8.49, 14.94] | +4.41 [0.17, 9.79] |
| 20 mL and above | R8/V_mesh/MED/w0.75 | 7.69 [5.17, 11.81] | +1.84 [-1.41, 4.41] |
| 20 mL and above | R8/V_mesh/SIL | 9.40 [8.59, 15.28] | +3.54 [0.06, 8.57] |
| 20 mL and above | R8/V_mesh/SIL/w0.75 | 7.50 [5.62, 11.32] | +1.65 [-2.10, 4.51] |
| 20 mL and above | R8/V_sil/MED | 13.65 [10.81, 18.38] | +7.80 [1.14, 12.21] |
| 20 mL and above | R8/V_sil/MED/w0.75 | 8.15 [4.82, 11.00] | +2.29 [-2.48, 4.06] |
| 20 mL and above | plane/stock | 5.90 [3.11, 11.16] | +0.05 [-2.63, 2.32] |
| 20 mL and above | blend/w0.75 | 5.85 [4.42, 10.63] | +0.00 [0.00, 0.00] |
| 20 mL and above | stock/stock | 12.92 [10.48, 19.11] | +7.07 [4.59, 11.77] |
| 20 mL and above | S_hid | 6.26 [4.52, 10.84] | +0.41 [-4.53, 4.80] |
| 20 mL and above | S_ext | 18.14 [8.15, 27.15] | +12.29 [-0.31, 21.86] |
| 20 mL and above | O_ext | 19.00 [15.44, 25.11] | +13.15 [8.05, 19.08] |
| 20 mL and above | O_hid1 | 5.21 [4.06, 8.00] | -0.64 [-5.28, 1.90] |
| 20 mL and above | O_hid2 | 1.92 [0.76, 3.23] | -3.93 [-9.71, -1.85] |
| without the six flagged scenes | E0i/V_close/MED | 16.72 [13.26, 22.11] | +9.75 [-1.49, 15.32] |
| without the six flagged scenes | E0i/V_close/MED/w0.75 | 9.49 [6.69, 13.24] | +2.52 [-3.96, 5.28] |
| without the six flagged scenes | R7/V_close/MED | 11.62 [8.43, 16.47] | +4.65 [-5.46, 10.56] |
| without the six flagged scenes | R7/V_close/MED/w0.75 | 8.11 [5.67, 14.80] | +1.14 [-4.40, 4.12] |
| without the six flagged scenes | R7/V_mesh/MED | 15.05 [9.42, 21.94] | +8.08 [-4.58, 15.08] |
| without the six flagged scenes | R7/V_mesh/MED/w0.75 | 8.77 [6.14, 13.65] | +1.80 [-5.41, 4.90] |
| without the six flagged scenes | R7/V_mesh/SIL | 10.66 [8.65, 17.93] | +3.69 [-5.96, 11.57] |
| without the six flagged scenes | R7/V_mesh/SIL/w0.75 | 9.62 [5.97, 14.54] | +2.65 [-5.23, 5.14] |
| without the six flagged scenes | R7/V_sil/MED | 20.42 [15.91, 26.43] | +13.45 [2.58, 18.85] |
| without the six flagged scenes | R7/V_sil/MED/w0.75 | 8.69 [6.65, 13.78] | +1.72 [-5.69, 5.81] |
| without the six flagged scenes | R8/V_close/MED | 11.51 [9.51, 15.33] | +4.54 [-4.01, 8.57] |
| without the six flagged scenes | R8/V_close/MED/w0.75 | 8.72 [5.37, 15.03] | +1.75 [-3.17, 4.12] |
| without the six flagged scenes | R8/V_mesh/MED | 14.40 [10.05, 17.74] | +7.43 [-3.10, 10.94] |
| without the six flagged scenes | R8/V_mesh/MED/w0.75 | 9.37 [6.47, 14.15] | +2.40 [-3.90, 5.22] |
| without the six flagged scenes | R8/V_mesh/SIL | 10.94 [8.98, 20.87] | +3.97 [-5.03, 12.77] |
| without the six flagged scenes | R8/V_mesh/SIL/w0.75 | 9.41 [6.45, 13.51] | +2.44 [-4.54, 4.88] |
| without the six flagged scenes | R8/V_sil/MED | 17.84 [12.44, 22.32] | +10.87 [-0.02, 15.06] |
| without the six flagged scenes | R8/V_sil/MED/w0.75 | 9.12 [6.54, 12.76] | +2.15 [-5.34, 4.50] |
| without the six flagged scenes | plane/stock | 8.12 [4.14, 13.74] | +1.15 [-3.27, 3.36] |
| without the six flagged scenes | blend/w0.75 | 6.97 [4.49, 16.10] | +0.00 [0.00, 0.00] |
| without the six flagged scenes | stock/stock | 16.09 [10.53, 23.49] | +9.12 [3.62, 11.26] |
| without the six flagged scenes | S_hid | 7.57 [5.44, 11.31] | +0.60 [-7.52, 4.62] |
| without the six flagged scenes | S_ext | 22.27 [11.89, 34.63] | +15.30 [2.07, 27.19] |
| without the six flagged scenes | O_ext | 20.82 [17.38, 31.25] | +13.84 [6.22, 24.25] |
| without the six flagged scenes | O_hid1 | 5.42 [4.24, 7.13] | -1.56 [-9.81, 0.78] |
| without the six flagged scenes | O_hid2 | 1.82 [0.82, 3.49] | -5.15 [-14.18, -2.37] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED | 16.09 [11.68, 20.30] | +10.24 [1.28, 16.03] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED/w0.75 | 8.39 [5.09, 11.03] | +2.54 [-4.27, 5.24] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED | 10.89 [8.32, 16.18] | +5.04 [-3.17, 11.53] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED/w0.75 | 6.43 [5.18, 10.47] | +0.58 [-4.87, 3.16] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED | 12.14 [9.31, 17.82] | +6.29 [-2.70, 13.09] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED/w0.75 | 8.07 [5.50, 11.40] | +2.22 [-3.98, 4.65] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL | 9.52 [8.20, 13.67] | +3.67 [-4.27, 8.96] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL/w0.75 | 8.29 [5.46, 10.66] | +2.43 [-3.94, 5.58] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED | 18.68 [12.22, 21.67] | +12.83 [3.90, 17.05] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED/w0.75 | 7.46 [5.27, 12.86] | +1.61 [-5.08, 5.83] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED | 11.29 [8.35, 14.38] | +5.44 [-2.11, 8.88] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED/w0.75 | 7.19 [4.72, 11.30] | +1.34 [-3.64, 3.29] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED | 11.06 [9.21, 16.10] | +5.21 [-0.48, 11.20] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED/w0.75 | 9.24 [5.41, 12.47] | +3.38 [-2.23, 5.66] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL | 9.95 [8.88, 15.63] | +4.09 [-1.99, 9.56] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL/w0.75 | 9.16 [6.29, 12.47] | +3.30 [-3.06, 5.59] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED | 14.52 [11.01, 18.85] | +8.67 [0.31, 13.76] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED/w0.75 | 9.01 [5.15, 11.88] | +3.16 [-4.01, 5.23] |
| without the six flagged scenes, 20 mL and above | plane/stock | 5.90 [3.04, 12.10] | +0.05 [-2.65, 3.57] |
| without the six flagged scenes, 20 mL and above | blend/w0.75 | 5.85 [4.18, 14.21] | +0.00 [0.00, 0.00] |
| without the six flagged scenes, 20 mL and above | stock/stock | 12.56 [10.07, 19.83] | +6.71 [3.86, 11.77] |
| without the six flagged scenes, 20 mL and above | S_hid | 6.68 [4.29, 10.84] | +0.83 [-6.34, 4.99] |
| without the six flagged scenes, 20 mL and above | S_ext | 19.91 [9.37, 27.15] | +14.06 [-0.61, 22.73] |
| without the six flagged scenes, 20 mL and above | O_ext | 19.20 [17.09, 25.35] | +13.35 [7.75, 19.83] |
| without the six flagged scenes, 20 mL and above | O_hid1 | 4.61 [3.55, 6.16] | -1.25 [-8.72, 0.65] |
| without the six flagged scenes, 20 mL and above | O_hid2 | 1.27 [0.51, 2.50] | -4.58 [-13.09, -2.01] |

Table 2.1e, GT masks, rung NP, T0, the three other populations and sets (items of 20 mL and above, without the six flagged scenes, and both; `stage2/fit_table_gt_NP_all46_ge20.csv`, `stage2/fit_table_gt_NP_without6_all.csv`, `stage2/fit_table_gt_NP_without6_ge20.csv`; all 26 rows are present).

| population / set | config | score [95 %] | score minus blend [95 %] |
|---|---|---|---|
| 20 mL and above | E0i/V_close/MED | 9.83 [7.66, 11.83] | +4.91 [-0.52, 7.75] |
| 20 mL and above | E0i/V_close/MED/w0.75 | 6.26 [3.55, 10.94] | +1.34 [-1.93, 4.22] |
| 20 mL and above | R7/V_close/MED | 6.74 [4.54, 9.18] | +1.82 [-3.65, 4.65] |
| 20 mL and above | R7/V_close/MED/w0.75 | 5.44 [3.71, 9.24] | +0.51 [-3.04, 3.04] |
| 20 mL and above | R7/V_mesh/MED | 7.27 [6.24, 11.39] | +2.35 [-2.22, 6.67] |
| 20 mL and above | R7/V_mesh/MED/w0.75 | 6.49 [3.49, 10.29] | +1.56 [-1.56, 4.12] |
| 20 mL and above | R7/V_mesh/SIL | 5.67 [4.29, 10.00] | +0.75 [-4.39, 4.49] |
| 20 mL and above | R7/V_mesh/SIL/w0.75 | 6.23 [3.28, 8.79] | +1.31 [-2.64, 3.15] |
| 20 mL and above | R7/V_sil/MED | 11.50 [8.20, 14.61] | +6.58 [1.24, 10.28] |
| 20 mL and above | R7/V_sil/MED/w0.75 | 5.40 [4.01, 9.59] | +0.48 [-3.24, 4.10] |
| 20 mL and above | R8/V_close/MED | 6.23 [2.82, 7.88] | +1.30 [-4.20, 3.84] |
| 20 mL and above | R8/V_close/MED/w0.75 | 5.46 [3.30, 8.74] | +0.54 [-2.30, 2.58] |
| 20 mL and above | R8/V_mesh/MED | 7.76 [5.75, 10.94] | +2.83 [-1.72, 5.41] |
| 20 mL and above | R8/V_mesh/MED/w0.75 | 5.17 [3.71, 8.37] | +0.25 [-2.48, 2.72] |
| 20 mL and above | R8/V_mesh/SIL | 6.79 [4.22, 9.41] | +1.87 [-1.87, 3.92] |
| 20 mL and above | R8/V_mesh/SIL/w0.75 | 4.52 [1.87, 9.06] | -0.40 [-2.84, 2.50] |
| 20 mL and above | R8/V_sil/MED | 9.26 [7.26, 11.96] | +4.34 [-1.46, 7.33] |
| 20 mL and above | R8/V_sil/MED/w0.75 | 5.54 [4.07, 9.03] | +0.62 [-2.71, 2.93] |
| 20 mL and above | plane/stock | 5.12 [2.73, 8.78] | +0.20 [-1.86, 2.14] |
| 20 mL and above | blend/w0.75 | 4.92 [2.88, 9.49] | +0.00 [0.00, 0.00] |
| 20 mL and above | stock/stock | 10.92 [6.97, 18.79] | +6.00 [1.78, 12.28] |
| 20 mL and above | S_hid | 6.53 [4.20, 8.98] | +1.61 [-2.97, 5.01] |
| 20 mL and above | S_ext | 10.06 [5.32, 12.92] | +5.14 [-0.88, 8.15] |
| 20 mL and above | O_ext | 9.23 [6.69, 12.72] | +4.31 [0.49, 6.93] |
| 20 mL and above | O_hid1 | 2.33 [1.68, 2.75] | -2.59 [-7.76, -0.55] |
| 20 mL and above | O_hid2 | 0.62 [0.25, 1.75] | -4.30 [-9.24, -2.20] |
| without the six flagged scenes | E0i/V_close/MED | 10.13 [8.97, 12.12] | +5.28 [-1.81, 8.06] |
| without the six flagged scenes | E0i/V_close/MED/w0.75 | 6.05 [3.29, 10.99] | +1.20 [-3.23, 5.27] |
| without the six flagged scenes | R7/V_close/MED | 6.29 [4.63, 10.00] | +1.45 [-4.55, 4.99] |
| without the six flagged scenes | R7/V_close/MED/w0.75 | 5.46 [4.22, 10.52] | +0.62 [-4.06, 3.14] |
| without the six flagged scenes | R7/V_mesh/MED | 8.63 [6.24, 11.39] | +3.78 [-3.22, 7.25] |
| without the six flagged scenes | R7/V_mesh/MED/w0.75 | 6.63 [3.49, 11.84] | +1.79 [-2.09, 4.28] |
| without the six flagged scenes | R7/V_mesh/SIL | 5.96 [4.29, 9.54] | +1.11 [-5.82, 4.56] |
| without the six flagged scenes | R7/V_mesh/SIL/w0.75 | 6.48 [3.47, 9.78] | +1.63 [-3.59, 3.72] |
| without the six flagged scenes | R7/V_sil/MED | 12.10 [8.34, 15.71] | +7.25 [0.22, 10.99] |
| without the six flagged scenes | R7/V_sil/MED/w0.75 | 5.72 [3.95, 9.74] | +0.88 [-3.95, 4.24] |
| without the six flagged scenes | R8/V_close/MED | 6.60 [4.39, 9.93] | +1.75 [-4.79, 4.39] |
| without the six flagged scenes | R8/V_close/MED/w0.75 | 5.48 [3.38, 10.64] | +0.63 [-3.03, 3.09] |
| without the six flagged scenes | R8/V_mesh/MED | 7.88 [6.87, 10.18] | +3.03 [-2.86, 5.11] |
| without the six flagged scenes | R8/V_mesh/MED/w0.75 | 5.30 [4.26, 9.72] | +0.46 [-2.88, 2.90] |
| without the six flagged scenes | R8/V_mesh/SIL | 6.98 [4.15, 8.65] | +2.14 [-3.51, 3.73] |
| without the six flagged scenes | R8/V_mesh/SIL/w0.75 | 4.60 [2.96, 10.88] | -0.24 [-2.76, 3.12] |
| without the six flagged scenes | R8/V_sil/MED | 9.59 [7.79, 12.58] | +4.74 [-2.58, 8.56] |
| without the six flagged scenes | R8/V_sil/MED/w0.75 | 5.40 [3.82, 10.67] | +0.55 [-3.89, 3.64] |
| without the six flagged scenes | plane/stock | 6.81 [3.31, 10.95] | +1.96 [-1.61, 2.73] |
| without the six flagged scenes | blend/w0.75 | 4.84 [3.48, 11.28] | +0.00 [0.00, 0.00] |
| without the six flagged scenes | stock/stock | 9.29 [6.64, 18.79] | +4.45 [0.27, 7.93] |
| without the six flagged scenes | S_hid | 6.27 [4.45, 8.70] | +1.43 [-5.01, 4.29] |
| without the six flagged scenes | S_ext | 12.08 [8.37, 27.54] | +7.23 [-0.42, 22.69] |
| without the six flagged scenes | O_ext | 10.48 [8.18, 14.42] | +5.63 [0.11, 9.00] |
| without the six flagged scenes | O_hid1 | 2.22 [1.62, 3.28] | -2.62 [-9.23, -0.65] |
| without the six flagged scenes | O_hid2 | 0.61 [0.25, 1.08] | -4.24 [-10.90, -2.56] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED | 10.68 [7.21, 12.85] | +5.76 [-1.77, 8.15] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED/w0.75 | 6.81 [3.55, 10.99] | +1.88 [-3.25, 5.88] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED | 6.74 [4.91, 10.40] | +1.81 [-5.43, 5.29] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED/w0.75 | 6.00 [4.40, 10.52] | +1.07 [-4.46, 3.93] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED | 9.51 [6.20, 13.86] | +4.59 [-3.78, 8.84] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED/w0.75 | 7.27 [3.99, 11.84] | +2.35 [-2.70, 6.05] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL | 5.67 [4.14, 10.00] | +0.74 [-6.18, 4.89] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL/w0.75 | 6.90 [3.47, 9.29] | +1.97 [-4.36, 3.87] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED | 11.75 [8.27, 15.32] | +6.82 [0.22, 10.53] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED/w0.75 | 5.76 [4.03, 9.89] | +0.84 [-4.35, 4.67] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED | 6.97 [4.02, 10.62] | +2.05 [-5.92, 5.70] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED/w0.75 | 6.13 [3.38, 10.64] | +1.21 [-3.20, 3.63] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED | 8.37 [7.08, 12.92] | +3.45 [-1.18, 7.12] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED/w0.75 | 6.95 [4.34, 9.75] | +2.03 [-2.91, 3.34] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL | 7.42 [5.62, 9.56] | +2.50 [-3.12, 4.28] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL/w0.75 | 4.63 [1.87, 9.99] | -0.29 [-3.05, 3.12] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED | 9.43 [7.79, 12.56] | +4.51 [-2.58, 7.96] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED/w0.75 | 5.59 [4.59, 10.67] | +0.66 [-3.89, 4.26] |
| without the six flagged scenes, 20 mL and above | plane/stock | 6.79 [2.73, 10.66] | +1.86 [-2.11, 2.58] |
| without the six flagged scenes, 20 mL and above | blend/w0.75 | 4.93 [3.48, 11.28] | +0.00 [0.00, 0.00] |
| without the six flagged scenes, 20 mL and above | stock/stock | 11.21 [6.67, 19.14] | +6.29 [1.15, 13.08] |
| without the six flagged scenes, 20 mL and above | S_hid | 6.53 [4.20, 8.87] | +1.60 [-5.41, 4.94] |
| without the six flagged scenes, 20 mL and above | S_ext | 10.42 [6.55, 16.97] | +5.49 [-1.59, 12.15] |
| without the six flagged scenes, 20 mL and above | O_ext | 9.73 [7.13, 13.02] | +4.80 [-0.56, 6.77] |
| without the six flagged scenes, 20 mL and above | O_hid1 | 2.05 [1.52, 2.48] | -2.87 [-9.45, -1.31] |
| without the six flagged scenes, 20 mL and above | O_hid2 | 0.42 [0.19, 0.94] | -4.51 [-11.03, -2.83] |

Table 2.1f, the chain's masks, rung B, T0, the three other populations and sets (items of 20 mL and above, without the six flagged scenes, and both; `stage2/fit_table_sam_B_all46_ge20.csv`, `stage2/fit_table_sam_B_without6_all.csv`, `stage2/fit_table_sam_B_without6_ge20.csv`; the rows `O_hid1`, `O_hid2` are absent from this matrix (not finite on every kept row) and are not filled in).

| population / set | config | score [95 %] | score minus blend [95 %] |
|---|---|---|---|
| 20 mL and above | E0i/V_close/MED | 13.96 [10.67, 19.09] | +6.81 [0.44, 13.48] |
| 20 mL and above | E0i/V_close/MED/w0.75 | 6.73 [5.39, 11.05] | -0.43 [-4.71, 4.13] |
| 20 mL and above | R7/V_close/MED | 9.37 [7.42, 13.04] | +2.21 [-4.64, 6.68] |
| 20 mL and above | R7/V_close/MED/w0.75 | 6.71 [4.05, 9.82] | -0.44 [-5.19, 2.13] |
| 20 mL and above | R7/V_mesh/MED | 9.14 [6.51, 13.91] | +1.98 [-5.50, 7.33] |
| 20 mL and above | R7/V_mesh/MED/w0.75 | 8.68 [5.12, 11.88] | +1.52 [-4.62, 4.77] |
| 20 mL and above | R7/V_mesh/SIL | 8.44 [6.90, 14.40] | +1.28 [-5.34, 7.61] |
| 20 mL and above | R7/V_mesh/SIL/w0.75 | 8.69 [5.20, 11.90] | +1.54 [-4.25, 4.19] |
| 20 mL and above | R7/V_sil/MED | 18.68 [12.48, 22.47] | +11.52 [4.28, 15.42] |
| 20 mL and above | R7/V_sil/MED/w0.75 | 6.22 [4.94, 13.06] | -0.93 [-5.65, 4.50] |
| 20 mL and above | R8/V_close/MED | 8.88 [6.72, 12.41] | +1.73 [-3.83, 5.25] |
| 20 mL and above | R8/V_close/MED/w0.75 | 7.69 [4.19, 10.64] | +0.53 [-3.85, 2.54] |
| 20 mL and above | R8/V_mesh/MED | 10.62 [8.68, 13.93] | +3.46 [-2.19, 6.92] |
| 20 mL and above | R8/V_mesh/MED/w0.75 | 9.36 [5.72, 11.61] | +2.20 [-3.29, 5.38] |
| 20 mL and above | R8/V_mesh/SIL | 8.33 [6.69, 13.50] | +1.17 [-4.22, 6.84] |
| 20 mL and above | R8/V_mesh/SIL/w0.75 | 7.93 [4.55, 11.64] | +0.78 [-3.68, 3.21] |
| 20 mL and above | R8/V_sil/MED | 13.73 [11.21, 17.31] | +6.57 [-0.70, 10.74] |
| 20 mL and above | R8/V_sil/MED/w0.75 | 8.26 [4.93, 12.27] | +1.10 [-4.94, 3.86] |
| 20 mL and above | plane/stock | 7.78 [3.45, 12.46] | +0.63 [-2.98, 2.81] |
| 20 mL and above | blend/w0.75 | 7.16 [4.91, 14.48] | +0.00 [0.00, 0.00] |
| 20 mL and above | stock/stock | 15.30 [10.57, 21.49] | +8.14 [3.09, 11.75] |
| 20 mL and above | S_hid | 7.15 [6.50, 10.71] | -0.00 [-5.51, 4.70] |
| 20 mL and above | S_ext | 18.07 [9.30, 23.23] | +10.91 [0.52, 17.41] |
| 20 mL and above | O_ext | 19.51 [15.25, 24.60] | +12.35 [6.18, 17.91] |
| without the six flagged scenes | E0i/V_close/MED | 17.50 [11.36, 19.11] | +9.14 [-0.47, 13.17] |
| without the six flagged scenes | E0i/V_close/MED/w0.75 | 10.00 [5.53, 13.98] | +1.64 [-5.13, 4.25] |
| without the six flagged scenes | R7/V_close/MED | 10.68 [8.31, 16.82] | +2.32 [-6.12, 9.21] |
| without the six flagged scenes | R7/V_close/MED/w0.75 | 8.95 [5.17, 15.47] | +0.59 [-5.56, 3.36] |
| without the six flagged scenes | R7/V_mesh/MED | 12.10 [7.92, 22.49] | +3.74 [-6.22, 15.97] |
| without the six flagged scenes | R7/V_mesh/MED/w0.75 | 9.18 [5.95, 13.54] | +0.82 [-5.87, 4.73] |
| without the six flagged scenes | R7/V_mesh/SIL | 10.97 [7.61, 19.08] | +2.61 [-6.35, 11.93] |
| without the six flagged scenes | R7/V_mesh/SIL/w0.75 | 9.04 [5.66, 12.82] | +0.68 [-6.00, 4.00] |
| without the six flagged scenes | R7/V_sil/MED | 20.28 [15.86, 25.76] | +11.92 [3.48, 18.08] |
| without the six flagged scenes | R7/V_sil/MED/w0.75 | 9.64 [5.49, 14.95] | +1.28 [-7.08, 6.34] |
| without the six flagged scenes | R8/V_close/MED | 10.30 [8.11, 15.60] | +1.95 [-4.30, 7.85] |
| without the six flagged scenes | R8/V_close/MED/w0.75 | 9.76 [5.24, 16.67] | +1.40 [-4.17, 3.65] |
| without the six flagged scenes | R8/V_mesh/MED | 11.12 [10.33, 19.03] | +2.76 [-4.28, 9.47] |
| without the six flagged scenes | R8/V_mesh/MED/w0.75 | 11.15 [6.50, 14.25] | +2.80 [-4.11, 5.79] |
| without the six flagged scenes | R8/V_mesh/SIL | 9.92 [7.84, 15.29] | +1.56 [-6.31, 7.82] |
| without the six flagged scenes | R8/V_mesh/SIL/w0.75 | 9.59 [4.82, 12.12] | +1.23 [-4.77, 3.47] |
| without the six flagged scenes | R8/V_sil/MED | 16.58 [12.19, 21.85] | +8.22 [-1.05, 12.90] |
| without the six flagged scenes | R8/V_sil/MED/w0.75 | 9.47 [5.42, 13.80] | +1.11 [-6.22, 5.74] |
| without the six flagged scenes | plane/stock | 9.04 [3.77, 14.10] | +0.68 [-3.32, 3.09] |
| without the six flagged scenes | blend/w0.75 | 8.36 [5.15, 15.68] | +0.00 [0.00, 0.00] |
| without the six flagged scenes | stock/stock | 18.22 [10.87, 26.25] | +9.87 [3.32, 13.21] |
| without the six flagged scenes | S_hid | 10.75 [6.99, 13.16] | +2.39 [-6.56, 6.96] |
| without the six flagged scenes | S_ext | 20.31 [13.43, 32.99] | +11.95 [3.06, 25.56] |
| without the six flagged scenes | O_ext | 21.19 [17.26, 31.30] | +12.83 [5.27, 23.58] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED | 16.77 [10.80, 19.78] | +8.93 [-2.60, 14.53] |
| without the six flagged scenes, 20 mL and above | E0i/V_close/MED/w0.75 | 6.73 [5.43, 11.33] | -1.11 [-5.71, 4.88] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED | 9.47 [8.01, 14.44] | +1.63 [-6.06, 8.58] |
| without the six flagged scenes, 20 mL and above | R7/V_close/MED/w0.75 | 7.48 [4.28, 10.36] | -0.36 [-6.35, 2.99] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED | 9.49 [6.76, 16.97] | +1.65 [-6.80, 10.05] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/MED/w0.75 | 9.68 [5.14, 11.99] | +1.84 [-4.92, 6.17] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL | 9.12 [7.43, 14.40] | +1.28 [-6.43, 8.86] |
| without the six flagged scenes, 20 mL and above | R7/V_mesh/SIL/w0.75 | 9.36 [5.40, 12.55] | +1.52 [-5.25, 4.91] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED | 18.68 [12.48, 22.47] | +10.84 [2.36, 15.72] |
| without the six flagged scenes, 20 mL and above | R7/V_sil/MED/w0.75 | 6.43 [5.11, 13.98] | -1.41 [-8.26, 5.57] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED | 9.71 [7.39, 12.87] | +1.87 [-4.77, 6.84] |
| without the six flagged scenes, 20 mL and above | R8/V_close/MED/w0.75 | 9.20 [4.67, 12.71] | +1.36 [-4.72, 3.64] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED | 10.84 [9.57, 14.28] | +3.00 [-3.67, 8.78] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/MED/w0.75 | 11.12 [6.20, 12.11] | +3.28 [-3.45, 6.25] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL | 8.33 [6.34, 13.50] | +0.49 [-6.08, 8.09] |
| without the six flagged scenes, 20 mL and above | R8/V_mesh/SIL/w0.75 | 7.94 [4.55, 11.85] | +0.10 [-3.92, 4.13] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED | 13.73 [11.21, 17.54] | +5.89 [-2.73, 11.38] |
| without the six flagged scenes, 20 mL and above | R8/V_sil/MED/w0.75 | 8.39 [5.19, 12.93] | +0.55 [-6.22, 5.05] |
| without the six flagged scenes, 20 mL and above | plane/stock | 7.78 [3.40, 13.13] | -0.06 [-3.02, 3.47] |
| without the six flagged scenes, 20 mL and above | blend/w0.75 | 7.84 [4.85, 15.49] | +0.00 [0.00, 0.00] |
| without the six flagged scenes, 20 mL and above | stock/stock | 15.30 [10.57, 23.90] | +7.46 [2.51, 11.95] |
| without the six flagged scenes, 20 mL and above | S_hid | 7.45 [6.16, 11.96] | -0.39 [-7.56, 6.07] |
| without the six flagged scenes, 20 mL and above | S_ext | 19.38 [10.88, 23.89] | +11.53 [-0.37, 18.76] |
| without the six flagged scenes, 20 mL and above | O_ext | 19.86 [16.68, 24.85] | +12.02 [5.38, 18.50] |

### 2.1.4 The ladder

Sources: `ceil/q1_tables.csv`, `ceil/q2_tables.csv`, `stage2/vsil_tables.csv`, `stage2/fit_table_gt_B_all46_all.csv`

Table 2.1g puts the four cells of the ladder of section 0.4 side by side, per composition, in the primary context (GT masks, rung B, all 46 items, T0). TRUE x ORACLE: the true shape at its true pose (section 1; `ceil/q1_tables.csv`, and for V_sil `stage2/vsil_tables.csv`, table Q1v). SAM x ORACLE: SAM 3D's shape at its best placement for the truth, the median over the views (`ceil/q2_tables.csv`, and for V_sil `stage2/vsil_tables.csv`, table Q2v). TRUE x FIT: the true shape given to each fit from perturbed starts (three seeds; run 1's rows, which are the TRUE x FIT rows of the stage), the oracle rows `TRUEfit-*` of `stage2/fit_table_gt_B_all46_all.csv`. SAM x FIT: the arms of the candidates' run with the aggregate MED over the views, from the same file. The two ORACLE cells do not depend on the fit; plane closing and the owner's blend are shown once for scale.

Table 2.1g, the ladder, GT masks, rung B, all 46 items, T0 (`ceil/q1_tables.csv`, `ceil/q2_tables.csv`, `stage2/vsil_tables.csv`, `stage2/fit_table_gt_B_all46_all.csv`; each row is one row of the file that holds its config).

| composition | ladder cell | fit | config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b |
|---|---|---|---|---|---|---|---|
| - | reference: plane closing (C2) | - | plane/stock | 7.67 [3.11, 12.10] | 5.83 [3.07, 8.94] | 7.67 [4.12, 12.10] | 0.65 / -0.12 |
| - | reference: the owner's blend (C1) | - | blend/w0.75 | 6.97 [4.41, 14.82] | 6.04 [4.42, 9.85] | 6.97 [4.90, 14.82] | 3.59 / 2.29 |
| V_close | TRUE x ORACLE | none | TRUE/V_close | 6.98 [4.34, 11.92] | 5.70 [2.99, 9.81] | 6.98 [4.34, 12.35] | 1.13 / -2.57 |
| V_close | SAM x ORACLE | none | SAM/V_close | 7.29 [4.60, 12.42] | 7.02 [3.83, 13.82] | 7.29 [4.61, 13.82] | -0.17 / -3.74 |
| V_close | TRUE x FIT | E0i | TRUEfit-E0i/V_close | 9.44 [6.21, 15.73] | 19.88 [14.81, 23.54] | 19.88 [14.81, 23.54] | -6.94 / -19.88 |
| V_close | TRUE x FIT | R7 | TRUEfit-R7/V_close | 6.35 [4.28, 12.61] | 8.13 [6.14, 10.78] | 8.13 [6.14, 12.61] | 0.23 / -7.30 |
| V_close | TRUE x FIT | R8 | TRUEfit-R8/V_close | 6.43 [4.15, 12.89] | 7.81 [5.09, 11.82] | 7.81 [5.31, 13.19] | 0.71 / -6.61 |
| V_close | SAM x FIT (MED over views) | E0i | E0i/V_close/MED | 9.62 [7.10, 14.97] | 16.38 [12.99, 20.50] | 16.38 [12.99, 20.50] | -8.14 / -16.38 |
| V_close | SAM x FIT (MED over views) | R7 | R7/V_close/MED | 7.75 [5.33, 12.11] | 10.87 [8.43, 15.69] | 10.87 [8.43, 15.69] | -4.99 / -10.23 |
| V_close | SAM x FIT (MED over views) | R8 | R8/V_close/MED | 8.20 [5.81, 12.98] | 10.69 [9.51, 14.52] | 10.69 [9.51, 14.56] | -3.91 / -10.24 |
| V_mesh | TRUE x ORACLE | none | TRUE/V_mesh | 0.04 [0.01, 0.41] | 0.12 [0.03, 0.48] | 0.12 [0.04, 0.54] | -0.04 / -0.12 |
| V_mesh | SAM x ORACLE | none | SAM/V_mesh | 7.32 [3.31, 10.53] | 7.61 [3.40, 10.51] | 7.61 [3.49, 10.53] | -1.49 / -2.11 |
| V_mesh | TRUE x FIT | E0i | TRUEfit-E0i/V_mesh | 16.73 [8.96, 31.02] | 30.26 [22.50, 40.73] | 30.26 [22.50, 40.73] | -16.73 / -30.26 |
| V_mesh | TRUE x FIT | R7 | TRUEfit-R7/V_mesh | 5.00 [3.43, 7.46] | 8.88 [5.77, 13.59] | 8.88 [5.77, 13.59] | -4.46 / -8.54 |
| V_mesh | TRUE x FIT | R8 | TRUEfit-R8/V_mesh | 5.54 [4.57, 9.23] | 9.41 [5.59, 13.23] | 9.41 [5.59, 13.23] | -4.97 / -9.41 |
| V_mesh | SAM x FIT (MED over views) | E0i | E0i/V_mesh/MED | 12.33 [5.63, 24.96] | 21.50 [10.85, 35.63] | 21.50 [11.32, 35.63] | -10.86 / -21.50 |
| V_mesh | SAM x FIT (MED over views) | R7 | R7/V_mesh/MED | 9.33 [6.56, 11.86] | 12.49 [8.42, 20.18] | 12.49 [9.31, 20.18] | -4.43 / -4.99 |
| V_mesh | SAM x FIT (MED over views) | R8 | R8/V_mesh/MED | 10.54 [7.13, 12.63] | 13.40 [8.11, 16.06] | 13.40 [9.21, 16.06] | -5.53 / -6.50 |
| V_sil | TRUE x ORACLE | none | TRUE/V_sil | 2.68 [1.38, 5.89] | 6.61 [3.43, 11.32] | 6.61 [3.43, 11.40] | -2.68 / -6.61 |
| V_sil | SAM x ORACLE | none | SAM/V_sil | 13.65 [8.93, 20.49] | 14.61 [12.55, 19.61] | 14.61 [12.55, 20.49] | -10.36 / -13.83 |
| V_sil | TRUE x FIT | E0i | TRUEfit-E0i/V_sil | 16.99 [12.43, 37.58] | 32.98 [23.84, 44.91] | 32.98 [23.84, 44.91] | -16.99 / -32.98 |
| V_sil | TRUE x FIT | R7 | TRUEfit-R7/V_sil | 5.09 [2.73, 10.15] | 12.71 [10.01, 23.22] | 12.71 [10.01, 23.22] | -5.09 / -12.71 |
| V_sil | TRUE x FIT | R8 | TRUEfit-R8/V_sil | 5.78 [4.59, 12.09] | 14.01 [7.18, 18.51] | 14.01 [7.18, 18.51] | -5.78 / -14.01 |
| V_sil | SAM x FIT (MED over views) | E0i | E0i/V_sil/MED | 20.92 [13.26, 33.58] | 33.36 [20.97, 40.68] | 33.36 [20.97, 40.68] | -20.92 / -33.36 |
| V_sil | SAM x FIT (MED over views) | R7 | R7/V_sil/MED | 12.55 [10.01, 16.63] | 19.09 [15.54, 24.55] | 19.09 [15.54, 24.55] | -12.55 / -19.09 |
| V_sil | SAM x FIT (MED over views) | R8 | R8/V_sil/MED | 11.15 [8.83, 15.09] | 15.84 [11.64, 21.07] | 15.84 [11.64, 21.07] | -10.57 / -15.64 |

The cells in words (score [95 %], GT masks, rung B, all 46 items, T0; the files of Table 2.1g). V_close: TRUE x ORACLE 6.98 [4.34, 12.35]; SAM x ORACLE 7.29 [4.61, 13.82]; TRUE x FIT: E0i 19.88 [14.81, 23.54], R7 8.13 [6.14, 12.61], R8 7.81 [5.31, 13.19]; SAM x FIT: E0i 16.38 [12.99, 20.50], R7 10.87 [8.43, 15.69], R8 10.69 [9.51, 14.56]. V_mesh: TRUE x ORACLE 0.12 [0.04, 0.54]; SAM x ORACLE 7.61 [3.49, 10.53]; TRUE x FIT: E0i 30.26 [22.50, 40.73], R7 8.88 [5.77, 13.59], R8 9.41 [5.59, 13.23]; SAM x FIT: E0i 21.50 [11.32, 35.63], R7 12.49 [9.31, 20.18], R8 13.40 [9.21, 16.06]. V_sil: TRUE x ORACLE 6.61 [3.43, 11.40]; SAM x ORACLE 14.61 [12.55, 20.49]; TRUE x FIT: E0i 32.98 [23.84, 44.91], R7 12.71 [10.01, 23.22], R8 14.01 [7.18, 18.51]; SAM x FIT: E0i 33.36 [20.97, 40.68], R7 19.09 [15.54, 24.55], R8 15.84 [11.64, 21.07]. No paired difference between two cells of the ladder is written in a committed file; each cell is given with its own interval and nothing is subtracted.

### 2.1.5 The calibration read-out (A3 item 6)

Sources: `stage2/fit_table_calibrated_gt_B_all46_all.csv`, `stage2/fit_table_gt_B_all46_all.csv`

A3 item 6: for an item of the held-out category the arm's volume is divided by b, the median over the items of the other categories of the arm's volume over the true volume, taken per sensor (leave-one-category-out); scores and intervals as for the plain arms, the paired differences against the calibrated C1 and C2, the same draws. It is a read-out for all arms alike: no verdict is attached to it and no calibrated arm is a candidate. The columns b ip and b v3b of Table 2.1h are the factors over all 46 items per sensor (what a proposal would freeze), not the factors of the folds.

Table 2.1h, the calibrated read-out ("calibrated (read-out)"), GT masks, rung B, all 46 items, T0 (`stage2/fit_table_calibrated_gt_B_all46_all.csv`; all 26 rows are present).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | b ip | b v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 7.93 [4.49, 13.94] | 12.01 [7.58, 15.83] | 12.01 [7.58, 15.83] | -0.46 / -0.47 | 0.919 | 0.836 | +4.29 [-1.62, 9.04] | +4.11 [-1.81, 8.84] |
| E0i/V_close/MED/w0.75 | candidate | 6.91 [3.04, 14.68] | 7.10 [4.92, 8.04] | 7.10 [5.16, 14.68] | -0.22 / 0.04 | 0.970 | 0.947 | -0.61 [-3.14, 2.72] | -0.79 [-3.40, 2.93] |
| R7/V_close/MED | candidate | 6.50 [2.77, 11.82] | 8.56 [6.23, 11.09] | 8.56 [6.27, 12.26] | 0.08 / 0.74 | 0.950 | 0.898 | +0.84 [-3.15, 4.82] | +0.66 [-3.85, 4.54] |
| R7/V_close/MED/w0.75 | candidate | 7.47 [3.50, 13.88] | 5.62 [3.54, 8.55] | 7.47 [4.32, 13.88] | 0.13 / -0.14 | 0.989 | 0.971 | -0.25 [-2.82, 3.12] | -0.43 [-2.77, 3.30] |
| R7/V_mesh/MED | candidate | 7.00 [3.96, 14.62] | 12.14 [7.00, 17.79] | 12.14 [7.11, 17.79] | -0.01 / -0.19 | 0.956 | 0.950 | +4.42 [-2.27, 10.37] | +4.25 [-2.98, 10.27] |
| R7/V_mesh/MED/w0.75 | candidate | 8.29 [4.04, 14.50] | 6.17 [4.54, 8.64] | 8.29 [5.39, 14.50] | 0.18 / 0.12 | 0.977 | 0.996 | +0.57 [-2.65, 4.85] | +0.39 [-2.78, 4.97] |
| R7/V_mesh/SIL | candidate | 5.68 [3.18, 14.79] | 7.24 [4.36, 13.62] | 7.24 [4.63, 15.27] | -0.16 / 0.00 | 0.945 | 0.928 | -0.48 [-5.35, 7.52] | -0.66 [-5.45, 7.35] |
| R7/V_mesh/SIL/w0.75 | candidate | 8.52 [6.04, 12.97] | 5.35 [3.97, 9.12] | 8.52 [6.04, 12.97] | 0.04 / 0.44 | 0.984 | 0.983 | +0.80 [-2.28, 4.56] | +0.63 [-2.54, 4.33] |
| R7/V_sil/MED | candidate | 6.81 [4.91, 11.14] | 12.56 [9.46, 16.76] | 12.56 [9.46, 16.76] | -0.24 / -0.44 | 0.874 | 0.809 | +4.84 [-2.08, 10.20] | +4.67 [-1.16, 10.41] |
| R7/V_sil/MED/w0.75 | candidate | 7.29 [4.44, 11.65] | 5.64 [3.71, 9.26] | 7.29 [4.73, 11.65] | 0.06 / -0.29 | 0.961 | 0.949 | -0.43 [-2.90, 2.93] | -0.61 [-4.43, 3.51] |
| R8/V_close/MED | candidate | 9.20 [4.89, 12.91] | 8.15 [5.34, 11.16] | 9.20 [5.86, 12.91] | -0.23 / 0.36 | 0.961 | 0.898 | +1.48 [-2.02, 5.34] | +1.31 [-3.16, 5.58] |
| R8/V_close/MED/w0.75 | candidate | 7.48 [4.15, 14.91] | 5.97 [3.76, 8.49] | 7.48 [4.53, 14.91] | -0.09 / 0.19 | 0.992 | 0.970 | -0.23 [-1.83, 3.98] | -0.41 [-2.66, 4.06] |
| R8/V_mesh/MED | candidate | 8.77 [6.55, 16.18] | 9.18 [4.55, 13.35] | 9.18 [6.76, 17.32] | -0.72 / -0.34 | 0.945 | 0.935 | +1.46 [-1.79, 7.41] | +1.29 [-2.58, 7.53] |
| R8/V_mesh/MED/w0.75 | candidate | 8.35 [4.10, 15.25] | 5.52 [3.90, 9.30] | 8.35 [5.25, 15.25] | -0.12 / -0.19 | 0.987 | 0.988 | +0.63 [-1.77, 4.66] | +0.46 [-2.10, 4.69] |
| R8/V_mesh/SIL | candidate | 6.91 [4.89, 15.56] | 6.80 [4.41, 15.99] | 6.91 [5.61, 16.35] | -0.37 / -0.18 | 0.950 | 0.919 | -0.80 [-3.64, 8.41] | -0.98 [-3.93, 8.29] |
| R8/V_mesh/SIL/w0.75 | candidate | 8.45 [5.08, 14.63] | 5.24 [4.07, 9.46] | 8.45 [5.39, 14.63] | 0.25 / 0.20 | 0.985 | 0.979 | +0.73 [-1.84, 4.51] | +0.56 [-2.14, 4.22] |
| R8/V_sil/MED | candidate | 6.23 [4.71, 11.38] | 9.11 [6.50, 13.39] | 9.11 [6.85, 13.39] | 0.84 / 0.08 | 0.894 | 0.844 | +1.39 [-2.95, 6.54] | +1.22 [-3.05, 6.92] |
| R8/V_sil/MED/w0.75 | candidate | 7.06 [4.76, 13.20] | 5.36 [4.11, 10.37] | 7.06 [4.76, 13.20] | 0.10 / 0.55 | 0.963 | 0.957 | -0.66 [-2.40, 2.56] | -0.84 [-3.72, 2.75] |
| plane/stock | baseline | 7.72 [3.80, 12.73] | 6.40 [3.46, 9.03] | 7.72 [4.43, 12.73] | -0.07 / 0.28 | 1.007 | 0.999 | +0.00 [0.00, 0.00] | -0.18 [-2.04, 1.69] |
| blend/w0.75 | baseline | 7.90 [4.68, 11.49] | 5.92 [4.11, 8.93] | 7.90 [4.97, 11.49] | -0.61 / 0.25 | 1.036 | 1.023 | +0.18 [-1.69, 2.04] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 7.20 [4.94, 11.57] | 5.68 [4.45, 10.09] | 7.20 [5.35, 11.57] | 0.03 / -0.25 | 1.127 | 1.105 | -0.52 [-3.14, 2.35] | -0.70 [-3.06, 1.99] |
| S_hid | reference | 7.58 [3.70, 11.34] | 8.26 [5.10, 11.01] | 8.26 [5.55, 11.49] | 0.00 / -0.28 | 1.007 | 0.957 | +0.54 [-3.50, 4.40] | +0.36 [-3.93, 4.49] |
| S_ext | reference | 12.68 [11.35, 20.27] | 21.64 [15.76, 24.95] | 21.64 [15.83, 24.95] | 0.32 / -0.28 | 0.903 | 0.796 | +13.93 [5.46, 18.31] | +13.75 [5.70, 18.22] |
| O_ext | oracle | 8.40 [6.02, 10.21] | 13.27 [7.03, 19.97] | 13.27 [8.49, 19.97] | -0.21 / 0.44 | 0.872 | 0.802 | +5.55 [-0.28, 12.81] | +5.37 [0.03, 12.80] |
| O_hid1 | oracle | 5.95 [4.18, 10.52] | 6.90 [5.63, 9.61] | 6.90 [5.76, 10.52] | -0.47 / 0.04 | 1.014 | 0.980 | -0.82 [-5.22, 3.31] | -1.00 [-4.72, 3.32] |
| O_hid2 | oracle | 1.24 [0.43, 2.38] | 2.32 [1.22, 3.54] | 2.32 [1.22, 3.54] | -0.00 / 0.06 | 1.000 | 0.996 | -5.40 [-10.61, -1.77] | -5.57 [-9.55, -1.81] |

The planner's expectation of A3 item 8, quoted and not graded: "The calibration read-out narrows the gap between the fitted arms and plane closing under lidar_v3b and changes little under iphone_v2; it does not by itself make a fitted arm better than the owner's blend." The numbers to hold it against are the median errors of the nine pure candidates, plane closing and the blend, plain / calibrated (GT masks, rung B, all 46 items, T0; `median_v3b` and `median_ip` of `stage2/fit_table_gt_B_all46_all.csv` and of `stage2/fit_table_calibrated_gt_B_all46_all.csv`). Under lidar_v3b: `E0i|V_close|MED` 16.38 / 12.01; `R7|V_close|MED` 10.87 / 8.56; `R7|V_mesh|MED` 12.49 / 12.14; `R7|V_mesh|SIL` 10.08 / 7.24; `R7|V_sil|MED` 19.09 / 12.56; `R8|V_close|MED` 10.69 / 8.15; `R8|V_mesh|MED` 13.40 / 9.18; `R8|V_mesh|SIL` 10.78 / 6.80; `R8|V_sil|MED` 15.84 / 9.11; `plane|stock` 5.83 / 6.40; `blend|w0.75` 6.04 / 5.92. Under iphone_v2: `E0i|V_close|MED` 9.62 / 7.93; `R7|V_close|MED` 7.75 / 6.50; `R7|V_mesh|MED` 9.33 / 7.00; `R7|V_mesh|SIL` 8.43 / 5.68; `R7|V_sil|MED` 12.55 / 6.81; `R8|V_close|MED` 8.20 / 9.20; `R8|V_mesh|MED` 10.54 / 8.77; `R8|V_mesh|SIL` 9.35 / 6.91; `R8|V_sil|MED` 11.15 / 6.23; `plane|stock` 7.67 / 7.72; `blend|w0.75` 6.97 / 7.90.

### 2.1.6 The height read-out (A3 item 4)

Sources: `stage2/fit_height_readout.csv`, `stage2/readouts_a42/readouts_a42.json`

The check of the prediction of A3 item 4: the true shape is given to each fit from perturbed starts (TRUE x FIT, run 1's rows; the item value is the median over three seeds), and the fitted height is compared with the true height: `diff_mm` is the fitted minus the true height in mm, `diff_pct` the same in per cent of the true height; medians over the 46 items with category-clustered intervals, 10th and 90th percentile; GT masks, rung B.

Table 2.1i, the height read-out, GT masks, rung B, 46 items, T0 (`stage2/fit_height_readout.csv`).

| fit | sensor | quantity | n | median [95 %] | p10 | p90 |
|---|---|---|---|---|---|---|
| R7 | iphone_v2 | diff_mm (mm) | 46 | -0.92 [-1.40, -0.56] | -2.14 | 1.14 |
| R7 | iphone_v2 | diff_pct (%) | 46 | -2.05 [-3.12, -0.98] | -7.07 | 7.83 |
| R7 | lidar_v3b | diff_mm (mm) | 46 | -1.27 [-1.91, -0.79] | -3.65 | 0.90 |
| R7 | lidar_v3b | diff_pct (%) | 46 | -3.14 [-5.51, -1.74] | -9.77 | 3.20 |
| R8 | iphone_v2 | diff_mm (mm) | 46 | -0.93 [-1.70, -0.34] | -3.86 | 1.11 |
| R8 | iphone_v2 | diff_pct (%) | 46 | -2.36 [-3.84, -0.56] | -16.03 | 2.86 |
| R8 | lidar_v3b | diff_mm (mm) | 46 | -2.96 [-3.72, -1.81] | -5.69 | 0.17 |
| R8 | lidar_v3b | diff_pct (%) | 46 | -6.18 [-11.19, -3.91] | -21.17 | 0.81 |
| E0i | iphone_v2 | diff_mm (mm) | 46 | -1.39 [-2.48, -0.69] | -5.73 | 0.27 |
| E0i | iphone_v2 | diff_pct (%) | 46 | -3.48 [-7.51, -1.72] | -19.47 | 0.79 |
| E0i | lidar_v3b | diff_mm (mm) | 46 | -3.28 [-4.34, -2.27] | -6.81 | 0.33 |
| E0i | lidar_v3b | diff_pct (%) | 46 | -7.98 [-11.90, -6.35] | -23.19 | 0.46 |

The planner's prediction (A3 item 4, written before any fit): with the true shape the 8-parameter fit should lose about 0.8 mm of height under iphone_v2 and about 2.4 mm under lidar_v3b (about 2 % and 6 % of the volume of a 39 mm item), and the 7-parameter fit less than that. The mechanical judgement of the module (the rule was written before the event: direction and order, then size) is HELD: direction and order HELD (the fitted height of R8 is below the true height under both sensors, further below under lidar_v3b; R7's is less far below than R8's under each sensor) and size HELD (the predicted value lies inside the interval of the measured median, in mm and in per cent separately). The numbers (`stage2/readouts_a42/readouts_a42.json`, GT masks, rung B, 46 items, T0): R8 under iphone_v2 -0.93 [-1.70, -0.34] mm and -2.36 [-3.84, -0.56] per cent (predicted -0.8 mm and -2.0 per cent); R8 under lidar_v3b -2.96 [-3.72, -1.81] mm and -6.18 [-11.19, -3.91] per cent (predicted -2.4 mm and -6.0 per cent); R7 under iphone_v2 -0.92 [-1.40, -0.56] mm and -2.05 [-3.12, -0.98] per cent; R7 under lidar_v3b -1.27 [-1.91, -0.79] mm and -3.14 [-5.51, -1.74] per cent. The order of R7 and R8 under iphone_v2 rests on a small margin: the medians are -0.92 mm (R7) and -0.93 mm (R8), inside both intervals.

### 2.1.7 The read-outs of A4.2 item 2

Sources: `stage2/readouts_a42/readouts_a42.json`, `stage2/readouts_a42/group_tables_plain.csv`, `stage2/readouts_a42/group_procedures.csv`, `stage2/readouts_a42/guard_tables.csv`, `stage2/readouts_a42/guard_counts_by_category.csv`, `stage2/readouts_a42/e0i_two_inputs.csv`, `stage2/readouts_a42/e0i_per_cell.csv`

**2a. Where the fits inflate: the five categories against the other sixteen.** The five categories that hold most of the inflating views of run 2 (the truth-free count of stage 2e) are green bean, yeast bread, asparagus, melons and edamame, 11 scenes in all; the other 16 categories hold 35 scenes. Every table of the candidates' run was also computed for the two groups, in all twelve contexts (`stage2/readouts_a42/group_tables_plain.csv`, `stage2/readouts_a42/group_tables_calibrated.csv` and the picks in `stage2/readouts_a42/group_procedures.csv`); Tables 2.1j to 2.1l are the primary context (GT masks, rung B, all items of the group, T0, population all).

Table 2.1j, the five categories (11 scenes): GT masks, rung B, all items of the group, T0 (`stage2/readouts_a42/group_tables_plain.csv`, group inflating5, set all_in_group, population all; all 26 rows are present).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 17.32 [7.43, 20.88] | 25.80 [12.99, 46.39] | 25.80 [17.32, 46.39] | -13.35 / -25.80 | +13.69 [-4.27, 29.59] | +10.97 [-4.29, 24.44] |
| E0i/V_close/MED/w0.75 | candidate | 13.43 [7.40, 20.47] | 11.03 [8.95, 12.24] | 13.43 [8.95, 20.85] | -8.86 / -11.03 | +1.33 [-6.07, 5.56] | -1.39 [-6.06, 4.93] |
| R7/V_close/MED | candidate | 16.20 [8.11, 20.67] | 21.94 [8.43, 46.60] | 21.94 [15.01, 46.60] | -12.66 / -21.94 | +9.83 [-6.47, 36.09] | +7.11 [-6.48, 31.08] |
| R7/V_close/MED/w0.75 | candidate | 14.80 [6.74, 20.79] | 10.56 [7.50, 15.58] | 14.80 [8.52, 20.79] | -8.21 / -10.56 | +2.69 [-3.63, 9.87] | -0.03 [-3.63, 7.91] |
| R7/V_mesh/MED | candidate | 24.63 [1.32, 40.46] | 37.14 [22.90, 871.02] | 37.14 [24.63, 871.02] | -0.84 / 25.84 | +25.04 [6.11, 860.51] | +22.32 [6.07, 857.22] |
| R7/V_mesh/MED/w0.75 | candidate | 13.92 [9.41, 20.30] | 7.25 [5.50, 40.04] | 13.92 [9.41, 40.04] | -2.53 / 2.18 | +1.82 [-8.12, 29.54] | -0.90 [-6.13, 26.24] |
| R7/V_mesh/SIL | candidate | 23.04 [7.72, 35.61] | 26.03 [10.09, 65.53] | 26.03 [10.72, 65.53] | -8.23 / -2.18 | +13.93 [-2.03, 61.96] | +11.21 [-4.82, 61.15] |
| R7/V_mesh/SIL/w0.75 | candidate | 15.16 [10.76, 16.38] | 6.91 [6.63, 16.25] | 15.16 [11.60, 16.38] | -1.59 / -4.06 | +3.06 [-5.61, 12.58] | +0.34 [-5.61, 11.77] |
| R7/V_sil/MED | candidate | 42.70 [17.18, 47.93] | 33.46 [21.67, 77.02] | 42.70 [21.67, 77.02] | -42.70 / -33.46 | +30.59 [11.46, 64.28] | +27.87 [11.46, 60.73] |
| R7/V_sil/MED/w0.75 | candidate | 14.00 [8.27, 27.50] | 10.70 [8.51, 39.75] | 14.00 [9.30, 39.75] | -14.00 / -10.70 | +1.90 [-2.93, 22.22] | -0.82 [-2.32, 22.11] |
| R8/V_close/MED | candidate | 16.22 [8.37, 21.39] | 23.79 [10.37, 46.31] | 23.79 [15.81, 46.31] | -12.98 / -23.79 | +11.69 [-6.18, 34.13] | +8.97 [-6.18, 31.08] |
| R8/V_close/MED/w0.75 | candidate | 15.03 [7.02, 20.87] | 10.40 [7.97, 15.58] | 15.03 [8.59, 20.87] | -7.92 / -9.98 | +2.93 [-3.56, 9.12] | +0.21 [-3.56, 7.91] |
| R8/V_mesh/MED | candidate | 12.63 [2.27, 42.27] | 30.26 [13.37, 66.40] | 30.26 [13.37, 66.40] | -0.06 / -2.97 | +18.16 [-2.29, 62.83] | +15.43 [-2.17, 60.76] |
| R8/V_mesh/MED/w0.75 | candidate | 16.48 [12.41, 23.71] | 9.77 [7.30, 23.61] | 16.48 [12.41, 27.61] | -1.02 / -0.45 | +4.38 [-5.11, 14.44] | +1.65 [-4.50, 12.97] |
| R8/V_mesh/SIL | candidate | 24.79 [2.30, 37.59] | 22.48 [10.68, 44.56] | 24.79 [15.55, 44.56] | -9.64 / -19.24 | +12.69 [-0.74, 36.29] | +9.97 [0.48, 33.25] |
| R8/V_mesh/SIL/w0.75 | candidate | 15.92 [11.32, 24.17] | 7.36 [4.94, 21.44] | 15.92 [11.32, 27.89] | -2.39 / -6.21 | +3.82 [-3.42, 9.90] | +1.10 [-5.30, 10.20] |
| R8/V_sil/MED | candidate | 40.29 [14.70, 46.08] | 31.33 [21.07, 47.99] | 40.29 [21.07, 47.99] | -40.29 / -31.33 | +28.18 [11.37, 41.98] | +25.46 [13.36, 39.64] |
| R8/V_sil/MED/w0.75 | candidate | 12.76 [6.38, 26.48] | 11.41 [8.18, 32.96] | 12.76 [8.18, 32.96] | -12.76 / -11.41 | +0.66 [-3.81, 20.22] | -2.06 [-2.62, 16.67] |
| plane/stock | baseline | 12.10 [2.39, 22.00] | 7.85 [3.57, 12.10] | 12.10 [3.57, 22.67] | -2.57 / -4.10 | +0.00 [0.00, 0.00] | -2.72 [-3.55, 5.06] |
| blend/w0.75 | baseline | 14.82 [4.00, 22.00] | 6.97 [2.32, 16.29] | 14.82 [4.38, 23.37] | -0.31 / -4.67 | +2.72 [-5.06, 3.55] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 16.59 [8.72, 25.22] | 11.83 [6.04, 50.68] | 16.59 [9.28, 50.68] | 7.25 / 3.22 | +4.49 [-1.78, 34.80] | +1.77 [-2.98, 30.01] |
| S_hid | reference | 13.95 [6.77, 24.04] | 18.01 [3.49, 36.54] | 18.01 [6.77, 36.54] | 1.15 / -17.73 | +5.91 [-0.82, 23.80] | +3.18 [0.63, 20.25] |
| S_ext | reference | 27.90 [17.69, 52.07] | 38.17 [23.84, 66.42] | 38.17 [23.84, 66.42] | -27.90 / -38.17 | +26.07 [6.31, 48.89] | +23.35 [8.30, 47.37] |
| O_ext | oracle | 24.13 [9.95, 34.94] | 34.75 [19.70, 55.85] | 34.75 [19.70, 55.85] | -24.13 / -34.75 | +22.65 [7.49, 43.98] | +19.92 [4.88, 41.33] |
| O_hid1 | oracle | 17.74 [3.52, 20.84] | 22.96 [5.64, 39.18] | 22.96 [6.67, 39.18] | -5.35 / -0.30 | +10.86 [-0.81, 26.44] | +8.13 [-1.77, 20.37] |
| O_hid2 | oracle | 2.40 [0.76, 8.98] | 4.48 [2.33, 11.28] | 4.48 [2.33, 11.28] | -0.76 / -2.33 | -7.62 [-17.52, 5.80] | -10.35 [-18.21, 3.46] |

Table 2.1k, the other 16 categories (35 scenes): GT masks, rung B, all items of the group, T0 (`stage2/readouts_a42/group_tables_plain.csv`, group others, set all_in_group, population all; all 26 rows are present).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 8.36 [6.83, 11.55] | 14.05 [9.81, 19.02] | 14.05 [9.81, 19.02] | -7.39 / -14.05 | +8.15 [1.72, 13.59] | +8.20 [0.40, 13.17] |
| E0i/V_close/MED/w0.75 | candidate | 5.16 [3.73, 10.33] | 8.39 [4.53, 10.96] | 8.39 [4.97, 12.04] | -2.45 / -3.33 | +2.49 [-2.72, 5.27] | +2.54 [-4.51, 5.34] |
| R7/V_close/MED | candidate | 6.49 [4.97, 8.44] | 9.60 [6.57, 12.36] | 9.60 [6.59, 12.36] | -4.91 / -9.36 | +3.70 [-2.03, 6.93] | +3.75 [-4.00, 6.61] |
| R7/V_close/MED/w0.75 | candidate | 5.78 [3.68, 8.87] | 5.88 [3.17, 7.67] | 5.88 [4.62, 9.53] | -0.76 / -1.45 | -0.02 [-2.76, 2.13] | +0.03 [-5.13, 2.24] |
| R7/V_mesh/MED | candidate | 8.42 [5.80, 10.07] | 9.33 [5.05, 13.86] | 9.33 [7.00, 13.86] | -4.63 / -5.42 | +3.43 [-2.09, 8.42] | +3.48 [-4.86, 8.34] |
| R7/V_mesh/MED/w0.75 | candidate | 7.04 [4.80, 11.40] | 6.14 [3.77, 8.06] | 7.04 [4.81, 11.40] | -2.05 / -1.07 | +1.14 [-1.60, 2.41] | +1.19 [-3.86, 2.73] |
| R7/V_mesh/SIL | candidate | 6.75 [5.45, 9.35] | 9.22 [5.61, 13.38] | 9.22 [7.22, 13.38] | -4.96 / -7.26 | +3.32 [-2.30, 7.39] | +3.37 [-4.70, 7.39] |
| R7/V_mesh/SIL/w0.75 | candidate | 7.30 [4.77, 10.27] | 5.71 [3.21, 7.16] | 7.30 [4.77, 10.27] | -1.65 / -1.59 | +1.40 [-2.38, 2.56] | +1.45 [-4.66, 3.04] |
| R7/V_sil/MED | candidate | 10.27 [8.47, 12.55] | 15.91 [10.43, 19.30] | 15.91 [10.92, 19.30] | -10.27 / -15.91 | +10.02 [3.48, 15.01] | +10.06 [1.94, 14.36] |
| R7/V_sil/MED/w0.75 | candidate | 6.10 [4.77, 9.13] | 6.37 [4.28, 9.48] | 6.37 [5.04, 10.70] | -3.47 / -2.34 | +0.47 [-2.97, 3.42] | +0.52 [-5.43, 3.64] |
| R8/V_close/MED | candidate | 6.98 [4.76, 8.95] | 10.43 [6.65, 13.21] | 10.43 [6.65, 13.21] | -2.84 / -8.25 | +4.53 [-1.12, 7.12] | +4.58 [-2.92, 6.55] |
| R8/V_close/MED/w0.75 | candidate | 5.99 [3.41, 10.66] | 4.67 [3.20, 8.64] | 5.99 [4.22, 10.66] | -0.49 / -1.03 | +0.09 [-2.10, 1.75] | +0.14 [-4.47, 2.24] |
| R8/V_mesh/MED | candidate | 10.15 [7.22, 11.57] | 9.21 [6.25, 14.56] | 10.15 [8.49, 14.56] | -5.65 / -6.76 | +4.25 [0.41, 8.98] | +4.30 [-2.01, 9.01] |
| R8/V_mesh/MED/w0.75 | candidate | 7.03 [4.07, 11.56] | 5.41 [3.20, 8.85] | 7.03 [4.99, 11.60] | -1.49 / -1.30 | +1.13 [-1.04, 2.24] | +1.18 [-3.40, 2.64] |
| R8/V_mesh/SIL | candidate | 8.72 [5.46, 10.57] | 8.98 [5.67, 14.00] | 8.98 [7.43, 14.00] | -4.75 / -7.06 | +3.09 [-1.06, 7.98] | +3.13 [-3.19, 8.17] |
| R8/V_mesh/SIL/w0.75 | candidate | 7.24 [3.95, 11.74] | 4.88 [2.97, 7.76] | 7.24 [4.05, 12.47] | -1.11 / -1.59 | +1.34 [-1.74, 2.78] | +1.39 [-3.90, 2.99] |
| R8/V_sil/MED | candidate | 9.95 [7.56, 11.15] | 12.44 [10.65, 17.51] | 12.44 [10.65, 17.51] | -8.83 / -11.64 | +6.54 [1.15, 11.68] | +6.58 [-0.77, 11.49] |
| R8/V_sil/MED/w0.75 | candidate | 7.88 [4.63, 10.17] | 6.16 [3.85, 8.06] | 7.88 [4.82, 10.17] | -3.01 / -2.12 | +1.98 [-2.28, 2.87] | +2.03 [-4.35, 3.29] |
| plane/stock | baseline | 5.90 [3.04, 11.16] | 5.72 [1.92, 8.94] | 5.90 [3.38, 11.16] | 0.66 / 0.59 | +0.00 [0.00, 0.00] | +0.05 [-3.04, 1.60] |
| blend/w0.75 | baseline | 5.85 [2.92, 13.84] | 5.13 [3.84, 8.73] | 5.85 [4.42, 13.84] | 4.87 / 4.42 | -0.05 [-1.60, 3.04] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 15.86 [10.48, 22.68] | 12.69 [10.39, 15.90] | 15.86 [10.53, 22.68] | 15.86 / 11.77 | +9.97 [3.96, 13.24] | +10.01 [4.75, 12.16] |
| S_hid | reference | 6.26 [3.43, 10.84] | 6.14 [4.64, 8.44] | 6.26 [4.83, 10.84] | 0.73 / -4.29 | +0.36 [-3.54, 4.42] | +0.41 [-5.82, 4.62] |
| S_ext | reference | 6.73 [3.88, 13.20] | 17.02 [7.61, 27.66] | 17.02 [7.61, 27.66] | -4.36 / -17.02 | +11.12 [-0.37, 22.22] | +11.17 [-1.37, 22.23] |
| O_ext | oracle | 12.65 [5.56, 15.74] | 19.00 [14.89, 30.81] | 19.00 [14.89, 30.81] | -12.65 / -19.00 | +13.10 [8.09, 23.46] | +13.15 [7.40, 23.56] |
| O_hid1 | oracle | 5.65 [3.51, 7.10] | 5.06 [3.55, 7.13] | 5.65 [3.85, 7.50] | 1.98 / -2.00 | -0.24 [-5.28, 2.62] | -0.20 [-7.28, 1.89] |
| O_hid2 | oracle | 0.54 [0.20, 1.78] | 1.71 [0.96, 2.98] | 1.71 [0.96, 2.98] | 0.05 / -0.27 | -4.18 [-9.61, -0.94] | -4.14 [-12.16, -1.76] |

Table 2.1l, the leave-one-category-out procedure in each group: GT masks, rung B, all items of the group, T0, population all (`stage2/readouts_a42/group_procedures.csv`; a read-out, no verdict).

| group | scenes | folds | procedure score [95 %] | blend score (C1) of the group | procedure minus blend [95 %] | signed ip / v3b | in-sample choice |
|---|---|---|---|---|---|---|---|
| inflating5 | 11 | 5 | 15.93 [13.72, 34.33] | 14.82 | +1.11 [-2.52, 20.09] | -9.05 / -8.82 | `R8/V_sil/MED/w0.75` |
| others | 35 | 16 | 5.99 [4.62, 10.47] | 5.85 | +0.14 [-5.12, 2.28] | -1.05 / -1.45 | `R7/V_close/MED/w0.75` |

In the five categories (GT masks, rung B, all items of the group, T0; `stage2/readouts_a42/group_tables_plain.csv`) plane closing scores 12.10 [3.57, 22.67], the blend 14.82 [4.38, 23.37] and the shipped gate 16.59 [9.28, 50.68]; the nine pure candidates score between `R7|V_close|MED` 21.94 [15.01, 46.60] and `R7|V_sil|MED` 42.70 [21.67, 77.02], the nine blended candidates between `R8|V_sil|MED|w0.75` 12.76 [8.18, 32.96] and `R8|V_mesh|MED|w0.75` 16.48 [12.41, 27.61]. In the other 16 categories plane closing scores 5.90 [3.38, 11.16], the blend 5.85 [4.42, 13.84] and the shipped gate 15.86 [10.53, 22.68]; the nine pure candidates score between `R8|V_mesh|SIL` 8.98 [7.43, 14.00] and `R7|V_sil|MED` 15.91 [10.92, 19.30], the nine blended candidates between `R7|V_close|MED|w0.75` 5.88 [4.62, 9.53] and `E0i|V_close|MED|w0.75` 8.39 [4.97, 12.04]. What intervals over five clusters are worth: in the group of the five categories each of the 10 000 draws resamples five clusters (11 scenes in all) and the leave-one-category-out procedure has 5 folds (2 folds for the 5 scenes of 20 mL and above); one item with a very large error decides a draw: the score of the pure `R7|V_mesh|MED` in this group is 37.14 [24.63, 871.02] (GT masks, rung B, all items of the group, T0). The intervals of this group show the spread of a handful of foods; they are not a measure of the size of an effect.

**2b. The guard against inflation.** For R7 and R8, each composition and aggregate: the same arm with every view whose placed solid exceeds 3 times E0's placed solid on that view replaced, before the aggregate is taken, by E0i's value of the same composition on that view (with E0i's silhouette agreement and residual); a view is replaced only when the ratio is strictly above the factor. 40 guarded arms (2 fits x 5 compositions x 4 aggregates), pure and blended, labelled "guarded (read-out; defined after run 2's truth-free read-out)". It is no candidate. The guard replaces 230 of the 3296 valid views of R7 (in 65 cells) and 207 of the 3296 valid views of R8 (in 66 cells), by category (`stage2/readouts_a42/guard_counts_by_category.csv`):

Table 2.1m, the views replaced by the guard, by fit and category (`stage2/readouts_a42/guard_counts_by_category.csv`; the factor is 3.0).

| fit | category | views replaced by E0i's value |
|---|---|---|
| R7 | asparagus | 50 |
| R7 | broccoli | 1 |
| R7 | chicken breast | 1 |
| R7 | chicken thighs | 5 |
| R7 | edamame | 17 |
| R7 | green bean | 70 |
| R7 | melons | 24 |
| R7 | peach | 5 |
| R7 | yeast bread | 57 |
| R8 | asparagus | 42 |
| R8 | carrot | 1 |
| R8 | chicken breast | 2 |
| R8 | chicken thighs | 5 |
| R8 | cucumber | 3 |
| R8 | edamame | 5 |
| R8 | green bean | 61 |
| R8 | melons | 18 |
| R8 | peach | 4 |
| R8 | yeast bread | 66 |

Table 2.1n, the guarded arms next to the unguarded ones, for the eight arms of the candidate list that are R7 or R8 with V_mesh MED, V_mesh SIL, V_close MED and V_sil MED, pure and blended: GT masks, rung B, all 46 items, T0 (`stage2/readouts_a42/guard_tables.csv`; the unguarded rows are the candidates' own rows; the guarded rows are labelled "guarded (read-out; defined after run 2's truth-free read-out)").

| config | guard | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| R7/V_mesh/MED | unguarded | 9.33 [6.56, 11.86] | 12.49 [8.42, 20.18] | 12.49 [9.31, 20.18] | -4.43 / -4.99 | +4.82 [-2.00, 13.14] | +5.52 [-4.50, 12.97] |
| R7/V_mesh/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 9.35 [6.56, 12.41] | 11.54 [7.54, 18.22] | 11.54 [8.87, 18.22] | -6.18 / -8.50 | +3.87 [-2.14, 11.40] | +4.57 [-4.75, 11.22] |
| R7/V_mesh/MED/w0.75 | unguarded | 8.45 [5.50, 12.53] | 6.44 [4.26, 8.06] | 8.45 [5.90, 12.69] | -2.29 / -0.37 | +0.78 [-2.60, 4.55] | +1.48 [-4.47, 4.50] |
| R7/V_mesh/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 8.52 [5.50, 11.90] | 6.44 [4.14, 8.20] | 8.52 [5.87, 11.90] | -3.03 / -3.23 | +0.86 [-2.04, 4.54] | +1.55 [-4.09, 4.19] |
| R7/V_mesh/SIL | unguarded | 8.43 [6.47, 10.80] | 10.08 [7.26, 17.02] | 10.08 [8.42, 17.02] | -5.51 / -7.22 | +2.41 [-2.51, 10.02] | +3.11 [-4.95, 9.85] |
| R7/V_mesh/SIL/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 8.43 [6.47, 10.91] | 10.66 [8.03, 17.93] | 10.66 [8.65, 17.93] | -6.50 / -10.08 | +2.99 [-2.03, 11.12] | +3.69 [-4.73, 11.17] |
| R7/V_mesh/SIL/w0.75 | unguarded | 8.22 [5.74, 14.32] | 6.27 [3.98, 7.16] | 8.22 [5.97, 14.32] | -1.62 / -1.71 | +0.55 [-2.58, 4.76] | +1.25 [-4.59, 4.48] |
| R7/V_mesh/SIL/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.68 [4.81, 10.66] | 6.61 [4.20, 9.16] | 7.68 [5.10, 10.66] | -2.00 / -3.28 | +0.01 [-3.05, 2.90] | +0.70 [-5.24, 3.25] |
| R7/V_close/MED | unguarded | 7.75 [5.33, 12.11] | 10.87 [8.43, 15.69] | 10.87 [8.43, 15.69] | -4.99 / -10.23 | +3.21 [-2.44, 9.48] | +3.90 [-5.08, 9.07] |
| R7/V_close/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 7.75 [5.33, 12.11] | 10.87 [8.43, 15.88] | 10.87 [8.43, 15.88] | -4.99 / -10.23 | +3.21 [-2.44, 10.14] | +3.90 [-5.08, 9.62] |
| R7/V_close/MED/w0.75 | unguarded | 7.61 [4.49, 13.08] | 6.51 [5.31, 9.53] | 7.61 [5.54, 13.08] | -1.06 / -2.89 | -0.05 [-2.78, 3.16] | +0.64 [-4.29, 3.34] |
| R7/V_close/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.19 [4.49, 12.50] | 6.51 [5.31, 9.91] | 7.19 [5.54, 12.50] | -1.06 / -3.55 | -0.47 [-3.15, 2.52] | +0.22 [-4.48, 2.77] |
| R7/V_sil/MED | unguarded | 12.55 [10.01, 16.63] | 19.09 [15.54, 24.55] | 19.09 [15.54, 24.55] | -12.55 / -19.09 | +11.42 [5.28, 18.10] | +12.12 [3.86, 17.68] |
| R7/V_sil/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 12.75 [10.01, 18.02] | 20.42 [15.54, 27.41] | 20.42 [15.54, 27.41] | -12.75 / -20.42 | +12.75 [5.30, 20.05] | +13.45 [3.86, 19.81] |
| R7/V_sil/MED/w0.75 | unguarded | 7.83 [5.09, 13.55] | 8.08 [5.57, 10.68] | 8.08 [5.79, 13.55] | -3.93 / -5.07 | +0.41 [-2.94, 4.63] | +1.11 [-5.20, 5.41] |
| R7/V_sil/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.83 [5.08, 13.55] | 8.08 [5.79, 11.37] | 8.08 [5.83, 13.55] | -4.04 / -5.78 | +0.41 [-2.93, 4.82] | +1.11 [-5.04, 5.48] |
| R8/V_mesh/MED | unguarded | 10.54 [7.13, 12.63] | 13.40 [8.11, 16.06] | 13.40 [9.21, 16.06] | -5.53 / -6.50 | +5.74 [-0.64, 10.76] | +6.43 [-2.46, 9.89] |
| R8/V_mesh/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 10.05 [7.13, 11.69] | 10.33 [7.32, 15.33] | 10.33 [8.45, 15.33] | -6.42 / -8.68 | +2.66 [-1.60, 9.97] | +3.36 [-3.25, 9.31] |
| R8/V_mesh/MED/w0.75 | unguarded | 8.56 [5.17, 12.47] | 6.46 [3.77, 8.85] | 8.56 [5.94, 12.47] | -1.34 / -1.23 | +0.89 [-1.85, 4.41] | +1.59 [-3.67, 4.13] |
| R8/V_mesh/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.68 [5.11, 11.98] | 6.08 [3.66, 8.85] | 7.68 [5.24, 11.98] | -1.95 / -3.11 | +0.01 [-2.10, 2.53] | +0.71 [-4.67, 2.78] |
| R8/V_mesh/SIL | unguarded | 9.35 [6.65, 11.79] | 10.78 [8.51, 19.24] | 10.78 [8.68, 19.24] | -4.99 / -8.07 | +3.11 [-1.84, 10.97] | +3.80 [-3.65, 10.56] |
| R8/V_mesh/SIL/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 9.35 [6.65, 12.63] | 12.10 [8.51, 20.61] | 12.10 [8.68, 20.61] | -5.46 / -8.96 | +4.44 [-1.59, 13.94] | +5.13 [-3.15, 13.60] |
| R8/V_mesh/SIL/w0.75 | unguarded | 7.78 [5.62, 12.54] | 5.89 [3.82, 7.76] | 7.78 [5.62, 12.54] | -1.52 / -2.15 | +0.12 [-2.26, 4.30] | +0.81 [-4.54, 4.11] |
| R8/V_mesh/SIL/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.60 [5.62, 12.47] | 6.20 [3.82, 9.33] | 7.60 [5.62, 12.47] | -2.31 / -2.97 | -0.07 [-2.10, 3.27] | +0.63 [-4.54, 3.21] |
| R8/V_close/MED | unguarded | 8.20 [5.81, 12.98] | 10.69 [9.51, 14.52] | 10.69 [9.51, 14.56] | -3.91 / -10.24 | +3.02 [-1.18, 7.96] | +3.72 [-3.54, 7.38] |
| R8/V_close/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 8.20 [5.81, 13.21] | 10.69 [9.51, 15.10] | 10.69 [9.51, 15.18] | -3.91 / -10.24 | +3.02 [-1.18, 9.19] | +3.72 [-3.54, 8.74] |
| R8/V_close/MED/w0.75 | unguarded | 7.79 [4.72, 13.47] | 6.05 [4.09, 9.86] | 7.79 [4.92, 13.47] | -0.79 / -3.02 | +0.12 [-2.03, 3.14] | +0.81 [-3.09, 3.26] |
| R8/V_close/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 7.42 [4.92, 13.06] | 6.05 [4.09, 9.72] | 7.42 [5.26, 13.06] | -0.79 / -3.35 | -0.25 [-2.34, 2.63] | +0.45 [-3.52, 2.62] |
| R8/V_sil/MED | unguarded | 11.15 [8.83, 15.09] | 15.84 [11.64, 21.07] | 15.84 [11.64, 21.07] | -10.57 / -15.64 | +8.17 [2.49, 14.13] | +8.87 [0.88, 13.56] |
| R8/V_sil/MED/guarded | guarded (read-out; defined after run 2's truth-free read-out) | 11.68 [8.90, 15.09] | 16.75 [11.64, 22.25] | 16.75 [11.64, 22.25] | -10.97 / -15.84 | +9.08 [2.63, 15.73] | +9.78 [1.00, 15.06] |
| R8/V_sil/MED/w0.75 | unguarded | 8.58 [4.92, 12.20] | 7.33 [5.15, 9.67] | 8.58 [5.62, 12.20] | -3.68 / -4.31 | +0.91 [-2.36, 3.71] | +1.61 [-4.84, 3.76] |
| R8/V_sil/MED/guarded/w0.75 | guarded (read-out; defined after run 2's truth-free read-out) | 8.58 [5.11, 12.20] | 7.33 [5.30, 9.67] | 8.58 [5.87, 12.20] | -3.98 / -5.05 | +0.91 [-2.29, 3.75] | +1.61 [-4.72, 3.78] |

The guard's effect on the four pure V_mesh arms of R7 and R8 (unguarded minus guarded score, GT masks, rung B, all 46 items, T0; a positive number is a lower score with the guard; `stage2/readouts_a42/readouts_a42.json`): `R7|V_mesh|MED` +0.95; `R7|V_mesh|SIL` -0.58; `R8|V_mesh|MED` +3.07; `R8|V_mesh|SIL` -1.33. On the pure V_close arms the guarded minus the unguarded score is 0.0 for `R7|V_close|MED` and 7.1e-15 for `R8|V_close|MED`. For all eight pure arms of the candidate list, the score before and after the guard (guarded: "guarded (read-out; defined after run 2's truth-free read-out)"), pure and blended: `R7|V_mesh|MED` pure 12.49 to 11.54, blended 8.45 to 8.52; `R7|V_mesh|SIL` pure 10.08 to 10.66, blended 8.22 to 7.68; `R7|V_close|MED` pure 10.87 to 10.87, blended 7.61 to 7.19; `R7|V_sil|MED` pure 19.09 to 20.42, blended 8.08 to 8.08; `R8|V_mesh|MED` pure 13.40 to 10.33, blended 8.56 to 7.68; `R8|V_mesh|SIL` pure 10.78 to 12.10, blended 7.78 to 7.60; `R8|V_close|MED` pure 10.69 to 10.69, blended 7.79 to 7.42; `R8|V_sil|MED` pure 15.84 to 16.75, blended 8.58 to 8.58.

**2c. E0i on the two shape inputs** (A4.1 item 1). Run 2's E0i (the candidates' E0i, on the corrected single-wall surface of A4 item 3) and run 1's E0i ("first run, double-wall input": the raw double-wall mesh) side by side for the 20 E0i arms (5 compositions x 4 aggregates), with the paired difference of the score (run 2 minus run 1, the same draws), in every context (`stage2/readouts_a42/e0i_two_inputs.csv`, 240 rows). Table 2.1o is the primary context.

Table 2.1o, E0i on the two shape inputs: GT masks, rung B, all 46 items, T0 (`stage2/readouts_a42/e0i_two_inputs.csv`; the run 1 columns are a read-out, "first run, double-wall input").

| E0i arm | run 2 (candidates' E0i, corrected single-wall input): score [95 %] | run 1 (first run, double-wall input): score [95 %] | run 2 minus run 1 [95 %] |
|---|---|---|---|
| E0i/V_close/MED | 16.38 [12.99, 20.50] | 17.64 [14.59, 23.80] | -1.26 [-5.75, -0.02] |
| E0i/V_close/SIL | 12.99 [11.24, 18.16] | 16.66 [12.69, 20.41] | -3.67 [-6.07, 0.36] |
| E0i/V_close/BESTSIL | 9.84 [6.45, 13.30] | 12.09 [7.66, 18.43] | -2.25 [-6.30, 0.67] |
| E0i/V_close/BESTRES | 20.21 [13.78, 23.02] | 19.64 [14.12, 23.80] | +0.57 [-2.00, 4.35] |
| E0i/V_tight/MED | 36.67 [28.16, 45.40] | 41.08 [28.16, 50.42] | -4.41 [-9.07, 0.33] |
| E0i/V_tight/SIL | 30.88 [22.94, 38.99] | 34.69 [25.95, 43.14] | -3.81 [-8.60, 2.57] |
| E0i/V_tight/BESTSIL | 25.42 [15.25, 36.34] | 25.38 [16.19, 36.54] | +0.05 [-5.30, 4.82] |
| E0i/V_tight/BESTRES | 35.58 [26.23, 47.73] | 38.42 [25.83, 50.66] | -2.84 [-6.96, 0.34] |
| E0i/V_mesh/MED | 21.50 [11.32, 35.63] | 20.40 [10.04, 34.23] | +1.10 [-4.88, 3.08] |
| E0i/V_mesh/SIL | 20.86 [11.01, 32.14] | 19.55 [9.06, 30.97] | +1.31 [-4.65, 6.13] |
| E0i/V_mesh/BESTSIL | 13.54 [6.75, 21.43] | 18.16 [5.80, 22.20] | -4.62 [-9.38, 2.87] |
| E0i/V_mesh/BESTRES | 29.98 [19.41, 40.82] | 29.83 [17.72, 40.42] | +0.16 [-1.83, 2.03] |
| E0i/V_sil/MED | 33.36 [20.97, 40.68] | 34.47 [24.07, 41.25] | -1.11 [-8.34, 1.90] |
| E0i/V_sil/SIL | 25.03 [17.35, 33.61] | 28.28 [21.35, 38.40] | -3.25 [-8.09, 1.79] |
| E0i/V_sil/BESTSIL | 17.70 [11.88, 25.67] | 17.64 [10.11, 24.90] | +0.07 [-4.72, 3.66] |
| E0i/V_sil/BESTRES | 30.23 [22.26, 42.58] | 33.35 [23.57, 44.59] | -3.13 [-6.57, 1.57] |
| E0i/V_close_unclipped/MED | 16.38 [12.99, 20.50] | 17.64 [14.59, 23.80] | -1.26 [-5.75, -0.02] |
| E0i/V_close_unclipped/SIL | 12.99 [11.24, 18.16] | 16.66 [12.69, 20.41] | -3.67 [-6.07, 0.31] |
| E0i/V_close_unclipped/BESTSIL | 9.84 [6.45, 13.30] | 12.09 [7.66, 18.43] | -2.25 [-6.30, 0.67] |
| E0i/V_close_unclipped/BESTRES | 20.21 [13.78, 23.80] | 19.64 [14.12, 28.43] | +0.57 [-4.67, 4.35] |

For the candidates' arm `E0i|V_close|MED` (GT masks, rung B, all 46 items, T0; `stage2/readouts_a42/e0i_two_inputs.csv`): run 2 scores 16.38 [12.99, 20.50], run 1 ("first run, double-wall input") 17.64 [14.59, 23.80], and the paired difference run 2 minus run 1 is -1.26 [-5.75, -0.02]. The per-cell table (`stage2/readouts_a42/e0i_per_cell.csv`, 276 cells of both sensors, rungs B and NP and both mask sources) holds the absolute percentage error of `E0i|V_close|MED` in both runs and its difference run 2 minus run 1 (`ape_run2_minus_run1`) next to the truth-free per-cell ratios of `stage2/run2_vs_run1_cells.csv` (A4.1 item 1): the error of run 2 is lower than run 1's in 223 of the 276 cells, higher in 45 of the 276 cells and equal (the same volume in both runs) in 8 of the 276 cells.

### 2.1.8 The read-out run of run 1 ("first run, double-wall input")

Sources: `stage2/run1_readout/fit_table_gt_B_all46_all.csv`, `stage2/run1_readout/fit_verdict.json`, `stage2/run1_readout/fit_procedures.csv`, `stage2/fit_table_gt_B_all46_all.csv`

Everything in this section is a READ-OUT of the first run, "first run, double-wall input" (A4 item 6, A4.2 item 1 (ii)): the frozen scorer on the rows of run 1 whole, with the settings of the candidates' run. It names no candidate and enters no rule. The SAM x FIT arms of run 1 were fitted on the raw double-wall mesh (A4 item 1); the TRUEfit rows are not affected by it and are the TRUE x FIT rows of the stage in both runs.

Table 2.1p, "first run, double-wall input": GT masks, rung B, all 46 items, T0 (`stage2/run1_readout/fit_table_gt_B_all46_all.csv`; a read-out; the same rows as Table 2.1a; all 26 rows are present).

| config (first run, double-wall input) | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | score minus plane closing [95 %] | score minus blend [95 %] |
|---|---|---|---|---|---|---|---|
| E0i/V_close/MED | candidate | 10.17 [7.66, 15.05] | 17.64 [14.59, 23.80] | 17.64 [14.59, 23.80] | -9.16 / -17.64 | +9.98 [4.34, 17.98] | +10.67 [2.41, 17.49] |
| E0i/V_close/MED/w0.75 | candidate | 8.42 [4.74, 12.24] | 9.61 [5.64, 12.24] | 9.61 [6.63, 12.38] | -3.29 / -5.44 | +1.94 [-1.77, 5.80] | +2.64 [-3.84, 5.48] |
| R7/V_close/MED | candidate | 7.26 [5.04, 11.28] | 10.42 [7.45, 14.38] | 10.42 [7.85, 14.38] | -4.32 / -9.59 | +2.76 [-2.84, 9.09] | +3.45 [-5.16, 8.47] |
| R7/V_close/MED/w0.75 | candidate | 7.40 [4.54, 13.08] | 6.40 [5.30, 9.37] | 7.40 [5.37, 13.08] | -0.81 / -3.17 | -0.26 [-2.82, 3.10] | +0.43 [-4.42, 3.12] |
| R7/V_mesh/MED | candidate | 10.02 [5.28, 17.02] | 8.31 [6.68, 12.71] | 10.02 [6.88, 17.02] | 1.72 / 1.02 | +2.35 [-1.55, 8.75] | +3.05 [-2.61, 8.27] |
| R7/V_mesh/MED/w0.75 | candidate | 8.48 [3.50, 13.73] | 5.68 [3.23, 10.20] | 8.48 [3.96, 13.73] | -0.45 / 1.04 | +0.82 [-2.32, 4.64] | +1.51 [-4.10, 3.97] |
| R7/V_mesh/SIL | candidate | 10.05 [4.76, 16.07] | 7.73 [4.80, 16.42] | 10.05 [5.23, 16.44] | 1.40 / -1.15 | +2.38 [-2.07, 9.38] | +3.08 [-2.23, 9.31] |
| R7/V_mesh/SIL/w0.75 | candidate | 8.64 [3.96, 13.52] | 5.12 [2.61, 8.67] | 8.64 [5.13, 13.52] | -0.52 / 0.21 | +0.97 [-2.32, 4.33] | +1.67 [-4.48, 3.34] |
| R7/V_sil/MED | candidate | 8.49 [6.61, 15.95] | 14.63 [11.53, 22.50] | 14.63 [11.53, 22.50] | -7.98 / -14.63 | +6.96 [1.74, 15.77] | +7.66 [-0.58, 15.38] |
| R7/V_sil/MED/w0.75 | candidate | 7.50 [4.68, 12.46] | 6.98 [5.29, 9.51] | 7.50 [5.71, 12.46] | -3.03 / -4.37 | -0.16 [-3.28, 3.50] | +0.53 [-5.51, 3.95] |
| R8/V_close/MED | candidate | 7.92 [4.61, 12.62] | 10.27 [8.27, 12.35] | 10.27 [8.27, 12.81] | -2.18 / -8.61 | +2.60 [-2.26, 6.86] | +3.30 [-4.24, 6.18] |
| R8/V_close/MED/w0.75 | candidate | 7.70 [4.71, 13.43] | 5.95 [3.96, 9.69] | 7.70 [4.98, 13.43] | -0.62 / -2.89 | +0.03 [-1.94, 3.13] | +0.73 [-3.11, 3.09] |
| R8/V_mesh/MED | candidate | 11.25 [6.61, 16.69] | 8.04 [4.92, 12.32] | 11.25 [6.62, 16.69] | 3.89 / 0.96 | +3.58 [-1.12, 8.66] | +4.27 [-0.63, 8.42] |
| R8/V_mesh/MED/w0.75 | candidate | 8.08 [4.32, 13.39] | 5.43 [3.20, 7.56] | 8.08 [4.58, 13.39] | 0.63 / 0.28 | +0.41 [-2.79, 4.53] | +1.11 [-2.80, 4.13] |
| R8/V_mesh/SIL | candidate | 7.17 [5.02, 15.07] | 6.77 [4.50, 12.16] | 7.17 [5.12, 15.07] | 1.28 / -2.21 | -0.50 [-3.11, 7.23] | +0.20 [-2.67, 6.72] |
| R8/V_mesh/SIL/w0.75 | candidate | 7.96 [4.56, 13.34] | 5.96 [3.01, 10.34] | 7.96 [5.63, 13.34] | -0.08 / -0.51 | +0.29 [-1.19, 3.71] | +0.99 [-2.99, 3.50] |
| R8/V_sil/MED | candidate | 7.48 [5.57, 12.52] | 12.47 [8.69, 19.07] | 12.47 [8.69, 19.07] | -6.85 / -10.26 | +4.80 [-1.44, 12.24] | +5.50 [-2.81, 11.85] |
| R8/V_sil/MED/w0.75 | candidate | 8.14 [5.27, 11.51] | 6.26 [4.64, 8.37] | 8.14 [5.96, 11.51] | -2.75 / -3.38 | +0.47 [-2.45, 3.04] | +1.17 [-4.86, 3.09] |
| plane/stock | baseline | 7.67 [3.11, 12.10] | 5.83 [3.07, 8.94] | 7.67 [4.12, 12.10] | 0.65 / -0.12 | +0.00 [0.00, 0.00] | +0.70 [-3.27, 2.51] |
| blend/w0.75 | baseline | 6.97 [4.41, 14.82] | 6.04 [4.42, 9.85] | 6.97 [4.90, 14.82] | 3.59 / 2.29 | -0.70 [-2.51, 3.27] | +0.00 [0.00, 0.00] |
| stock/stock | baseline | 16.09 [10.70, 22.74] | 12.26 [10.39, 16.05] | 16.09 [10.92, 22.74] | 12.68 / 10.50 | +8.42 [3.52, 12.11] | +9.12 [4.37, 11.29] |
| S_hid | reference | 7.21 [3.91, 11.31] | 6.69 [4.83, 11.36] | 7.21 [5.89, 11.43] | 0.73 / -4.34 | -0.45 [-4.43, 4.47] | +0.24 [-6.37, 4.60] |
| S_ext | reference | 12.56 [5.46, 24.80] | 20.40 [9.96, 32.04] | 20.40 [10.02, 32.04] | -9.73 / -20.40 | +12.73 [1.98, 25.01] | +13.42 [1.95, 24.65] |
| O_ext | oracle | 12.75 [7.68, 16.52] | 19.79 [17.09, 31.25] | 19.79 [17.09, 31.25] | -12.75 / -19.79 | +12.12 [7.89, 23.60] | +12.81 [6.94, 23.83] |
| O_hid1 | oracle | 6.04 [4.53, 11.52] | 5.77 [4.06, 8.02] | 6.04 [4.82, 11.52] | 1.37 / -1.97 | -1.63 [-5.51, 3.10] | -0.93 [-8.00, 2.81] |
| O_hid2 | oracle | 1.25 [0.41, 2.40] | 2.49 [1.31, 3.78] | 2.49 [1.31, 3.78] | 0.02 / -0.38 | -5.18 [-9.84, -1.36] | -4.48 [-12.54, -2.10] |

Table 2.1q, the pick and the scorer's label on the rows of run 1, "first run, double-wall input" (`stage2/run1_readout/fit_verdict.json`; GT masks, rung B, all 46 items, T0; a read-out, not a verdict of section 0.8).

| quantity | value | key in the file |
|---|---|---|
| label of the scorer on the rows of run 1 (first run, double-wall input; a read-out, not a verdict) | **NULL** | verdict/label |
| pick on all items (first run, double-wall input) | `R8/V_mesh/SIL` | verdict/chosen_on_gt |
| picks in the leave-one-category-out folds (first run, double-wall input) | `R8/V_mesh/SIL` in 11, `R7/V_close/MED/w0.75` in 10 | procedure_primary/chosen_per_fold |
| procedure score [95 %] (first run, double-wall input) | 11.63 [7.40, 17.66] | procedure_primary/score, score_lo, score_hi |
| procedure score and the blend's score (C1) (first run, double-wall input) | 11.63 and 6.97 | verdict/score, verdict/c1_score |
| paired difference procedure minus blend [95 %] (first run, double-wall input) | +4.66 [-0.48, 8.60] | verdict/diff, diff_lo, diff_hi |
| signed medians under iphone_v2 / lidar_v3b (first run, double-wall input) | -0.48 / -1.76 | procedure_primary/signed |
| improves / wrong_side / bias_ok / chain_ok (first run, double-wall input) | false / false / true / true | verdict/improves, wrong_side, bias_ok, chain_ok |

Next to the candidates' run (score, GT masks, rung B, all 46 items, T0; `stage2/fit_table_gt_B_all46_all.csv` for run 2 and `stage2/run1_readout/fit_table_gt_B_all46_all.csv` for "first run, double-wall input"), run 2 / first run, double-wall input: `E0i|V_close|MED` 16.38 / 17.64; `E0i|V_close|MED|w0.75` 9.49 / 9.61; `R7|V_close|MED` 10.87 / 10.42; `R7|V_close|MED|w0.75` 7.61 / 7.40; `R7|V_mesh|MED` 12.49 / 10.02; `R7|V_mesh|MED|w0.75` 8.45 / 8.48; `R7|V_mesh|SIL` 10.08 / 10.05; `R7|V_mesh|SIL|w0.75` 8.22 / 8.64; `R7|V_sil|MED` 19.09 / 14.63; `R7|V_sil|MED|w0.75` 8.08 / 7.50; `R8|V_close|MED` 10.69 / 10.27; `R8|V_close|MED|w0.75` 7.79 / 7.70; `R8|V_mesh|MED` 13.40 / 11.25; `R8|V_mesh|MED|w0.75` 8.56 / 8.08; `R8|V_mesh|SIL` 10.78 / 7.17; `R8|V_mesh|SIL|w0.75` 7.78 / 7.96; `R8|V_sil|MED` 15.84 / 12.47; `R8|V_sil|MED|w0.75` 8.58 / 8.14; references: `plane|stock` 7.67 / 7.67; `blend|w0.75` 6.97 / 6.97; `stock|stock` 16.09 / 16.09.

### 2.1.9 The planner's expectations

Sources: `stage2/readouts_a42/readouts_a42.json`

The expectations of A4.2 item 3 and of section 0.10 (Q3) were turned into rules in the code of the read-outs module before the event (its docstring, `judge` and `judge_height`): the primary context (GT masks, rung B, T0, all items, population all); the score is the worse sensor's median; "above" and "worse than" are strict and "within" is inclusive; E5 and E7 as in Table 2.1r. The code applied the rules to the committed tables; the verdicts below are the code's (`expectations` in `stage2/readouts_a42/readouts_a42.json`). Of the nine expectations (E1 to E7, T1 and the height read-out of A3 item 4) four HELD (E1, E6, E7 and the height read-out) and five FAILED (E2, E3, E4, E5 and T1). Nothing is explained away below: for each, the numbers are given and the text stops.

Table 2.1r, the planner's expectations and the code's verdicts (`stage2/readouts_a42/readouts_a42.json`, key `expectations`; the thresholds are the file's `threshold`, `limit` and `plane_closing` entries).

| id | expectation (A4.2 item 3 and section 0.10, abbreviated from the planner's text) | the code's reading (written before the event) | verdict (the code's) |
|---|---|---|---|
| E1 | A4.2 item 3: the verdict is NULL or WORSE: no candidate's procedure score beats the owner's blend with an interval that excludes 0 | the label is NULL or WORSE and `improves` is false | HELD |
| E2 | A4.2 item 3: the pure arms that take the shape's own volume (R7 and R8 with V_mesh) score above 15 % | each of the four pure V_mesh arms of R7 and R8 (MED, SIL) scores above 15.0 | FAILED |
| E3 | A4.2 item 3: the V_close compositions land within 1.5 points of the blend, on either side | each pure V_close arm (E0i, R7, R8; MED) is within 1.5 of C1, inclusive | FAILED |
| E4 | A4.2 item 3: the blended candidates land within 1 point of plane closing | each of the nine blended candidates is within 1.0 of C2, inclusive | FAILED |
| E5 | A4.2 item 3: the guarded read-out improves R7 and R8 with V_mesh by more than 2 points | each of the four pure V_mesh arms of R7 and R8 (MED, SIL) improves by more than 2.0 (unguarded minus guarded score) | FAILED |
| E6 | A4.2 item 3: the guarded read-out leaves the V_close arms within 0.5 points | each pure V_close arm of R7 and R8 (MED) changes by at most 0.5 | HELD |
| E7 | A4.2 item 3: in the five inflating categories every pure fitted arm is worse than plane closing | each of the nine pure candidates scores strictly above plane closing's score in the five categories (12.10) | HELD |
| T1 | section 0.10 (Q3): I expect R1 with the true shape to be below 5 % at rung B | `TRUEfit-R7/V_mesh` scores below 5.0 | FAILED |
| A3 item 4 | the 8-parameter fit loses height with the true shape, more under lidar_v3b; the 7-parameter fit less (direction and order) | R8 negative under both sensors, v3b below ip, R7 above R8 under each sensor | HELD |
| A3 item 4 | the size of the loss: about 0.8 mm / 2 % (iphone_v2) and 2.4 mm / 6 % (lidar_v3b) for the 8-parameter fit | the predicted value lies inside the interval of the measured median (mm and per cent separately) | HELD |

Table 2.1s, the numbers behind the verdicts (`stage2/readouts_a42/readouts_a42.json`, key `expectations`; GT masks, rung B, all 46 items, T0; for E7 the five inflating categories; each row is one entry of the file).

| id | arm | quantity | value |
|---|---|---|---|
| E1 | `R7/V_close/MED/w0.75` (the pick) | procedure score; paired difference to C1 [95 %] | 7.61; +0.64 [-4.29, 3.34] |
| E2 | `R7/V_mesh/MED` | score | 12.49 |
| E2 | `R7/V_mesh/SIL` | score | 10.08 |
| E2 | `R8/V_mesh/MED` | score | 13.40 |
| E2 | `R8/V_mesh/SIL` | score | 10.78 |
| E3 | `E0i/V_close/MED` | score minus C1 | +9.41 |
| E3 | `R7/V_close/MED` | score minus C1 | +3.90 |
| E3 | `R8/V_close/MED` | score minus C1 | +3.72 |
| E4 | `E0i/V_close/MED/w0.75` | score minus C2 | +1.83 |
| E4 | `R7/V_mesh/MED/w0.75` | score minus C2 | +0.78 |
| E4 | `R7/V_mesh/SIL/w0.75` | score minus C2 | +0.55 |
| E4 | `R7/V_close/MED/w0.75` | score minus C2 | -0.05 |
| E4 | `R7/V_sil/MED/w0.75` | score minus C2 | +0.41 |
| E4 | `R8/V_mesh/MED/w0.75` | score minus C2 | +0.89 |
| E4 | `R8/V_mesh/SIL/w0.75` | score minus C2 | +0.12 |
| E4 | `R8/V_close/MED/w0.75` | score minus C2 | +0.12 |
| E4 | `R8/V_sil/MED/w0.75` | score minus C2 | +0.91 |
| E5 | `R7/V_mesh/MED` | gain of the guard (unguarded minus guarded score) | +0.95 |
| E5 | `R7/V_mesh/SIL` | gain of the guard (unguarded minus guarded score) | -0.58 |
| E5 | `R8/V_mesh/MED` | gain of the guard (unguarded minus guarded score) | +3.07 |
| E5 | `R8/V_mesh/SIL` | gain of the guard (unguarded minus guarded score) | -1.33 |
| E6 | `R7/V_close/MED` | guarded minus unguarded score | 0.0 |
| E6 | `R8/V_close/MED` | guarded minus unguarded score | 7.1e-15 |
| E7 | `E0i/V_close/MED` | score in the five categories | 25.80 |
| E7 | `R7/V_mesh/MED` | score in the five categories | 37.14 |
| E7 | `R7/V_mesh/SIL` | score in the five categories | 26.03 |
| E7 | `R7/V_close/MED` | score in the five categories | 21.94 |
| E7 | `R7/V_sil/MED` | score in the five categories | 42.70 |
| E7 | `R8/V_mesh/MED` | score in the five categories | 30.26 |
| E7 | `R8/V_mesh/SIL` | score in the five categories | 24.79 |
| E7 | `R8/V_close/MED` | score in the five categories | 23.79 |
| E7 | `R8/V_sil/MED` | score in the five categories | 40.29 |
| T1 | `TRUEfit-R7/V_mesh` | score (the arm of the rule) | 8.88 |
| T1 | `TRUEfit-E0i/V_close` | TRUE x FIT score (listed with the rule's arm) | 19.88 |
| T1 | `TRUEfit-E0i/V_close_unclipped` | TRUE x FIT score (listed with the rule's arm) | 21.07 |
| T1 | `TRUEfit-E0i/V_mesh` | TRUE x FIT score (listed with the rule's arm) | 30.26 |
| T1 | `TRUEfit-E0i/V_sil` | TRUE x FIT score (listed with the rule's arm) | 32.98 |
| T1 | `TRUEfit-E0i/V_tight` | TRUE x FIT score (listed with the rule's arm) | 41.21 |
| T1 | `TRUEfit-R7/V_close` | TRUE x FIT score (listed with the rule's arm) | 8.13 |
| T1 | `TRUEfit-R7/V_close_unclipped` | TRUE x FIT score (listed with the rule's arm) | 8.13 |
| T1 | `TRUEfit-R7/V_mesh` | TRUE x FIT score (listed with the rule's arm) | 8.88 |
| T1 | `TRUEfit-R7/V_sil` | TRUE x FIT score (listed with the rule's arm) | 12.71 |
| T1 | `TRUEfit-R7/V_tight` | TRUE x FIT score (listed with the rule's arm) | 21.67 |
| T1 | `TRUEfit-R8/V_close` | TRUE x FIT score (listed with the rule's arm) | 7.81 |
| T1 | `TRUEfit-R8/V_close_unclipped` | TRUE x FIT score (listed with the rule's arm) | 7.81 |
| T1 | `TRUEfit-R8/V_mesh` | TRUE x FIT score (listed with the rule's arm) | 9.41 |
| T1 | `TRUEfit-R8/V_sil` | TRUE x FIT score (listed with the rule's arm) | 14.01 |
| T1 | `TRUEfit-R8/V_tight` | TRUE x FIT score (listed with the rule's arm) | 20.60 |
| A3 item 4 | R8, iphone_v2 | predicted / measured height difference, mm; per cent | -0.8 / -0.93 mm; -2.0 / -2.36 % |
| A3 item 4 | R8, lidar_v3b | predicted / measured height difference, mm; per cent | -2.4 / -2.96 mm; -6.0 / -6.18 % |

In the primary context (GT masks, rung B, all 46 items, T0): E1 HELD: the label is NULL and the flag `improves` is not set, with the paired difference +0.64 [-4.29, 3.34]. E2 FAILED: the four pure V_mesh arms score 12.49, 10.08, 13.40 and 10.78 (R7 MED, R7 SIL, R8 MED, R8 SIL) against the threshold 15.0. E3 FAILED: the differences to C1 of the three pure V_close arms are +9.41 (E0i), +3.90 (R7) and +3.72 (R8) against the limit 1.5. E4 FAILED: the differences to C2 of the nine blended candidates run from -0.05 (`R7|V_close|MED|w0.75`) to +1.83 (`E0i|V_close|MED|w0.75`) against the limit 1.0; the largest of the other eight is +0.91 (`R8|V_sil|MED|w0.75`). E5 FAILED: the guard's effect on the four pure V_mesh arms (unguarded minus guarded score) is `R7|V_mesh|MED` +0.95; `R7|V_mesh|SIL` -0.58; `R8|V_mesh|MED` +3.07; `R8|V_mesh|SIL` -1.33 against the threshold 2.0. E6 HELD: the guarded minus the unguarded score of the two pure V_close arms is 0.0 and 7.1e-15 against the limit 0.5. E7 HELD: in the five inflating categories the lowest score of the nine pure candidates is 21.94 (`R7|V_close|MED`) against plane closing's 12.10. T1 FAILED: `TRUEfit-R7|V_mesh` scores 8.88 against the threshold 5.0; the smallest of the 15 TRUE x FIT scores is 7.81 (`TRUEfit-R8|V_close`; `TRUEfit-R8|V_close_unclipped` has the same value, 7.81). The height read-out HELD (section 2.1.6).

Quoted next to their numbers, not graded. (a) A2 item 8, the planner's (quoted, not graded by the worker): "TRUE x FIT at rung B between 3 and 8 %: the fit cannot be better than the points and silhouettes it is given, and section 1 says the scan's surface is where the error is. The best deployable arm (I expect R8 x V_mesh, with SIL or MED) between 5 and 9 %, so close to plane closing and the owner's blend, with the blended version a little lower; a clear gain over the owner's blend (an interval that excludes 0) I consider possible but not likely at rung B, and likely at rung NP." Next to it (score, GT masks, rung B, all 46 items, T0; `stage2/fit_table_gt_B_all46_all.csv` and `stage2/fit_table_gt_NP_all46_all.csv`): TRUE x FIT at rung B: E0i 19.88 [14.81, 23.54], R7 8.13 [6.14, 12.61], R8 7.81 [5.31, 13.19] (E0i, R7, R8) for V_close, E0i 30.26 [22.50, 40.73], R7 8.88 [5.77, 13.59], R8 9.41 [5.59, 13.23] (E0i, R7, R8) for V_mesh and E0i 32.98 [23.84, 44.91], R7 12.71 [10.01, 23.22], R8 14.01 [7.18, 18.51] (E0i, R7, R8) for V_sil; the deployable R8 x V_mesh arms at rung B: `R8|V_mesh|SIL` 10.78 [8.68, 19.24] pure and 7.78 [5.62, 12.54] blended, `R8|V_mesh|MED` 13.40 [9.21, 16.06] pure and 8.56 [5.94, 12.47] blended; candidates whose paired difference to the blend has an interval wholly below 0: 0 of the 18 at rung B (Table 2.1a) and 0 of the 18 at rung NP (Table 2.1b). (b) A3 item 8 is quoted with its numbers in section 2.1.5; A3 item 4 is judged in section 2.1.6. (c) Section 0.10: Q1, Q2 and Q5 belong to stage 1a and are quoted in section 1 without a threshold; Q4 states no confident expectation. The planner gave no threshold for these, so nothing is judged here.

### 2.1.10 Not verified, and the limits

Sources: `stage2/fit_procedures.csv`, `stage2/fit_gates_run2.json`, `stage2/readouts_a42/readouts_a42.json`

* The evidence is limited: 46 items in 21 categories (the 21 folds of the leave-one-category-out procedure), one scoring (B = 10 000 draws, seed 20261206, category-clustered; the same draws in every table, no second seed), wide intervals, and a verdict with one degree of freedom of selection (18 candidates, the pick made inside the folds). The label NULL is the rule's own (section 0.8): the interval of the paired difference to the blend includes 0.
* The two groups of categories (11 and 35 scenes) and the guard were defined after run 2's truth-free read-out and before any error of a fitted volume was compared with the truth; they are read-outs, no candidate, and their definitions were not changed after the first look. The group of the five categories has five clusters; its intervals are not a measure of the size of an effect (section 2.1.7).
* The TRUE x FIT rows are run 1's (single-wall true shape, three seeds); the SAM x FIT rows of the candidates' run are run 2's. The tables headed "first run, double-wall input" are a read-out of run 1's SAM x FIT rows on the raw double-wall mesh, which A4 item 1 found to be a wrong input for the fit library.
* Simulated renders, not photographs; SAM 3D's pointmap used the iphone_v2 depth for both sensors (section 0.11); the chain-mask context and the chain-mask condition are the scorer's own (section 0.8); the 10 views that are not valid (3 distinct meshes of yeast bread, scene s998076; `stage2/fit_gates_run2.json`) are in no fitted aggregate.
* The tolerances of the read-outs module's own checks (section 2.1.1; `stage2/readouts_a42/readouts_a42.json`): the largest relative difference between the unguarded recomputation from the cell files and the committed rows is 3.3e-14, and the largest absolute difference between the guard run and the scorer's own plain tables is 7.1e-15.
* No independent re-derivation of the numbers of this section existed when it was written; section 0.9 item 5 asks for one, it is separate work, and its result is not part of this section.
* No held-out set was touched and nothing of a sealed set was opened: the inputs of the event are the committed row files of the 46 DEV foods and the cell files of run 2.
* What had been seen before this record: the scoring worker who ran the event saw only the lines the tools print (the scorer's own verdict line, the judgement lines of part C and the technical flags), opened no table, explained nothing and tuned nothing. The tables of this section were first read by the worker who wrote it, in the order of the layout that the planner had fixed beforehand (no row was chosen by outcome).
* What was not checked: the number check reads decimal numbers and the integer claims, not words: a changed label (NULL, HELD, FAILED, true, false) or configuration name is not caught by it (one flag of the verdict table changed in a copy of the section passed the check); the words of the verdict tables are compared with the files by `pipeline/tests/test_s3f_doc21.py`. The number check covers every decimal number of this section and the integer counts of its claims file; the counts it cannot compute (the numbers of HELD and FAILED verdicts, that all 21 folds pick the same arm, the 4140 TRUEfit rows and their 15 arms in each cell, the split of the 38 deliberate defects by file, the picks per fold of the read-out run, the cells with a lower or higher error of E0i) are checked by the tests of the section (`pipeline/tests/test_s3f_doc21.py`). The guard of the read-outs module was verified against the cell files of run 2 and against the counts of stage 2e, not against a second implementation. The scorer and the module were not run again for this record; the tables are the committed ones. The 276 cell files themselves were not opened for this record.
