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
