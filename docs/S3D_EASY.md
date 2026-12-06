# SAM 3D shape completion on the EASY single-food set (track MAIN/s3deasy)

## 0. Declared before any SAM 3D volume of an EASY-single item is read (planner, 2026-12-05)

**0.1 Question.** The owner asked what became of the SAM 3D reconstruction. Its record in this project: 3.9 % / 5.2 % mean error on four real item-scans at the midterm, with design choices made while looking at those scans (`results/sam3d_real/improvements/REPORT.md`); then rejected on held-out simulated data in every use: as the volume on plated scenes it was 11.8 [4.9, 18.6] points worse than the shipped estimate (`results/sam3d_plated/RESULTS.md`), as features of the learned correction it had no effect (`docs/CORRECTION_REFIT.md` A), as the completion of the unseen underside it gained on bowls only (`docs/SPLAT_FUSION.md` stage C). It has never been measured on single compact foods alone on a plate with the present pipeline, which is the case the model is built for and the case of the midterm scans. Questions: (Q1) on the EASY-single DEV objects at the standard capture, does a SAM 3D arm, alone or blended with plane closing, give a lower volume error than plane closing (the best simple estimator there: 7.7 % / 5.8 % median error under the two sensor models)? (Q2) how much could ANY completion prior gain there (an oracle ceiling)?

**0.2 The planner's expectation, stated before the result.** No gain over plane closing: (a) an oracle test of November found that even the true mesh as the prior for the hidden region did not beat the carve with its hidden-volume model on single MetaFood3D objects (3.47 against 3.18; `RESEARCH_HISTORY.md`, sam3d_fuse); (b) SAM 3D's shape error on synthetic renders was large (extent-scaled median signed error -39.7 % on the NV-3D pilot); (c) the simulator's renders are not photographs. A result against this expectation needs the checks of 0.7 before it is believed.

