# Merge of `resume-precrash` into `nov-checkpoint`: resolution log and verification

Date 2026-11-26. Merge base `e351597c`. `nov-checkpoint` side: `9643afd6` (TrueDepth capture, depth odometry for pose-less scans) plus a snapshot commit `20a6fbfb` of the uncommitted tree. `resume-precrash` side: 52 commits (pose refinement, dish surface, hull excess, mask evidence, partition, the verified volume stack) plus `8d6fb7df` (the worktree's uncommitted `results/BEST_RESULTS.md` edit). `.DS_Store`, `*.pdf`, `iamges/` and `.superpowers/` are in `.gitignore` and were not committed.

## Conflict summary

638 conflicted paths: 628 add/add, 10 content.

### add/add (628): taken from `resume-precrash`
The snapshot held untracked copies of files that `resume-precrash` had committed later: 20 `scripts/bouchet/*.sbatch`, ~13 `pipeline/eval/*.py`, `pipeline/amodal/mf3d_run.sbatch`, `tests/test_fill_voxels.py`, `tests/test_pose_correct.py`, four `results/**/*.md` and about 580 files under `results/metafood3d/e2e/runs/sam3d_mf3d_v1/` (rows/*.json, figures, README, per_object.csv). Spot checks of the logic files (`carve_decomp.py`, `mf3d_e2e_run.py`, `mf3d_to_scan.py`, `posecorr_split_run.py`, `test_fill_voxels.py`, `test_pose_correct.py`) show the `nov-checkpoint` copy is an older state of the same file (it lacks `mask_perturb`, `--noise-profile`, `--pose-refine`, the rotated-box test and the shell tests that the other side has). Result rows differ in numbers because the `resume-precrash` run is the later one. Nothing in the `nov-checkpoint` copy was newer, so no behaviour is lost. The old copies stay in history in `20a6fbfb`.

### Logic vs logic hunks (content conflicts)

| file | `nov-checkpoint` did | `resume-precrash` did | resolution |
|---|---|---|---|
| `foodscan/depth_odometry.py` `_frame_plane` | `pc.segment_plane` (seed ignored by Open3D 0.20) | `volume.ransac_plane` (seeded numpy RANSAC) | Kept the TrueDepth code (`_level_pose`, `no_prior` handling in `refine_scan`) and applied the `ransac_plane` change to all three plane fits: `_plane`, `_frame_plane` and, new, `_level_pose` (it also used `segment_plane`). `_level_pose` now takes the seeded fit too, which can only make it deterministic. |
| `foodscan/loader.py` `Scan.__init__` poses=auto | `odometry` if `poseSource == "none"` or `arkit_runaway` | `odometry` if `arkit_runaway` | Kept the `nov-checkpoint` line (it is a superset). |
| `foodscan/labels.py` `merge_contiguous` | unchanged signature | adds `keep_apart` / `apart_generic` (instance-aware merge), `pair_evidence`, `make_keep_apart` | Taken from `resume-precrash` (the other side had none of it). Default behaviour is unchanged (`keep_apart=None`). |
| `foodscan/run_meal.py` (12 hunks: imports, `_resolve_defaults`, view policy, `pose_refine`, dish surface, carve, CLI) | the older uncommitted `pose_correct` (feature drift correction) wiring and `stride=2` fuse | `pose_refine`, view policy, dish surface, shell model, `carve_legacy`, partition | Taken from `resume-precrash` for every conflicting hunk. `pose_correct` was the earlier design that `pose_refine` replaced (`results/error_budget/POSE_REFINE.md`). The auto-merged, non-conflicting `nov-checkpoint` changes stay. `run_meal` defaults are the verified final ones (BEST_RESULTS.md). |
| `foodscan/volume.py` (10 hunks: `carve_survivors`, `carve_plan`, `carve_item_volume`, `carve_shell_corrected_ml`) | older carve voting and the uncommitted shell tweaks | `auto_carve`, `carve_no_return`, `vote_frac`, `carve_shell_model_ml`, hidden-volume `frac` | Taken from `resume-precrash`. The `nov-checkpoint` hunks are earlier states of the same functions. |
| `foodscan/density_table.py` | comment lines about the "pile" test | newer comment lines (same decision: pile and pieces not applied) | `resume-precrash`. Comment only. |
| `data/density/bulk_density.csv` | alias edits on `muffin`, `cake`, `chocolate`, `french fries`, `cornbread` | same rows with other aliases, plus new rows `brownie`, `banana bread`, `pie`, `quiche`, `fish cake`, `hash brown`, `cookie`, `quesadilla` (FSANZ) | `resume-precrash`: it splits the former aliases into their own rows. Changes mass for foods named by those aliases. This is the only hunk in the merge that moves mass numbers, not volume. |
| `data/density/sources.md`, `tests/test_density_table.py` | no addition in the hunk | adds the source notes and tests for the new rows | `resume-precrash`. |
| `eval/sam3d_real/improve/common.py` `fill_voxels` | divs 160/120/100 | divs 64/56/48 plus a `fine` fallback | `resume-precrash` (committed later, with the MF3D mesh evidence in `FILL_FIX.md`). |

Files that merged without conflict but carry `nov-checkpoint`-only work (TrueDepth): `depth_odometry.py` (apart from the hunk above), `loader.py`, `tests/make_truedepth_scan.py`, `tests/test_truedepth_odometry.py`, `tests/test_loader_pose_source.py`, and the capture app.

## Name truncation fix
`foodscan/segment.py` `simplify` cut every name of three or more words down to its last two words even with the simplification table off (default), so "mac and cheese" became "and cheese" as the SAM 3 prompt and as the item's name. It now returns the cleaned name whole unless simplification is opted in. Test: `pipeline/tests/test_segment_names.py` (failed before: `['and cheese'] == ['mac and cheese']`, passes after). Existing opt-in behaviour ("red onion slices" -> "onion slices") is tested too.

## Verification

### Test suite (laptop, pyenv 3.10.9, `OMP_NUM_THREADS=2`)
`cd pipeline && python -m pytest -q tests`: **343 passed, 22 skipped, 0 failed** (974 s), including `test_truedepth_odometry.py`, `test_loader_pose_source.py` and `test_pose_refine.py` (`test_deterministic` did not flake). `test_segment_names.py` was added after this run started and passes on its own with `test_segment_v2.py` and `test_mass_step.py` (27 passed, 2 skipped). Bare `python -m pytest -q` from `pipeline/` also collects `eval/` and `synth_learn/`, `sam3d_fuse/`; six of those modules fail at collection here because `timm`, `pandas` and similar are not installed in this interpreter. That is an environment gap, not a merge effect.

### Reproduction of the verified volume numbers (Bouchet, own dir `$PROJ/demo_app_verify/`)
`results/error_budget/VERIFY.md` records the headline rows for commit `88aab05a` (legacy flags). The final defaults, which are what the main path uses, are in `VERIFY_FINAL.md` and `BEST_RESULTS.md` section 3.1 (F = no flags). The merged tree was copied from the laptop (`pipeline`, `scripts`, `data/density`) to `$PROJ/demo_app_verify/code` and run with the recorded harness (`pipeline/eval/verify2_run.sbatch`, only the root dir changed, config F = no flags: `python -m eval.mf3d_e2e_run SC OUT A --variants orbit --volume auto`), oracle names and ground-truth masks, same scan sets and held-out key list (`$PROJ/resume_default/keys_mf3d_heldout.txt`).

| set | jobs | n | recorded (VERIFY_FINAL.md) | merged tree | per scan vs the verifier's F run |
|---|---|---|---|---|---|
| MF3D held-out | 34834940 (array 0-5) | 63 | 3.37 % median APE | **3.368 %** | 63 / 63 bit-identical |
| NV-3D clean | 34834941 (array 0-7) | 99 | 2.17 % | **2.173 %** | 99 / 99 bit-identical |

Gate: within +-0.3 pp. Result: pass, difference 0.000 pp, per-scan estimates identical to 1e-6 relative. Estimate = sum of `volume_ml` over items with `volume_envelope_ml > 0`; truth = `mesh_vol` (watertight MF3D) or `vol_gt` (NV-3D, excluding `truth_src == "ref"`). Script: `$PROJ/demo_app_verify/cmp.py`; outputs `$PROJ/demo_app_verify/out/{mf3d,nvc}/F/`.

Not rerun here: drifted sets, 5 mm noise, synthetic plated scenes, real scans (end to end on real scans is the main-path task).
