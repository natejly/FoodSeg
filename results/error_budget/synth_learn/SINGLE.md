# Single-item held-out feature extraction + learned-volume integration (extract-only, no model scored)

No learned model was run on these sets. The only metrics below are the geometric baselines (sanity check of the extraction path).

## Sets and how the 3.18 % / 1.98 % were produced

Both numbers are `run_meal` with the carve-stack default (all views stride 1 + derived shell model + hidden-volume `frac`), `--volume auto`, poses = arkit, oracle names + GT masks (`eval.mf3d_e2e_run` mode A), scored as sum of item `volume_ml` vs GT (REAL_AND_DEFAULTS Part 1, VERIFY.md). Legacy (`--carve-legacy`, stride 2, 0.7 mm shell) = 4.86 / 4.38.

| set | scans | key filter | GT volume |
|---|---|---|---|
| MF3D held-out 63 | `$PROJ/data/metafood3d/e2e_scans/orbit/<key>` | `$PROJ/resume_carve/out/keys_mf3d_heldout.txt` (63 keys) and `watertight and not bowl` | `mesh_vol` |
| NV-3D clean 99 | `$PROJ/data/nv3d_e2e/scans/orbit/<key>` | `truth_src != "ref"` (105 -> 99) | `vol_gt` |

## Path (`pipeline/eval/synthlearn_single_extract.py`, sbatch `scripts/bouchet/synthlearn_single_extract.sbatch`)

Frozen harness `$PROJ/resume_synthlearn/repo_fs` (+ new files only). `posecorr_split_run.run_scene` needs a rendered synth scene (GT points, clean depth, GT dish), so the wrapper redoes its steps for a scan with only `gt/masks`: fuse (1.5 mm, stride 1, conf >= 1) -> `fit_support_plane_info(up +Y)` -> stock `lift_for_meal` on the masks (resized to the RGB size, like the harness) -> items with >= 50 points above the support -> the unchanged harness hook chain (`carvefix_synth` + `synthstack_run` amodal/a_obs/kind) -> `synth_learn.features.extract_scene`. Differences from the synth harness (stated, not removable):
* Support = the fitted table plane (`FlatSupport`; `prep.gt_support` and `stack_fracs` patched). `sup_gt_*` columns are 0, grid channel `support_gt` is 0, `container_kind_gt` None.
* Oracles: GT masks, GT names (instances.json), no GT poses (clean ARKit-like poses of the scan, no drift, no refinement), 26 frames (24 orbit + 2).
* Amodal model applied as in the harness: `amodal_add_ml` = 0 on all 63 / 99 items (isolated).
* Labels: `lbl_gt_ml` = mesh_vol / vol_gt; extra columns `lbl_key, lbl_truth_src, lbl_watertight, lbl_bowl, lbl_vol_gt_sheet, lbl_mesh_vol, lbl_category`; `lbl_asset_id` = scan key (every scan its own asset); `lbl_source` = `mf3d_single` / `nv_single`.
* Check columns: `chk_runmeal_new_ml` / `chk_runmeal_legacy_ml` (frozen `run_meal.run`, two extra runs per scan), `v_geo_ml = v_r2_ml - hidden_frac_excess_ml` (the run_meal default estimate computed in this path).
* Scene ids are `s_<key>`; one item per scene.

Outputs: `$PROJ/resume_synthlearn/feats/single_mf3d/` (63 rows) and `.../single_nv3d/` (99 rows), each `features.csv` + `grids.npz` + per-scene files. Jobs: smoke 32973549 (MF3D 2 scans), 32973550 (NV, empty after filter: first key was a `ref` scan), 32973953 (NV 2 scans); full MF3D array 32973960 (0-7) + merge 32973962; full NV array 32973961 (0-7) + merge 32973963; baseline checks 32974551 (MF3D), 32974758 (NV). About 27 s per scan.

## Baseline sanity check (median APE, signed median; `eval.synthlearn_single_score` without a checkpoint)

