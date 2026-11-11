# Amodal-first, scene-level volume partition with SAM 3D: partial result (ceiling A, rung B, partition rules; learned separator and C pending)

Branch `resume-precrash`, 2026-11-11. Status: **partial**. The SSH ControlMaster to Bouchet expired (Duo) mid-run; the jobs listed below keep running on the cluster, but the steps that needed my attention afterwards (train separator, v3-test / v4 one-shot) were not started. Numbers below are copied from the cluster tables `$PROJ/resume_amodal2/tables_A_v3val.md` and `tables_B_v3val.md` (not yet pulled to the laptop). Items marked UNVERIFIED were not re-checked.

## Verdict so far

1. **The approach is bounded.** Ceiling A (GT shapes, placement from the visible surface only, full scene composition) gets **9.3 % median APE on v3 dev (75 items; GT pose: 8.6 %)** against the learned model's 13.1 % and the geometric stack's 15.2 % on the same items. Change vs learned: -3.9 [-8.1, +1.2] (CI contains 0). 5 % is not reachable: even GT shape at GT pose is 8.6 % (7.3 % on the clean subset).
2. **SAM 3D shapes in the same composition (rung B) do not help.** 12.3 % (3-view consensus) / 14.9 % (best single view) vs 12.4 % for the no-shape geometric partition (rule c) and 13.1 % learned. Vs learned -0.8 [-5.3, +6.3]. On stacked items SAM 3D is worse than the shape-free rule (19.5 vs 14.3 %).
3. **What bounds it is not the shape or the registration but the pile budget.** Median |pile error| (voxels of the scene budget that are not in the item's GT shape, minus GT voxels outside the budget) is 8.5 % of the item volume even with GT shapes at GT pose; the partition error with GT shapes is 0.2 %. The budget is the carve survivor set under the visible envelope (scene total / GT total = 0.992 median, so the total is right on average; per item it is not).
4. **The useful by-product is a shape-free partition.** Rule c (each unobserved voxel of the budget goes to the item whose visible surface is nearest in 3D) gets **12.4 %** with no SAM 3D, no learning and no fitted constant: -2.8 [-8.1, +2.4] vs the geometric stack, -0.7 [-6.7, +4.2] vs learned (dev; v3 val). It is the right baseline for the separator question.

Go / no-go: ceiling A is not clearly below the learned model, so per the brief the expensive steps were not started (no SAM 3D inference on training scenes, no features-in-learned-model run C, no v4 one-shot D for the SAM path). v4 was NOT looked at by anything in this work (v4 look log untouched); v3 test not looked at.

## Design as built (`pipeline/amodal_scene/`, `pipeline/eval/amodalscene_*`, `scripts/bouchet/amodalscene_*`)

* `scene.py`: scene context from a frozen harness output (refined poses, GT dish support, GT masks, 24 views): voxel grid (3 mm) in the table-plane frame; **scene-level carve** (every voxel some views saw past: observed free space, as a 3D distance field); **budget S** = voxels in columns under the visible food, above the dish support, below the visible top, not seen past. No per-item hull anywhere.
* `register.py`: visible-only similarity registration (copy of `sam3d_fuse.register`, changed): obs term (point to surface), free-space penetration (scene-level), support height field (dish, not a flat plane), exclusion of the other items' observed points. Soft-L1. `perturb` makes the GT-shape start: level 0 none, 1 = 15 deg / 10 mm / x0.85-1.15, 2 = 30 deg / 20 mm / x0.7-1.3.
* `shapes.py`: GT meshes in the pipeline frame (via `sam3d_fuse.synth_gt`, open nv3d meshes allowed and filled by the leak-robust fill) or SAM 3D meshes (`sam3d_fuse.place`, refined pose of the same frame), as signed-distance claims.
* `compose.py`: **three partition rules** over S, plus the explicit 3D interface (area of faces between voxels of different owners, per pair) and the confusion of assigned owner against GT owner (GT per-voxel ownership = the GT mesh containing the voxel):
  * a: vertical columns (label of the visible top of the column; what carving with an owner filter does today);
  * b: completed-shape claim (deepest signed distance wins a contest; a skin of 0 / 4 / 10 mm under the visible top keeps its visible owner; unclaimed voxels fall back to c);
  * c: 3D nearest visible labelled point.
  Unclaimed and multiply-claimed fractions of S are stored per scene.
* `separator.py` + `eval/amodalscene_prep.py` / `amodalscene_sep_train.py`: learned per-voxel separator (candidate-owner and void classifiers, gradient boosting; features only from visible geometry and kinds; GT per-voxel owner from the scenes' own meshes, which the generated training scenes provide). Code written and smoke-tested (v3 train s000001/s000002: 88 s and 145 s per scene, 2 of 3 and 3 of 5 items "known"); **not trained or scored**.
* Tests: `pipeline/amodal_scene/tests/test_compose.py` (1 passes: claim rule moves hidden voxels, volume conserved, interface reported).
* Snapshot: `$PROJ/resume_amodal2/snap/` = `resume_synthlearn/repo_fs/pipeline` + `data` (frozen harness, `volume.py` md5 32147b9c = resume_synthstack fecafac1) + `sam3d_fuse` from `resume_s3dfuse/code`; my package rsynced to `$PROJ/resume_amodal2/code/`. Harness outputs are the frozen `resume_synthstack/out/refine_{v3,v4}` (not recomputed).
* Constants: voxel 3 mm; margin / min_votes from the harness `carve_plan`; skins {0, 4, 10} mm; claim tolerance 0; registration weights as in `register.py` (w_free 1, free_tol 2 mm, w_sup 5, w_oth 1, oth_tol 2 mm). Nothing was fitted; skin was swept on v3 val only and is reported (it moves b by < 1 pp).

## Ladder A: ceiling with ground-truth shapes (v3 val = dev, 30 scenes)

Item set: items with a GT mesh and GT volume > 1 mL: 75 items; **clean** = mesh volume within 8 % of gt_ml and observed points within 4 mm of the GT mesh at GT pose: 64 (v3 scene s000240, the strongest pose-drift scene, has GT meshes 5-25 mm off the fused cloud and open nv3d meshes float 10 mm above the support; those items fall out of "clean"). GT-mesh placement was checked per item (`place_nn_med_mm` in the JSON). Median APE %, skin 4 mm:

| variant | rule | 75 items APE (signed) | 64 clean |
|---|---|---|---|
| GT shape at GT pose (no registration) | b | 8.6 (-2.6) | 7.3 |
| GT shape, registered, start L0 (GT pose) | b | 8.9 (-1.9) | 8.8 |
| GT shape, registered, start L1 | b | 9.3 (-2.6) | 9.0 |
| GT shape, registered, start L2 | b | 9.6 (-2.8) | 8.8 |
| no shape | c | 12.4 (-2.3) | 12.3 |
| no shape | a | 21.7 (-1.8) | 17.6 |
| R4 stack (geometric full stack, same items) | | 15.2 (+1.9) | 12.2 |
| learned model (v3 val predictions, same items) | | 13.1 (-0.6) | |

Paired scene-clustered bootstrap of the change in median APE (all 75): L1 b vs R4 -5.9 [-10.3, -0.7], vs learned -3.9 [-8.1, +1.2]; GT pose b vs R4 -6.6 [-10.7, -1.4]; rule c vs R4 -2.8 [-8.1, +2.4], vs learned -0.7 [-6.7, +4.2].

Registration (GT shapes, 28 scenes, 63 items): median centre error 4.4 / 4.6 / 4.6 mm for L0 / L1 / L2 (p90 11 mm), median visible residual 0.6 mm, median scale 0.94-0.96, free-space violation 0.08-0.09, 3-4 s per fit. **The registration cost is small (8.6 -> 9.3 %); starting 30 deg / 20 mm off does not matter** (visible surface plus constraints suffices for GT shapes; for SAM 3D the start is its own pose).

Subsets (clean, 28-scene pull taken before the last two scenes finished; rule b, GT shapes; R4 baseline): isolated: GT pose 6.8, L1 7.4, c 10.0, R4 9.5 (n = 27). Stacked (stack_frac >= 0.1, n = 25): GT pose 13.4, L1 17.3, c 20.0, a 29.7, R4 15.2. Rigid (n = 16): GT pose 9.9, L1 13.4, c 12.6, R4 16.1. Even a perfect shape gets stacked items to 13 %, not 5 %. Full per-kind / bowl tables: not produced (bowl flag not extracted: UNVERIFIED), see `tables_A_v3val.md`.

**Go / no-go: bounded** (see Verdict).

## Rung B: SAM 3D shapes in the same composition (v3 dev, 30 scenes, stored per-view meshes, top 4 views by visible-mask area, visible-only registration, free scale)

| variant | rule | 75 items | 64 clean | isolated clean (31) | stacked clean (33) |
|---|---|---|---|---|---|
| SAM 3D best view (lowest cost) | b | 14.9 (-4.1) | 14.7 | 9.1 | 20.7 |
| SAM 3D consensus (median SDF of the 3 best views) | b | **12.3** (-3.4) | 10.7 | 9.2 | 19.5 |
| no shape | c | 12.4 (-2.3) | 12.3 | 8.6 | 14.3 |
| columns | a | 21.7 | 17.6 | 9.1 | 30.7 |
| R4 stack | | 15.2 | 12.2 | 9.5 | 17.9 |

Vs R4: consensus -2.9 [-8.3, +5.1], best -0.3 [-7.1, +7.0]; vs learned: consensus -0.8 [-5.3, +6.3], best +1.7 [-5.6, +8.0]. Unclaimed share of the budget (no mesh claims it, best-view run): 21 % median; GT-shape run: 10 %. Hidden-region SAM 3D accuracy per item (claimed volume vs GT hidden volume): stored (`claim_ml`) but not tabulated. Registration failure rate and the worst-10 items of rung B: **not examined** (tables on the cluster, no time before the connection dropped). Masks: only the stored visible masks were used; the amodal-mask-guess variant was not run (needs new GPU inference).

## Separating touching items

Interface = the faces between voxels of different owners inside S (`iface` per rule and pair in each scene JSON). Mis-assigned volume across the interface, as a fraction of each item's GT volume (all touching pairs, both sides; median / p90 %; v3 dev; skin 4):

| rule | all | rigid-rigid (p90) | rigid-soft (p90) | soft-soft (p90) | sauce-soft (p90) |
|---|---|---|---|---|---|
| a columns | 1.1 / 21.1 | 21.7 | 25.0 | 11.1 | 15.1 |
| b, SAM 3D consensus | 0.8 / 13.2 | 8.8 | 9.1 | 23.3 | 38.1 |
| b, SAM 3D best view | 1.0 / 15.5 | 12.0 | 10.6 | 23.9 | 19.9 |
| c nearest visible surface | 1.0 / 8.9 | 6.3 | 6.4 | 15.7 | 14.4 |
| b, GT shapes at GT pose (28 scenes) | 0.0 / 0.7 | 0.3 | 0.1 | 1.3 | 5.5 |

Winner by kind pair (p90, no GT shape): rigid-rigid c (6.3), rigid-soft c (6.4), sauce-soft c (14.4), soft-soft a (11.1; c 15.7; SAM 23.3). Medians are 0-3 % for every rule: separation of touching items is not where the error is.

Wrong partition vs wrong pile (median |.| of the item's GT volume, voxel based, 75 items): columns a: partition 14.8 %, pile 10.2; c: 7.3, 8.5; SAM consensus b: 5.9, 8.4; GT-shape b: 0.2, 8.5. So the total error of the item is mostly the budget (pile), which no partition rule changes; the partition matters most for stacked items (a 30.7 vs c 14.3 on clean stacked).

Same-kind touching items: the harness uses GT instance masks, so instances stay separate in every number above. What happens with the pipeline's own merged labels (two carrots as one label): rules a and c cannot split a merged label (they would return one volume for the merged item, as `run_meal` does today); rule b could split it only if two meshes are registered to the two halves of its observed points. **Not run** (UNVERIFIED).

Learned separator (2): needs only the generated scenes' meshes. GT per-voxel ownership comes from `sam3d_fuse.synth_gt.build_gt` on each scene's `specs/` (the generated scenes on scratch `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn/main/{train,val}` carry them); items count as known only if the mesh placement check passes (4 mm) and the mesh volume is within 8 % of gt_ml (open nv3d meshes often fail this, so the labels cover rigid-from-obj items less than soft items: a bias of the training set). Rows for v3 train (240), generated train (486), v3 val (30) and generated val (65) scenes are being generated; fit, row-level out-of-fold and val diagnostics (`amodalscene_sep_train.py`), the item-level score through `amodalscene_ceiling.py --sep model.pkl --no-gtpose --levels` (variant `nomesh` with rules a / c / s) and the one-shot v4 look are the next steps and were **not done**.

## Not done

* Learned separator trained and scored (rows in flight); v3 test and v4 one-shot for rule c / separator; run D for the SAM path (not warranted by the ceiling); C (SAM 3D features in the learned model: needs SAM 3D inference on training scenes, not started); E (single-item safety: not run; by construction the composition only changes items whose interface to another item is non-empty, but this was not measured on MF3D held-out 63 / NV-3D clean 99).
* Worst-10 items of rung B, registration failure rate, per-kind / bowl subset tables, amodal-mask variant, same-kind merged-label behaviour, per-item hidden-region SAM 3D error.
* Wall-clock cost per scene is only approximate: GT-shape ladder (3 registrations x items + 4 variants x 3 skins) 100-300 s per scene on 2 cores, setup (scene carve at 3 mm, EDT) about 20 s; SAM rung about 40 s for a one-item scene, minutes for 5 items (4 views x (SDF fill 4 s + fit 3-6 s) per item). No new SAM 3D GPU time was used (stored meshes); SAM 3D inference itself is 4.9 s / view (earlier measurement, not repeated).

## Jobs and outputs

* Ladder A v3 val: array 33007862 (debug 33007048); outputs `~/scratch_cpsc4900/cpsc4900_njl36/amodal2/ceilA_v3val/*.json`; tables `$PROJ/resume_amodal2/tables_A_v3val.md`.
* Rung B v3 val: array 33008238 (debug 33007863); outputs `.../amodal2/sam_v3val/*.json`; tables `$PROJ/resume_amodal2/tables_B_v3val.md`.
* Separator rows (running or finished, unchecked): 33009447 (v3 train, 24 shards) -> `.../amodal2/prep_v3train`, 33009448 (generated train, 40 shards) -> `prep_gentrain`, 33009449 (generated val) -> `prep_genval`, 33009450 (v3 val) -> `prep_v3val`; smoke 33008657 -> `prep_dbg`.
* Next commands (from `$PROJ/resume_amodal2/code`, after `ssh bouchet` re-authenticated): `python eval/amodalscene_sep_train.py --train .../prep_v3train .../prep_gentrain --val .../prep_v3val .../prep_genval --out sep.pkl --log sep.json` (with the `PYTHONPATH` of `scripts/bouchet/amodalscene_prep.sbatch`), then `DS=v3val OUT=sep_v3val XARGS="--sep sep.pkl --no-gtpose --levels" sbatch --array=0-9 scripts/bouchet/amodalscene_ceiling.sbatch` and `eval/amodalscene_report.py DIR --all-items`.
* Code (laptop worktree, uncommitted): `pipeline/amodal_scene/*`, `pipeline/eval/amodalscene_{ceiling,sam,prep,sep_train,report,dbg_place}.py`, `scripts/bouchet/amodalscene_{ceiling,sam,prep}.sbatch`.
