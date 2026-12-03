# tdsim: TrueDepth vs LiDAR paired volume comparison, resume sequence

State is logged in `$P/tdsim/STATUS.md`; read it first. All paths: `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`. Writes only under `$P/tdsim`, `$S/tdsim`.
ssh form: `ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'` (needs the Yale VPN). At most 2 GPU jobs (gen arrays, dump).

## 0. Deploy (local, from the worktree root, after committing)
```
SHA=$(git rev-parse --short=8 HEAD)
git archive HEAD pipeline scripts data | ssh ... "mkdir -p $P/tdsim/code_$SHA && tar -x -C $P/tdsim/code_$SHA && git rev-parse HEAD > /dev/null; echo FULLSHA > $P/tdsim/code_$SHA/COMMIT"
ssh ... "cp -r $P/tdsim/code_0c88be30/data/density $P/tdsim/code_$SHA/data/"      # gitignored data; checkpoint is $P/tdsim/stack_sam_v2.pkl (sha256 f190d385...)
```
## 1. Generate (GPU; smoke submitted earlier as 35510284 crowded 903030-2 and 35510285 sparse 903000-2, code_0c88be30; outputs `$S/tdsim/gen/{scans,specs,raw}`)
```
export CODE=$P/tdsim/code_<sha>
IDS="$(seq -s' ' 903000 903029)" LAYOUT=sparse  sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --array=0-29%6 --job-name=tdsim_gen_sp --export=ALL $CODE/scripts/bouchet/tdsim_gen.sbatch
IDS="$(seq -s' ' 903030 903059)" LAYOUT=crowded sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --array=0-29%6 --job-name=tdsim_gen_cr --export=ALL $CODE/scripts/bouchet/tdsim_gen.sbatch
```
Re-running the same command skips finished scenes (gt.json marker). Check `$S/tdsim/gen/failed/`. Do not submit the full sets before the 6-scene smoke passes QA.
## 2. QA gate, scene list, lists
```
sbatch --job-name=tdsim_qa --export=ALL,CODE=$CODE,STAGE=qa $CODE/scripts/bouchet/tdsim_stage.sbatch
sbatch --job-name=tdsim_lists --export=ALL,CODE=$CODE,STAGE=lists,VARIANTS="td tdclean lidclean td_nopose" $CODE/scripts/bouchet/tdsim_stage.sbatch   # after the variants exist, or run once more after step 3
```
## 3. Variants (CPU, ~20 s per scene per noisy variant)
```
# NEVER put a comma list in --export=...: export in the shell, then --export=ALL (a comma list silently truncates to its first item)
export CODE STAGE=make NSHARD=8 VARIANTS=td,tdclean,lidclean,td_nopose
sbatch --array=0-7 --job-name=tdsim_make --export=ALL $CODE/scripts/bouchet/tdsim_stage.sbatch
# sensitivity (list variants: python -m eval.tdsim_make --list-variants): VARIANTS=sens_p1_s0.3,sens_p1_s1,sens_p1_s1.5,sens_p2_s0.3,sens_p2_s1,sens_p2_s1.5,sens_noshadow,sens_noedge
```
## 4. SAM 3 dump once on the shared RGB (GPU)
```
sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --cpus-per-task=6 --mem=48G --time=02:00:00 --job-name=tdsim_dump --export=ALL,CODE=$CODE,STAGE=dump $CODE/scripts/bouchet/tdsim_stage.sbatch
```
## 5. Volume runs (CPU, work stealing; `VARIANT` x `COND`)
```
for V in lidar td tdclean lidclean; do for C in sam gt; do
  sbatch --array=0-7 --job-name=tdsim_run_${V}_$C --export=ALL,CODE=$CODE,STAGE=run,VARIANT=$V,COND=$C $CODE/scripts/bouchet/tdsim_stage.sbatch; done; done
# pose realism (poseSource none -> depth odometry; GT frame registration inside tdsim_run):
sbatch --array=0-3 --job-name=tdsim_run_nopose --export=ALL,CODE=$CODE,STAGE=run,VARIANT=td_nopose,COND=sam,POSES=auto $CODE/scripts/bouchet/tdsim_stage.sbatch
# sensitivity: same with VARIANT=sens_*, COND=sam
```
Runs land in `$S/tdsim/runs/<variant>_<cond>/tdsim/<scene>.json` (`pose_eval` inside for poses=auto).
## 6. Score
```
export STAGE=score ARMS=lidar_sam,td_sam,tdclean_sam,lidclean_sam BASE=lidar_sam OUTN=main_sam
sbatch --job-name=tdsim_score --export=ALL $CODE/scripts/bouchet/tdsim_stage.sbatch
# GT-mask condition: ARMS=lidar_gt,td_gt,tdclean_gt,lidclean_gt BASE=lidar_gt OUTN=main_gt ; sensitivity: ARMS=td_sam,sens_*_sam BASE=lidar_sam OUTN=sens
```
Outputs `$P/tdsim/results/<OUTN>/summary.{md,json}`; copy to `results/tdsim/` in the repo and cite those paths in docs/TRUEDEPTH_SIM.md.
Note: the scorer's `corr` rows use the LiDAR-trained correction (off-distribution for TrueDepth). Dense-frame (96 view) odometry variant needs new renders with `--views 96` (not scripted yet).
