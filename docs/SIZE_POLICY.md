# SIZE_POLICY: choosing between space carving and plane closing by item size (track MAIN/sizepolicy)

Status: 2026-12-05 (stages 1 to 3 written 2026-12-04), MAIN/sizepolicy workers, stages 1 to 4 of 4 (declare, build and submit; run and identity gate; independent review applied; train rows, selection, tables, HOLD stage, matched poses). **Result: the stock gate stays, no candidate (section 3.1).**  **Section 0 was committed, together with `results/frozen2/hold_families.txt`, before any dual-estimator row of these sets was produced; it is not edited afterwards (changes are dated amendments in section A).** Stage 1 compared the stock volume of the sealed plates with the published volumes (the identity gate, 0.10) and read no forced-carve or plane-closing volume of any set.  Section 1 is the stage-1 record, section 2 the record of stages 2 and 3 (identity gate on all rows, the independent review and how it was applied); section 3 is the record of stage 4 (train rows, selection, tables, HOLD stage, matched poses) and holds the results.  Plates only (owner's rule).  Simulated scans only.  Development data only: the spent sealed set, the train development set, the validation plates, the 21 older development plates.  The new sealed set of track MAIN/seal2 is neither run nor read by this track.

## 0. Declared before any dual-estimator row of these sets was produced

### 0.1 Question and hypothesis

The pipeline has two volume estimators per item: **space carving** ("carve") and **plane closing** ("plane", with the underside correction). The shipped stage (`volume=auto`, the "stock gate") picks one of them per PLATE: carving when the scan has enough views, an azimuth gap of at most 210 degrees and a depth-noise estimate sigma of at most 12 mm, plane closing otherwise.

What is known before this note (read before the hypothesis was formed; sources in parentheses, none of it is re-derived here):
* On the sealed set 53 % of the items are below 20 mL; on the carve path the signed error of FROZEN-1 is about +32 % below 10 mL and about +4 % at 80 mL and above; five thin families (27 % of the items) hold 60 % of the over-estimate; the error in mL grows like volume^0.5, the signature of a fixed surface layer (`docs/CONFIRM_ANATOMY.md` sections 1 and 5; that note was exploratory and looked at ALL sealed rows).
* In simulation carving over-estimates (signed +17 to +19 %) and plane closing is nearly unbiased or slightly low (about -5 to -8 % on the 21 older plates); the studies never stratified by item size and held few small items (`docs/CORRECTION_REFIT.md` sections D, D.2, E.1, E.8, F.3 to F.5; the other session's table, commit 6d9593d8 of branch par-tracks, `results/par_posereal/dual.md`).
* On the only real scans (two weighed items, kiwi 90.5 mL and sweet potato 252 mL on two scans; the truth is mass over handbook density, not a measured volume) carving is right (signed +2 %, median absolute error 1.8 %) and plane closing is low (-5 %, 8.3 %) (`docs/CORRECTION_REFIT.md` F.3). Real and simulated evidence therefore agree for LARGE items (carving fine, plane closing a little low); the simulated over-estimate lives in SMALL and THIN items, where no real evidence exists yet.

**Hypothesis H_size.** A per-item rule that keeps carving for large items and moves small items to plane closing, or blends the two estimators in log space as a function of item size, removes most of the small-item over-estimate without hurting large items, and this holds across food families and both simulated sensor models. If it holds it becomes the volume stage of the next frozen configuration (FROZEN-2), to be confirmed once on a new sealed set and checked on real small foods in the weighed session. If it does not hold, the stock gate stays (0.8).

### 0.2 Rows

* **What is run.** GT instance masks (item id = GT id, merge none), oracle names, learned correction OFF, rung B (the scan's exported poses with the shipped in-run pose refinement), `foodscan` unchanged. Per scan directory ("cell") run 1 = the stock stage (`volume=auto`); run 2 = `volume=carve` forced, made when the stock gate chose plane closing (a cell on which the gate chose carving needs no second run: the forced volume equals the stock volume there, which the pre-flight of 0.10 re-checks to 1e-6 relative with `--force-all`). The plane-closing volume with the underside correction is captured in every run (the wrapper of `eval.corrfit_dual_run`). Code: `pipeline/eval/szp_run.py` (new; it reuses `corrfit_dual_run` and `volseg_run.run_one`), collector `pipeline/eval/szp_collect.py`, identity gate `pipeline/eval/szp_identity.py`, real cells `pipeline/eval/szp_real.py`; scripts `scripts/bouchet/szp_*`; tests `pipeline/tests/test_szp.py`. A new item column, `height_med_mm` (median height of the item's points above its support, from the same points and the same support call as the pipeline's own p95 and maximum height), is captured by a pure wrapper that adds a key and changes no volume.
* **A row** = one item of one cell. Policy inputs (the COMPLETE list; no policy of 0.5 uses anything else): the stock volume `geom_vol_ml` (Vs), the forced-carve volume `dual_v_carve` (Vc), the plane-closing volume `dual_v_plane` (Vp), and for P5 `height_med_mm`. Recorded in the rows but used by none of P0 to P6: the envelope volume, `f_footprint_cm2`, `f_height_mm` (p95 height) and `f_height_max_mm`, `height_mean_mm`, the plate's depth-noise estimate `dual_sigma_mm` and the gate margin, the frame count `n_frames`, the view statistics `f_s_view_*`, the carve block (`dual_hidden`, shell, hull features), the 119 stock features. **No generator label is an input**: family, category, recipe, mesh, shape kind, dish, and the convexity computed from the GT surface samples (`gt_convexity`) are used only to group, cluster and report. Anything that uses a recorded feature beyond the list above is not part of this declaration: it needs a dated amendment or is labelled exploratory.
* **Population of every table** ("scored items"): the published scorer's scored GT items, i.e. exactly one GT owner and a true volume above 1 mL (`scored` in the rows). Orphan and unscored rows stay in the rows file and are left out of every table; their number is reported. Per-item error: APE = 100 |V - Vt| / Vt, signed error = 100 (V - Vt) / Vt.
* **Floor and missing values.** Every volume that enters a logarithm, and every policy output, is floored at 1 mL: F(v) = max(v, 1 mL), the convention of `corrfit_run` (`FLOOR_ML`); the floor is part of every policy including P0 (the published, unfloored stock numbers are used only by the identity gate). If Vc is not finite (carving impossible) Vc := Vs; if Vp is not finite Vp := Vs; an item with a non-finite Vs is dropped from the tables and counted.

### 0.3 Sets, captures, roles

| set | plates | cells (celltag = SET_CAPTURE_SENSOR) | role | scans, lists |
|---|---|---|---|---|
| (a) spent sealed plates | 285 | A_T0_ip (stock capture), A_T2_ip (low-ring capture), both `iphone_v2`; A_T2_v3b (low-ring capture, `lidar_v3b` nominal) | FIT, without the HOLD families | `results/confirm/sealed/lists/{main,v3b_nom}`; lists and scans of `docs/CONFIRM_CAPTURE.md`, `results/confirmcap/` |
| (b) train development set | the plates of `$S/traincap/lists/train_plates_both.txt` once `$S/traincap/ctl/DONE` exists (plan: 150, `docs/TRAIN_DEV.md`) | B_T0_ip, B_T2_ip, B_T0_v3b, B_T2_v3b | FIT | `$S/nightgen2/gen/scans`, `$S/traincap/T2/scans`, `$S/traincap/var/v3b_nom/{stock,T2}` |
| (c) validation plates | 95 | C_T2_ip; the two repeat captures C_R2_ip, C_R3_ip (the 93 plates whose repeat passes its gates, `results/valrep/val_plates_rep{2,3}_ok.txt`; the scans exist) | CHECK | `docs/VAL_CAPTURE.md`, `docs/VAL_REPEAT.md` |
| (d) older development plates | 21 | D_T0_ip, D_T2_ip | CHECK | `docs/LOW_RING.md` (`$S/lowring/lists/plates21.txt`) |
| real cells | 2 scans, 4 item-scan cells | all frames, stored SAM 3 masks with the oracle names, `eval.szp_real` | CHECK (guard 3 of 0.8) | `docs/CORRECTION_REFIT.md` F.1 |

FIT rows = all rows of set (a) outside the HOLD families plus all rows of set (b); both are used for fitting with every capture and both sensor models pooled. Check sets = (c), (d), the HOLD items, the four real cells. The train development set is submitted when its capture has finished; the sets that are ready (a, c, d, real) are submitted first.

### 0.4 HOLD families

The unit is the **family** of the sealed metadata (`family` of `results/confirm/sealed/META.json`; merged categories such as `Green_Bean+Green_beans` are one family). The sealed set has 27 family units (33 foods, i.e. categories); every leave-one-family-out and every cluster of this note uses the family unit, so a merged family cannot straddle the FIT / HOLD boundary. Rule: sort the families by name, h(f) = sha256(f + "frozen2-hold-v1") (hexadecimal digest), the **11 families with the smallest h are HOLD** (`pipeline/tools/szp_hold.py`, derivation in `results/frozen2/hold_derivation.tsv`, the 11 names in `results/frozen2/hold_families.txt`):

Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito.

They hold 514 of the 1209 published scored sealed items (42.5 %; `results/frozen2/hold_derivation.tsv`, from the published rows, not from any dual row) and include three of the five thin families named in `docs/CONFIRM_ANATOMY.md` (asparagus, French fries, green beans); tortilla chips and bell pepper stay in FIT. Consequence, stated before any row exists: the FIT rows hold few thin items, so the fit has little to learn the thin regime from, and the HOLD scoring is a hard test (thin families never fitted on). The planner's notes speak of "11 of the 33 sealed families"; the sealed set has 27 family units, and the rule is applied as written to those 27 (a different count or unit is an amendment, which does not change which cells are run).

Use: items of HOLD families are excluded from every fit and every selection for FROZEN-2 (this track and later ones). Their rows are produced (they are items of the sealed plates) and are read only by the one scoring after the selection, labelled **"families not used for fitting"** (0.9). It is a weakened hold-out: an exploratory note has already looked at every sealed row, and plates are not removed from the FIT rows because they hold a HOLD item (only the items are excluded; removing the plates would remove almost every crowded plate). Train, validation and older-development families are disjoint from the sealed families, so HOLD concerns set (a) only.

### 0.5 Policies (label-free; s = the item's forced-carve volume Vc in mL)

| id | rule (output V; F = the 1 mL floor) | parameters (fitted) | grid |
|---|---|---|---|
| P0 | stock gate: V = F(Vs) (reference) | none | |
| P1 | always plane closing: V = F(Vp) | none | |
| P2 | one global log-bias: V = F(Vs) exp(b) | b | fitted (0.6) |
| P3 | size switch: V = F(Vp) if s < tau, else F(Vs) | tau | tau in {10, 15, 20, 30, 40, 60, 80} mL |
| P4 | smooth blend: log V = w log F(Vp) + (1 - w) log F(Vc), w = 1 / (1 + (s / tau)^k) | tau, k | tau as in P3, k in {1, 2, 4, 8} |
| P5 | height switch: V = F(Vp) if height_med_mm < h, else F(Vs) | h | h in {4, 6, 8, 10, 15, 20} mm |
| P6 | P4 plus one global log-bias: log V = (log V of P4) + b | tau, k, b | as P4, b fitted |

Parameter counts: P0 0, P1 0, P2 1, P3 1, P4 2, P5 1, P6 3. List order (used for ties): P0, P1, P2, P3, P4, P5, P6. P3 keeps the STOCK volume for large items (on a plate whose gate refused carving that is plane closing); P4 and P6 blend the FORCED-carve volume with the plane volume, so on such a plate a large item is carved by force (P4 is a blend of the two estimators, not of the stock choice). If height_med_mm is not finite P5 outputs F(Vs).

### 0.6 Fitting: leave-one-family-out over the FIT rows

* **Fit rows of a fold** = every FIT row (every capture and both sensor models pooled, T0 and T2 alike, scored items only) except the rows of the left-out family and the rows of every scene that holds an item of the left-out family (the leakage rule of `docs/CORRECTION_REFIT.md` D.2). One parameter set per fold, not per sensor model.
* **Objective.** The grid parameters (tau, k, h) are chosen to minimise the median APE of the policy over the fit rows of the fold; ties (equal to 1e-9 points) go to the earlier grid point in the order tau ascending, then k ascending (h ascending). A global log-bias b is the median over the fit rows of log(Vt / V) with V the policy output without the bias (P2: V = F(Vs); P6: V = the P4 output); for P6 b is computed for every (tau, k) grid point and the point is chosen by the median APE with its b applied.
* **Folds.** One fold per FIT family (16 sealed families outside HOLD plus the families of the train development set), every parameter refitted with that family left out; the out-of-fold output of every FIT row is the row's LOFO prediction. The policy that would be deployed is fitted once on all FIT rows (no family left out); its parameters are written down with the commit that freezes them.

### 0.7 Metrics and intervals

* Primary metric: **median per-item APE**; also the signed median and the means (mean APE, mean signed error).
* Intervals: 95 % percentile bootstrap, B = 10 000, seeded (numpy `default_rng`, seed 20261204 for family clusters and 20261205 for scene clusters), clusters resampled with replacement with all their rows, the same draws for every policy and for both sensor tables of a replicate (so differences are paired). Family-clustered and scene-clustered intervals are both reported; a scene cluster holds every capture and sensor model of one plate scene.
* Every policy is paired against P0 (stock gate) and against P2 (global bias): an earlier audit showed that the global bias, not "no correction", is the baseline to beat (`docs/CORRECTION_REFIT.md` D.2).

### 0.8 Selection, guards, failure

* **Score** of a policy = the WORSE (larger) of its leave-one-family-out median APEs on the out-of-fold FIT rows of the T2 capture under `iphone_v2` (cells A_T2_ip, B_T2_ip) and under `lidar_v3b` nominal (A_T2_v3b, B_T2_v3b).
* **Selection.** Among the policies whose score is within 0.5 points of the best score, the one with the fewest parameters is selected (ties: the earlier in the list of 0.5).
* **Success condition.** The selected policy must be P1, P3, P4, P5 or P6 and must beat P2 on the selection score with a family-clustered interval of (score of the policy minus score of P2) that excludes 0 on the improving side (upper end below 0). If the selection returns P0 or P2, or the condition fails, the result is the failure below.
* **Guards.** A selected policy that breaks one is reported as "selected, guard failed", and the next candidate is examined (the selection rule is applied again to the remaining policies; every examined candidate must meet the success condition and all guards). (1) Items with a true volume of 80 mL and above: the policy's median APE, LOFO, T2 rows, is not worse than P0's by more than 1.0 point under either sensor model. (2) The validation plates (C_T2_ip), with the policy fitted on all FIT rows: median APE not worse than P0's by more than 1.0 point. (3) The four real cells, same fit: the absolute percentage error against the weighed truth is not worse than P0's by more than 2 points on any cell (the real runs carry `height_med_mm`, so P5 is evaluable). (4) The signed median of the policy on the out-of-fold FIT rows of the T2 capture is within +-5 % under either sensor model.
* **Failure.** If no policy beats P2 on the selection score with a family-clustered interval that excludes 0 (and passes every guard), the stock gate stays and the note says so. Whether P2 beats P0 is then reported descriptively.
* **HOLD scoring**, once, after the selection: the policy the procedure ends with (the first candidate that meets the success condition and every guard; if none does, the best-scoring policy among P1, P3 to P6, labelled "not selected"), fitted on all FIT rows, is applied to the HOLD items (T2 and T0, both sensor models where cells exist) and compared with P0 and P2 as above, labelled "families not used for fitting". Nothing is chosen after it.

### 0.9 Reported without a rule

By true-volume band (below 10, 10 to 20, 20 to 40, 40 to 80, 80 mL and above) and by band of s; convex against concave items (convexity of the GT item against 0.8411, the cut of the published scorer); by family; T0 against T2; the median of three captures on the validation repeats (per item the median of the three per-capture policy outputs over the plates with three valid captures, `docs/VAL_REPEAT.md` section 8); rows produced under the other session's pose model matched to the real scans, if that session provides them (a rule that wins only under the simulator's poses is flagged **"simulator poses only"**: it is when its paired difference to P0 under the matched-pose rows does not exclude 0 on the improving side or has the other sign); by estimator path of the stock gate (carve plates against plane-closing plates); the number of items per band, per set and per capture next to every cell.

### 0.10 Identity gate, code identity, protocol of the runs

* **Gate (first, before any other use of a row).** On the sealed plates the stock volume of the new rows must reproduce the published GT-mask arms (arms GTM_T0 and GTM_T2 of `results/confirm/main/rows_items.csv`, column V_hat) per item: all published found items present, equal within 1e-6 mL = PASS; within 0.1 % = PASS with drift noted; anything else = STOP and report (it is not explained away). The gate path (`carve_used`), the pose-refinement mode and the true volume are compared too (a disagreement is a STOP). The same gate is applied to the validation plates (arm GTM_T2 of `results/frozen/val/rows_items.csv`), to the older development plates (`results/lowring/dev/items.csv`, rung B, V = gt_ml + total_ml) and to the real cells (`eval.szp_real check` against `results/corrfit_real/real_cells.csv`). Command: `python -m eval.szp_identity ...`; rule implemented and tested in `pipeline/tests/test_szp.py`.
* **Entry.** `eval.szp_run` has two ways to call the pipeline: `meal` (`volseg_run.run_one`, as `eval.corrfit_dual_run` does) and `main` (the call of the sealed run's GTM arms: `foodscan.main.run` with the plated stack, the sorted oracle name list and the learned correction patched off, as `eval.frozen_run.run_gt`). A pre-flight on six sealed plates (three whose published T2 path is carving, three plane closing, chosen by scene id), stock and T2 capture, runs both entries; the entry used for production is the first of `meal`, `main` that passes the gate (and whose forced-carve volume, run with `--force-all`, equals the stock volume to 1e-6 relative on the gate-on plates); it is decided by the gate only, never by a value of the new rows. Production is chained behind the gate job (`afterok`, `--kill-on-invalid-dep`): no production cell starts unless the gate passed. The setting that reproduces the published arms is stated in section 1 once known.
* **Code that ran.** A committed state is deployed to `$S/sizepolicy/code_<sha8>` (`scripts/bouchet/szp_deploy.sh`: `git archive`, the gitignored data copied from the volseg deploy, the two documents the seal hashes taken from the sealed commit c07844f3). No sealed file is edited (`scripts/famm_seal_check.py` before every commit); `python -m eval.frozen_config verify results/confirm/sealed/SEAL.json` is run on the deployment inside the gate job (`$S/sizepolicy/seal_verify.txt`), so the code that ran can be compared with the sealed run's copy `$S/frozen/code_c07844f3`. `OMP_NUM_THREADS = MKL_NUM_THREADS = OPENBLAS_NUM_THREADS = 1` as in the sealed run.
* **Jobs.** CPU only, Slurm prefix `szp_`, day partition, 2 CPUs and 12 GB per worker, work-stealing arrays over one cells file (a cell is claimed by `mkdir`, an existing cell JSON is skipped); every cell is run once; an exception makes an error row that stays and is listed (a re-run is only for an infrastructure failure, logged first). No GPU.

### 0.11 Limits known before the run

Simulated scans (iphone_v2 and lidar_v3b nominal) with GT masks and oracle names; real evidence is four cells of two weighed scans; the fit has few thin items outside HOLD (0.4); the sealed set was looked at by an exploratory note, so nothing here is a confirmation: a rule that survives is a candidate for FROZEN-2 and is confirmed once on a new sealed set and checked on real small foods in the weighed session.

## 1. Stage 1 record: build, submission, identity gate (written 2026-12-04 by the stage-1 worker; numbers from `/home/nate/data/foodseg_main/sizepolicy/gate/` and `$S/sizepolicy`, files produced by the jobs)

**1.1 Commits and the code that ran.** Section 0 and the HOLD list: `4b9329bd`. Tools: `0cf993f1`, `szp_cells.sh` fix `f2190034` (the published `rows_scenes.csv` has CRLF line ends; the first submission stopped inside the cells script, nothing was queued). The jobs ran from `$S/sizepolicy/code_f2190034` (a `git archive` of that commit plus the data copy of the volseg deploy): `python -m eval.frozen_config verify results/confirm/sealed/SEAL.json` on that deployment printed **"seal verified (810 files)"** (`seal_verify.txt`), i.e. every file of the sealed file list is byte-identical to the sealed run's, so the volume code that ran is the sealed run's. Later commits (`78584527` metadata join, `b80165f1` policy callables, `eb3cb0e4` study machinery, `67573360` real cells helper, and the `n_gt` fix) are local analysis code and were not needed by any job.

**1.2 Identity gate (pre-flight, rule of 0.10).** Six sealed plates (s990000, s990002, s990005, s990007, s990010, s990016: the first three by scene id whose published T2 path is carving and the first three whose path is plane closing), stock and T2 capture, both entries, `--force-all`:

| entry | capture | published arm | scenes | items | max abs difference | max relative | true volume, max abs | gate path and refinement mode | status |
|---|---|---|---|---|---|---|---|---|---|
| meal | A_T0_ip | GTM_T0 | 6 | 30 | 0.0 mL | 0.0 | 0.0 mL | all agree | **PASS** |
| meal | A_T2_ip | GTM_T2 | 6 | 30 | 0.0 mL | 0.0 | 0.0 mL | all agree | **PASS** |
| main | A_T0_ip | GTM_T0 | 6 | 30 | 0.0 mL | 0.0 | 0.0 mL | all agree | **PASS** |
| main | A_T2_ip | GTM_T2 | 6 | 30 | 0.0 mL | 0.0 | 0.0 mL | all agree | **PASS** |

Both ways of calling the pipeline reproduce the published GT-mask arms bit for bit on these plates (single BLAS thread), so no setting had to be found: the oracle-name list, the merge setting and the refinement order make no difference to the stock volume. On the gate-on plates the forced-carve volume equals the stock volume (30 items, max relative difference 0.0, both entries), so a gate-on cell needs no second run. The entry chosen by the rule is the first that passes, **`meal`** (`volseg_run.run_one`, the call of `eval.corrfit_dual_run`); `$S/sizepolicy/out/ENTRY` holds `meal PASS`. The four real cells (`eval.szp_real`, all frames) reproduce the committed cells `results/corrfit_real/real_cells.csv`: **PASS**, 4 cells, largest difference of the stock, carve and plane volumes 5.7e-13 mL. On the first 54 production cells to finish (20:43 CST; no error cell) the same comparison with the published tables gave **PASS**, difference 0.0 mL, true volumes, gate paths and refinement modes equal: sealed stock capture 12 plates / 56 items against GTM_T0, sealed T2 capture 12 plates / 64 items against GTM_T2, validation T2 5 plates / 26 items against GTM_T2 of `results/frozen/val`, older development T0 2 plates / 8 items against `results/lowring/dev/items.csv` (file `first_cells_identity.txt` next to the gate reports). The gate on every scene of every set (sealed 285 x 2, validation 95, older development 21 x 2) is the first step of stage 2.

**1.3 What stage 1 read.** The identity statistics above (stock volume against the published volumes, the equality of forced-carve and stock volume as a relative difference) and error counts. No forced-carve or plane-closing volume of any set was read or printed; the cell JSONs hold them and were opened only by the gate code.

**1.4 Runs submitted (2026-12-04 21:19 EST).** CPU only, prefix `szp_`: pre-flight 35767747 (array 0-5), gate 35767748, production 35767749 (array 0-39, afterok on the gate), marker job 35767750 (`$S/sizepolicy/out/DONE_ACD`), real cells 35767751 and check 35767752. Production = 1178 cells: A_T0_ip 285, A_T2_ip 285, A_T2_v3b 285, C_T2_ip 95, C_R2_ip 93, C_R3_ip 93, D_T0_ip 21, D_T2_ip 21. At 21:40 EST all 40 workers were running, 13 cells were finished, none was an error (`cluster_eta.sh`: no estimate yet). The train development set (B_*) is submitted when its capture is done (command in the hand-off file).

**1.5 Differences from the other session's `par_dual` job (the join with its matched-pose rows).** (1) Runner: `eval.szp_run` (new) against the unchanged `eval.corrfit_dual_run`; the same `volseg_run.run_one` call (rung B, GT masks, oracle names, correction off) and the same plane-closing wrapper; additions: the `height_med_mm` capture, a failed forced-carve run keeps the stock rows, no manifest is read. (2) BLAS threads: 1 here (the sealed run's condition), 2 there; both reproduce the published rows exactly. (3) Population: both use scored items with exactly one GT owner and a true volume above 1 mL, the true volume being `target_ml` of the GT match (equal to the published `V_g` where one exists: checked by the gate to 1e-9 mL). (4) Floor and missing values: the policies of 0.5 floor every volume at 1 mL and replace a non-finite carve or plane volume by the stock volume; the other session's tables use unfloored volumes and drop items with a non-finite volume (counted). (5) Cell sets: here the simulator's own poses (C0) on the sealed, train, validation and older-development plates; there RF and G (and C0 on 16 sealed scenes). (6) Size bands: here below 10, 10 to 20, 20 to 40, 40 to 80, 80 mL and above; there 20 to 40 and 40 to 80 are merged.

**1.6 Differences from the brief, and what the planner should know.** (a) HOLD: 27 family units, not 33 (0.4). (b) `height_med_mm` is a new captured column (P5 needs it; the older rows have only the p95 and the maximum height). (c) The real cells were re-run (2 jobs) because guard 3 needs the median height of the four cells. (d) The `main` entry exists only as the fallback the gate could have chosen; it was not needed. (e) Production is chained behind the gate, so no production cell existed before the gate passed.

## 2. Stages 2 and 3: identity gate on all rows, the independent review, the review applied (written 2026-12-04 by the stage-3 worker; numbers from `/home/nate/data/foodseg_main/sizepolicy/gate/`, `collect/ACD_report.json`, the layout columns of the collected rows, the `check` stage of `eval.size_policy_run` on a structural replica, and the mutation log; no policy output of any real row was computed, nothing was fitted, selected or tabulated; the train development set, cells B_*, is not collected yet)

**2.1 Production (sets A, C, D).** `szp_run` 35767749 (40 tasks) and `szp_done` 35767750 completed: `out/DONE_ACD` = 1178 cells, 1178 ok, 0 error cells, 0 missing. Collector report: sealed A_T0_ip 285 scenes / 1209 items, A_T2_ip 285 / 1208, A_T2_v3b 285 / 1207; validation C_T2_ip 95 / 381, repeats C_R2_ip 93 / 371 and C_R3_ip 93 / 372; older plates D_T0_ip 21 / 66 and D_T2_ip 21 / 66; every item scored. Stock gate path (layout column `gate_used`): 3731 carve-path rows and 1149 plane-path rows. The deployed code printed "seal verified (810 files)".

**2.2 Identity gate on every scene (rule 0.10; `eval.szp_identity`, reports in `gate/`).**

| set | cell | scenes graded / published | items | max abs difference (mL) | max relative | true volume, max abs (mL) | missing, path, refinement mismatches | status |
|---|---|---|---|---|---|---|---|---|
| sealed plates (GTM_T0 of `results/confirm/main`) | A_T0_ip | 285 / 285 | 1209 | 2.8e-14 | 2.2e-16 | 2.8e-14 | 0, 0, 0 | **PASS** |
| sealed plates (GTM_T2) | A_T2_ip | 285 / 285 | 1208 | 2.8e-14 | 2.1e-16 | 2.8e-14 | 0, 0, 0 | **PASS** |
| validation plates (GTM_T2 of `results/frozen/val`) | C_T2_ip | 95 / 95 | 381 | 2.8e-14 | 2.0e-16 | 1.4e-14 | 0, 0, 0 | **PASS** |
| older plates (`results/lowring/dev/items.csv`) | D_T0_ip | 21 / 21 | 66 | 8.6e-12 | 1.4e-13 | 2.8e-14 | 0, 0, 0 | **PASS** |
| older plates | D_T2_ip | 21 / 21 | 66 | 5.7e-12 | 5.8e-14 | 2.8e-14 | 0, 0, 0 | **PASS** |
| real cells (`eval.szp_real check`) | 4 cells | | | 5.7e-13 | | | 0 missing | **PASS** |

The cells without a published counterpart (A_T2_v3b, the repeats C_R2_ip and C_R3_ip, and the train cells B_*) are graded by structure checks only; they are part of the `check` stage of the driver since stage 3 (`size_policy_run.structure_checks`: `gate_used` against `dual_path_plane`, the forced-carve volume equal to the stock volume on the carve path, one runner entry and one commit). What stage 2 read: identity statistics, structure counts, recipe, family and HOLD counts.

**2.3 The independent review (reviewer agent, 2026-12-04, before any fit; file `/home/nate/data/foodseg_main/sizepolicy/review_stage2.md`).** 13 findings: two that would give a wrong result if triggered (1: the "all FIT rows or none" rule was only a cell-tag check; 2: the HOLD flag rested on an exact string match that nothing verified); eight that concern readings of the declaration that the review found undetermined or arithmetic at a limit (3 order of the decision, 4 how (b) is evaluated, 5 the success condition, 6 HOLD discipline, 7 the leakage rule, 9 P5 on the other session's rows, 11 the floor of s, 12 boundary arithmetic), settled by the planner in A4; three declared outputs that were missing or weak (8 the recipe split, 10 the C0 cross-check, 13 reporting and provenance). The reviewer also ran 79 rule-violating mutations on the stage-2 code: 24 were caught by its tests and 55 survived (3 of them no-ops or equivalent), and listed the tests that assert less than they appear to.

**2.4 The review applied (stage 3, before any fit).** Amendment A4 was committed first (`e9398755`, 22:52 CST, before any change of code); the code and tests are in `fc541bd1`, `f212ee65`, `8a36767a`, `3d0fa680`, `c0f18573`, `a5e70d4e`, `b33f0b11` and `060e3173` (the study code of the real run is the code of `b33f0b11`). Per finding:
1. Completeness: `check_inputs` refuses unless the three sealed cells hold the same 285 scenes, the four train cells hold exactly the scenes of the accepted list with its done marker COMPLETE, the collector reports (run with their cells file) list no missing cell and describe the cells of the rows, and the identity gates passed for every set used; error cells are listed in `rows_summary.json`.
2. HOLD list: read with stripped names, exactly 11 distinct units, all units of the sealed set (27 sealed units, 16 FIT units remain); the family unit is one function for every set (the category of an item, case, spaces and underscores ignored, looked up in the sealed, validation and train summaries; a category in two units is an error); HOLD item counts per set and per cell are in `rows_summary.json` (by layout: A_T0_ip 514, A_T2_ip 513, A_T2_v3b 512 items, none in the validation cells, D_T0_ip 1 and D_T2_ip 1: the older plates hold one item of the unit Peach, which A4 (3) puts in the HOLD stage).
3. to 6., 9., 11. (the readings of A4): one reading only in `decide`, `selection.json`, `stage_hold` and `stage_par` (no R1 / R2); (b) as the larger of the two sensor models replicate by replicate with replicates that lack a band dropped, counted and the 10 % rule; (a) and (b) evaluated once on the candidate; the HOLD stage runs once, after the decision files are committed, scores P0, P2 and the candidate only, and refuses a second run; HOLD items of every set leave the rows right after the join (counts kept) and are loaded only by the HOLD stage and by the cross-check, which uses them in its pass / fail counts and lists none; P5 on the other session's rows is not evaluable when more than 5 % of them lack the height; s = F(Vc). Two readings that A4 does not spell out are implemented as follows and pinned by tests: after a guard failure the selection rule is applied to the remaining policies with THEIR best score (the 0.5-point window moves with the best remaining score); when the procedure ends with P0 (no candidate) the HOLD stage scores P0 and P2 only (A4 (3), "only"; the fallback of section 0.8 to the best-scoring size rule is superseded).
7. Leakage rule: the scene map comes from all collected rows before any usability filter (`scene_family_map`); a map that lacks a fold family is an error.
8. The recipe split (A3) is in the band-balanced table (pooled, v1, v2 with the same family draws), in the HOLD tables, and every pooled table equals the sum of its recipes (tested).
10. Cross-check: tolerance max(1e-6 mL, 0.1 %) in two tiers (PASS, PASS_DRIFT, FAILED), non-finite and true-volume mismatches fail, the `set` column is part of the key, a failed cross-check labels the tables "cross-check failed, not used for the flag" and leaves the flag undecided, RF and G rows without C0 rows give a clean message, dropped rows are counted, RF on a v2 plate and PAR's own recipe field against the metadata join are asserted, the deployed (not out-of-fold) parameters are stated.
12. Boundary arithmetic: `select`, the four guards and the grid tie rule are inclusive with the tolerance 1e-9 (the grid takes the earliest point within 1e-9 of the minimum).
13. Reporting: dropped rows by reason (a partition), imputed values, error cells and HOLD counts in `rows_summary.json`; scene- and family-clustered intervals for every table and group; the commit id, the hash of every study source file and of the FIT rows in `selection.json`, checked again by `tables`, `hold` and `par`; the list-name check for the three-capture table; ordered size bands; `usable` requires `n_gt`; `test_size_policy_run.py` and the report, run, par and md modules are committed.
Also: `szp_submit.sh` with a single-letter group no longer truncates its cells file (it stops on an empty file; tested in a dry run with a stub `sbatch`).

**2.5 Tests and mutation check.** Tests before / after: `test_szp.py` 17 / 23, `test_size_policy.py` 6 / 46, `test_size_policy_study.py` 20 / 47, `test_size_policy_run.py` 10 / 62, `test_szp_submit.py` 0 / 8 (53 / 186), synthetic rows only; the tests of the rules compare the code with explicit item-by-item and resample-by-resample computations written in the tests. Own mutation campaign (list, runner and logs in `/home/nate/data/foodseg_main/sizepolicy/review_stage3/`, 224 rule-violating mutations of the decision-relevant lines: policies and fit, roles and rows, leave-one-family-out, selection, bootstrap, band-balanced error, guards, the decision procedure, HOLD handling, completeness and gates, cross-check and flag, metadata join, submit script): 220 caught, 4 equivalent (the floor of s cannot move a band edge of 10 mL and above; the fold's own scenes are in the scene map of all rows; a candidate that reaches (a) and (b) has passed every guard, so the second branch of (b) is "P2 fails a guard"; RF rows are all on v1 plates, so its "all" and "v1" tables are one; each of the four is stated by a test). In the first full pass 14 of 162 mutations survived, in the second 11 of 211, in the third (after the independent read of 2.7) 6 of 225 with 3 specifications outdated by the fixes; each survivor got a test or is one of the four.

**2.6 Dry run of the driver** (builder, script and log in the same directory). On a structural replica (the real plate layout of the four sets and the real metadata, every volume synthetic; built from layout columns only, no real volume was loaded), at B = 10 000 and the final study code (`b33f0b11`): `check` 0.3 s, `select` 39 s, `tables` 246 s, `hold` 97 s, a second `hold` refused, `par` 9 s (C0 cross-check PASS first), `md` 0.5 s; HOLD-family names appear only in the HOLD tables after the HOLD stage. The output holds no real volume.

**2.7 Independent read of the code against A4 (a fresh reviewer agent, read-only, synthetic data only, after `a5e70d4e`).** Verdicts: A4 points 4, 6 and 7 and points 1 (i), (ii), (iv), (v) exact, the rest exact with the remarks below; no trace of a two-reading output; a differential test of `decide()` against the reviewer's own reading of A4 (1) and (2) on 4000 random contexts found no mismatch; 49 mutants of its own: 39 caught, 10 survived. Applied in `b33f0b11` and `060e3173`: the cross-check maxima are taken over the non-HOLD items (a maximum is not a count), every band-balanced interval (per sensor model, larger of the two, differences) uses the one set of kept replicates, a gate report must carry both scene counts, a selection made with dirty or unknown code is refused by `tables`, `hold` and `par`, and tests for the window re-anchoring, the printed per-sensor numbers and dropped replicates, the HOLD stage at stage level (deployed parameters, verification of the selection), the check-set tables (deployed parameters), and that no output before the HOLD stage depends on a HOLD volume (every file of check, select, tables, par and md is byte-identical when all HOLD volumes are multiplied by 3). The reviewer's own mutant specifications (50 files, 49 effective) were run again against the final code: 49 caught, 1 survivor that is a no-op by construction (old text = new text). Readings that the reviewer found open and that stay as implemented (for the planner to confirm): (i) the 0.5-point window is re-anchored on the best remaining score after a guard failure (A4 (1) (iii), "applied again to the remaining policies"); (ii) with no candidate the HOLD stage scores P0 and P2 only; (iii) the train done marker must start with COMPLETE (the train track's convention; A4 (8) says "present"); (iv) the 5 % rule of A4 (5) counts all rows of one condition of the other session's table; (v) guard 1 cannot pass when a table has no item of 80 mL or more.

## 3. Stage 4: train rows, selection, tables, HOLD stage, matched poses (written 2026-12-05 by the stage-4 worker; every number is read from `results/sizepolicy/` (written by `eval.size_policy_run`, study code of `b33f0b11`) or from the collector, wait and gate files under `/home/nate/data/foodseg_main/sizepolicy/`; the complete tables are `results/sizepolicy/RESULT_TABLES.md`, the CSV files next to it hold every cell)

**3.1 Result, in the declared words.** `decision (A4): the stock gate stays`; `candidate: none`. Step of A4 (1) that decided it: (ii), reached after (iii) had removed 6 policies: the selection rule returned P1, P6, P3, P5, P2, P4 in this order and each broke at least one guard ('selected, guard failed'); after the last removal the selection rule returned P0 and the procedure ended. There is no candidate, so the success condition (a) and (b) of A2 was not evaluated; the HOLD stage scored P0 and P2 only (A4 (3), note A5 (2)); the flag 'simulator poses only' has no candidate to flag. `decision.txt` as written (committed before the HOLD stage ran):

```
decision (A4): the stock gate stays
  examined P1 (score 12.70; guards 1100): selected, guard failed: real, signed; removed, the selection rule is applied again to the remaining policies
  examined P6 (score 12.50; guards 1001): selected, guard failed: validation, real; removed, the selection rule is applied again to the remaining policies
  examined P3 (score 14.20; guards 1110): selected, guard failed: signed; removed, the selection rule is applied again to the remaining policies
  examined P5 (score 14.66; guards 1110): selected, guard failed: signed; removed, the selection rule is applied again to the remaining policies
  examined P2 (score 15.36; guards 0001): selected, guard failed: big, validation, real; removed, the selection rule is applied again to the remaining policies
  examined P4 (score 15.45; guards 1100): selected, guard failed: real, signed; removed, the selection rule is applied again to the remaining policies
  examined P0 (score 16.90; guards 1110): the selection returned P0: the procedure ends
  candidate: none
  reason: the selection returned P0 (no other policy is better than the stock gate by more than 0.5 points): the stock gate stays
  the HOLD stage scores: P0, P2
```

In the lines above the four digits after `guards` are guards 1 to 4 (big = items of 80 mL and above, validation, real, signed) with 1 = passed; they agree with the guard table of 3.3.

Note on the `reason` line: `decide()` (`size_policy_study.py`) writes this one sentence whenever the selection returns P0. Here P0 was returned after the removals listed above it, and the parenthesis 'no other policy is better than the stock gate by more than 0.5 points' holds for the policies still in the list at that point (none), not for the ones removed (every one of them has a lower selection score than P0 by more than 0.5 points, 3.3). The decision follows A4 (1) as written; the sentence is left as the code wrote it (a change of study code changes the code hashes that `tables`, `hold` and `par` compare).

**3.2 The train rows and the completeness record.** Train capture (note A5): `ctl/DONE` begins `COMPLETE 2026-12-05 01:53:31 EST` and ends `accepted=127 t2=127 dead=0 backlog=0 var_missing=0 qa_missing=0 both_pass=118 failed=9 pending=0 gpu_h=84.29 (gen 48.81, render 35.48)`. The train set of this study is the list `lists/train_plates_both.txt` of that final chain: 118 plates (recipe v1 57, v2 61), 397 items per cell, four cells (B_T0_ip, B_T2_ip, B_T0_v3b, B_T2_v3b). Submission through the fixed `szp_submit.sh` (copy `szp_submit_fixed.sh`; the deployed copy is the broken one) on the deployment `code_f2190034` (the runner of the sets A, C, D; pre-flight not repeated, NOPRE=1): 472 cells, `szp_run` 35788761 (array 0-39) and `szp_done` 35788803 COMPLETED, `cluster_wait.sh` waited 26m38s; `status_B.json`: cells 472, ok 472, error cells [], missing []. Only the four B directories and the B markers were fetched (the gated A, C, D files were not rewritten). Collector (`B_report.json`): error cells 0, items 1588, scored 1588, missing cells [].

`check` stage (`rows_summary.json`): rows collected 6468, HOLD-family items 1541 (counts only until the HOLD stage), usable 4927, dropped 0 {"unscored": 0, "n_gt_not_1": 0, "true_volume_not_above_1_ml": 0, "nonfinite_stock_volume": 0}, imputed {"vc_nonfinite_replaced_by_vs": 0, "vp_nonfinite_replaced_by_vs": 0, "height_med_nonfinite": 0}; roles {"FIT": 3673, "CHECK": 1254, "HOLD": 1541}; families {"FIT": 45, "HOLD": 11, "CHECK": 22}; plates with usable rows per set {"A": 270, "B": 118, "C": 95, "D": 21}; HOLD items by set {"A": 1539, "D": 2}, by cell {"A_T0_ip": 514, "A_T2_ip": 513, "A_T2_v3b": 512, "D_T0_ip": 1, "D_T2_ip": 1}. Checks: sealed cells 285 equal scenes (True); train cells hold exactly the accepted list (True), done marker COMPLETE; error cells 0; missing cells []; identity gates {"A": "PASS", "C": "PASS", "D": "PASS", "real": "PASS"}; structure (all 6468 rows): `gate_used` against `dual_path_plane` mismatches 0, carve-path rows 4910 with forced carve not equal to stock 0, plane-path rows 1558 with stock not equal to plane 0, scored non-finite stock / carve / plane 0 / 0 / 0, runner entry ['meal'], commit ['f2190034']. Items of the sealed cells outside HOLD: 695 per cell; items of the train cells per band and recipe are in `RESULT_TABLES.md` (Rows per set, cell and band).

**3.3 Selection (leave-one-family-out, FIT rows, T2 capture; score = the larger of the two sensor-model medians; 95 % percentile bootstrap, B = 10000).** Selection made at commit 15908e97 (study code dirty: False; `select` took 40 s), FIT rows 3673.

| policy | parameters (fitted on all FIT rows) | score | score, family-clustered | score, scene-clustered | T2 / iphone_v2 | T2 / lidar_v3b |
|---|---|---|---|---|---|---|
| P0 | none | 16.90 | 16.90 [13.14, 21.34] | 16.90 [15.61, 18.74] | 15.07 [11.54, 20.75] | 16.90 [13.14, 21.13] |
| P1 | none | 12.70 | 12.70 [9.84, 17.03] | 12.70 [11.81, 14.09] | 12.49 [9.79, 15.60] | 12.70 [9.19, 17.03] |
| P2 | b = -0.1291 (factor 0.8789) | 15.36 | 15.36 [12.93, 17.82] | 15.36 [13.98, 16.52] | 13.00 [10.96, 16.07] | 15.36 [12.93, 17.82] |
| P3 | tau = 80 mL | 14.20 | 14.20 [10.70, 18.36] | 14.20 [12.94, 15.24] | 12.95 [10.22, 16.29] | 14.20 [10.56, 18.36] |
| P4 | tau = 80 mL, k = 2 | 15.45 | 15.45 [12.11, 20.54] | 15.45 [14.33, 16.73] | 13.35 [9.95, 18.58] | 15.45 [12.11, 20.54] |
| P5 | h = 20 mm | 14.66 | 14.66 [11.10, 18.74] | 14.66 [13.03, 15.69] | 13.13 [10.06, 16.79] | 14.66 [11.08, 18.74] |
| P6 | tau = 80 mL, k = 1, b = -0.1055 (factor 0.8999) | 12.50 | 12.50 [10.75, 16.00] | 12.50 [11.76, 13.44] | 11.87 [9.97, 14.68] | 12.50 [10.60, 16.00] |

Paired differences of the selection score (policy minus reference, points of median APE, negative = better; reported only, (a) of the decision was not evaluated):

| policy | minus P0, family-clustered | minus P0, scene-clustered | minus P2, family-clustered | minus P2, scene-clustered |
|---|---|---|---|---|
| P0 | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +1.54 [-0.74, +4.24] | +1.54 [+0.22, +3.36] |
| P1 | -4.20 [-5.74, -2.20] | -4.20 [-5.62, -2.92] | -2.66 [-4.54, +0.13] | -2.66 [-3.77, -1.03] |
| P2 | -1.54 [-4.24, +0.74] | -1.54 [-3.36, -0.22] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| P3 | -2.70 [-4.56, -1.13] | -2.70 [-4.18, -1.62] | -1.16 [-3.54, +1.52] | -1.16 [-2.68, +0.48] |
| P4 | -1.45 [-3.02, +0.31] | -1.45 [-2.98, -0.25] | +0.09 [-2.17, +3.34] | +0.09 [-1.41, +1.79] |
| P5 | -2.24 [-4.21, -0.71] | -2.24 [-3.80, -1.32] | -0.71 [-3.14, +1.89] | -0.71 [-2.44, +0.82] |
| P6 | -4.40 [-6.68, -1.81] | -4.40 [-5.92, -3.19] | -2.86 [-3.65, -1.18] | -2.86 [-3.74, -1.69] |

Guards of every policy (rules of 0.8: (1) items of 80 mL and above, median APE minus P0's not above 1.0 point under either sensor model; (2) validation plates C_T2_ip, not above 1.0 point; (3) the four real cells, no cell worse than P0 by more than 2 points; (4) signed median on the out-of-fold FIT rows, T2, within +-5 % under either sensor model; values are policy minus P0 in points, except g4 which is the signed median in %):

| policy | g1 n (ip / v3b) | g1 diff ip | g1 diff v3b | g1 | g2 diff | g2 n | g2 | g3 max diff | g3 | g4 ip | g4 v3b | g4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 253 / 253 | 0.00 | 0.00 | yes | 0.00 | 381 | yes | 0.00 | yes | 12.95 | 9.52 | no |
| P1 | 253 / 253 | -0.21 | -1.88 | yes | 0.22 | 381 | yes | 10.91 | no | 4.05 | 6.86 | no |
| P2 | 253 / 253 | 1.81 | 3.80 | no | 3.48 | 381 | no | 12.05 | no | -0.63 | -3.53 | yes |
| P3 | 253 / 253 | 0.08 | 0.34 | yes | -0.23 | 381 | yes | 0.00 | yes | 7.53 | 9.13 | no |
| P4 | 253 / 253 | -0.27 | 0.95 | yes | -1.64 | 381 | yes | 4.93 | no | 10.30 | 11.80 | no |
| P5 | 253 / 253 | -0.37 | -0.02 | yes | -0.01 | 381 | yes | 0.00 | yes | 8.19 | 9.72 | no |
| P6 | 253 / 253 | 0.10 | 0.85 | yes | 2.57 | 381 | no | 14.68 | no | -0.82 | 0.77 | yes |

Reading of the guard table (descriptive; the decision rests on the rule, not on this sentence): guard 4 is met only by P2 and P6, the policies with a global bias term; P2 breaks guard 2 (3.48 points on the validation plates) and guard 3 (largest 12.05 points on a real cell); P6 breaks guard 2 (2.57 points on the validation plates) and guard 3 (largest 14.68 points on a real cell). P3 and P5 break only guard 4 (signed medians P3 7.53 / 9.13; P5 8.19 / 9.72 against the bound +-5), P1 and P4 guards 3 and 4.

The cell columns of guard 3 (`g3_cell1` to `g3_cell4`) are in `guards.csv`. Guard 1 had items to judge on (n above), so the case of note A5 (5) did not occur. The deployed parameters of every policy, fitted once on all FIT rows, are in `deployed_params.json` (reported; no policy is deployed).

**3.4 Reports without a rule on the FIT rows.** Band-balanced error (A2 (2), A4 (2); mean over the five true-volume bands of the leave-one-family-out median APE, T2 rows, family-clustered intervals; `worse` = the larger of the two sensor models in each replicate; the by-recipe versions are in `RESULT_TABLES.md`). Recipes pooled: replicates dropped (a band without a drawn row) 452 of 10000; first branch of (b) evaluable: yes.

| policy | table | band-balanced error | minus P0 | minus P2 |
|---|---|---|---|---|
| P0 | T2/ip | 40.07 [13.97, 45.85] | +0.00 [+0.00, +0.00] | +7.44 [+1.20, +9.26] |
| P0 | T2/v3b | 33.36 [16.07, 43.30] | +0.00 [+0.00, +0.00] | +6.52 [-0.92, +8.40] |
| P0 | worse | 40.07 [16.25, 45.85] | +0.00 [+0.00, +0.00] | +7.44 [-0.91, +9.25] |
| P1 | T2/ip | 41.38 [10.53, 44.41] | +1.31 [-4.98, +3.74] | +8.74 [-2.28, +10.66] |
| P1 | T2/v3b | 38.58 [10.16, 47.96] | +5.23 [-7.15, +6.79] | +11.75 [-7.40, +13.13] |
| P1 | worse | 41.38 [10.67, 47.96] | +1.31 [-6.90, +4.02] | +8.74 [-7.20, +11.41] |
| P2 | T2/ip | 32.63 [10.73, 37.31] | -7.44 [-9.26, -1.20] | +0.00 [+0.00, +0.00] |
| P2 | T2/v3b | 26.83 [14.01, 35.75] | -6.52 [-8.40, +0.92] | +0.00 [+0.00, +0.00] |
| P2 | worse | 32.63 [14.20, 37.33] | -7.44 [-9.25, +0.91] | +0.00 [+0.00, +0.00] |
| P3 | T2/ip | 41.55 [10.69, 44.65] | +1.48 [-4.67, +3.98] | +8.92 [-2.15, +10.96] |
| P3 | T2/v3b | 39.16 [10.76, 48.54] | +5.81 [-6.49, +7.40] | +12.33 [-6.82, +13.76] |
| P3 | worse | 41.55 [11.04, 48.54] | +1.48 [-6.40, +4.43] | +8.92 [-6.76, +11.96] |
| P4 | T2/ip | 41.66 [10.75, 46.06] | +1.60 [-3.87, +4.46] | +9.03 [-1.99, +11.68] |
| P4 | T2/v3b | 40.32 [11.70, 48.44] | +6.97 [-5.63, +8.07] | +13.49 [-5.87, +14.43] |
| P4 | worse | 41.66 [11.76, 48.44] | +1.60 [-5.61, +4.67] | +9.03 [-5.87, +12.22] |
| P5 | T2/ip | 41.61 [10.64, 44.73] | +1.54 [-4.59, +4.05] | +8.98 [-2.12, +10.97] |
| P5 | T2/v3b | 39.37 [11.05, 48.85] | +6.02 [-6.19, +7.62] | +12.54 [-6.51, +14.04] |
| P5 | worse | 41.61 [11.25, 48.85] | +1.54 [-6.11, +4.65] | +8.98 [-6.47, +12.20] |
| P6 | T2/ip | 36.55 [10.22, 39.12] | -3.52 [-7.71, -0.69] | +3.92 [-2.23, +6.11] |
| P6 | T2/v3b | 34.17 [10.11, 42.56] | +0.81 [-7.07, +2.60] | +7.33 [-5.96, +7.68] |
| P6 | worse | 36.55 [11.43, 42.56] | -3.52 [-7.50, -0.45] | +3.92 [-5.96, +6.38] |

Median APE per true-volume band, T2 rows, all policies (the five terms of the band-balanced error):

| policy | table | APE <10 | APE 10-20 | APE 20-40 | APE 40-80 | APE >=80 | n <10 | n 10-20 | n 20-40 | n 40-80 | n >=80 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 | T2/ip | 140.8 | 23.1 | 17.3 | 10.5 | 8.6 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P0 | T2/v3b | 101.7 | 24.9 | 19.0 | 13.1 | 8.1 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P1 | T2/ip | 160.2 | 16.2 | 12.7 | 9.5 | 8.4 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P1 | T2/v3b | 143.2 | 19.1 | 14.2 | 10.3 | 6.2 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P2 | T2/ip | 114.7 | 13.7 | 13.3 | 11.1 | 10.4 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P2 | T2/v3b | 78.6 | 18.4 | 12.5 | 12.7 | 11.9 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P3 | T2/ip | 160.2 | 16.2 | 12.7 | 10.0 | 8.7 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P3 | T2/v3b | 143.2 | 19.1 | 14.2 | 11.0 | 8.4 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P4 | T2/ip | 157.3 | 18.6 | 14.7 | 9.3 | 8.3 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P4 | T2/v3b | 144.1 | 20.1 | 15.8 | 12.5 | 9.0 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P5 | T2/ip | 160.2 | 16.2 | 14.1 | 9.4 | 8.2 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P5 | T2/v3b | 143.2 | 19.1 | 14.2 | 12.4 | 8.1 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P6 | T2/ip | 138.8 | 12.1 | 12.3 | 10.8 | 8.7 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |
| P6 | T2/v3b | 123.1 | 15.5 | 12.8 | 10.5 | 8.9 | 88.0 | 325.0 | 220.0 | 206.0 | 253.0 |

Median APE by true-volume band for P0 and P2 (the candidate would be a third row; there is none), T2 rows, out-of-fold, by generator recipe (all, v1, v2; T0 rows and the by-s, by-path, by-convexity, by-capture and by-family tables are in `RESULT_TABLES.md`):

Recipe all:

| capture | sensor | band_true | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | <10 | 88 | 77 | 140.8 [107.5, 172.0] | +140.8 | 114.7 [85.0, 142.5] | +114.7 | -26.1 [-29.5, -22.5] | -26.1 [-28.4, +4.1] |
| T2 | ip | 10-20 | 325 | 200 | 23.1 [19.7, 26.1] | +20.0 | 13.7 [11.5, 15.6] | +6.2 | -9.4 [-11.4, -7.1] | -9.4 [-11.8, -6.5] |
| T2 | ip | 20-40 | 220 | 167 | 17.3 [14.3, 20.9] | +16.0 | 13.3 [11.5, 15.6] | +2.1 | -4.1 [-7.5, -0.5] | -4.1 [-9.3, +0.8] |
| T2 | ip | 40-80 | 206 | 147 | 10.5 [8.0, 12.5] | +6.7 | 11.1 [9.7, 12.8] | -6.7 | +0.6 [-1.9, +3.9] | +0.6 [-3.3, +5.5] |
| T2 | ip | >=80 | 253 | 207 | 8.6 [7.6, 10.1] | +3.7 | 10.4 [9.6, 12.1] | -9.3 | +1.8 [-0.1, +3.9] | +1.8 [-2.1, +4.6] |
| T2 | v3b | <10 | 88 | 77 | 101.7 [68.7, 152.7] | +101.7 | 78.6 [53.5, 125.3] | +78.0 | -23.0 [-27.4, -1.1] | -23.0 [-26.6, +9.6] |
| T2 | v3b | 10-20 | 325 | 200 | 24.9 [21.2, 29.1] | +16.2 | 18.4 [16.7, 21.2] | +3.2 | -6.5 [-9.3, -2.9] | -6.5 [-10.3, -2.0] |
| T2 | v3b | 20-40 | 220 | 167 | 19.0 [15.7, 21.9] | +12.9 | 12.5 [11.1, 16.6] | -0.5 | -6.5 [-9.4, -2.3] | -6.5 [-9.9, -2.0] |
| T2 | v3b | 40-80 | 206 | 147 | 13.1 [11.1, 16.4] | +4.5 | 12.7 [11.2, 15.4] | -7.9 | -0.4 [-4.0, +2.9] | -0.4 [-4.8, +2.9] |
| T2 | v3b | >=80 | 253 | 207 | 8.1 [7.1, 9.1] | +2.7 | 11.9 [10.6, 13.2] | -10.1 | +3.8 [+2.1, +5.4] | +3.8 [+1.6, +6.0] |

Recipe v1:

| capture | sensor | band_true | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | <10 | 44 | 37 | 146.2 [103.8, 196.2] | +146.2 | 119.5 [81.7, 164.0] | +119.5 | -26.7 [-32.1, -22.1] | -26.7 [-28.2, +9.5] |
| T2 | ip | 10-20 | 178 | 103 | 22.0 [16.9, 24.7] | +17.0 | 13.7 [11.0, 15.8] | +3.8 | -8.3 [-10.9, -4.2] | -8.3 [-10.5, -4.2] |
| T2 | ip | 20-40 | 103 | 84 | 14.5 [11.2, 18.9] | +11.5 | 12.7 [10.9, 15.8] | -1.4 | -1.9 [-6.2, +3.1] | -1.9 [-8.1, +5.8] |
| T2 | ip | 40-80 | 94 | 71 | 8.5 [5.9, 12.1] | +2.4 | 12.6 [10.0, 14.7] | -10.3 | +4.1 [-0.7, +7.1] | +4.1 [-0.9, +7.1] |
| T2 | ip | >=80 | 129 | 103 | 9.4 [8.1, 11.2] | +0.8 | 12.5 [9.6, 15.6] | -11.4 | +3.0 [-0.4, +6.8] | +3.0 [-2.3, +7.6] |
| T2 | v3b | <10 | 44 | 37 | 138.3 [49.3, 195.2] | +138.3 | 112.5 [42.9, 163.2] | +112.5 | -25.8 [-32.0, +0.0] | -25.8 [-28.5, +11.1] |
| T2 | v3b | 10-20 | 178 | 103 | 22.3 [18.7, 28.5] | +15.1 | 17.5 [15.1, 19.9] | +2.1 | -4.7 [-9.6, -1.4] | -4.7 [-11.6, -0.9] |
| T2 | v3b | 20-40 | 103 | 84 | 16.7 [14.6, 23.0] | +13.1 | 12.8 [11.2, 17.3] | -0.7 | -4.0 [-9.8, +0.6] | -4.0 [-10.1, +1.0] |
| T2 | v3b | 40-80 | 94 | 71 | 11.4 [8.4, 16.8] | +2.9 | 13.4 [11.0, 17.8] | -9.5 | +2.0 [-3.8, +6.4] | +2.0 [-4.3, +6.7] |
| T2 | v3b | >=80 | 129 | 103 | 8.5 [6.8, 9.5] | +0.9 | 12.6 [10.6, 14.5] | -11.6 | +4.1 [+1.8, +6.9] | +4.1 [+0.5, +7.5] |

Recipe v2:

| capture | sensor | band_true | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | <10 | 44 | 40 | 135.6 [70.0, 180.9] | +135.6 | 110.1 [51.5, 150.4] | +110.1 | -25.6 [-30.5, -18.4] | -25.6 [-28.4, -12.7] |
| T2 | ip | 10-20 | 147 | 97 | 25.8 [20.0, 30.3] | +22.7 | 13.1 [10.3, 17.8] | +8.9 | -12.6 [-14.1, -8.3] | -12.6 [-14.5, -6.1] |
| T2 | ip | 20-40 | 117 | 83 | 21.3 [16.0, 26.8] | +21.3 | 15.0 [11.1, 16.5] | +7.8 | -6.3 [-11.4, -1.5] | -6.3 [-12.9, -0.7] |
| T2 | ip | 40-80 | 112 | 76 | 11.9 [8.0, 14.5] | +11.2 | 10.6 [7.9, 12.5] | -2.4 | -1.4 [-4.9, +3.0] | -1.4 [-9.6, +4.5] |
| T2 | ip | >=80 | 124 | 104 | 7.6 [6.2, 9.9] | +4.5 | 9.8 [8.7, 10.5] | -8.6 | +2.1 [-0.7, +3.9] | +2.1 [-2.4, +4.5] |
| T2 | v3b | <10 | 44 | 40 | 84.8 [63.5, 145.7] | +84.8 | 70.6 [50.5, 119.1] | +64.7 | -14.2 [-26.7, -0.3] | -14.2 [-25.9, -4.1] |
| T2 | v3b | 10-20 | 147 | 97 | 27.5 [21.8, 32.0] | +18.7 | 21.2 [16.7, 26.2] | +3.7 | -6.3 [-9.8, -1.9] | -6.3 [-10.8, -1.3] |
| T2 | v3b | 20-40 | 117 | 83 | 19.9 [15.5, 22.0] | +12.5 | 11.8 [8.8, 17.4] | -0.5 | -8.1 [-10.8, -2.8] | -8.1 [-11.0, -3.0] |
| T2 | v3b | 40-80 | 112 | 76 | 14.8 [11.4, 17.5] | +5.7 | 12.3 [10.8, 15.5] | -7.3 | -2.5 [-5.8, +2.3] | -2.5 [-6.7, +2.4] |
| T2 | v3b | >=80 | 124 | 104 | 8.0 [7.0, 9.2] | +4.9 | 11.3 [9.9, 12.7] | -8.2 | +3.2 [+1.3, +5.2] | +3.2 [+0.8, +5.2] |

**3.5 Check sets (policies fitted on all FIT rows; items of HOLD families are not in these tables; P0 and P2 only, the CSV files hold P1 to P6).**

Validation plates (C_T2_ip):

Recipe all:

| capture | sensor | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | 381 | 95 | 9.2 [7.7, 10.5] | +2.4 | 12.7 [10.4, 14.3] | -10.0 | +3.5 [+0.7, +5.7] | +3.5 [+0.8, +5.5] |

Recipe v1:

| capture | sensor | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | 197 | 50 | 8.5 [7.4, 10.5] | +0.2 | 13.7 [11.4, 15.5] | -11.9 | +5.2 [+2.3, +7.2] | +5.2 [+2.4, +7.6] |

Recipe v2:

| capture | sensor | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|
| T2 | ip | 184 | 45 | 9.8 [7.4, 11.4] | +4.1 | 10.8 [8.9, 13.8] | -8.5 | +1.0 [-2.3, +5.5] | +1.0 [-2.2, +4.5] |

The 21 older development plates (D_T0_ip, D_T2_ip; one item of the unit Peach is in HOLD and not in this table):

| capture | sensor | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) | P2 minus P0 (families) |
|---|---|---|---|---|---|---|---|---|---|
| T0 | ip | 65 | 21 | 13.6 [9.6, 19.6] | +11.1 | 10.8 [7.8, 16.5] | -2.4 | -2.8 [-9.8, +3.1] | -2.8 [-8.0, +0.9] |
| T2 | ip | 65 | 21 | 11.3 [6.9, 18.0] | +2.1 | 14.1 [10.3, 16.6] | -10.3 | +2.7 [-4.1, +8.1] | +2.7 [-3.5, +8.5] |

Median of three captures on the validation repeats (T2, R2, R3; per item the median of the three per-capture policy outputs, plates with three valid captures):

| policy | n_items | n_plates | T2_median_ape | T2_median_signed | R2_median_ape | R2_median_signed | R3_median_ape | R3_median_signed | median3_median_ape | median3_median_signed |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 | 366 | 92 | 8.6 | 2.4 | 9.9 | 3.0 | 8.9 | 2.7 | 8.4 | 2.9 |
| P2 | 366 | 92 | 12.6 | -10.0 | 12.0 | -9.5 | 11.9 | -9.8 | 11.2 | -9.5 |

The four real cells (all frames; P0 = stock, P2 = global bias; the CSV `real_cells.csv` has P1 to P6):

| scan | item | truth_ml | vs | vc | vp | P0_ape | P2_ape |
|---|---|---|---|---|---|---|---|
| 20261017_212836 | kiwi | 90.5 | 98.8 | 98.8 | 95.3 | 9.2 | 4.1 |
| 20261017_212836 | sweet potato | 252.0 | 258.0 | 258.0 | 247.7 | 2.4 | 10.0 |
| 20261017_213105 | kiwi | 90.5 | 90.0 | 90.0 | 80.2 | 0.5 | 12.6 |
| 20261017_213105 | sweet potato | 252.0 | 248.7 | 248.7 | 221.3 | 1.3 | 13.3 |

**3.6 HOLD stage (families not used for fitting; scored once, after the decision was committed; P0 and P2 only, as no candidate exists).**

By set, capture and sensor model (median APE and signed median in %; paired differences in points with family-clustered and scene-clustered 95 % intervals; set D is the one item of the unit Peach at two captures):

| table (set/capture/sensor) | n | P0 median APE | P2 median APE | P0 signed | P2 signed | P2 minus P0 (familys) | P0 minus P2 (familys) | P2 minus P0 (scenes) | P0 minus P2 (scenes) |
|---|---|---|---|---|---|---|---|---|---|
| A/T0/ip | 514 | 21.5 | 14.2 | 18.8 | 4.4 | -7.31 [-12.29, -3.34] | +7.31 [+3.34, +12.29] | -7.31 [-10.05, -4.67] | +7.31 [+4.67, +10.05] |
| A/T2/ip | 513 | 17.9 | 14.6 | 14.1 | 0.2 | -3.29 [-10.77, +0.95] | +3.29 [-0.95, +10.77] | -3.29 [-6.38, -1.01] | +3.29 [+1.01, +6.38] |
| A/T2/v3b | 512 | 18.8 | 19.4 | 2.0 | -10.4 | +0.58 [-3.38, +3.84] | -0.58 [-3.84, +3.38] | +0.58 [-2.03, +3.27] | -0.58 [-3.27, +2.03] |
| D/T0/ip | 1 | 0.1 | 12.2 | -0.1 | -12.2 | +12.11 [+12.11, +12.11] | -12.11 [-12.11, -12.11] | +12.11 [+12.11, +12.11] | -12.11 [-12.11, -12.11] |
| D/T2/ip | 1 | 4.9 | 16.4 | -4.9 | -16.4 | +11.52 [+11.52, +11.52] | -11.52 [-11.52, -11.52] | +11.52 [+11.52, +11.52] | -11.52 [-11.52, -11.52] |

Selection score of set A (the larger of the two T2 medians) and its paired differences:

| policy | score | minus P0 (familys) | minus P2 (familys) | minus P0 (scenes) | minus P2 (scenes) |
|---|---|---|---|---|---|
| P0 | 18.85 |  | -0.58 [-3.64, +4.77] |  | -0.58 [-2.99, +2.82] |
| P2 | 19.43 | +0.58 [-4.77, +3.64] |  | +0.58 [-2.82, +2.99] |  |

Band-balanced error on the HOLD items of set A: P0 27.28 [15.59, 42.55], P2 24.64 [14.22, 37.52] (family-clustered; replicates dropped 919 of 10000, evaluable: yes).

By family (set, family, items, plates; median APE with scene-clustered 95 % interval; signed median; P2 minus P0 with the scene-clustered interval; the unit names are those of the metadata join):

| set | family | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) |
|---|---|---|---|---|---|---|---|---|
| A | Asparagus | 216 | 65 | 39.4 [31.4, 51.3] | +32.0 | 32.2 [23.4, 39.7] | +16.0 | -7.2 [-13.5, -2.4] |
| A | Biscuits | 90 | 30 | 7.5 [5.5, 8.5] | +3.5 | 9.8 [6.9, 12.4] | -9.0 | +2.4 [-1.0, +6.0] |
| A | Brownies | 33 | 11 | 5.3 [3.1, 9.0] | +1.6 | 10.7 [7.7, 14.6] | -10.7 | +5.4 [+0.6, +9.6] |
| A | Burrito | 27 | 9 | 5.3 [3.2, 13.6] | +3.2 | 9.7 [7.4, 12.0] | -9.3 | +4.3 [-3.9, +8.2] |
| A | Cereal bars+Nutrition bars | 177 | 44 | 13.3 [11.8, 15.8] | +10.1 | 10.8 [7.3, 13.3] | -3.2 | -2.5 [-6.5, +0.0] |
| A | Edamame | 237 | 65 | 26.6 [20.9, 31.7] | +18.0 | 17.9 [15.2, 22.5] | +3.7 | -8.7 [-12.4, -3.4] |
| A | French_Fry | 99 | 33 | 139.8 [120.1, 163.5] | +139.8 | 110.7 [93.5, 131.6] | +110.7 | -29.0 [-31.9, -26.7] |
| A | Green_Bean+Green_beans | 252 | 77 | 29.8 [23.4, 35.5] | +15.2 | 22.4 [17.7, 27.0] | +1.2 | -7.4 [-11.3, -2.8] |
| A | Peach | 147 | 45 | 13.2 [9.7, 15.6] | +9.7 | 9.4 [7.1, 12.1] | -3.6 | -3.7 [-6.9, +0.7] |
| A | Pork_Chop | 12 | 4 | 8.6 [3.7, 12.7] | +7.0 | 5.9 [1.3, 8.9] | -5.9 | -2.6 [-11.5, +5.2] |
| A | Sushi | 249 | 72 | 14.2 [11.7, 18.7] | +10.7 | 10.8 [9.1, 12.9] | -2.7 | -3.5 [-7.9, -0.1] |
| D | Peach | 2 | 1 | 2.5 [2.5, 2.5] | -2.5 | 14.3 [14.3, 14.3] | -14.3 | +11.8 [+11.8, +11.8] |

The HOLD items by band and by path are in `RESULT_TABLES.md`.

**3.7 The other session's rows (PAR/posereal, matched poses).** Source: branch `par-tracks` as it was at the moment of the copy (2026-12-05 01:32:04 CST): HEAD `bb01155a`, last commit touching `results/par_posereal/size` `fcd247d5` (their final delivery); blobs `items_S285.csv` a74cd048 (3755 lines), `items_V95.csv` ea8387cb (1157 lines), `items_D21.csv` c8849cdf (265 lines). Their delivery has no food-name column; the stage joins family, HOLD flag and recipe from this study's rows by (scene, item_id), so it is not affected.

Their final delivery was on the branch at the moment of the copy (C0 on the pinned plates, RF and G on the sealed, validation and older plates), so nothing announced by them was missing; the copies and this record (`SOURCE.txt`) are in `/home/nate/data/foodseg_main/sizepolicy/par/`.

C0 cross-check against this study's own rows: status PASS; 16 scenes, 136 rows (per capture and column the items compared are in the table below); HOLD items compared 60 (differing 0, none listed); largest absolute difference 5.12e-12 mL; items differing 0; tolerance 1e-06 mL / 0.1 %.

| capture | column | n_compared | n_only_par | n_only_mine | nonfinite_mismatch | max_abs_ml | max_rel | n_over_tier1 | n_over_tier2 |
|---|---|---|---|---|---|---|---|---|---|
| T0 | stock | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T0 | carve | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T0 | plane | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T0 | true | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T0 | gate_path | 68 | 0 | 0 | 0 |  |  | 0 | 0 |
| T2 | stock | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T2 | carve | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T2 | plane | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T2 | true | 68 | 0 | 0 | 0 | 0.000000 | 0.000000 | 0 | 0 |
| T2 | gate_path | 68 | 0 | 0 | 0 |  |  | 0 | 0 |

Rows read from their delivery: 5174 (RF 1726 rows, of which HOLD items excluded 482, unmatched 0, not usable 0; G 3312 rows, of which HOLD items excluded 1030, unmatched 0, not usable 0; counts only, no HOLD item listed); empty parts ['RF/v2']; P5 evaluable on their rows: RF False, G False (share of rows lacking the median height 1; A4 (5)).

Flag 'simulator poses only': None; no size-rule candidate (the decision ended with P0 or P2): nothing to flag.

Their RF rows (their simulator poses, recipe-v1 plates) and G rows (true poses), read as P0 and P2 on the sealed plates outside HOLD (A), the validation plates (C) and the older plates (D); recipes pooled (the v1 / v2 split is in `RESULT_TABLES.md`); these are descriptive, nothing was decided on them:

| plates_of | set | condition | capture | n | plates | P0 median APE | P0 signed | P2 median APE | P2 signed | P2 minus P0 (scenes) |
|---|---|---|---|---|---|---|---|---|---|---|
| all | A | RF | T0 | 360 | 135 | 27.1 [24.2, 32.5] | +27.1 | 15.5 [12.2, 17.4] | +11.7 | -11.7 [-15.4, -10.0] |
| all | A | RF | T2 | 360 | 135 | 21.5 [19.2, 24.6] | +21.2 | 12.1 [10.4, 13.8] | +6.6 | -9.3 [-11.5, -7.3] |
| all | C | RF | T0 | 197 | 50 | 8.1 [6.6, 10.1] | +6.4 | 9.8 [8.0, 11.4] | -6.5 | +1.7 [-1.6, +4.2] |
| all | C | RF | T2 | 197 | 50 | 6.0 [4.9, 7.2] | +3.0 | 11.1 [9.9, 12.1] | -9.5 | +5.1 [+3.4, +6.6] |
| all | D | RF | T0 | 65 | 21 | 12.6 [9.6, 22.4] | +12.0 | 9.6 [6.5, 12.6] | -1.6 | -3.1 [-11.9, +0.6] |
| all | D | RF | T2 | 65 | 21 | 8.8 [5.6, 11.8] | +5.6 | 9.9 [7.6, 13.2] | -7.2 | +1.1 [-2.8, +6.4] |
| all | A | G | T0 | 695 | 270 | 27.6 [24.7, 30.4] | +27.5 | 15.1 [13.6, 17.0] | +12.1 | -12.5 [-14.2, -10.6] |
| all | A | G | T2 | 695 | 270 | 19.8 [17.8, 21.7] | +18.8 | 13.1 [11.6, 14.2] | +4.4 | -6.8 [-8.5, -4.9] |
| all | C | G | T0 | 381 | 95 | 9.2 [8.1, 10.8] | +8.1 | 9.3 [7.9, 10.3] | -5.0 | +0.1 [-2.4, +1.9] |
| all | C | G | T2 | 381 | 95 | 8.2 [7.3, 9.1] | +3.8 | 11.0 [9.5, 12.0] | -8.8 | +2.8 [+0.9, +4.4] |
| all | D | G | T0 | 65 | 21 | 10.3 [8.7, 16.2] | +9.4 | 9.7 [6.7, 13.6] | -3.9 | -0.6 [-6.8, +3.8] |
| all | D | G | T2 | 65 | 21 | 7.7 [6.0, 10.5] | +3.5 | 10.5 [9.0, 14.9] | -9.0 | +2.8 [-0.7, +7.4] |

This study's own simulator-pose rows (A_T2_ip, sealed plates outside HOLD) with the deployed parameters of P2 (in-sample, since these are FIT rows):

| rows_of | policy | n | plates | median_ape | median_signed | d_P0 | d_P0_lo | d_P0_hi |
|---|---|---|---|---|---|---|---|---|
| all | P0 | 695 | 270 | 20.9 | 19.1 |  |  |  |
| all | P2 | 695 | 270 | 14.7 | 4.7 | -6.2 | -8.1 | -3.7 |
| v1 | P0 | 360 | 135 | 17.3 | 15.8 |  |  |  |
| v1 | P2 | 360 | 135 | 14.6 | 1.7 | -2.7 | -6.4 | -0.6 |
| v2 | P0 | 335 | 135 | 23.5 | 22.2 |  |  |  |
| v2 | P2 | 335 | 135 | 14.7 | 7.4 | -8.7 | -11.4 | -6.2 |

**3.8 Deviations from the plan, timings, things found.**

* Fetch: only the four B cell directories and the B markers were copied from the cluster (the hand-off's command copies the whole `out` tree again); the gated A, C, D files stayed as they were. The collector was run with `--cells` on the B cells.
* Timings (local): `select` 40 s; `tables` 01:27:26 to 01:30:04 (start / end clock); `hold` 01:30:16 to 01:31:17; `par` 01:32:04 to 01:32:15.
* The `reason` line of `decision.txt` is generic (3.1); its content is otherwise complete: every examined policy and its outcome are listed above it.
* The generated HOLD tables label a column 'familys' (a plural written by the report code); the content is right. Cosmetic, left as generated.
* Before the HOLD stage the worker read no volume of any collected row: only the outputs of the stages (counts, tables without HOLD items), the collector and gate records, and the layout of the other session's file (header and line counts).
* No refusal, no re-run: `check`, `select`, `tables`, `hold`, `par` and `md` each ran once and exited 0.
* Independent re-derivation (the worker's own script `indep_select.py`, numpy and pandas only, importing no study code; it re-implements from section 0 and A4 the policies, the fits and grids with their tie rule, the leave-one-family-out folds with the leakage rule, the scores, the four guards, the selection loop with the 0.5-point window formed again after each removal, and the validation, real-cell and HOLD scoring of P0 and P2, reading the collected rows and the per-set metadata files): all 150 compared quantities agree with the files of `results/sizepolicy/` (largest absolute difference 1.14e-13; counts exactly) (deployed parameters and objectives of P0 to P6, the T2 / ip, T2 / v3b and selection scores of every policy, every cell of the guard table, the order of the examined policies and `candidate: none`, the validation, HOLD and real-cell values, the HOLD counts by cell, the FIT row and family counts). The family-clustered intervals of the selection scores and of their differences to P0 were re-drawn with an own bootstrap (own seed, B = 20000, `indep_boot.py`) and agree with `scores.csv` within the 0.4-point tolerance set for Monte-Carlo noise (largest printed difference 0.11 points). Outputs: `/home/nate/data/foodseg_main/sizepolicy/stage4/indep_select.out` and `indep_boot.out`. The scene-clustered intervals, the band-balanced error and the tables other than those named were not re-derived.

**3.9 Commits.** Note A5 `1facfb4e`; the decision files (written before the HOLD stage, `hold` refuses otherwise) `96ec332d`; the tables, HOLD, matched-pose and markdown files and section 3 `3601b8fa`; this addition to 3.8 and 3.9 is the commit after it (`git log -- docs/SIZE_POLICY.md`).

## A. Amendments (dated)

**A1 (2026-12-04, written while the production rows were being produced and before any row was analysed; clarifications of 0.2 and 0.9, no rule is changed).** (1) The population of every table requires `n_gt` = 1 in code, as 0.2 says (`eval.size_policy_study.usable`). (2) Size bands are closed on the left and open on the right, by TRUE volume, edges 10, 20, 40, 80 mL ([0, 10), [10, 20), [20, 40), [40, 80), [80, infinity), the convention of `pipeline/tools/confirm_anatomy.py`); the band of s uses the same edges on the forced-carve volume. (3) Matched-pose rows of the other session (branch par-tracks, `results/par_posereal/`, jobs `par_sz_*`: RF = the pose model matched to the real scans, G = true poses as a bound; same item filter and truth): they are joined to the rows of this study by (scene, item_id) and capture (T0 or T2; the validation plates by the same key); the policy, P0 and P2 are applied with the parameters fitted on the FIT rows of this study, nothing is refitted on matched-pose rows, and the floor and missing-value rules of 0.2 are applied to their volumes. "Simulator poses only" (0.9) is decided on the RF rows of the sealed plates outside the HOLD families, T2 capture, all scored items: the flag is raised when the scene-clustered paired interval of (policy minus P0) in the median APE does not exclude 0 on the improving side or lies on the other side; the G rows are reported as a bound without a flag.

**Amendment A2 (2026-12-04 20:46 CST, by the planner, before any fit, any table and any look at the dual-estimator rows beyond the identity gate).**

Reason. On synthetic data the stage-1 worker saw that when most items are small a single global bias (P2) repairs the overall median almost as well as a size rule. Section 0's failure clause (no policy beats P2 on the selection score, then the stock gate stays) would then reject a size rule even where the global bias cannot ship because it damages large items. Also recorded: the sealed set has 27 family units (33 foods); the HOLD rule was applied to the 27 units as committed (11 units, 514 of 1209 items) and is not changed.

Unchanged: the rows, the sets, the HOLD list, the policies, the fitting, the selection rule and the guards.

Changed (1), the failure clause, replacing the one in section 0: the stock gate stays unless the selected policy, after the guards, (a) beats P0 on the selection score, with a family-clustered 95 % interval of the paired difference of selection scores that excludes 0, and (b) either beats P2 on the band-balanced error defined below with a family-clustered 95 % interval that excludes 0, or P2 fails a guard that the selected policy passes.

Added (2), a report with no rule beyond (1b): the band-balanced error of every policy = the unweighted mean over the five size bands (true volume below 10, 10-20, 20-40, 40-80, 80 mL and above) of the band's leave-one-family-out median absolute percentage error, per sensor model, with family-clustered intervals.

Added (3): the guards are evaluated and printed for every policy, P1 and P2 included.

**Amendment A3 (2026-12-04 21:48 CST, requested by PAR before any row was fitted, relayed by the planner; reports only, no rule is changed).**

Reason. PAR/posereal (entries of `/home/nate/Thesis/COORDINATION.md` of 2026-12-04 21:41 and 21:47 CST) reports that generator recipe v2 (143 of the 285 sealed plates and 45 of the 95 validation plates, scene ids s991... and s993...; PAR's counts, re-counted from this study's own rows in section 2) scales the simulator's pose noise inside the generator (rotation step x 0.5, steps per unit time; `pipeline/synth/finalize.py` line 117). The "simulator poses" rows of this study therefore hold two pose laws: the stock law on the v1 plates and a reduced law on the v2 plates, which PAR finds close to its matched pose model. PAR also reports that recipe v2 differs in clutter, confidence, focal length and metadata, so a difference between the recipes is a hint and not a test.

Unchanged: the rows, the sets, the HOLD list, the policies, the fitting, the selection rule, the guards and the failure clause as changed by A2; all of them stay pooled over the recipes.

Added (1), a report with no rule attached: every size-band table (0.9, A2 (2)) and every table by estimator path of the stock gate is also printed split by generator recipe (v1, v2) next to the pooled table; the recipe is the `recipe` field of the metadata join (`eval.szp_meta`).

Changed (2), the order and the population of the matched-pose report of A1 (3): PAR's rows will be on branch par-tracks under `results/par_posereal/size/`, keyed by (scene, item id, capture), raw volumes (no floor, no imputation; the floor and missing-value rules of 0.2 are applied here as A1 says). RF (the matched model) exists for the recipe-v1 plates only (142 sealed plates, 50 validation plates); G (true poses, a bound) for all plates of both sets; C0 (the simulator's own law) for 16 pinned plates. Order of use: (i) the cross-check of PAR's C0 rows against this study's own rows of the same items (per item: stock volume, forced-carve volume, plane-closing volume), reported before any RF or G row is used; (ii) then the RF and G rows as A1 says. "Simulator poses only" is decided as A1 says, on the RF rows of the sealed plates outside the HOLD families, T2 capture (these exist for the v1 plates only), and the v2 plates of this study's own rows are shown next to them with the same policy and the same metrics.

**Amendment A4 (2026-12-04 22:52 CST, by the planner, before any fit, selection, table or look at the rows beyond the identity gate; it settles the readings that the independent review of 2026-12-04 found undetermined).**

1. Order of the decision. (i) The selection rule of section 0 picks a policy. (ii) If it is P0 the stock gate stays and the procedure ends. (iii) Otherwise the guards are applied to it; a policy that breaks a guard is recorded as 'selected, guard failed', removed, and the selection rule is applied again to the remaining policies; this holds for P1 and P2 as for any other policy. (iv) The first policy that passes every guard is the candidate. If the candidate is P2 the stock gate stays, and the note reports that one global bias does as well as a size rule. (v) Otherwise the success condition (a) and (b) of A2 is evaluated ONCE, on the candidate. If it fails the stock gate stays; no further policy is examined.

2. The success condition. (a) as in A2. The sentence of section 0.8 that the policy must beat P2 on the selection score is replaced by A2 (1); that comparison is reported only. (b): the band-balanced error of a policy is, in every bootstrap replicate, the larger of its two sensor models' band-balanced errors on the T2 rows (the same construction as the selection score); 'beats P2' means that the family-clustered 95 % interval of candidate minus P2 has its upper end below 0; the per-sensor differences are printed next to it. A replicate in which one of the five size bands has no row is dropped from this interval; the number dropped is reported, and if it is more than 10 % of the replicates the first branch of (b) is declared not evaluable and only the second branch (P2 fails a guard that the candidate passes) can satisfy (b).

3. HOLD. The HOLD list applies by family unit to every set: an item of a HOLD family in the train, validation or older development sets is excluded from fits, selection, guards and every table before the HOLD stage, and is scored in the HOLD stage, reported by set. The HOLD stage runs once (it refuses to run if its output exists), after the decision of point 1 is committed, and scores P0, P2 and the candidate of point 1 (iv) only. Before it, no stage loads, prints or lists the volumes of a HOLD item (counts only); the cross-check against the other session's rows uses HOLD items in its pass / fail counts but lists none.

4. Leave-one-family-out. The scenes removed together with a family are all scenes that hold any item of that family, decided from all collected rows before any usability filter.

5. P5 where the median height is not finite. On the own rows section 0.5 stands (P5 outputs the stock volume). On the other session's rows, if more than 5 % of them lack the height, P5 is 'not evaluable' there and the 'simulator poses only' flag for P5 stays undecided.

6. The size s in P3, P4 and P6 is the forced-carve volume floored at 1 mL, as every volume that enters a logarithm.

7. Comparisons at a limit ('not worse by more than 1.0 point', 'within 0.5 points', grid ties: the earliest grid point within 1e-9 of the minimum) are inclusive with a tolerance of 1e-9.

8. Completeness. The fit refuses to run unless the three sealed cells hold the same 285 scenes, the train cells hold exactly the scenes of the train set's accepted list with its done marker present, the collector reports list no missing cell, and error cells are listed in the row summary. The identity gate of section 0.10 must have passed for every set that is used.

**Note A5 (2026-12-05, planner, before any fit, selection or table; recorded by the stage-4 worker at 00:57 CST on the planner's instruction, after the train capture had closed; it confirms the five readings that section 2.7 left open, as implemented, and changes no rule, grid or reading of the code).**

1. After a guard failure the 0.5-point window (A4 (1)) is formed again from the best REMAINING score: confirmed.
2. When no candidate is left, the HOLD stage scores P0 and P2 only: confirmed.
3. The done marker of the train capture must begin with COMPLETE: confirmed, and it does. The controller of the train capture (track MAIN/traindev) ended FINAL_CHECKS_FAILED on one scene, s994350 (its stock scan was rewritten after the T2 capture by a repeated generation attempt); that scene is excluded as a failure, and a manual final chain of MAIN/traindev (CPU jobs 35788264 to 35788271) wrote `ctl/DONE` beginning with COMPLETE (accepted 127, both captures pass 118; the two numbers are those of the file, read at 00:56 CST) and `lists/FINAL_OK`. The train set of this study is the list `lists/train_plates_both.txt` of that final chain (118 lines at 00:56 CST).
4. The 5 % rule of A4 (5) counts all rows of one condition (RF, G, C0) of the other session's table: confirmed.
5. Guard 1 cannot pass on a table that has no item of 80 mL or more: confirmed. If that happens on the FIT tables, the worker stops and reports; nothing is decided.
6. For the record: the planner read the other session's size-stratified delivery (PAR/posereal, entry of `COORDINATION.md` of 2026-12-04 23:18 CST) after A4 was committed (22:52 CST) and before the fit; no rule was changed after reading it.

**Correction to 0.4 (planner, 2026-12-06 20:56 CST).** The sentence of 0.4 "Train, validation and older-development families are disjoint from the sealed families, so HOLD concerns set (a) only" is not accurate for the older development plates (set (d)). Checked on 2026-12-06 from the item metadata: 7 of the 25 family names of set (d) belong to 5 sealed family units (18 of its 66 items, on 11 of its 21 plates; 8 mesh ids are used by both sets), and one of those items is of the HOLD family Peach. The validation plates and the train development set share no family, no category and no mesh with the sealed set. Consequences for this note: none of its numbers changes. Set (d) is a CHECK set here, and its HOLD-family item was already left out of the older-plates tables (65 scored items). The sentence should read: "Train and validation families are disjoint from the sealed families; the older development plates share five family units with them, among them one item of a HOLD family, which is excluded wherever HOLD items are excluded."