**0.3 Data and discipline.** DEV objects only: the 46 DEV scenes of rounds 1 to 2b of `docs/VOL_DIAL.md` (the five DEV scenes restored later, s998044, s998050, s998053, s998054, s998064, may be run as "added later"; no choice uses them). Capture T0 only (the owner's standard capture). Rung B is primary; rungs P and NP are read-outs for the steps that use poses or depth. Sensors iphone_v2 and lidar_v3b nominal: the RGB frames are shared, so SAM 3D runs once per view and mask source and the metric scale is computed per sensor. GT masks are primary; the chain's masks (the SAM 3 dump of round 1) second. No TEST scene, list or row is opened. Nothing under `pipeline/foodscan/` is edited. One GPU job at a time, logged before submission. No dataset render, mesh or SAM 3D output mesh in git.

**0.4 Arms** (each defined exactly in the worker's reading before any score; settings are taken from the earlier studies and are not tuned here, except the blend weight):
- **S_ext**: SAM 3D (`pm` mode of the existing runner) on K = 8 frames of the T0 scan, chosen without truth by a rule the worker fixes before running (spread in azimuth, the item's mask large and not cut by the image border); each output mesh is scaled to the item's fused LiDAR extent (the extent matching of the midterm report, method a); the volume is the median over the K frames.
- **S_fuse**: SDF fusion of the K extent-scaled meshes in the world frame (midterm method d).
- **S_mid**: the mean of S_fuse and the hull x LiDAR height-map estimate (midterm method h, the midterm's reported best); the hull x height-map estimate alone is reported too (midterm method f; it uses no SAM 3D).
- **S_hid**: the pipeline's observed volume with the unseen part taken from the SAM 3D shape instead of the hidden-volume model (the primary completion rule of `docs/SPLAT_FUSION.md` stage C with raw-crop inputs).
- **Blends**: the log-blend of each S arm with plane closing of the same scan, w in {0.25, 0.5, 0.75} (convention of `docs/VOL_DIAL.md` A5 item 3).
- **O_hid** (no GPU; the ceiling): the carve volume with its hidden-volume model replaced by the TRUE unseen volume from the round-1 budget rows (the components that model stands for), and a second version with the shell term also replaced by its true value; reported at T0, T2 and T6. It bounds what any completion prior can reach on the carve path. If the budget rows allow the same for plane closing (its underside term replaced by the true volume under the height field), report it as O_plane.
- **Baselines** from the round-1 rows on the same items: plane|stock, BL|w0.75 (the owner's frozen primary of `docs/VOL_DIAL.md` A7), stock|stock (the shipped gate), carve|stock. Where the harness recomputes one of them it must reproduce the round-1 volume to 1e-6 mL.

**0.5 Metrics.** As `docs/VOL_DIAL.md` 0.4 and 0.7: median APE per sensor, the score = the worse sensor's median, signed median, p90; populations all and 20 mL and above; category-clustered bootstrap intervals (B = 10 000); leave-one-category-out with the rule of 0.7 for anything chosen from a grid (the arm among the S arms, the blend weight).

**0.6 Verdict rule, fixed now.** Primary comparison: the best S arm or blend (chosen by the rule of 0.7 under leave-one-category-out) minus plane|stock, paired on the same items, GT masks, rung B, T0: the score difference with its interval. CANDIDATE if the interval excludes 0 on the improving side AND the signed median is within +-2 % under both sensors AND with the chain's masks the arm is not worse than plane closing by more than 1.0 point. NULL if the interval includes 0. WORSE if it excludes 0 on the wrong side. A CANDIDATE is not adopted by this track: the planner would freeze it by a dated amendment of `docs/VOL_DIAL.md` for a second, labelled TEST scoring. The four real cells (kiwi and sweet potato in two weighed scans, the scans of the midterm study) are run under every S arm as a check and reported; they select nothing. For Q2 no verdict rule: the ceiling is reported next to plane closing with intervals, and the planner reads it.

**0.7 Checks before a positive result is believed.** (1) The scale step uses no truth (the extent comes from the LiDAR only): a unit test with a mesh of known volume. (2) Leak check: no GT mesh, GT volume or GT mask enters an arm run with the chain's masks; no true volume enters any S arm at all. (3) The result holds at rungs P and NP and under both sensors. (4) A per-category table and the convex / concave split of round 2b. (5) An independent re-derivation of the headline numbers from the item rows by a second agent.

**0.8 Cost cap.** 3 GPU-hours for the DEV run (expected about 1 hour: 46 scenes x 8 frames x 2 mask sources at about 5 s per view, plus model loads); the real cells in addition (about 0.2 h, or none if the midterm outputs can be reused).

## A. Amendments (dated; planner's text, verbatim)

**A1 (2026-12-05, planner, before any SAM 3D output of an EASY-single item exists).** The owner asked whether this test repeats the reconstruction and the fit of the midterm report for each food. To make it the same: (1) K = 12 frames per item instead of 8 (the midterm's headline numbers are its 12-frame column); the frames are chosen by the same truth-free rule among the 24 frames of the standard capture. (2) One more arm as a read-out, **S_raw**: the median over the K frames of the SAM 3D mesh volume at SAM 3D's own scale, with no extent matching (the midterm's baseline `pm/raw`). (3) The arms keep the midterm's settings exactly where the midterm code states them (extent matching as in method a; the SDF fusion of method d with its grid; the hull of method f with its frame count and dilation; the mean of d and f for method h); every place where the simulated standard capture forces a different setting (for example fewer frames available for the hull than the midterm used) is listed in the worker's reading with the reason, before any score. (4) The cost cap of 0.8 becomes 4 GPU-hours (expected about 1.5 hours: 46 scenes x 12 frames x 2 mask sources at about 5 s per view, plus model loads). Everything else in section 0 stands.

**A2 (2026-12-05, planner, before any S arm of the full run is scored): oracle read-out O_ext, the true mesh through the extent matching of S_ext; it bounds S_ext and S_fuse from the scale side; it selects nothing.** O_ext = the TRUE mesh put through the same extent-matching step as S_ext (the scale that the LiDAR extent gives when the shape is exactly right), per sensor: it isolates the error of the scale step alone. It is labelled an oracle (it uses the truth), it never enters an S arm, a blend, a candidate set or any choice, and it is reported next to the arms like the ceilings of section 1.

**A3 (2026-12-05, planner; written after the first TEST event of `docs/VOL_DIAL.md` section 5 was scored and BEFORE any S arm of the full DEV run was scored or any S-arm volume of a TEST item existed). A second, labelled TEST event for the SAM 3D arms.**

1. *Why.* The first TEST event (the geometric arms, 28 TEST objects in 11 categories) showed that the held-out error of every geometric arm stays at about 10 to 11 % with true poses and clean depth (rung NP), and that it is concentrated in hollow or irregular foods (post hoc there: bell pepper, cabbage, cauliflower, chicken wings, shrimp), which every geometric arm over-estimates. That is a shape error, the kind a completion prior is meant to remove. The DEV categories have fewer such foods, so a DEV verdict alone could miss the case SAM 3D is for. Section 0.6 sent an S arm to TEST only as a CANDIDATE; this amendment sends three fixed S arms to TEST whatever the DEV verdict. The DEV verdict of 0.6 stands as registered and is reported unchanged.

2. *Arms of the second TEST event, fixed from DEV only.* **T1** = the single S configuration (one of S_ext, S_fuse, S_mid, S_hid, alone or log-blended with plane closing at w in {0.25, 0.5, 0.75}) with the lowest in-sample DEV score (GT masks, rung B, T0, all 46 items, guards off); configurations within 0.3 points of the lowest are tied, and a tie goes to an arm alone before a blend, then to the larger w, then in the order S_ext, S_fuse, S_mid, S_hid. **T2** = S_hid alone (the completion arm). **T3** = S_mid alone (the midterm's reported best method). If T1 equals T2 or T3 the event has two S arms. They are written to `results/s3deasy/frozen_s3d.json` and committed before any S-arm volume of a TEST item is computed.

3. *Comparisons and statements, fixed now.* On the 28 TEST objects at T0, rung B, for GT masks and for the chain's masks, populations all items and 20 mL and above: each T arm with the metrics of 0.5, next to C1 (the owner's blend BL|w0.75), C2 (plane closing) and R0 (the shipped gate) taken from the committed per-item file of the first event (`results/voldial/test/test_arm_volumes.csv`); the paired score differences T_k - C1, T_k - C2, T_k - R0 with category-clustered intervals (B = 10 000). Statement: "T_k is better than the owner's blend on held-out foods" when the interval of T_k - C1 excludes 0 on the improving side with GT masks over all items; printed also for the chain's masks. Two groups of categories, defined here from the first event's errors of the geometric arms and before any S-arm TEST volume exists, are reported descriptively: group I (hollow or irregular) = bell pepper, cabbage, cauliflower, chicken wings, shrimp; group II (compact) = avocado, bagel, baked potato, egg, lychee, tomato: the same metrics and differences per group, labelled descriptive (small n).

4. *The planner's expectation, stated before the data.* No T arm is better than the owner's blend over all TEST items by the statement of item 3. If SAM 3D helps anywhere it is in group I.

5. *What this event is and is not.* It is declared after the first event's results were known; its arms are fixed from DEV only and no setting is chosen on TEST; it is reported as "second TEST event (SAM 3D arms)", separate from the registered result of `docs/VOL_DIAL.md` A7. The TEST objects are scanned by the same simulator as the DEV objects, and SAM 3D sees rendered images, not photographs.

**A3.w Worker's reading of A3** (not part of the planner's text; the stage-2b worker of MAIN/s3deasy, dated 10:19 CST, the time of the commit that carries it). Written and committed BEFORE the CPU fits of the full DEV run were submitted, before any S arm of the full run was scored, before any TEST view was built and before any S-arm volume of a TEST item existed. A later change is a dated amendment, not an edit of this text.

1. *The rule of item 2 as code* (`pipeline/eval/s3deasy_freeze.py`, tests `pipeline/tests/test_s3deasy_freeze.py`; the block below is the module's source, a test requires the two to be equal). Input: the 16 scores of the scorer's table `results/s3deasy/score/tables.csv`, primary context (masks gt, rung B, capture T0, set all46, population all), rows with `kind` = candidate, column `score` = the worse sensor's median APE in percent over the items of that context. Guards off: no configuration is excluded. "Within 0.3 points" is inclusive (a difference of exactly 0.3 is a tie; the 1e-12 only absorbs float rounding, as in `voldial_score.pick`).

```python
def tie_key(name: str) -> tuple[int, float, int]:
    """A tie goes to an arm alone before a blend, then to the larger w, then in the order S_ext, S_fuse, S_mid, S_hid: the smallest key wins."""
    arm, w = parse(name)
    return (0 if w is None else 1, 0.0 if w is None else -w, ARMS.index(arm))


def t1_choice(scores: dict[str, float], tol: float = TOL) -> dict:
    """T1 = the configuration with the lowest in-sample DEV score; every configuration within `tol` points of the lowest (a difference of exactly 0.3 is a tie; 1e-12 only absorbs float rounding, as
    `voldial_score.pick`) is tied, and the tie is broken by `tie_key`.  `scores` = name -> score of the primary context; all 16 names must be present and finite (guards off: no configuration is excluded)."""
    names = candidate_names()
    bad = [n for n in names if n not in scores or not math.isfinite(float(scores[n]))]
    if bad:
        raise ValueError(f"no finite in-sample score for {bad}")
    best = min(float(scores[n]) for n in names)
    tied = sorted((n for n in names if float(scores[n]) <= best + tol + 1e-12), key=tie_key)
    lowest = min(names, key=lambda n: (float(scores[n]), tie_key(n)))
    return {"t1": tied[0], "lowest": lowest, "best_score": best, "tied": tied, "tolerance": tol}
```

This is the scorer's own in-sample rule with the guards off (`voldial_score.pick`: tolerance 0.3, fewest changed constants = an arm alone before a blend, then the plan order of 0.9.10, which lists the blends by w = 0.75, 0.5, 0.25 and each in the order S_ext, S_fuse, S_mid, S_hid). A test shows that the two give the same configuration on 4000 random score vectors; the freeze records the scorer's own pick (`selection.insample_unguarded` of `results/s3deasy/score/summary.json`) next to its own and is not written when they differ.

2. *Names.* T1 is one of the 16 `config` names of the scorer (`S_ext`, `S_fuse`, `S_mid`, `S_hid`, and `S_ext|w0.75`, ..., `S_hid|w0.25`; `S|wX` = `voldial_r2a.log_blend(plane, S, X)` = exp(X ln max(plane, 1) + (1 - X) ln max(S, 1)), X the weight on plane closing, plane = plane closing of the same sensor, mask source and rung: `v_plane`, column C2 of the arm-volume file). T2 = `S_hid`. T3 = `S_mid` (= (S_fuse + f) / 2 of the same cell). If T1's name equals T2's or T3's the event has two S arms (the freeze file lists the distinct names in `event_arms` and the aliases in `same_as`). C1, C2 and R0 are the columns `C1` (BL|w0.75), `C2` (plane/stock) and `R0` (stock/stock, the shipped gate) of `results/voldial/test/test_arm_volumes.csv` (schema `results/voldial/test/arm_volumes_schema.md`: key scene, gt_id, sensor, masks; truth column `true_vol_ml`; the category of a row is its SCENE's, `results/voldial/easy_split_v2.tsv`, never its name). "All 46 items" is the scorer's context, i.e. the items that have a finite value of all four S arms under both sensors; the freeze file prints the n it used, and a context with fewer than 46 items says so.

3. *The TEST views.* Scenes: the 28 scenes with split TEST in `results/voldial/easy_split_v2.tsv` (11 categories), none of the 51 DEV scenes, none in s996000-s997999; the lists `results/s3deasy/test_inputs/{gt_list_test.tsv, cells_stock_T0_test.tsv, inputs_check.json}` are built from that split file only (`tools.s3deasy_test_inputs`, written next). Frame rule: the same code as for DEV (`eval.s3deasy_views`, `K_FRAMES` = 12, `select_frames`: tiers 8000 / 2500 / 1000 / 400 / 100 px, elevation window 15 to 80 degrees, border 12 px, the midterm's `--even` picks over the candidate frames of the standard capture T0; 960 x 720 view files; the depth of the iphone_v2 scan), run on the TEST scans, no option changed. GT masks: the scan's `gt/masks/<frame>.png` equal to the scene's item id (the instance ids below 252 of `gt/masks/instances.json`). Chain's masks: the SAM 3 dump of this morning, `$S/voldial/sam_dump_tst/T0/EASY/<scene>.npz`, replayed through the harness cell `EASY_T0_ip_B_sam_stock` (T0, iphone_v2, rung B, stock knobs) by `eval.s3deasy_stock` in a TEST mode (`--split TEST --allow-test results/voldial/frozen.json`: the harness's own TEST gate opened by the committed freeze of the volume-dial track; stock-knob cells only; in that mode a DEV cell is refused, and so is a TEST cell without the frozen file); the item is the pipeline instance that the harness's matching scores as the scene's one true item (`scored`, `n_gt` = 1), which is the convention of the DEV chain-mask views (0.9.2); `tools.s3deasy_test_items` (written next) reads only that instance id from the replay's cell file and asserts exactly one per scene; no true volume, no truth column and no row of the first TEST event is read or printed by this track. The same instance id serves both sensors (the rows builder of the next stage checks that, as it did for DEV). SAM 3D on the views: the unmodified runner (`run_sam3d.py --modes pm`, seed 42, the iphone_v2 depth for the pointmap), the GPU job `scripts/bouchet/s3e_gpu_test.sbatch` (the body of the DEV job's full stage, outputs under `$S/s3deasy/test/` and markers that cannot overwrite the DEV job's), partitions gpu_h100,gpu_h200, `--nice=500`.

4. *The stock-capture cells the TEST fits need.* A3 item 3 reads T0 at rung B, so the cells are `EASY_T0_{ip,v3b}_B_{gt,sam}_stock` of the 28 scenes = 112 cells (the DEV run's 368 also had rungs P and NP and the oracle, which the second TEST event does not use). Harness unchanged, captures under `$S/s3deasy/test/stock`; the harness' cell files of these runs hold the first event's truth columns and are neither fetched nor read by this track.

5. *What the next stage computes, and nothing else.* The arms of T1, T2 and T3 (`fit_outputs_needed` of the freeze file) on the TEST cells, the blends, and the paired differences of item 3 by the engine of 0.5 (`eval.voldial_stats`: category clusters, B = 10 000, seed 20261206, the same draws for every difference), per group of item 3 as a descriptive read-out, and the statement of item 3 as printed. The S arms that are not frozen are not computed on TEST.

6. *What A3 does not change.* The DEV verdict of 0.6 and the rule of 0.7 (guards on, leave-one-category-out) are computed and reported unchanged. T1 comes from the in-sample choice with the guards off, which the scorer prints as a labelled read-out, so T1 and the arm the verdict's rule picks on the GT rows may differ; both are reported.

**A4 (2026-12-06, planner; written after the DEV scoring of the S arms (046f465a) and the freeze of A3 (1ec66a28), and BEFORE any TEST fit was run or any S-arm volume of a TEST item existed: on 2026-12-06 at about 11:45 CST the cluster folder `$S/s3deasy/test` held the views, the stock cells and the SAM 3D meshes and no fits). Component read-outs for the second TEST event. Nothing of A3 changes.**

1. *Why.* T1 = S_mid|w0.75 mixes three estimators: plane closing (weight 0.75) and, inside S_mid = (S_fuse + f) / 2, the fused SAM 3D mesh S_fuse and the hull x height-map estimate f, which uses no SAM 3D output. On DEV the two halves of S_mid err in opposite directions (signed medians ip / v3b: S_fuse -10.9 / -21.8, f +23.7 / +17.7; section 3.3), so T1's in-sample score may be a cancellation of two biases rather than a contribution of SAM 3D's shape. If T1 differs from the owner's blend on TEST, the reader must be able to see which component carries the difference.

2. *The read-outs.* On the same TEST rows, contexts, populations and metrics as A3 item 3, next to T1, T2, T3: RO_f = f alone; RO_fuse = S_fuse alone; RO_f075 = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(f, 1)); RO_fuse075 = exp(0.75 ln max(V_plane, 1) + 0.25 ln max(S_fuse, 1)), V_plane as in T1; each with its paired differences to C1, to C2 and to T1 (category-clustered intervals, the same draws as the event). The same four are also printed for the 46 DEV items from `results/s3deasy/item_rows.csv`. Seen by the planner before writing this: the DEV rows `f` (23.7), `S_fuse` (22.0) and `S_fuse/w0.75` (9.2 [5.8, 13.2]) of section 3.3; the DEV value of f blended with plane closing had not been computed.

3. *Status.* Descriptive, labelled "component read-outs (A4)". They are not arms of the event, they do not enter the statement of A3 item 3, and nothing is selected from them. They need no fit output beyond `fit_outputs_needed` (S_fuse, f, S_hid); S_raw and S_ext stay unwritten and unread on TEST.

4. *Expectation (planner).* A3 item 4 stands: I expect no T arm to be better than the owner's blend on the 28 held-out objects. I further expect f alone to over-estimate and S_fuse alone to under-estimate on TEST as on DEV, and neither RO_f075 nor RO_fuse075 to be better than plane closing (C2). Quoted in the result, not graded by the worker.

**A4.w Worker's reading of A4 and of the code of the second TEST event** (not part of the planner's text; the stage-3 worker of MAIN/s3deasy, dated 2026-12-06 11:56 CST, the time of the commit that carries it (3643d0f5, 11:56:02)). Written and committed BEFORE any code of stage 3, any TEST fit and any S-arm volume of a TEST item. At 11:53 CST the worker read the marker `views=666 meshes=666` and the mesh-check summary (666 views, 666 ok) on the cluster: `$S/s3deasy/test` held no `fits` folder and the queue of the user was empty. A later change is a dated amendment, not an edit of this text.

1. *Contexts and the loss rule.* A context = mask source (gt, sam) x population (all items; true volume of 20 mL and above, `eval.voldial_r2a.SMALL_ML`), T0, rung B, both sensors, rows = (scene, true item, sensor) of the first event's per-item file `results/voldial/test/test_arm_volumes.csv` (key scene, gt_id, sensor, masks; for the chain's masks `item_id` is the chain's instance and must equal the id in `results/s3deasy/test_inputs/sam_items_T0_test.csv`). The arms of a context are C1, C2, R0 (their columns of that file), T1, T2, T3 and the four read-outs, all on the same rows. An item enters the contexts of the event only if each of S_fuse, f and S_hid (`fit_outputs_needed`) has a finite volume under both sensors; S_fuse, S_mid and S_hid need at least 3 usable meshes in the cell (`eval.s3deasy_fit.MIN_MESHES`), f does not. An item that fails is counted per arm and sensor and is left out of EVERY context of the event, so that all differences are paired on the same items (the convention of the DEV scorer, A3.w 2); C1, C2 and R0 are then scored on the kept items and, additionally, on all 28 items (the rows "first event, all items", which reproduce `results/voldial/test/arms.csv`). With every item kept the contexts are the first event's.

2. *Metrics and statistics.* The metrics of 0.5 are computed by the functions of the first event's scorer (`eval.voldial_test`: `ArmStats`, `sensor_stats`, `paired_scores`) over `eval.voldial_stats.Boot`, the categories of the context as clusters, B = 10 000, seed 20261206, one set of draws per context shared by every arm, sensor and difference: per sensor the median APE, the signed median, the 90th percentile and the mean APE, each with a 95 % percentile interval; the score = the worse sensor's median APE, its interval from the maximum of the two sensors' replicate medians; the paired difference X - Y = score(X) - score(Y), its interval from the difference of the replicate scores, and per sensor the difference of the medians (negative = X better). No guard G1 / G2 is printed (A3 item 3 does not name them).

3. *The statement.* "T_k is better than the owner's blend on held-out foods" holds iff the upper end of the interval of T_k - C1 is below 0 in the context (gt, all). It is printed per T arm as "holds" or "does not hold" with the reason (the interval includes 0 / excludes 0 on the worsening side), and for the context (sam, all) in the same words as a read-out that does not decide it; the populations of 20 mL and above are printed as read-outs.

4. *Groups.* Group I and group II are the categories of A3 item 3. A group's rows are the items of its categories in each context, with the same tables and differences, the categories of the group as clusters and their own draws (B and seed as in 2); descriptive, small n.

5. *The A4 read-outs.* RO_f = f, RO_fuse = S_fuse, RO_f075 and RO_fuse075 = `log_blend(C2, f | S_fuse, 0.75)` (V_plane = C2, the 1 mL floor of the blend), each in every context with the metrics of 2 and the paired differences to C1, C2 and T1. On DEV the same four come out of the scorer run on `results/s3deasy/item_rows.csv` in the contexts (gt, rung B, T0) and (sam, rung B, T0), populations all and 20 mL and above (C1 = blend|w0.75, C2 = plane|stock, R0 = stock|stock of the DEV rows); the DEV scorer's committed table `results/s3deasy/score/tables.csv` holds rows for `f`, `S_fuse`, `f|w0.75` and `S_fuse|w0.75`, so these DEV values are also compared with it (identity gate G-dev).

6. *What is written on TEST.* A TEST fit JSON holds S_fuse, f, S_hid, S_mid = (S_fuse + f) / 2, the leak receipt and per-view diagnostics, but not S_raw, S_ext nor the per-view `raw`, `extent_matched` and `aligned` volumes (removed before the file is written; the count of usable meshes is kept), and the job log prints "ok" or "none" per arm, no volume. The TEST rows file holds the S volumes, T1, T2, T3 and the first event's C1, C2, R0, but no true volume and no error; the truth enters only the scoring step, through `true_vol_ml` of `results/voldial/test/test_arm_volumes.csv`, joined by (scene, gt_id, sensor, masks).

7. *Order and single use.* The commits follow A4 < code, tests, identity gates G-dev (the scorer on the DEV rows reproduces the committed DEV numbers of T1, T2, T3 to 1e-9) and G-first (the scorer on the first event's file alone reproduces C1, C2, R0 and three of its comparisons to 1e-9) and the deliberate-defect run < the identity of the TEST stock replay with the first event < the TEST fits and their gate files < the TEST rows < the one scoring. The scorer waits for `results/s3deasy/indep_dev/freeze_check.json` (the independent re-derivation of the DEV scoring and of the freeze, another agent) with both keys `t1_choice_reproduced` and `frozen_arm_point_scores_reproduced` true. The scorer is run once on the committed rows; if it crashes for a code reason before any error statistic of a T arm has been printed, the fault is fixed and the run repeated and this is reported; after an error statistic of a T arm has been seen nothing is re-run. The result is reported as the "second TEST event (SAM 3D arms)", separate from the registered result of `docs/VOL_DIAL.md` A7.

**A4.w-c Clarification of A4.w 1** (the stage-3 worker, dated 2026-12-06 12:09 CST, the time of the commit that carries it (76223fb2, 12:09:28); written while the scorer's tests were being written, BEFORE the scorer or the rows builder had read any TEST fit, and before any TEST fit existed). A4.w 1 says that an item that fails "is left out of EVERY context of the event". The rule meant, and the one implemented, is the DEV scorer's convention that A4.w 1 cites: the loss rule works INSIDE a context (mask source x population; the groups use the same rule inside their rows). An item that lacks a finite S_fuse, f, S_hid or S_mid under either sensor in the rows of that context is left out of every arm of that context (C1, C2 and R0 included, under both sensors) and counted there; the context of the other mask source is a separate analysis and is not changed by it, so the deciding context (GT masks, all items) depends on the GT-mask fits only. When no item lacks an S value the two readings are the same.

**Note of 2026-12-06 (planner): a defect of the TEST stock cells of stage 2b, found by the identity check and repaired before any fit.** The identity check that A3.w asks for before any TEST fit (the stock cells' item ids and volumes against the first event's rows) failed for all 56 lidar_v3b cells: `tools.s3deasy_test_inputs.scan_dir()` (commit 7f76d854) wrote the iphone_v2 scan folder into the lidar_v3b cell lines, so those cells had been run on the iphone_v2 scans (their volumes equal the first event's iphone_v2 rows to 1e-6 mL). The 56 iphone_v2 cells, the views, the SAM 3D meshes and the item ids are not affected. No fit, no row and no score of a TEST item existed (commit 36c6cdb0 records the failed check). Repair: the lidar_v3b cell lines point at the scan folders that the first event and the DEV cells use (`mf3d/var/v3b_nom/stock/<scene>`), the 56 cells are run again with the unchanged harness, the wrong captures are kept aside under another name, and the identity check is repeated on all 112 cells; the fits start only if it passes on all of them. Nothing of A3, A3.w, A4 or A4.w changes.

**Correction to A4 item 2 (planner, 2026-12-06).** A4 item 2 says that the DEV value of f blended with plane closing "had not been computed". That is wrong: the DEV scorer's table (`results/s3deasy/score/tables.csv`, commit 046f465a) already held the reference rows of f blended with plane closing (section 0.9.7 declares them). The planner had not read them when A4 was written and first saw the DEV values of the four read-outs in the stage-3 worker's report of 2026-12-06, after A4 and the scorer of the event were committed and before any TEST fit. No definition changes.

**What the stage-3 worker saw of the TEST set before the scoring (planner, 2026-12-06; disclosed, not a rule change).** Between 11:49 and 11:58 CST on 2026-12-06, while reading file layouts, the stage-3 worker printed (a) the first lines of `results/voldial/test/test_arm_volumes.csv`, which show the first event's true volume of two TEST items (s998005, s998006), and (b) the head of the cluster's mesh-check report, which shows the un-scaled SAM 3D mesh volumes of five views of one TEST item (s998005, GT masks). This was at the time A4 was being committed (11:56:02 CST) and before the worker's readings A4.w and A4.w-c and the scorer of the event were written; the arms, the comparisons and the statement were fixed earlier (A3, the freeze 1ec66a28, A4). No arm of the event uses an un-scaled mesh volume, nothing was built on either print, and the worker that scores the event (stage 3b) has seen neither.

## 0.9 Worker's reading (not part of the planner's text; written and committed before any SAM 3D volume of an EASY-single item was read)

Written 2026-12-05 by the stage-1 worker of MAIN/s3deasy, after section 0 and amendment A1 were committed (commit 0720badf, 07:36 CST). When this was written no SAM 3D had run on any view of an EASY-single scene, no view had been built, and no ceiling number (O_hid, O_plane) had been computed. What I had read: the midterm report and code (git tag `archive/pre-cleanup-2026-12-01`: `common.py`, `baseline.py`, `frame_select.py`, `fusion.py`, `combine.py`, `build_views.py`, `sam3d_real_more.sbatch`), `results/sam3d_plated/RESULTS.md`, `docs/SPLAT_FUSION.md` section 4 with the code `splat_c_raw.py`, `splat_c_fit.py` and `results/splat/frozen_C.json`, `docs/VOL_DIAL.md` 0.2 to 0.7, the code of `eval.voldial_stats`, `voldial_r2a`, `voldial_score`, `voldial_run`, `volseg_run`, `surfbias_budget`, the column names and row counts of `results/voldial/round1/r1_items.csv` (no error number of it), one round-1 cell JSON (the SAM cell of s998000 at T0, to see the row layout), and `frames.jsonl` of three DEV scans (s998000, s998016, s998041: camera elevations only). Everything below is fixed by this commit; a later change is a dated amendment, not an edit of this text.

### 0.9.1 Items, populations, sensors, rungs
* **Items**: the scored single-owner rows (`scored`, `n_gt` = 1, `eval.voldial_score.prepare`) of the 46 DEV scenes of `results/voldial/round1/inputs/dev_sids.txt` at T0, rung B, stock knob set, both sensors (`ip` = iphone_v2, `v3b` = lidar_v3b nominal): 46 items per sensor with GT masks. With the chain's masks the items are the scored rows of round 1's SAM cells (T0, rung B). The category of a row (`r1_items.csv` column `category`) is the cluster of every interval and the fold of every leave-one-category-out run. Populations: all, and true volume of 20 mL and above (`voldial_r2a.SMALL_ML`). The six flagged scenes (s998000, s998025, s998048, s998057, s998059, s998061) are in every table and, for the ceiling (whose component split they make suspect), also excluded in a second version of every table.
* **The five scenes restored later** (s998044, s998050, s998053, s998054, s998064): their T0 views are built from GT masks and run in the same GPU job as the LAST list (after every view of the 46 scenes); the chain's masks do not exist for them (the SAM dump covers the 46 scenes only). They have no round-1 rows, so no table of this track scores them unless a harness run is added later; no choice uses them.
* **Rungs**: B is primary. P (ground-truth poses, no refinement) and NP (ground-truth poses, clean depth) are read-outs: the CPU fits are repeated on the P and NP runs (pose, lift, carve capture of that rung) with the SAME SAM 3D meshes (the RGB views are the same at every rung; only B's own poses and lifts differ).
* **Sensors**: the views (RGB) are shared, so SAM 3D runs once per view and mask source. Its `pm` pointmap needs one depth map: it is the **iphone_v2 depth of the same frame** (the scan's own `depth/` and `conf/`, the sensor of the standard scan), for both sensors. The metric scale, the item's LiDAR points, the plane, the poses and the carve capture are per sensor (each sensor's own stock run). Stated limitation: the meshes used for the lidar_v3b arms were generated with an iphone_v2 pointmap (a third runs-per-view option, one run per sensor, would double the GPU time).

### 0.9.2 Mask sources and item identity (what enters an arm, and where truth is allowed)
* **GT masks**: the scan's `gt/masks/<frame>.png` (1920 x 1440 instance labels) resized to 960 x 720 with nearest neighbour; the item = the one true item id of the scene (`gt/masks/instances.json`).
* **Chain masks**: the SAM 3 "single food item" dump `$S/voldial/sam_dump/T0/EASY/<scene>.npz` replayed through `run_meal` exactly as round 1's SAM cells did (`eval.volseg_run.run_one`, masks `sam`, rung B, stock knob set, volume auto; one run of the iphone_v2 scan per scene gives the per-frame instance label maps `masks_sam/<frame>.png`, `lift.npz` and the item match). The item = every pipeline instance that round 1's matching (`synth_learn.rm_match.match_scene`, the `gt_match` of the run) scores as one true item (`scored`); phantom instances that match no true item are not items of this study (planner's text). The mask pixels of the item in every frame are the pixels of that instance's label.
* **Leak rule (0.7 check 2), my reading**: truth enters the SAM arm in exactly one place, the item matching that decides WHICH SAM instance is "the item" and which instances are phantoms (the convention of round 1's rows, fixed by the planner); no GT mask pixel, GT mesh, GT volume or GT pose enters a view, a frame choice, a scale, a fit or a volume of an arm run with the chain's masks, and no true volume enters any S arm at all. The same instance mask is used for both sensors' views (one SAM 3D run per view); the v3b item rows are joined to the ip views by (scene, true item id), while the v3b arm's own item points, lift, silhouettes and carve capture come from the replay of the v3b scan (made by the fit stage with the same wrapper, rung B).
* The replay is checked against round 1: the item volumes and the match of my replay of the iphone_v2 scan must equal round 1's SAM row of that scan (`v_stock`, `item_id`, `gt_id`) to 1e-6 mL, otherwise the instance ids (and so the masks) are not round 1's.

### 0.9.3 Frame selection: K = 12 of the 24 frames of T0, the midterm's rule (A1 (1) and (3))
The rule is the midterm's 12-frame rule, taken from the code that produced its 12-frame column (`sam3d_real_more.sbatch`: `build_views.py --n 12 --even --elev 15 80`, other options at their defaults), applied to the mask source of the arm:
1. Candidates: frames with tracking state normal in which the item has a non-empty mask; mask area (pixels at 960 x 720) at least `A_min`; the mask does not touch the border (`xs.min() >= 12`, `ys.min() >= 12`, `xs.max() <= 947`, `ys.max() <= 707`, as `build_views.py`); camera elevation above the horizontal in [15, 80] degrees (`elev = arcsin(-fwd . up)`, `fwd` = third column of the OpenCV camera-to-world rotation of the scan's own exported pose, up = +y, the gravity axis of the session frame); the neighbour filter of `build_views.py` is not applicable (one item per scene, as with `--nbr-px` large in the plated study).
2. `A_min` = 8000 px (the midterm's default); if fewer than K = 12 frames qualify, the next of the tiers 2500 (the plated study's value), 1000, 400, 100 px is used, the first tier that gives K candidates (if none does, the lowest tier's candidates, fewer than K frames, recorded).
3. Pick K frames evenly spaced in frame index over the candidates, `byi = sorted(candidates by index); pick = [byi[int(round(j))] for j in np.linspace(0, len(byi) - 1, K)]` (the `--even` code, verbatim).
4. Diagnostics only (no effect on the choice): per item the picked indices, elevations, azimuths about the item centre (median of the masked depth points of the candidate frames) and the largest azimuth gap, and the tier used.
No truth, no SAM 3D output and no volume enters the rule. In the three DEV scans I looked at the camera elevation is 49 to 71 degrees for the ring frames and 77 to 85 degrees for the last two frames (s998000, s998041), or 66 to 83 degrees throughout (s998016), so the window of 80 degrees removes between one and three near-overhead frames (21 to 23 of the 24 frames pass it).

### 0.9.4 Views and the runner
View = `build_views.py`'s format with exactly its conversions: `rgb` = the 1920 x 1440 JPEG resized to 960 x 720 (bilinear); `mask` = the item mask at 960 x 720 (a label map of another size is resized with nearest neighbour); `depth` = the iphone_v2 depth map of the frame with pixels of confidence below 1 and non-positive values set to NaN, resized to 960 x 720 (nearest); `K` = the RGB intrinsics x (960 / 1920); `T_cw` = the scan's exported (raw ARKit) pose in the OpenCV convention (kept for reference; the fits place meshes with the pose of the run, 0.9.5); frame index, item id, name, scene and mask source. File names `gt__<scene>__i<item>__f<frame>.npz`, `sam__...`, and `zadd_gt__...` for the five late scenes (sorted last). Runner: `pipeline/eval/splat_s3d/run_sam3d.py <views> <out> --modes pm` UNMODIFIED (SAM 3D Objects checkpoint `$P/src/sam-3d-objects/checkpoints/hf/pipeline.yaml`, env `$P/envs/sam3d`, seed 42, `mono` not run), the call of `scripts/bouchet/splat_s3d_gpu.sbatch`. One GPU job at a time: a short smoke job (2 scenes, both mask sources) and then the full run depending on it.

### 0.9.5 Scale: S_raw and S_ext (method a, `pm/raw` and `pm/ext`); the item's points, plane and poses
* Per sensor, per mask source, the arms are computed in the frame of that sensor's own stock run at the rung (the run of `eval.voldial_run.run_cell`, with the captures of `eval.s3deasy_stock`): poses = the run's fused poses (rung B: the in-run refined poses, the ones the TSDF and the carve use; P, NP: ground-truth poses); item points `P` = the points of `lift.npz` with the item's lift label, selected by `eval.splat_c_fit.item_points` (the rule of `s3d_common.load_items`: more than 2 mm above the item plane, within 15 cm of their median); plane = the pipeline's own plane of the run (`cloud.npz` n, d) **raised by the item's own support offset**, `d_item = d - dz`, `dz` from `splat_c_fit.dz_of` (the item's `support_local` record: `dish_dz_mm`, else `dz_mm`, else 0) exactly as stage C does, because the foods stand on a plate.
* Per frame: `eval.splat_s3d.s3d_baseline.baseline_row(frame, item, "pm")` (the midterm's `baseline.py`, verbatim): `raw` = (SAM 3D pose scale)^3 x local filled mesh volume; `extent_matched` = (s_ext x pose scale)^3 x local volume, `s_ext = sqrt((h_P / h_M) (L_P / L_M))` with `h_P` the 99th percentile of the item points' height above the plane and `L_P` their long horizontal extent (2nd to 98th percentile / 0.96), `h_M`, `L_M` the same quantities of the mesh samples placed in the world with the quaternion convention that fits the points (`best_conv`). The volume is the FULL scaled mesh (no plane clip), as the midterm.
* **S_ext** = `np.median` over the K frames of `extent_matched` (the midterm's `aggregate(..., "median")`); **S_raw** (A1 (2), read-out) = the median of `raw`. S_raw is reported with the same metrics and is not a candidate of any rule; no blend of it is formed.
* A view with no mesh or a failed `baseline_row` is dropped; an item with fewer than 3 usable meshes has no SAM 3D arm value of any arm (it is listed, counted, and left out of every comparison: the comparisons are paired on the items every compared arm has).

### 0.9.6 S_fuse (method d, `pm/ext/fused_sdf`)
The midterm's `fusion.py` ported with its constants: shared grid in the plane frame of the item plane (`Grid`: pitch 1.5 mm, margin 3 cm around the item points, heights from 0 to the highest item point + 2 cm); each mesh placed in the world (`place_mesh(frame, item, "pm", "ext")`: the pose of the run, the quaternion convention of `best_conv`, extent scaling about the vertex mean by `ext_scale_rel`), then `voxelise_mesh` (re-seated: its xy-centroid on the xy-centroid of the item points, its lowest point on the plane; surface voxelisation at the grid pitch, `fill()`), then the mean of the signed distance fields (`ndimage.distance_transform_edt(occ) - distance_transform_edt(~occ)`) > 0 (`fuse(..., "sdf")`); volume = occupied voxels x pitch^3. At least 2 meshes are needed (the midterm's rule), 3 by 0.9.5.

### 0.9.7 The hull x height-map estimate (method f) and S_mid (method h)
`fusion.py`'s `hull_f10_x_heightmap`, ported with its constants: silhouette carving on the same grid from the frames of the item's mask source with the pose of the run: a voxel centre is projected into every valid frame (`project`, K scaled to 960 px, `z > 0.05`, inside the image); a view carves it when its projection is more than `d = 2` pixels (960-px units) outside the item mask (euclidean distance transform of the complement of the mask); the voxel is removed when carved in at least 2 views and in more than `FRAC = 0.10` of the views that see it (`hull_occ(..., frac=0.10)`); largest connected component; intersected with the extrusion of the LiDAR height map of the item points (`heightmap` with fill radius 1 cm, voxels with height up to the local top + half a voxel, unconstrained where there is no top within 1 cm: `extrude_occ`); volume = occupied voxels x pitch^3. "Valid" frames: normal tracking, non-empty item mask, mask area at least 0.2 x the median mask area over the frames with a non-empty mask (relative part of the midterm's `max(1500, 0.2 x median)`, see 0.9.8). **S_mid** = (S_fuse + f) / 2 in mL (`combine.py`, `h_mean_d_f`); f alone is a no-SAM reference row (with its three blends with plane closing as reference rows); neither is a candidate of the rule.

### 0.9.8 Where the simulated standard capture forces a different setting than the midterm (A1 (3)), each with its reason
1. **Frames**: the midterm's hull used every tracked frame of its two real scans (292 and 207 frames) and its fusion 12 views; the standard capture T0 has 24 frames (K = 12 of them for SAM 3D, all 24 for the hull). `viol >= 2` and `> 0.10 x seen` are kept, so with 24 seen views a voxel needs three carving views. Reason: T0 is the capture under test.
2. **Elevation coverage**: the midterm's views were 51 to 82 degrees ("nothing carves the top", its report 3); T0's are about 50 to 71 degrees plus two near-overhead frames in two of the three scans looked at, and 66 to 83 degrees in the third. Kept as it comes; the height map caps the top as in the midterm.
3. **`A_min`**: the midterm's 8000 px (items filling a real frame) leaves too few frames for most EASY items (an apple is about 8000 px at 960 x 720, a kiwi about 3000); the tiers of 0.9.3 (first value the midterm's, then the plated study's 2500) are my addition. The relative part (0.2 x median) of the hull's valid-frame rule is kept, its absolute floor of 1500 px is dropped for the same reason (items below 1500 px exist).
4. **Support**: the midterm's items stood on the table, ours on a plate: the plane of an item is the pipeline's own item plane (0.9.5). Elevation for frame selection uses +y because the frames are chosen before any pipeline run (the window is 65 degrees wide; the plane tilt of simulated scans is a fraction of a degree).
5. **Poses and points**: the midterm's lift and poses were the raw ARKit frame of a real scan; the pipeline now refines the poses in-run (rung B) and its lift is in that refined frame, so meshes and silhouettes are placed with the run's poses (stage C's "Rref" placement; its effect on the completion was nil), and `P` is the run's own lift of the arm's mask source, per sensor.
6. **Sensor and pointmap**: real LiDAR in the midterm; here the iphone_v2 depth for the pointmap of both sensors (0.9.1), the sensor's own fused points for the scale.
7. **Single item per scene**: the midterm's code excludes the other item (hard-coded ids 1 and 2 and the LiDAR points of the other item); here there is none.
8. **Masks**: the midterm's SAM 3 masks of a real scan are replaced by the two sources of 0.9.2.
9. **Standard capture, not the midterm's 12 evenly spaced frames of a free-hand orbit**: the 12 frames are the `--even` picks over at most 24 frames (21 to 23 passed the elevation window in the scans looked at), so about every second frame.

### 0.9.9 S_hid (stage C completion, raw-crop inputs) and what "unseen volume" means
* **Unseen volume** (the target of the hidden-volume model, in terms of the round-1 budget): U = `hidden + far` of the component budget of the forced-carve run (columns `b2_hidden + b2_far`; the group `unseen` of `eval.voldial_score.GROUPS`, target T1 of `docs/SURFACE_BIAS.md` 0.8): the survivors that lie in the part no camera saw, plus the far-cavity beyond the 4 mm reach of the `hidden` band, signed (carve voxels the truth lacks minus truth voxels the carve removed there), in mL. The hidden-volume model `frac` (`hidden_ml` = `-b2_hidden_model`) stands for it.
* **S_hid** per item and sensor: V_hid = `v_carve` + `hidden_ml` - X, where `v_carve` is the forced-carve volume of the item (round-1 column `v_carve`) and X the SAM 3D estimate of U: for each of the K meshes, extent-scaled as in 0.9.5, rigidly aligned by `s3d_icp.icp` (60 iterations, trim 0.85, scale fixed) to the observed item points of the run, filled (`fill_voxels`), and `eval.splat_c_fit.unseen_x` applied to the item's carve capture (`caps.npz` of the run that produced `v_carve`: run 1 when the stock gate chose the carve, the forced run 2 otherwise): X_view = volume of the carve survivors that lie in a column the shape occupies, below the shape's lowest voxel of that column minus 2 mm, and farther than 4 mm from every observed item point; X = median over the views, clipped to [0, 0.5 x survivors volume] (C.3 of `docs/SPLAT_FUSION.md`, constants 2 mm and 4 mm fixed there). **Do-no-harm fallback** (C.4), thresholds as frozen for the raw-crop condition `R` in `results/splat/frozen_C.json` (not re-fitted here): if the median alignment residual of the item's meshes exceeds 4 mm, or fewer than 2 meshes exist, X := `hidden_ml` (V_hid = `v_carve`); the fallback rate is reported. The inputs are the K = 12 raw frames of the arm (stage C used 3 per item).
* **O_hid for comparison with S_hid**: the like-for-like oracle clips U to [0, 0.5 x survivors], the same clip as X (variant O_hid1c below).

### 0.9.10 Blends, candidates, the selection, and how the verdict is computed
* Blend of an S arm with plane closing of the same scan and sensor: `voldial_r2a.log_blend(plane, S, w)` = exp(w log F(plane) + (1 - w) log F(S)), F(v) = max(v, 1 mL), w the weight on plane closing, w in {0.25, 0.5, 0.75}; plane closing = column `v_plane` ("plane|stock").
* **Candidates of the rule** (16): S_ext, S_fuse, S_mid, S_hid and their blends at the three weights. Not candidates (rows for reference): S_raw, f, the blends of f, the baselines, the ceilings. Changed constants for the rule: 1 for a pure arm, 2 for a blend; distance 0; plan order = S_ext, S_fuse, S_mid, S_hid, then the blends in the same arm order with w = 0.75, 0.5, 0.25.
* **Rule**: `voldial_r2a.loco` with `voldial_score.pick` (tolerance 0.3 points, fewest changed constants), guards G1 and G2 on, as `docs/VOL_DIAL.md` 0.7; G3 (real cells) and G4 are not rejections here (0.6: the real cells select nothing); `stock|stock` is the reference of G2.
* **Verdict (0.6)**: the LOCO-pooled predictions of the procedure minus plane|stock on the same rows (GT masks, rung B, T0): the paired difference of the scores with the category-clustered interval, from the same bootstrap draws (`voldial_r2a.Stats.rep_pred`, `delta`); "signed median within +-2 % under both sensors" read on the pooled LOCO predictions; "with the chain's masks not worse than plane closing by more than 1.0 point": the arm chosen on GT masks (its candidate and weight fixed) applied to the SAM-mask rows, score minus the score of plane|stock on the same rows, point estimate at most 1.0.

### 0.9.11 The ceilings (Q2) as the code will compute them
Rows: `results/voldial/round1/r1_items.csv`, GT masks, stock knob set, the scored DEV rows, both sensors, captures T0, T2, T6, rungs B (primary) and NP (read-out); the budget columns of the FORCED-CARVE run (`b2_*`; for gate-on rows `b2` is run 1). Per item, in mL (budget identity: `b2_total_ml` = `v_carve` - truth = support + top + side + bottom_vis + hidden + neighbour + far + deep + shell + mesh_closing + hidden_model + residual):
* **O_hid1** = `v_carve` - `b2_hidden_model` - (`b2_hidden` + `b2_far`): the carve volume with the hidden-volume model's subtraction replaced by the true unseen volume U (no clip; its error is the sum of the other components).
* **O_hid2** = O_hid1 - `b2_shell` - (`b2_top` + `b2_side` + `b2_bottom_vis`): in addition the shell term replaced by its true value, the net offset of the carved surface on the seen faces; the error that remains is support + neighbour + deep + mesh_closing + residual.
* **O_hid1c**, **O_hid2c**: the same with U clipped to [0, 0.5 x `b2_survivors_ml`] (the clip of S_hid's X).
* **O_plane** = `v_env` - `b2_true_prism_waste_ml`: plane closing with its underside correction (k x footprint x rim height, clamped at 0.5 x envelope) replaced by the true volume under the height field, i.e. the true prism waste of the budget rows (the prism under the true top surface minus the true volume); unclamped. The plane-path budget itself exists only for the one or two items per sensor and capture whose stock gate chose plane closing, so the prism-waste form is used for every item.
* The headline version is O_hid1 / O_hid2 / O_plane without clips; the clipped versions are labelled variants.
* Baselines of the same tables, recomputed from the rows with `voldial_r2a` (`gen_f2`, `gen_blend`): plane|stock, carve|stock, stock|stock, blend|w0.75 (log-blend, weight 0.75 on plane closing, 0.25 on the forced carve; "BL|w0.75" of the planner's text; amendment A7 of `docs/VOL_DIAL.md` is not in the committed file at the time of writing, so the name of the committed table `results/voldial/round2a/tables/grids.csv` defines it). The T0 rows of these four baselines must reproduce the committed `grids.csv` medians (`masks` gt, context T0, populations all and ge20) to 1e-9; a mismatch stops the ceiling.
* Statistics: `voldial_r2a.Cfgs`, `Matrix2`, `Stats` (B = 10 000, seed 20261206, category clusters, same draws for every configuration), `score_summary`, `delta` (paired difference of the score against plane|stock). Tables with and without the six flagged scenes.

### 0.9.12 Every setting and its source (none tuned here; the blend weight is the only fitted quantity, by the rule of 0.7)
| setting | value | source |
|---|---|---|
| K | 12 | A1 (1) |
| frame rule, elevation window, border, view format | `--even` over candidates, 15 to 80 degrees, 12 px, 960 x 720 | `sam3d_real_more.sbatch`, `build_views.py` (tag `archive/pre-cleanup-2026-12-01`) |
| `A_min` tiers | 8000, 2500, 1000, 400, 100 px | midterm default, plated study, my addition (0.9.8 item 3) |
| runner, mode, seed, pointmap | `run_sam3d.py --modes pm`, seed 42, iphone_v2 depth | `splat_s3d_gpu.sbatch`; 0.9.1 |
| scale, aggregation | `baseline_row` extent matching, median over frames | `s3d_baseline.py`, `frame_select.aggregate` |
| fusion grid and rule | 1.5 mm pitch, 3 cm margin, mean-SDF > 0 | `fusion.py` |
| hull | d = 2 px, votes >= 2 and > 0.10 of seen, largest component | `fusion.py` (`DEF_D`, `FRAC`) |
| height map | fill radius 1 cm, extrusion to local top + half a voxel | `fusion.py` |
| method h | (d + f) / 2 | `combine.py` |
| S_hid | 2 mm, 4 mm, clip [0, 0.5 surv], fallback (4 mm, inf, fewer than 2 meshes), ICP 60 iterations trim 0.85 | `docs/SPLAT_FUSION.md` C.3 / C.4, `frozen_C.json` condition R, `splat_c_fit.py`, `s3d_icp.py` |
| blend | w in {0.25, 0.5, 0.75}, log blend, floor 1 mL | planner 0.4, `voldial_r2a.log_blend` |
| selection | tolerance 0.3 points, guards G1 and G2, leave-one-category-out | `docs/VOL_DIAL.md` 0.7 |
| statistics | B = 10 000, seed 20261206, category clusters | `docs/VOL_DIAL.md` 0.4, `eval.voldial_stats` |

### 0.9.13 Cost and plan of the run
Views: 46 scenes x 12 frames x 2 mask sources = 1104, plus 60 for the five late scenes (GT only); at the measured 5.1 s per view and 29 s model load of the plated study (`results/sam3d_plated/RESULTS.md`) that is about 1.7 GPU hours, inside the cap of 4 (A1 (4)); the real cells are in addition and only if the midterm outputs cannot be reused. The four real cells (0.6) belong to the fit stage: the midterm's own 12-frame outputs and the midterm's code path (ported in the same files) are used for the arms that exist on them; whatever cannot be reproduced there is reported as not available; they select nothing. The order: local ceiling (no GPU), CPU view building and the SAM replay on the cluster (job prefix `s3e_`, outputs `$S/s3deasy`), one short GPU smoke job, then the full job depending on it (`--nice=500`, logged in `/home/nate/Thesis/COORDINATION.md` before submission).

## 0.10 Stage 2a: the code of the remaining arms, the oracle O_ext, the scorer, and the settings the standard capture forces (worker's reading; dated 2026-12-05 09:10 CST, committed BEFORE any S arm of the full run is scored)

Written by the stage-2a worker of MAIN/s3deasy while the GPU job 35823293 was still running (no SAM 3D output of the full run had been read; the only meshes that exist are the stage-1 smoke meshes of s998001 and s998043, on which a dry run of the chain comes AFTER this commit, to show that it executes: nothing is tuned or chosen from it and its numbers are not results). Everything below is a reading of 0.4 to 0.9 and of A1 and A2; a later change is a dated amendment, not an edit of this text. The arms are defined by 0.9.5 to 0.9.9 and nothing else; this section records how they were implemented and every place where the simulated standard capture forces a setting different from the midterm's, as A1 (3) asks.

**0.10.1 Where the arms live.** `pipeline/eval/s3deasy_fusion.py` = the port of the midterm's `fusion.py` (git tag `archive/pre-cleanup-2026-12-01`): `Grid`, `project`, `largest_cc`, `heightmap`, `extrude_occ`, `voxelise_mesh`, `sdf` are copied unchanged, the hull rule is `hull_occ(..., frac = 0.10)` with d = 2 px and the constants PITCH 1.5 mm, margin 3 cm, top + 2 cm, fill radius 1 cm; a unit test runs the archived file and the port on the same inputs and requires equal arrays (grid, carve counts, hull, extrusion, f volume, voxelisation, fusion). `pipeline/eval/s3deasy_fit.py` = the arms per cell (`fit_cell`), `s3deasy_fit_run.py` = the cluster runner, `s3deasy_oext.py` = the oracle, `s3deasy_leak.py` = the leak guard, `s3deasy_rows.py` = the item rows, `s3deasy_score.py` = the scorer; tests `pipeline/tests/test_s3deasy_{fusion,fit2,fit_run,oext,leak,rows,score}.py` on a synthetic scene of known geometry (`pipeline/tests/s3deasy_synth.py`) and synthetic rows.

**0.10.2 Settings the standard capture forces (in addition to the nine of 0.9.8, which stand).**
1. *Hull frames and silhouettes.* The hull of f uses every frame of the sensor's T0 run with normal tracking whose item mask in the arm's mask source has an area of at least 0.2 x the median over the frames that have a non-empty mask (the floor of 1500 px dropped, 0.9.8 item 3), with the run's own pose of that frame (rung B: refined; P, NP: ground truth) and the camera K from the scan's `frames.jsonl` (ARKit intrinsics x 960 / imageWidth, K[2, 2] = 1, as `scan_frames` of the midterm). The silhouette is the boolean (720, 960) item mask: GT masks = `gt/masks/<frame>.png` nearest-resized from 1920 x 1440 and equal to the true item id; chain masks = the run's `masks_sam/<frame>.png` equal to the scored pipeline instance. There is no other item, so the midterm's other-item rule (hard-coded ids 1 and 2, `OTHER_TOL`, `other_items_occ`) is dropped (0.9.8 item 7) and the hull needs no depth.
2. *Hull and fusion bias, not corrected.* The port inherits the method's own bias at small item size: on a synthetic cylinder of 4 cm radius and 6 cm height seen by 24 cameras at 0.45 m, f is above the true volume (a full ring: between +0 and +16 %, the bound the unit test enforces; the silhouette dilation of 2 px is 1.1 mm there, plus half a voxel on the surface) and larger when the cameras cover an arc of 120 degrees only (the test requires at least 3 points more). The fused SAM 3D meshes carry the same half-voxel dilation (S_fuse / S_ext between 1.0 and 1.10 on a synthetic sphere of 4 cm radius). The standard capture covers an arc, not the circle (0.9.8, stage-1 finding: largest azimuth gap of the candidate frames median 82 degrees), so f and S_fuse see one side of most items; none of this is corrected, the arms are the midterm's methods.
3. *S_hid is computed in the frame of the carve run.* `fit_cell` takes the item points, the plane, the poses and the carve capture from the run that produced `v_carve` (run 2, the forced carve, when the cell has one, else run 1: the NP rungs and the cells whose stock gate chose the carve); `v_carve` is that run's own item volume `volume_carved_ml` and `hidden_ml` its hidden-volume model, both pipeline outputs that the rows builder compares with round 1 (`v_carve`, `-b2_hidden_model`) to 1e-6 mL. The other arms use run 1. The per-view steps are those of `eval.splat_c_fit.align_one` (extent scale about the mean of 6000 surface samples, `s3d_icp.icp`, `fill_voxels`, `unseen_x` with the observed points P for the alignment and all lift points of the item for the 4 mm rule; the sensitivity variants of stage C are not computed).
4. *The fallback of S_hid is literal.* A median alignment residual above 4 mm (a residual of exactly 4 mm is kept), fewer than 2 aligned meshes, or no carve capture of the item gives V_hid = `v_carve` (X := `hidden_ml`, 0.9.9). `splat_c_score.vprime` would pass the model's own term through the clip [0, 0.5 x survivors] as well; the two differ only where `hidden_ml` exceeds half of the survivors. An item without a forced-carve volume has no S_hid.
5. *Items without enough meshes.* An item with fewer than 3 usable meshes (0.9.5) has no value of S_raw, S_ext, S_fuse, S_mid or S_hid (f, which uses no SAM 3D, is still computed); S_fuse needs 3 voxelised meshes. A context of the scorer keeps the items that have a finite value of all four candidate arms under both sensors, the references and oracles are added only where they are finite for those items, and the numbers of items left out are printed.
6. *One extent step.* `eval.s3deasy_fit.extent_scale_rel` is the arithmetic of `baseline_row` on world points (a test compares the two); the oracle O_ext calls it.

**0.10.3 O_ext (A2), reading.** The scenes ship their truth as dense true surface samples (`gt/points.npz`, about 0.5 mm spacing, whole surface including the underside) and the true volume (`gt.json`); the mesh itself is not stored. O_ext = s_ext^3 x V_true, with s_ext = sqrt((h_P / h_M)(L_P / L_M)): h_P, L_P from the item's LiDAR points of the cell (that sensor's own run, plane raised by the item's support offset, as S_ext), h_M, L_M the extents of the true samples along the plane normal and along the points' long axis. The true samples are put into the frame of the run: rung B by the rigid trimmed-ICP registration of the run's fused cloud onto the GT points (`eval.dishfit_gt.register`, the one the budget uses), rungs P and NP by the identity (ground-truth poses). It is computed for every cell (GT-mask and chain-mask, both sensors, three rungs where the cell exists), labelled `oracle`, never a candidate, a blend or an input of a choice. Where the shape and the visible extent agree it is close to V_true; its departure from V_true is the error of the scale step alone (cube law: three times the extent error).

**0.10.4 Scorer, readings of 0.5 to 0.7 where the text is silent.** (a) The rule is `voldial_r2a.loco(..., use_guards=True)` over the 16 candidates exactly as committed: a fold in which no candidate passes the guards G1 (signed median within +-2 % under both sensors on the training rows) and G2 (no category with a shipped-gate median below 10 % ends above 15 %) applies `stock|stock`, the shipped gate, to its held-out items; the number of such folds is printed with the verdict, and the same procedure with the guards off is printed as a labelled read-out (not the rule). (b) "The arm chosen on the GT masks" of the third condition of 0.6 = the rule applied to all GT rows at rung B, guards on, population all, all 46 scenes (one candidate and weight, fixed), applied to the chain-mask rows of the same scenes; if no candidate passes the guards the condition is reported as not evaluated and the verdict cannot be CANDIDATE. (c) "Improves" = the upper end of the paired interval below 0; "includes 0" = lower end <= 0 <= upper end; the signed-median bound of 2 % and the chain-mask bound of 1.0 point are inclusive. (d) 0.6 names no verdict for "the interval excludes 0 on the improving side but a side condition fails": the scorer prints `IMPROVES, NOT A CANDIDATE` with the failed condition and leaves the reading to the planner. (e) The other populations (ge20, without the six flagged scenes) and the arm at rungs P and NP are read-outs and decide nothing. (f) The category of every row is its scene's (`easy_split_v2.tsv`), never the name of the pipeline's item.

**0.10.5 The checks of 0.7 as code.** (1) The scale step, the fusion, the hull and the completion use no truth: unit tests on a sphere of known volume (the extent, hence the volume, follows the LiDAR points; a mesh at twice the pose scale gives the same S_ext); `Item.truth_ml` and `Item.truth_g` raise when read and no arm reads them; the chain-mask arms are bitwise the same on a copy of the scene from which every truth file was deleted and whose run record carries another true volume; `load_run` drops the run record's `gt_match` (it holds true volumes). (2) Leak check: `eval.s3deasy_leak.LeakGuard` wraps every cell of the fit job (Python audit hook on `open`): on a chain-mask cell no file under a `gt/` directory, no `gt__` / `zadd_gt__` view and nothing of the truth set (`gt.json`, round-1 rows, object and split tables, the harness cell JSONs, dataset meshes, any file named truth) may be opened, on a GT-mask cell only the item's own GT masks of the `gt/` directory, on the oracle only `gt/points.npz` and `gt.json`; a forbidden open aborts the job (exit 4); the receipt (every data file read) is stored in the cell's JSON and `s3deasy_rows` audits every receipt again offline and refuses to build the rows if one is missing, off, dirty or of another mask source; a source scan pins that the fit modules name no truth file or column. Limit: the guard sees what Python opens, not a truth value that is already in memory. (5) The independent re-derivation of the headline numbers by a second agent is a step of the next stage.

**0.10.6 The four real cells (0.6, 0.9.13), worker's reading, dated 2026-12-05 09:21 CST (before any S arm of the full run is scored).** (a) *No GPU is needed.* The SAM 3D outputs of the midterm study still exist on the cluster: the 12-frame set `$P/data/sam3d_real_more` (50 view files, 97 mesh files: pm and mono) and the 2-3 frame set `$P/data/sam3d_real`; the raw scans are in `$S/real_alt/scans/<scan>` (`frames.jsonl`, `masks/`, `depth/`, `lift.npz`). (b) *The arms are the midterm's own path.* `tools/s3deasy_real_cells.py` runs S_raw, S_ext, S_fuse, f and S_mid on the midterm's views (raw ARKit pose, the table plane and item points of the view files and `lift.npz`), with the midterm's rules where they differ from the simulated cells: two items per scan (ids 1 and 2), so the other item is "unknown" in the hull carving, a voxel in front of its observed depth by more than `OTHER_TOL` = 1 cm is free space, voxels under its LiDAR top are excluded (the port `s3deasy_fusion` has this as an optional path, off for the single-item scenes; a test compares it with the archived code on a synthetic two-item scan: equal arrays); a hull frame needs max(1500 px, 0.2 x median) of mask area (the floor kept); a median is taken over any number of meshes and the fusion needs two (the thresholds of the midterm, not the 3 of 0.9.5). (c) *S_hid is not computed on the real cells:* it needs the carve capture of a pipeline run on the real scans (the pattern is `tools.voldial_real_f7` plus `eval.surfbias_run.install_capture`); it is reported as not available, as 0.9.13 allows. (d) *Identity check, not a new result:* `report` compares the signed errors of the arms (true volumes of `results/corrfit_real/real_cells.csv`, scoring only) with the midterm's own printed table (`results/sam3d_real/improvements/REPORT.md`: pm/raw, a, d, f, h; integers, so a difference of at most 0.6 points is a match) and, for the 2-3 frame set, the per-frame raw and extent-matched volumes with the committed `results/sam3d_real/<scan>/volumes.json` (0.1 mL). The real cells select nothing.

**0.10.7 Two implementation facts that change no number.** `fit_cell` was factored into `mesh_pass` (the per-view baseline row and voxelised mesh) and `sam_arms` (S_raw, S_ext, S_fuse, S_mid) so that the cells and the real cells run one code path; the tests of 0.10.1 pass unchanged and bitwise-equal arms are required between the GT-mask and chain-mask fits of the same pixels. S_hid in the frame of run 2 (a cell whose stock gate chose plane closing) is covered by a unit test on a synthetic cell (item row without a carve volume in run 1, `volume_carved_ml`, `hidden_ml` and the capture in run 2; a run 2 whose poses differ from run 1's by 1 mm is recorded in `diag.carve_run_pose_maxdiff` and its own frame is used); the two smoke scenes of the dry run had no run 2, so the first real exercise of that branch is the full fit: the next stage counts `hid_error` entries (must be 0) and the S_hid fallbacks per cell.

**0.10.8 Real cells: what the first run on the cluster found (worker, dated 2026-12-05 09:38 CST, the time of the commit that carries it; no S arm of the full run is involved).** The first run of `tools.s3deasy_real_cells` (job 35827812, committed code 750fe216) found that the midterm's inputs are no longer where the midterm's code looks: the label maps are not in `$S/real_alt/scans/<scan>/masks/` (only an empty `raw/`) but in `$P/geom_real/masks/<scan>/masks/<frame>.png` (960 x 720, ids 1 / 2 / 254), so the hull had no frames; and `$S/real_alt/scans/<scan>/lift.npz` is not the lift the midterm's views were built from (S_raw, which does not depend on the points, matched the midterm's rows to 0.1 mL on all four item-scans, while S_ext and S_fuse of scan 212836 differed from them by 12 to 21 %, of scan 213105 by about 1 %); the cluster mirror of the midterm's data, `$P/data/sam3d_real/scans/<scan>/lift.npz`, is the candidate. The tool therefore takes the label maps and the lift from named directories (`--masks-root`, `--lift-root`), the identity check compares VOLUMES with the midterm's own rows re-scored with the corrected fill (`results/sam3d_real/improvements/fill_fixed/combine_{more,base}/results.json`; REPORT.md's printed integers use the old fill for pm/raw and a), within 0.5 % or 0.2 mL, and the fit refuses a cell with fewer than 2 valid hull frames (the first run had silently returned the hull of no view, the whole grid). The first run's output was overwritten by the second.

**0.10.9 Real cells: the second run, and the carve rule of the midterm's reported f and h (worker, dated 2026-12-05 09:54 CST; no S arm of the full run is involved).** With the label maps and the lift of 0.10.8 the second run (job 35828523, code e4441fd9) reproduced S_raw, S_ext (a) and S_fuse (d) of all four item-scans in both the 12-frame and the 2-3 frame set to 0.00 mL against the midterm's rows re-scored with the corrected fill (`results/s3deasy/real/real_cells.md`: the port of `baseline_row`, of the extent scale, of the voxelisation and of the SDF fusion is exact on real data), while f and S_mid (h) came out low (f by 1.5 to 5 %, S_mid by 0.7 to 3 %). The corrected-fill re-score of `results/sam3d_real/improvements/FILL_FIX.md` was run with `S3D_OLD_CARVE=1` ("so only the fill differs from the old column"), that is the OLD carve rule of `fusion.py` (the pixels of the other item are skipped, no `OTHER_TOL` depth rule, no exclusion of voxels under the other item's LiDAR top), and the printed f / h numbers of REPORT.md equal that re-score; the rule that the code carries by default (`OTHER_TOL` = 1 cm) is a later change. The tool therefore computes both: `f` and `S_mid` use the OLD rule (the rule of the midterm's reported numbers; the identity check), `f_other_tol` and `S_mid_other_tol` the later default (listed for information). A unit test pins the old rule against the archived code run with `S3D_OLD_CARVE=1`. The simulated cells have one item, where the two rules are the same. **Result of the third run (job 35829427, code 172acd58; `results/s3deasy/real/real_cells.{md,json}`):** all 40 arm x item-scan values (S_raw, S_ext, S_fuse, f, S_mid; four item-scans; the 12-frame and the 2-3 frame set) reproduce the midterm's corrected-fill rows, S_raw, S_ext and S_fuse to 0.000 mL, f to at most 0.047 mL and S_mid to at most 0.024 mL (the residual is the arithmetic of another library version): the port is exact on real data. The per-frame raw volumes of the 2-3 frame set are 0.953 to 0.972 (median 0.961) of the committed old-fill `volumes.json`, as FILL_FIX.md says of the corrected fill. S_hid is not available on the real cells. Under the code's later carve rule (`OTHER_TOL`) the 12-frame f is 92.6 / 258.9 / 91.5 / 252.3 mL against 97.6 / 267.0 / 94.8 / 256.0 mL under the old rule (kiwi and sweet potato of scan 213105, then of scan 212836), listed in the same file.

## 1. The ceiling (Q2; written by the stage-1 worker, numbers only, no verdict)

Files: `results/s3deasy/ceiling/ceiling.md` (every table: rungs B and NP, T0 / T2 / T6, the 46 DEV scenes and without the six flagged scenes, populations all and 20 mL and above), `ceiling.csv` (the rows behind it), `checks.json` (the exactness checks); code `pipeline/eval/s3deasy_ceiling.py` (reuses `eval.voldial_r2a` and `eval.voldial_stats`: category-clustered percentile intervals, B = 10 000, seed 20261206, the same draws for every configuration), tests `pipeline/tests/test_s3deasy_ceiling.py`. The definitions are those of 0.9.11 (committed before the numbers were computed). Median APE in %, [95 % interval], the score = the worse sensor's median, signed medians in %, `diff` = the paired difference of the scores against plane|stock with its interval. Rows: the scored DEV items of `results/voldial/round1/r1_items.csv`, GT masks, stock knob set.

Checks: the four baselines at T0, rung B, all46, populations all and ge20 reproduce the committed `results/voldial/round2a/tables/grids.csv` (13 columns each) with a maximum absolute difference of 7.1e-15; the budget identity holds in every context (maximum deviation of the error of O_hid1 / O_hid2 from the remaining components 1.2e-13 / 1.1e-13 mL; of the forced-carve run's final volume from `v_carve` 0 mL).

### 1.1 T0 (the standard capture), rung B

**all46, population all: 46 items per sensor (ip, v3b), 46 scenes, 21 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend/w0.75 | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| carve/stock | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | 12.9 / 10.7 | 43.4 / 49.5 | 8.8 [3.8, 13.2] | 9.5 [4.9, 12.2] |
| O_hid1 | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2 | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |
| O_plane | 9.2 [6.0, 15.4] | 9.0 [4.0, 11.6] | 9.2 [6.1, 15.4] | -5.8 / -6.7 | 46.0 / 53.1 | 1.5 [-3.1, 6.5] | 2.2 [-4.6, 6.7] |
| O_hid1c | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2c | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |

**all46, population ge20: 37 items per sensor (ip, v3b), 37 scenes, 18 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| blend/w0.75 | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | -0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| stock/stock | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| carve/stock | 15.9 [10.9, 20.3] | 11.8 [8.2, 15.9] | 15.9 [10.9, 20.3] | 15.9 / 11.8 | 42.8 / 32.9 | 10.0 [3.8, 13.7] | 10.0 [5.2, 12.4] |
| O_hid1 | 5.0 [3.4, 7.0] | 5.2 [3.8, 7.5] | 5.2 [4.1, 8.0] | 0.9 / -1.9 | 24.5 / 28.7 | -0.7 [-5.1, 2.9] | -0.6 [-5.3, 1.9] |
| O_hid2 | 1.0 [0.2, 1.9] | 1.9 [0.7, 3.2] | 1.9 [0.8, 3.2] | 0.0 / -0.2 | 11.3 / 9.5 | -4.0 [-9.2, -0.7] | -3.9 [-9.7, -1.8] |
| O_plane | 6.8 [5.0, 10.1] | 6.1 [3.6, 10.2] | 6.8 [5.1, 10.6] | -5.5 / -6.1 | 45.6 / 48.4 | 0.9 [-4.2, 5.7] | 0.9 [-4.2, 5.0] |
| O_hid1c | 5.0 [3.4, 7.0] | 5.2 [3.8, 7.5] | 5.2 [4.1, 8.0] | 0.9 / -1.9 | 24.5 / 28.7 | -0.7 [-5.1, 2.9] | -0.6 [-5.3, 1.9] |
| O_hid2c | 1.0 [0.2, 1.9] | 1.9 [0.7, 3.2] | 1.9 [0.8, 3.2] | 0.0 / -0.2 | 11.3 / 9.5 | -4.0 [-9.2, -0.7] | -3.9 [-9.7, -1.8] |

**without6, population all: 40 items per sensor (ip, v3b), 40 scenes, 20 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 8.1 [3.0, 13.7] | 6.4 [4.1, 9.7] | 8.1 [4.1, 13.7] | 0.5 / -0.7 | 29.3 / 27.1 | 0.0 [0.0, 0.0] | 1.2 [-3.3, 3.4] |
| blend/w0.75 | 7.0 [3.6, 16.1] | 6.3 [4.4, 10.4] | 7.0 [4.5, 16.1] | 2.6 / 1.6 | 34.0 / 32.1 | -1.2 [-3.4, 3.3] | 0.0 [0.0, 0.0] |
| stock/stock | 16.1 [10.2, 23.5] | 12.3 [10.3, 16.1] | 16.1 [10.5, 23.5] | 11.1 / 10.4 | 41.1 / 49.3 | 8.0 [2.0, 11.8] | 9.1 [3.6, 11.3] |
| carve/stock | 16.5 [10.5, 23.8] | 12.9 [10.3, 16.6] | 16.5 [10.9, 23.8] | 11.9 / 10.5 | 41.1 / 49.3 | 8.3 [2.8, 12.8] | 9.5 [4.4, 12.5] |
| O_hid1 | 5.4 [3.9, 7.1] | 4.9 [3.5, 7.1] | 5.4 [4.2, 7.1] | 2.2 / -1.0 | 19.7 / 27.0 | -2.7 [-7.4, 1.2] | -1.6 [-9.8, 0.8] |
| O_hid2 | 0.7 [0.2, 1.9] | 1.8 [0.8, 3.5] | 1.8 [0.8, 3.5] | 0.0 / -0.2 | 9.8 / 11.2 | -6.3 [-11.8, -2.0] | -5.2 [-14.2, -2.4] |
| O_plane | 7.0 [5.1, 11.2] | 6.1 [3.8, 10.4] | 7.0 [5.5, 11.2] | -4.9 / -4.7 | 27.1 / 35.0 | -1.1 [-6.0, 4.2] | 0.1 [-8.1, 4.3] |
| O_hid1c | 5.4 [3.9, 7.1] | 4.9 [3.5, 7.1] | 5.4 [4.2, 7.1] | 2.2 / -1.0 | 19.7 / 27.0 | -2.7 [-7.4, 1.2] | -1.6 [-9.8, 0.8] |
| O_hid2c | 0.7 [0.2, 1.9] | 1.8 [0.8, 3.5] | 1.8 [0.8, 3.5] | 0.0 / -0.2 | 9.8 / 11.2 | -6.3 [-11.8, -2.0] | -5.2 [-14.2, -2.4] |

**without6, population ge20: 31 items per sensor (ip, v3b), 31 scenes, 17 categories.**

| config | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|
| plane/stock | 5.9 [2.9, 12.1] | 5.3 [1.9, 8.0] | 5.9 [3.0, 12.1] | 0.6 / 0.3 | 29.1 / 21.6 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 3.6] |
| blend/w0.75 | 5.9 [2.4, 14.2] | 4.9 [3.2, 7.5] | 5.9 [4.2, 14.2] | 2.9 / 3.5 | 31.8 / 21.9 | -0.0 [-3.6, 2.6] | 0.0 [0.0, 0.0] |
| stock/stock | 12.6 [10.1, 19.8] | 11.3 [6.2, 15.7] | 12.6 [10.1, 19.8] | 12.6 / 11.3 | 40.3 / 22.6 | 6.7 [2.0, 12.4] | 6.7 [3.9, 11.8] |
| carve/stock | 15.9 [10.5, 22.7] | 11.8 [8.0, 16.1] | 15.9 [10.5, 22.7] | 15.9 / 11.8 | 40.3 / 23.2 | 10.0 [2.7, 13.7] | 10.0 [4.7, 13.0] |
| O_hid1 | 4.5 [2.3, 5.7] | 4.6 [3.2, 6.2] | 4.6 [3.5, 6.2] | 2.0 / -0.2 | 12.5 / 12.0 | -1.3 [-6.9, 1.5] | -1.2 [-8.7, 0.6] |
| O_hid2 | 0.3 [0.2, 1.3] | 1.3 [0.5, 2.5] | 1.3 [0.5, 2.5] | 0.0 / -0.0 | 4.1 / 7.5 | -4.6 [-11.0, -1.4] | -4.6 [-13.1, -2.0] |
| O_plane | 6.0 [4.0, 7.5] | 3.9 [3.0, 7.7] | 6.0 [4.0, 8.8] | -4.8 / -3.8 | 14.0 / 17.6 | 0.1 [-6.9, 3.2] | 0.2 [-8.1, 3.4] |
| O_hid1c | 4.5 [2.3, 5.7] | 4.6 [3.2, 6.2] | 4.6 [3.5, 6.2] | 2.0 / -0.2 | 12.5 / 12.0 | -1.3 [-6.9, 1.5] | -1.2 [-8.7, 0.6] |
| O_hid2c | 0.3 [0.2, 1.3] | 1.3 [0.5, 2.5] | 1.3 [0.5, 2.5] | 0.0 / -0.0 | 4.1 / 7.5 | -4.6 [-11.0, -1.4] | -4.6 [-13.1, -2.0] |

### 1.2 Score [95 %] of every configuration at every capture and rung (population all)

**all46: 46 items per sensor.** The rows O_* use the truth of the budget rows; rung NP has the same depth for both sensors.

| config | B T0 | B T2 | B T6 | NP T0 | NP T2 | NP T6 |
|---|---|---|---|---|---|---|
| plane/stock | 7.7 [4.1, 12.1] | 7.7 [6.0, 12.0] | 9.5 [7.9, 14.1] | 5.7 [3.3, 8.8] | 6.3 [4.7, 8.7] | 10.0 [4.8, 14.0] |
| blend/w0.75 | 7.0 [4.9, 14.8] | 9.7 [6.6, 13.2] | 9.1 [7.3, 12.6] | 4.7 [2.9, 9.5] | 5.8 [3.9, 8.0] | 8.3 [4.7, 10.9] |
| stock/stock | 16.1 [10.9, 22.7] | 13.2 [8.9, 21.7] | 10.7 [7.9, 16.9] | 9.4 [6.7, 17.4] | 6.6 [5.2, 7.9] | 6.6 [5.4, 8.3] |
| carve/stock | 16.5 [10.9, 23.5] | 13.6 [9.6, 21.7] | 15.3 [10.2, 21.1] | 9.4 [6.7, 17.4] | 6.6 [5.2, 7.9] | 6.6 [5.4, 8.3] |
| O_hid1 | 6.0 [4.8, 11.5] | 14.1 [8.1, 23.9] | 17.5 [12.6, 31.3] | 2.4 [1.8, 4.2] | 3.8 [2.6, 8.2] | 4.3 [2.9, 8.3] |
| O_hid2 | 2.5 [1.3, 3.8] | 5.3 [3.1, 7.8] | 7.6 [5.3, 12.3] | 0.7 [0.4, 1.4] | 0.9 [0.4, 1.9] | 0.9 [0.3, 1.9] |
| O_plane | 9.2 [6.1, 15.4] | 12.3 [10.2, 19.3] | 21.5 [15.7, 25.8] | 6.1 [5.0, 7.8] | 11.5 [7.3, 14.2] | 19.5 [17.4, 23.0] |
| O_hid1c | 6.0 [4.8, 11.5] | 14.1 [8.1, 23.9] | 18.2 [12.6, 31.3] | 2.4 [1.8, 4.2] | 3.8 [2.6, 8.2] | 4.3 [2.9, 8.3] |
| O_hid2c | 2.5 [1.3, 3.8] | 5.3 [3.1, 7.8] | 8.2 [5.3, 13.8] | 0.7 [0.4, 1.4] | 0.9 [0.4, 1.9] | 0.9 [0.3, 1.9] |

**without6: 40 items per sensor.** The rows O_* use the truth of the budget rows; rung NP has the same depth for both sensors.

| config | B T0 | B T2 | B T6 | NP T0 | NP T2 | NP T6 |
|---|---|---|---|---|---|---|
| plane/stock | 8.1 [4.1, 13.7] | 7.7 [6.0, 12.1] | 9.5 [7.9, 13.9] | 6.8 [3.3, 11.0] | 6.3 [4.8, 8.8] | 10.0 [6.1, 13.8] |
| blend/w0.75 | 7.0 [4.5, 16.1] | 10.6 [6.8, 13.7] | 9.1 [7.6, 12.6] | 4.8 [3.5, 11.3] | 6.1 [3.5, 8.2] | 8.3 [4.7, 10.8] |
| stock/stock | 16.1 [10.5, 23.5] | 14.0 [11.3, 22.2] | 11.9 [8.1, 19.3] | 9.3 [6.6, 18.8] | 6.6 [5.0, 10.0] | 6.9 [5.4, 9.2] |
| carve/stock | 16.5 [10.9, 23.8] | 14.0 [11.3, 22.2] | 15.3 [9.8, 27.2] | 9.3 [6.6, 18.8] | 6.6 [5.0, 10.0] | 6.9 [5.4, 9.2] |
| O_hid1 | 5.4 [4.2, 7.1] | 9.1 [7.6, 21.0] | 15.4 [10.2, 33.1] | 2.2 [1.6, 3.3] | 3.5 [2.2, 4.5] | 3.6 [2.8, 4.8] |
| O_hid2 | 1.8 [0.8, 3.5] | 4.5 [3.0, 7.2] | 7.1 [3.7, 8.9] | 0.6 [0.3, 1.1] | 0.6 [0.2, 1.9] | 0.7 [0.2, 1.7] |
| O_plane | 7.0 [5.5, 11.2] | 11.5 [9.6, 14.4] | 19.1 [14.5, 22.2] | 5.7 [3.9, 6.8] | 10.7 [6.5, 13.6] | 18.6 [13.5, 21.4] |
| O_hid1c | 5.4 [4.2, 7.1] | 9.1 [7.6, 21.0] | 16.4 [10.2, 33.1] | 2.2 [1.6, 3.3] | 3.5 [2.2, 4.5] | 3.6 [2.8, 4.8] |
| O_hid2c | 1.8 [0.8, 3.5] | 5.0 [3.0, 7.2] | 7.2 [4.1, 12.3] | 0.6 [0.3, 1.1] | 0.6 [0.2, 1.9] | 0.7 [0.2, 1.7] |

### 1.3 What the numbers are (read off the tables above; no verdict)

* all46, all, T0: at rung B plane|stock scores 7.7 [4.1, 12.1], blend|w0.75 7.0 [4.9, 14.8], carve|stock 16.5 [10.9, 23.5]; O_hid1 6.0 [4.8, 11.5] (diff -1.6 [-5.5, 3.1]), O_hid2 2.5 [1.3, 3.8] (diff -5.2 [-9.8, -1.4]), O_plane 9.2 [6.1, 15.4] (diff 1.5 [-3.1, 6.5]); at rung NP plane|stock 5.7 [3.3, 8.8], O_hid1 2.4 [1.8, 4.2] (diff -3.2 [-6.7, 0.1]), O_hid2 0.7 [0.4, 1.4] (diff -5.0 [-8.3, -2.1]); n = 46 items per sensor.
* all46, ge20, T0: at rung B plane|stock scores 5.9 [3.1, 11.2], blend|w0.75 5.9 [4.4, 10.6], carve|stock 15.9 [10.9, 20.3]; O_hid1 5.2 [4.1, 8.0] (diff -0.7 [-5.1, 2.9]), O_hid2 1.9 [0.8, 3.2] (diff -4.0 [-9.2, -0.7]), O_plane 6.8 [5.1, 10.6] (diff 0.9 [-4.2, 5.7]); at rung NP plane|stock 5.1 [2.7, 8.8], O_hid1 2.3 [1.7, 2.7] (diff -2.8 [-6.9, -0.3]), O_hid2 0.6 [0.3, 1.8] (diff -4.5 [-8.5, -1.8]); n = 37 items per sensor.
* without6, all, T0: at rung B plane|stock scores 8.1 [4.1, 13.7], blend|w0.75 7.0 [4.5, 16.1], carve|stock 16.5 [10.9, 23.8]; O_hid1 5.4 [4.2, 7.1] (diff -2.7 [-7.4, 1.2]), O_hid2 1.8 [0.8, 3.5] (diff -6.3 [-11.8, -2.0]), O_plane 7.0 [5.5, 11.2] (diff -1.1 [-6.0, 4.2]); at rung NP plane|stock 6.8 [3.3, 11.0], O_hid1 2.2 [1.6, 3.3] (diff -4.6 [-8.8, -0.9]), O_hid2 0.6 [0.3, 1.1] (diff -6.2 [-10.4, -2.6]); n = 40 items per sensor.
* without6, ge20, T0: at rung B plane|stock scores 5.9 [3.0, 12.1], blend|w0.75 5.9 [4.2, 14.2], carve|stock 15.9 [10.5, 22.7]; O_hid1 4.6 [3.5, 6.2] (diff -1.3 [-6.9, 1.5]), O_hid2 1.3 [0.5, 2.5] (diff -4.6 [-11.0, -1.4]), O_plane 6.0 [4.0, 8.8] (diff 0.1 [-6.9, 3.2]); at rung NP plane|stock 6.8 [2.7, 10.7], O_hid1 2.1 [1.5, 2.5] (diff -4.7 [-8.9, -0.9]), O_hid2 0.4 [0.2, 0.9] (diff -6.4 [-10.4, -2.2]); n = 31 items per sensor.


## 2. Stage-1 record (written by the stage-1 worker at the end of stage 1; what was built and run; numbers come from the files named; nothing of it is a result about SAM 3D)

**Commits** (branch `worktree-state-of-work-and-fixes`, nothing pushed, no attribution line): 0720badf section 0 and A1 (07:37 CST); 8509492c the reading 0.9 (07:43 CST); 12deb185 the ceiling, section 1 (07:46 CST); 8f4e3650, 8f14d264, 80453321, a711450b, ceef3ca2, beccf6ac the inputs, the capture wrapper, the scale step, the scripts and tests; the commit of this section (`git log --grep s3deasy`) adds the view summary and the checks. Tests: `pipeline/tests/test_s3deasy_{ceiling,views,stock,meshcheck,fit,replay_check}.py` (all pass locally); seal check (`scripts/famm_seal_check.py`) clean for every new path; nothing under `pipeline/foodscan/` touched.

**Views** (`results/s3deasy/views/picks_summary.{csv,json}`, from the `picks/*.json` the builder writes): 1161 views of 97 items: ground-truth masks 552 (46 items = the 46 DEV scenes, 12 frames each), chain masks 549 (46 items = the scored SAM instance of each scene; 12 frames each except s998003 with 9, the only item with fewer than 12 candidate frames even at the lowest tier), restored DEV scenes 60 (5 items, GT masks only); area tiers used {'8000': 81, '2500': 15, '100': 1} (first value = 8000 px, the midterm's); every item has at least 3 views. Built by `python -m eval.s3deasy_views gt|sam` (CPU arrays 35821986 / 35822591 for the GT views, 35822593 for the chain-mask views; code `a711450b` after the first build `8f14d264`: the second GT build changed only the azimuth diagnostics, the picked frame indices of all 51 GT items are identical).

**The replay of the chain's masks and the capture runs**: `eval.s3deasy_stock` calls `eval.voldial_run.run_cell` unchanged and saves, per run, the lift, the per-frame SAM label maps, the fused cloud and plane, the carve survivors, the in-run poses and the run's items (`run.json`). The replay of the SAM 3 dump through the harness (iphone_v2, T0, rung B, stock knobs, 46 cells; arrays 35821987 for the 2 smoke cells, 35822592 for the rest): `python -m tools.s3deasy_replay_check` against `results/voldial/round1/r1_items.csv`: 46 cells, 52 item rows (6 phantom instances included), the volumes (`v_stock`, `v_carve`, `v_plane`, `v_env`, true volume) equal round 1's to a maximum absolute difference of 5.7e-14 mL, no row missing on either side, `scored` and the matched true id equal (`results/s3deasy/checks/replay_check_T0_ip_B_sam.json`; the two-scene smoke replay: `replay_check_smoke_2scenes.json`, 2.8e-14 mL). So the per-frame instance masks the chain-mask views use are exactly the masks round 1's SAM rows were computed from. The other 322 stock runs the fits need (GT masks at rungs B, P, NP and SAM masks at v3b rung B, both sensors, 46 scenes; array 35822732, code `a711450b`) write to `$S/s3deasy/stock/{cells,captures}` (368 of 368 captures done, 0 error cells); the same check over all eight cell tags (EASY_T0_{ip,v3b}_{B,P,NP}_gt_stock, EASY_T0_{ip,v3b}_B_sam_stock): 368 cells, 380 item rows, maximum absolute difference 5.7e-14 mL, no mismatch of volumes, ids or `scored` flags (`results/s3deasy/checks/stock_identity_all_tags.json`).

**GPU jobs** (logged in `/home/nate/Thesis/COORDINATION.md` before submission): one job, `s3e_run` 35823293 (`scripts/bouchet/s3e_gpu.sbatch`, code `beccf6ac`; partitions gpu_h100,gpu_h200, --nice=500, 1 GPU, 6 CPUs, 48 GB, time limit 04:00:00 = the cap of A1): stage SMOKE (scenes s998001 and s998043, 48 views of both mask sources, output `$S/s3deasy/smoke_out`, then the mesh check and an extent-scaled volume check; a failed mesh check stops the job before the full run), stage FULL (all 1161 views, output `$S/s3deasy/sam3d_out`; the two smoke scenes are recomputed there, which gives a run-to-run comparison). Submitted 2026-12-05 08:14 CST after the planner's amendment A1 and the reading 0.9 were committed (0720badf 07:37, 8509492c 07:43) and before any SAM 3D output of an EASY-single item existed. Earlier submission attempts (a separate smoke and a full job behind it) were cancelled before they started (the first was refused by gpu_h200: 8 CPUs per GPU). The job started at 08:14:42 CST on an H100 80 GB (node a1127u27n01); **the smoke stage passed** at 08:21:10 CST: 48 of 48 views have a finite closed mesh (`$S/s3deasy/meshcheck_s3e_smoke.json`; the runner's log `smoke_out/run_log.jsonl`: mean 5.33 s per view, about 600 000 vertices and 11 MB per mesh, peak GPU memory 18 GB) and the full stage started at 08:21:22 CST. The extent-scaled volume check of the smoke meshes (CPU job 35824055, `tools.s3deasy_smoke_volume`, no truth read, nothing compared) gave finite positive S_raw and S_ext for all four (scene, mask source) items, 12 of 12 meshes usable each (`$S/s3deasy/smoke_volume.json`).

**What the T0 capture gives (diagnostic, from `picks_summary.json`)**: the 24 frames sweep an arc of the circle around the item; the largest azimuth gap among the candidate frames of an item is median 82 degrees, 90th percentile 155, maximum 255 over the 97 items (the picked frames: 87 / 156 / 255). The frame rule cannot add coverage the capture does not have; the hull of method f and the fusion of method d see the item from that arc only.

## 3. The DEV result of the SAM 3D arms (stage 2b: the one DEV scoring)

Sources: `results/s3deasy/score/tables.csv`, `results/s3deasy/score/summary.json`, `results/s3deasy/checks/fit_summary.json`, `results/s3deasy/checks/hid_errors.json`, `results/s3deasy/checks/rows_checks.json`

Written by the stage-2b worker after the scorer's output was committed (046f465a, 10:43:55 CST); the item rows were committed before it (7060348b, 10:43:17 CST) and amendment A3 before both (37025c9d, 10:19:33 CST). The scorer ran once (`python -m eval.s3deasy_score --rows results/s3deasy/item_rows.csv --out results/s3deasy/score`, B = 10 000) with no definition changed; every table below is cut out of its output by `tools.s3deasy_doc_tables` (the scorer's own row format) or copied from `report.md`, and section 6 checks every number of sections 3 to 5 against the files they name. Medians are median absolute percentage errors in %, `[a, b]` is the 95 % category-clustered percentile interval (B = 10 000, seed 20261206, the same draws for every configuration of a context), the score is the worse sensor's median, `score minus X` is the paired difference of the scores (negative = better than X). The categories of the items are their scenes' (`results/voldial/easy_split_v2.tsv`).

### 3.1 What ran

* The CPU fits: 368 cells (8 cell tags: GT masks at rungs B, P, NP and the chain's masks at rung B, both sensors, x 46 DEV scenes; code tree `$S/s3deasy/fit_172acd58`, the s3deasy code of commit cbac471f), 4410 views, meshes of the GPU job 35823293: 12 usable meshes in 366 cells and 9 in 2 cells (the chain-mask views of s998003 number 9), no cell below 3 meshes, no error file, every one of the 736 leak receipts clean; mean 67.9 s and at most 239.1 s per cell (`results/s3deasy/checks/fit_summary.json`).
* The item rows: 5428 rows (`results/s3deasy/item_rows.csv`); the builder's checks passed: the category of every row is its scene's (0 mismatches), the fits' own forced-carve volume and hidden-volume model equal round 1's to 1e-6 mL in all 368 cells, the oracle's true volume equals round 1's, no row of a TEST scene (`results/s3deasy/checks/rows_checks.json`).
* S_hid fell back to the carve volume (median residual of the aligned meshes above 4 mm) in two cells: median residual 4.23 mm above 4 mm, median residual 4.84 mm above 4 mm (`results/s3deasy/checks/fit_summary.json`).
* **Gate failed, reported and not repaired: 60 `hid_error` entries.** `tools.s3deasy_fit_summary` wants none and exited 1. All 60 are the same error, `IndexError('index -1 is out of bounds for axis 0 with size 0')` in the per-view S_hid step, in 23 cells of three scenes (s998003 and s998004, asparagus; s998041, green bean: thin items), at most 7 of the 12 views of a cell and at least 2 views aligned in every affected cell, so S_hid of those cells is the median over the views that aligned and no cell fell back or lost its S_hid volume (`results/s3deasy/checks/hid_errors.json`, `tools.s3deasy_hid_errors`). The cause, reproduced on a toy: the vendored midterm ICP (`s3d_icp.icp`, a verbatim copy) takes a quantile over the mesh samples that lie more than 6 mm above the item plane, and a thin item can leave none; numpy raises exactly this `IndexError` on an empty quantile. Nothing was changed or re-run: the arm is the registered one and these views are missing from the median of three DEV items.

### 3.2 The verdict of section 0.6, as the scorer prints it

* **WORSE** (GT masks, rung B, T0, 46 items per sensor in 21 categories, population all; `results/s3deasy/score/summary.json`, `results/s3deasy/score/report.md`). The rule as committed (`voldial_r2a.loco`, guards G1 / G2 on, leave-one-category-out, 16 candidates) scores 11.5 [7.1, 22.5] against 7.7 for plane|stock on the same rows; paired difference 3.8 [0.0, 10.9]. The lower end of the interval is 0.01, above 0 by a hair, so condition 1 (the interval excludes 0 on the improving side) fails on the wrong side.
* Condition 2 (signed median within +-2 % under both sensors): 5.3 at ip and -2.0 at v3b, fails. Condition 3 (with the chain's masks the arm chosen on the GT masks is not worse than plane closing by more than 1.0 point) is not evaluated: no candidate passes the guards on all 46 GT rows (`n_admissible` 0 of 16), so no arm is chosen (`chosen_on_gt` none) and the verdict cannot be CANDIDATE (`results/s3deasy/score/summary.json`).
* Why the label is what it is: in 10 of 21 folds no candidate passed the guards on the training rows, and the rule then applies the shipped gate (stock|stock, 16.1 [10.9, 22.7] on these rows) to the held-out categories. G1 asks a signed median within +-2 % under both sensors on the training rows; the S arms carry a bias (signed medians in the table of 3.3), so the guarded procedure is mostly a statement about the shipped gate, the case the planner's finding 2a.6 expected. The label is therefore a fact about the registered rule, not about the best S configuration (`results/s3deasy/score/tables.csv`, `results/s3deasy/score/summary.json`).
* Read-out, the same procedure with the guards off (labelled; not the rule): 5.8 [3.9, 11.1], difference to plane closing -1.8 [-3.2, 1.0], folds without an admissible candidate 0 of 21; it picks S_mid|w0.75 in all 21 folds; signed medians 1.2 at ip and 0.1 at v3b. The interval includes 0 (the scorer's reading of this quantity would be NULL, `results/s3deasy/score/summary.json`).
* Other populations, same three quantities, GT masks, rung B (they decide nothing; `results/s3deasy/score/summary.json`): population 20 mL and above (37 items per sensor in 18 categories): NULL, difference 2.2 [-0.8, 8.7], the rule's in-sample choice `S_hid|w0.75`; without the six flagged scenes (40 items per sensor in 20 categories): WORSE, difference 8.0 [2.1, 11.9], 18 of 20 folds applied the shipped gate; without the six and 20 mL and above (31 items per sensor in 17 categories): WORSE, difference 5.4 [1.8, 12.1].
* With the chain's masks (`sam`, rung B, T0, 46 items per sensor in 21 categories, population all; `results/s3deasy/score/summary.json`) the guards admit candidates and the rule chooses `S_hid|w0.5` or `S_hid|w0.75` in all 21 folds but one; the procedure scores 9.1 [5.0, 14.5] against 7.9 for plane|stock, difference 1.2 [-2.8, 3.6] (includes 0); with the guards off 10.2 [5.6, 14.6], difference 2.3 [-2.0, 4.9].

### 3.3 The arms against plane closing (tables)

GT masks, rung B, T0, population all: 46 items per sensor in 21 categories, 46 scenes (rows cut from `results/s3deasy/score/tables.csv`; the full table with every blend is in `results/s3deasy/score/report.md`). Rows: the baselines, the four S arms, the best blend of each S arm, the in-sample choices of the rule (guards on and off), the references S_raw and f, the oracles (they use the truth and select nothing).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 7.7 [3.1, 12.1] | 5.8 [3.1, 8.9] | 7.7 [4.1, 12.1] | 0.7 / -0.1 | 30.0 / 27.1 | 0.0 [0.0, 0.0] | 0.7 [-3.3, 2.5] |
| blend/w0.75 | baseline | 7.0 [4.4, 14.8] | 6.0 [4.4, 9.9] | 7.0 [4.9, 14.8] | 3.6 / 2.3 | 34.5 / 32.8 | -0.7 [-2.5, 3.3] | 0.0 [0.0, 0.0] |
| blend/w0.5 | baseline | 9.4 [5.2, 18.1] | 8.4 [5.1, 9.9] | 9.4 [5.7, 18.1] | 7.1 / 5.4 | 36.7 / 38.5 | 1.8 [-1.1, 6.3] | 2.5 [-0.4, 5.1] |
| blend/w0.25 | baseline | 12.3 [7.4, 20.7] | 10.6 [7.2, 12.2] | 12.3 [7.6, 20.7] | 10.1 / 8.1 | 40.4 / 43.4 | 4.7 [1.0, 10.0] | 5.4 [1.8, 8.5] |
| stock/stock | baseline | 16.1 [10.7, 22.7] | 12.3 [10.4, 16.1] | 16.1 [10.9, 22.7] | 12.7 / 10.5 | 43.4 / 49.5 | 8.4 [3.5, 12.1] | 9.1 [4.4, 11.3] |
| carve/stock | baseline | 16.5 [10.9, 23.5] | 12.8 [10.5, 16.3] | 16.5 [10.9, 23.5] | 12.9 / 10.7 | 43.4 / 49.5 | 8.8 [3.8, 13.2] | 9.5 [4.9, 12.2] |
| S_ext | candidate | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |
| S_fuse | candidate | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 14.4 [3.2, 26.7] | 15.1 [3.8, 26.5] |
| S_mid | candidate | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | 10.4 [8.6, 14.3] | 6.3 / 2.7 | 28.0 / 23.1 | 2.8 [-1.0, 7.5] | 3.5 [-2.3, 7.3] |
| S_hid | candidate | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 7.2 [5.9, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | -0.5 [-4.4, 4.5] | 0.2 [-6.4, 4.6] |
| S_ext/w0.75 | candidate | 9.1 [6.8, 12.3] | 9.9 [5.5, 14.6] | 9.9 [7.3, 14.6] | -4.0 / -5.4 | 23.7 / 26.3 | 2.2 [-1.3, 7.4] | 2.9 [-3.4, 7.4] |
| S_fuse/w0.75 | candidate | 7.8 [4.9, 13.2] | 9.2 [5.6, 12.2] | 9.2 [5.8, 13.2] | -2.7 / -5.8 | 24.8 / 24.4 | 1.5 [-2.1, 5.6] | 2.2 [-3.7, 5.4] |
| S_mid/w0.75 | candidate | 5.8 [3.0, 11.1] | 5.3 [3.8, 7.2] | 5.8 [3.9, 11.1] | 1.2 / 0.1 | 26.2 / 26.0 | -1.8 [-3.2, 1.0] | -1.1 [-4.8, 0.6] |
| S_hid/w0.25 | candidate | 6.7 [5.4, 11.5] | 6.4 [4.9, 9.9] | 6.7 [5.7, 11.5] | 0.5 / -2.1 | 23.0 / 23.4 | -1.0 [-3.9, 3.4] | -0.3 [-5.5, 3.6] |
| S_raw | reference | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 15.5 [10.8, 31.6] | 8.3 / 8.3 | 48.1 / 48.1 | 7.9 [1.1, 25.3] | 8.6 [-0.3, 25.2] |
| f | reference | 23.7 [17.1, 30.1] | 17.7 [14.6, 24.5] | 23.7 [17.1, 30.1] | 23.7 / 17.7 | 50.5 / 44.1 | 16.0 [8.3, 20.7] | 16.7 [9.7, 19.9] |
| O_ext | oracle | 12.8 [7.7, 16.5] | 19.8 [17.1, 31.2] | 19.8 [17.1, 31.2] | -12.8 / -19.8 | 33.2 / 49.7 | 12.1 [7.9, 23.6] | 12.8 [6.9, 23.8] |
| O_hid1 | oracle | 6.0 [4.5, 11.5] | 5.8 [4.1, 8.0] | 6.0 [4.8, 11.5] | 1.4 / -2.0 | 26.0 / 38.3 | -1.6 [-5.5, 3.1] | -0.9 [-8.0, 2.8] |
| O_hid2 | oracle | 1.2 [0.4, 2.4] | 2.5 [1.3, 3.8] | 2.5 [1.3, 3.8] | 0.0 / -0.4 | 11.3 / 11.8 | -5.2 [-9.8, -1.4] | -4.5 [-12.5, -2.1] |
| O_plane | oracle | 9.2 [6.0, 15.4] | 9.0 [4.0, 11.6] | 9.2 [6.1, 15.4] | -5.8 / -6.7 | 46.0 / 53.1 | 1.5 [-3.1, 6.5] | 2.2 [-4.6, 6.7] |

GT masks, rung B, T0, population 20 mL and above: 37 items per sensor in 18 categories, 37 scenes (rows cut from `results/s3deasy/score/tables.csv`; the full table with every blend is in `results/s3deasy/score/report.md`). Rows: the baselines, the four S arms, the best blend of each S arm, the in-sample choices of the rule (guards on and off), the references S_raw and f, the oracles (they use the truth and select nothing).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 5.9 [3.0, 11.2] | 4.7 [2.0, 6.6] | 5.9 [3.1, 11.2] | 0.7 / 0.5 | 29.1 / 23.8 | 0.0 [0.0, 0.0] | 0.0 [-2.6, 2.3] |
| blend/w0.75 | baseline | 5.9 [4.3, 10.6] | 4.9 [3.2, 7.2] | 5.9 [4.4, 10.6] | 4.3 / 4.2 | 32.7 / 25.9 | -0.0 [-2.3, 2.6] | 0.0 [0.0, 0.0] |
| blend/w0.5 | baseline | 8.0 [4.1, 13.5] | 6.7 [4.8, 8.6] | 8.0 [5.1, 13.5] | 7.9 / 6.7 | 36.3 / 28.0 | 2.1 [-1.6, 5.9] | 2.1 [-0.6, 5.1] |
| blend/w0.25 | baseline | 11.4 [6.7, 17.8] | 9.7 [6.2, 11.7] | 11.4 [7.1, 17.8] | 11.1 / 9.7 | 39.8 / 30.2 | 5.5 [0.6, 9.8] | 5.6 [1.5, 8.2] |
| stock/stock | baseline | 12.9 [10.5, 19.1] | 11.3 [8.2, 15.3] | 12.9 [10.5, 19.1] | 12.9 / 11.3 | 42.8 / 32.5 | 7.0 [3.6, 12.8] | 7.1 [4.6, 11.8] |
| carve/stock | baseline | 15.9 [10.9, 20.3] | 11.8 [8.2, 15.9] | 15.9 [10.9, 20.3] | 15.9 / 11.8 | 42.8 / 32.9 | 10.0 [3.8, 13.7] | 10.0 [5.2, 12.4] |
| S_ext | candidate | 9.4 [4.3, 19.9] | 18.1 [8.0, 27.2] | 18.1 [8.2, 27.2] | -5.9 / -18.1 | 32.9 / 41.9 | 12.2 [-0.4, 22.7] | 12.3 [-0.3, 21.9] |
| S_fuse | candidate | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 14.4 [3.3, 24.2] | 14.5 [4.3, 23.2] |
| S_mid | candidate | 9.8 [5.6, 13.3] | 9.3 [7.4, 10.9] | 9.8 [7.7, 13.3] | 6.9 / 5.3 | 22.2 / 16.0 | 3.9 [-0.9, 8.1] | 4.0 [-0.4, 7.4] |
| S_hid | candidate | 6.3 [3.8, 10.8] | 6.1 [4.3, 9.8] | 6.3 [4.5, 10.8] | 0.7 / -4.3 | 21.2 / 22.9 | 0.4 [-3.8, 5.1] | 0.4 [-4.5, 4.8] |
| S_ext/w0.75 | candidate | 7.8 [5.7, 10.7] | 7.5 [3.7, 12.0] | 7.8 [5.7, 12.2] | -2.9 / -2.8 | 19.7 / 20.4 | 1.9 [-1.2, 6.8] | 1.9 [-1.1, 6.3] |
| S_fuse/w0.75 | candidate | 7.1 [4.8, 11.3] | 7.7 [2.9, 10.6] | 7.7 [4.9, 11.3] | -2.5 / -2.2 | 15.0 / 15.0 | 1.8 [-2.0, 5.7] | 1.9 [-2.1, 5.2] |
| S_mid/w0.75 | candidate | 5.5 [1.8, 8.6] | 4.6 [3.5, 6.7] | 5.5 [3.8, 8.6] | 1.2 / 1.4 | 25.2 / 20.5 | -0.4 [-3.1, 1.4] | -0.3 [-3.3, 0.8] |
| S_hid/w0.75 | candidate | 6.4 [1.9, 8.6] | 5.9 [2.8, 7.4] | 6.4 [3.3, 8.6] | -0.1 / -1.9 | 22.3 / 17.4 | 0.5 [-2.5, 2.3] | 0.5 [-3.1, 2.3] |
| S_hid/w0.5 | candidate | 5.9 [2.9, 9.0] | 6.0 [3.2, 8.2] | 6.0 [4.0, 9.0] | 0.4 / -2.0 | 19.9 / 15.8 | 0.1 [-3.3, 2.9] | 0.1 [-3.6, 2.4] |
| S_raw | reference | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 14.7 [10.0, 29.9] | 6.5 / 6.5 | 44.9 / 44.9 | 8.8 [1.7, 25.0] | 8.9 [1.7, 23.6] |
| f | reference | 23.4 [16.9, 30.6] | 19.5 [16.8, 25.6] | 23.4 [17.2, 30.6] | 23.4 / 19.5 | 50.5 / 43.1 | 17.5 [10.0, 22.5] | 17.5 [11.2, 21.7] |
| O_ext | oracle | 11.9 [6.3, 15.5] | 19.0 [15.4, 25.1] | 19.0 [15.4, 25.1] | -11.9 / -19.0 | 23.5 / 39.6 | 13.1 [7.8, 19.6] | 13.1 [8.0, 19.1] |
| O_hid1 | oracle | 5.0 [3.4, 7.0] | 5.2 [3.8, 7.5] | 5.2 [4.1, 8.0] | 0.9 / -1.9 | 24.5 / 28.7 | -0.7 [-5.1, 2.9] | -0.6 [-5.3, 1.9] |
| O_hid2 | oracle | 1.0 [0.2, 1.9] | 1.9 [0.7, 3.2] | 1.9 [0.8, 3.2] | 0.0 / -0.2 | 11.3 / 9.5 | -4.0 [-9.2, -0.7] | -3.9 [-9.7, -1.8] |
| O_plane | oracle | 6.8 [5.0, 10.1] | 6.1 [3.6, 10.2] | 6.8 [5.1, 10.6] | -5.5 / -6.1 | 45.6 / 48.4 | 0.9 [-4.2, 5.7] | 0.9 [-4.2, 5.0] |

the chain's masks, rung B, T0, population all: 46 items per sensor in 21 categories, 46 scenes (rows cut from `results/s3deasy/score/tables.csv`; the full table with every blend is in `results/s3deasy/score/report.md`). Rows: the baselines, the four S arms, the best blend of each S arm, the in-sample choices of the rule (guards on and off), the references S_raw and f, the oracles (they use the truth and select nothing).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 7.9 [3.5, 13.4] | 5.6 [3.3, 11.8] | 7.9 [3.8, 13.4] | -0.2 / 0.4 | 33.1 / 30.4 | 0.0 [0.0, 0.0] | -0.2 [-3.7, 2.5] |
| blend/w0.75 | baseline | 8.1 [5.2, 15.4] | 5.7 [4.9, 9.3] | 8.1 [5.4, 15.4] | 3.0 / 3.2 | 35.0 / 34.3 | 0.2 [-2.5, 3.7] | 0.0 [0.0, 0.0] |
| blend/w0.5 | baseline | 11.9 [5.9, 18.0] | 9.2 [6.6, 11.3] | 11.9 [7.6, 18.0] | 5.9 / 6.0 | 37.3 / 39.3 | 4.0 [-0.7, 7.4] | 3.8 [-0.2, 5.8] |
| blend/w0.25 | baseline | 14.7 [9.2, 20.8] | 12.4 [8.0, 14.6] | 14.7 [10.2, 20.8] | 10.2 / 7.6 | 40.9 / 43.7 | 6.8 [1.2, 12.0] | 6.6 [2.5, 11.7] |
| stock/stock | baseline | 18.2 [10.9, 23.9] | 13.6 [10.4, 18.8] | 18.2 [11.2, 23.9] | 12.5 / 10.4 | 44.2 / 48.1 | 10.3 [3.2, 14.3] | 10.1 [4.1, 12.8] |
| carve/stock | baseline | 18.6 [11.2, 25.9] | 15.4 [10.5, 19.1] | 18.6 [12.4, 25.9] | 13.6 / 10.5 | 44.2 / 48.1 | 10.7 [4.0, 15.8] | 10.5 [4.9, 14.1] |
| S_ext | candidate | 12.3 [6.5, 21.7] | 19.9 [11.4, 30.0] | 19.9 [11.9, 30.0] | -9.9 / -19.9 | 33.6 / 53.0 | 12.0 [2.1, 23.6] | 11.9 [2.5, 23.1] |
| S_fuse | candidate | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 10.1 [2.3, 21.1] | 9.9 [1.8, 20.5] |
| S_mid | candidate | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | 11.7 [9.5, 14.5] | 9.0 / 3.8 | 29.2 / 31.3 | 3.8 [-1.3, 7.3] | 3.7 [-3.0, 6.6] |
| S_hid | candidate | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | 8.7 [7.0, 12.6] | 1.3 / -5.2 | 27.0 / 32.0 | 0.8 [-4.4, 6.0] | 0.7 [-6.0, 5.5] |
| S_ext/w0.75 | candidate | 8.7 [7.1, 12.4] | 9.1 [4.9, 14.6] | 9.1 [7.2, 14.7] | -4.2 / -4.9 | 27.8 / 31.4 | 1.2 [-2.9, 6.5] | 1.0 [-4.8, 6.1] |
| S_fuse/w0.75 | candidate | 7.0 [5.1, 14.6] | 7.0 [4.3, 10.3] | 7.0 [5.3, 14.6] | -1.9 / -3.4 | 30.0 / 30.1 | -0.9 [-4.2, 4.7] | -1.0 [-5.5, 4.1] |
| S_mid/w0.75 | candidate | 7.6 [3.5, 11.8] | 5.8 [3.3, 10.2] | 7.6 [4.0, 11.8] | 0.9 / 0.1 | 30.7 / 25.9 | -0.3 [-3.1, 1.5] | -0.5 [-4.9, 1.3] |
| S_hid/w0.5 | candidate | 8.1 [4.3, 15.7] | 6.0 [4.4, 8.6] | 8.1 [5.0, 15.7] | 0.8 / -1.5 | 24.9 / 22.5 | 0.2 [-3.7, 3.9] | -0.0 [-4.8, 3.9] |
| S_raw | reference | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 15.2 [9.0, 31.2] | 8.1 / 8.1 | 58.7 / 58.7 | 7.3 [-1.6, 23.6] | 7.2 [-3.0, 23.3] |
| f | reference | 23.5 [16.4, 28.0] | 18.6 [15.1, 25.2] | 23.5 [16.9, 28.0] | 21.6 / 17.5 | 53.6 / 42.6 | 15.6 [7.3, 19.9] | 15.5 [8.2, 19.1] |
| O_ext | oracle | 13.7 [8.8, 16.6] | 20.4 [16.7, 31.3] | 20.4 [16.7, 31.3] | -13.7 / -20.4 | 32.3 / 50.0 | 12.5 [6.4, 23.3] | 12.3 [5.7, 23.3] |

the chain's masks, rung B, T0, population 20 mL and above: 37 items per sensor in 18 categories, 37 scenes (rows cut from `results/s3deasy/score/tables.csv`; the full table with every blend is in `results/s3deasy/score/report.md`). Rows: the baselines, the four S arms, the best blend of each S arm, the in-sample choices of the rule (guards on and off), the references S_raw and f, the oracles (they use the truth and select nothing).

| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | score minus plane/stock [95 %] | score minus blend/w0.75 [95 %] |
|---|---|---|---|---|---|---|---|---|
| plane/stock | baseline | 7.8 [3.4, 12.5] | 4.8 [2.8, 7.5] | 7.8 [3.5, 12.5] | -0.2 / 0.7 | 31.6 / 32.4 | 0.0 [0.0, 0.0] | 0.6 [-3.0, 2.8] |
| blend/w0.75 | baseline | 7.2 [4.3, 14.5] | 5.6 [3.2, 8.2] | 7.2 [4.9, 14.5] | 2.2 / 3.7 | 33.5 / 33.9 | -0.6 [-2.8, 3.0] | 0.0 [0.0, 0.0] |
| blend/w0.5 | baseline | 9.6 [5.3, 15.6] | 8.7 [3.9, 9.8] | 9.6 [6.2, 15.6] | 6.2 / 6.6 | 37.2 / 38.0 | 1.8 [-1.9, 6.0] | 2.4 [-0.9, 4.8] |
| blend/w0.25 | baseline | 11.3 [6.9, 19.6] | 11.0 [7.0, 13.5] | 11.3 [7.1, 19.6] | 10.3 / 8.2 | 40.5 / 42.2 | 3.5 [-0.6, 10.8] | 4.2 [0.8, 9.2] |
| stock/stock | baseline | 15.3 [10.6, 21.5] | 12.6 [8.5, 17.0] | 15.3 [10.6, 21.5] | 12.7 / 10.6 | 43.8 / 45.8 | 7.5 [2.1, 12.9] | 8.1 [3.1, 11.7] |
| carve/stock | baseline | 15.7 [10.6, 23.8] | 13.2 [9.3, 17.5] | 15.7 [10.6, 23.8] | 14.6 / 10.6 | 43.8 / 45.8 | 7.9 [2.6, 14.5] | 8.5 [3.8, 12.9] |
| S_ext | candidate | 8.2 [5.9, 14.8] | 18.1 [9.3, 23.2] | 18.1 [9.3, 23.2] | -6.8 / -18.1 | 31.3 / 41.1 | 10.3 [-0.4, 18.1] | 10.9 [0.5, 17.4] |
| S_fuse | candidate | 10.4 [6.6, 16.0] | 15.0 [10.7, 20.9] | 15.0 [10.7, 20.9] | -6.0 / -15.0 | 36.4 / 44.5 | 7.2 [2.1, 15.5] | 7.9 [2.5, 14.3] |
| S_mid | candidate | 11.0 [9.3, 12.9] | 7.5 [6.2, 12.6] | 11.0 [9.3, 13.4] | 9.4 / 4.7 | 26.1 / 23.6 | 3.2 [-1.1, 7.5] | 3.9 [-1.8, 6.5] |
| S_hid | candidate | 6.8 [4.6, 10.7] | 7.2 [6.2, 9.8] | 7.2 [6.5, 10.7] | 0.8 / -5.3 | 22.8 / 24.3 | -0.6 [-4.7, 5.7] | -0.0 [-5.5, 4.7] |
| S_ext/w0.75 | candidate | 8.5 [6.7, 11.1] | 8.3 [4.8, 12.2] | 8.5 [6.7, 12.5] | -3.2 / -3.7 | 22.1 / 23.9 | 0.7 [-2.7, 5.5] | 1.4 [-3.7, 4.6] |
| S_fuse/w0.75 | candidate | 6.4 [5.1, 10.9] | 5.2 [4.0, 9.4] | 6.4 [5.1, 11.1] | -1.6 / -2.7 | 22.2 / 18.7 | -1.4 [-4.0, 4.0] | -0.7 [-4.5, 3.9] |
| S_mid/w0.5 | candidate | 6.3 [4.2, 9.8] | 5.5 [3.6, 8.6] | 6.3 [4.8, 9.8] | 4.3 / 2.3 | 28.3 / 19.6 | -1.5 [-4.2, 2.7] | -0.9 [-4.2, 1.5] |
| S_hid/w0.5 | candidate | 6.5 [2.9, 9.3] | 6.3 [4.5, 8.6] | 6.5 [4.7, 9.3] | 0.3 / -1.9 | 20.5 / 19.7 | -1.2 [-4.8, 3.0] | -0.6 [-5.3, 2.1] |
| S_raw | reference | 13.8 [7.9, 26.7] | 13.8 [7.9, 26.7] | 13.8 [7.9, 26.7] | 6.3 / 6.3 | 50.3 / 50.3 | 6.0 [-2.1, 21.0] | 6.6 [-1.7, 20.2] |
| f | reference | 23.4 [16.4, 29.7] | 19.3 [15.9, 25.2] | 23.4 [16.5, 29.7] | 21.4 / 17.9 | 53.1 / 41.6 | 15.6 [8.1, 21.6] | 16.3 [9.6, 20.3] |
| O_ext | oracle | 13.7 [8.2, 16.2] | 19.5 [15.3, 24.6] | 19.5 [15.3, 24.6] | -13.7 / -19.5 | 25.5 / 39.4 | 11.7 [5.9, 18.0] | 12.4 [6.2, 17.9] |

Reading (all from `results/s3deasy/score/tables.csv`, GT masks, rung B, T0, 46 items per sensor in 21 categories):

* Plane closing scores 7.7 [4.1, 12.1] (signed 0.7 / -0.1), the owner's blend BL|w0.75 7.0 [4.9, 14.8], the shipped gate 16.1 [10.9, 22.7]. The S arms alone: S_ext 20.4 [10.0, 32.0], S_fuse 22.0 [11.3, 32.6], S_mid 10.4 [8.6, 14.3], S_hid 7.2 [5.9, 11.4]. S_ext and S_fuse are worse than plane closing with intervals above 0 (differences 12.7 [2.0, 25.0] and 14.4 [3.2, 26.7]) and under-estimate (signed -9.7 / -20.4 and -10.9 / -21.8); S_mid is higher by 2.8 [-1.0, 7.5] (includes 0); S_hid is at the level of plane closing, difference -0.5 [-4.4, 4.5] (includes 0), with signed 0.7 / -4.3.
* Blended with plane closing, the lowest score of the 16 configurations is S_mid|w0.75 at 5.8 [3.9, 11.1] (signed 1.2 / 0.1), difference to plane closing -1.8 [-3.2, 1.0], to the owner's blend -1.1 [-4.8, 0.6]; both intervals include 0. The next best are S_hid|w0.25 6.7 [5.7, 11.5], S_hid|w0.5 6.8 [4.6, 14.2], S_mid|w0.5 7.0 [5.7, 9.8]. This is an in-sample minimum over 16 configurations on the same 46 items, so it is optimistic.
* The oracle O_ext (the true mesh through the extent step of S_ext, amendment A2) scores 19.8 [17.1, 31.2] with signed -12.8 / -19.8, S_ext 20.4 [10.0, 32.0]: the extent step alone with an exactly right shape under-estimates by about the same amount, so the error of S_ext and S_fuse is the scale step, not the shape. O_hid1 (the carve with the unseen volume replaced by the true one) scores 6.0 [4.8, 11.5], difference to plane closing -1.6 [-5.5, 3.1] (includes 0); O_hid2 (the shell term also replaced) 2.5 [1.3, 3.8], difference -5.2 [-9.8, -1.4]; O_plane 9.2 [6.1, 15.4].

### 3.4 Read-outs: rungs P and NP, the six flagged scenes, convex and concave items, categories

* Rung NP (ground-truth poses, clean depth; GT masks, T0, 46 items per sensor in 21 categories; `results/s3deasy/score/tables.csv`): plane closing 5.7 [3.3, 8.8]; S_mid|w0.75 4.7 [3.1, 8.5], difference -0.9 [-2.5, 1.1]; S_hid 6.3 [4.5, 8.8], difference 0.6 [-2.6, 4.6]; S_fuse|w0.75 4.4 [2.1, 9.6], difference -1.2 [-3.4, 2.5]. At rung NP three candidates pass the guards on all rows and the rule's in-sample choice is `S_fuse|w0.75` (`results/s3deasy/score/summary.json`).
* Rung P (ground-truth poses, stock depth; GT masks, T0, 46 items per sensor in 21 categories; `results/s3deasy/score/tables.csv`): plane closing 7.5 [4.5, 12.0]; S_mid|w0.75 5.7 [4.0, 10.0], difference -1.8 [-3.8, 1.1]; S_hid 11.2 [9.2, 15.5], difference 3.7 [-0.4, 8.9].
* Without the six flagged scenes (GT masks, rung B, T0, 40 items per sensor in 20 categories; `results/s3deasy/score/tables.csv`): plane closing 8.1 [4.1, 13.7]; S_mid|w0.75 5.9 [3.9, 11.9], difference -2.2 [-3.3, 1.1]; S_hid 7.6 [5.4, 11.3], difference -0.6 [-5.1, 4.4]. The rule as committed applies the shipped gate in 18 of 20 folds and scores 16.1 [10.5, 23.5], difference 8.0 [2.1, 11.9] (`results/s3deasy/score/summary.json`).
* Both sensors: every table above lists the median of each sensor; S_hid is at 0.7 % (ip) and -4.3 % (v3b) signed, S_mid|w0.75 at 1.2 / 0.1; S_ext, S_fuse and O_ext are negative at both sensors, v3b more than ip (`results/s3deasy/score/tables.csv`, GT masks, rung B, T0).

convex items (gt_convexity >= 0.8411), GT masks, rung B, all46, population all: 19 items in 12 categories (copied from `results/s3deasy/score/report.md`; the fixed configurations and the all-items rule procedure, paired with plane|stock):

| config | score [95 %] | signed ip / v3b | score minus plane/stock [95 %] |
|---|---|---|---|
| plane/stock | 4.9 [2.5, 7.4] | -3.0 / -1.9 | 0.0 [0.0, 0.0] |
| blend/w0.75 | 4.4 [2.5, 6.5] | -0.1 / 1.4 | -0.5 [-2.7, 2.8] |
| blend/w0.5 | 5.1 [3.2, 8.8] | 2.5 / 4.7 | 0.1 [-3.4, 5.7] |
| blend/w0.25 | 8.2 [5.6, 11.8] | 6.6 / 8.2 | 3.3 [-1.4, 8.8] |
| stock/stock | 10.9 [7.3, 14.8] | 10.9 / 10.4 | 6.0 [1.7, 11.9] |
| carve/stock | 11.8 [8.2, 15.9] | 10.9 / 11.8 | 6.8 [2.1, 13.2] |
| S_ext | 10.1 [8.2, 27.7] | -9.4 / -10.0 | 5.2 [2.6, 24.7] |
| S_fuse | 10.3 [4.4, 31.8] | 1.9 / -6.2 | 5.4 [-0.9, 27.3] |
| S_mid | 9.3 [5.7, 14.0] | 8.6 / 5.6 | 4.4 [-0.7, 10.8] |
| S_hid | 5.0 [3.5, 9.1] | -1.3 / -3.8 | 0.0 [-2.2, 5.4] |
| S_raw | 12.2 [3.5, 28.2] | 9.2 / 9.2 | 7.3 [-1.8, 25.2] |
| f | 16.9 [14.7, 19.9] | 16.9 / 16.8 | 12.0 [7.5, 17.2] |
| O_ext | 15.4 [11.1, 19.7] | -5.6 / -15.4 | 10.5 [5.0, 16.6] |
| O_hid1 | 4.5 [2.8, 10.0] | -1.0 / -0.2 | -0.5 [-2.5, 5.7] |
| O_hid2 | 1.7 [1.0, 3.6] | 0.0 / 0.0 | -3.2 [-5.9, 0.6] |
| O_plane | 7.3 [4.7, 12.3] | -6.1 / -3.6 | 2.4 [-0.0, 6.5] |
| O_hid1c | 4.5 [2.8, 10.0] | -1.0 / -0.2 | -0.5 [-2.5, 5.7] |
| O_hid2c | 1.7 [1.0, 3.6] | 0.0 / 0.0 | -3.2 [-5.9, 0.6] |
| rule procedure (LOCO, all items) | 8.2 [5.9, 14.8] | 1.9 / -1.9 | 3.3 [-0.2, 11.7] |

concave items (gt_convexity < 0.8411), GT masks, rung B, all46, population all: 27 items in 13 categories (copied from `results/s3deasy/score/report.md`; the fixed configurations and the all-items rule procedure, paired with plane|stock):

| config | score [95 %] | signed ip / v3b | score minus plane/stock [95 %] |
|---|---|---|---|
| plane/stock | 12.7 [6.0, 25.2] | 8.3 / 5.3 | 0.0 [0.0, 0.0] |
| blend/w0.75 | 16.1 [6.4, 28.4] | 10.6 / 6.2 | 3.4 [-0.5, 4.3] |
| blend/w0.5 | 18.2 [9.2, 31.6] | 13.3 / 6.7 | 5.4 [0.1, 9.5] |
| blend/w0.25 | 21.7 [11.3, 32.4] | 16.1 / 8.0 | 8.9 [0.6, 15.5] |
| stock/stock | 23.5 [12.9, 36.9] | 19.1 / 10.5 | 10.7 [2.9, 19.1] |
| carve/stock | 23.5 [12.9, 36.9] | 19.1 / 10.5 | 10.7 [2.9, 19.1] |
| S_ext | 29.6 [16.8, 45.7] | -14.9 / -29.6 | 16.9 [-2.8, 36.7] |
| S_fuse | 28.9 [20.8, 43.5] | -22.2 / -28.9 | 16.2 [-1.0, 31.2] |
| S_mid | 12.5 [9.8, 22.4] | 3.6 / -2.7 | -0.2 [-7.9, 8.4] |
| S_hid | 11.3 [6.3, 20.2] | 3.4 / -4.4 | -1.4 [-10.7, 9.7] |
| S_raw | 20.9 [10.8, 36.9] | 7.5 / 7.5 | 8.2 [-7.2, 28.7] |
| f | 30.1 [24.0, 42.5] | 30.1 / 24.1 | 17.4 [7.2, 23.2] |
| O_ext | 34.7 [22.3, 40.2] | -16.9 / -34.7 | 22.0 [7.1, 31.6] |
| O_hid1 | 7.1 [6.0, 24.8] | 3.5 / -2.9 | -5.6 [-17.2, 13.9] |
| O_hid2 | 2.8 [1.1, 6.2] | 0.1 / -1.1 | -10.0 [-22.4, -2.2] |
| O_plane | 12.0 [10.1, 26.4] | -5.1 / -10.7 | -0.7 [-12.0, 17.8] |
| O_hid1c | 7.1 [6.0, 24.8] | 3.5 / -2.9 | -5.6 [-17.2, 13.9] |
| O_hid2c | 2.8 [1.1, 6.2] | 0.1 / -1.1 | -10.0 [-22.4, -2.2] |
| rule procedure (LOCO, all items) | 22.5 [7.1, 33.5] | 19.0 / -2.0 | 9.8 [-0.8, 14.8] |

Per category (GT masks, rung B, T0, all46): worse sensor's median APE in %, items per category in the second column (copied from `results/s3deasy/score/report.md`; one to three items per category, no interval):

| category | items | plane|stock | blend|w0.75 | stock|stock | carve|stock | S_ext | S_fuse | S_mid | S_hid | S_raw | f | O_ext |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| apple | 3 | 7.4 | 5.7 | 8.2 | 8.2 | 7.4 | 4.4 | 8.6 | 5.9 | 2.8 | 13.2 | 6.9 |
| asparagus | 2 | 10.5 | 13.8 | 43.8 | 43.8 | 65.2 | 68.4 | 33.3 | 27.3 | 39.1 | 18.3 | 57.6 |
| broccoli | 3 | 30.9 | 35.3 | 48.4 | 48.4 | 27.2 | 16.0 | 30.8 | 15.1 | 37.7 | 59.4 | 35.7 |
| carrot | 1 | 15.2 | 12.1 | 11.3 | 11.3 | 37.2 | 40.3 | 17.1 | 15.9 | 34.0 | 16.5 | 29.5 |
| chicken breast | 3 | 15.2 | 19.5 | 33.5 | 33.5 | 18.1 | 36.4 | 10.7 | 6.3 | 3.0 | 35.7 | 34.7 |
| chicken thighs | 3 | 13.7 | 17.0 | 27.6 | 27.6 | 5.1 | 22.2 | 13.2 | 4.3 | 21.0 | 36.3 | 18.7 |
| cucumber | 2 | 4.5 | 4.0 | 6.6 | 6.6 | 27.6 | 30.3 | 16.0 | 15.0 | 36.9 | 18.0 | 24.8 |
| edamame | 1 | 27.0 | 38.0 | 61.8 | 61.8 | 60.5 | 41.5 | 28.0 | 50.9 | 36.2 | 26.2 | 55.8 |
| green bean | 3 | 23.3 | 23.4 | 25.2 | 25.2 | 66.4 | 61.2 | 21.2 | 27.4 | 7.4 | 11.0 | 35.7 |
| kiwi | 2 | 2.8 | 2.9 | 14.1 | 14.1 | 14.0 | 21.0 | 11.7 | 2.6 | 13.5 | 19.3 | 11.9 |
| lemon | 1 | 2.9 | 8.2 | 2.9 | 25.7 | 8.2 | 4.4 | 20.1 | 7.7 | 10.9 | 36.8 | 14.3 |
| lime | 1 | 5.7 | 4.9 | 19.8 | 19.8 | 20.7 | 11.9 | 15.7 | 6.9 | 0.8 | 28.3 | 19.0 |
| lobster | 1 | 39.3 | 42.1 | 50.8 | 50.8 | 4.7 | 76.7 | 10.4 | 20.2 | 6.0 | 57.0 | 10.6 |
| melons | 2 | 14.8 | 11.0 | 10.9 | 10.9 | 17.3 | 14.8 | 4.5 | 11.8 | 15.5 | 12.9 | 18.0 |
| onion | 2 | 23.5 | 24.3 | 31.1 | 31.1 | 30.2 | 34.1 | 31.3 | 20.8 | 15.0 | 41.9 | 35.2 |
| peach | 2 | 6.9 | 7.6 | 18.3 | 18.3 | 10.2 | 11.2 | 14.0 | 6.1 | 24.7 | 24.3 | 9.4 |
| pork chop | 3 | 4.4 | 5.5 | 12.9 | 12.9 | 30.3 | 32.4 | 9.8 | 7.8 | 10.8 | 23.4 | 18.6 |
| strawberry | 2 | 7.5 | 5.5 | 9.4 | 9.4 | 49.2 | 35.1 | 12.4 | 10.1 | 56.4 | 22.7 | 49.7 |
| sweet potato | 3 | 3.0 | 4.2 | 15.7 | 15.7 | 12.4 | 9.7 | 13.3 | 9.1 | 9.2 | 16.8 | 17.1 |
| tomato slice | 3 | 6.6 | 6.2 | 17.8 | 17.8 | 33.1 | 9.9 | 12.5 | 10.5 | 28.2 | 26.4 | 24.9 |
| yeast bread | 3 | 3.0 | 2.4 | 7.3 | 7.3 | 32.0 | 33.3 | 3.3 | 6.8 | 108.8 | 24.4 | 19.9 |

### 3.5 The answers, in plain words

* **Q1: does a SAM 3D arm, alone or blended with plane closing, give a lower volume error than plane closing on the EASY-single DEV objects at the standard capture? No gain was found.** Alone, none is better: S_ext and S_fuse are worse by 12.7 [2.0, 25.0] and 14.4 [3.2, 26.7], S_mid is higher but not distinguishable (2.8 [-1.0, 7.5]), S_hid is level (-0.5 [-4.4, 4.5]). Blended, the best in-sample configuration (S_mid|w0.75, 5.8 [3.9, 11.1] against 7.7 [4.1, 12.1]) has the paired difference -1.8 [-3.2, 1.0], whose interval includes 0, also under leave-one-category-out (guards off: -1.8 [-3.2, 1.0]). The verdict of section 0.6 for the rule as committed is WORSE (3.8 [0.0, 10.9]), which is mostly the guards sending 10 of 21 folds to the shipped gate; with the chain's masks nothing is better either. The planner's expectation of section 0.2 (no gain over plane closing) stands on DEV: nothing here is a CANDIDATE. (`results/s3deasy/score/tables.csv`, `results/s3deasy/score/summary.json`.)
* **Q2: how much could any completion prior gain? At most what O_hid1 shows, an amount inside the noise, and the S arms do not get there.** The oracle with the true unseen volume (O_hid1) reaches 6.0 [4.8, 11.5], difference to plane closing -1.6 [-5.5, 3.1] (includes 0); most of the gap to O_hid2 (2.5 [1.3, 3.8]) is the seen-surface offset, which no completion prior touches. SAM 3D's shape is not what limits the arms that use its extent: O_ext, the true mesh through the same scale step, scores 19.8 [17.1, 31.2], S_ext 20.4 [10.0, 32.0]. (`results/s3deasy/score/tables.csv`, GT masks, rung B, T0, 46 items per sensor in 21 categories; the ceilings of section 1 agree.)

### 3.6 The real cells

Sources: `results/s3deasy/real/real_cells_all_arms.csv`

The four item-scans of the midterm study (kiwi and sweet potato in two weighed scans) under the geometric arms of the volume-dial track (`results/voldial/test/real_cells_arms.json`: the shipped gate R0, plane closing C2, BL|w0.75 C1) and the S arms (`results/s3deasy/real/real_cells.json`, the midterm's 12-frame SAM 3D outputs through the ported code, identity with the midterm's own rows in `results/s3deasy/real/real_cells.md`; S_hid needs a carve capture of the pipeline on the real scans and is not available). The table is built by `tools.s3deasy_real_table`.

Signed error in % of the truth, (V - V_truth) / V_truth. **Caption: scan A is the plate scan (20261017_212836) and scan B the paper-towel scan (20261017_213105) (`docs/REAL_CHECK.md`); the truth is the weighed mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); four item-scans of two foods; development data, nothing is selected from it. The S arms are the midterm's 12-frame SAM 3D outputs through the ported code (S_hid is not available on the real cells); the geometric arms are those of the volume-dial track.**

Rows of the table (cut from `results/s3deasy/real/real_cells_all_arms.csv`, signed errors in %):

| arm | what it is | A kiwi | A sweet potato | B sweet potato | B kiwi | mean abs error | worst abs error |
|---|---|---|---|---|---|---|---|
| R0 | shipped gate (stock/stock) | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 |
| C2 | plane closing | +5.3 | -1.7 | -12.2 | -11.3 | 7.6 | 12.2 |
| C1 | BL/w0.75 (the owner's blend) | +6.3 | -0.7 | -9.6 | -8.7 | 6.3 | 9.6 |
| S_raw | SAM 3D at its own scale, median over the frames | +47.3 | +17.6 | -11.4 | +55.1 | 32.8 | 55.1 |
| S_ext | extent-matched, median | +5.5 | -6.3 | -2.7 | -13.7 | 7.0 | 13.7 |
| S_fuse | SDF fusion of the extent-matched meshes | +13.5 | +0.1 | +0.1 | -2.6 | 4.1 | 13.5 |
| f | hull x height map (no SAM 3D) | +4.8 | +1.6 | +6.0 | +7.9 | 5.1 | 7.9 |
| S_mid | (S_fuse + f) / 2 | +9.2 | +0.8 | +3.0 | +2.7 | 3.9 | 9.2 |
| S_hid | the completion arm | not available | not available | not available | not available | not available | not available |

Reading (`results/s3deasy/real/real_cells_all_arms.csv`; four item-scans, development data, nothing is selected from it): in order of the mean absolute error over the four item-scans, R0 3.3 %, S_mid 3.9 %, S_fuse 4.1 %, f 5.1 %, C1 6.3 %, S_ext 7.0 %, C2 7.6 %, S_raw 32.8 %. S_mid's 3.9 % is the midterm's reported figure (the port reproduces the midterm's own rows, `results/s3deasy/real/real_cells.md`), which is the purpose of this check; the shipped gate is lower still on these scans; four item-scans of two foods say nothing about the simulated set.

### 3.7 Limits

* The SAM 3D pointmap uses the iphone_v2 depth of the frame for both sensors (section 0.9.1): the meshes of the lidar_v3b arms came from an iphone_v2 pointmap; only the scale, the points, the plane, the poses and the carve capture are per sensor.
* The standard capture does not circle most items: the largest azimuth gap of the candidate frames is a median 82.0 degrees on the 97 items of the stage-1 view sets (`results/s3deasy/views/picks_summary.json`), so the hull (f) and the fusion (S_fuse) see one side; f and S_fuse also carry the midterm method's own dilation bias at small item size (a unit test of section 0.10.2: +0 to +16 % on a 4 cm cylinder seen from a full ring, more from an arc), and S_ext / S_fuse the extent step's under-estimate shown by O_ext.
* Rendered images are not photographs: SAM 3D sees simulator renders here, the midterm's figures were real scans (section 3.6), and the earlier held-out studies (`results/sam3d_plated/RESULTS.md`) used renders too.
* Small n: 46 items in 21 categories, one to three items per category; the intervals are wide and category-clustered; the arm choices are in-sample or leave-one-category-out on the same items; the thin-item S_hid errors of section 3.1 touch 3 items.
* The registered verdict is dominated by the guard rule (section 3.2); the read-outs with the guards off are labelled and decide nothing.

### 3.8 Independent re-derivation of the DEV scoring

Note of 2026-12-06 17:18 CST, written by a documentation worker from the independent report, with the planner's reading. Nothing above this note is changed; the registered verdict stays as registered. Sources: `results/s3deasy/indep_dev/indep_report.md`, `verdict.json`, `freeze_check.json`, `mutation_check.json`, `label_stability.csv` and `readings_sensitivity.csv` (all under `results/s3deasy/indep_dev/`).

* **What was compared.** A second implementation (`pipeline/tools/s3deasy_dev_indep.py`), written from the registered text of this document and of `docs/VOL_DIAL.md` without opening the scorer or the freeze code, re-derived the DEV scoring from `results/s3deasy/item_rows.csv`. It compared 20223 numbers and checks: the point statistics of every configuration in every context (12186), the freeze (53), the verdict, the guards and the folds (1383), every interval end at the registered seed (5208), the numbers of 3.2 to 3.6 and 4 of this document (1373) and the order of events (20). It found 0 disagreements. Its 26 tests pass and 54 of 54 deliberate defects are caught (42 in copies of the tool, 12 in copies of the data).
* **The in-sample scores and the freeze are reproduced.** The 16 in-sample scores agree. T1 = S_mid|w0.75 is the unique lowest (5.83; the runner-up is 0.85 points higher), T2 = S_hid and T3 = S_mid, as section 4 states.
* **The registered label is reproduced, and it is fragile.** WORSE rests on a lower interval end of +0.0125 at the registered seed. Over 100 other seeds (B = 10 000) the lower end has mean -0.0084 and sd 0.0258, and the interval includes 0 at 77 of the 100 seeds (NULL). Of 1 000 000 pooled replicates of the paired difference 2.62 % are below 0, more than the 2.5 % that would put the exact lower end above 0: the exact interval is about [-0.008, 10.92]. What does not depend on it: the score 11.5 against 7.7, the 10 of 21 folds that fall back to the shipped gate, 0 of 16 admissible candidates on the 46 GT rows, and a signed median of +5.3 at ip (condition 2 fails whatever the interval).
* **One reading of the registered text decides the label.** Guard G2 says that no category whose median error was below 10 % at stock "(same capture and sensor)" may end above 15 %. Read per sensor, as the parenthesis says, it reproduces every committed pick and the label WORSE. Read as the worse sensor's median it changes 121 of 608 fold choices and 8 of the pooled scores, and the lower end of the paired interval becomes -3.20 (NULL). Reading any other boundary as inclusive or strict (0.3 points, +-2 %, 10 %, 15 %) changes no fold choice.
* **The planner's reading.** The label WORSE on DEV stays as registered. It is fragile: the lower end is 0.0125 points above 0 at the registered seed, the interval includes 0 at 77 of 100 other seeds, and one reading of G2 turns it into NULL. The careful reading of the DEV result is "no gain was found by the registered rule", not "worse"; this is also what 3.5 (Q1) says in words. (The two labelled read-outs without the six flagged scenes print WORSE at all 100 seeds; they decide nothing.)
* **Not covered.** The check starts from the committed item rows; the geometry behind the rows (fits, alignments, voxel volumes) was not re-run, and the sentences that interpret numbers are not checked, only their numbers. This note is outside the number check of section 6, which names the scorer's files; its own numbers are checked by `pipeline/tools/doc_notes_indep_check.py` (output in `results/s3deasy/indep_notes_check/`).

## 4. The frozen arms of the second TEST event (amendment A3)

Sources: `results/s3deasy/score/tables.csv`, `results/s3deasy/frozen_s3d.json`

Made from the DEV scoring above by the rule of A3 item 2 (`eval.s3deasy_freeze`, A3.w), committed in 1ec66a28 (10:44:07 CST) before any S-arm volume of a TEST item exists; the file's sha256 is a24b48726d446bf9193dbc93c6e58da51b92395ce02d86728f1d4fbda267ed9d. Basis: the 16 configurations' in-sample scores at GT masks, rung B, T0, 46 items per sensor in 21 categories, guards off; the lowest is S_mid|w0.75 at 5.8 [3.9, 11.1], no configuration lies within 0.3 points of it, and the scorer's own in-sample guards-off pick is the same.

| arm | scorer name | definition | in-sample DEV score [95 %] | signed ip / v3b | fit outputs needed |
|---|---|---|---|---|---|
| T1 | S_mid|w0.75 | log-blend of S_mid with plane closing, weight 0.75 on plane closing | 5.8 [3.9, 11.1] | 1.2 / 0.1 | S_fuse, f |
| T2 | S_hid | the completion arm alone | 7.2 [5.9, 11.4] | 0.7 / -4.3 | S_hid |
| T3 | S_mid | (S_fuse + f) / 2 alone, the midterm's reported best method | 10.4 [8.6, 14.3] | 6.3 / 2.7 | S_fuse, f |

Three distinct S arms (T1 differs from T2 and T3). The comparisons, the statement of A3 item 3, the two category groups, the frame rule, the mask sources and the code entry points are in the file; the planner's expectation of A3 item 4 stands as written. The DEV in-sample score of T1 is not evidence for the TEST event: it is the minimum over 16 configurations on the same items (section 3.3).

## 5. The TEST batch of stage 2b (inputs, views, stock cells, the SAM 3D job)

Sources: `results/s3deasy/test_inputs/inputs_check.json`, `results/s3deasy/test_inputs/sam_items_check.json`, `results/s3deasy/test_inputs/views/picks_summary.json`

* Inputs (A3.w 3 and 4; code commit 7f76d854; `results/s3deasy/test_inputs/`): the 28 TEST scenes of the split file in 11 categories, none a DEV scene, none in s996000-s997999, the categories exactly those of the two groups of A3 item 3; 112 stock cells (EASY_T0_{ip,v3b}_B_{gt,sam}_stock).
* Stock cells (CPU, harness unchanged, `eval.s3deasy_stock --split TEST --allow-test results/voldial/frozen.json`; arrays 35831366 and 35831367, outputs `$S/s3deasy/test/stock`): 112 of 112 captures done and 0 error files at the check of 2026-12-05 10:48 CST (`results/s3deasy/test_inputs/stock_status.json`; the cell files of these runs hold the first event's truth columns and were not fetched).
* Chain's masks: the replay of the TEST SAM dump (`$S/voldial/sam_dump_tst/T0`) gave exactly one scored instance in each of 28 of 28 scenes (`results/s3deasy/test_inputs/sam_items_check.json`; ids and counts only, no truth).
* Views (arrays 35831365 and 35831368; K = 12, the DEV frame rule): 666 views of 56 items (333 GT-mask and 333 chain-mask); 2 items have fewer than 12 (area tiers used: 8000 px: 54, 100 px: 2); the largest azimuth gap among the candidate frames is a median 92.3 degrees (`results/s3deasy/test_inputs/views/picks_summary.json`).
* The SAM 3D job `s3e_trun` (35831426; the unmodified runner, meshes only, `scripts/bouchet/s3e_gpu_test.sbatch`; one GPU job; --nice=500; partitions gpu_h100,gpu_h200) was submitted at 10:26 CST and started at 10:31 CST on an H200 node (the DEV job ran on an H100; both Hopper); its state is in the hand-off.

## 6. Number check

`tools.s3deasy_numcheck` (the model tool `tools.voldial_r2a_numcheck` reused unchanged) checks sections 3 to 5 of this document against the committed files they name: every decimal of a paragraph, list item or table row must be a cell of a named file within rounding, every `x [lo, hi]` the point and the two ends of one row, every table row one row of a named file, and the integer claims of `results/s3deasy/numcheck_claims.json` must be computed from the files. Its output is `results/s3deasy/numcheck_stage2b.json` (committed with this section).

## 7. The second TEST event (SAM 3D arms): the one scoring

Sources: `results/s3deasy/test_score/tables.csv`, `results/s3deasy/test_score/comparisons.csv`, `results/s3deasy/test_score/summary.json`, `results/s3deasy/checks/dev_tables.csv`, `results/s3deasy/checks/test_fit_summary.json`, `results/s3deasy/checks/test_rows_checks.json`, `results/s3deasy/checks/test_replay_identity.json`, `results/s3deasy/checks/test_replay_identity_stage3a.json`, `results/s3deasy/test_inputs/stock_status_v3b_rerun.json`, `results/s3deasy/test_inputs/inputs_check.json`, `results/s3deasy/frozen_s3d.json`

This section is the result of the second TEST event (SAM 3D arms), separate from the registered result of `docs/VOL_DIAL.md` A7 (the geometric arms on the same 28 TEST objects). It was written by the stage-3b worker after the scorer's output was committed (7a272d29, 13:10:39 CST); the TEST rows were committed before the scorer ran (549b6867, 13:10:02 CST), the identity check before the fits (05eb8e2c, 13:03:10 CST), the repair before the re-run (a727c294, 12:44:49 CST), and the planner's three notes of 2026-12-06 (section A) before the repair (7b2a49b7, 12:42:23 CST); amendment A4 (3643d0f5, 11:56:02 CST) and the freeze (1ec66a28, 10:44:07 CST) are older. The arms (T1, T2, T3 of section 4), the comparisons, the groups and the statement were fixed in A3 and A4 before any S-arm volume of a TEST item existed, and nothing was changed after the scorer had printed a statistic. The scorer ran once (`python -m eval.s3deasy_test_score event --rows results/s3deasy/test_rows.csv --out results/s3deasy/test_score`, B = 10 000, seed 20261206); every table below is cut out of its output by `tools.s3e_test_doc_tables` (the scorer's own row format; the DEV rows from `results/s3deasy/checks/dev_tables.csv`, the gate-G-dev run of the same code), and section 7.9 checks every number against the files named. Metrics as in section 3: medians are median absolute percentage errors in %, `[a, b]` is the 95 % category-clustered percentile interval (the categories of the context are the clusters, the same draws for every arm of a context), the score is the larger of the two sensors' medians, `minus X` is the paired difference of the scores (a negative difference means a lower error than X). C1 (the owner's blend), C2 (plane closing) and R0 (the shipped gate) are the columns of the first event's per-item file; T1 = S_mid blended with plane closing at weight 0.75, T2 = S_hid, T3 = S_mid.

### 7.1 What ran, and the gates

* **The defect, found by the gate and repaired in the open** (the planner's note of 2026-12-06 in section A, committed first, 7b2a49b7, 12:42:23 CST). The identity check that A3.w asks for failed in stage 3 for all 56 lidar_v3b stock cells: `tools.s3deasy_test_inputs.scan_dir()` (7f76d854) had written the iphone_v2 scan folder into their cell lines, so those cells had run on the iphone_v2 scans (largest volume difference to the first event's lidar_v3b rows 56.7 mL; `results/s3deasy/checks/test_replay_identity_stage3a.json`, kept unchanged as the record of the first failure, 36c6cdb0, 12:37:56 CST). No fit, row or score of a TEST item existed. The repair (a727c294, 12:44:49 CST): `scan_dir(scene, sensor)` without a default sensor, exactly the 56 lidar_v3b lines of `results/s3deasy/test_inputs/cells_stock_T0_test.tsv` now point at `mf3d/var/v3b_nom/stock/<scene>` (the folders of the first event's and the DEV cells), four new test cases (v3b parent equals the DEV line's parent; every one of the 112 lines, built and committed, equals the first event's line of the same cell and scene in every field but the budget flag; the committed lists equal the tool's output; the views stay on the iphone_v2 scans), of which three fail when the old behaviour is put back (a throwaway probe, not committed; the fourth reads the committed file only).
* **The re-run** (`scripts/bouchet/s3e_test_rerun_v3b.sh`, 5c7d6812, 12:48:27 CST: the harness command of `s3e_test_submit.sh` unchanged, restricted to the two lidar_v3b tags): the wrong captures and cells were renamed to `$S/s3deasy/test/stock_wrong_v3b_iphone_stage2b` first (nothing deleted), job 35950576 (array 0-27, 28 of 28 tasks completed), 112 of 112 captures DONE and 0 error files in all four cell tags, the 56 DONE markers of the re-run carry the repair's commit and the 56 iphone ones do not (`results/s3deasy/test_inputs/stock_status_v3b_rerun.json`, 5a9b850e, 13:01:33 CST).
* **The identity check on all 112 cells passed** (`results/s3deasy/checks/test_replay_identity.json`, 05eb8e2c, 13:03:10 CST; the fits started only after it): 112 of 112 cells, 0 item-id mismatches, 0 volume mismatches of v_stock, v_plane, v_carve against the first event's rows at the tolerance of 1e-6 mL, 0 cells missing, 0 not done, `ok` true.
* **The TEST fits** (job 35951417, array 0-55, 56 of 56 tasks completed, minimal tree `fit_5c7d6812`, freeze sha256 `a24b48726d446bf9`; the job log prints no volume; `results/s3deasy/checks/test_fit_summary.json`): 112 cells, 1332 views, 0 error files, 0 views without a mesh, 12 usable meshes in 108 cells and 9 in 4 cells (no cell below 3), 0 `hid_error` entries (so none by scene: the DEV thin-item error did not occur on TEST), 0 fuse errors, no arm without a volume, no S_hid fallback to the carve volume, no forbidden output (S_raw, S_ext, per-view raw volumes), every cell a TEST cell of this freeze; mean 116.0 s and at most 208.4 s per cell. Fits, gate files and rows were committed together before the scorer ran (549b6867, 13:10:02 CST).
* **The TEST rows** (`results/s3deasy/test_rows.csv`, sha256 `b6c04f85adb89a0f`; `results/s3deasy/checks/test_rows_checks.json`): 112 rows = 28 items x 2 sensors x 2 mask sources, every item has every S value (112 of 112 rows, 0 items without an S value), 112 of 112 leak receipts clean, the category of every row is its scene's (0 mismatches), the fits' forced-carve volume equals the first event's in all 112 cells at 1e-6 mL, S_mid equals (S_fuse + f) / 2 in every row, no true volume and no error in the file. Items lost to the loss rule of A4.w 1 / A4.w-c: 0 in each of the 16 contexts (`n_items_dropped`, `results/s3deasy/test_score/summary.json`), so every context is the first event's and C1, C2, R0 are scored on all 28 items (24 items at 20 mL and above).
* **The scoring** (7a272d29, 13:10:39 CST): once, at 13:10:14 CST, exit code 0, no crash and nothing re-run, with the independent DEV check in place (`results/s3deasy/indep_dev/freeze_check.json`, 37c76678, 11:58:42 CST, `t1_choice_reproduced` and `frozen_arm_point_scores_reproduced` both true). The rows and the first event's per-item file are the only inputs; the truth column `true_vol_ml` is joined inside the scorer.

### 7.2 The statement of A3 item 3, per T arm, as the scorer prints it

The statement is "T_k is better than the owner's blend on held-out foods": it holds iff the interval of T_k - C1 excludes 0 on the improving side with GT masks over all items (the deciding context: GT masks, population all, 28 items per sensor in 11 categories); it is printed for the chain's masks as a read-out that does not decide it (`results/s3deasy/test_score/summary.json`, `results/s3deasy/test_score/comparisons.csv`). The six lines the scorer printed:

```
T1 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = -1.5 [-6.8, +2.2])
T2 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +1.4 [-4.6, +5.4])
T3 gt/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +5.4 [-5.1, +10.0])
T1 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +0.2 [-6.5, +2.1])
T2 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +2.3 [-5.5, +6.8])
T3 sam/all: does not hold: the interval of T_k - C1 includes 0 (T_k - C1 = +3.1 [-7.5, +8.0])
```

* **T1** (T1 = S_mid|w0.75): the statement does not hold. T_k - C1 in GT masks, population all: -1.5 [-6.8, 2.2] (includes 0); GT masks, population 20 mL and above: -0.2 [-5.7, 1.8] (includes 0); the chain's masks, population all: 0.2 [-6.5, 2.1] (includes 0); the chain's masks, population 20 mL and above: 1.2 [-6.1, 2.1] (includes 0).
* **T2** (T2 = S_hid): the statement does not hold. T_k - C1 in GT masks, population all: 1.4 [-4.6, 5.4] (includes 0); GT masks, population 20 mL and above: 3.7 [-4.0, 5.8] (includes 0); the chain's masks, population all: 2.3 [-5.5, 6.8] (includes 0); the chain's masks, population 20 mL and above: 3.0 [-4.1, 9.7] (includes 0).
* **T3** (T3 = S_mid): the statement does not hold. T_k - C1 in GT masks, population all: 5.4 [-5.1, 10.0] (includes 0); GT masks, population 20 mL and above: 4.3 [-6.1, 9.8] (includes 0); the chain's masks, population all: 3.1 [-7.5, 8.0] (includes 0); the chain's masks, population 20 mL and above: 2.1 [-7.9, 8.0] (includes 0).

The chain's-mask and the 20 mL and above rows are read-outs: the scorer prints a statement only for the population all (the chain's masks as a read-out that does not decide), and the reading of the interval in the 20 mL and above rows is the worker's (`results/s3deasy/test_score/comparisons.csv`).

No T arm passes the statement in the deciding context. In all twelve (arm, context) pairs, three T arms in the four contexts of A3 item 3 (GT masks and the chain's masks, populations all and 20 mL and above), the interval of T_k - C1 includes 0.

### 7.3 Second TEST event (SAM 3D arms): the arms against the baselines (tables)

Second TEST event (SAM 3D arms), GT masks, rung B, T0, population all: 28 items per sensor in 11 categories, 28 scenes (rows cut from `results/s3deasy/test_score/tables.csv`; C1, C2, R0 are the first event's own columns, T1, T2, T3 the frozen arms of section 4; "minus X" = score minus X's score, negative = better than X).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 10.2 [6.7, 20.3] | 10.2 [5.2, 20.3] | 7.5 [6.7, 15.0] | 10.2 / 6.1 | 30.5 / 25.0 |  | 0.2 [-3.4, 3.7] | -6.8 [-10.3, 0.1] |
| C2 (plane closing) | 10.0 [8.1, 17.3] | 10.0 [8.1, 17.2] | 9.8 [6.9, 17.3] | 8.2 / 3.5 | 28.2 / 23.7 |  |  | -7.1 [-13.5, 1.6] |
| R0 (shipped gate) | 17.1 [8.9, 30.1] | 17.1 [8.9, 30.1] | 10.0 [6.9, 18.5] | 17.1 / 8.3 | 36.1 / 29.5 |  |  |  |
| T1 = S_mid, w 0.75 | 8.8 [5.9, 17.0] | 8.8 [4.7, 17.0] | 7.8 [5.9, 15.6] | 6.6 / 2.8 | 28.7 / 24.0 | -1.5 [-6.8, 2.2] | -1.2 [-4.2, 2.5] | -8.3 [-16.3, -0.4] |
| T2 = S_hid | 11.7 [8.3, 17.4] | 5.1 [4.3, 8.8] | 11.7 [8.3, 17.4] | 2.2 / -8.8 | 36.3 / 25.8 | 1.4 [-4.6, 5.4] | 1.7 [-4.4, 4.6] | -5.4 [-14.8, 1.5] |
| T3 = S_mid | 15.6 [9.3, 22.9] | 15.6 [8.8, 22.9] | 11.3 [7.3, 15.3] | 13.4 / 6.1 | 39.5 / 29.1 | 5.4 [-5.1, 10.0] | 5.6 [-4.7, 8.9] | -1.4 [-14.0, 4.6] |

Second TEST event (SAM 3D arms), GT masks, rung B, T0, population 20 mL and above: 24 items per sensor in 10 categories, 24 scenes (rows cut from `results/s3deasy/test_score/tables.csv`; C1, C2, R0 are the first event's own columns, T1, T2, T3 the frozen arms of section 4; "minus X" = score minus X's score, negative = better than X).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 7.5 [6.7, 17.9] | 7.5 [4.8, 16.0] | 7.0 [6.7, 15.0] | 4.7 / 3.7 | 23.3 / 20.1 |  | -1.8 [-3.4, 3.2] | -9.1 [-10.3, 1.0] |
| C2 (plane closing) | 9.3 [7.8, 15.3] | 9.3 [7.5, 13.7] | 9.0 [6.2, 15.3] | 0.9 / 0.5 | 20.7 / 21.5 |  |  | -7.3 [-13.1, 3.2] |
| R0 (shipped gate) | 16.6 [7.4, 25.8] | 16.6 [5.8, 25.8] | 10.0 [6.9, 17.7] | 16.6 / 8.3 | 34.2 / 27.4 |  |  |  |
| T1 = S_mid, w 0.75 | 7.3 [5.8, 13.0] | 7.1 [3.2, 12.6] | 7.3 [5.8, 13.0] | 4.0 / 1.0 | 18.6 / 19.6 | -0.2 [-5.7, 1.8] | -2.0 [-4.5, 1.2] | -9.3 [-14.5, 0.4] |
| T2 = S_hid | 11.2 [7.9, 17.4] | 4.8 [4.1, 5.4] | 11.2 [7.9, 17.4] | 0.1 / -10.9 | 9.0 / 23.6 | 3.7 [-4.0, 5.8] | 1.9 [-3.7, 5.4] | -5.4 [-12.8, 3.0] |
| T3 = S_mid | 11.9 [8.6, 16.8] | 11.9 [8.4, 16.8] | 10.4 [7.2, 11.8] | 10.9 / 2.6 | 24.6 / 23.3 | 4.3 [-6.1, 9.8] | 2.5 [-5.4, 8.2] | -4.8 [-14.0, 4.7] |

Second TEST event (SAM 3D arms), the chain's masks, rung B, T0, population all: 28 items per sensor in 11 categories, 28 scenes (rows cut from `results/s3deasy/test_score/tables.csv`; C1, C2, R0 are the first event's own columns, T1, T2, T3 the frozen arms of section 4; "minus X" = score minus X's score, negative = better than X).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 9.3 [7.1, 19.6] | 8.6 [5.8, 19.6] | 9.3 [6.9, 16.6] | 3.8 / 3.1 | 29.0 / 28.2 |  | -1.6 [-4.2, 4.2] | -6.7 [-10.3, -0.1] |
| C2 (plane closing) | 10.8 [9.2, 17.7] | 10.8 [9.2, 16.5] | 9.7 [7.3, 17.7] | 0.1 / 1.6 | 26.6 / 27.9 |  |  | -5.1 [-13.4, 1.7] |
| R0 (shipped gate) | 16.0 [8.3, 30.9] | 16.0 [8.1, 30.9] | 12.9 [4.5, 23.9] | 15.6 / 5.5 | 38.1 / 36.2 |  |  |  |
| T1 = S_mid, w 0.75 | 9.4 [6.5, 17.1] | 9.4 [5.3, 14.6] | 8.4 [5.3, 17.1] | 3.4 / 0.4 | 27.2 / 25.8 | 0.2 [-6.5, 2.1] | -1.4 [-4.9, 1.0] | -6.5 [-15.8, -0.5] |
| T2 = S_hid | 11.5 [8.5, 20.7] | 3.6 [2.7, 12.4] | 11.5 [8.5, 20.2] | -1.1 / -9.3 | 44.3 / 38.0 | 2.3 [-5.5, 6.8] | 0.7 [-3.9, 6.4] | -4.5 [-14.7, 2.3] |
| T3 = S_mid | 12.4 [8.5, 16.4] | 12.4 [5.7, 16.4] | 11.1 [6.3, 12.7] | 12.4 / 4.4 | 30.8 / 31.7 | 3.1 [-7.5, 8.0] | 1.5 [-5.3, 6.3] | -3.6 [-16.7, 3.2] |

Second TEST event (SAM 3D arms), the chain's masks, rung B, T0, population 20 mL and above: 24 items per sensor in 10 categories, 24 scenes (rows cut from `results/s3deasy/test_score/tables.csv`; C1, C2, R0 are the first event's own columns, T1, T2, T3 the frozen arms of section 4; "minus X" = score minus X's score, negative = better than X).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 8.0 [7.0, 18.9] | 7.9 [5.3, 18.9] | 8.0 [6.8, 16.6] | 0.9 / -2.0 | 23.7 / 26.4 |  | -2.4 [-3.5, 3.5] | -7.6 [-10.2, 1.1] |
| C2 (plane closing) | 10.5 [8.7, 16.1] | 10.5 [8.5, 16.1] | 9.3 [6.3, 15.8] | -2.8 / -3.8 | 20.1 / 27.5 |  |  | -5.2 [-12.9, 3.0] |
| R0 (shipped gate) | 15.6 [7.9, 27.7] | 15.6 [5.3, 27.7] | 12.9 [4.5, 23.9] | 13.0 / 5.5 | 34.4 / 31.9 |  |  |  |
| T1 = S_mid, w 0.75 | 9.2 [6.0, 14.6] | 9.2 [3.6, 14.4] | 7.4 [5.2, 14.6] | 0.7 / -1.7 | 17.0 / 25.0 | 1.2 [-6.1, 2.1] | -1.3 [-4.3, -0.1] | -6.4 [-15.2, 0.6] |
| T2 = S_hid | 11.1 [8.5, 21.2] | 3.1 [2.4, 4.1] | 11.1 [8.5, 21.2] | -2.2 / -10.7 | 21.7 / 31.2 | 3.0 [-4.1, 9.7] | 0.6 [-3.7, 7.9] | -4.6 [-13.2, 3.7] |
| T3 = S_mid | 10.2 [7.1, 15.5] | 10.2 [5.4, 15.5] | 9.1 [5.6, 11.5] | 9.1 / 1.7 | 21.3 / 23.3 | 2.1 [-7.9, 8.0] | -0.3 [-6.6, 6.3] | -5.5 [-16.5, 3.7] |

### 7.4 Groups I and II (descriptive, small n)

Group I (hollow or irregular) = bell pepper, cabbage, cauliflower, chicken wings, shrimp; group II (compact) = avocado, bagel, baked potato, egg, lychee, tomato (A3 item 3, fixed from the first event's errors of the geometric arms before any S-arm TEST volume existed). Each group is scored with its own categories as the clusters and its own draws, with the same tables and differences; the intervals rest on a handful of categories (group I 5 categories with 14 items, group II 6 categories with 14 items) and are descriptive, not a test.

Second TEST event (SAM 3D arms), group I, GT masks, rung B, T0, population all: 14 items per sensor in 5 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 20.4 [16.9, 31.5] | 20.4 [15.5, 31.5] | 15.4 [6.8, 20.3] | 20.4 / 14.9 | 40.7 / 27.0 |  | 3.2 [0.2, 4.0] | -10.4 [-12.3, -5.4] |
| C2 (plane closing) | 17.2 [15.3, 29.8] | 17.2 [12.3, 29.8] | 16.3 [5.9, 18.9] | 17.2 / 15.3 | 38.7 / 27.5 |  |  | -13.6 [-15.6, -7.1] |
| R0 (shipped gate) | 30.8 [25.8, 36.9] | 30.8 [25.8, 36.9] | 18.4 [6.9, 28.1] | 30.8 / 18.4 | 48.4 / 35.7 |  |  |  |
| T1 = S_mid, w 0.75 | 17.7 [12.4, 31.9] | 17.7 [12.4, 31.9] | 17.3 [5.8, 22.3] | 17.7 / 11.9 | 43.3 / 25.9 | -2.7 [-8.3, 3.5] | 0.5 [-5.5, 3.9] | -13.1 [-17.7, -4.9] |
| T2 = S_hid | 20.4 [11.4, 40.6] | 7.9 [5.4, 40.6] | 20.4 [10.5, 22.7] | 6.6 / -8.3 | 52.2 / 31.0 | -0.1 [-8.4, 9.1] | 3.2 [-4.4, 10.8] | -10.4 [-14.6, 3.7] |
| T3 = S_mid | 23.8 [13.5, 40.9] | 23.8 [9.0, 40.9] | 16.8 [11.8, 27.8] | 23.8 / 12.2 | 59.4 / 33.0 | 3.3 [-8.4, 9.5] | 6.5 [-5.4, 11.1] | -7.0 [-16.6, 4.0] |

Second TEST event (SAM 3D arms), group I, GT masks, rung B, T0, population 20 mL and above: 10 items per sensor in 4 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 20.3 [17.9, 26.8] | 20.3 [15.5, 26.8] | 15.4 [6.8, 20.3] | 20.3 / 12.3 | 27.0 / 26.5 |  | 3.3 [2.2, 4.0] | -9.5 [-11.2, -7.8] |
| C2 (plane closing) | 17.0 [15.3, 24.0] | 17.0 [12.3, 24.0] | 15.3 [5.7, 17.8] | 17.0 / 12.1 | 24.3 / 23.6 |  |  | -12.8 [-14.7, -10.8] |
| R0 (shipped gate) | 29.8 [27.6, 36.0] | 29.8 [25.8, 36.0] | 18.7 [6.9, 30.4] | 29.8 / 18.7 | 35.3 / 33.2 |  |  |  |
| T1 = S_mid, w 0.75 | 15.3 [11.7, 21.3] | 15.3 [11.7, 21.3] | 11.5 [3.3, 19.7] | 15.3 / 5.2 | 19.5 / 23.5 | -5.0 [-8.6, -0.1] | -1.7 [-5.5, 3.9] | -14.5 [-18.4, -8.3] |
| T2 = S_hid | 20.4 [8.3, 22.7] | 5.9 [5.0, 19.6] | 20.4 [8.3, 22.7] | 4.4 / -18.6 | 14.5 / 30.3 | 0.1 [-11.6, 1.4] | 3.4 [-7.5, 4.9] | -9.4 [-19.7, -8.7] |
| T3 = S_mid | 13.6 [10.1, 25.6] | 13.6 [8.6, 25.6] | 13.6 [9.3, 23.9] | 10.6 / -1.1 | 26.9 / 26.1 | -6.6 [-10.2, 6.5] | -3.3 [-7.1, 9.8] | -16.2 [-20.0, -3.4] |

Second TEST event (SAM 3D arms), group I, the chain's masks, rung B, T0, population all: 14 items per sensor in 5 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 21.5 [15.1, 30.3] | 21.5 [14.9, 30.3] | 18.1 [6.6, 24.8] | 19.3 / 10.0 | 40.0 / 40.9 |  | 4.2 [-0.4, 5.4] | -8.6 [-11.7, -4.2] |
| C2 (plane closing) | 17.3 [12.4, 28.5] | 17.3 [11.6, 28.5] | 17.3 [6.7, 25.3] | 16.3 / 10.5 | 38.2 / 39.2 |  |  | -12.8 [-14.6, -4.1] |
| R0 (shipped gate) | 30.0 [24.4, 37.6] | 30.0 [24.4, 37.6] | 22.2 [6.6, 31.2] | 28.5 / 10.2 | 47.1 / 46.2 |  |  |  |
| T1 = S_mid, w 0.75 | 18.7 [13.7, 30.8] | 14.9 [10.5, 30.8] | 18.7 [9.3, 23.5] | 14.8 / 9.4 | 39.8 / 39.4 | -2.8 [-7.9, 3.8] | 1.5 [-4.7, 3.8] | -11.3 [-16.4, -5.5] |
| T2 = S_hid | 21.9 [16.7, 42.5] | 12.3 [3.5, 42.5] | 21.9 [16.7, 30.8] | 3.0 / -14.6 | 51.1 / 57.4 | 0.4 [-6.0, 15.3] | 4.7 [-6.4, 17.0] | -8.1 [-15.4, 4.9] |
| T3 = S_mid | 19.8 [11.4, 32.8] | 19.8 [5.0, 32.5] | 15.2 [11.4, 29.2] | 19.8 / 6.2 | 54.5 / 45.3 | -1.7 [-12.0, 9.7] | 2.5 [-10.7, 13.7] | -10.2 [-19.1, 1.7] |

Second TEST event (SAM 3D arms), group I, the chain's masks, rung B, T0, population 20 mL and above: 10 items per sensor in 4 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 19.3 [16.8, 26.7] | 19.3 [14.9, 25.5] | 18.1 [6.6, 26.7] | 17.1 / 5.7 | 26.2 / 33.0 |  | 2.9 [-0.3, 5.4] | -9.2 [-13.4, -4.1] |
| C2 (plane closing) | 16.3 [14.5, 27.1] | 16.3 [11.6, 22.4] | 16.1 [5.2, 27.1] | 14.2 / 4.3 | 23.4 / 29.3 |  |  | -12.1 [-17.6, -3.8] |
| R0 (shipped gate) | 28.5 [24.9, 36.3] | 28.5 [24.4, 36.3] | 24.0 [8.6, 32.9] | 26.5 / 10.2 | 37.8 / 44.2 |  |  |  |
| T1 = S_mid, w 0.75 | 17.1 [10.5, 23.5] | 14.5 [10.5, 19.8] | 17.1 [3.1, 23.5] | 12.4 / 1.4 | 19.3 / 27.7 | -2.2 [-8.7, 0.6] | 0.8 [-5.8, 3.3] | -11.4 [-17.9, -5.8] |
| T2 = S_hid | 24.0 [20.7, 30.8] | 4.7 [2.8, 26.2] | 24.0 [20.7, 30.8] | -1.1 / -21.9 | 30.0 / 54.0 | 4.7 [-6.0, 11.9] | 7.6 [-6.4, 15.0] | -4.5 [-11.5, 2.1] |
| T3 = S_mid | 12.1 [10.7, 26.8] | 7.1 [3.5, 16.4] | 12.1 [9.2, 26.8] | 3.8 / -2.5 | 27.2 / 31.1 | -7.2 [-15.3, 9.7] | -4.2 [-15.6, 11.5] | -16.4 [-21.2, -3.7] |

Second TEST event (SAM 3D arms), group II, GT masks, rung B, T0, population all: 14 items per sensor in 6 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 6.8 [6.3, 10.0] | 5.0 [3.7, 6.1] | 6.8 [6.3, 10.0] | -4.3 / -5.7 | 7.7 / 14.2 |  | -1.6 [-4.2, 0.4] | -1.2 [-9.2, 3.1] |
| C2 (plane closing) | 8.4 [6.8, 12.7] | 7.8 [4.8, 9.3] | 8.4 [4.3, 12.7] | -7.3 / -7.6 | 10.3 / 15.9 |  |  | 0.3 [-8.2, 5.8] |
| R0 (shipped gate) | 8.0 [5.8, 15.8] | 7.4 [3.5, 15.8] | 8.0 [1.9, 13.4] | 7.4 / 5.4 | 17.2 / 20.8 |  |  |  |
| T1 = S_mid, w 0.75 | 6.9 [5.6, 11.0] | 4.0 [2.4, 6.4] | 6.9 [5.6, 11.0] | -2.3 / -5.3 | 10.9 / 13.8 | 0.1 [-1.2, 2.4] | -1.4 [-2.9, 0.7] | -1.1 [-9.4, 4.0] |
| T2 = S_hid | 8.8 [6.8, 10.9] | 4.3 [2.9, 4.9] | 8.8 [6.8, 10.9] | -1.7 / -8.8 | 5.9 / 12.6 | 2.0 [-2.2, 4.1] | 0.4 [-4.3, 2.4] | 0.8 [-6.0, 3.8] |
| T3 = S_mid | 11.9 [8.2, 16.6] | 11.9 [8.2, 16.6] | 7.6 [5.3, 11.3] | 10.9 / 3.7 | 21.1 / 18.5 | 5.1 [-1.8, 10.2] | 3.5 [-3.8, 9.0] | 3.8 [-4.0, 10.6] |

Second TEST event (SAM 3D arms), group II, GT masks, rung B, T0, population 20 mL and above: 14 items per sensor in 6 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 6.8 [6.3, 10.0] | 5.0 [3.7, 6.1] | 6.8 [6.3, 10.0] | -4.3 / -5.7 | 7.7 / 14.2 |  | -1.6 [-4.2, 0.4] | -1.2 [-9.2, 3.1] |
| C2 (plane closing) | 8.4 [6.8, 12.7] | 7.8 [4.8, 9.3] | 8.4 [4.3, 12.7] | -7.3 / -7.6 | 10.3 / 15.9 |  |  | 0.3 [-8.2, 5.8] |
| R0 (shipped gate) | 8.0 [5.8, 15.8] | 7.4 [3.5, 15.8] | 8.0 [1.9, 13.4] | 7.4 / 5.4 | 17.2 / 20.8 |  |  |  |
| T1 = S_mid, w 0.75 | 6.9 [5.6, 11.0] | 4.0 [2.4, 6.4] | 6.9 [5.6, 11.0] | -2.3 / -5.3 | 10.9 / 13.8 | 0.1 [-1.2, 2.4] | -1.4 [-2.9, 0.7] | -1.1 [-9.4, 4.0] |
| T2 = S_hid | 8.8 [6.8, 10.9] | 4.3 [2.9, 4.9] | 8.8 [6.8, 10.9] | -1.7 / -8.8 | 5.9 / 12.6 | 2.0 [-2.2, 4.1] | 0.4 [-4.3, 2.4] | 0.8 [-6.0, 3.8] |
| T3 = S_mid | 11.9 [8.2, 16.6] | 11.9 [8.2, 16.6] | 7.6 [5.3, 11.3] | 10.9 / 3.7 | 21.1 / 18.5 | 5.1 [-1.8, 10.2] | 3.5 [-3.8, 9.0] | 3.8 [-4.0, 10.6] |

Second TEST event (SAM 3D arms), group II, the chain's masks, rung B, T0, population all: 14 items per sensor in 6 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 7.3 [5.3, 10.1] | 5.5 [3.8, 6.7] | 7.3 [5.3, 10.1] | -4.9 / -5.7 | 8.0 / 12.9 |  | -1.5 [-3.5, 1.1] | -0.8 [-8.3, 4.1] |
| C2 (plane closing) | 8.8 [5.3, 13.0] | 8.8 [4.7, 10.0] | 8.3 [3.4, 13.0] | -8.5 / -8.0 | 10.9 / 15.8 |  |  | 0.8 [-8.4, 5.8] |
| R0 (shipped gate) | 8.1 [4.5, 15.6] | 8.1 [3.5, 15.6] | 6.8 [3.0, 12.9] | 8.1 / 3.7 | 16.0 / 21.5 |  |  |  |
| T1 = S_mid, w 0.75 | 6.3 [5.2, 11.1] | 4.5 [3.1, 7.2] | 6.3 [5.0, 11.1] | -3.2 / -5.1 | 9.3 / 13.8 | -1.0 [-1.7, 1.8] | -2.6 [-3.5, -0.2] | -1.8 [-10.0, 3.2] |
| T2 = S_hid | 8.4 [7.7, 10.4] | 2.7 [1.4, 3.6] | 8.4 [7.7, 10.4] | -2.4 / -8.4 | 6.5 / 14.0 | 1.1 [-0.3, 2.4] | -0.4 [-2.3, 2.8] | 0.4 [-6.1, 4.6] |
| T3 = S_mid | 11.6 [6.4, 15.5] | 11.6 [5.7, 15.5] | 6.3 [4.0, 10.0] | 11.6 / 4.0 | 16.1 / 16.0 | 4.3 [-3.1, 8.5] | 2.8 [-4.7, 8.0] | 3.6 [-3.8, 10.2] |

Second TEST event (SAM 3D arms), group II, the chain's masks, rung B, T0, population 20 mL and above: 14 items per sensor in 6 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|
| C1 (owner's blend) | 7.3 [5.3, 10.1] | 5.5 [3.8, 6.7] | 7.3 [5.3, 10.1] | -4.9 / -5.7 | 8.0 / 12.9 |  | -1.5 [-3.5, 1.1] | -0.8 [-8.3, 4.1] |
| C2 (plane closing) | 8.8 [5.3, 13.0] | 8.8 [4.7, 10.0] | 8.3 [3.4, 13.0] | -8.5 / -8.0 | 10.9 / 15.8 |  |  | 0.8 [-8.4, 5.8] |
| R0 (shipped gate) | 8.1 [4.5, 15.6] | 8.1 [3.5, 15.6] | 6.8 [3.0, 12.9] | 8.1 / 3.7 | 16.0 / 21.5 |  |  |  |
| T1 = S_mid, w 0.75 | 6.3 [5.2, 11.1] | 4.5 [3.1, 7.2] | 6.3 [5.0, 11.1] | -3.2 / -5.1 | 9.3 / 13.8 | -1.0 [-1.7, 1.8] | -2.6 [-3.5, -0.2] | -1.8 [-10.0, 3.2] |
| T2 = S_hid | 8.4 [7.7, 10.4] | 2.7 [1.4, 3.6] | 8.4 [7.7, 10.4] | -2.4 / -8.4 | 6.5 / 14.0 | 1.1 [-0.3, 2.4] | -0.4 [-2.3, 2.8] | 0.4 [-6.1, 4.6] |
| T3 = S_mid | 11.6 [6.4, 15.5] | 11.6 [5.7, 15.5] | 6.3 [4.0, 10.0] | 11.6 / 4.0 | 16.1 / 16.0 | 4.3 [-3.1, 8.5] | 2.8 [-4.7, 8.0] | 3.6 [-3.8, 10.2] |

The intervals of T_k - C1 per group and context, as read from the tables above (descriptive; `results/s3deasy/test_score/comparisons.csv`):

* Group I, GT masks, population all: T1 -2.7 [-8.3, 3.5] (includes 0); T2 -0.1 [-8.4, 9.1] (includes 0); T3 3.3 [-8.4, 9.5] (includes 0).
* Group I, GT masks, population 20 mL and above: T1 -5.0 [-8.6, -0.1] (excludes 0 on the improving side); T2 0.1 [-11.6, 1.4] (includes 0); T3 -6.6 [-10.2, 6.5] (includes 0).
* Group I, the chain's masks, population all: T1 -2.8 [-7.9, 3.8] (includes 0); T2 0.4 [-6.0, 15.3] (includes 0); T3 -1.7 [-12.0, 9.7] (includes 0).
* Group I, the chain's masks, population 20 mL and above: T1 -2.2 [-8.7, 0.6] (includes 0); T2 4.7 [-6.0, 11.9] (includes 0); T3 -7.2 [-15.3, 9.7] (includes 0).
* Group II, GT masks, population all: T1 0.1 [-1.2, 2.4] (includes 0); T2 2.0 [-2.2, 4.1] (includes 0); T3 5.1 [-1.8, 10.2] (includes 0).
* Group II, GT masks, population 20 mL and above: T1 0.1 [-1.2, 2.4] (includes 0); T2 2.0 [-2.2, 4.1] (includes 0); T3 5.1 [-1.8, 10.2] (includes 0).
* Group II, the chain's masks, population all: T1 -1.0 [-1.7, 1.8] (includes 0); T2 1.1 [-0.3, 2.4] (includes 0); T3 4.3 [-3.1, 8.5] (includes 0).
* Group II, the chain's masks, population 20 mL and above: T1 -1.0 [-1.7, 1.8] (includes 0); T2 1.1 [-0.3, 2.4] (includes 0); T3 4.3 [-3.1, 8.5] (includes 0).

Of these 24 intervals (two groups, four contexts, three T arms) one excludes 0, on the improving side: group I, GT masks, population 20 mL and above, T1; the other 23 include 0. They are descriptive, not corrected for multiplicity, and the group I interval rests on 4 categories with 10 items.

### 7.5 Component read-outs of A4, TEST and DEV

The four read-outs of A4 (descriptive, not arms of the event, they enter no statement and nothing is selected from them): RO_f = f alone (the hull x height-map estimate, no SAM 3D output), RO_fuse = S_fuse alone (the fused SAM 3D mesh), RO_f075 and RO_fuse075 = the same two blended with plane closing at weight 0.75; each with its paired differences to C1, to C2 and to T1. The DEV rows come from `results/s3deasy/checks/dev_tables.csv` (the scorer's code on `results/s3deasy/item_rows.csv`; the DEV scorer's committed table `results/s3deasy/score/tables.csv` holds the same four rows, gate G-dev).

Component read-outs (A4), second TEST event (SAM 3D arms), GT masks, rung B, T0, population all: 28 items per sensor in 11 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 8.8 [5.9, 17.0] | 8.8 [4.7, 17.0] | 7.8 [5.9, 15.6] | 6.6 / 2.8 | 28.7 / 24.0 | -1.5 [-6.8, 2.2] | -1.2 [-4.2, 2.5] |  |
| RO_f = f | 29.0 [17.0, 41.4] | 29.0 [17.0, 41.4] | 24.0 [11.8, 40.0] | 29.0 / 24.0 | 56.8 / 48.5 | 18.7 [7.6, 25.2] | 19.0 [6.0, 26.6] | 20.2 [8.2, 27.4] |
| RO_fuse = S_fuse | 15.2 [7.1, 27.7] | 15.2 [6.5, 27.7] | 12.7 [6.4, 24.5] | 5.0 / -6.2 | 55.3 / 49.0 | 5.0 [-2.9, 11.0] | 5.2 [-3.2, 12.4] | 6.5 [-1.4, 13.4] |
| RO_f075 = f, w 0.75 | 13.1 [7.0, 22.5] | 13.1 [4.0, 22.5] | 11.8 [7.0, 20.6] | 13.1 / 8.6 | 35.1 / 28.8 | 2.8 [-0.2, 5.4] | 3.1 [-2.7, 5.9] | 4.3 [-1.4, 9.0] |
| RO_fuse075 = S_fuse, w 0.75 | 11.5 [5.6, 17.1] | 8.4 [3.7, 13.1] | 11.5 [5.3, 17.1] | 0.5 / -5.3 | 29.0 / 20.0 | 1.3 [-7.9, 5.8] | 1.5 [-5.1, 3.5] | 2.7 [-3.8, 5.7] |

Component read-outs (A4), DEV (46 scenes), GT masks, rung B, T0, population all: 46 items per sensor in 21 categories (rows cut from `results/s3deasy/checks/dev_tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 5.8 [3.9, 11.1] | 5.8 [3.0, 11.1] | 5.3 [3.8, 7.2] | 1.2 / 0.1 | 26.2 / 26.0 | -1.1 [-4.8, 0.6] | -1.8 [-3.2, 1.0] |  |
| RO_f = f | 23.7 [17.1, 30.1] | 23.7 [17.1, 30.1] | 17.7 [14.6, 24.5] | 23.7 / 17.7 | 50.5 / 44.1 | 16.7 [9.7, 19.9] | 16.0 [8.3, 20.7] | 17.9 [10.8, 21.7] |
| RO_fuse = S_fuse | 22.0 [11.3, 32.6] | 14.1 [9.3, 23.4] | 22.0 [11.3, 32.6] | -10.9 / -21.8 | 49.5 / 55.9 | 15.1 [3.8, 26.5] | 14.4 [3.2, 26.7] | 16.2 [5.4, 26.9] |
| RO_f075 = f, w 0.75 | 7.9 [5.0, 15.8] | 7.9 [4.9, 15.8] | 6.7 [4.0, 10.2] | 5.5 / 4.4 | 33.9 / 29.0 | 0.9 [-1.1, 2.3] | 0.2 [-2.3, 4.3] | 2.0 [-0.4, 5.9] |
| RO_fuse075 = S_fuse, w 0.75 | 9.2 [5.8, 13.2] | 7.8 [4.9, 13.2] | 9.2 [5.6, 12.2] | -2.7 / -5.8 | 24.8 / 24.4 | 2.2 [-3.7, 5.4] | 1.5 [-2.1, 5.6] | 3.4 [-0.3, 5.9] |

Component read-outs (A4), second TEST event (SAM 3D arms), GT masks, rung B, T0, population 20 mL and above: 24 items per sensor in 10 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 7.3 [5.8, 13.0] | 7.1 [3.2, 12.6] | 7.3 [5.8, 13.0] | 4.0 / 1.0 | 18.6 / 19.6 | -0.2 [-5.7, 1.8] | -2.0 [-4.5, 1.2] |  |
| RO_f = f | 22.8 [14.3, 37.3] | 22.8 [14.3, 37.3] | 19.8 [11.4, 28.2] | 22.8 / 19.8 | 42.1 / 43.5 | 15.2 [5.8, 22.6] | 13.4 [4.1, 24.2] | 15.5 [6.4, 26.5] |
| RO_fuse = S_fuse | 13.0 [6.8, 25.1] | 13.0 [5.7, 22.6] | 12.7 [6.2, 24.7] | 3.4 / -9.8 | 54.1 / 52.4 | 5.5 [-1.0, 12.5] | 3.7 [-2.7, 12.6] | 5.7 [-0.6, 13.8] |
| RO_f075 = f, w 0.75 | 10.1 [6.3, 19.6] | 7.2 [3.8, 19.2] | 10.1 [6.3, 13.4] | 5.9 / 4.8 | 25.9 / 23.6 | 2.6 [-1.2, 4.6] | 0.8 [-3.2, 5.6] | 2.8 [-1.5, 8.2] |
| RO_fuse075 = S_fuse, w 0.75 | 9.5 [5.3, 14.3] | 6.9 [2.7, 9.7] | 9.5 [5.2, 14.3] | -1.2 / -6.0 | 15.0 / 18.2 | 2.0 [-6.0, 5.7] | 0.2 [-3.8, 3.4] | 2.2 [-2.5, 5.7] |

Component read-outs (A4), DEV (46 scenes), GT masks, rung B, T0, population 20 mL and above: 37 items per sensor in 18 categories (rows cut from `results/s3deasy/checks/dev_tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 5.5 [3.8, 8.6] | 5.5 [1.8, 8.6] | 4.6 [3.5, 6.7] | 1.2 / 1.4 | 25.2 / 20.5 | -0.3 [-3.3, 0.8] | -0.4 [-3.1, 1.4] |  |
| RO_f = f | 23.4 [17.2, 30.6] | 23.4 [16.9, 30.6] | 19.5 [16.8, 25.6] | 23.4 / 19.5 | 50.5 / 43.1 | 17.5 [11.2, 21.7] | 17.5 [10.0, 22.5] | 17.8 [11.6, 23.7] |
| RO_fuse = S_fuse | 20.3 [10.3, 28.9] | 12.9 [8.7, 20.2] | 20.3 [10.3, 28.9] | -8.7 / -19.3 | 39.2 / 38.5 | 14.5 [4.3, 23.2] | 14.4 [3.3, 24.2] | 14.8 [5.3, 23.8] |
| RO_f075 = f, w 0.75 | 6.7 [4.7, 13.1] | 6.7 [4.7, 13.1] | 5.8 [3.0, 10.2] | 5.5 / 4.7 | 33.9 / 28.4 | 0.8 [-1.0, 2.4] | 0.8 [-2.4, 4.3] | 1.1 [-0.6, 5.1] |
| RO_fuse075 = S_fuse, w 0.75 | 7.7 [4.9, 11.3] | 7.1 [4.8, 11.3] | 7.7 [2.9, 10.6] | -2.5 / -2.2 | 15.0 / 15.0 | 1.9 [-2.1, 5.2] | 1.8 [-2.0, 5.7] | 2.2 [-0.4, 5.4] |

Component read-outs (A4), second TEST event (SAM 3D arms), the chain's masks, rung B, T0, population all: 28 items per sensor in 11 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 9.4 [6.5, 17.1] | 9.4 [5.3, 14.6] | 8.4 [5.3, 17.1] | 3.4 / 0.4 | 27.2 / 25.8 | 0.2 [-6.5, 2.1] | -1.4 [-4.9, 1.0] |  |
| RO_f = f | 22.2 [14.7, 39.1] | 21.3 [13.1, 37.0] | 22.2 [10.8, 38.5] | 21.3 / 20.9 | 52.6 / 49.1 | 12.9 [5.3, 21.4] | 11.3 [3.6, 22.3] | 12.7 [6.2, 23.3] |
| RO_fuse = S_fuse | 18.3 [11.1, 24.5] | 16.3 [6.7, 20.4] | 18.3 [7.6, 24.5] | 5.6 / -9.4 | 43.9 / 42.8 | 9.0 [-0.6, 10.6] | 7.4 [0.1, 9.1] | 8.8 [1.6, 11.2] |
| RO_f075 = f, w 0.75 | 10.2 [7.7, 21.5] | 7.4 [5.2, 21.3] | 10.2 [7.7, 20.9] | 4.9 / 5.6 | 33.0 / 29.6 | 1.0 [-3.7, 4.6] | -0.6 [-5.0, 4.8] | 0.8 [-2.5, 6.8] |
| RO_fuse075 = S_fuse, w 0.75 | 9.0 [6.7, 16.0] | 9.0 [3.5, 12.6] | 7.8 [4.7, 16.0] | -0.5 / -4.5 | 25.1 / 28.7 | -0.2 [-9.6, 3.6] | -1.8 [-6.4, 1.5] | -0.4 [-4.7, 3.2] |

Component read-outs (A4), DEV (46 scenes), the chain's masks, rung B, T0, population all: 46 items per sensor in 21 categories (rows cut from `results/s3deasy/checks/dev_tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 7.6 [4.0, 11.8] | 7.6 [3.5, 11.8] | 5.8 [3.3, 10.2] | 0.9 / 0.1 | 30.7 / 25.9 | -0.5 [-4.9, 1.3] | -0.3 [-3.1, 1.5] |  |
| RO_f = f | 23.5 [16.9, 28.0] | 23.5 [16.4, 28.0] | 18.6 [15.1, 25.2] | 21.6 / 17.5 | 53.6 / 42.6 | 15.5 [8.2, 19.1] | 15.6 [7.3, 19.9] | 15.9 [9.2, 20.2] |
| RO_fuse = S_fuse | 18.0 [11.9, 28.0] | 10.6 [6.9, 18.4] | 18.0 [11.9, 28.0] | -7.1 / -18.0 | 51.4 / 57.0 | 9.9 [1.8, 20.5] | 10.1 [2.3, 21.1] | 10.4 [4.3, 21.0] |
| RO_f075 = f, w 0.75 | 8.1 [5.4, 15.8] | 8.1 [5.4, 15.8] | 7.4 [4.4, 11.4] | 4.4 / 4.9 | 35.1 / 32.0 | 0.0 [-1.8, 2.0] | 0.2 [-2.5, 4.3] | 0.5 [-1.1, 4.4] |
| RO_fuse075 = S_fuse, w 0.75 | 7.0 [5.3, 14.6] | 7.0 [5.1, 14.6] | 7.0 [4.3, 10.3] | -1.9 / -3.4 | 30.0 / 30.1 | -1.0 [-5.5, 4.1] | -0.9 [-4.2, 4.7] | -0.6 [-2.9, 4.7] |

Component read-outs (A4), second TEST event (SAM 3D arms), the chain's masks, rung B, T0, population 20 mL and above: 24 items per sensor in 10 categories (rows cut from `results/s3deasy/test_score/tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 9.2 [6.0, 14.6] | 9.2 [3.6, 14.4] | 7.4 [5.2, 14.6] | 0.7 / -1.7 | 17.0 / 25.0 | 1.2 [-6.1, 2.1] | -1.3 [-4.3, -0.1] |  |
| RO_f = f | 18.7 [12.8, 30.7] | 17.0 [10.9, 30.3] | 18.7 [10.0, 25.7] | 17.0 / 17.0 | 39.2 / 43.8 | 10.7 [2.9, 18.1] | 8.2 [0.9, 18.4] | 9.5 [3.6, 20.0] |
| RO_fuse = S_fuse | 17.6 [8.0, 24.5] | 16.0 [6.0, 18.7] | 17.6 [6.5, 24.5] | 3.5 / -13.6 | 33.8 / 42.8 | 9.5 [-0.8, 10.8] | 7.1 [-1.7, 9.7] | 8.4 [1.0, 12.1] |
| RO_f075 = f, w 0.75 | 9.1 [7.4, 17.4] | 6.3 [3.6, 14.3] | 9.1 [7.4, 17.4] | 1.9 / 1.0 | 24.2 / 24.3 | 1.0 [-4.5, 1.6] | -1.4 [-4.7, 3.1] | -0.1 [-2.2, 4.8] |
| RO_fuse075 = S_fuse, w 0.75 | 7.9 [6.0, 15.8] | 7.9 [3.2, 11.8] | 7.2 [4.4, 15.8] | -0.9 / -6.1 | 14.2 / 26.6 | -0.1 [-8.6, 3.7] | -2.6 [-6.5, 1.3] | -1.3 [-4.1, 3.4] |

Component read-outs (A4), DEV (46 scenes), the chain's masks, rung B, T0, population 20 mL and above: 37 items per sensor in 18 categories (rows cut from `results/s3deasy/checks/dev_tables.csv`).

| arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus T1 [95 %] |
|---|---|---|---|---|---|---|---|---|
| T1 = S_mid, w 0.75 | 6.6 [3.5, 11.4] | 6.6 [3.3, 11.4] | 5.2 [2.6, 7.1] | 0.8 / 0.7 | 28.4 / 25.0 | -0.5 [-3.0, 1.3] | -1.1 [-3.2, 1.4] |  |
| RO_f = f | 23.4 [16.5, 29.7] | 23.4 [16.4, 29.7] | 19.3 [15.9, 25.2] | 21.4 / 17.9 | 53.1 / 41.6 | 16.3 [9.6, 20.3] | 15.6 [8.1, 21.6] | 16.8 [9.6, 21.4] |
| RO_fuse = S_fuse | 15.0 [10.7, 20.9] | 10.4 [6.6, 16.0] | 15.0 [10.7, 20.9] | -6.0 / -15.0 | 36.4 / 44.5 | 7.9 [2.5, 14.3] | 7.2 [2.1, 15.5] | 8.4 [4.1, 15.2] |
| RO_f075 = f, w 0.75 | 7.8 [5.4, 13.5] | 7.8 [4.8, 13.5] | 7.0 [4.1, 10.6] | 4.3 / 4.9 | 34.6 / 31.9 | 0.6 [-1.3, 2.0] | -0.0 [-2.7, 4.4] | 1.1 [-1.2, 4.0] |
| RO_fuse075 = S_fuse, w 0.75 | 6.4 [5.1, 11.1] | 6.4 [5.1, 10.9] | 5.2 [4.0, 9.4] | -1.6 / -2.7 | 22.2 / 18.7 | -0.7 [-4.5, 3.9] | -1.4 [-4.0, 4.0] | -0.2 [-2.9, 4.0] |

Signed medians (ip / v3b; positive = over-estimate) of the two single components, GT masks, population all:

* f alone: TEST 29.0 / 24.0 (`results/s3deasy/test_score/tables.csv`), DEV 23.7 / 17.7 (`results/s3deasy/checks/dev_tables.csv`).
* S_fuse alone: TEST 5.0 / -6.2 (`results/s3deasy/test_score/tables.csv`), DEV -10.9 / -21.8 (`results/s3deasy/checks/dev_tables.csv`).

### 7.6 DEV to TEST for T1, T2, T3

The in-sample DEV rows of the frozen arms (`results/s3deasy/checks/dev_tables.csv`, 46 items in 21 categories; T1's DEV score is the minimum over 16 configurations on the same items, section 4) next to the TEST rows of this event (`results/s3deasy/test_score/tables.csv`, 28 items in 11 categories), same contexts and metrics.

DEV to TEST, GT masks, rung B, T0, population all (DEV 46 items in 21 categories, TEST 28 items in 11 categories; rows cut from `results/s3deasy/checks/dev_tables.csv` and `results/s3deasy/test_score/tables.csv`):

| set | arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| DEV | T1 = S_mid, w 0.75 | 5.8 [3.9, 11.1] | 5.8 [3.0, 11.1] | 5.3 [3.8, 7.2] | 1.2 / 0.1 | 26.2 / 26.0 | -1.1 [-4.8, 0.6] | -1.8 [-3.2, 1.0] | -10.3 [-13.4, -5.1] |
| TEST | T1 = S_mid, w 0.75 | 8.8 [5.9, 17.0] | 8.8 [4.7, 17.0] | 7.8 [5.9, 15.6] | 6.6 / 2.8 | 28.7 / 24.0 | -1.5 [-6.8, 2.2] | -1.2 [-4.2, 2.5] | -8.3 [-16.3, -0.4] |
| DEV | T2 = S_hid | 7.2 [5.9, 11.4] | 7.2 [3.9, 11.3] | 6.7 [4.8, 11.4] | 0.7 / -4.3 | 24.6 / 28.0 | 0.2 [-6.4, 4.6] | -0.5 [-4.4, 4.5] | -8.9 [-13.9, -1.9] |
| TEST | T2 = S_hid | 11.7 [8.3, 17.4] | 5.1 [4.3, 8.8] | 11.7 [8.3, 17.4] | 2.2 / -8.8 | 36.3 / 25.8 | 1.4 [-4.6, 5.4] | 1.7 [-4.4, 4.6] | -5.4 [-14.8, 1.5] |
| DEV | T3 = S_mid | 10.4 [8.6, 14.3] | 10.4 [6.9, 14.1] | 10.2 [7.6, 13.0] | 6.3 / 2.7 | 28.0 / 23.1 | 3.5 [-2.3, 7.3] | 2.8 [-1.0, 7.5] | -5.7 [-9.9, 0.2] |
| TEST | T3 = S_mid | 15.6 [9.3, 22.9] | 15.6 [8.8, 22.9] | 11.3 [7.3, 15.3] | 13.4 / 6.1 | 39.5 / 29.1 | 5.4 [-5.1, 10.0] | 5.6 [-4.7, 8.9] | -1.4 [-14.0, 4.6] |

DEV to TEST, GT masks, rung B, T0, population 20 mL and above (DEV 37 items in 18 categories, TEST 24 items in 10 categories; rows cut from `results/s3deasy/checks/dev_tables.csv` and `results/s3deasy/test_score/tables.csv`):

| set | arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| DEV | T1 = S_mid, w 0.75 | 5.5 [3.8, 8.6] | 5.5 [1.8, 8.6] | 4.6 [3.5, 6.7] | 1.2 / 1.4 | 25.2 / 20.5 | -0.3 [-3.3, 0.8] | -0.4 [-3.1, 1.4] | -7.4 [-13.4, -5.0] |
| TEST | T1 = S_mid, w 0.75 | 7.3 [5.8, 13.0] | 7.1 [3.2, 12.6] | 7.3 [5.8, 13.0] | 4.0 / 1.0 | 18.6 / 19.6 | -0.2 [-5.7, 1.8] | -2.0 [-4.5, 1.2] | -9.3 [-14.5, 0.4] |
| DEV | T2 = S_hid | 6.3 [4.5, 10.8] | 6.3 [3.8, 10.8] | 6.1 [4.3, 9.8] | 0.7 / -4.3 | 21.2 / 22.9 | 0.4 [-4.5, 4.8] | 0.4 [-3.8, 5.1] | -6.7 [-13.0, -1.8] |
| TEST | T2 = S_hid | 11.2 [7.9, 17.4] | 4.8 [4.1, 5.4] | 11.2 [7.9, 17.4] | 0.1 / -10.9 | 9.0 / 23.6 | 3.7 [-4.0, 5.8] | 1.9 [-3.7, 5.4] | -5.4 [-12.8, 3.0] |
| DEV | T3 = S_mid | 9.8 [7.7, 13.3] | 9.8 [5.6, 13.3] | 9.3 [7.4, 10.9] | 6.9 / 5.3 | 22.2 / 16.0 | 4.0 [-0.4, 7.4] | 3.9 [-0.9, 8.1] | -3.1 [-9.3, -0.2] |
| TEST | T3 = S_mid | 11.9 [8.6, 16.8] | 11.9 [8.4, 16.8] | 10.4 [7.2, 11.8] | 10.9 / 2.6 | 24.6 / 23.3 | 4.3 [-6.1, 9.8] | 2.5 [-5.4, 8.2] | -4.8 [-14.0, 4.7] |

DEV to TEST, the chain's masks, rung B, T0, population all (DEV 46 items in 21 categories, TEST 28 items in 11 categories; rows cut from `results/s3deasy/checks/dev_tables.csv` and `results/s3deasy/test_score/tables.csv`):

| set | arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| DEV | T1 = S_mid, w 0.75 | 7.6 [4.0, 11.8] | 7.6 [3.5, 11.8] | 5.8 [3.3, 10.2] | 0.9 / 0.1 | 30.7 / 25.9 | -0.5 [-4.9, 1.3] | -0.3 [-3.1, 1.5] | -10.6 [-14.3, -4.7] |
| TEST | T1 = S_mid, w 0.75 | 9.4 [6.5, 17.1] | 9.4 [5.3, 14.6] | 8.4 [5.3, 17.1] | 3.4 / 0.4 | 27.2 / 25.8 | 0.2 [-6.5, 2.1] | -1.4 [-4.9, 1.0] | -6.5 [-15.8, -0.5] |
| DEV | T2 = S_hid | 8.7 [7.0, 12.6] | 8.7 [6.4, 12.6] | 7.6 [6.9, 10.7] | 1.3 / -5.2 | 27.0 / 32.0 | 0.7 [-6.0, 5.5] | 0.8 [-4.4, 6.0] | -9.5 [-15.4, -1.9] |
| TEST | T2 = S_hid | 11.5 [8.5, 20.7] | 3.6 [2.7, 12.4] | 11.5 [8.5, 20.2] | -1.1 / -9.3 | 44.3 / 38.0 | 2.3 [-5.5, 6.8] | 0.7 [-3.9, 6.4] | -4.5 [-14.7, 2.3] |
| DEV | T3 = S_mid | 11.7 [9.5, 14.5] | 11.7 [9.4, 14.3] | 8.9 [6.5, 13.7] | 9.0 / 3.8 | 29.2 / 31.3 | 3.7 [-3.0, 6.6] | 3.8 [-1.3, 7.3] | -6.5 [-11.8, -0.7] |
| TEST | T3 = S_mid | 12.4 [8.5, 16.4] | 12.4 [5.7, 16.4] | 11.1 [6.3, 12.7] | 12.4 / 4.4 | 30.8 / 31.7 | 3.1 [-7.5, 8.0] | 1.5 [-5.3, 6.3] | -3.6 [-16.7, 3.2] |

DEV to TEST, the chain's masks, rung B, T0, population 20 mL and above (DEV 37 items in 18 categories, TEST 24 items in 10 categories; rows cut from `results/s3deasy/checks/dev_tables.csv` and `results/s3deasy/test_score/tables.csv`):

| set | arm | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | minus C1 [95 %] | minus C2 [95 %] | minus R0 [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| DEV | T1 = S_mid, w 0.75 | 6.6 [3.5, 11.4] | 6.6 [3.3, 11.4] | 5.2 [2.6, 7.1] | 0.8 / 0.7 | 28.4 / 25.0 | -0.5 [-3.0, 1.3] | -1.1 [-3.2, 1.4] | -8.7 [-13.0, -3.6] |
| TEST | T1 = S_mid, w 0.75 | 9.2 [6.0, 14.6] | 9.2 [3.6, 14.4] | 7.4 [5.2, 14.6] | 0.7 / -1.7 | 17.0 / 25.0 | 1.2 [-6.1, 2.1] | -1.3 [-4.3, -0.1] | -6.4 [-15.2, 0.6] |
| DEV | T2 = S_hid | 7.2 [6.5, 10.7] | 6.8 [4.6, 10.7] | 7.2 [6.2, 9.8] | 0.8 / -5.3 | 22.8 / 24.3 | -0.0 [-5.5, 4.7] | -0.6 [-4.7, 5.7] | -8.1 [-13.2, -1.3] |
| TEST | T2 = S_hid | 11.1 [8.5, 21.2] | 3.1 [2.4, 4.1] | 11.1 [8.5, 21.2] | -2.2 / -10.7 | 21.7 / 31.2 | 3.0 [-4.1, 9.7] | 0.6 [-3.7, 7.9] | -4.6 [-13.2, 3.7] |
| DEV | T3 = S_mid | 11.0 [9.3, 13.4] | 11.0 [9.3, 12.9] | 7.5 [6.2, 12.6] | 9.4 / 4.7 | 26.1 / 23.6 | 3.9 [-1.8, 6.5] | 3.2 [-1.1, 7.5] | -4.3 [-8.9, 0.4] |
| TEST | T3 = S_mid | 10.2 [7.1, 15.5] | 10.2 [5.4, 15.5] | 9.1 [5.6, 11.5] | 9.1 / 1.7 | 21.3 / 23.3 | 2.1 [-7.9, 8.0] | -0.3 [-6.6, 6.3] | -5.5 [-16.5, 3.7] |

### 7.7 The planner's expectations, quoted and not graded

Quoted from the amendments as committed before any TEST fit; the worker does not grade them.

* A3 item 4: No T arm is better than the owner's blend over all TEST items by the statement of item 3. If SAM 3D helps anywhere it is in group I.
* A4 item 4: A3 item 4 stands: I expect no T arm to be better than the owner's blend on the 28 held-out objects. I further expect f alone to over-estimate and S_fuse alone to under-estimate on TEST as on DEV, and neither RO_f075 nor RO_fuse075 to be better than plane closing (C2). Quoted in the result, not graded by the worker.

### 7.8 Limits

* Second TEST event (SAM 3D arms): 28 objects in 11 categories, one object per scene; the intervals are category-clustered with 11 clusters (group I 5, group II 6), so they are wide and the groups are descriptive.
* The scans are simulated (the same simulator as DEV), and SAM 3D sees rendered images, not photographs; the lidar_v3b sensor is the simulator's nominal lidar capture.
* These 28 TEST objects are used a second time: the first event (`docs/VOL_DIAL.md` A7) scored the geometric arms on them and its per-item file is the source of C1, C2, R0 and of the truth; A3 was written after that event's results were known, with the arms fixed from DEV only. This section is therefore not the registered held-out result and is labelled apart from it.
* The SAM 3D meshes of both sensors come from the iphone_v2 pointmap (the views and meshes are built once from the iphone_v2 scans, A3.w 3); the sensor columns of the S arms differ through the stock captures (the plane, the item points, the extent matching and the S_hid alignment of each sensor's scan), not through the mesh.
* The cell-list defect and its repair (section 7.1 and the planner's note of 2026-12-06): the 56 lidar_v3b stock cells of stage 2b had been run on the iphone_v2 scans, the identity check caught it before any fit, the cells were re-run with the unchanged harness and all 112 cells then reproduced the first event's volumes. Nothing of A3, A3.w, A4 or A4.w changed.
* The stage-3 worker printed, before the scoring, the first lines of the first event's per-item file (the true volumes of two TEST items) and the head of the mesh-check report (the un-scaled SAM 3D volumes of five views of one TEST item); disclosed in the planner's note of 2026-12-06 in section A. No arm uses an un-scaled mesh volume, nothing was built on either print, and the stage-3b worker that scored the event had seen neither.
* The DEV in-sample score of T1 is the minimum over 16 configurations on the same items; it is not evidence for the TEST event (section 4). The three T arms and the four read-outs are not corrected for multiplicity; the statement of A3 item 3 is per arm.
* The 20 mL and above populations, the chain's-mask contexts and the groups are read-outs; only (GT masks, all items) decides the statement.

### 7.9 Number check

`tools.s3deasy_numcheck --from '^## 7\.'` checks this section against the committed files it names (the same engine as section 6): every decimal of a paragraph, list item or table row must be a cell of a named file within rounding, every `x [lo, hi]` the point and the two ends of one row, every table row one row of a named file, and the integer claims of `results/s3deasy/numcheck_claims_stage3b.json` must be computed from the files. Its output is `results/s3deasy/numcheck_stage3b.json`.

### 7.10 Independent re-derivation of the second TEST event

Note of 2026-12-06 17:18 CST, written by a documentation worker from the independent report, with the planner's reading. Nothing above this note is changed; every registered statement stays as registered. Sources: `results/s3deasy/indep_test/indep_report.md`, `verdict.json`, `mutation_check.json`, `tests_summary.json`, `statements.csv`, `item3_intervals.csv`, `reading_table.csv` and `seed_summary.csv` (all under `results/s3deasy/indep_test/`).

**What was compared.** A second implementation (`pipeline/tools/s3deasy_test_indep.py`), written from the registered text without opening the scorer, re-derived this event from `results/s3deasy/test_rows.csv` (the S-arm volumes, no truth) and the first event's per-item file. It compared 22601 numbers and checks: arms and point statistics (9874), every interval end at the registered seed (5232), the six statements and the intervals of item 3 (54), counts and gates (698), every number of this section 7 as it stood before this note (6687) and the order of events (56). It found 0 disagreements. Its 48 tests pass and 78 of 78 deliberate defects are caught (49 in copies of the tool, 29 in copies of the data). It also computed the exact bootstrap distribution (all multisets of the drawn categories: 352 716 for 11 categories) and 500 other seeds of B = 10 000.

**The six statements.** All six read "does not hold", as in 7.2, and at none of the 500 other seeds does any of them hold. The exact bootstrap probability that T_k - C1 is at or above 0 is 0.38893 (T1), 0.64571 (T2) and 0.80508 (T3) with GT masks, and 0.41749 (T1), 0.74800 (T2) and 0.63297 (T3) with the chain's masks; a statement would hold if that probability were below 0.025.

**The six intervals that the planner's reading below relies on** (item 3 of the report), each with the exact probability of the side that includes 0, the share of the 500 seeds at which the interval excludes 0, and the report's class:
* T1 - R0, GT masks, all items: -8.3 [-16.3, -0.4]; 0.02309; 89.6 %; edge.
* T1 - R0, chain's masks, all items: -6.5 [-15.8, -0.5]; 0.02229; 94.8 %; edge.
* T1 - C2, chain's masks, 20 mL and above: -1.3 [-4.3, -0.1]; 0.02367; 82.4 %; edge.
* group I, GT masks, 20 mL and above, T1 - C1: -5.0 [-8.6, -0.1]; 0.01562; 100.0 %; robust.
* group II, chain's masks, all items, T1 - C2: -2.6 [-3.5, -0.2]; 0.01545; 100.0 %; robust.
* group I, GT masks, all items, C1 - C2: 3.2 [0.2, 4.0]; 0.01280; 100.0 %; robust.

At B = infinity an interval excludes 0 if and only if that probability is below 0.025.

**The planner's reading.** (i) The advantage of T1 over the shipped gate (R0) is on the edge by the report's class: both intervals that exclude 0 (all items; GT masks and the chain's masks) have 0.02309 and 0.02229 on the other side. Over plane closing (C2) the one all-groups interval that excludes 0 (the chain's masks, 20 mL and above) is also on the edge (0.02367 on the other side); the other three all-groups contexts of T1 - C2 include 0. The three robust intervals are group readings on 4 to 6 categories, which 7.4 calls descriptive; among them T1 - C2 for group II with the chain's masks is robust (-2.6 [-3.5, -0.2]; 0.01545 on the other side). (ii) The first event's own comparison of the owner's blend with the shipped gate, C1 - R0 over all items, which 7.3 carries as the column "minus R0" of its C1 rows, sits at the boundary of the exact bootstrap: the exact probability that the difference is at or above 0 is 0.02513 with GT masks and 0.02501 with the chain's masks, against the tail of 0.025. The point estimates stand (-6.8 and -6.7). The registered interval includes 0 with GT masks (upper end +0.066) and excludes it with the chain's masks (upper end -0.146); at B = infinity neither excludes 0 (upper ends +0.0031 and +0.0222), and another seed excludes 0 at 47.0 % and 48.4 % of the 500 seeds. The registered verdicts of the first event stay as registered. `docs/VOL_DIAL.md` (5.3, 5.4, 5.8 and 5.8a) already states this, from the first event's own independent check; the check of the second event reproduces it. (iii) The first decimal of a printed interval end is not stable under another seed: of the 912 interval ends that this section prints, 373 (41 %) print the same first decimal at every one of the 500 seeds and 185 (20 %) at fewer than half of them (mean share 0.78); the Monte-Carlo standard deviation of an end is 0.028 points at the median and 1.35 at most. The point estimates do not depend on the seed.

**Not covered.** The check starts from the committed rows (`test_rows.csv` and the first event's per-item file); the fits and stock captures behind them were not re-run. The layout of the committed tables and the wording of the six statement lines were taken from the committed files, not derived from the registered text. This note is outside the number check of 7.9, which names the scorer's files; its own numbers are checked by `pipeline/tools/doc_notes_indep_check.py` (output in `results/s3deasy/indep_notes_check/`).
