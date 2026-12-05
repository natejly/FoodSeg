# VOL_DIAL: dialling in the volume of single easy foods (track MAIN/voldial)

Status: 2026-12-04 / 05, stage A of the track (declaration and harness; no EASY-single volume has been read, run or scored). **Section 0 is committed before the harness touches any EASY-single scan and is not edited afterwards; changes are dated amendments in section A.** Section 1 (the stage-A record: what was built, the identity gate, the answer on the "16-view space carving" reference, what is left) is written after the harness exists. Plates only (owner's rule): every item here sits alone on a plate. Simulated scans only. Development data only: nothing of the sealed sets is touched, and the scenes of the new sealed set (ids s996000 to s997999) are never built, run or read (the cell builder and the runner refuse them in code, 0.2).

## 0. Declared before any EASY-single volume was read

### 0.1 Goal, target, reference, and the first-principles note

The owner's words (2026-12-04): "Let's just use the easy set of singular foods for now and dial in the volume estimation." The working set is **EASY-single**: easily identifiable single foods (fruit, vegetables, egg, bread and the like), each alone on a plate, rendered by track MAIN/mf3d (scene ids s998000 to s998299 are reserved for it; hand-off `/home/nate/data/foodseg_main/mf3d/STATUS.md`). This track did not read any of it when this section was written.

**Target.** Median per-item volume error (APE) of 5 % or less on EASY-single (stretch 3 %), signed median within +-2 %, under both sensor models, confirmed once on the TEST objects and checked on the real scans. **Reference point** (not a like-for-like comparison): a comparable system for single isolated items reports about 1 to 3 % on real food (`docs/VOLE_MVS.md` sections 1 and 2: the paper's Table 4 as transcribed there, MAPE 1.22 % and median 0.95 % on 21 Foodkit items; the owner's note of 2026-12-04 22:30 CST in `/home/nate/Thesis/COORDINATION.md` gives 2.22 % MAPE; the two sources disagree and neither was checked against the paper here; dense 360 degree orbits of one isolated item, no plate). This project's own numbers on plated, multi-item scenes are far above that (`docs/SURFACE_BIAS.md` section 2, `docs/LOW_RING.md` section 1.1), so the question of this track is how much of the gap is the estimator's constants and how much is capture, masks and poses.

**The planner's first-principles note, stated here as hypotheses to be checked and not as facts.** For a compact item of radius r a residual surface offset of d mm changes the volume by about 3 d / r (about 9 % per mm for an apple-sized item, 15 % per mm for a kiwi-sized one, 30 % per mm for a berry). With cameras all round at elevation 40 degrees an ideal carve leaves under a sphere on a plate about 1 % of unseen air (4 % at 60 degrees, 25 % top-down). So on single compact foods the task is a sub-millimetre EFFECTIVE surface offset, and the knobs that matter are the ones that move the effective surface: carve margin and votes, the shell model, the cap statistic, the hidden-volume subtraction, the support height, mask edges and the pose residual. Checks in 0.9.

### 0.2 Data, discipline, populations

* **Set and split.** EASY-single objects with the DEV / TEST split of the OBJECTS and the food category of each object exactly as MAIN/mf3d's hand-off gives them (this track never re-draws a split and never changes a category label). Every look, every fit and every choice of this track uses DEV objects only. TEST objects are scored ONCE, at the end, by a later stage, with the frozen choice (0.7). In code: `eval.voldial_cells` writes TEST cells only when it is given a committed frozen-choice file (`--allow-test FROZEN.json`; the knob sets of the cells must be exactly those of the file; its sha256 is stored in every TEST cell row), `eval.voldial_run` refuses a TEST cell without that file, and `eval.voldial_score` refuses TEST rows without it.
* **Captures** (simulated, the scene of a capture is the same object and plate, only the camera path differs): **T0** = the stock capture (24 frames, the v1 orbit: ring at 35 to 65 degrees plus a near-overhead pass); **T2** = T0 plus 8 low frames at elevation 20 degrees (32 frames, `docs/LOW_RING.md` 0.3); **T6** = 64 frames of complete coverage (rings at elevation 15, 30, 50 and 70 degrees plus a near-overhead pass, full 360 degrees azimuth, 14 / 14 / 14 / 12 / 10 frames, stock frames not included, `docs/LOW_RING.md` amendment of 2026-12-03 evening (a)). The frame counts and ring parameters used are those MAIN/mf3d reports; a difference is listed in section 1 when the hand-off is read.
* **Sensors.** `iphone_v2` ("ip") and `lidar_v3b` nominal ("v3b"), both as simulated by the generator (`docs/LIDAR_SIM_V3.md`).
* **Rungs** (as `eval.volseg_run` and `docs/SURFACE_BIAS.md` 0.1): **B** = the scan's exported poses with the shipped in-run pose refinement and the scan's own depth (the shipped sensing); **P** = ground-truth poses (pose refinement off); **NP** = ground-truth poses and noise-free depth (`gt/depth_clean`, carving forced). P and NP take their ground-truth poses from the generator spec of the scan (`eval.lowring_run.install_spec_gt`, with its per-scan gate against the harness reconstruction), which is exact for any frame list; a scan without a spec, or whose gate fails, gives an error cell and is listed (never silently skipped). B is the rung of every selection; P and NP are read-outs that separate the pose and the depth-noise contributions.
* **Mask sources.** **GT** = the ground-truth instance masks with the oracle names (the tuning source: it isolates the geometry; `eval.volseg_run` masks "gt"). **SAM** = the chain's own SAM 3 masks (the honest number; rung B only; run for the baseline and for the final choice, never used to tune): the "single food item" SAM 3 dump of the scan replayed through `run_meal` as the frozen arms replay it (`eval.volseg_run` masks "sam", arm C1: covote linker, merge none; the same source and code path as `docs/LOW_RING.md` 0.8), or, where the frozen arms' saved masks of the same scan exist (`eval.frozen_run.keep_masks` layout), those masks. A SAM item is matched to the ground-truth item by the lifted points (`rm_match.match_scene`); items not found are counted (item recall) and are not in the error tables.
* **Population of every table** ("scored items"): the item rows with `scored` (exactly one ground-truth owner and a true volume above 1 mL, `corrfit_run.build_rows`) and `n_gt` = 1 and a finite stock volume. Unscored and dropped rows stay in the rows file and are counted next to every table. Error cells are listed with their reason, never imputed; if more than 2 % of the cells of any capture x sensor x rung x mask-source group are error cells, the analysis of that group stops and the planner is told (no tuning on a population with unexplained holes).
* **Categories** are the clusters of every interval and the folds of every leave-one-category-out fit (the category label as supplied; a category with a single DEV object is still a cluster).
* **Forbidden scenes.** Scene ids s996000 to s997999 (the new sealed set of track MAIN/seal2) are refused by `eval.voldial_cells`, `eval.voldial_run` and `eval.voldial_collect`.

### 0.3 Cells, rows, knob sets

* **A cell** = one scan x rung x mask source x knob set (+ the cell's `budget` flag). Per cell the harness makes the same calls as `eval.szp_run` (entry `meal`: `eval.volseg_run.run_one`; learned correction off; the run's `volume = auto` is the stock gate): run 1 = `auto`; run 2 = `volume = carve` forced, made when the stock gate chose plane closing; the plane-closing volume with the underside correction is captured in every run (`eval.corrfit_dual_run.install_plane_capture`) together with the item's median and mean height above the support (`eval.szp_run.captures`). **Three volumes per item**: **stock** (the gate's choice), **carve** (forced carve; the stock volume on gate-on scans), **plane** (plane closing with the underside correction), exactly the definitions of `docs/SIZE_POLICY.md` 0.2.
* **Component budget** (when the cell's budget flag is on and the scan has `gt/points.npz` and `gt.json`): the exact decomposition of `docs/SURFACE_BIAS.md` 0.2 (`eval.surfbias_run.score_scene` with `eval.surfbias_budget`): V_final - V_true = support + top + side + bottom_vis + hidden + neighbour + far + deep + shell + mesh_closing + hidden_model + residual, per item, in mL, checked per item to 1e-6 mL. It is made for run 1 (the stock-gate volume) and, when run 2 exists, for run 2 (the forced-carve volume). On gate-on scans the stock budget is the carve budget. Components in the tables are in % of the item's true volume and as an **equivalent offset in mm**: d = 10 x component (mL) / A (cm2) with A the surface area of the item's true solid (`area_cm2` of the budget row), i.e. the uniform normal offset that would produce that volume.
* **Knob set** = a named dict of run-time overrides of the shipped constants, resolved to the full set of settings (stock values filled in) and hashed (`eval.voldial_knobs`; sha1 of the canonical JSON of the resolved settings, 12 hex digits). Every row carries `knob_name`, the resolved settings and `knob_hash`; two names that resolve to the same settings have the same hash. The stock knob set resolves to `{refine_order: "source", hidden_scale: 1.0, shell_scale: 1.0, margin_k: 1.0, margin_floor_mm: 1.0, vote_frac: 0.05}` and is run WITHOUT any override (no wrapper, no extra keyword), so that the stock cell is the unmodified shipped call (identity gate, 0.8).
* **How each constant is reached at run time (no file of `pipeline/foodscan/` is edited or added; the pipeline fingerprint is unchanged):**

| knob | stock | shipped constant (where) | override |
|---|---|---|---|
| `shell_scale` (F4) | 1.0 | `carve_shell_model_ml(..., scale)`, the derived shell model (`volume.py:764-788`; the `run_meal.run` keyword `carve_shell_model_scale`, default 1.0) | keyword `carve_shell_model_scale` |
| `margin_k` (F5) | 1.0 | `CARVE_MARGIN_K` (`volume.py:547`): margin = max(floor, k x sigma_hat) | keyword `carve_margin_k` |
| `margin_floor_mm` (F5, kept at 1.0) | 1.0 | `CARVE_MARGIN_FLOOR` = 0.001 m (`volume.py:548`) | keyword `carve_margin_floor_mm` |
| `vote_frac` (F5) | 0.05 | `CARVE_VOTE_FRAC` (`volume.py:549`): min_votes = max(2, ceil(frac x n_views)) | the module global `foodscan.volume.CARVE_VOTE_FRAC` (read at call time by `carve_item_volume`; as `eval.lowring_run.install_vote_frac`) and the same name in `foodscan.partition` (read only by the opt-in `partition="nearest"`, patched for consistency), restored after the cell |
| `hidden_scale` (F3) | 1.0 | the `frac` hidden-volume subtraction `hull_excess.excess_ml` (phi = 1.19 mm with all views, `hull_excess_model.json`) | a wrapper on `foodscan.hull_excess.excess_ml` (looked up at call time inside `run_meal`) that returns clip(scale x x, 0, 0.5 x carved), x being the shipped subtraction in mL; scale 0 returns 0 |
| `refine_order` (F6) | "source" | the pose refinement runs with the masks of the items before fusion (object rule, `support_local`; the order of every GTM arm and of the supplied-mask entry points) or before any mask exists (depth-only accept rule, `support_local` skipped; the order of the live automatic chain, `docs/REAL_MASKS.md` 0) | "masks_first" = no override; "automatic" = keywords `support_local = False` and `pose_refine_kw = {raw: True, stride: 2, win: 5, w_sil: 0.0, rule: "depth"}` (exactly `eval.rmask_dev` "live"; it equals the maskless branch of `run_meal`); "source" = the native order of the mask source: GT masks and the real stored masks are given up front (masks first), the SAM replay is the live order (automatic); "other" = the opposite of "source". Not applicable at P and NP (no refinement) |

  **A consequence stated now.** On GT masks the stock cell is already the masks-first order (every GTM arm and every earlier rung-B study did it), so the family F6 on GT masks tests the automatic order; on SAM masks the stock cell is the automatic order and F6 tests masks first (`docs/FAMILY_M.md`). F6 is tuned on GT masks and read on SAM masks.
* **F7 and F8 are not run-time overrides** (0.6): F7 is new code, built only if the trigger of 0.6 fires; F8 is a read-out.
* **Rows.** One row per cell and item: identification (scene, item, capture, sensor, rung, mask source, knob name and hash, split, object, category), truth (`true_vol_ml`, `n_gt`, `scored`), the three volumes, the stock gate's decision and its sigma_hat and margin, the carve terms (`carve_raw_ml`, `carve_model_ml`, `hidden_ml`), the item's footprint, heights, the budget (flattened) and the harness commit. The cell JSON also keeps the pose-refinement record and the run seconds.
* **Bit-reproducibility.** One BLAS / OpenMP thread (`OMP_NUM_THREADS = MKL_NUM_THREADS = OPENBLAS_NUM_THREADS = 1`, set before numpy is imported: `docs/SURFACE_BIAS.md` section 8). Jobs run from a committed state deployed with `git archive` (never from a dirty tree).

### 0.4 Metrics and intervals

* Per item: APE = 100 |V - V_true| / V_true, signed error = 100 (V - V_true) / V_true, on the unfloored volumes (the published convention). Per group: **median APE, mean APE, 90th percentile of APE** (numpy linear interpolation), **signed median**, n items, n scenes, n categories.
* **Intervals: 95 % percentile bootstrap, B = 10 000, seeded** (numpy `default_rng(20261206)`), with the **food category as the cluster** (categories resampled with replacement, all their items with them). The draws are generated once per set of categories and the SAME draws are used for every configuration, every sensor and every statistic of a replicate, so that differences are paired. A difference is read from the paired replicates. Intervals shown for the medians and for the paired differences.
* **Size bands** by TRUE volume, in mL, closed on the left: [0, 10), [10, 20), [20, 40), [40, 80), [80, 160), [160, infinity) (the bands of `docs/SIZE_POLICY.md` A1, with the last one split at 160 mL because single foods reach larger volumes).
* **Component budget summaries** per capture x sensor x rung x mask source: for every component the median [interval] in % of V_true and as an equivalent offset in mm, the median absolute value, and the **share of the mean square error** it carries: share_k = sum_i c_ik e_i / sum_i e_i^2, with c_ik the component in % of V_true and e_i the signed error in %; the shares sum to 1 exactly (the components sum to e_i) and a negative share means the component compensates the others.

### 0.5 Round 1: measurement only, nothing changed

For every capture (T0, T2, T6) x sensor (ip, v3b) x rung (B, P, NP) of the DEV objects with GT masks, plus the SAM-mask cells (rung B, the same captures and sensors), all with the stock knob set and the budget flag on: **the three volumes and the component budget per item**; the summary by capture, by size band and by category (0.4). Its purpose is to say **which components carry the error on single foods** and which knob families that points to. Nothing is changed, fitted or tuned in round 1. Reported without a rule: the stock gate's path by capture; the paired contrast of the three estimators; T0 against T2 against T6 on the same objects (F1 read at stock); the equivalent offsets against the size of the item; the item recall of the SAM masks.

The planner reads back (hand-off): the baseline table (median, mean, p90 APE, signed median, with intervals) and the component budget by capture, sensor, rung and size band; the components ranked by their share of the mean square error and by their median absolute equivalent offset; the table that maps the leading components to knob families (support: none of F1-F8, a new family would be needed; top, shell: F4, F5; side: F5, F7; hidden and hidden_model: F1, F3, F7; far and deep: F5, F7; B minus P and P minus NP gaps: F6 and the pose / depth side, not tunable here).

**Trigger for F7 (mechanical, fixed now).** F7 is built only if, in round 1 (GT masks, rung B, T2 or T6, either sensor), the median of |side| or the median of |hidden + hidden_model| over the scored items is at least 1.0 % of V_true. Otherwise it is not built and the planner is told; the planner can still add it by a dated amendment.

### 0.6 Round 2: knobs, on DEV objects, one family at a time and then combined

Cells of round 2: DEV objects, GT masks, rung B, captures T2 and T6 (T0 only through F1 at stock), both sensors, budget flag off for the grid runs (on for the shortlist of 2b). Every fitted constant is evaluated leave-one-category-out (0.7). The families, with the grids exactly as declared by the planner:

* **F1 capture**: T0 / T2 / T6, a different scan, not a knob; read at stock, paired by object.
* **F2 estimator**: stock gate / forced carve / plane closing / the size rule of MAIN/sizepolicy when it exists (its frozen policy with its published parameters; no row of this track enters its fit; a leave-one-category-out refit of the same policy form on the DEV objects is shown as a labelled variant). No run is needed: every row carries the three volumes.
* **F3 scale of the hidden-volume subtraction** in {0, 0.5, 1 (stock), 1.5}.
* **F4 scale of the shell model** in {0, 0.5, 1 (stock), 1.5, 2}.
* **F5 carve margin factor** in {1.0 (stock), 0.75, 0.5} with the 1 mm floor kept, **vote fraction** in {0.05 (stock), 0.10}: one family, the full 3 x 2 grid (5 non-stock knob sets). Observed while building the harness and not changed here: min_votes = max(2, ceil(frac x n_views)) is 2 / 2 / 4 at 24 / 32 / 64 frames for 0.05 and 3 / 4 / 7 for 0.10, so the declared grid only raises the vote threshold; `docs/LOW_RING.md` (amendment (ii)) tested the other direction (frac 0, min_votes 2) for T6. The harness accepts any `vote_frac`; adding the level 0 needs a dated amendment.
* **F6 pose-refinement order**: shipped / masks first, with the meaning stated in 0.3 (one non-stock level per mask source).
* **F7 (new code, `pipeline/eval` only, built only if the trigger of 0.5 fires)**: silhouette carving from the RGB masks added to the depth carve: a candidate voxel is removed if it projects outside the item's mask, dilated by d pixels, in at least m of the views in which it lies inside the image; d in {2, 4, 8} pixels at full RGB width, m in {1, 2, 3}. (`foodscan` already has an opt-in `mask_carve` (`mask_evidence`) with a different rule: a vote per view from pixels outside the dilated union of all food masks that also have a depth return; F7 is the plain silhouette rule and does not use `mask_carve`.)
* **F8 (read-out only)**: a closed-mesh volume of the fused surface next to the voxel volume (the item's fused TSDF surface closed with the support plane, divergence theorem), never used for a selection.
* Further families may be added by the planner after round 1 through a dated amendment before they are run.

**Stage 2a** runs every single-family knob set of F3, F4, F5, F6 (13 non-stock knob sets plus stock) and scores F2 on the stock rows. **Stage 2b (mechanical, fixed now).** For each capture X in {T2, T6}, take each of F3, F4, F5, F6 and F2 whose best level (by the selection rule of 0.7 applied to that family alone, in-sample) beats stock by more than the tolerance of 0.3 points of the score S_X; every non-empty subset of the kept knob families (F3, F4, F5, F6), each at its best level, is a combined knob set (at most 15 per capture; F2, if kept, is applied to the rows of every knob set without a run); the combined knob sets are run (GT masks, rung B, budget flag on). The shortlist (the first 5 candidates of the selection rule, re-applied after each rejection) is also run at rungs P and NP and labelled **FIX** or **COMPENSATION** by the rule of `docs/SURFACE_BIAS.md` 0.4 (a FIX improves the paired per-item APE with the interval excluding 0 at two of B, P, NP and is not significantly worse at the third; one that helps only at B is a COMPENSATION), reported, not used for selection.

### 0.7 Selection of the final configuration (by a later stage), guards, TEST

* **Configuration** = (estimator of F2, knob set). **Score** S_X for the capture X in {T2, T6}, separately: the WORSE (larger) of the two sensors' median APE (rung B, GT masks, scored items of capture X), evaluated leave-one-category-out as follows. For every held-out category c: the selection rule below is applied to the other categories (the in-sample score of every candidate configuration on those categories), the winner is applied to the items of c, and all held-out items are pooled: the pooled median per sensor, the worse of the two sensors, is the **LOCO score of the procedure**. The configuration frozen at the end is the winner of the same rule on all DEV categories.
* **Rule.** Among the configurations within 0.3 points of the best in-sample score, the one that changes the fewest constants (each non-stock knob value counts one, an estimator other than stock counts one, the fitted parameters of a refitted size rule count one each); ties: the smaller sum of the relative distances |level - stock| / stock over the non-stock knobs (refine_order "other" counts 1); remaining ties: the order of the plan file (F2, F3, F4, F5, F6; within a family the level closer to stock). Candidates are examined in this order.
* **Guards.** G1 and G2 are evaluated inside the rule (on the training categories of each fold, a candidate that fails them is skipped), on the pooled leave-one-category-out predictions, and on all DEV items for the configuration to be frozen. G1: the signed median within +-2 % under both sensors. G2: no category whose median APE was below 10 % at stock (same capture and sensor) may end above 15 %. G3: each of the four real item-scan cells (`eval.szp_real` / `eval.corrfit_dual_real`; two weighed real scans, kiwi 90.5 mL and sweet potato 252 mL, truth = mass over handbook density, not a measured volume) not worse than stock by more than 2 points of APE against the weighed truth (the harness runs the real cells under the configuration, `eval.voldial_run real`). A candidate that fails G1, G2 or G3 is rejected and the next candidate of the rule is examined (at most 5 are examined; if all fail the stage stops and reports). G4 (a label, not a rejection): on the validation plates (GT masks, T2, `iphone_v2`, the 95 plates of `docs/VAL_CAPTURE.md`, run under the configuration) the median APE must not be worse than stock by more than 1.0 point, otherwise the configuration is declared **"single-food mode only"** and reported as such.
* **TEST, once.** The frozen configurations (one per capture) are written to `results/voldial/frozen.json` and committed BEFORE any TEST cell is built. One scoring event on the TEST objects: stock and frozen configuration, GT and SAM masks, rung B (and P, NP as read-outs), both sensors, T0 / T2 / T6 for stock and the frozen capture(s) for the frozen configuration; median APE, signed median, p90, mean with category-clustered intervals; the target of 0.1 is "met" when the point estimate of the median is at most 5 % and the signed median within +-2 % under both sensors ("met with confidence" when the upper end of the interval is also at most 5 %). Nothing is chosen after it.

### 0.8 Identity gate of the harness (stage A, on existing scans of another set)

With every knob at its stock value the harness must reproduce, per item, the published volumes of MAIN/sizepolicy's rows (`/home/nate/data/foodseg_main/sizepolicy/collect/ACD_items.csv`: `geom_vol_ml`, `dual_v_carve`, `dual_v_plane`; the gate path and the true volume are compared too) within 1e-6 mL on a few validation plates and older development plates (rung B, GT masks, T0 and T2); at rungs P and NP and for the component budget it must reproduce `results/lowring/dev/items.csv` on the same older plates; the four real cells must reproduce `results/corrfit_real/real_cells.csv`. A knob set that differs from stock must move the volume in the expected direction on those few scans (a sanity print, not tabulated, nothing tuned on it). PASS = every compared item within 1e-6 mL; within 0.1 % = PASS with drift noted; anything else = STOP and report. The gate is run before any EASY-single scan is built into a cell.

### 0.9 Hypotheses (each can fail; graded in the round-1 report)

H1 (offset law): the signed error in % of V_true falls like 3 d* / r_eq with a size-independent effective offset d* (r_eq = radius of the sphere of the true volume), tested per capture x sensor x rung by the through-origin regression of the signed error on 3 / r_eq (slope d*, category-clustered interval) against the through-origin regression on 1 (a size-independent percentage bias); the log-log slope of |V - V_true| on V_true (2/3 for a fixed layer, 1 for a percentage bias; `docs/SIZE_POLICY.md` 0.1 saw about 0.5 on plates). The offset the target allows is d_req = 0.05 r_eq / 3 (0.5 mm at r_eq = 30 mm). H2 (coverage): the hidden + far group at rung NP falls from T0 to T2 and T6 (`docs/LOW_RING.md` 1.2 saw 9.6 % to about 4 to 5 % on plates). H3 (pose cost of long scans): at rung B the long scan T6 is not better than T2 although it is at P (`docs/LOW_RING.md` 1.1: T6 at B was worse than T0 on plates because of the simulated per-frame pose drift; the other session's entries of 2026-12-04 18:54 and 21:47 CST in `/home/nate/Thesis/COORDINATION.md` (PAR/posereal, `docs/POSE_REALISTIC.md` on branch par-tracks) report that this loss is gone under a pose model matched to the real scans), so the B minus P gap is read by capture. H4 (what carries the error on single foods): at rung NP the largest shares of the mean square error are hidden and shell (as on plates, `docs/SURFACE_BIAS.md` section 2), at rung B the surface and far groups.

### 0.10 Looks already taken, limits, status of every tuned constant

Looks already taken before this declaration: the plated-scene studies listed above (DEV-40, the 21 older plates, the sealed set by an exploratory note, nightgen scenes) and the four real cells (which already enter guard G3); EASY-single: none by this track. **Limits**: simulated scans of assets that development has used (MetaFood3D meshes and open assets, the DEV / TEST split is of objects, not of assets' sources); two sensor models; GT-mask tuning; real evidence is four item-scan cells of two scans with handbook-density truth. **Status of tuned constants: a constant tuned here is a simulator-fitted constant until the real weighed session confirms it** (`docs/REAL_SESSION.md`); a rule that survives is a candidate for the next frozen configuration, not a result about real food.

## 1. Stage A record (written 2026-12-05 by the stage-A worker; every number comes from `results/voldial/gate/` or from the collected gate rows `/home/nate/data/foodseg_main/voldial/collect/`, files produced by the jobs; the hand-off for round 1 is `/home/nate/data/foodseg_main/voldial/STATUS.md`)

**1.1 Commits and the code that ran.** Section 0: `d6af21e8`. Harness: `546c405e` (knob sets, cells file and builder, runner, collector, identity gate, `vd_` scripts, gate lists; the batches `gate_a`, `gate_b` and the real cells ran from `$S/voldial/code_546c405e`), `545fbc77` (scorer and statistics, saved-mask cells, corrected lists; `gate_a2`, the first `gate_c` and the verify job ran from `$S/voldial/code_545fbc77`), `58367b11` (T6 and SAM-replay gate cells; `gate_d`, the first `gate_e`; `$S/voldial/code_58367b11`), `366a050b` (the fixes of the independent review and amendment A2; `gate_c2`, `gate_e2`; `$S/voldial/code_366a050b`), and the commits listed in the hand-off file. `python -m eval.frozen_config verify results/confirm/sealed/SEAL.json` on the deployment of `545fbc77` printed "seal verified (810 files)" (`results/voldial/gate/seal_verify_545fbc77.txt`), so the volume code that ran is byte-identical to the sealed run's (the later commits add only `voldial_*`, `vd_*` and docs). Nothing under `pipeline/foodscan/` was edited or added, no file of `SEAL.json` was touched (`scripts/famm_seal_check.py` before every commit). All jobs: CPU only, Slurm prefix `vd_`, no GPU; no EASY-single scan and nothing of the new sealed set was opened, run or read.

**1.2 What the harness varies today** (all through run-time overrides; `eval.voldial_knobs`, section 0.3 has the table with the constants and keywords).

| family | works today | how | check |
|---|---|---|---|
| F1 capture | yes | a different scan (the cells file), no override | the cells builder; the T6 capture (64 frames) of four older plates passes the identity gate at B, P and NP (1.3) |
| F2 estimator | yes, no run | every row carries the stock, forced-carve and plane-closing volume; `eval.voldial_score` ranks (estimator, knob set) pairs, the size rule through `--size-rule` (published parameters) | identity gate (all three volumes) |
| F3 hidden scale | yes | wrapper on `foodscan.hull_excess.excess_ml` | the change of the carved item volume equals (scale - 1) x hidden_model item by item to 6e-14 mL |
| F4 shell scale | yes | keyword `carve_shell_model_scale` | direction (1.5) |
| F5 margin factor, floor, vote fraction | yes | keywords `carve_margin_k`, `carve_margin_floor_mm`; module global `CARVE_VOTE_FRAC` (restored after the cell) | direction (1.5) |
| F6 refinement order | yes for GT masks and the real stored masks (both orders), yes for the SAM source through saved masks (`samdir`, both orders); masks first on the SAM-replay entry is not available | keywords `support_local` False and the maskless `pose_refine_kw` = automatic order; masks first = masks supplied up front | the automatic order on the SAM source reproduces the frozen arms bit for bit (1.3) |
| F7 silhouette carving | not built (trigger of 0.5 decides) | | |
| F8 closed-mesh read-out | not built | | |

**1.3 Identity gate (section 0.8; PASS = every compared item within 1e-6 mL).** Eight older development plates (four gate-path combinations at T0 and T2), four of them also at T6, eight validation plates (4 carve path, 4 plane path), the four real cells, all `iphone_v2`, GT masks except the SAM-source rows; `scripts/voldial_gate_report.sh` fetches, collects and compares, and fails when a budget does not close or a budget row does not carry its own item's volume. Batches used for the result: `gate_a2` (48 cells, forced second runs), `gate_b` (40 cells), `gate_c2` (16), `gate_d` (12), `gate_e2` (8) and the 4 real runs: 0 error cells. Per item: `n_items` of the collected rows, budget rows, closure and volume-consistency failures: 156 / 156 / 0 / 0 (a2), 136 / 136 / 0 / 0 (b), 60 / 52 / 0 / 0 (c2), 39 / 39 / 0 / 0 (d), 29 / 26 / 0 / 0 (e2).

| comparison | reference | items compared | largest difference | result |
|---|---|---|---|---|
| stock gate, forced carve, plane closing, true volume, gate path, refinement mode, rung B, T0 and T2 | MAIN/sizepolicy's collected rows (`ACD_items.csv`) | 84 of 84 published items of 24 plates | stock 0.0, forced carve 0.0, plane 2.8e-14, true volume 3.6e-15 mL; 0 gate-path and 0 refinement-mode mismatches | PASS (`identity_szp.json`) |
| the same cell run twice (13 items of rung B at T2: batch `gate_a2` with a forced second run on every cell, batch `gate_b` without) | each other | 26 rows | 0.0 mL | reproducible |
| volumes at rungs B, P, NP and every budget component (mL) and the path, T0 and T2 (8 plates) and the T6 capture of 4 plates (64 frames, spec-based GT poses at P and NP) | `results/lowring/dev/items.csv` (T0, T2 and T6 arms) | 195 of 195 (65 per rung) | volume 7.1e-12 mL; components: shell 7.2e-12, hidden_model 3.3e-13, side and bottom_vis 4.4e-16, hidden 2.2e-16, the others 0; 0 path mismatches | PASS (`identity_lowring.json`) |
| SAM source, saved masks: the masks of the frozen arms' automatic runs (`$S/famm/dev_auto`, BASE masks on the T0 scans, CAP masks on the T2 scans) given to run_meal with the automatic refinement order emulated | published `V_hat` of the arms BASE and CAP, `results/frozen/dev/rows_items.csv`, matched by (scene, pipeline item) | 52 of 52 found items of 8 plates x 2 captures | 0.0 mL (8 further items of the harness are orphans without a GT owner, not in that table); 52 budget rows, each with the ground-truth id of its own item (31 of them an item whose pipeline id is not the ground-truth id) | PASS (`identity_frozen.json`) |
| SAM source, replay entry (masks "sam": the existing "single food item" dumps `$S/lowring/sam_dump/T0` replayed, arm C1), T0, 8 plates | the published replay runs `$S/lowring/vol_sam/sam_T0/B/segbench/<scene>.json` (fetched by the script, not committed) | 29 of 29 items | 1.6e-12 mL; 26 budget rows | PASS (`identity_replay.json`) |
| the four real cells (stored SAM 3 masks, all frames, stock gate, forced carve, plane closing) | `results/corrfit_real/real_cells.csv` | 4 of 4 | 5.1e-13 mL | PASS (`identity_real.json`) |

**1.4 A mistake of the first gate batch, kept on record.** The first cell list sent the older-plate T0 cells to `$S/lowring/arms/T0/scans` (the low-ring T0 re-render) instead of the stock scans the published rows use (`$S/mf3dplate/pilot_v2/scans`, `$S/segbench/scans`): 18 cells were error cells (directory absent) and the 6 that ran differ from the published T0 rows by up to 5.4 mL, as a different scan should; the T2 cells of that batch already matched the published rows. The list was corrected (`545fbc77`), the batch re-run as `gate_a2` (which also repeats the T2 cells: the same cell on another worker agrees to 0.0 mL). No harness code changed because of it. Two more mistakes of stage A, found by the gate and by an independent review and fixed (A2 item 4 and the commit `366a050b`): (1) the SAM-replay entry did not create the directory `eval.volseg_run.run_one` writes its lift file into, so the first replay batch (`gate_e`) was 8 error cells; (2) budget rows were attached to items by ground-truth id, wrong for the SAM source (31 of 52 rows of the first SAM-source batch `gate_c` sat on another item of the same scene; the volumes were right and that batch was only compared on volumes). The fix, the collector check `budget_vs_run_volume_bad` and the re-runs `gate_c2` and `gate_e2` are in 1.3; the first batches `gate_c` and `gate_e` are superseded and not committed.

**1.5 Knob-direction sanity (printed, not tabulated, nothing tuned on it; `results/voldial/gate/directions.json`).** 13 items of 4 older plates at T2, rung B (5 on the carve path, 8 on the plane-closing path), stock against seven non-stock knob sets. F3 to F5 act only where carving is used: on the plane-path scans the STOCK volume does not move at all (the plane-closing volume has no hidden model, shell or margin), so for them they matter only through the forced-carve volume (F2 = carve); F6 moves both paths. On the forced-carve volume of all 13 items: hidden scale 0 raises it for 13 of 13 (median +3.0 mL), 1.5 lowers it for 13 of 13 (median -1.5 mL), and on the carve-path items the change equals (scale - 1) x hidden_model to 6e-14 mL; shell scale 0 lowers it for 12 of 13 (median -3.8 mL) and 2 raises it for 12 of 13 (+3.8 mL), the shell model adding volume here; vote fraction 0.10 raises the raw carved volume for 5 of 5 carve-path items (median +11.5 mL), and margin factor 0.5 lowers it for 5 of 5 (median -4.5 mL), as the rule says; refinement order "other" (automatic on GT masks) lowers the stock volume for 11 of 13 items (median -0.9 %), the sign `docs/REAL_MASKS.md` section 5 found for the live path. One thing to know for round 2: with margin factor 0.5 the NET forced-carve volume goes UP for 13 of 13 items (median +6.8 mL) although the raw carve goes down, because the derived shell model gives back more than the raw carve loses at that margin; the shell model is derived for the shipped margin, so F4 and F5 interact (the combined sets of stage 2b are the place to see it).

**1.6 What "the 16-view space carving baseline at 9 %" was** (`results/metafood3d/e2e/README.md` cites it as "README of `results/metafood3d`: 16-view space carving 9 -> pipeline orbit 24"). That README and the script behind it were deleted in the cleanup commit `28a5d322` (2026-12-01) and are recovered with `git show 28a5d322^:results/metafood3d/README.md` and `git show 28a5d322^:pipeline/eval/mf3d_views.py` (the script was added in `16748eb7`, 2026-10-16; the run is dated 2026-10-11 / 12; the same figure is quoted in `docs/progress_report_2026-10-17.md`, `docs/review_2026-10-14_synth_and_pipeline.md` and `docs/midterm/RESULTS.md`). It is the row "16 + overhead, space carving" of a ray-cast experiment on single real MetaFood3D meshes, not a pipeline result: 548 objects of at least 20 mL (of 637); each mesh is set on a table plane with no plate; virtual depth cameras 35 cm from the object centre (320 x 240 pixels, 60 degrees field of view), 16 cameras evenly spaced in azimuth on a 45 degree elevation ring plus one overhead camera (17 views), Gaussian depth noise of 1 mm along the ray, table pixels dropped as a perfect food mask, exact camera poses, no sensor model; the estimator is `foodscan.volume.carve_survivors` on a 2 mm voxel grid with a 2 mm margin and a single vote, a ray without a hit also carving, and with no shell model, no hidden-volume subtraction and no support estimation (the table is z = 0 exactly); truth = the nutrition sheet's volume (the mesh volume for watertight meshes). Quoted from that README: median APE 9.0 %, median signed error +8.1 %, mass MAPE 25.1 % against a density floor of 24.0 %; the same experiment gives 40.0 % for one overhead frame with plane closing and 27.6 / 19.3 / 13.6 / 9.0 % for carving with 2 / 4 / 8 / 16 ring cameras plus the overhead one; its purpose was the density floor, not volume dialling. A second figure from the end-to-end MetaFood3D run (`results/metafood3d/e2e/README.md`, "Anomaly 2", 126 watertight objects, rendered scans fused by the pipeline): carving the saved orbit depth frames with 2 mm voxels and a 4 mm margin has a median signed bias of +5.7 %. So the reference is a best-case simulation (exact poses and masks, no plate, 1 mm noise); its error is mostly a positive bias of +8.1 % (the margin shell and the volume a 45 degree orbit cannot see), and the 5 % target of this track is below it; the derived shell model and the hidden-volume subtraction of the shipped stage exist to remove exactly that bias, and the 9 % is not comparable with any plated-scan number.

**1.7 Where the brief, the docs and the code disagree.** (a) On GT masks the stock cell is already the masks-first order, so the planner's F6 "shipped / masks first" reads as "automatic order" there (0.3); the SAM source is the other way round. (b) The declared F5 vote grid {0.05, 0.10} only raises the vote threshold (2 / 2 / 4 votes at 24 / 32 / 64 frames for 0.05, 3 / 4 / 7 for 0.10), while `docs/LOW_RING.md` amendment (ii) tested frac 0 (2 votes) for T6; adding that level needs an amendment. (c) The reference system's figure is 1.22 % (median 0.95 %) in `docs/VOLE_MVS.md` section 2 (the paper's Table 4 as transcribed there) and 2.22 % in the owner's note of 2026-12-04 22:30 CST. (d) `results/metafood3d/e2e/README.md` points to a README that no longer exists in the tree (1.6). (e) "SAM-mask cells reuse the chain's masks from the frozen-arm runs when they exist": saved masks exist only for runs made with `keep_masks` (`$S/famm/dev_auto`, the validation and sealed family-M roots), not for the frozen dev runs themselves; no frozen-arm run of EASY-single exists yet and T6 is no frozen-arm capture, so the SAM cells of round 1 need a SAM 3 dump (GPU, `scripts/bouchet/vd_sam_dump.sbatch`, written, not run, not tested) unless MAIN/mf3d kept masks. (f) MAIN/sizepolicy's rows hold no budget and no P / NP rows: the reference for those is `results/lowring/dev/items.csv`, whose component columns are in mL (not %) and whose T0 rows come from the stock scans. (g) Rungs P and NP need the generator spec next to every scans root (`<scans root>/../specs/<scene>/spec.json`) for every capture and sensor of EASY-single; without it those cells are error cells. (h) `docs/LOW_RING.md` 1.1 found T6 worse than T0 at rung B on plated scenes (simulated per-frame pose drift), so a T6 result at B may be pose-driven; the B minus P gap table of round 1 separates it. (i) `docs/SIZE_POLICY.md` and this track both use the 1 mL floor only inside policies; the baseline tables here are unfloored.

**1.8 What is left for round 1.** The EASY-single scans (MAIN/mf3d's hand-off), the scans table, the cells list, the submission and the scoring (all commands in the hand-off file), the SAM dumps, and the reading of round 1 by the planner.

## 2. Round 1 result (written 2026-12-05 by the part-2 worker; measurement only, nothing tuned, fitted or chosen; every number comes from a file under `results/voldial/round1/` (named where it is used) unless another source is named: `tables/round1_*.csv` = the scorer's output (B = 10 000 bootstrap draws clustered by category), `r1_items.csv` = one row per item and cell, `r1_report.json` = the collection gate, `dead_scenes.tsv` and `render_summary.md` = the render facts of the DEV scenes, `round1_report.md` = the main tables of this section and more, rendered from `tables/` by `pipeline/tools/voldial_round1_md.py` and `voldial_round1_hyp.py`)

**2.1 What ran, counts, gates.** Code commit `948a9980` (deployed `$S/voldial/code_948a9980`; its run path is byte-identical to the identity-gated commit `366a050b`), seven batches of one output root (`NAME r1`; the submissions are listed in `$S/voldial/JOBS.txt`) on the scenes whose render had finished, finished cells skipped each time; the stock knob set, the budget on. **DEV: 22 categories and 51 objects were declared (A3); 46 scenes (46 objects, 21 categories) were rendered and are scored; FIVE are dead** (failed twice with seeds 999 and 1999, no replacement; every one of the 10 attempts failed the capture QA gate `E2_near_plane` in T6, 5 of them in T2 too and 2 also `F3_depth_vs_clean` (`dead_scenes.tsv`): s998044 kiwi, s998050 mango (the only DEV mango: that category is gone), s998053 melons, s998054 onion, s998064 strawberry). The scored set is therefore not a random subset of the declared 51: it lacks the objects whose near-overhead camera poses clip the near plane (MAIN/mf3d's files and gates were not touched). Strata of the scored set (A3): produce 33 items in 16 categories, meat_seafood 10 in 4, **bread_egg 3 in ONE category (yeast bread only: egg and bagel are TEST), so that stratum has no meaningful interval**. Cells: 828 with ground-truth masks (46 scenes x 3 captures x 2 sensors x rungs B / P / NP) and 276 with SAM masks (rung B), **1104 of 1104 ok, 0 error cells, 0 missing cells**, no TEST row, nothing unjoined or forbidden, budget closure at most 8.53e-14 mL, every budget row carries its own item's volume (`r1_report.json`: `budget_closure_bad` 0, `budget_vs_run_volume_bad` 0, `error_groups` empty). 828 ground-truth items and 276 SAM items are scored (one per cell); 59 further SAM items match no ground-truth food and are not scored (`r1_items.csv`, `scored` false: 6 / 6 at T0, 9 / 12 at T2, 13 / 13 at T6 for ip / v3b, in 13 of the 46 scenes). Reproducibility: the 18 ground-truth cells and the 6 SAM cells of s998000, run in part 1 (pilots, on other nodes) and again in this round, agree to 2.84e-14 mL (ground-truth cells) and 0.0 mL (SAM cells) (`repro_vs_pilot_gt.json`, `repro_vs_pilot_sam.json`: PASS). Renders: 51 tasks, 31.0 task-hours in all, 3.28 h from the first start to the last end (`render_summary.md`).

**2.2 Baseline** (median APE %, 95 % interval clustered by category; signed median / 90th percentile; ground-truth masks first, then the SAM masks of the chain; rungs P and NP show what true poses and clean depth would buy).

*1. Baseline, masks gt, rung B*

| capture | sensor | items | scenes | cat | stock: median | carve: median | plane: median | stock: signed / p90 | carve: signed / p90 | plane: signed / p90 | plane-path share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | ip | 46 | 46 | 21 | 16.1 [10.7, 22.7] | 16.5 [10.9, 23.5] | 7.7 [3.1, 12.1] | 12.7 / 43.4 | 12.9 / 43.4 | 0.7 / 30.0 | 0.02 |
| T0 | v3b | 46 | 46 | 21 | 12.3 [10.4, 16.1] | 12.8 [10.5, 16.3] | 5.8 [3.1, 8.9] | 10.5 / 49.5 | 10.7 / 49.5 | -0.1 / 27.1 | 0.02 |
| T2 | ip | 46 | 46 | 21 | 9.4 [6.8, 17.6] | 9.4 [6.8, 17.6] | 7.7 [4.8, 12.0] | 4.5 / 30.9 | 4.5 / 31.0 | -0.6 / 25.8 | 0.02 |
| T2 | v3b | 46 | 46 | 21 | 13.2 [7.4, 21.7] | 13.6 [8.4, 21.7] | 6.8 [5.8, 9.5] | -3.6 / 56.4 | -3.6 / 56.4 | -3.0 / 22.4 | 0.04 |
| T6 | ip | 46 | 46 | 21 | 7.0 [4.7, 11.1] | 10.4 [6.6, 14.0] | 9.5 [5.6, 14.1] | -0.1 / 26.8 | 4.2 / 31.9 | -4.8 / 21.8 | 0.17 |
| T6 | v3b | 46 | 46 | 21 | 10.7 [7.9, 16.9] | 15.3 [9.8, 21.1] | 8.6 [7.9, 12.2] | -1.2 / 47.1 | 5.0 / 47.1 | -3.3 / 31.9 | 0.20 |

*(file: round1_baseline.csv)*

*1. Baseline, masks sam, rung B*

| capture | sensor | items | scenes | cat | stock: median | carve: median | plane: median | stock: signed / p90 | carve: signed / p90 | plane: signed / p90 | plane-path share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | ip | 46 | 46 | 21 | 18.2 [10.9, 23.9] | 18.6 [11.2, 25.9] | 7.9 [3.5, 13.4] | 12.5 / 44.2 | 13.6 / 44.2 | -0.2 / 33.1 | 0.02 |
| T0 | v3b | 46 | 46 | 21 | 13.6 [10.4, 18.8] | 15.4 [10.5, 19.1] | 5.6 [3.3, 11.8] | 10.4 / 48.1 | 10.5 / 48.1 | 0.4 / 30.4 | 0.02 |
| T2 | ip | 46 | 46 | 21 | 13.6 [8.1, 19.4] | 13.6 [8.1, 19.4] | 8.4 [6.5, 14.3] | 4.2 / 39.1 | 4.2 / 41.9 | -3.1 / 26.0 | 0.02 |
| T2 | v3b | 46 | 46 | 21 | 14.5 [7.8, 26.2] | 15.0 [8.3, 26.2] | 7.4 [5.1, 8.6] | -2.9 / 65.0 | -2.9 / 65.0 | -4.4 / 30.4 | 0.02 |
| T6 | ip | 46 | 46 | 21 | 9.7 [7.8, 14.2] | 13.1 [9.3, 17.5] | 13.5 [8.4, 18.3] | -3.8 / 59.2 | -1.7 / 59.2 | -10.4 / 59.2 | 0.17 |
| T6 | v3b | 46 | 46 | 21 | 20.0 [9.7, 27.4] | 22.2 [13.4, 35.0] | 9.2 [8.4, 13.5] | -6.9 / 51.2 | -3.2 / 51.2 | -5.6 / 44.3 | 0.20 |

*(file: round1_baseline.csv)*

*1. Baseline, masks gt, rung P*

| capture | sensor | items | scenes | cat | stock: median | carve: median | plane: median | stock: signed / p90 | carve: signed / p90 | plane: signed / p90 | plane-path share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | ip | 46 | 46 | 21 | 13.1 [9.6, 18.4] | 13.3 [10.0, 18.7] | 7.5 [3.9, 12.0] | 12.5 / 39.6 | 13.1 / 39.6 | -0.3 / 26.4 | 0.02 |
| T0 | v3b | 46 | 46 | 21 | 8.0 [6.3, 12.4] | 8.7 [6.6, 12.5] | 5.6 [4.1, 7.8] | 5.5 / 43.2 | 5.8 / 43.2 | -2.3 / 20.3 | 0.02 |
| T2 | ip | 46 | 46 | 21 | 8.9 [4.4, 11.6] | 8.9 [4.4, 11.6] | 8.7 [5.9, 11.6] | 2.9 / 22.7 | 2.9 / 22.7 | -0.9 / 22.0 | 0.00 |
| T2 | v3b | 46 | 46 | 21 | 10.7 [5.6, 15.2] | 10.7 [5.6, 15.2] | 7.0 [5.1, 9.1] | -4.4 / 59.9 | -4.4 / 59.9 | -4.4 / 16.0 | 0.00 |
| T6 | ip | 46 | 46 | 21 | 8.5 [6.4, 12.8] | 8.5 [6.4, 12.8] | 10.8 [6.0, 14.8] | -1.7 / 25.7 | -1.7 / 25.7 | -6.2 / 19.8 | 0.00 |
| T6 | v3b | 46 | 46 | 21 | 14.9 [9.0, 24.3] | 14.9 [9.0, 24.3] | 10.2 [7.8, 12.3] | -13.5 / 51.2 | -13.5 / 51.2 | -8.8 / 19.6 | 0.00 |

*(file: round1_baseline.csv)*

*1. Baseline, masks gt, rung NP*

| capture | sensor | items | scenes | cat | stock: median | carve: median | plane: median | stock: signed / p90 | carve: signed / p90 | plane: signed / p90 | plane-path share |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 | ip | 46 | 46 | 21 | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 5.7 [3.3, 8.8] | 9.2 / 35.3 | 9.2 / 35.3 | 0.4 / 24.5 | 0.00 |
| T0 | v3b | 46 | 46 | 21 | 9.4 [6.7, 17.4] | 9.4 [6.7, 17.4] | 5.7 [3.3, 8.8] | 9.2 / 35.3 | 9.2 / 35.3 | 0.4 / 24.5 | 0.00 |
| T2 | ip | 46 | 46 | 21 | 6.6 [5.2, 7.9] | 6.6 [5.2, 7.9] | 6.3 [4.7, 8.7] | -2.3 / 19.2 | -2.3 / 19.2 | -0.6 / 21.2 | 0.00 |
| T2 | v3b | 46 | 46 | 21 | 6.6 [5.2, 7.9] | 6.6 [5.2, 7.9] | 6.3 [4.7, 8.7] | -2.3 / 19.2 | -2.3 / 19.2 | -0.6 / 21.2 | 0.00 |
| T6 | ip | 46 | 46 | 21 | 6.6 [5.4, 8.3] | 6.6 [5.4, 8.3] | 10.0 [4.8, 14.0] | -3.5 / 21.0 | -3.5 / 21.0 | -2.5 / 17.0 | 0.00 |
| T6 | v3b | 46 | 46 | 21 | 6.6 [5.4, 8.3] | 6.6 [5.4, 8.3] | 10.0 [4.8, 14.0] | -3.5 / 21.0 | -3.5 / 21.0 | -2.5 / 17.0 | 0.00 |

*(file: round1_baseline.csv)*

SAM recall: 46 of 46 ground-truth foods are found in every capture x sensor cell (`round1_sam_recall.csv`).

**2.3 Component budget** (rung B, ground-truth masks, stock knob; median % of V_true, equivalent median offset in mm in brackets; the top four carriers of the mean square error per cell are in `round1_report.md` section 2 and `round1_carriers.csv`).

*2b. Component budget at rung B, ground-truth masks, stock knob: median % of V_true*

| component | T0 ip | T0 v3b | T2 ip | T2 v3b | T6 ip | T6 v3b |
|---|---|---|---|---|---|---|
| support | 0.0 (0.00) | -0.0 (-0.00) | -0.0 (-0.00) | -0.3 (-0.01) | -0.2 (-0.01) | -0.9 (-0.04) |
| top | -1.4 (-0.04) | -5.2 (-0.16) | -3.1 (-0.09) | -9.3 (-0.26) | -3.4 (-0.11) | -7.0 (-0.20) |
| side | -2.9 (-0.08) | -2.5 (-0.06) | -4.1 (-0.10) | -4.6 (-0.16) | -3.3 (-0.08) | -3.0 (-0.08) |
| bottom_vis | 0.2 (0.00) | 0.1 (0.01) | 0.9 (0.02) | 2.0 (0.05) | 0.7 (0.01) | 1.4 (0.02) |
| hidden | 11.5 (0.38) | 9.6 (0.38) | 2.8 (0.10) | 1.2 (0.04) | 1.3 (0.05) | 0.9 (0.03) |
| neighbour | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) |
| far | 5.1 (0.22) | 6.0 (0.24) | 1.5 (0.05) | 3.1 (0.08) | 1.8 (0.08) | 4.2 (0.16) |
| deep | 0.0 (0.00) | -0.0 (-0.00) | 0.0 (0.00) | -0.3 (-0.01) | 0.0 (0.00) | -0.2 (-0.00) |
| shell | 2.6 (0.09) | 3.8 (0.12) | 5.3 (0.16) | 8.1 (0.23) | 5.4 (0.17) | 8.1 (0.27) |
| mesh_closing | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) |
| hidden_model | -6.5 (-0.17) | -6.5 (-0.18) | -6.2 (-0.17) | -6.6 (-0.17) | -7.0 (-0.18) | -7.0 (-0.19) |
| residual | -0.0 (-0.00) | -0.0 (-0.00) | 0.0 (-0.00) | 0.0 (0.00) | 0.0 (0.00) | 0.0 (0.00) |
| total | 12.7 (0.37) | 10.5 (0.33) | 4.5 (0.13) | -3.6 (-0.14) | -0.1 (-0.00) | -1.2 (-0.04) |

*(file: round1_budget.csv)*

The net hidden group (hidden + hidden_model, `round1_groups.csv`) has the median +5.0 / +4.1 % (ip / v3b) at T0, -2.5 / -3.8 at T2 and -4.1 / -6.0 at T6 at rung B (+5.2, -1.9, -2.2 at NP); the surface group (top + side + bottom_vis + shell) is -0.3 / -2.0, +1.8 / -2.6, +0.2 / +1.0: large components of opposite sign cancel (top -1.4 to -9.3 %, side -2.5 to -4.6 %, shell +2.6 to +8.1 %). Every component is below 0.4 mm as an equivalent offset; the offset that 5 % allows is d_req = 0.46 mm at the median size (`round1_offset_law.csv`; 0.19 mm below 10 mL and 0.60 mm from 160 mL, `round1_required_offset.csv`).

**2.4 Sizes, strata, categories, gate path, captures** (tables: `round1_report.md` sections 3a to 3f). Below 10 mL (6 items: asparagus x2, edamame, green bean x3) the stock gate has median APE 24.4 / 43.8 (T0), 22.4 / 67.1 (T2), 20.0 / 26.8 (T6) (ip / v3b), signed down to -67.1 % at v3b: the lidar variant loses thin objects. Below 20 mL (9 items, 6 categories): stock 23.5 / 32.8, 23.9 / 60.2, 13.1 / 16.7, plane 12.7 / 10.4, 11.1 / 11.6, 12.1 / 13.6; at 20 mL and above (37 items, 18 categories): stock 12.9 / 11.3, 8.7 / 11.3, 6.6 / 9.8, plane 5.9 / 4.7, 6.9 / 6.0, 8.8 / 8.3. Strata (stock, T0 / T2 / T6, ip / v3b): produce 12.6 / 11.8, 8.4 / 15.6, 7.7 / 12.7; meat_seafood 25.8 / 14.4, 17.8 / 7.4, 5.7 / 3.4 (plane 11.3 / 7.4, 10.3 / 7.0, 4.8 / 3.1); bread_egg (ONE category) 7.3 / 3.7, 4.4 / 13.5, 7.2 / 11.1. Worst categories at the stock gate: broccoli 48.4, lobster 46.6, chicken breast 33.5 (T0 ip); lobster 30.8, chicken breast 25.5 (T2 ip); edamame 47.0, lobster 31.3 (T6 ip); edamame 61.8 to 83.3, asparagus 38.4 to 72.3, green bean 60.2 at v3b T2. Plane-closing path of the stock gate at rung B: 1 of 46 items at T0 (both sensors), 1 / 2 at T2, 8 / 9 at T6; at rung P 1 / 1 at T0 and none at T2 and T6, at rung NP none. Same objects, later minus earlier capture, median APE in points (B, ground-truth masks): ip T2 - T0 -6.7 [-10.3, -0.9], T6 - T0 -9.1 [-15.6, -1.9], T6 - T2 -2.4 [-10.2, 2.0]; v3b +0.9 [-4.5, 8.7], -1.6 [-5.6, 4.2], -2.5 [-9.5, 4.1]. True poses buy (B - P) 3.0 [-1.1, 7.9] and 4.2 [2.0, 5.9] points at T0 and less at T2; clean depth buys (P - NP) 8.3 [2.8, 17.0] points at v3b T6 (`round1_rung_gaps.csv`). Estimators, plane closing minus the stock gate (paired, points of median APE, `round1_estimators.csv`): ground-truth masks T0 -8.4 [-12.6, -3.4] ip and -6.4 [-10.4, -3.1] v3b, T2 -1.7 [-7.8, 1.5] and -6.4 [-13.2, -1.3], T6 +2.5 [-2.2, 8.0] and -2.1 [-8.3, 2.3]; SAM masks T0 -10.3 [-14.5, -2.9] and -8.0 [-13.5, -4.8], T2 -5.2 [-9.9, 0.5] and -7.1 [-18.4, -1.2], T6 +3.7 [-2.0, 8.1] and -10.7 [-15.6, 0.0].

**2.5 Distance to the 5 % target** (the worse sensor's median APE; `round1_target.csv`, `round1_report.md` section 4). Ground-truth masks, rung B: best existing combination for all 46 items is plane closing at T0, 7.7 % (gap 2.7 points; upper interval bound 12.1); for the 37 items of 20 mL and above plane closing at T0, 5.9 % (ip; 4.7 % at v3b; gap 0.9 points). With the chain's SAM masks: plane closing at T0, 7.9 % for all items (gap 2.9), plane closing at T2, 7.7 % for items of 20 mL and above (gap 2.7). **No combination meets 5 % on both sensors, with ground-truth or with SAM masks.** With true poses and clean depth (rung NP) the best is plane closing at T0, 5.7 % for all items and 5.1 % for items of 20 mL and above (gap 0.1): the stock chain does not reach 5 % on this set even without pose error or depth noise.

**2.6 Hypotheses and the F7 trigger** (the mechanical rules and the evidence are in `round1_report.md` section 7; the rules were written after the 14-scene scratch score had been looked at and before the 45- and 46-scene tables were read). H1 (offset law): NOT supported, it holds in 5 of 18 cells (d* has both signs: +0.81 mm at B T0 ip, -1.35 mm at B T2 v3b; the constant percentage bias fits better than the offset law at T0 ip). H2 (coverage): SUPPORTED, hidden + far at rung NP is 18.4 % at T0, 6.2 % at T2, 5.8 % at T6 (`round1_groups.csv`). H3 (long scans are not better at B): NOT supported by the point estimates, T6 has the lower median than T2 at B for both sensors (7.0 against 9.4 at ip, 10.7 against 13.2 at v3b), although the paired T6 - T2 intervals include 0 (2.4). H4 (what carries the error): NOT supported at NP (hidden and shell are not the two leading components: hidden 0.74 and far 0.58 of the mean square error at T0; far, hidden_model, side, top at T2 and T6), MIXED at B (3 of 6 cells). **F7 trigger (0.5): FIRED in all four cells** (median |side| 4.4 to 7.3 %, median |hidden + hidden_model| 3.8 to 6.0 %, against the 1.0 % threshold): by the declared rule F7 is built before round 2.

**2.7 What round 1 points to (ranked by the evidence; the planner decides) and limits.** (1) The estimator choice / size rule (F2): plane closing beats the stock gate at T0 (both sensors) and at T2 on v3b by 6.4 to 8.4 points with ground-truth masks and by 7.1 to 10.3 with SAM masks (the intervals exclude 0 in all six of these cells) while the gate carves for 44 to 45 of 46 items there; at T6 ip it does not (+2.5 and +3.7). (2) The hidden scale (F3) by capture: the median of the net hidden group changes sign between T0 (+4.1 to +5.0 % at rung B, intervals that include 0; +5.2 [3.9, 8.7] at NP) and T2 / T6 (-2.5 to -6.0 % at B and -1.9 [-2.7, -0.8], -2.2 [-3.1, -1.5] at NP, intervals that exclude 0), so one stock scale is not right for every capture (`round1_groups.csv`); F3 acts only on the carve path (1.5), which the stock gate uses for 44 to 45 of 46 items at T0 and T2, so F2 and F3 compete for the same items. (3) F7 silhouette carving (trigger fired; side is the leading carrier at v3b T2 and at T6, shares 0.41, 0.23, 0.29). (4) F4 and F5 jointly rather than alone: shell works against top and side, and their offsets (0.04 to 0.27 mm) are below d_req. (5) Not knobs: the thin objects at v3b (a sensor-model matter), the five dead scenes (a capture-QA matter). Limits and artefacts: the NP rows are identical for both sensors by construction (clean depth, true poses); the stock gate takes the plane path for 8 to 9 of 46 items at B T6 and for none at P and NP T6, so it reacts to the estimated noise (which includes the pose error) and not to object size alone; 59 SAM items match no food (13 scenes): a phantom item would reach the calorie stage even though it does not enter these volume scores; the scored set lacks the dead scenes' objects; with at most 3 items per category the category-clustered intervals are wide. Round 1 changed nothing; the commands for round 2 are in the hand-off ("After round 1"); A3 item 3 adds the vote level 0 to F5 (`eval.voldial_cells knobs --round 2a` still lists the 13 sets of 0.6).

## 3. F7 (silhouette-vote carving): what was built (written 2026-12-05 by the F7 worker; the family was declared in 0.6 and its trigger fired in round 1; this section says exactly what the code computes and how it was tested; no result about EASY-single beyond the three-scene wiring printout of 3.9; code `pipeline/eval/voldial_hull.py`, nothing under `pipeline/foodscan/` touched; commits in 3.10)

**3.1 What is computed.** For every item that goes through the pipeline's carve (`foodscan.volume.carve_item_volume`) the harness rebuilds the item's **candidate voxels** with the same lines and helpers the carve uses (2 mm voxels in the plan basis of the support surface the run used: flat table plane, item-local lift or fitted dish surface; the columns under the item's plan-view footprint up to the visible top surface, `cap_to_surface`) and checks per item that the rebuilt set has the pipeline's own candidate count and grid (a mismatch is an error row, never a number). A candidate voxel is removed if it projects outside the item's mask, dilated by d pixels, in at least m of the views in which it lies inside the image; d in {2, 4, 8} pixels at full RGB width (1920), m in {1, 2, 3}. Three variants, nine settings each, all reported as the **raw voxel volume** (surviving voxels x 0.008 mL) and never with the shell model or the hidden-volume subtraction:
* **H_on_carve**: the silhouette test on the survivors of the pipeline's own depth carve (after its owner filter): it can only remove volume (far and bleed voxels).
* **H_only**: the silhouette test on the candidate set BEFORE any depth carve (the plane-closed solid cut by the silhouette hull; closed at the support surface the run used and, as the carve's candidates are, at the visible top surface: so H_only <= the plane-closed solid, and the top comes from the depth), then the owner filter (the nearest food-labelled point of the fused cloud must be this item's, as in the carve).
* **H_deep**: H_only, then the pipeline's depth carve with its margin DOUBLED (same views, same minimum number of votes: `carve_survivors(margin = 2 x margin, min_votes)`; every voxel's votes are its own, so carving the H_only survivors equals carving all candidates and intersecting: tested), no shell model, no hidden-volume subtraction.
* **H_free** (optional, spec `{"free": true}`, off by default, no budget): the silhouette test on the UNCAPPED candidate set (the same columns up to the item's highest point + the margin): a pure visual hull closed at the support surface. Not asked for; it is what the analytic tests of 3.4 call "free".
Per item and cell the entry `f7` (cell JSON) and the columns `h_*` (collector) hold: `h_<variant>_d<d>m<m>_ml` (variant on_carve / only / deep / free), `h_n_views`, `h_n_views_used`, `h_n_cand`, `h_cand_ml` (the candidate set, i.e. the plane-closed solid on the grid), `h_carve_ml` (the pipeline's raw carve survivors), `h_margin_mm`, `h_min_votes`, `h_in_image_mean`, `h_pts_outside_frac` (the share of the item's own cloud points, in the images where they lie, that fall outside its mask dilated by 8 pixels: the cloud's extent beyond the silhouettes (fusion fattening, the lift's label ambiguity at the item's edge, depth bleed) plus the pose error; it rises when masks and poses disagree (tested with a one-frame shift of the masks of an asymmetric body) but it is not zero with true poses and clean depth: median 0.0024 (max 0.015) at rung B and 0.0006 (max 0.003) at NP in the 18 EASY-single cells of 3.9 (`sanity_wiring_431327ba.json`); on the older multi-item plates of the gate list d (ground-truth masks, T6) 0.23 at B, 0.05 at P and 0.05 at NP (`gate_fin_wiring_431327ba.json`)). The `f7` entry follows the carve run: the forced-carve run when the scan has one (the stock gate chose plane closing, or `--force-all`), else the stock run on gate-on scans; an item that went through no carve has none.

**3.2 Conventions (exact).** *Projection.* A voxel is represented by its **centre**: the carve's own convention (`carve_survivors` tests voxel centres), and counting the centres inside a body is an unbiased estimate of its volume; testing corners with an "any" or "all" rule would add or remove half a voxel of skin. The centre is projected with the view's depth intrinsics `K_depth` (256 x 192, pixel centres on integer indices) and the pose the run fused with (`views[k] = (K_depth, T_cw, depth)` of `foodscan.volume.depth_views`: the in-run refined pose at rung B, the generator's pose at P and NP), as `carve_survivors` and `labels.visible_indices` do; the continuous position in a mask of width mw is x_m = (u + 0.5) mw / 256, y_m = (v + 0.5) mh / 192 (u, v: depth-grid coordinates with centres at integers; pixel (i, j) of the mask covers [i, i + 1) x [j, j + 1)), i.e. the position of the point in the 1920-wide RGB image (ARKit convention) scaled to the mask width (tested against the RGB-pixel formula at widths 1920, 960 and 480, and against a deliberately shifted convention, which the null tests of 3.4 detect). *In the image* = in front of the camera and 0 <= u + 0.5 < 256, 0 <= v + 0.5 < 192 (the carve's own test); a voxel outside the image in a view gets no vote from it. *Masks.* The item's mask in a view = the pixels whose label belongs to the item: its own label plus the raw ids merged into it by the lift's id repair and by the contiguous-item merge (GT masks and `merge = none`: just the label); masks are those the run read (`segment.load_masks`), whatever their resolution (GT masks of this set: 1920 x 1440, read from the PNG header of s998000; SAM masks: the dump's). A view in which the item has NO mask pixel (the segmenter found nothing, the frame has no mask file) carries no silhouette and does not vote (counting it would remove every voxel): `n_views_used` counts the views that vote. *Dilation.* d is defined at full RGB width: d_eff = d x mw / 1920 mask pixels. "Dilated by d_eff pixels" is the offset of the boundary of the digital mask by d_eff: a signed distance (EDT of the outside - 1/2 at an outside pixel centre, -1/2 inside, so that the zero level set lies on the pixel edges), bilinearly interpolated at the voxel's continuous position; a voxel is inside iff sdf <= d_eff. For a straight pixel edge this is exact (tested: the boundary moves by exactly d_eff), any d_eff, also below one pixel, is meaningful, and no resolution is assumed. The offset of a digital disc exceeds the exact offset of the ideal silhouette by a staircase effect of 0.16 to 0.27 pixel at mask width 1920 and 0.18 to 0.36 pixel (of the 1920-wide image) at 960, growing with d (at d = 0: +0.01 and -0.03); measured on the disc image of the sphere of 3.4, file `results/voldial/f7/analytic_measured_1920.json`, key `staircase_excess_px_of_1920`. *Voxels hidden behind the item's own surface* project onto the item's own pixels, so they are inside the mask by construction: such a view never votes against them (there is no occlusion test in a silhouette vote). A voxel hidden behind ANOTHER object (a neighbour item, the plate rim) projects onto a pixel that is not the item's and does vote against it; for single foods on a plate there is no such object, and with several items the vote count m is the protection. *Votes.* removed iff the number of views that vote against it >= m (m counts views, not a fraction).

**3.3 Which poses and masks.** The runs of the cell are the ones the harness makes anyway; F7 only reads them: the poses are the `T_cw` of the carve views (refined in the run at rung B, as the fusion used them), the masks are the ones `run_meal` loaded (ground-truth masks or the chain's SAM 3 masks: the replay entry and the saved-mask entry both ran with `--hull` on the stage-A gate cells, 3.7, which have SAM sources; accuracy with SAM masks has not been looked at).

**3.4 Analytic tests (no pipeline, no open3d; `pipeline/tests/test_voldial_hull.py`, `tests/hull_synth.py`).** Four shapes on a plane (sphere r 35 mm = 179.6 mL, box 60 x 50 x 40 mm yawed 25 degrees = 120 mL, cylinder r 30 x 50 mm = 141.4 mL, hemisphere r 40 mm = 134.0 mL), synthetic cameras at 0.35 m (f = 1440 px, 1 pixel = 0.243 mm at 0.35 m) at three capture geometries (stand-ins for T0 = 24 steep frames, a 20-frame spiral from 52 to 70 degrees over 330 degrees plus 4 at 82 degrees; T2 = T0 + 8 frames at 20 degrees; T6 = 64 frames on rings at 15 / 30 / 50 / 70 degrees (14 / 14 / 14 / 12) plus 10 near-overhead at 82 degrees), ray-cast perfect masks, exact poses. The **oracle** is independent of the production code (exact ray tests of the silhouette cones; for the sphere the dilated cone is exact because a camera aimed at its centre sees an exact circle). **The expected biases were computed from it and committed before the production code was run against them** (`results/voldial/f7/analytic_predictions.json`, commit c70be3f4, 2026-12-05 04:45 CST; a test checks that the file is still what the oracle gives). Stated expectations: (i) with the pipeline's plane-closed candidates a silhouette test can only remove voxels; for a box, a cylinder and a hemisphere the plane-closed solid IS the shape, so H_only must remove nothing at any d > 0 (bias = that of the voxel count of the shape: 0.00 / -0.26 / -0.04 %) at every capture; for the sphere the plane-closed solid is 5/3 pi r^3 = +25.11 % and the hull cuts the wedge that no camera sees under it, so the bias is POSITIVE, with the closed form for a full orthographic ring at elevation e: 0.5 (I1 + I2) of the sphere = 0.78 % at 40 and 4.17 % at 60 degrees (`unseen_fraction`; the oracle reproduces both to 5 %), larger for few views and steep captures, plus the shell of the dilation; (ii) with free candidates (the pure visual hull) the bias of the exact hull is positive for every shape (an undilated digital mask erodes it a little, see below) (a pyramid of height about a tan(e_min) over the flat top, the polygon that n azimuths circumscribe, n tan(pi / n) / pi = 1.0171 for n = 14, reproduced by the oracle to 0.006), and a dilation of d pixels adds a shell of 3 delta / r of the volume, delta = d D / f: +4.17 / +8.3 / +16.7 % for d = 2 / 4 / 8 on the sphere. Tolerances of production against the oracle (percentage points of the true volume): -0.5 / +1.0 for d >= 2 (voxel-count noise about 0.08 % for the sphere on a 2 mm grid; +1.0 for the staircase of a dilated digital mask), -1.0 / +0.6 for d = 0 (no dilation: the +-1/2 pixel raster error of a mask erodes about 3 x 0.125 pixel / r = 0.5 % at 960 pixels for m = 1 and can add a little for m > 1). Measured (`results/voldial/f7/analytic_measured_{1920,960}.json`; `python -m tools.voldial_hull_analytic`), bias of H_only in % of the true volume, predicted / measured at mask width 1920 / 960:

**Sphere, plane-closed candidates, m = 1** (the three capture geometries; candidate-set bias +25.11 % in every row)

| capture | d = 0 | d = 2 | d = 4 | d = 8 |
|---|---|---|---|---|
| T0 | +6.19 / +6.04 / +5.78 | +7.92 / +8.02 / +7.80 | +9.48 / +9.59 / +9.41 | +12.24 / +12.37 / +12.11 |
| T2 | +0.40 / +0.22 / -0.03 | +2.24 / +2.37 / +2.27 | +3.97 / +4.08 / +4.07 | +6.93 / +7.13 / +7.05 |
| T6 | +0.17 / -0.15 / -0.62 | +1.92 / +1.99 / +1.88 | +3.66 / +3.78 / +3.66 | +6.64 / +6.76 / +6.74 |

All nine settings, sphere, T6, predicted / measured at 1920:

| m | d = 2 | d = 4 | d = 8 |
|---|---|---|---|
| 1 | +1.92 / +1.99 | +3.66 / +3.78 | +6.64 / +6.76 |
| 2 | +2.02 / +2.12 | +3.71 / +3.90 | +6.71 / +6.91 |
| 3 | +2.11 / +2.24 | +3.85 / +4.03 | +6.83 / +7.05 |

**Box, cylinder, hemisphere, plane-closed candidates: nothing is removed.** Over 3 shapes x 3 captures x 2 mask widths x the 9 settings (162 settings) the largest difference between the H_only volume and the candidate-set volume is 0.00 percentage points (the candidate sets are +0.00 % (box), -0.26 % (cylinder), -0.04 % (hemisphere) of the true volume: the voxel count of the shape). A half-pixel convention error would remove voxels here (a test applies one and sees it).

**Free candidates (the pure visual hull)**, oracle / measured at 1920 / measured at 960 for d = 0 (the sphere also with the dilation: oracle / measured at 1920; for the other shapes the dilated oracle is not exact: measured only):

| shape | capture | d = 0 | d = 2 | d = 4 | d = 8 |
|---|---|---|---|---|---|
| sphere | T0 | +12.31 / +12.14 / +11.78 | +16.40 / +16.56 | +20.58 / +20.85 | +29.08 / +29.57 |
| sphere | T2 | +0.59 / +0.44 / +0.18 | +4.57 / +4.80 | +8.95 / +9.25 | +17.48 / +18.04 |
| sphere | T6 | +0.19 / -0.14 / -0.62 | +4.12 / +4.23 | +8.42 / +8.65 | +16.99 / +17.32 |
| box | T0 | +20.75 / +20.67 / +20.34 | - / +25.34 | - / +29.96 | - / +39.15 |
| box | T2 | +8.17 / +8.07 / +7.77 | - / +13.21 | - / +18.38 | - / +28.41 |
| box | T6 | +5.25 / +5.01 / +4.71 | - / +9.94 | - / +15.21 | - / +24.88 |
| cylinder | T0 | +15.14 / +15.12 / +14.96 | - / +20.00 | - / +24.02 | - / +31.57 |
| cylinder | T2 | +5.00 / +4.88 / +4.73 | - / +10.13 | - / +14.61 | - / +22.92 |
| cylinder | T6 | +3.20 / +2.84 / +2.34 | - / +7.94 | - / +12.64 | - / +20.45 |
| hemisphere | T0 | +12.78 / +12.53 / +12.25 | - / +16.81 | - / +20.83 | - / +29.14 |
| hemisphere | T2 | +0.39 / +0.14 / -0.09 | - / +4.31 | - / +8.30 | - / +16.24 |
| hemisphere | T6 | +0.02 / -0.29 / -0.75 | - / +3.88 | - / +7.87 | - / +15.71 |

Reading of these tables (all from the two files): the production code reproduces the oracle within the stated bands everywhere; for the sphere at d >= 2 (prism and free candidates, all nine settings, 54 comparisons per mask width) measured minus oracle is +0.08 to +0.65 points at mask width 1920 and -0.31 to +0.87 at 960 (the staircase of the dilated digital mask and the voxel count); at d = 0 (every shape, both candidate sets, m = 1 to 3, 72 comparisons per width) it is -0.36 to +0.25 at 1920 and -0.86 to +0.41 at 960 (the raster erosion of an undilated digital mask, which is why d = 0 is not an F7 setting); the unseen wedge under the sphere is left more the steeper the capture (T0 > T2 > T6; the 20 degree low frames of T2 take almost all of it); the shell of a dilation of d pixels on the free sphere follows 3 delta / r within 12 % (tested for the increments 2 -> 4 and 4 -> 8 pixels).

**3.5 Pose misalignment on the sphere (T6, plane-closed candidates; the test asserts the ordering).** Perfect masks from the true poses; the voxels projected with poses displaced by a random 3-D translation of 1 mm rms per view (per axis N(0, (1 mm / sqrt 3)^2), no rotation; seed 20261205). Bias in % of the true volume, exact poses -> misaligned, mask width 1920 (960 in brackets); the assertions: erosion (the loss against the same setting with exact poses) falls with m (m = 1 > m = 2 > m = 3) at each d, falls with d, erosion(m = 1) > 0.5 points and erosion(m = 3) < erosion(m = 1) / 2:

| m | d = 2 | d = 4 | d = 8 |
|---|---|---|---|
| 1 | +1.99 -> -2.50 (+1.88 -> -2.47) | +3.78 -> +0.88 (+3.66 -> +0.88) | +6.76 -> +4.66 (+6.74 -> +4.76) |
| 2 | +2.12 -> -0.26 (+2.15 -> -0.30) | +3.90 -> +2.30 (+3.91 -> +2.35) | +6.91 -> +5.57 (+7.01 -> +5.61) |
| 3 | +2.24 -> +0.86 (+2.31 -> +0.82) | +4.03 -> +3.05 (+4.08 -> +2.99) | +7.05 -> +6.17 (+7.12 -> +6.27) |

**3.6 Harness wiring.** `python -m eval.voldial_run cells ... --hull [SPEC]` (SPEC: a JSON object or the path of a JSON file with `d`, `m`, `variants`, `free`, `budget`; shipped: `results/voldial/f7/hull_default.json`, `hull_free.json`, `hull_nobudget.json`). In a batch, `OPTS="--hull"` (or `OPTS="--force-all --hull /path/to/spec.json"`) of `scripts/bouchet/vd_submit.sh`: the cells list is unchanged (a finished cell is skipped, so F7 batches use their own output root). Without `--hull` nothing of `eval.voldial_hull` is imported or run and no key is added; with it the cell JSON gains `hull` (the configuration) and `hull_info` (seconds and errors per run) and each row an `f7` entry; `eval.voldial_collect` flattens it to the `h_*` columns of the items file and writes `<prefix>_hullbudget.csv` (long form: one row per cell x item x variant x setting with the budget components). The capture wrappers around `run_meal` (`depth_views`, `segment.load_masks`, `carve_item_volume`) return exactly what they wrap and are restored on exit; the whole F7 part never raises (an error is recorded per item and per run), so no existing column can change. **Component budget of the H volumes**: emitted (default on, `"budget": false` turns it off) for H_on_carve, H_only and H_deep at every setting through `eval.surfbias_budget.item_budget` itself on the same carve capture with `keep` replaced (no shell model, no hidden model: v_final = the raw voxel volume), so the components are the study's own arithmetic (support, top, side, bottom_vis, hidden, neighbour, far, deep, shell = 0, hidden_model = 0, mesh_closing = 0, residual; they close to V_H - V_true per item; tested on the synthetic captures of `tests/test_surfbias_budget.py`, including that an H row with nothing removed equals the stock carve's own budget row); the truth occupancy of a voxel does not depend on the survivors, so `eval.surfbias_truth.fractions` is memoised while the hook is active (the stock row is returned unchanged, tested).

**3.7 Identity check on the scans the stage-A gate used (not EASY-single TEST scenes).** The five stage-A gate cell lists (`results/voldial/gate/cells_gate_{a..e}.tsv`: 124 cells, 420 items, rungs B / P / NP, T0 / T2 / T6, older plates and validation plates, ground-truth masks, the saved-mask source and the SAM-3 replay) were run on the cluster with commit eb6002ff (F7 off, and the same cells with `--hull`, budget on) and compared with the stage-A items files `results/voldial/gate/items_*.csv` by `python -m eval.voldial_hull_identity` (exact equality, NaN equal NaN, key = cell and item): **F7 off against stage A, F7 on against F7 off, F7 on against stage A: 15 of 15 comparisons identical on every shared column (230 to 243 per comparison: the three volumes, the gate path, every budget component, the knobs, the extras) except four wall-clock readings of the pose-refinement solver (`x_s_rf_timing_*`, `x_s_rf_total_s`, listed as `ignored_columns`)** (`results/voldial/f7/identity_*.json`; `scripts/voldial_hull_identity_report.sh`). In the F7-on batches 420 of 420 items carry an `f7` entry, 0 error entries, 0 cells with an F7 error, and the rebuilt candidate set, its grid and the survivor count equal the pipeline's own for every item. With the final commit 431327ba the lists c, d and e (36 cells, 128 items) were run again with `--hull` and again agree with the stage-A files on every shared column but the same four wall-clock readings (`identity_fin_{c,d,e}_vs_stageA.json`), with F7 entries for 128 of 128 items and 0 errors or mismatches (`gate_fin_wiring_431327ba.json`); the sanity batch of 3.9 was run with both commits and agrees on all 279 shared columns including the 36 F7 columns (`sanity_commit_agreement.json`); the changes after 431327ba (the guard that keeps a failing F7 install from stopping a cell, the `wiring` subcommand of the identity tool, the staircase measurement, tests) act on error paths and tools only.

**3.8 Cost.** From the cell JSONs (`hull_info`: seconds of the F7 part and of the extra budget rows per carve run; `sanity_wiring_431327ba.json`, `gate_fin_wiring_431327ba.json`): the silhouette part takes a median 0.5 s (p90 1.0, max 1.2) per carve run on the 18 EASY-single cells (24 to 64 views, 1920 x 1440 masks) and 0.4 s (max 0.9) on the 128 gate items; the component budget of the 27 H volumes takes a median 2.5 s (p90 12.0, max 12.4) per carve run on the EASY cells and 2.3 s (p90 4.2, max 7.6) on the gate cells (the apple s998000, the largest item, is the slowest: 12 s); a cell has one or two carve runs; for scale, the 124 gate cells without F7 took 11.5 to 302 s (median 86 s) and the 18 sanity cells with F7 15.9 to 295 s (median 73 s) of wall time (`cost_on_vs_off.json` and the scenes files of the collector). The wall time of the same gate cells with F7 on against off differs by less than the node-to-node scatter (median on minus off per list -9.8 to +3.1 s; `cost_on_vs_off.json`). Memory (sacct MaxRSS of the batch step; a task runs several cells in turn, so this is the peak over its cells): 1.03 GB median and 1.30 GB maximum over the 18 sanity tasks with F7 on; on the gate lists F7 on against off 1.39 against 1.33 GB (list a) and 1.41 against 1.30 GB (list b) at the maximum: F7 adds about 0.1 GB at most (the masks it keeps alive for the run); 12 GB are allocated per task.

**3.9 Three-scene wiring printout (DEV only; not a result).** Three DEV scenes of EASY-single from `results/voldial/easy_split_v2.tsv` (s998000 apple, s998021 carrot, s998025 chicken breast), T0 / T2 / T6, iphone_v2, rungs B and NP, ground-truth masks, budget on, stock knobs, code 431327ba (the first sanity batch, eb6002ff, agrees with it: 3.7): `results/voldial/f7/sanity_printout.txt` (the F7 columns next to the stock, forced-carve and plane-closing volumes and the truth, in mL and in signed %; one line per cell; nothing aggregated, no setting chosen), `sanity_items.csv` (all columns) and `sanity_hullbudget.csv` (the component budgets of the 27 H volumes of each cell). No TEST category, no scene of the new sealed set was opened.

**3.10 Known limits, and commits.** (a) H_only and H_deep are cut from the pipeline's candidate set, which is capped at the visible top surface from the depth: the top is the depth's, not the silhouettes' (H_free is the uncapped hull). (b) A silhouette vote has no occlusion test: a voxel behind another object is voted out; m is the protection. (c) The dilation of a digital mask exceeds the exact offset by a fraction of a pixel (numbers in 3.2); at d = 2 that is a noticeable share of the shell. (d) Mask quality and pose error act on the vote directly: a pose error of 1 mm rms per view erodes the sphere by 4.5 points at (d = 2, m = 1) and 1.4 at (d = 2, m = 3) at mask width 1920 (4.4 and 1.5 at 960) (3.5); real masks (SAM) have not been looked at. (e) The `f7` entry exists only for items that went through a carve call. (f) The component budget of an item is only as good as the truth solid of its asset: for s998000 (an apple of 240.8 mL) the stock budget itself carries far = +138 to +150 mL, deep = -45 to -52 mL and side = -44 to -69 mL at every capture, rung and sensor, including P and NP (the 18 ground-truth rows of `results/voldial/round1/r1_items.csv`), and a truth surface area of 799 cm^2 against 187 cm^2 for a sphere of that volume (4 pi r^2, computed), so the truth solid of that asset is probably not filled; the split of an H budget on such an item is then not meaningful while its total (V_H - V_true) is exact (6 of 46 DEV scenes have far above 30 % of the true volume at T0, rung B, iphone_v2 in `results/voldial/round1/r1_items.csv`: s998000, s998025, s998048, s998057, s998059, s998061). (g) No bowl or container support (the carve itself needs a plane support). Commits: oracle and predictions `c70be3f4`; code, tests and the harness hook `eb6002ff`; identity evidence, spec files, diagnostics `431327ba`; this section and the status hand-off: the commit `voldial F7: doc section 3 ...` that follows.

## 4. Round 2a result: see docs/VOL_DIAL_R2A.md (constants, blends and size rules on the 46 DEV scenes; chooses nothing)

## 5. TEST scoring of the frozen arms (A7): one event (written 2026-12-05 by the TEST scoring worker; the scorer ran once and its output is committed unchanged; every number comes from a file under `results/voldial/test/` that is named where it is used; nothing in this section was chosen, changed, dropped or added after a TEST row was read, and the scorer was not re-run)

Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, `results/voldial/test/gates_before_scoring.json`, `results/voldial/test/report.md`. The tables are written by `pipeline/tools/voldial_test_section5.py` from these files; the numbers of this section are checked by `pipeline/tools/voldial_test_numcheck.py` (output `results/voldial/test/numcheck_section5.json`).

### 5.1 What was scored, and the gates

Sources: `results/voldial/test/contexts.json`, `results/voldial/test/meta.json`, `results/voldial/test/gates_before_scoring.json`, `results/voldial/test/export_check.json`.

**What was scored.** The 28 TEST scenes of `results/voldial/easy_split_v2.tsv`: one item each, 28 objects in the 11 TEST categories (among them the three re-drawn scenes s998010, s998019 and s998023). The 11 categories were not used for any choice in any round of this track (A3, A7 item 6). The arms, populations, endpoints, comparisons and statements are those of `results/voldial/frozen.json` (commit `9885bb87`, amendment A7), and nothing else. The one scoring run (`python3 -m tools.voldial_test_run score --split TEST`, B = 10 000, seed 20261206, categories as clusters) ran from 08:53:09 to 08:53:12 CST on 2026-12-05 (the time is in the message of commit `77e7ce37`) on the collected rows of the two TEST batches. It finished on its first run without a crash, so no run was repeated and no definition, option, population or seed was changed after a TEST row was read. It printed 24 contexts and 0 empty contexts. In none of the 24 contexts was an item dropped for a missing F7 volume or a volume imputed with the stock volume (`contexts.json`: `n_dropped_missing_f7` 0, `counts` empty). The scorer's files are `arms.csv`, `comparisons.csv`, `statements.json`, `contexts.json`, `per_item.csv`, `meta.json` and `report.md` (the scorer's own rendering of the same tables), committed in `77e7ce37` as the scorer wrote them.

**Checks before the scoring.** `results/voldial/frozen.json` was byte-identical to its state in the freeze commit (the diff against `9885bb87` is empty; sha256 starting with `216ba49195b1`, the full hash is `frozen_sha256` in `meta.json`) and the scorer module `pipeline/eval/voldial_test.py` is the committed one (its sha256 is the one recorded in `results/voldial/test/mutants.json`, no uncommitted difference). Both batches met the gates of the hand-off (no error cell, no missing cell, the cell counts of `results/voldial/test/inputs/inputs_check.json`, no split mismatch); the values are in `gates_before_scoring.json`, which repeats the checks on the unchanged collected files (the items files have the sha256 of `meta.json`) and says when it was written; the first run of the same checks was made at 08:52 CST, before the scorer ran:

<!-- numcheck gates file=results/voldial/test/gates_before_scoring.json -->
| gate | tst_gt (GT masks) | tst_sam (the chain's masks) |
|---|---|---|
| cells in the lists (`inputs_check.json`) | 504 | 168 |
| cell JSONs collected (rows of `_scenes.csv`) | 504 | 168 |
| scenes | 28 | 28 |
| categories | 11 | 11 |
| cells in every scene | 18 | 6 |
| cell tags (groups of cells) | 18 | 6 |
| error cells | 0 | 0 |
| missing cells | 0 | 0 |
| error groups | 0 | 0 |
| TEST rows dropped by the collector | 0 | 0 |
| unjoined scenes | 0 | 0 |
| rows with a split mismatch | 0 | 0 |
| item rows collected | 504 | 203 |
| item rows scored | 504 | 168 |
| code commit in every cell | 387daffa | 387daffa |
| harness in every cell | voldial-1 | voldial-1 |
| knob set in every cell | stock | stock |
| fingerprint_ok in every cell | True | True |
| frozen_sha256 in every cell (first 12 characters) | 216ba49195b1 | 216ba49195b1 |

The chain's masks: the collector found 203 item rows in the 168 SAM-mask cells, 168 of them scored (every context has one scored item per scene and sensor; the scorer stops on a duplicate); the other 35 are not scored (`rows_unscored_or_dropped` 35 in `contexts.json`), are counted and are in no table, and nothing is imputed for them. Six of the scored SAM-mask rows carry the pipeline's item name `food`; the category of every row is the category of its scene (`category_check` in `contexts.json`: 672 rows, 28 scenes, 11 categories, 6 rows named food). At T0 the shipped gate used the carve in all 168 GT-mask cells and all 56 chain-mask cells (`gate_used` in `gates_before_scoring.json`), so R0 and R1 are the same estimate there.

**Independent recomputation of the point estimates.** For every context (GT masks and the chain's masks, rungs B, P and NP, captures T0, T2 and T6), population (all items, 20 mL and above), arm and sensor of `arms.csv`, the median APE, the signed median, the 90th percentile and the mean APE, and for every arm the score, were recomputed with numpy from the per-item export `results/voldial/test/test_arm_volumes.csv` (another code path from the scorer's, no bootstrap; `pipeline/tools/voldial_test_export_check.py`): 1144 values, largest absolute difference 2.1e-14, no mismatch (`results/voldial/test/export_check.json`). The bootstrap intervals are not recomputed there; the scorer's tests carry a brute-force oracle for them (`pipeline/tests/test_voldial_test.py`).

### 5.2 The TEST table at the standard capture (T0)

Sources: `results/voldial/test/arms.csv`.

Rung B, capture T0, both sensors (ip = iphone_v2, v3b = lidar_v3b); the five claim arms C1 to C5 and the references R0 and R1 (A7 item 4). The score is the larger of the two sensors' median APE (the interval of a score is the percentile interval of the per-replicate larger median); then the per-sensor medians of the APE with their intervals, the signed medians (V - V_true over V_true, in %), the 90th percentile and the mean of the APE; G1 = the signed median within +-2 % under both sensors (yes = met); G2 viol. = the number of (sensor, category) pairs whose median APE under R0 (same context) was below 10 % and ends above 15 % under the arm (printed and overridden by A7 item 3). Every interval is a 95 % percentile interval of the category-clustered bootstrap (B = 10 000; 11 clusters for all items, 10 for 20 mL and above), with the same draws for every arm, sensor and statistic. The column `items / categories` gives n items and n categories of every row (`arms.csv`: `n`, `n_categories`). The four tables are the four contexts of statement (a): GT masks (the target of 0.1) and the chain's masks (the pipeline as it runs), all items and 20 mL and above.

**Table 5.2a.** TEST, rung B, capture T0, GT masks, all items: 28 items in 28 scenes and 11 categories (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=gt rung=B capture=T0 pop=all -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 28 / 11 | 10.2 [6.7, 20.3] | 10.2 [5.2, 20.3] | 7.5 [6.7, 15.0] | +10.2 / +6.1 | 30.5 / 25.0 | 15.9 / 14.4 | no | 1 |
| C2 | plane/stock | 28 / 11 | 10.0 [8.1, 17.3] | 10.0 [8.1, 17.2] | 9.8 [6.9, 17.3] | +8.2 / +3.5 | 28.2 / 23.7 | 15.2 / 14.5 | no | 1 |
| C3 | BL/w0.5 | 28 / 11 | 12.0 [6.8, 23.5] | 12.0 [4.4, 23.5] | 9.6 [6.3, 14.0] | +12.0 / +5.6 | 32.9 / 24.6 | 16.9 / 14.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 28 / 11 | 11.1 [6.5, 20.6] | 11.1 [5.0, 20.6] | 7.5 [6.5, 15.2] | +11.1 / +6.0 | 31.7 / 25.8 | 16.3 / 14.7 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 28 / 11 | 10.9 [6.1, 20.7] | 10.9 [4.8, 20.3] | 9.4 [6.1, 19.7] | +10.9 / +7.1 | 30.7 / 25.8 | 16.0 / 15.5 | no | 0 |
| R0 | stock/stock | 28 / 11 | 17.1 [8.9, 30.1] | 17.1 [8.9, 30.1] | 10.0 [6.9, 18.5] | +17.1 / +8.3 | 36.1 / 29.5 | 22.0 / 16.5 | no | 0 |
| R1 | carve/stock | 28 / 11 | 17.1 [8.9, 30.1] | 17.1 [8.9, 30.1] | 10.0 [6.9, 18.5] | +17.1 / +8.3 | 36.1 / 29.5 | 22.0 / 16.5 | no | 0 |

**Table 5.2b.** TEST, rung B, capture T0, GT masks, 20 mL and above: 24 items in 24 scenes and 10 categories (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=gt rung=B capture=T0 pop=ge20 -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 24 / 10 | 7.5 [6.7, 17.9] | 7.5 [4.8, 16.0] | 7.0 [6.7, 15.0] | +4.7 / +3.7 | 23.3 / 20.1 | 11.3 / 10.9 | no | 1 |
| C2 | plane/stock | 24 / 10 | 9.3 [7.8, 15.3] | 9.3 [7.5, 13.7] | 9.0 [6.2, 15.3] | +0.9 / +0.5 | 20.7 / 21.5 | 10.8 / 10.9 | yes | 1 |
| C3 | BL/w0.5 | 24 / 10 | 9.6 [6.2, 18.9] | 8.6 [3.6, 18.9] | 9.6 [5.7, 14.0] | +8.6 / +4.2 | 26.2 / 23.6 | 12.3 / 11.3 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 24 / 10 | 7.3 [6.5, 18.0] | 7.3 [4.6, 16.3] | 6.9 [6.5, 14.9] | +4.8 / +3.6 | 24.3 / 20.7 | 11.4 / 11.0 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 24 / 10 | 8.3 [6.0, 17.8] | 7.1 [4.0, 17.4] | 8.3 [6.0, 15.3] | +4.3 / +3.6 | 24.3 / 22.7 | 11.1 / 11.5 | no | 0 |
| R0 | stock/stock | 24 / 10 | 16.6 [7.4, 25.8] | 16.6 [5.8, 25.8] | 10.0 [6.9, 17.7] | +16.6 / +8.3 | 34.2 / 27.4 | 17.6 / 13.3 | no | 0 |
| R1 | carve/stock | 24 / 10 | 16.6 [7.4, 25.8] | 16.6 [5.8, 25.8] | 10.0 [6.9, 17.7] | +16.6 / +8.3 | 34.2 / 27.4 | 17.6 / 13.3 | no | 0 |

**Table 5.2c.** TEST, rung B, capture T0, the chain's masks, all items: 28 items in 28 scenes and 11 categories (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=sam rung=B capture=T0 pop=all -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 28 / 11 | 9.3 [7.1, 19.6] | 8.6 [5.8, 19.6] | 9.3 [6.9, 16.6] | +3.8 / +3.1 | 29.0 / 28.2 | 15.6 / 16.1 | no | 0 |
| C2 | plane/stock | 28 / 11 | 10.8 [9.2, 17.7] | 10.8 [9.2, 16.5] | 9.7 [7.3, 17.7] | +0.1 / +1.6 | 26.6 / 27.9 | 15.3 / 15.9 | yes | 1 |
| C3 | BL/w0.5 | 28 / 11 | 9.7 [7.2, 23.2] | 9.7 [4.1, 23.2] | 9.4 [6.7, 19.0] | +7.6 / +5.0 | 31.5 / 28.9 | 16.5 / 16.5 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 28 / 11 | 9.2 [7.0, 19.9] | 9.1 [5.5, 19.9] | 9.2 [6.9, 16.5] | +3.8 / +3.4 | 30.2 / 28.3 | 15.8 / 16.6 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 28 / 11 | 9.5 [6.5, 21.3] | 9.5 [4.9, 20.7] | 8.4 [6.5, 21.3] | +1.5 / +1.3 | 28.6 / 28.6 | 15.6 / 17.7 | yes | 0 |
| R0 | stock/stock | 28 / 11 | 16.0 [8.3, 30.9] | 16.0 [8.1, 30.9] | 12.9 [4.5, 23.9] | +15.6 / +5.5 | 38.1 / 36.2 | 21.2 / 18.4 | no | 0 |
| R1 | carve/stock | 28 / 11 | 16.0 [8.3, 30.9] | 16.0 [8.1, 30.9] | 12.9 [4.5, 23.9] | +15.6 / +5.5 | 38.1 / 36.2 | 21.2 / 18.4 | no | 0 |

**Table 5.2d.** TEST, rung B, capture T0, the chain's masks, 20 mL and above: 24 items in 24 scenes and 10 categories (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=sam rung=B capture=T0 pop=ge20 -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 24 / 10 | 8.0 [7.0, 18.9] | 7.9 [5.3, 18.9] | 8.0 [6.8, 16.6] | +0.9 / -2.0 | 23.7 / 26.4 | 11.2 / 13.0 | yes | 0 |
| C2 | plane/stock | 24 / 10 | 10.5 [8.7, 16.1] | 10.5 [8.5, 16.1] | 9.3 [6.3, 15.8] | -2.8 / -3.8 | 20.1 / 27.5 | 11.0 / 12.5 | no | 1 |
| C3 | BL/w0.5 | 24 / 10 | 9.4 [6.4, 21.8] | 6.8 [3.7, 21.8] | 9.4 [6.3, 19.0] | +4.8 / +0.7 | 28.0 / 25.2 | 11.9 / 13.6 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 24 / 10 | 8.0 [7.0, 19.9] | 7.6 [5.3, 19.9] | 8.0 [6.7, 16.5] | +1.2 / -1.8 | 24.1 / 26.5 | 11.0 / 13.2 | yes | 0 |
| C5 | BS/only/d2m1/w0.75 | 24 / 10 | 7.7 [6.4, 19.4] | 7.7 [4.8, 19.4] | 6.9 [6.3, 18.4] | +0.4 / -3.7 | 23.7 / 27.2 | 10.7 / 14.1 | no | 0 |
| R0 | stock/stock | 24 / 10 | 15.6 [7.9, 27.7] | 15.6 [5.3, 27.7] | 12.9 [4.5, 23.9] | +13.0 / +5.5 | 34.4 / 31.9 | 16.8 / 15.6 | no | 0 |
| R1 | carve/stock | 24 / 10 | 15.6 [7.9, 27.7] | 15.6 [5.3, 27.7] | 12.9 [4.5, 23.9] | +13.0 / +5.5 | 34.4 / 31.9 | 16.8 / 15.6 | no | 0 |

### 5.3 The six paired comparisons at T0

Sources: `results/voldial/test/comparisons.csv`.

Differences of scores, first minus second, on the same items with the same draws; a negative difference means the first arm has the smaller score; `*` after an interval means that it excludes 0. The per-sensor differences of the medians are printed next to the score difference as read-outs (A7, worker's reading item 3). Rung B, capture T0; all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories).

**Table 5.3a.** TEST, GT masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).

<!-- numcheck comparisons file=results/voldial/test/comparisons.csv arms=results/voldial/test/arms.csv masks=gt capture=T0 rung=B -->
| population | items / categories | comparison | difference of scores [95 %] | ip median difference [95 %] | v3b median difference [95 %] |
|---|---|---|---|---|---|
| all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-10.3, +0.1] | -6.8 [-11.2, -2.8] | -2.5 [-7.6, +5.7] |
| all items | 28 / 11 | C1 - C2 | +0.2 [-3.4, +3.7] | +0.2 [-3.5, +3.8] | -2.3 [-4.1, +1.5] |
| all items | 28 / 11 | C2 - R0 | -7.1 [-13.5, +1.6] | -7.1 [-13.5, -0.3] | -0.2 [-7.4, +7.9] |
| all items | 28 / 11 | C3 - C1 | +1.8 [-2.1, +3.3] | +1.8 [-1.9, +3.7] | +2.1 [-3.2, +3.2] |
| all items | 28 / 11 | C4 - C1 | +0.9 [-0.5, +1.9] | +0.9 [-0.3, +1.7] | +0.0 [-0.5, +1.9] |
| all items | 28 / 11 | C5 - C1 | +0.7 [-1.0, +3.1] | +0.7 [-0.7, +3.1] | +1.9 [-1.4, +5.9] |
| 20 mL and above | 24 / 10 | C1 - R0 (primary) | -9.1 [-10.3, +1.0] | -9.1 [-11.4, -0.1] | -3.0 [-8.6, +4.9] |
| 20 mL and above | 24 / 10 | C1 - C2 | -1.8 [-3.4, +3.2] | -1.8 [-3.4, +3.2] | -2.0 [-3.7, +1.2] |
| 20 mL and above | 24 / 10 | C2 - R0 | -7.3 [-13.1, +3.2] | -7.3 [-13.5, +2.8] | -0.9 [-8.3, +5.9] |
| 20 mL and above | 24 / 10 | C3 - C1 | +2.0 [-1.6, +3.3] | +1.1 [-2.3, +3.3] | +2.6 [-2.3, +3.6] |
| 20 mL and above | 24 / 10 | C4 - C1 | -0.3 [-0.4, +0.3] | -0.3 [-0.3, +0.3] | -0.1 [-0.5, +0.3] |
| 20 mL and above | 24 / 10 | C5 - C1 | +0.8 [-0.9, +2.8] | -0.5 [-0.8, +2.7] | +1.3 [-1.2, +3.6] |

**Table 5.3b.** TEST, the chain's masks, rung B, capture T0 (`results/voldial/test/comparisons.csv`).

<!-- numcheck comparisons file=results/voldial/test/comparisons.csv arms=results/voldial/test/arms.csv masks=sam capture=T0 rung=B -->
| population | items / categories | comparison | difference of scores [95 %] | ip median difference [95 %] | v3b median difference [95 %] |
|---|---|---|---|---|---|
| all items | 28 / 11 | C1 - R0 (primary) | -6.7 [-10.3, -0.1]* | -7.4 [-10.3, -0.4] | -3.7 [-9.5, +4.8] |
| all items | 28 / 11 | C1 - C2 | -1.6 [-4.2, +4.2] | -2.3 [-3.5, +4.5] | -0.4 [-4.3, +2.4] |
| all items | 28 / 11 | C2 - R0 | -5.1 [-13.4, +1.7] | -5.1 [-13.7, +2.1] | -3.3 [-9.1, +7.8] |
| all items | 28 / 11 | C3 - C1 | +0.4 [-3.0, +3.8] | +1.1 [-2.5, +3.6] | +0.1 [-3.6, +3.4] |
| all items | 28 / 11 | C4 - C1 | -0.1 [-2.6, +2.0] | +0.5 [-5.1, +2.0] | -0.1 [-0.5, +2.2] |
| all items | 28 / 11 | C5 - C1 | +0.2 [-3.1, +5.5] | +0.9 [-3.2, +6.6] | -0.8 [-3.4, +5.0] |
| 20 mL and above | 24 / 10 | C1 - R0 (primary) | -7.6 [-10.2, +1.1] | -7.8 [-10.1, +1.4] | -4.9 [-10.8, +3.5] |
| 20 mL and above | 24 / 10 | C1 - C2 | -2.4 [-3.5, +3.5] | -2.6 [-3.7, +3.6] | -1.2 [-3.4, +2.4] |
| 20 mL and above | 24 / 10 | C2 - R0 | -5.2 [-12.9, +3.0] | -5.2 [-13.0, +4.4] | -3.7 [-10.3, +5.7] |
| 20 mL and above | 24 / 10 | C3 - C1 | +1.3 [-2.2, +3.5] | -1.1 [-2.8, +3.3] | +1.3 [-2.6, +3.8] |
| 20 mL and above | 24 / 10 | C4 - C1 | -0.0 [-2.4, +0.8] | -0.2 [-5.1, +0.8] | -0.0 [-0.5, +0.2] |
| 20 mL and above | 24 / 10 | C5 - C1 | -0.4 [-2.7, +3.4] | -0.2 [-3.2, +4.6] | -1.2 [-3.2, +1.9] |

`comparisons.csv` holds 48 score-difference intervals (8 contexts x 6 comparisons: rungs B, P and NP with GT masks and rung B with the chain's masks, at T0, both populations). One of them excludes 0: C1 - R0 with the chain's masks, rung B, all items (-6.7 [-10.3, -0.1]; the upper end is -0.146 in `comparisons.csv`). None of the other 47 does, among them every interval of C1 - C2, C3 - C1, C4 - C1 and C5 - C1 and the C1 - R0 intervals with GT masks (rung B, all items: the upper end is +0.066). Among the per-sensor differences of the medians, 4 of 48 intervals exclude 0 for iphone_v2 (`diff_ip_lo`, `diff_ip_hi`) and none for lidar_v3b.

### 5.4 The statements (a), (b) and (c), as the scorer printed them

Sources: `results/voldial/test/statements.json`, `results/voldial/test/report.md`.

The lines are copied from `report.md` (the scorer's own printing of `statements.json`, the machine-readable form); the statements are A7 item 5 as `results/voldial/frozen.json` fixes them: (a) the target of 0.1 for C1 with GT masks, and the same statement for C1 with the chain's masks, labelled "the pipeline as it runs"; (b) "C1 is better than the shipped gate at the standard capture on held-out categories" is not stated unless the interval of the score difference C1 - R0 excludes 0 on the improving side, the primary statement being the one with GT masks; (c) no statement of the form "C1 is better than C2" (or the reverse) unless the interval of their difference excludes 0. Every statement is printed for rung B, capture T0, all items (28 items in 28 scenes and 11 categories) and 20 mL and above (24 items in 24 scenes and 10 categories).

<!-- numcheck statements file=results/voldial/test/report.md json=results/voldial/test/statements.json -->
* (a) C1, gt masks (target of 0.1), population all: score 10.2, upper end 20.3, signed median +10.2 / +6.1: **not met**
* (a) C1, gt masks (target of 0.1), population ge20: score 7.5, upper end 17.9, signed median +4.7 / +3.7: **not met**
* (a) C1, sam masks (the pipeline as it runs), population all: score 9.3, upper end 19.6, signed median +3.8 / +3.1: **not met**
* (a) C1, sam masks (the pipeline as it runs), population ge20: score 8.0, upper end 18.9, signed median +0.9 / -2.0: **not met**
* (b) C1 against the shipped gate, gt masks, population all (the primary statement): C1 - R0 = -6.8 [-10.3, +0.1]: **does not hold: the interval includes 0**
* (b) C1 against the shipped gate, gt masks, population ge20 (the primary statement): C1 - R0 = -9.1 [-10.3, +1.0]: **does not hold: the interval includes 0**
* (b) C1 against the shipped gate, sam masks, population all: C1 - R0 = -6.7 [-10.3, -0.1]: **holds: the interval of the score difference excludes 0 on the improving side**
* (b) C1 against the shipped gate, sam masks, population ge20: C1 - R0 = -7.6 [-10.2, +1.1]: **does not hold: the interval includes 0**
* (c) C1 against C2, gt masks, population all: C1 - C2 = +0.2 [-3.4, +3.7]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, gt masks, population ge20: C1 - C2 = -1.8 [-3.4, +3.2]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population all: C1 - C2 = -1.6 [-4.2, +4.2]: **no statement (the interval of C1 - C2 includes 0)**
* (c) C1 against C2, sam masks, population ge20: C1 - C2 = -2.4 [-3.5, +3.5]: **no statement (the interval of C1 - C2 includes 0)**

Read as printed: (a) is "not met" in all four rows; (b) "does not hold" with GT masks for both populations (the primary statement) and with the chain's masks for 20 mL and above, and "holds" with the chain's masks for all items only; (c) is "no statement" in all four rows.

### 5.5 Read-outs without a claim (T2 and T6; rungs P and NP)

Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`.

No T2 or T6 arm is a claim arm (A7 item 1; the worker's reading of A7 says what the declared procedure returns there), no paired comparison is declared for them and none is made here. **T2 and T6, rung B:** R0 and the two read-outs RO_plane (`plane|stock`) and RO_BL075 (`BL|w0.75`), each on the rows of its own capture.

**Table 5.5a.** TEST, GT masks, rung B, capture T2 and T6, all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories) (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=gt rung=B -->
| capture | population | arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T2 | all items | R0 | stock/stock | 28 / 11 | 9.7 [6.6, 17.7] | 5.9 [4.5, 8.5] | 9.7 [6.6, 17.7] | -2.0 / -7.1 | 30.6 / 30.8 | 12.5 / 15.5 | no | 0 |
| T2 | all items | RO_plane | plane/stock | 28 / 11 | 10.1 [6.9, 13.4] | 10.1 [6.9, 13.1] | 7.9 [4.9, 11.8] | -0.1 / -2.5 | 29.0 / 19.2 | 15.1 / 12.3 | no | 1 |
| T2 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 9.8 [6.7, 13.7] | 9.2 [5.9, 12.8] | 9.8 [6.0, 12.4] | +0.0 / -5.0 | 30.5 / 18.9 | 14.3 / 12.8 | no | 0 |
| T6 | all items | R0 | stock/stock | 28 / 11 | 18.5 [10.1, 37.2] | 6.1 [3.1, 10.3] | 18.5 [10.0, 37.2] | +2.0 / +1.1 | 31.5 / 44.2 | 12.1 / 24.3 | no | 0 |
| T6 | all items | RO_plane | plane/stock | 28 / 11 | 12.9 [9.5, 18.0] | 12.9 [6.1, 18.0] | 12.8 [8.4, 16.5] | -10.0 / -5.0 | 24.4 / 49.5 | 16.3 / 18.8 | no | 2 |
| T6 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 12.3 [8.6, 17.3] | 12.3 [6.4, 15.5] | 10.9 [7.5, 17.3] | -7.6 / -5.7 | 18.6 / 50.9 | 14.3 / 18.3 | no | 1 |
| T2 | 20 mL and above | R0 | stock/stock | 24 / 10 | 8.2 [6.0, 11.3] | 6.1 [4.3, 9.1] | 8.2 [5.4, 11.3] | -2.7 / -6.0 | 22.1 / 26.6 | 11.2 / 10.6 | no | 0 |
| T2 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 8.8 [6.9, 12.3] | 8.8 [6.5, 11.8] | 6.9 [4.9, 12.3] | -4.0 / -3.4 | 22.7 / 18.1 | 11.8 / 9.5 | no | 1 |
| T2 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 9.8 [6.7, 12.1] | 7.9 [5.9, 10.8] | 9.8 [5.3, 11.8] | -3.7 / -5.2 | 22.1 / 17.5 | 11.6 / 10.2 | no | 1 |
| T6 | 20 mL and above | R0 | stock/stock | 24 / 10 | 17.3 [9.3, 26.0] | 6.1 [4.0, 9.2] | 17.3 [9.3, 26.0] | +2.0 / +1.8 | 24.3 / 44.0 | 11.2 / 23.1 | no | 0 |
| T6 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 13.9 [9.7, 19.0] | 13.8 [6.1, 18.5] | 13.9 [9.3, 17.1] | -12.3 / -7.4 | 22.6 / 39.5 | 15.2 / 17.9 | no | 2 |
| T6 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 12.8 [9.0, 19.8] | 12.3 [6.4, 15.5] | 12.8 [6.6, 19.8] | -10.3 / -5.7 | 17.6 / 38.9 | 13.0 / 17.3 | no | 1 |

**Table 5.5b.** TEST, the chain's masks, rung B, capture T2 and T6, all items (28 items in 11 categories) and 20 mL and above (24 items in 10 categories) (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=sam rung=B -->
| capture | population | arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T2 | all items | R0 | stock/stock | 28 / 11 | 12.0 [8.2, 27.2] | 6.1 [5.2, 7.1] | 12.0 [8.2, 27.2] | -4.9 / -10.6 | 35.6 / 50.7 | 14.1 / 21.0 | no | 0 |
| T2 | all items | RO_plane | plane/stock | 28 / 11 | 10.4 [8.2, 13.4] | 10.4 [7.7, 13.4] | 9.3 [6.6, 12.4] | -4.0 / -2.6 | 30.3 / 27.7 | 15.2 / 14.1 | no | 1 |
| T2 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 9.4 [7.7, 15.7] | 9.4 [6.1, 12.1] | 9.3 [5.5, 15.7] | -3.9 / -7.1 | 31.6 / 34.3 | 15.0 / 14.6 | no | 0 |
| T6 | all items | R0 | stock/stock | 28 / 11 | 21.7 [12.1, 29.5] | 6.0 [3.6, 11.8] | 21.7 [12.1, 29.5] | -0.6 / -7.4 | 42.5 / 48.6 | 15.6 / 24.2 | no | 0 |
| T6 | all items | RO_plane | plane/stock | 28 / 11 | 12.0 [8.4, 19.3] | 12.0 [5.9, 19.3] | 10.7 [6.3, 17.8] | -9.5 / -2.6 | 36.9 / 38.9 | 19.0 / 18.2 | no | 2 |
| T6 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 13.6 [10.4, 17.0] | 13.6 [6.9, 16.3] | 12.9 [5.7, 17.0] | -8.0 / -5.3 | 31.7 / 41.0 | 17.8 / 19.3 | no | 1 |
| T2 | 20 mL and above | R0 | stock/stock | 24 / 10 | 10.5 [7.2, 22.6] | 6.0 [4.0, 7.4] | 10.5 [7.2, 22.6] | -5.5 / -9.1 | 22.3 / 45.2 | 13.0 / 16.6 | no | 0 |
| T2 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 10.0 [8.5, 12.8] | 10.0 [7.0, 11.6] | 9.3 [5.6, 12.8] | -6.1 / -5.6 | 22.5 / 22.8 | 12.0 / 11.7 | no | 0 |
| T2 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 9.3 [7.9, 11.6] | 9.0 [5.9, 11.2] | 9.3 [6.8, 11.6] | -5.9 / -8.9 | 20.7 / 28.9 | 12.5 / 12.5 | no | 0 |
| T6 | 20 mL and above | R0 | stock/stock | 24 / 10 | 19.8 [12.0, 25.4] | 5.2 [2.6, 13.0] | 19.8 [12.0, 25.4] | -1.3 / -7.4 | 37.9 / 44.8 | 15.0 / 22.3 | no | 0 |
| T6 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 12.0 [8.3, 19.6] | 12.0 [5.8, 19.6] | 11.2 [6.4, 18.4] | -10.7 / -6.3 | 23.6 / 26.8 | 18.0 / 17.1 | no | 2 |
| T6 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 12.8 [8.5, 17.8] | 12.7 [6.9, 17.0] | 12.8 [5.7, 17.6] | -10.4 / -5.3 | 18.4 / 26.5 | 16.9 / 18.2 | no | 1 |

**Rungs P and NP (GT masks):** the arms of A7 item 4 at T0, then the read-outs at T2 and T6, then the six comparisons at T0.

**Table 5.5c.** TEST, GT masks, rungs P and NP, capture T0, all items and 20 mL and above (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=gt capture=T0 -->
| rung | population | arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | all items | C1 | BL/w0.75 | 28 / 11 | 9.4 [6.2, 17.1] | 9.0 [6.2, 17.1] | 9.4 [5.0, 12.8] | +8.4 / +1.9 | 28.6 / 17.4 | 15.1 / 12.3 | no | 0 |
| P | all items | C2 | plane/stock | 28 / 11 | 10.5 [8.9, 15.0] | 10.2 [8.7, 14.0] | 10.5 [6.5, 14.9] | +5.3 / -1.3 | 25.8 / 18.5 | 14.8 / 12.7 | no | 1 |
| P | all items | C3 | BL/w0.5 | 28 / 11 | 10.6 [6.8, 20.2] | 10.6 [4.3, 20.2] | 8.9 [6.7, 9.9] | +10.6 / +1.9 | 31.5 / 18.9 | 16.0 / 12.5 | no | 0 |
| P | all items | C4 | BS/on_carve/d8m8/w0.75 | 28 / 11 | 9.3 [6.0, 18.1] | 9.2 [6.0, 18.1] | 9.3 [5.3, 14.3] | +8.7 / +2.2 | 30.0 / 17.7 | 15.5 / 12.5 | no | 0 |
| P | all items | C5 | BS/only/d2m1/w0.75 | 28 / 11 | 9.6 [7.2, 18.1] | 8.9 [5.6, 18.1] | 9.6 [5.3, 15.1] | +8.6 / +3.0 | 29.4 / 19.6 | 15.3 / 13.0 | no | 0 |
| P | all items | R0 | stock/stock | 28 / 11 | 16.1 [7.5, 27.0] | 16.1 [7.2, 27.0] | 9.0 [4.2, 14.6] | +16.1 / +2.2 | 37.1 / 24.6 | 20.7 / 14.5 | no | 0 |
| P | all items | R1 | carve/stock | 28 / 11 | 16.1 [7.5, 27.0] | 16.1 [7.2, 27.0] | 9.0 [4.2, 14.6] | +16.1 / +2.2 | 37.1 / 24.6 | 20.7 / 14.5 | no | 0 |
| P | 20 mL and above | C1 | BL/w0.75 | 24 / 10 | 8.6 [6.2, 13.6] | 8.3 [5.8, 13.3] | 8.6 [5.0, 12.0] | +3.2 / +0.1 | 21.6 / 16.2 | 10.7 / 8.8 | no | 0 |
| P | 20 mL and above | C2 | plane/stock | 24 / 10 | 9.4 [8.4, 13.7] | 9.4 [7.8, 12.3] | 9.0 [6.5, 13.3] | -0.8 / -2.6 | 18.9 / 15.1 | 10.7 / 9.2 | no | 1 |
| P | 20 mL and above | C3 | BL/w0.5 | 24 / 10 | 8.9 [6.8, 15.8] | 7.5 [3.7, 15.8] | 8.9 [6.7, 9.9] | +7.4 / +1.7 | 24.5 / 17.9 | 11.4 / 9.2 | no | 0 |
| P | 20 mL and above | C4 | BS/on_carve/d8m8/w0.75 | 24 / 10 | 8.5 [6.0, 13.7] | 8.3 [5.6, 13.4] | 8.5 [5.3, 11.8] | +3.4 / +0.2 | 22.4 / 16.6 | 10.8 / 8.8 | no | 0 |
| P | 20 mL and above | C5 | BS/only/d2m1/w0.75 | 24 / 10 | 9.4 [5.6, 14.6] | 7.9 [5.0, 14.4] | 9.4 [3.8, 10.9] | +3.3 / +1.0 | 22.2 / 17.0 | 10.5 / 8.8 | no | 0 |
| P | 20 mL and above | R0 | stock/stock | 24 / 10 | 15.2 [6.6, 24.4] | 15.2 [5.6, 24.4] | 8.9 [3.6, 16.0] | +15.2 / +2.2 | 32.5 / 22.2 | 16.2 / 11.1 | no | 0 |
| P | 20 mL and above | R1 | carve/stock | 24 / 10 | 15.2 [6.6, 24.4] | 15.2 [5.6, 24.4] | 8.9 [3.6, 16.0] | +15.2 / +2.2 | 32.5 / 22.2 | 16.2 / 11.1 | no | 0 |
| NP | all items | C1 | BL/w0.75 | 28 / 11 | 10.2 [5.4, 19.4] | 10.2 [5.4, 19.4] | 10.2 [5.4, 19.4] | +4.8 / +4.8 | 24.8 / 24.8 | 14.3 / 14.3 | no | 0 |
| NP | all items | C2 | plane/stock | 28 / 11 | 11.2 [7.7, 18.2] | 11.2 [7.7, 18.2] | 11.2 [7.7, 18.2] | +2.4 / +2.4 | 25.3 / 25.3 | 14.9 / 14.9 | no | 0 |
| NP | all items | C3 | BL/w0.5 | 28 / 11 | 8.5 [3.1, 20.1] | 8.5 [3.1, 20.1] | 8.5 [3.1, 20.1] | +7.2 / +7.2 | 25.3 / 25.3 | 13.9 / 13.9 | no | 0 |
| NP | all items | C4 | BS/on_carve/d8m8/w0.75 | 28 / 11 | 9.8 [5.0, 21.6] | 9.8 [5.0, 21.6] | 9.8 [5.0, 21.6] | +5.8 / +5.8 | 28.3 / 28.3 | 15.0 / 15.0 | no | 0 |
| NP | all items | C5 | BS/only/d2m1/w0.75 | 28 / 11 | 9.3 [4.1, 22.8] | 9.3 [4.1, 22.8] | 9.3 [4.1, 22.8] | +7.2 / +7.2 | 31.1 / 31.1 | 15.5 / 15.5 | no | 0 |
| NP | all items | R0 | stock/stock | 28 / 11 | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | +12.2 / +12.2 | 25.1 / 25.1 | 16.0 / 16.0 | no | 0 |
| NP | all items | R1 | carve/stock | 28 / 11 | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | 12.2 [5.5, 21.9] | +12.2 / +12.2 | 25.1 / 25.1 | 16.0 / 16.0 | no | 0 |
| NP | 20 mL and above | C1 | BL/w0.75 | 24 / 10 | 8.5 [4.9, 13.0] | 8.5 [4.9, 13.0] | 8.5 [4.9, 13.0] | +0.1 / +0.1 | 20.3 / 20.3 | 10.2 / 10.2 | yes | 0 |
| NP | 20 mL and above | C2 | plane/stock | 24 / 10 | 9.3 [7.1, 12.7] | 9.3 [7.1, 12.7] | 9.3 [7.1, 12.7] | -2.5 / -2.5 | 21.1 / 21.1 | 11.0 / 11.0 | no | 0 |
| NP | 20 mL and above | C3 | BL/w0.5 | 24 / 10 | 7.2 [2.5, 13.6] | 7.2 [2.5, 13.6] | 7.2 [2.5, 13.6] | +3.4 / +3.4 | 21.1 / 21.1 | 9.6 / 9.6 | no | 0 |
| NP | 20 mL and above | C4 | BS/on_carve/d8m8/w0.75 | 24 / 10 | 8.7 [4.2, 14.1] | 8.7 [4.2, 14.1] | 8.7 [4.2, 14.1] | +0.6 / +0.6 | 21.8 / 21.8 | 10.4 / 10.4 | yes | 0 |
| NP | 20 mL and above | C5 | BS/only/d2m1/w0.75 | 24 / 10 | 8.3 [3.6, 17.2] | 8.3 [3.6, 17.2] | 8.3 [3.6, 17.2] | +1.5 / +1.5 | 23.4 / 23.4 | 10.7 / 10.7 | yes | 0 |
| NP | 20 mL and above | R0 | stock/stock | 24 / 10 | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | +10.6 / +10.6 | 23.7 / 23.7 | 11.7 / 11.7 | no | 0 |
| NP | 20 mL and above | R1 | carve/stock | 24 / 10 | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | 10.6 [4.6, 16.4] | +10.6 / +10.6 | 23.7 / 23.7 | 11.7 / 11.7 | no | 0 |

**Table 5.5d.** TEST, GT masks, rungs P and NP, capture T2 and T6, all items and 20 mL and above (`results/voldial/test/arms.csv`).

<!-- numcheck arms file=results/voldial/test/arms.csv masks=gt -->
| rung | capture | population | arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | T2 | all items | R0 | stock/stock | 28 / 11 | 13.9 [9.8, 23.3] | 5.4 [3.4, 9.6] | 13.9 [9.8, 23.3] | -2.6 / -11.5 | 14.7 / 30.1 | 8.7 / 17.7 | no | 0 |
| P | T2 | all items | RO_plane | plane/stock | 28 / 11 | 8.7 [6.5, 15.3] | 8.7 [5.4, 12.8] | 8.4 [5.2, 15.3] | -1.0 / -4.6 | 23.7 / 17.0 | 12.2 / 12.1 | no | 1 |
| P | T2 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 9.7 [8.1, 12.9] | 7.5 [4.2, 11.0] | 9.7 [8.1, 12.8] | -1.0 / -8.4 | 19.4 / 17.0 | 11.0 / 12.7 | no | 0 |
| P | T6 | all items | R0 | stock/stock | 28 / 11 | 15.6 [13.3, 25.5] | 5.8 [3.8, 7.7] | 15.6 [13.3, 25.5] | -3.6 / -13.2 | 13.7 / 37.9 | 7.8 / 20.2 | no | 0 |
| P | T6 | all items | RO_plane | plane/stock | 28 / 11 | 13.7 [7.0, 17.5] | 13.7 [6.2, 17.5] | 9.8 [5.7, 16.5] | -11.5 / -5.0 | 24.2 / 19.0 | 14.5 / 13.2 | no | 3 |
| P | T6 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 12.1 [10.0, 15.5] | 11.2 [5.9, 14.4] | 12.1 [9.4, 15.5] | -10.1 / -9.8 | 20.0 / 23.5 | 12.2 / 14.5 | no | 1 |
| P | T2 | 20 mL and above | R0 | stock/stock | 24 / 10 | 13.3 [6.2, 18.6] | 5.4 [3.3, 7.4] | 13.3 [6.2, 18.6] | -3.3 / -8.8 | 13.9 / 27.1 | 6.5 / 13.2 | no | 0 |
| P | T2 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 8.4 [6.4, 15.3] | 8.4 [5.0, 11.3] | 8.3 [5.1, 15.3] | -4.4 / -6.9 | 14.9 / 16.3 | 8.8 / 9.5 | no | 2 |
| P | T2 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 9.9 [9.1, 12.9] | 7.2 [3.8, 10.4] | 9.9 [9.1, 12.9] | -3.4 / -9.4 | 14.3 / 16.5 | 8.0 / 10.4 | no | 0 |
| P | T6 | 20 mL and above | R0 | stock/stock | 24 / 10 | 14.5 [9.7, 20.7] | 5.5 [3.7, 7.7] | 14.5 [9.7, 20.7] | -3.6 / -12.4 | 12.8 / 35.7 | 6.4 / 16.4 | no | 0 |
| P | T6 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 13.7 [7.1, 17.5] | 13.7 [5.9, 17.5] | 10.3 [7.0, 16.5] | -13.7 / -9.0 | 22.5 / 18.3 | 13.1 / 11.2 | no | 3 |
| P | T6 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 12.1 [9.8, 15.5] | 11.2 [6.1, 15.2] | 12.1 [9.4, 15.4] | -10.9 / -9.8 | 18.6 / 19.0 | 10.9 / 12.1 | no | 1 |
| NP | T2 | all items | R0 | stock/stock | 28 / 11 | 6.1 [5.1, 7.2] | 6.1 [5.1, 7.2] | 6.1 [5.1, 7.2] | -5.6 / -5.6 | 9.9 / 9.9 | 7.2 / 7.2 | no | 0 |
| NP | T2 | all items | RO_plane | plane/stock | 28 / 11 | 10.1 [5.9, 13.9] | 10.1 [5.9, 13.9] | 10.1 [5.9, 13.9] | -1.6 / -1.6 | 18.9 / 18.9 | 12.5 / 12.5 | yes | 4 |
| NP | T2 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 7.9 [5.3, 10.8] | 7.9 [5.3, 10.8] | 7.9 [5.3, 10.8] | -2.8 / -2.8 | 12.3 / 12.3 | 10.1 / 10.1 | no | 0 |
| NP | T6 | all items | R0 | stock/stock | 28 / 11 | 6.2 [4.4, 9.9] | 6.2 [4.4, 9.9] | 6.2 [4.4, 9.9] | -6.2 / -6.2 | 11.5 / 11.5 | 7.7 / 7.7 | no | 0 |
| NP | T6 | all items | RO_plane | plane/stock | 28 / 11 | 12.4 [7.8, 16.8] | 12.4 [7.8, 16.8] | 12.4 [7.8, 16.8] | -10.2 / -10.2 | 19.4 / 19.4 | 14.4 / 14.4 | no | 6 |
| NP | T6 | all items | RO_BL075 | BL/w0.75 | 28 / 11 | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | -8.6 / -8.6 | 16.3 / 16.3 | 11.8 / 11.8 | no | 2 |
| NP | T2 | 20 mL and above | R0 | stock/stock | 24 / 10 | 5.6 [3.0, 6.8] | 5.6 [3.0, 6.8] | 5.6 [3.0, 6.8] | -5.4 / -5.4 | 9.2 / 9.2 | 5.1 / 5.1 | no | 0 |
| NP | T2 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 8.9 [5.8, 11.5] | 8.9 [5.8, 11.5] | 8.9 [5.8, 11.5] | -5.5 / -5.5 | 14.3 / 14.3 | 8.9 / 8.9 | no | 2 |
| NP | T2 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 7.0 [4.4, 10.5] | 7.0 [4.4, 10.5] | 7.0 [4.4, 10.5] | -5.1 / -5.1 | 11.5 / 11.5 | 7.3 / 7.3 | no | 0 |
| NP | T6 | 20 mL and above | R0 | stock/stock | 24 / 10 | 6.0 [4.2, 7.9] | 6.0 [4.2, 7.9] | 6.0 [4.2, 7.9] | -6.0 / -6.0 | 9.8 / 9.8 | 6.0 / 6.0 | no | 0 |
| NP | T6 | 20 mL and above | RO_plane | plane/stock | 24 / 10 | 11.8 [7.4, 16.8] | 11.8 [7.4, 16.8] | 11.8 [7.4, 16.8] | -11.8 / -11.8 | 17.8 / 17.8 | 12.0 / 12.0 | no | 6 |
| NP | T6 | 20 mL and above | RO_BL075 | BL/w0.75 | 24 / 10 | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | 10.2 [6.9, 14.2] | -10.2 / -10.2 | 15.8 / 15.8 | 10.3 / 10.3 | no | 2 |

**Table 5.5e.** TEST, GT masks, rungs P and NP, capture T0, the six comparisons (`results/voldial/test/comparisons.csv`).

<!-- numcheck comparisons file=results/voldial/test/comparisons.csv arms=results/voldial/test/arms.csv masks=gt capture=T0 -->
| rung | population | items / categories | comparison | difference of scores [95 %] | ip median difference [95 %] | v3b median difference [95 %] |
|---|---|---|---|---|---|---|
| P | all items | 28 / 11 | C1 - R0 (primary) | -6.8 [-12.8, +2.7] | -7.2 [-12.8, +0.5] | +0.4 [-5.7, +5.7] |
| P | all items | 28 / 11 | C1 - C2 | -1.2 [-3.1, +3.2] | -1.2 [-3.2, +3.2] | -1.2 [-3.1, +1.5] |
| P | all items | 28 / 11 | C2 - R0 | -5.6 [-13.9, +5.2] | -5.9 [-14.0, +2.9] | +1.5 [-6.1, +8.8] |
| P | all items | 28 / 11 | C3 - C1 | +1.3 [-2.6, +4.1] | +1.7 [-3.0, +4.1] | -0.4 [-3.5, +2.8] |
| P | all items | 28 / 11 | C4 - C1 | -0.1 [-0.4, +2.0] | +0.2 [-0.3, +2.0] | -0.1 [-0.6, +1.4] |
| P | all items | 28 / 11 | C5 - C1 | +0.2 [-1.2, +3.3] | -0.1 [-1.2, +3.3] | +0.2 [-1.6, +4.1] |
| P | 20 mL and above | 24 / 10 | C1 - R0 (primary) | -6.7 [-12.2, +4.0] | -6.9 [-12.2, +2.3] | -0.3 [-8.5, +6.0] |
| P | 20 mL and above | 24 / 10 | C1 - C2 | -0.8 [-3.1, +2.6] | -1.1 [-3.2, +2.6] | -0.5 [-3.1, +1.5] |
| P | 20 mL and above | 24 / 10 | C2 - R0 | -5.8 [-13.6, +6.2] | -5.8 [-14.0, +5.1] | +0.1 [-8.1, +9.0] |
| P | 20 mL and above | 24 / 10 | C3 - C1 | +0.4 [-2.5, +3.9] | -0.8 [-3.0, +3.9] | +0.4 [-2.5, +3.1] |
| P | 20 mL and above | 24 / 10 | C4 - C1 | -0.0 [-0.3, +0.4] | -0.0 [-0.3, +0.4] | -0.0 [-0.3, +0.5] |
| P | 20 mL and above | 24 / 10 | C5 - C1 | +0.8 [-1.4, +2.7] | -0.5 [-1.0, +2.7] | +0.8 [-2.8, +3.8] |
| NP | all items | 28 / 11 | C1 - R0 (primary) | -2.0 [-7.0, +4.5] | -2.0 [-7.0, +4.5] | -2.0 [-7.0, +4.5] |
| NP | all items | 28 / 11 | C1 - C2 | -1.0 [-3.2, +1.6] | -1.0 [-3.2, +1.6] | -1.0 [-3.2, +1.6] |
| NP | all items | 28 / 11 | C2 - R0 | -1.0 [-7.6, +6.8] | -1.0 [-7.6, +6.8] | -1.0 [-7.6, +6.8] |
| NP | all items | 28 / 11 | C3 - C1 | -1.7 [-2.9, +3.2] | -1.7 [-2.9, +3.2] | -1.7 [-2.9, +3.2] |
| NP | all items | 28 / 11 | C4 - C1 | -0.4 [-0.8, +1.9] | -0.4 [-0.8, +1.9] | -0.4 [-0.8, +1.9] |
| NP | all items | 28 / 11 | C5 - C1 | -0.9 [-1.9, +4.2] | -0.9 [-1.9, +4.2] | -0.9 [-1.9, +4.2] |
| NP | 20 mL and above | 24 / 10 | C1 - R0 (primary) | -2.1 [-5.9, +4.8] | -2.1 [-5.9, +4.8] | -2.1 [-5.9, +4.8] |
| NP | 20 mL and above | 24 / 10 | C1 - C2 | -0.8 [-3.3, +1.6] | -0.8 [-3.3, +1.6] | -0.8 [-3.3, +1.6] |
| NP | 20 mL and above | 24 / 10 | C2 - R0 | -1.3 [-6.4, +7.2] | -1.3 [-6.4, +7.2] | -1.3 [-6.4, +7.2] |
| NP | 20 mL and above | 24 / 10 | C3 - C1 | -1.3 [-3.0, +2.9] | -1.3 [-3.0, +2.9] | -1.3 [-3.0, +2.9] |
| NP | 20 mL and above | 24 / 10 | C4 - C1 | +0.2 [-0.8, +1.2] | +0.2 [-0.8, +1.2] | +0.2 [-0.8, +1.2] |
| NP | 20 mL and above | 24 / 10 | C5 - C1 | -0.1 [-1.8, +4.2] | -0.1 [-1.8, +4.2] | -0.1 [-1.8, +4.2] |

### 5.6 DEV next to TEST, and the five DEV scenes added after the freeze

Sources: `results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`, `results/voldial/test/dev_added/arms.csv`.

DEV = the 46 DEV scenes in 21 categories of rounds 1 to 2b, scored by the same scorer with `--split DEV` (`results/voldial/test/dev_frozen_arms.md`, table file `results/voldial/test/dev_frozen_arms/arms.csv`; the scorer reproduces the committed round tables to 1e-14, `results/voldial/test/identity_dev.json`). For C1, C4 and C5 the DEV numbers are in-sample (the weight and the settings are the rule's picks on the DEV categories, A7 items 2 and 4); the other arms are fixed definitions. Rung B, GT masks and the chain's masks; the interval of every score is the 95 % percentile interval of the category-clustered bootstrap of its own set (21 or 18 clusters on DEV, 11 or 10 on TEST). The tables show the score with its interval and the signed medians (ip / v3b); per-sensor medians, p90, mean and G1 / G2 of both sets are in `dev_frozen_arms.md` and `report.md`.

**Table 5.6a.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, GT masks, all items (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).

<!-- numcheck devtest dev=results/voldial/test/dev_frozen_arms/arms.csv test=results/voldial/test/arms.csv masks=gt rung=B pop=all -->
| capture | arm | DEV items / categories | DEV score [95 %] | DEV signed ip / v3b | TEST items / categories | TEST score [95 %] | TEST signed ip / v3b |
|---|---|---|---|---|---|---|---|
| T0 | C1 | 46 / 21 | 7.0 [4.9, 14.8] | +3.6 / +2.3 | 28 / 11 | 10.2 [6.7, 20.3] | +10.2 / +6.1 |
| T0 | C2 | 46 / 21 | 7.7 [4.1, 12.1] | +0.7 / -0.1 | 28 / 11 | 10.0 [8.1, 17.3] | +8.2 / +3.5 |
| T0 | C3 | 46 / 21 | 9.4 [5.7, 18.1] | +7.1 / +5.4 | 28 / 11 | 12.0 [6.8, 23.5] | +12.0 / +5.6 |
| T0 | C4 | 46 / 21 | 6.9 [5.1, 15.9] | +3.6 / +2.9 | 28 / 11 | 11.1 [6.5, 20.6] | +11.1 / +6.0 |
| T0 | C5 | 46 / 21 | 6.5 [4.3, 13.5] | +3.5 / +2.0 | 28 / 11 | 10.9 [6.1, 20.7] | +10.9 / +7.1 |
| T0 | R0 | 46 / 21 | 16.1 [10.9, 22.7] | +12.7 / +10.5 | 28 / 11 | 17.1 [8.9, 30.1] | +17.1 / +8.3 |
| T0 | R1 | 46 / 21 | 16.5 [10.9, 23.5] | +12.9 / +10.7 | 28 / 11 | 17.1 [8.9, 30.1] | +17.1 / +8.3 |
| T2 | R0 | 46 / 21 | 13.2 [8.9, 21.7] | +4.5 / -3.6 | 28 / 11 | 9.7 [6.6, 17.7] | -2.0 / -7.1 |
| T2 | RO_plane | 46 / 21 | 7.7 [6.0, 12.0] | -0.6 / -3.0 | 28 / 11 | 10.1 [6.9, 13.4] | -0.1 / -2.5 |
| T2 | RO_BL075 | 46 / 21 | 9.7 [6.6, 13.2] | +1.0 / -4.6 | 28 / 11 | 9.8 [6.7, 13.7] | +0.0 / -5.0 |
| T6 | R0 | 46 / 21 | 10.7 [7.9, 16.9] | -0.1 / -1.2 | 28 / 11 | 18.5 [10.1, 37.2] | +2.0 / +1.1 |
| T6 | RO_plane | 46 / 21 | 9.5 [7.9, 14.1] | -4.8 / -3.3 | 28 / 11 | 12.9 [9.5, 18.0] | -10.0 / -5.0 |
| T6 | RO_BL075 | 46 / 21 | 9.1 [7.3, 12.6] | -2.0 / -0.3 | 28 / 11 | 12.3 [8.6, 17.3] | -7.6 / -5.7 |

**Table 5.6b.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, GT masks, 20 mL and above (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).

<!-- numcheck devtest dev=results/voldial/test/dev_frozen_arms/arms.csv test=results/voldial/test/arms.csv masks=gt rung=B pop=ge20 -->
| capture | arm | DEV items / categories | DEV score [95 %] | DEV signed ip / v3b | TEST items / categories | TEST score [95 %] | TEST signed ip / v3b |
|---|---|---|---|---|---|---|---|
| T0 | C1 | 37 / 18 | 5.9 [4.4, 10.6] | +4.3 / +4.2 | 24 / 10 | 7.5 [6.7, 17.9] | +4.7 / +3.7 |
| T0 | C2 | 37 / 18 | 5.9 [3.1, 11.2] | +0.7 / +0.5 | 24 / 10 | 9.3 [7.8, 15.3] | +0.9 / +0.5 |
| T0 | C3 | 37 / 18 | 8.0 [5.1, 13.5] | +7.9 / +6.7 | 24 / 10 | 9.6 [6.2, 18.9] | +8.6 / +4.2 |
| T0 | C4 | 37 / 18 | 6.5 [4.3, 11.2] | +3.9 / +4.0 | 24 / 10 | 7.3 [6.5, 18.0] | +4.8 / +3.6 |
| T0 | C5 | 37 / 18 | 6.4 [4.1, 11.8] | +4.3 / +3.2 | 24 / 10 | 8.3 [6.0, 17.8] | +4.3 / +3.6 |
| T0 | R0 | 37 / 18 | 12.9 [10.5, 19.1] | +12.9 / +11.3 | 24 / 10 | 16.6 [7.4, 25.8] | +16.6 / +8.3 |
| T0 | R1 | 37 / 18 | 15.9 [10.9, 20.3] | +15.9 / +11.8 | 24 / 10 | 16.6 [7.4, 25.8] | +16.6 / +8.3 |
| T2 | R0 | 37 / 18 | 11.3 [8.3, 13.6] | +4.7 / +2.3 | 24 / 10 | 8.2 [6.0, 11.3] | -2.7 / -6.0 |
| T2 | RO_plane | 37 / 18 | 6.9 [5.2, 12.0] | -0.6 / -2.9 | 24 / 10 | 8.8 [6.9, 12.3] | -4.0 / -3.4 |
| T2 | RO_BL075 | 37 / 18 | 7.4 [5.5, 11.0] | +0.6 / -2.1 | 24 / 10 | 9.8 [6.7, 12.1] | -3.7 / -5.2 |
| T6 | R0 | 37 / 18 | 9.8 [5.8, 16.9] | +1.2 / +1.5 | 24 / 10 | 17.3 [9.3, 26.0] | +2.0 / +1.8 |
| T6 | RO_plane | 37 / 18 | 8.8 [7.0, 14.6] | -6.1 / -3.4 | 24 / 10 | 13.9 [9.7, 19.0] | -12.3 / -7.4 |
| T6 | RO_BL075 | 37 / 18 | 8.8 [6.8, 12.4] | -2.3 / -1.0 | 24 / 10 | 12.8 [9.0, 19.8] | -10.3 / -5.7 |

**Table 5.6c.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, the chain's masks, all items (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).

<!-- numcheck devtest dev=results/voldial/test/dev_frozen_arms/arms.csv test=results/voldial/test/arms.csv masks=sam rung=B pop=all -->
| capture | arm | DEV items / categories | DEV score [95 %] | DEV signed ip / v3b | TEST items / categories | TEST score [95 %] | TEST signed ip / v3b |
|---|---|---|---|---|---|---|---|
| T0 | C1 | 46 / 21 | 8.1 [5.4, 15.4] | +3.0 / +3.2 | 28 / 11 | 9.3 [7.1, 19.6] | +3.8 / +3.1 |
| T0 | C2 | 46 / 21 | 7.9 [3.8, 13.4] | -0.2 / +0.4 | 28 / 11 | 10.8 [9.2, 17.7] | +0.1 / +1.6 |
| T0 | C3 | 46 / 21 | 11.9 [7.6, 18.0] | +5.9 / +6.0 | 28 / 11 | 9.7 [7.2, 23.2] | +7.6 / +5.0 |
| T0 | C4 | 46 / 21 | 8.2 [5.3, 15.9] | +3.8 / +3.2 | 28 / 11 | 9.2 [7.0, 19.9] | +3.8 / +3.4 |
| T0 | C5 | 46 / 21 | 7.3 [4.9, 13.7] | +1.8 / +2.4 | 28 / 11 | 9.5 [6.5, 21.3] | +1.5 / +1.3 |
| T0 | R0 | 46 / 21 | 18.2 [11.2, 23.9] | +12.5 / +10.4 | 28 / 11 | 16.0 [8.3, 30.9] | +15.6 / +5.5 |
| T0 | R1 | 46 / 21 | 18.6 [12.4, 25.9] | +13.6 / +10.5 | 28 / 11 | 16.0 [8.3, 30.9] | +15.6 / +5.5 |
| T2 | R0 | 46 / 21 | 14.5 [10.8, 26.2] | +4.2 / -2.9 | 28 / 11 | 12.0 [8.2, 27.2] | -4.9 / -10.6 |
| T2 | RO_plane | 46 / 21 | 8.4 [7.1, 14.3] | -3.1 / -4.4 | 28 / 11 | 10.4 [8.2, 13.4] | -4.0 / -2.6 |
| T2 | RO_BL075 | 46 / 21 | 10.9 [7.5, 15.2] | -1.2 / -5.5 | 28 / 11 | 9.4 [7.7, 15.7] | -3.9 / -7.1 |
| T6 | R0 | 46 / 21 | 20.0 [11.5, 27.4] | -3.8 / -6.9 | 28 / 11 | 21.7 [12.1, 29.5] | -0.6 / -7.4 |
| T6 | RO_plane | 46 / 21 | 13.5 [8.7, 18.3] | -10.4 / -5.6 | 28 / 11 | 12.0 [8.4, 19.3] | -9.5 / -2.6 |
| T6 | RO_BL075 | 46 / 21 | 12.8 [10.6, 17.1] | -9.3 / -6.7 | 28 / 11 | 13.6 [10.4, 17.0] | -8.0 / -5.3 |

**Table 5.6d.** DEV (46 scenes, 21 categories for all items; 37 items in 18 categories for 20 mL and above) next to TEST, rung B, the chain's masks, 20 mL and above (`results/voldial/test/dev_frozen_arms/arms.csv`, `results/voldial/test/arms.csv`).

<!-- numcheck devtest dev=results/voldial/test/dev_frozen_arms/arms.csv test=results/voldial/test/arms.csv masks=sam rung=B pop=ge20 -->
| capture | arm | DEV items / categories | DEV score [95 %] | DEV signed ip / v3b | TEST items / categories | TEST score [95 %] | TEST signed ip / v3b |
|---|---|---|---|---|---|---|---|
| T0 | C1 | 37 / 18 | 7.2 [4.9, 14.5] | +2.2 / +3.7 | 24 / 10 | 8.0 [7.0, 18.9] | +0.9 / -2.0 |
| T0 | C2 | 37 / 18 | 7.8 [3.5, 12.5] | -0.2 / +0.7 | 24 / 10 | 10.5 [8.7, 16.1] | -2.8 / -3.8 |
| T0 | C3 | 37 / 18 | 9.6 [6.2, 15.6] | +6.2 / +6.6 | 24 / 10 | 9.4 [6.4, 21.8] | +4.8 / +0.7 |
| T0 | C4 | 37 / 18 | 8.0 [5.0, 14.7] | +2.7 / +4.3 | 24 / 10 | 8.0 [7.0, 19.9] | +1.2 / -1.8 |
| T0 | C5 | 37 / 18 | 6.7 [4.7, 13.5] | +2.6 / +3.6 | 24 / 10 | 7.7 [6.4, 19.4] | +0.4 / -3.7 |
| T0 | R0 | 37 / 18 | 15.3 [10.6, 21.5] | +12.7 / +10.6 | 24 / 10 | 15.6 [7.9, 27.7] | +13.0 / +5.5 |
| T0 | R1 | 37 / 18 | 15.7 [10.6, 23.8] | +14.6 / +10.6 | 24 / 10 | 15.6 [7.9, 27.7] | +13.0 / +5.5 |
| T2 | R0 | 37 / 18 | 11.4 [8.4, 19.5] | +4.5 / +0.9 | 24 / 10 | 10.5 [7.2, 22.6] | -5.5 / -9.1 |
| T2 | RO_plane | 37 / 18 | 7.7 [6.5, 12.3] | -3.2 / -4.2 | 24 / 10 | 10.0 [8.5, 12.8] | -6.1 / -5.6 |
| T2 | RO_BL075 | 37 / 18 | 10.3 [6.3, 13.7] | -1.5 / -3.0 | 24 / 10 | 9.3 [7.9, 11.6] | -5.9 / -8.9 |
| T6 | R0 | 37 / 18 | 21.4 [9.7, 29.5] | -2.5 / -4.7 | 24 / 10 | 19.8 [12.0, 25.4] | -1.3 / -7.4 |
| T6 | RO_plane | 37 / 18 | 12.8 [8.4, 18.3] | -12.5 / -6.2 | 24 / 10 | 12.0 [8.3, 19.6] | -10.7 / -6.3 |
| T6 | RO_BL075 | 37 / 18 | 11.6 [10.6, 16.1] | -9.7 / -8.0 | 24 / 10 | 12.8 [8.5, 17.8] | -10.4 / -5.3 |

**DEV scenes added after the freeze** (A7 item 7; they enter no choice): the five DEV scenes restored by the re-draw, s998044 kiwi, s998050 mango, s998053 melons, s998054 onion and s998064 strawberry, run under the arms of A7 item 4 after the freeze commit (`results/voldial/test/dev_added/arms.csv`, `results/voldial/test/dev_added/report.md`). They are 5 items in 5 categories (4 items in 4 categories for 20 mL and above), so an interval is a cluster bootstrap over five clusters and is wide; the 20 mL and above contexts and the other captures and rungs are in `dev_added/report.md`.

**Table 5.6e.** DEV scenes added after the freeze, GT masks, rung B, capture T0, all items: 5 items in 5 categories (`results/voldial/test/dev_added/arms.csv`).

<!-- numcheck arms file=results/voldial/test/dev_added/arms.csv masks=gt rung=B capture=T0 pop=all -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 5 / 5 | 8.5 [4.7, 41.6] | 5.5 [1.6, 34.7] | 8.5 [0.7, 41.6] | +4.7 / -2.0 | 29.4 / 29.9 | 13.6 / 13.0 | no | 0 |
| C2 | plane/stock | 5 / 5 | 9.1 [3.9, 35.1] | 9.1 [1.2, 29.0] | 8.4 [3.7, 35.1] | +1.2 / -3.9 | 24.8 / 25.5 | 13.0 / 12.4 | no | 0 |
| C3 | BL/w0.5 | 5 / 5 | 8.5 [8.3, 48.3] | 8.3 [1.7, 40.8] | 8.5 [0.2, 48.3] | +8.3 / -0.2 | 34.1 / 34.5 | 15.8 / 14.7 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 5 / 5 | 8.8 [4.5, 42.1] | 6.6 [1.7, 34.6] | 8.8 [0.9, 42.1] | +4.5 / -1.5 | 30.3 / 30.6 | 14.2 / 13.3 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 5 / 5 | 6.1 [3.8, 40.0] | 5.1 [3.3, 31.3] | 6.1 [0.1, 40.0] | +3.8 / -0.1 | 27.6 / 27.5 | 13.1 / 11.1 | no | 0 |
| R0 | stock/stock | 5 / 5 | 16.6 [8.7, 62.7] | 16.6 [6.3, 53.6] | 9.4 [3.3, 62.7] | +16.6 / +3.3 | 44.2 / 44.3 | 24.5 / 20.2 | no | 0 |
| R1 | carve/stock | 5 / 5 | 16.6 [8.7, 62.7] | 16.6 [6.3, 53.6] | 9.4 [3.3, 62.7] | +16.6 / +3.3 | 44.2 / 44.3 | 24.5 / 20.2 | no | 0 |

**Table 5.6f.** DEV scenes added after the freeze, the chain's masks, rung B, capture T0, all items: 5 items in 5 categories (`results/voldial/test/dev_added/arms.csv`).

<!-- numcheck arms file=results/voldial/test/dev_added/arms.csv masks=sam rung=B capture=T0 pop=all -->
| arm | label | items / categories | score [95 %] | median ip [95 %] | median v3b [95 %] | signed ip / v3b | p90 ip / v3b | mean ip / v3b | G1 | G2 viol. |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | 5 / 5 | 8.6 [2.7, 41.5] | 8.0 [1.7, 33.8] | 8.6 [1.9, 41.5] | +2.7 / -2.3 | 28.9 / 28.6 | 13.6 / 12.7 | no | 0 |
| C2 | plane/stock | 5 / 5 | 12.2 [6.3, 35.0] | 12.2 [0.7, 28.0] | 9.2 [3.7, 35.0] | -0.7 / -6.3 | 24.2 / 25.8 | 13.3 / 13.2 | no | 0 |
| C3 | BL/w0.5 | 5 / 5 | 6.3 [5.1, 48.3] | 6.3 [3.7, 39.8] | 5.1 [0.0, 48.3] | +6.3 / -0.0 | 33.7 / 32.7 | 15.7 / 12.9 | no | 0 |
| C4 | BS/on_carve/d8m8/w0.75 | 5 / 5 | 9.7 [3.4, 41.9] | 9.1 [1.9, 33.4] | 9.7 [0.9, 41.9] | +2.5 / -3.4 | 29.6 / 29.1 | 14.2 / 13.2 | no | 0 |
| C5 | BS/only/d2m1/w0.75 | 5 / 5 | 8.0 [2.7, 39.3] | 8.0 [1.3, 29.7] | 7.0 [0.6, 39.3] | +1.3 / -2.7 | 26.6 / 27.4 | 12.9 / 11.9 | no | 0 |
| R0 | stock/stock | 5 / 5 | 16.7 [9.5, 62.8] | 16.7 [5.5, 52.7] | 9.5 [2.3, 62.8] | +16.7 / +3.8 | 44.0 / 42.0 | 23.9 / 17.8 | no | 0 |
| R1 | carve/stock | 5 / 5 | 16.7 [9.5, 62.8] | 16.7 [5.5, 52.7] | 9.5 [2.3, 62.8] | +16.7 / +3.8 | 44.0 / 42.0 | 23.9 / 17.8 | no | 0 |

### 5.7 The four real cells under every arm

Sources: `results/voldial/test/real_cells_arms.md`.

<!-- numcheck verbatim file=results/voldial/test/real_cells_arms.md -->
Signed error in % of the truth (V - V_truth) / V_truth. **Caption: the truth is the weighed mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); two scans of two foods; development data, it selects nothing.** A = scan 20261017_212836, B = scan 20261017_213105.

<!-- numcheck verbatim file=results/voldial/test/real_cells_arms.md -->
| arm | label | A kiwi | A sweet potato | B sweet potato | B kiwi | mean abs error | worst abs error | G3 worst excess over R0 (points) | G3 |
|---|---|---|---|---|---|---|---|---|---|
| C1 | BL/w0.75 | +6.3 | -0.7 | -9.6 | -8.7 | 6.3 | 9.6 | +8.3 | fail |
| C2 | plane/stock | +5.3 | -1.7 | -12.2 | -11.3 | 7.6 | 12.2 | +10.9 | fail |
| C3 | BL/w0.5 | +7.2 | +0.3 | -6.9 | -6.1 | 5.1 | 7.2 | +5.6 | fail |
| C4 | BS/on_carve/d8m8/w0.75 | +4.8 | -1.5 | -9.9 | -9.4 | 6.4 | 9.9 | +8.9 | fail |
| C5 | BS/only/d2m1/w0.75 | +3.6 | -3.1 | -10.1 | -8.8 | 6.4 | 10.1 | +8.8 | fail |
| R0 | stock/stock | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 | +0.0 | pass |
| R1 | carve/stock | +9.2 | +2.4 | -1.3 | -0.5 | 3.3 | 9.2 | +0.0 | pass |

<!-- numcheck verbatim file=results/voldial/test/real_cells_arms.md -->
Identity of the F7 job's own volumes with the committed real cells (`results/corrfit_real/real_cells.csv`, largest absolute difference in mL): stock 5.12e-13, carve 5.12e-13, plane 2.84e-14.
C1, C2, C3 and R0 against `results/voldial/round2a/tables/g3.csv` (APE of the four cells, largest absolute difference in percentage points): 2.82e-13.

### 5.8 What the result does and does not show

Sources: `results/voldial/test/arms.csv`, `results/voldial/test/comparisons.csv`, `results/voldial/test/statements.json`, `results/voldial/test/dev_frozen_arms/arms.csv`.

In the words of A7 item 9: the TEST objects are scanned by the same simulator as the DEV objects. TEST can confirm, on food categories never used for a choice, the size of each arm's error and its difference to the shipped gate under the simulator's capture and noise model. It cannot show which estimator is right on real food at the owner's real standard capture: that is the question of the weighed session (`docs/REAL_SESSION_PREREG.md`), where the arms of A7 item 4 are added as descriptive secondary arms by a dated amendment before the first scan.

What the numbers of sections 5.2 to 5.6 say under that reading (nothing is chosen or recommended here):

1. *Size of the error.* At T0 with GT masks the score of C1 is 10.2 [6.7, 20.3] over all 28 items in 11 categories and 7.5 [6.7, 17.9] for 20 mL and above (24 items in 10 categories) (`arms.csv`); with the chain's masks 9.3 [7.1, 19.6] and 8.0 [7.0, 18.9]. The shipped gate R0 scores 17.1 [8.9, 30.1] and 16.6 [7.4, 25.8] with GT masks, 16.0 [8.3, 30.9] and 15.6 [7.9, 27.7] with the chain's masks (`arms.csv`).

2. *The target of 0.1* (statement (a)) is not met by C1 in any of the four rows (`statements.json`). The signed medians of C1 at T0 with GT masks are positive under both sensors (+10.2 / +6.1 over all items, `arms.csv`), and G1 is not met by C1 in the TEST table with GT masks.

3. *Difference to the shipped gate* (statement (b), `comparisons.csv`): with GT masks the interval of C1 - R0 includes 0, for all items (-6.8 [-10.3, +0.1]) and for 20 mL and above (-9.1 [-10.3, +1.0]), so the primary statement does not hold on TEST; the upper end for all items is +0.066. With the chain's masks the interval excludes 0 for all items (-6.7 [-10.3, -0.1]) and includes 0 for 20 mL and above (-7.6 [-10.2, +1.1]). These are the intervals as the scorer printed them and as A7 fixed the statements; the table in section 5.3 shows that the interval of one comparison in 48 excludes 0.

4. *C1 against plane closing* (statement (c)): no statement; C1 - C2 = +0.2 [-3.4, +3.7] with GT masks over all items (`comparisons.csv`). The arms C3, C4 and C5 are not separated from C1 either: no interval of C3 - C1, C4 - C1 or C5 - C1 excludes 0 in any of the eight contexts.

5. *TEST next to DEV* (section 5.6, GT masks, all items, T0): the score of C1 is 10.2 [6.7, 20.3] on TEST (28 items, 11 categories) and 7.0 [4.9, 14.8] on DEV (46 items, 21 categories); that of C2 is 10.0 [8.1, 17.3] and 7.7 [4.1, 12.1]; that of R0 is 17.1 [8.9, 30.1] and 16.1 [10.9, 22.7] (`arms.csv`, `dev_frozen_arms/arms.csv`). The signed medians of C2 (plane closing) are +8.2 / +3.5 on TEST and +0.7 / -0.1 on DEV.

6. *What is not shown.* Which estimator is right on real food. The four real cells of section 5.7 are two scans of two foods with a density-derived truth; they are development data and select nothing. Every TEST row has now been read: an arm or definition that is chosen after this section is not tested by these rows.

### 5.9 POST HOC (descriptive only: written after the scoring; no interval, no test, no choice, no recommendation)

Sources: `results/voldial/test/posthoc_category_medians.csv`, `results/voldial/test/posthoc_c1_largest_errors.csv`.

Population: GT masks, rung B, capture T0, all 28 items (the first TEST table). The two files are written by `pipeline/tools/voldial_test_posthoc.py` from `results/voldial/test/per_item.csv` (the scorer's per-item table; the tool stops if its medians of C1, C2 or R0 differ from `arms.csv`). **Per category** (11 categories; a category has one to three items, and the median of one or two items is those items' values):

**Table 5.9a.** TEST, GT masks, rung B, capture T0: per-category median APE and signed median of C1, C2 and R0, per sensor, with the number of items (`results/voldial/test/posthoc_category_medians.csv`; 28 items in 11 categories).

<!-- numcheck posthoc_categories file=results/voldial/test/posthoc_category_medians.csv -->
| category | items | C1 median APE ip / v3b | C2 median APE ip / v3b | R0 median APE ip / v3b | C1 signed median ip / v3b | C2 signed median ip / v3b | R0 signed median ip / v3b |
|---|---|---|---|---|---|---|---|
| avocado | 3 | 4.2 / 6.7 | 7.0 / 4.3 | 16.7 / 14.3 | +3.2 / +6.7 | -0.9 / +2.7 | +16.7 / +14.3 |
| bagel | 1 | 2.2 / 10.0 | 5.6 / 12.7 | 8.9 / 1.6 | -2.2 / -10.0 | -5.6 / -12.7 | +8.9 / -1.6 |
| baked potato | 3 | 5.2 / 1.4 | 8.1 / 3.0 | 11.6 / 13.4 | -5.2 / +1.4 | -8.1 / -0.8 | +11.6 / +13.4 |
| bell pepper | 3 | 33.9 / 20.3 | 33.7 / 18.9 | 39.2 / 28.1 | +33.9 / +20.3 | +33.7 / +18.9 | +39.2 / +28.1 |
| cabbage | 3 | 20.2 / 16.8 | 17.3 / 14.8 | 29.5 / 23.1 | +20.2 / +16.8 | +17.3 / +14.8 | +29.5 / +23.1 |
| cauliflower | 3 | 15.5 / 19.8 | 12.3 / 15.8 | 25.8 / 32.8 | +15.5 / +19.8 | +12.3 / +15.8 | +25.8 / +32.8 |
| chicken wings | 3 | 20.3 / 6.8 | 17.2 / 5.6 | 30.1 / 6.9 | +20.3 / -6.8 | +17.2 / -5.2 | +30.1 / -5.2 |
| egg | 3 | 4.4 / 6.4 | 7.5 / 8.4 | 5.8 / 1.9 | -4.4 / -6.4 | -7.5 / -8.4 | +5.8 / +0.9 |
| lychee | 1 | 6.1 / 6.7 | 2.6 / 11.2 | 17.5 / 8.5 | +6.1 / -6.7 | +2.6 / -11.2 | +17.5 / +8.5 |
| shrimp | 2 | 27.0 / 13.9 | 25.1 / 15.5 | 32.8 / 13.2 | +27.0 / +13.9 | +25.1 / +15.5 | +32.8 / +9.2 |
| tomato | 3 | 7.2 / 15.0 | 9.9 / 17.3 | 1.1 / 6.9 | -7.2 / -15.0 | -9.9 / -17.3 | +1.1 / -6.9 |

**The five items with the largest error of C1.** "Largest absolute error" is read in two ways, both listed (the column `ranking` of `posthoc_c1_largest_errors.csv`): by the larger of the two sensors' APE of C1 (the unit of the whole analysis), and by the larger of the two sensors' absolute error in mL.

**Table 5.9b.** TEST, GT masks, rung B, capture T0: the five items with the largest APE of C1 (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ape).

<!-- numcheck posthoc_top file=results/voldial/test/posthoc_c1_largest_errors.csv ranking=ape -->
| rank | scene | object | category | true volume (mL) | C1 APE ip / v3b | C1 signed ip / v3b | C1 absolute error (mL) ip / v3b | C2 APE ip / v3b | R0 APE ip / v3b |
|---|---|---|---|---|---|---|---|---|---|
| 1 | s998014 | metafood3d_Bell Pepper_new_bell_pepper_5 | bell pepper | 13.1 | 85.0 / 99.6 | +85.0 / +99.6 | 11.2 / 13.1 | 81.8 / 95.0 | 94.9 / 113.9 |
| 2 | s998063 | metafood3d_Shrimp_shrimp_3 | shrimp | 16.2 | 43.7 / 24.4 | +43.7 / +24.4 | 7.1 / 4.0 | 40.9 / 25.0 | 52.3 / 22.4 |
| 3 | s998013 | metafood3d_Bell Pepper_new_bell_pepper_3 | bell pepper | 12.7 | 33.9 / 13.0 | +33.9 / +13.0 | 4.3 / 1.6 | 33.7 / 18.9 | 34.6 / 2.9 |
| 4 | s998012 | metafood3d_Bell Pepper_new_bell_pepper_2 | bell pepper | 21.2 | 29.1 / 20.3 | +29.1 / +20.3 | 6.2 / 4.3 | 25.9 / 17.8 | 39.2 / 28.1 |
| 5 | s998020 | metafood3d_Cabbage_cabbage_3 | cabbage | 55.3 | 20.2 / 27.2 | +20.2 / +27.2 | 11.2 / 15.1 | 17.3 / 28.6 | 29.5 / 23.1 |

**Table 5.9c.** TEST, GT masks, rung B, capture T0: the five items with the largest absolute error of C1 in mL (`results/voldial/test/posthoc_c1_largest_errors.csv`, ranking ml).

<!-- numcheck posthoc_top file=results/voldial/test/posthoc_c1_largest_errors.csv ranking=ml -->
| rank | scene | object | category | true volume (mL) | C1 APE ip / v3b | C1 signed ip / v3b | C1 absolute error (mL) ip / v3b | C2 APE ip / v3b | R0 APE ip / v3b |
|---|---|---|---|---|---|---|---|---|---|
| 1 | s998011 | metafood3d_Baked_Potato_potato_6 | baked potato | 183.5 | 5.2 / 12.4 | -5.2 / +12.4 | 9.5 / 22.8 | 10.3 / 8.3 | 12.1 / 25.9 |
| 2 | s998008 | metafood3d_Bagel_bagel_5 | bagel | 218.5 | 2.2 / 10.0 | -2.2 / -10.0 | 4.8 / 21.9 | 5.6 / 12.7 | 8.9 / 1.6 |
| 3 | s998031 | metafood3d_Chicken_wings_wings_1 | chicken wings | 81.4 | 26.7 / 14.1 | +26.7 / -14.1 | 21.8 / 11.5 | 24.2 / 16.8 | 34.8 / 5.2 |
| 4 | s998022 | metafood3d_Cauliflower_new_cauliflower_3 | cauliflower | 79.2 | 20.6 / 26.4 | +20.6 / +26.4 | 16.3 / 20.9 | 16.7 / 23.1 | 32.9 / 37.0 |
| 5 | s998005 | metafood3d_Avocado_avocado_3 | avocado | 83.4 | 20.4 / 6.7 | +20.4 / +6.7 | 17.0 / 5.6 | 15.9 / 4.3 | 34.7 / 14.3 |

The two lists have no item in common. Three of the five items of Table 5.9b are the three bell pepper items of the TEST set, ranks 1, 3 and 4 (true volumes 13.1, 12.7 and 21.2 mL); the items of Table 5.9c are the larger items (true volumes 79.2 to 218.5 mL).

## A. Amendments (dated)

**A1 (2026-12-05, stage A, written before any EASY-single scan was built into a cell; implementation decisions and clarifications that section 0 left open; each is in code and covered by the synthetic-row tests; no EASY-single row has been read).**
1. *Guards at the family level.* The best level of a family and the keep rule of stage 2b (0.6) apply the rule of 0.7 (tolerance 0.3 points, fewest changed constants, then the distance from stock, then the plan order) WITHOUT G1 and G2, and so does the family-alone nested leave-one-category-out table of round 2a: one family seldom brings the signed median within +-2 %, so the guards would reject every level of every family. G1 and G2 act on the selection among whole configurations (the final selection, the folds of its leave-one-category-out evaluation, the pooled held-out predictions, all DEV items for the configuration to be frozen).
2. *Folds without an admissible candidate.* In a fold of the final procedure in which no candidate passes G1 and G2 the fold's choice is stock (the shipped configuration) and the report counts those folds; if no candidate passes on all DEV items the result is "no admissible configuration", reported with the unguarded ranking next to it.
3. *Configurations of the final selection* are the pairs (estimator, knob set) present in the rows of the capture (the stage-2a single-family sets and the stage-2b combined sets), evaluated on the items present in every configuration (the number of items dropped for that reason is reported).
4. *Saved-mask supply (`masks samdir`).* The saved masks of a chain run are given to `run_meal` up front. The stock setting of the SAM source is the automatic order, which this entry emulates with the maskless keywords of 0.3 (`support_local` False and `pose_refine_kw` of `eval.rmask_dev`); so on `samdir` the stock cell is NOT an unmodified call (the GT and the SAM-replay entries are). It is checked against the published volumes of the frozen arms (section 1). Masks first on the SAM-replay entry has no keyword and needs `samdir`.
5. *F2 size rule.* The frozen policy of MAIN/sizepolicy with its published parameters through `eval.size_policy.apply` (file `--size-rule`); the leave-one-category-out refit variant of 0.6 is not built in stage A.
6. *Cell builder.* An object (asset) may be on one side of the DEV / TEST split only (an error otherwise): suggested in `/home/nate/Thesis/COORDINATION.md` (CODEX, 2026-12-04 22:49 CST: keep asset groups together across development and final checks). The rows keep identity (scene, object, item), the true volume, the signed error in mL (`b_total_ml`), the estimator path (`gate_used`) and the support-plane error (`b_support_err_mm`).
7. *H1.* The log-log slope of |V - V_true| on V_true is an ordinary least squares fit over the items with a non-zero error; the offset-law slope is divided by 100 to give d* in mm.
8. *Not built in stage A:* F7 (its trigger needs round 1), F8 (read-out only), the leave-one-category-out refit variant of the size rule.
9. *"No wrapper" in 0.3 means no override of any value.* The capture wrappers of `eval.szp_run` (the plane-closing volume and the item heights) and `eval.surfbias_run` (the carve grid for the budget) are installed in every cell, exactly as in those studies; they only record. The identity gate (section 1) is what shows that they change nothing.
10. *Population of the identity gate.* Section 0.8 says "a few validation plates and older development plates": the gate uses 8 validation plates (4 whose stock gate chose carving, 4 plane closing, by scene id), 8 older development plates covering the four combinations of gate paths at T0 and T2, and the four real cells (`results/voldial/gate/`).
**A2 (2026-12-05, stage A, after an independent review of the harness by a fresh agent and a second gate round; written before any EASY-single scan was built into a cell; implementation readings and corrections of A1 and of section 0; no EASY-single row has been read).**
1. *Order of guards and rule (0.7).* G1 and G2 are cheap, computed on the DEV rows of every configuration, and define the ADMISSIBLE set: a configuration that fails either is removed BEFORE the 0.3-point band is formed, so the band is anchored on the best admissible score. The rule (fewest constants, then distance, then plan order) ranks the admissible set; its candidates are examined in that order and G3 (which needs extra runs) is checked sequentially on the first at most 5, each rejection re-applying the rule to the remaining admissible configurations; G4 is a label. The other reading (rule first, guards on the winner, re-applied after a rejection) differs in about 2 % of folds on random tables; the planner can ask for it.
2. *Distance.* The "relative distance over the non-stock knobs" of 0.7 excludes the estimator: an estimator other than stock is one changed constant (the count) and has distance 0.
3. *Stage 2b.* The combined knob sets are the subsets of at least two kept families (at most 11 per capture); a single kept family at its best level is its stage-2a knob set and is not run again. The shortlist (0.6) is run again at rungs P and NP with the budget on in a batch of its own (`skip_inapplicable` drops the refinement-order sets there: no refinement at P and NP), and its FIX / COMPENSATION labels (`fix_label`) are attached to the candidates of `select`.
4. *Budget rows and item ids.* `surfbias_run.score_scene` labels a budget row with the GROUND-TRUTH id of the item; that equals the pipeline item id only for GT masks. The first version attached rows by that id, which is wrong for the SAM source (31 of 52 budget rows of the first SAM-source gate batch sat on another item of the same scene; the volumes were right, and the gate then compared volumes only). Found by the independent review. Now: rows are re-keyed by the order of the kept items, a row whose own `v_final_ml` differs from the item's volume by more than 1e-9 mL is never attached (counted in the cell), the collector reports `budget_vs_run_volume_bad`, the gate script fails on it, and the SAM-source and replay gates were re-run (section 1.3).
5. *Error-cell stop (0.2) is in code.* `eval.voldial_collect` lists the groups (capture x sensor x rung x mask source x knob) with more than 2 % error cells (`error_groups`); `eval.voldial_score` needs `--report` (or an explicit `--no-report`) and stops on them unless `--allow-error-groups` is given.
6. *Splits.* The split of the scans table (the hand-off's split of the objects) is the authority in the collector: a cell labelled DEV whose scan is TEST there is dropped as a TEST row (the cell's own label stays in `split_cell`); `eval.voldial_scans_table` never defaults or guesses a split. The TEST gate compares the knob-set DEFINITION (the resolved settings) and the capture with the frozen file, not only the name; the frozen file lists, per configuration, name, capture, knob set with its overrides, estimator and an optional size rule.
7. *One-shot TEST scoring (0.7).* `test_once` scores the stock configuration (stock knobs, stock estimator) and each frozen configuration on its own capture (its knob set, its estimator, a size rule with its published parameters); "met" needs the median at most 5 % and the signed median within +-2 % under BOTH sensors, "met with confidence" also the upper end of the median interval at most 5 %.
8. *G4 and G3.* G4 reads only the validation plates (split VAL, capture T2, sensor ip, GT masks, rung B) and its items file goes through the same TEST refusal as every other file; G3 applies the candidate's estimator, a size rule included, to the real cells' own three volumes.
9. *Imputation is counted.* An estimator that falls back to the stock volume where a carve or plane volume does not exist (`eval.size_policy` convention) reports the number of such items (`n_imputed_with_stock`); the baseline tables of round 1 do not impute.
10. *Pairing.* The capture and rung-gap tables pair items by (object, item) on GT masks only (the ground-truth id is the item id there); the SAM source is compared by the recall of the ground-truth items (matched by scene and ground-truth id) and the number of SAM items per found item.
11. *Margin factor at rung NP.* At NP the depth noise estimate is below the 1 mm floor, so margin = floor for every factor at most 1: F5's margin factor cannot act at NP (reported by the harness, not an error).
12. *Wording of section 0 corrected.* The `scored` flag of `corrfit_run.build_rows` is "at least one ground-truth owner and a true volume above 1 mL"; the population additionally requires `n_gt` = 1 (the parenthesis of 0.2, "exactly one ground-truth owner", is imprecise; the population is what is stated here). The stock knob set resolves `refine_order` to the native order of the mask source (`masks_first` on GT and real masks, `automatic` on SAM), not to "source".
**A3 (2026-12-05 00:59 CST, by the planner, before any EASY-single volume was read; no EASY-single scan has been built into a cell, run or read by this track).**
1. The DEV / TEST split is by whole CATEGORY, not by object. Reason: an independent check (COORDINATION.md, CODEX entry of 2026-12-04 22:49 CST) asked that asset groups stay together across development and final checks. Rule: sort the 33 EASY categories (names as in results/mf3d/easy_categories.tsv) by sha256(category name + 'easy-split-v2'); the first 11 are TEST, the other 22 are DEV; every object follows its category. File results/voldial/easy_split_v2.tsv (category, object, scene id, DEV or TEST), committed with this amendment. The object-level split of results/mf3d/easy_split.tsv is void; it was never used for any volume. The dev / test lists on the cluster under the set's lists directory follow the void split and are not used: lists are built from the `all` lists and the v2 split.
2. The stage-A reading that the guards G1 and G2 define the admissible set before the 0.3-point band is formed (its amendment A2 item 1) is confirmed.
3. Family F5 gains the vote level that docs/LOW_RING.md tested for the T6 capture. Exact definition (docs/LOW_RING.md amendment (ii), "Carve vote threshold vs frame count", labelled variant family `<arm>_v2`): `foodscan.volume.CARVE_VOTE_FRAC` overridden at run time to 0, so that min_votes = max(2, ceil(0 x n_views)) = 2 for every scan length (the shipped 0.05 gives 2 / 2 / 4 at 24 / 32 / 64 frames, so the level is identical to the shipped setting for 24 and 32 frames); no file edited, fingerprint unchanged. In the harness it is the knob value `vote_frac` = 0.
4. Captures: all three captures of this set use the pose-noise flags of generator recipe v2, and the stock capture T0 is the steeper v2 orbit (elevation about 52 to 82 degrees); section 0.2's description of T0 is replaced by this fact. No rule changes.
5. Reported strata, added: produce (fruit and vegetables), bread and egg, meat and seafood; and objects below 20 mL (there are 14, six of them below 10 mL). The 5 % target is stated for all DEV items and, separately, for DEV items of 20 mL and above. The six open-licence objects have volume truth only.

*Worker's notes (not part of the planner's text; facts derived from the committed file).* The file `results/voldial/easy_split_v2.tsv` holds 79 objects in 33 categories: DEV 51 objects in 22 categories, TEST 28 objects in 11 categories. It is reproduced, and checked, by `python -m tools.voldial_split_v2 make|check` (hash of the name concatenated with the salt without a separator, UTF-8, hexadecimal digest ascending, the convention of the void split `easy-split-v1`; test `pipeline/tests/test_voldial_split_v2.py`); the tool reads only the columns `sid`, `object` and `category` of the objects table. The harness already accepts `vote_frac` = 0 (item 3); the lists of knob sets that `eval.voldial_cells knobs` writes still hold the 13 non-stock sets declared in 0.6 and change when round 2a is planned (whether F5 becomes the full 3 x 3 grid is the planner's call).

**A4 (2026-12-05 04:56 CST, by the planner, after round 1 was read; DEV data only; committed before anything of round 2 was run or computed).**
Round 2a evaluates the following, each on DEV objects only, at rung B, for both sensors, scored as section 0 says (median APE, signed median, 90th percentile; score = the worse of the two sensors' medians; every fitted constant leave-one-category-out; intervals clustered by category), for all items and for items of 20 mL and above, per capture.
(a) Offline, from the round-1 rows, no new run: (1) the estimator per capture: shipped gate, forced carve, plane closing; (2) family F9, new: the scale of the plane-closing underside correction, k in {0, 0.5, 0.75, 1 = stock, 1.25, 1.5, 2}, computed from the stored height-field terms if the rows hold them exactly, otherwise by a run-time override and a re-run; (3) blends in log space of plane closing and forced carve of the same scan, weight on plane closing w in {0, 0.25, 0.5, 0.75, 1}; (4) two-scan blends of the same object, which stand for one long scan in which each estimator uses the frames that suit it: plane closing at T0 with forced carve at T6, plane closing at T0 with the shipped gate at T6, plane closing at T0 with plane closing at T2, same weights; (5) families F3 and F4 applied offline to the forced-carve volume from its stored terms (raw carve, shell term, hidden-model term): hidden scale in {0, 0.25, 0.5, 0.75, 1, 1.5}, shell scale in {0, 0.5, 1, 1.5, 2}, jointly, per capture; (6) the rules P3 (plane closing below a forced-carve volume tau, tau in {10, 15, 20, 30, 40, 60, 80} mL) and P5 (plane closing below a median height h, h in {4, 6, 8, 10, 15, 20} mm) of the size study, through pipeline/eval/size_policy.py.
(b) New runs, ground-truth masks, T2 and T6: family F5, carve margin factor in {1.0, 0.75, 0.5} x vote fraction in {0 (the level docs/LOW_RING.md tested), 0.05 = stock, 0.10}: nine knob sets (stock is reused), with (a)(5) applied on top of each.
(c) The three best configurations of (a) and (b) per capture, and the shipped gate, with the chain's own SAM masks.
An offline recomputation is accepted only if it reproduces the stored volume at the stock setting to 1e-6 mL per item; otherwise that family is re-run through the harness. Nothing is chosen in round 2a: the planner applies the selection rule of section 0 after round 2b (family F7, being built) and before the TEST objects are scored once.

*Worker's readings of A4 (not part of the planner's text; written and committed before any round-2a number was computed; the facts come from the committed round-1 rows, `pipeline/foodscan/volume.py`, `hull_excess.py`, `run_meal.py` and `pipeline/eval/size_policy.py`; the only look at the data was the structure and identity checks of items 2 and 4).*
1. *Rows and populations.* The round-1 rows of the 46 scored DEV items, ground-truth masks, rung B, stock knob set: 46 items x 2 sensors x 3 captures = 276 rows (the 276 SAM-mask rows only in (c)). "All items" = 46 items in 21 categories; "20 mL and above" = true volume of at least 20 mL. Each population is selected, fitted and bootstrapped on its own items (`eval.voldial_stats`: B = 10 000, seed 20261206, the draws made once for the categories of the population). The rule of 0.7 is applied without G1 and G2 at the family level (A1 item 1); G1 and G2 are reported for the best setting of each family, in-sample and on the pooled held-out predictions, G3 on the four real cells.
2. *F9.* k is the factor on `UNDERSIDE_K` (0.20, k = 1 stock). The plane-closing volume is max(V_env - k W, 0.5 V_env) with V_env = `v_env` and W = `v_env` - `v_plane` the stock waste: this is `foodscan.volume.underside_corrected_ml`, linear in k and floored at half the envelope, so the stored terms give it exactly for every k when the stock waste is not at the floor. Found before any scoring: 2 of the 276 rows are at the floor (`v_plane` = 0.5 `v_env`: s998015 T6 v3b and s998045 T6 v3b); they are exact for k = 0 and k >= 1 and are re-run with a run-time override of the module global `foodscan.volume.UNDERSIDE_K` for k < 1 (a wrapper outside the deployed tree). F9 acts on the plane-closing estimator and on the plane-path items of the shipped gate.
3. *Blends.* log V = w log F(V_plane) + (1 - w) log F(V_other) with F(v) = max(v, 1 mL) (the convention of `eval.size_policy`) and w in {0, 0.25, 0.5, 0.75, 1}; w = 0 and w = 1 are the plain estimators (not floored). Two-scan blends pair the same item of the same sensor in two captures (key: scene, ground-truth item id, sensor): plane closing at T0 with the forced carve, the shipped gate or plane closing of the second capture (T6, T6, T2).
4. *F3 x F4 offline.* From the stored terms of the forced-carve run (budget columns `b2_carve_raw_ml`, `b2_shell`, `b2_hidden_model`, in mL; `b2` equals the run-1 budget on gate-on scans). The code subtracts the hidden volume from the volume that already has the shell term (`run_meal.carved`: `out = carve_shell_model_ml(...)`, `x = excess_ml(..., out)`, `out - x`), and the 'frac' excess is out x q with q independent of out, so the exact offline form is V(h, s) = max(raw + s x shell, 0.5 raw) x (1 - min(h q, 0.5)) with q = -hidden_model / (raw + shell); it is not additive in h and s (the interaction is (s - 1) x shell x q x h). At stock it reproduces `v_carve` to 1e-6 mL (checked on the 276 rows: largest difference 5.7e-14 mL). Non-stock settings are checked against re-runs of a sample (item 8). F3 and F4 act on the forced-carve estimator and on the carve-path items of the shipped gate.
5. *P3 and P5.* `eval.size_policy.apply` at the tau and h values of A4 (outputs floored at 1 mL inside the policy); tau and h are fitted leave-one-category-out like every other constant.
6. *Changed constants (the column of the ranked list).* One per non-stock knob value (hidden scale, shell scale, margin factor, vote fraction, F9 k), one for an estimator other than the shipped gate (forced carve, plane closing, a blend, P3, P5), one for a blend weight strictly between 0 and 1, one for the threshold of P3 or P5. The second scan of a two-scan blend is a capture, listed in its own column and not counted. Distance from stock for the tie-break of 0.7: |level - stock| / stock for knobs and for k, 0 for estimators, weights and thresholds.
7. *Best setting of a family, intervals, edges.* A family is the A4 grid of that family (F2, F9, blend, two-scan blend, F3 x F4, P3, P5, F5, F5 x F3 x F4) with the shipped gate always among the candidates. The best setting = the rule of 0.7 applied in-sample to all items of the population (tolerance 0.3 points, then fewest constants, then distance, then order); its LOCO score = the pooled held-out score of the same rule inside each leave-one-category-out fold, with the category bootstrap interval of the pooled held-out errors; paired differences = score of the setting minus score of the shipped gate and minus score of plain plane closing at the same capture (for a two-scan blend: the shipped gate and plane closing of the later capture, and plane closing at T0), same draws, the score being the worse sensor's median. G2 for a two-scan blend compares with the shipped gate of the later capture. A constant sits at a grid edge when the best level, or the level chosen in at least a third of the folds, is the first or the last of its grid (the blend weights 0 and 1 are the plain estimators and count as edges).
8. *New runs (b) and checks.* The eight non-stock F5 knob sets (margin factor 1.0 / 0.75 / 0.5 x vote fraction 0 / 0.05 / 0.10, minus stock) on the 46 DEV scenes at T2 and T6, both sensors, ground-truth masks, rung B, budget on (the stored terms of (a)(5) need it), code `948a9980` (the deployed identity-gated tree: no run-path file is changed for them), output root `r2a`; stock is reused from round 1. Checks, outside the tables: (i) F5 does not touch plane closing, so `v_plane` and `v_env` of every F5 cell must equal round 1's to 1e-9 mL; (ii) a verification sample of 16 DEV scenes (the floored cells, the plane-path cells, the cells with the largest shell and hidden terms, filled up by size) at T2 and T6, both sensors: the stock knob set must reproduce round 1 to 1e-6 mL, four F3 x F4 knob sets and one combined F5 + F3 x F4 set must equal the offline formula of item 4 to 1e-6 mL, and the wrapper run of F9 at k = 2 and k = 0.5 on the same sample (k = 0.75 and 0.5 on the two floored cells) must equal item 2; (iii) per F5 knob set the collection gate of round 1 (0 error cells, budget closure, budget rows carry their own item's volume). G3: the four real cells are run under the stock and the eight F5 knob sets (`eval.voldial_run real`), and for every other setting computed from the stored terms of `results/corrfit_real/real_cells.csv`.
9. *(c).* The same formulas on the 276 SAM-mask rows of round 1 give every offline configuration with SAM masks (two-scan pairs by scene, matched ground-truth id, sensor); a configuration that needs an F5 knob set gets SAM-mask cells at its capture under that knob set. Short list per capture (and per two-scan pair): the first three candidates of the rule of 0.7 applied in-sample to all items with G1 and G2 as admissibility (A2 item 1), plus the first three without the guards, without duplicates; the shipped gate is always reported.

**A5 (2026-12-05 05:28 CST, by the planner, after the three-scene wiring check of F7 was seen; DEV data only).**
Round 2b measures family F7 on the 46 DEV scenes of round 1: variants H_on_carve, H_only, H_deep and H_free; dilation d in {2, 4, 8} pixels; votes m in {1, 2, 3, 5, 8} (5 and 8 are added because a 64-frame capture has more misaligned views than three votes can absorb); captures T0, T2, T6; both sensors; rungs B, P and NP (P and NP say what better poses and clean depth would buy: they are diagnostics, selection uses rung B); ground-truth masks first, then the chain's own SAM masks for the settings that are short-listed. Also reported, per capture: log-space blends of the best H setting with plane closing of the same scan and of the T0 scan of the same object, weight on plane closing in {0, 0.25, 0.5, 0.75, 1}; and each variant's result for convex against concave objects (the convexity measure the study already uses) and for items of 20 mL and above. Every choice of (variant, d, m, weight) is evaluated leave-one-category-out. Six DEV scenes whose truth solid has interior surfaces (s998000, s998025, s998048, s998057, s998059, s998061: their truth VOLUME is exact, the split of their error into components is not) are flagged in every component table and the component tables are also given without them. Nothing is chosen in round 2b: the planner applies the selection rule of section 0 to rounds 2a and 2b together before the TEST objects are scored once.

**A6 (2026-12-05 05:31 CST, by the planner, after part (a) of round 2a was read; DEV data only; committed before the cells it adds are run).**
Family F5 gains the margin factor 0.25, at the three vote levels, for T2 and T6 (three more knob sets). Reason: the carve margin is max(1 mm, k x the scan's noise estimate), the noise estimate at rung B is 1.4 to 17 mm and includes the pose residual, so the lowest declared factor 0.5 still leaves margins of several millimetres at T6 (results/voldial/round2a/tables_a_offline/margin_floor.csv). The offline hidden x shell grid is applied on top of these knob sets as on the others.

*Worker's reading of A6 (not part of the planner's text; written and committed before any of its cells was run).* The three knob sets are `mk0.25_vf0`, `mk0.25` and `mk0.25_vf0.1` (margin factor 0.25 with vote fraction 0, 0.05 = stock and 0.10); everything else as for the other F5 sets of A4 (b): ground-truth masks, rung B, budget on, both sensors, the 46 DEV scenes at T2 and T6, code `948a9980` (the deployed identity-gated tree of batch r2a; no run-path file changed), so the new runs are 552 cells (`results/voldial/round2a/inputs_a6/`, built by `python -m tools.voldial_r2a_inputs --a6`; `summary_a6.json` has the counts). They are run as batch `r2a_mk25` (own output root and done marker, so that the cells file of the batch already running is not touched), with the four real cells for each of the three sets (the guard G3 of A4). The margin grid of the F5 family becomes {1.0, 0.75, 0.5, 0.25}, so A4 (b)'s "nine knob sets" become twelve (eleven non-stock) and 0.25 is the lowest value of the grid for the edge flags; "(a)(5) applied on top of each" means the same hidden x shell grid on each of the three new sets, from their stored carve terms, as for the others (the offline formula was checked against harness runs of five knob sets on the verification sample of round 2a, one of them a combined F5 x F3 x F4 set; the new sets get no harness run of their hidden x shell values). Nothing else of A4 changes.
**A7 (2026-12-05, planner; committed before any TEST scan, list, cell or row of EASY-single is opened by this track). The freeze for the one TEST scoring: the owner's choice, the arms, the statements.**

1. *What the declared procedure returns at the standard capture.* Every candidate that moves away from the shipped gate at T0 is rejected by a guard of section 0.7 as declared (round 2a, `ranked_all.csv`, `g3.csv`; guards on the leave-one-category-out predictions): plane closing at T0 passes G1 and fails G2 and G3; the blend of plane closing and the carve at T0 fails G1 and G3. The outcome of the declared procedure at T0 is therefore the shipped gate; it is scored as the reference arm R0. What the declared procedure returns at T2 and T6 is stated by the worker from `ranked_all.csv` in the reading below; no T2 or T6 configuration is frozen as a claim arm, because the owner's decision fixes the standard capture. The score at T0 uses the definition of 0.7 (the worse sensor's median APE, rung B, GT masks).

2. *The owner's decision.* On 2026-12-05 (about 07:10 CST, in the planner's session, after the results of rounds 2a and 2b were reported to him) the owner decided: "go with Blend of plane closing and carving, standard capture". The primary arm is therefore NOT the outcome of the declared procedure. It is the owner's choice of the family and of the capture; inside that family the weight is the pick of the rule of 0.7 on all DEV categories (in-sample; the family's grid is w in {0.25, 0.5, 0.75}): w = 0.75.
**C1 (primary) = BL|w0.75 at T0:** log V = 0.75 log F(V_plane) + 0.25 log F(V_carve), F(v) = max(v, 1 mL), V_plane = plane closing and V_carve = the forced carve of the same T0 scan, stock knob set (A5 item 3).
The summary the owner had been shown listed as "best blend" the blend of plane closing with the silhouette-vote carve of round 2b. The planner takes "carving" in the primary arm as the SHIPPED carve: it is the estimator that exists in the pipeline, it has numbers on the real scans, and at T0 the blends with either carve are the same within noise (in-sample 6.5 to 7.1 against 7.7 for plane closing; under leave-one-category-out 7.1 to 8.5 against 7.7, every interval of the difference includes 0). The silhouette-vote blends are scored as C4 and C5. The owner is told this in the planner's reply and can change the primary by a dated amendment before the TEST rows are read.

3. *What is known against C1, stated before TEST.* On the 46 DEV items (GT masks, rung B, T0): in-sample score 7.0 against 7.7 for plane closing and 16.1 for the shipped gate; under leave-one-category-out 8.5 [5.1, 14.8]; paired difference to plane closing +0.8 [-0.6, +3.3] (not better), to the shipped gate -7.6 [-10.9, -2.4]; signed median +3.6 % / +1.0 % (iphone_v2 / lidar_v3b: G1 fails); with the chain's masks 8.1 against 7.9 for plane closing. On the four real cells (APE in % against the weighed truth, a density-derived volume; order kiwi A, sweet potato A, sweet potato B, kiwi B; A = scan 20261017_212836, B = scan 20261017_213105): shipped gate 9.2 / 2.4 / 1.3 / 0.5; plane closing 5.3 / 1.7 / 12.2 / 11.3; C1 6.3 / 0.7 / 9.6 / 8.7; the blend with w = 0.5: 7.2 / 0.3 / 6.9 / 6.1. G3 fails for every arm that is not the shipped gate (worst excess over the gate 10.9, 8.3 and 5.6 points). The simulated set and the two real scans do not agree on which estimator is biased: at the simulated standard capture the forced carve is high (signed median +12.9 % / +10.7 %) and plane closing is unbiased (+0.7 % / -0.1 %); on real scan A plane closing is the closer one for both foods, on real scan B the carve is within 1.3 % and plane closing is off by 11 to 12 %. Two scans of two foods with a density-derived truth cannot settle this. C1 is a hedge between the two; it is not claimed to be more accurate than plane closing on simulated data. The guards G1, G2 and G3 are overridden for the arms of this amendment by the owner's decision (for G2 the planner adds the reason that a category median of one to three items is noise); every guard is still computed and printed on DEV and on TEST.

4. *Arms scored in the one TEST event* (all fixed here; nothing is chosen, changed or added after a TEST row is read):
   - C1 = BL|w0.75 at T0 (primary).
   - C2 = plane|stock at T0 (plane closing; the planner's proposal before the owner's decision; one changed constant).
   - C3 = BL|w0.5 at T0 (the geometric mean of the two estimators; the smallest worst-case error on the four real cells).
   - C4 = BS|on_carve|d8m8|w0.75 at T0 and C5 = BS|only|d2m1|w0.75 at T0 (the rule picks of round 2b at T0: blends of plane closing with the silhouette-vote carve).
   - R0 = stock|stock (the shipped gate) at T0, T2 and T6; R1 = carve|stock (the forced carve) at T0.
   - Read-outs without a claim: plane|stock and BL|w0.75 at T2 and T6.
   Every arm with GT masks and with the chain's masks (SAM 3 dump), both sensors, rung B; rungs P and NP as read-outs with GT masks.

5. *Endpoints and statements.* Per arm, capture, sensor and mask source: n, median APE, signed median, p90, mean, with category-clustered intervals (B = 10 000); the score = the worse sensor's median APE; populations "all TEST items" and "20 mL and above". Paired differences on the same items, category-clustered: C1 - R0 (the primary comparison), C1 - C2, C2 - R0, C3 - C1, C4 - C1, C5 - C1, each at T0. Statements, fixed now: (a) the target of 0.1 for C1 with GT masks: "met" when the median is at most 5 % and the signed median within +-2 % under both sensors, "met with confidence" when the upper end of the interval of the score is also at most 5 %, otherwise "not met"; the same statement is printed for C1 with the chain's masks, labelled "the pipeline as it runs"; (b) "C1 is better than the shipped gate at the standard capture on held-out categories" when the interval of the score difference C1 - R0 excludes 0 on the improving side with GT masks; printed also for the chain's masks; (c) no statement of the form "C1 is better than C2" (or the reverse) is made unless the interval of their difference excludes 0; the planner expects that it will not.

6. *TEST set and losses.* The 11 TEST categories of `results/voldial/easy_split_v2.tsv`: 28 objects in 28 scenes (three re-drawn: s998010, s998019, s998023; `docs/MF3D_SINGLE.md` 2.5). An item that an arm cannot score is handled by the loss rule already declared for the DEV rounds (the worker cites it in the reading); no scene is replaced.

7. *The five DEV scenes restored by the re-draw* (s998044, s998050, s998053, s998054, s998064; mango is a DEV category that rounds 1 to 2b did not have) are run under the arms of item 4 after this commit and reported as "DEV scenes added after the freeze"; they enter no choice.

8. *Real cells.* The four real cells are reported under every arm of item 4 in one table (C4 and C5 are run on them for the first time; the others are in `g3.csv`). They are development data and select nothing here.

9. *What TEST can and cannot show.* The TEST objects are scanned by the same simulator as the DEV objects. TEST can confirm, on food categories never used for a choice, the size of each arm's error and its difference to the shipped gate under the simulator's capture and noise model. It cannot show which estimator is right on real food at the owner's real standard capture: that is the question of the weighed session (`docs/REAL_SESSION_PREREG.md`), where the arms of item 4 are added as descriptive secondary arms by a dated amendment before the first scan.

*Worker's reading of A7 (not part of the planner's text; written and committed before any TEST list, cell or row was opened).* Facts come from the committed code (`pipeline/eval/voldial_score.py`, `voldial_stats.py`, `voldial_r2a.py`, `voldial_r2b.py`, `voldial_hull.py`, `voldial_common.py`), sections 0, 3 and A1 to A6 of this file, `docs/VOL_DIAL_F7.md` section 0 and the committed DEV tables. The only data looked at for this reading are those tables, `results/corrfit_real/real_cells.csv`, the category column of `results/voldial/round1/r1_items.csv` and the counts of the committed split file `results/voldial/easy_split_v2.tsv`; no TEST scan, list, cell or row was opened (the split file lists the TEST objects by name, as A3 committed it; only counts and the scene ids that A7 itself names were read). The numbers of A7 were checked by `pipeline/tools/voldial_a7_check.py` (output `results/voldial/a7_checks.json`); the machine-readable form of everything below is `results/voldial/frozen.json`.

1. *Rows, columns, knob set.* The scorer reads item rows in the format of `eval.voldial_collect` (`results/voldial/round1/r1_items.csv`, `round2b/r2b_items.csv`: one row per cell x item, key (sensor, scene, `gt_id`); the stock knob set, `knob` = stock). Columns used: `v_stock` = the shipped gate (the run with `volume = auto`); `v_carve` = the FORCED CARVE (run 2 with `volume = carve`, made when the gate chose plane closing; on gate-on scans it is the stock volume); `v_plane` = PLANE CLOSING with the underside correction (`foodscan.volume.underside_corrected_ml`, `UNDERSIDE_K` = 0.20, captured in every run by `eval.corrfit_dual_run.install_plane_capture`); `h_<variant>_d<d>m<m>_ml` = the raw F7 voxel volume (`eval.voldial_hull`); `true_vol_ml`, `category`, `split`, `capture`, `sensor`, `rung`, `masks`, `scene`, `gt_id`, `scored`, `n_gt`. "The carve" of C1 is `v_carve` of the T0 rows with the stock knob set, i.e. the SHIPPED forced carve with its shell model and its hidden-volume subtraction (scales 1.0), margin factor 1.0, vote fraction 0.05, as run in rounds 1 to 2b. A7 item 2 cites "stock knob set (A5 item 3)": A5 has no numbered items in this file (its point 3 in the worker's map `docs/VOL_DIAL_F7.md` 0.5 is about convexity); the phrase is read as the stock knob set of the round-1 cells (0.3: `refine_order` = the native order of the mask source, `hidden_scale` 1.0, `shell_scale` 1.0, `margin_k` 1.0, `margin_floor_mm` 1.0, `vote_frac` 0.05, no override of any value), which is what rounds 1, 2a and 2b ran for the stock rows. No other reading of that phrase would change an arm.

2. *The arms, at code level* (all with the stock knob set; the volume of an arm is a function of the columns of ONE row; `log_blend(a, b, w)` = `exp(w ln max(a, 1 mL) + (1 - w) ln max(b, 1 mL))`, which is `eval.voldial_r2a.log_blend` and `eval.voldial_r2b.log_blend` (same formula); w = 1 returns `a` unfloored). A missing or non-finite `v_carve` or `v_plane` is replaced by `v_stock` (`eval.voldial_score.est_volume`; counted).
   - **R0** = `stock|stock`: `est_volume(d, "stock")` = `v_stock`; T0, T2, T6.
   - **R1** = `carve|stock`: `est_volume(d, "carve")` = `v_carve`; T0.
   - **C2** = `plane|stock`: `est_volume(d, "plane")` = `v_plane` (the plane-closing column of the T0 rows); T0.
   - **C1** = `BL|w0.75` (round 2a's name: `blend|w0.75`): `log_blend(v_plane, v_carve, 0.75)`; T0. The forced-carve column is `v_carve` and plane closing at T0 is `v_plane`, both of the same T0 scan, same sensor, same rung, same mask source.
   - **C3** = `BL|w0.5`: `log_blend(v_plane, v_carve, 0.5)`; T0.
   - **C4** = `BS|on_carve|d8m8|w0.75`: `eval.voldial_r2b.log_blend(v_plane, h_on_carve_d8m8_ml, 0.75)`; T0. F7 setting: variant **H_on_carve** (the silhouette test on the survivors of the pipeline's own depth carve, after its owner filter: it can only remove volume), **d = 8 pixels** (mask dilation at full RGB width 1920), **m = 8 votes** (a candidate voxel is removed if it projects outside the item's dilated mask in at least 8 of the views in which it lies inside the image), the raw voxel volume (no shell model, no hidden-volume subtraction: `docs/VOL_DIAL.md` 3.1). Blend partner = plane closing `v_plane` of the SAME T0 scan; weight 0.75 on plane closing and 0.25 on the H volume.
   - **C5** = `BS|only|d2m1|w0.75`: `log_blend(v_plane, h_only_d2m1_ml, 0.75)`; T0. F7 setting: variant **H_only** (the silhouette test on the candidate set before any depth carve: the plane-closed solid cut by the silhouette hull, closed at the support surface and at the visible top surface, then the owner filter), **d = 2 pixels, m = 1 vote**, raw voxel volume; blend partner and weight as C4.
   - **Read-outs** (no claim): `plane|stock` and `BL|w0.75` on the T2 and T6 rows (the same functions on the rows of those captures: `v_plane` and `v_carve` of that capture's scan); R0 at T2 and T6.
   - Mask sources and rungs as A7 item 4: GT = ground-truth instance masks (rungs B, P, NP); SAM = the chain's masks (the SAM 3 dump replayed through `run_meal`, rung B only). Sensors: `ip` = iphone_v2, `v3b` = lidar_v3b (at rung NP the two give identical values by construction). The F7 columns come from cells run with `--hull`; the `f7` entry follows the forced-carve run when the scan has one, else the stock run of a gate-on scan (3.1). The run computes the raw H volumes of every (d, m) pair of its spec (a product grid): only the two columns named above are read by any arm.

3. *Populations.* "All TEST items" = `eval.voldial_score.prepare(rows, "TEST")` applied to the rows of one capture x sensor x rung x mask source: split TEST (the category-level split `results/voldial/easy_split_v2.tsv`), `scored` (at least one ground-truth owner and a true volume above 1 mL), `n_gt` = 1 (A2 item 12) and a finite `v_stock`; key (sensor, scene, `gt_id`). "20 mL and above" = the same with `true_vol_ml` >= 20 mL (`voldial_r2b.SMALL_ML`). Each population is bootstrapped on its own items: B = 10 000, seed 20261206, categories as clusters, the draws made once per set of categories and shared by every arm, sensor and statistic (`eval.voldial_stats.Boot`). APE = 100 |V - V_true| / V_true and signed error = 100 (V - V_true) / V_true on the unfloored volumes (0.4); p90 = numpy linear interpolation; score = the larger of the two sensors' median APE (the interval of a score = the percentile interval of the per-replicate larger median); a paired difference = per replicate score(A) - score(B) on the same items with the same draws. The six comparisons of A7 item 5 are differences of scores (primary reading); the per-sensor differences of medians are printed next to them as read-outs.

4. *The loss rule* (0.2, A1 items 2 and 3, A2 items 5 and 9, `docs/VOL_DIAL_F7.md` 0.2). (i) A row is in the population only if it is scored, has `n_gt` = 1 and a finite stock volume (the others are counted in `rows_unscored_or_dropped`, never imputed). (ii) A missing forced-carve or plane volume is replaced by the stock volume and counted (`n_imputed_with_stock`); a blend inherits that. (iii) An item without finite F7 volumes (no carve call, so no `f7` entry, or a non-finite value) is dropped from ALL arms of its context (capture x sensor x rung x mask source), so every arm of a table is scored on the same items, and the number dropped is reported (the rule of 2b; A1 item 3). (iv) A cell that crashes is an error cell: listed with its reason, never imputed; if more than 2 % of the cells of a group (capture x sensor x rung x mask source) are error cells the analysis of that group stops and the planner is told (0.2; A2 item 5, `error_groups`). (v) SAM masks: an item the chain did not find is counted (item recall) and is not in the error tables (0.2). (vi) No scene is replaced and no item is removed because of its error (A7 item 6).

5. *What the declared procedure of 0.7 returns, from the committed tables* (`ranked_all.csv`, and for the first candidates of the rule `ranked.csv`, `g3.csv`, `union_loco.csv`; the extract is `procedure_t2_t6` in `results/voldial/a7_checks.json`; GT masks, rung B, in-sample guards on all 46 DEV items for the frozen configuration, nested leave-one-category-out for the procedure). **T0**: as A7 item 1 says; `ranked_all.csv` shows that each of its 8 T0 rows other than the shipped gate (6 distinct configurations: `plane|stock` three times, `blend|w0.75`, `carve|stock`, `P3|tau80`, `P5|h10`, `stock|hs1.5_ss0`) fails G1, G2 or G3 under LOCO (the shipped gate itself fails G1 in sample, signed median +12.7 % / +10.5 %), so by A1 item 2 the procedure returns the shipped gate, and the nested procedure over all 89 configurations with the guards scores 16.1, the gate's value, with 1 of 21 folds leaving the gate (`union_loco.csv`). **T2, all items**: 0 of the 11 rows of `ranked_all.csv` pass G1 in sample, so none is admissible; `ranked.csv` has no first candidate of the rule with the guards; the nested guarded procedure over 749 configurations scores 13.2, the gate's value, with 0 of 21 folds leaving the gate: "no admissible configuration" (A1 item 2), i.e. the shipped gate (the best unguarded candidate is `plane|uk0.75`, 7.2 in sample, G1 fails). **T2, 20 mL and above**: also 0 of 11 admissible, no guarded first candidate; the nested guarded procedure scores 11.0 [7.2, 13.7] against the gate's 11.3, with 11 of 18 folds leaving the gate. **T6, all items**: the rows of `ranked_all.csv` that pass G1 and G2 in sample are the shipped gate (10.65), `P5|h20` (9.27) and `P3|tau15` (10.01), the last two equal to the gate on the real cells (G3 passes); in `ranked.csv` the first candidate of the rule with the guards is `stock|hs0.25_ss0_mk0.5_vf0.1` (four changed constants, in-sample 8.50, G1 and G2 pass) and it fails G3 (3.36 points over the gate on the real cells, `g3.csv`, limit 2), the third is `stock|hs1.5_ss2_vf0.1` (9.09, fails G3 by 3.92), the second is not among the rows `ranked.csv` keeps (12 rows and the references); the sequence beyond the third examined candidate is not in a committed table, so what the procedure finally returns at T6 (the first candidate that passes G3 within five, else a stop with a report, 0.7) is NOT stated here; the nested guarded procedure scores 11.6 [9.5, 16.9] against the gate's 10.65, with 21 of 21 folds leaving the gate. **T6, 20 mL and above**: admissible rows of `ranked_all.csv` are the gate (9.79) and `P3|tau15` (8.76, G3 passes); the first three guarded candidates of `ranked.csv` (`stock|hs1.5_vf0.1`, `stock|hs1.5_ss0.5_vf0.1`, `stock|hs1.5_ss1.5_vf0.1`, in sample 7.98, 7.85, 7.98) all fail G3 (by 2.86, 2.33, 3.39 points); the nested guarded procedure scores 10.2 [6.9, 18.6], 18 of 18 folds leaving the gate. None of this fixes a T2 or T6 arm (A7 item 1) and none of it changes the primary arm.

6. *Endpoints, guards, statements, as the scorer implements them* (`results/voldial/frozen.json`, keys `endpoints`, `comparisons`, `statements`). Per arm x capture x sensor x mask source x rung x population: n items, n scenes, n categories, median APE, signed median, p90, mean APE, each with its category-cluster interval; the score of the worse sensor with its interval. G1 = signed median within +-2 % under both sensors; G2 = no category whose median APE under R0 (same capture, sensor, mask source, rung) was below 10 % may end above 15 % under the arm (a category of one to three items: printed, overridden by A7 item 3); G3 is the guard of the four real cells and is printed in the real-cell table. Statement (a): "met" = the score (the larger median) is at most 5 % and the signed median is within +-2 % under both sensors; "met with confidence" = also the upper end of the interval of the score at most 5 %; otherwise "not met"; printed for C1 with GT masks (the target of 0.1) and with the chain's masks ("the pipeline as it runs"), for all TEST items and, separately, for 20 mL and above (A3 item 5), T0, rung B. Statement (b): "C1 is better than the shipped gate at the standard capture on held-out categories" iff the upper end of the interval of score(C1) - score(R0) is below 0 (GT masks, T0, rung B; printed also for the chain's masks and for 20 mL and above). Statement (c): "C1 better than C2" only if the upper end of the interval of score(C1) - score(C2) is below 0, "C2 better than C1" only if its lower end is above 0, else no statement.

7. *Where this reading adds to A7 without changing it.* The reference "A5 item 3" (item 1 above); R1 = `v_carve` with the stock fallback (on the four real cells the gate chose the carve in all four, so R1 equals R0 there); the primary comparison is a difference of scores; the run spec of the F7 columns is a product grid (item 2). Nothing in A7 contradicts A1 to A6; nothing here changes which estimator is the primary arm (C1).

**Numbers of A7 checked against the files** (`pipeline/tools/voldial_a7_check.py`, rows in `results/voldial/a7_checks.json`; "file value" is the file's value formatted the way A7 prints it; the paths are under `results/voldial/` except `results/corrfit_real/`). **64 of 64 checks match; mismatches: none.**

| A7 item | claim | A7 value | file and row | file value | match |
|---|---|---|---|---|---|
| 1 | plane closing at T0 passes G1 | True | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) g1_loco | True | yes |
| 1 | plane closing at T0 fails G2 | False | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) g2_loco | False | yes |
| 1 | plane closing at T0 fails G3 | False | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) g3_real | False | yes |
| 1 | the blend of plane closing and the carve at T0 fails G1 | False | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) g1_loco | False | yes |
| 1 | the blend of plane closing and the carve at T0 fails G3 | False | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) g3_real | False | yes |
| 1 | (not claimed in A7, for the record) the blend passes G2 under LOCO | True | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) g2_loco | True | yes |
| 1 | every T0 candidate of ranked_all.csv other than the shipped gate fails G1, G2 or G3 (guards on the LOCO predictions; G3 not computable counts as not passed) | True | round2a/tables/ranked_all.csv (gt, T0, all, all rows other than the gate) g1_loco, g2_loco, g3_real: 8 rows, failing 8: P3/tau80, P5/h10, blend/w0.75, carve/stock, plane/stock, stock/hs1.5_ss0 | True | yes |
| 2 | inside the family the rule's pick on all DEV categories (in sample) is w = 0.75 | blend/w0.75 | round2a/tables/families_best.csv (gt, T0, all, BL) best | blend/w0.75 | yes |
| 2 | the family's candidates: the grid w in {0.25, 0.5, 0.75} plus plane closing (w = 1), the forced carve (w = 0) and the shipped gate | 6 | round2a/tables/families_best.csv (gt, T0, all, BL) candidates | 6 | yes |
| 2 | in-sample score of the blends with either carve: lower end 6.5 | 6.5 | round2b/tables/f7_bs_best.csv (T0, B, all, gt) pick_score and round2a ranked_all insample_score: min {'BS on_carve d8m8 w0.75': 6.941, 'BS only d2m1 w0.75': 6.505, 'BS deep d8m5 w0.75 (not an arm)': 7.066, 'BL w0.75 (C1)': 6.971} | 6.5 | yes |
| 2 | in-sample score of the blends with either carve: upper end 7.1 | 7.1 | same: max | 7.1 | yes |
| 2 | plane closing in sample 7.7 | 7.7 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) insample_score | 7.7 | yes |
| 2 | LOCO score of the blends with either carve: lower end 7.1 | 7.1 | round2b/tables/f7_bs_best.csv loco_score and round2a ranked_all loco_score: min {'BS on_carve d8m8 w0.75': 7.126, 'BS only d2m1 w0.75': 7.246, 'BS deep d8m5 w0.75 (not an arm)': 7.062, 'BL w0.75 (C1)': 8.47} | 7.1 | yes |
| 2 | LOCO score of the blends with either carve: upper end 8.5 | 8.5 | same: max | 8.5 | yes |
| 2 | plane closing under LOCO 7.7 | 7.7 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) loco_score | 7.7 | yes |
| 2 | every interval of the LOCO difference to plane closing includes 0 | True | round2b f7_bs_best.csv loco_minus_plane_lo/hi and round2a ranked_all d_plane_lo/hi: {'BS on_carve': (-2.31, 3.97), 'BS only': (-2.57, 2.61), 'BS deep': (-2.1, 3.69), 'BL w0.75': (-0.63, 3.27)} | True | yes |
| 3 | 46 DEV items | 46 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) n_items | 46 | yes |
| 3 | (categories of the 46 items, for the record) | 21 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) n_cats | 21 | yes |
| 3 | in-sample score of C1 7.0 | 7.0 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) insample_score | 7.0 | yes |
| 3 | in-sample score of plane closing 7.7 | 7.7 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) insample_score | 7.7 | yes |
| 3 | in-sample score of the shipped gate 16.1 | 16.1 | round2a/tables/ranked_all.csv (gt, T0, all, reference stock/stock) insample_score | 16.1 | yes |
| 3 | C1 under LOCO 8.5 | 8.5 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) loco_score | 8.5 | yes |
| 3 | C1 under LOCO, interval lower end 5.1 | 5.1 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) loco_lo | 5.1 | yes |
| 3 | C1 under LOCO, interval upper end 14.8 | 14.8 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) loco_hi | 14.8 | yes |
| 3 | paired difference to plane closing +0.8 | +0.8 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_plane | +0.8 | yes |
| 3 | ... its interval lower end -0.6 | -0.6 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_plane_lo | -0.6 | yes |
| 3 | ... its interval upper end +3.3 | +3.3 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_plane_hi | +3.3 | yes |
| 3 | paired difference to the shipped gate -7.6 | -7.6 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_gate | -7.6 | yes |
| 3 | ... its interval lower end -10.9 | -10.9 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_gate_lo | -10.9 | yes |
| 3 | ... its interval upper end -2.4 | -2.4 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) d_gate_hi | -2.4 | yes |
| 3 | signed median of C1 +3.6 % (iphone_v2), LOCO | +3.6 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) loco_signed_ip | +3.6 | yes |
| 3 | signed median of C1 +1.0 % (lidar_v3b), LOCO | +1.0 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) loco_signed_v3b | +1.0 | yes |
| 3 | G1 fails for C1 (signed median outside +-2 %) | False | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) g1_loco | False | yes |
| 3 | with the chain's masks C1 scores 8.1 | 8.1 | round2a/tables/ranked_all.csv (gt, T0, all, BL blend/w0.75) sam_score | 8.1 | yes |
| 3 | with the chain's masks plane closing scores 7.9 | 7.9 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) sam_score | 7.9 | yes |
| 3 | forced carve signed median +12.9 % (iphone_v2), at T0 | +12.9 | round2a/tables/ranked_all.csv (gt, T0, all, reference carve/stock) loco_signed_ip | +12.9 | yes |
| 3 | forced carve signed median +10.7 % (lidar_v3b), at T0 | +10.7 | round2a/tables/ranked_all.csv (gt, T0, all, reference carve/stock) loco_signed_v3b | +10.7 | yes |
| 3 | plane closing signed median +0.7 % (iphone_v2) | +0.7 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) loco_signed_ip | +0.7 | yes |
| 3 | plane closing signed median -0.1 % (lidar_v3b) | -0.1 | round2a/tables/ranked_all.csv (gt, T0, all, reference plane/stock) loco_signed_v3b | -0.1 | yes |
| 3 | real cells APE in %, order kiwi A / sweet potato A / sweet potato B / kiwi B: shipped gate | 9.2 / 2.4 / 1.3 / 0.5 | round2a/tables/g3.csv (config stock/stock) ape_<scan>:<item> | 9.2 / 2.4 / 1.3 / 0.5 | yes |
| 3 | real cells APE in %, order kiwi A / sweet potato A / sweet potato B / kiwi B: plane closing | 5.3 / 1.7 / 12.2 / 11.3 | round2a/tables/g3.csv (config plane/stock) ape_<scan>:<item> | 5.3 / 1.7 / 12.2 / 11.3 | yes |
| 3 | real cells APE in %, order kiwi A / sweet potato A / sweet potato B / kiwi B: C1 (blend w0.75) | 6.3 / 0.7 / 9.6 / 8.7 | round2a/tables/g3.csv (config blend/w0.75) ape_<scan>:<item> | 6.3 / 0.7 / 9.6 / 8.7 | yes |
| 3 | real cells APE in %, order kiwi A / sweet potato A / sweet potato B / kiwi B: blend w0.5 | 7.2 / 0.3 / 6.9 / 6.1 | round2a/tables/g3.csv (config blend/w0.5) ape_<scan>:<item> | 7.2 / 0.3 / 6.9 / 6.1 | yes |
| 3 | G3 worst excess over the gate in points: plane/stock | 10.9 | round2a/tables/g3.csv (config plane/stock) worst_excess_points | 10.9 | yes |
| 3 | G3 fails for plane/stock | False | round2a/tables/g3.csv (config plane/stock) g3 | False | yes |
| 3 | G3 worst excess over the gate in points: blend/w0.75 | 8.3 | round2a/tables/g3.csv (config blend/w0.75) worst_excess_points | 8.3 | yes |
| 3 | G3 fails for blend/w0.75 | False | round2a/tables/g3.csv (config blend/w0.75) g3 | False | yes |
| 3 | G3 worst excess over the gate in points: blend/w0.5 | 5.6 | round2a/tables/g3.csv (config blend/w0.5) worst_excess_points | 5.6 | yes |
| 3 | G3 fails for blend/w0.5 | False | round2a/tables/g3.csv (config blend/w0.5) g3 | False | yes |
| 3 | on real scan A plane closing is the closer one for both foods | True | results/corrfit_real/real_cells.csv (n = all) /carve_ml/ and /plane_ml/ against truth_ml, scan 20261017_212836: carve {'20261017_212836:kiwi': 9.17, '20261017_212836:sweet potato': 2.38} plane {'20261017_212836:kiwi': 5.34, '20261017_212836:sweet potato': 1.72} | True | yes |
| 3 | on real scan B the carve is within 1.3 % | True | same, scan 20261017_213105: carve APE {'20261017_213105:sweet potato': 1.29, '20261017_213105:kiwi': 0.5} | True | yes |
| 3 | on real scan B plane closing is off by 11 to 12 % | True | same: plane APE {'20261017_213105:sweet potato': 12.2, '20261017_213105:kiwi': 11.33} | True | yes |
| 3 | (for the record) on the real cells the shipped gate chose the carve everywhere, so the forced carve equals the shipped gate there | True | results/corrfit_real/real_cells.csv (n = all) stock_ml == carve_ml | True | yes |
| 6 | TEST: 11 categories | 11 | results/voldial/easy_split_v2.tsv | 11 | yes |
| 6 | TEST: 28 objects | 28 | results/voldial/easy_split_v2.tsv | 28 | yes |
| 6 | TEST: in 28 scenes | 28 | results/voldial/easy_split_v2.tsv | 28 | yes |
| 6 | the three re-drawn scenes s998010, s998019, s998023 are TEST scenes | True | results/voldial/easy_split_v2.tsv | True | yes |
| 7 | the five restored scenes are DEV scenes | True | results/voldial/easy_split_v2.tsv | True | yes |
| 7 | the 46 DEV scenes of rounds 1 to 2b do not contain any of the five restored scenes | True | results/voldial/round1/r1_items.csv scene column (DEV rows) | True | yes |
| 7 | DEV: 51 scenes in 22 categories (46 in 21 before the re-draw) | 51 / 22 / 46 / 21 | results/voldial/easy_split_v2.tsv; round1/r1_items.csv | 51 / 22 / 46 / 21 | yes |
| 7 | mango is a DEV category that rounds 1 to 2b did not have | True | easy_split_v2.tsv (mango: ['s998050']) and round1/r1_items.csv categories | True | yes |
| 8 | C4 and C5 have not been run on the real cells before (no BS configuration in g3.csv or g3_f5_sets.csv) | True | round2a/tables/g3.csv and g3_f5_sets.csv config column | True | yes |
| 5 | bootstrap: B = 10 000 | 10000 | pipeline/eval/voldial_stats.py B_DEFAULT | 10000 | yes |
| 1 | (for the record) the arms at T0 of the F7 blends are the rule picks of round 2b: BS on_carve d8m8 w0.75 and BS only d2m1 w0.75 | d8m8/w0.75 / d2m1/w0.75 | round2b/tables/f7_bs_best.csv (T0, B, all, gt) pick_setting | d8m8/w0.75 / d2m1/w0.75 | yes |