| estimator | MF3D held-out 63 | NV-3D clean 99 |
|---|---|---|
| `chk_runmeal_new` (frozen run_meal, new default) | **3.18** / +1.08 | **1.98** / -0.44 |
| `chk_runmeal_legacy` (`--carve-legacy`) | **4.86** / +0.96 | **4.38** / -3.27 |
| `v_geo` (this path: shell model - hidden frac) | 3.43 / +0.98 | 2.17 / -0.61 |
| `v_r2` (harness R2: all views + shell model, no hidden model) | 4.86 / +4.86 | 5.81 / +5.61 |
| `v_stack` (= v_r2: amodal adds 0, no topping items) | 4.86 / +4.86 | 5.81 / +5.61 |
| `v_r0` (all views + constant 0.7 mm shell, the harness "shipped default") | 6.55 / -3.71 | 10.38 / -10.08 |

The `run_meal` rows reproduce the known numbers exactly (3.18 / 1.98 and 4.86 / 4.38; mean / p90 also match VERIFY.md: 7.90 / 20.9 on MF3D new). The feature path's own default estimate `v_geo` is within 1.4 % per item of run_meal-new (median -0.06 %) but its median APE is 0.25 pp / 0.19 pp higher: the harness fuses stride 1 / conf >= 1 and uses a stock lift, run_meal fuses stride 2 and carves conf >= 2. So the path is correct but not bit-identical to run_meal; use `chk_runmeal_new_ml` as the "geometric default" when quoting 3.18 / 1.98, and `v_geo_ml` as the fallback of the integration module (same estimator the features are built from). The stack rungs `v_r2` / `v_stack` / `v_r0` are not comparable to 3.18 / 1.98: on isolated single objects the amodal add and the sauce layer are inert, and the harness R0 uses the 0.7 mm shell with all views (the known over-shell, CARVE_FIXES).

## Integration (opt-in, nothing in foodscan edited)

* `pipeline/synth_learn/learned_volume.py`: `apply(df, ckpt, contact_cm2=None, kinds=None, flag_width=None, flag_keep=None)` -> columns learned_ml, model_ml, fallback_ml, applied, flag_uncertain, width, q10/q50/q90, gate.
* `pipeline/eval/synthlearn_run_meal.py SCAN --learned-volume CKPT`: runs `foodscan.run_meal.run` (new default stack) and the harness feature path, matches items, adds `volume_learned_ml`, `learned_applied`, `learned_flag_uncertain`, `learned_q10_ml/q90_ml` to each item and a `learned` table to the JSON. `volume_ml` and mass are unchanged (mass is not recomputed). Run with the frozen `repo_fs` on the PYTHONPATH.
* Gate rules: default all items; `--gate-contact [CM2]` only items with `contact_total_cm2 > CM2` (no value = any touching item); `--gate-kinds a,b` only these kinds (`density_table.infer_kind`); both together = AND. Items outside the gate keep the geometric default (`v_geo_ml`, else `v_r2_ml`). On isolated single-item scans a contact gate leaves every item on the geometric default by construction.
* Uncertainty flag: `--flag-width W` (log q90/q10 > W) or `--flag-keep K` (OOF threshold from `FROZEN.json` next to the checkpoint, K in 1.0 0.9 0.8 0.7 0.5; needs `synth_learn.final.freeze` output); neither -> never flagged.
* Scoring: `pipeline/eval/synthlearn_single_score.py` (baselines only without `--ckpt`; with `--ckpt` it requires `--confirm-look` because these sets are held-out transfer tests). sbatch `scripts/bouchet/synthlearn_single_score.sbatch`.
* CLI smoke with a dummy checkpoint (fitted on random toy rows, never a real model): jobs 32974858 (Avocado, `--gate-contact`: not applied, learned = v_geo 81.2 mL vs run_meal 81.0) and 32974859 (Bagel ungated: applied). Features re-extracted after the final refactor are identical to the full-run ones (job 32974857). Cluster layout: new files overlaid into `repo_fs` (`eval/synthlearn_single_extract.py`, `eval/synthlearn_run_meal.py`, `eval/synthlearn_single_score.py`, `synth_learn/learned_volume.py`, `synth_learn/model.py` copy); test copy in `$PROJ/resume_synthlearn/code_single`.
* Tests: `pipeline/synth_learn/tests/test_learned_volume.py` (6 tests, dummy checkpoint fitted on random toy rows; pass on the cluster env, job 32974536; local python has no pandas).
