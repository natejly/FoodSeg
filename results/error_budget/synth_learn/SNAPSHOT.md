# Snapshot of pipeline/ for synth_learn

- Taken 2026-11-11 by `rsync -a --delete` (excluding `__pycache__`, `*.orig`) of the laptop worktree `pipeline/` to the cluster `$PROJ/resume_synthlearn/pipeline_snapshot/` (includes the new `synth_learn/`).
- `git rev-parse HEAD`: `f57492ad5add7d2d6ff0fd552ea434d696386b36`, branch `resume-precrash`.
- Dirty state at snapshot time (54 entries; another agent edits `pipeline/foodscan` concurrently, so the foodscan part of the snapshot is a moving target and is not used by generation):

```
 M pipeline/amodal/mf3d_run.sbatch
 M pipeline/eval/{lift_touch_eval,mask_evidence_real,mf3d_e2e_run,mf3d_labels_resim,mf3d_to_scan,real_defaults_analytic,real_defaults_synth,synthstack_sam}.py
 M pipeline/foodscan/{mask_evidence,run_meal,volume}.py
 M pipeline/tests/{test_carve_fixes,test_mask_evidence,test_mass_step}.py
 M scripts/bouchet/*.sbatch   (27 files: drift_*, lift_regress_*, mf3d_*, naming_v2_checks, nv3d_e2e, pose_refine*, posecorr, real_defaults_run, resume_default_run, sam3d_mf3d)
?? pipeline/eval/{final_analytic,final_stats,final_synth_run}.py
?? pipeline/foodscan/dish_surface.py, pipeline/foodscan/run_meal.py.orig (not synced)
?? pipeline/synth_learn/ (this work)
?? pipeline/tests/{test_final_stats,test_view_policy_dish}.py
?? scripts/bouchet/{final_analytic.sbatch,final_run.sbatch,final_submit.sh,final_synth.sbatch}
```

- Generator code check: `pipeline/synth/*.py` in the worktree is byte-identical (md5) to the cluster `$PROJ/pipeline/synth/` that rendered nvpilot_v3 / nvpilot_v4_test, except `evaluate.py` (analysis, not used for rendering) and `patch_leaf_mass.py` (local-only post-hoc script). So generation from the snapshot reproduces the v3/v4 generator.
