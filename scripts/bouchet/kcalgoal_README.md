# kcalgoal: end-to-end calorie baseline, resume sequence

P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36  S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36. ssh form: see /tmp/segbench_plan/BRIEF.md (ControlPath form; if it hangs, Nate must re-authenticate).
Everything below runs on the cluster; local worktree: /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes.

0. Status: `tail $P/kcalgoal/STATUS.md; squeue -u $USER; ls $P/kcalgoal $S/kcalgoal/e2e/runs/*/kcalgoal | head`.
1. Deploy the current commit (fresh dir per commit; data and checkpoint are not in the archive):
   `git archive HEAD pipeline scripts results/plated_volume/frozen/stack_sam_v2.pkl | ssh ... "mkdir -p $P/kcalgoal/code_<sha8> && tar -x -C $P/kcalgoal/code_<sha8>"` then
   `echo <sha8> > COMMIT; cp -r $P/kcalfb/code_70989e20/data $P/kcalgoal/code_<sha8>/`.  Inputs already there: `$P/kcalgoal/list.txt` (69 scenes: 12 pilot + 57 QA round-0 passes),
   `$P/kcalgoal/complete_dataset_nutrition_v2.xlsx`.
2. Truth audit (CPU): `export CODE=$P/kcalgoal/code_<sha8> MODULE=eval.kcal_e2e_truth ARGS="--list $P/kcalgoal/list.txt --xlsx $P/kcalgoal/complete_dataset_nutrition_v2.xlsx --out $P/kcalgoal/truth.json"; sbatch --export=ALL $P/kcalgoal/kcalgoal_cpu.sbatch`
   (job 35510810 was submitted with code_1b8bf72d; check `$P/kcalgoal/truth.json` first.)  Read: scale_implied in [0.95,1.05], kcal100_gt == kcal100_sheet, fndds_code_row.kcal100 vs kcal100_sheet (circularity),
   our_name_kcal100 vs kcal100_sheet (name matching), mesh_vol_vs_sheet_vol, rho_true_g_ml.
3. GPU run (max 2 copies at once; resumable): `export CODE=$P/kcalgoal/code_<sha8>; sbatch --export=ALL $CODE/scripts/bouchet/kcalgoal_gpu.sbatch` (optionally a second copy).
   First smoke on 1 scene: `LIST` pointing to a one-line list, `ROOT=$S/kcalgoal/smoke`.  Outputs: `$S/kcalgoal/e2e/runs/<arm>/kcalgoal/<scene>.json (+ .lift.npz)`, `$S/kcalgoal/e2e/main/<arm>/<scene>/`.
   Check the pipeline fingerprint / checkpoint check: every run json has `pipeline_version`, `learned.applied`, `plated_gate`; a VersionMismatch error shows as `error` in the json.
4. Overlap files (CPU, per arm, needed for the strict item pick): for A in vlm gtnames gtmasks:
   `python -m eval.samlift_freed overlap --runs $S/kcalgoal/e2e/runs --variant $A --list $P/kcalgoal/list.txt --out $S/kcalgoal/e2e/ov/$A`  (CPU job via kcalgoal_cpu.sbatch, MODULE=eval.samlift_freed, ARGS="overlap ...").
5. Score (CPU): MODULE=eval.kcal_e2e_plated ARGS="--root $S/kcalgoal/e2e --list $P/kcalgoal/list.txt --out $P/kcalgoal/score"  -> `$P/kcalgoal/score/results.{json,md}`.
6. Write `$P/kcalgoal/BASELINE.md` and copy to `docs/KCAL_E2E_BASELINE.md` (tables from results.md + truth audit + exact commands), commit.
Append a timestamped line to `$P/kcalgoal/STATUS.md` after each step.
