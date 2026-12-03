#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
# After the synthetic SfM+MVS GPU job: recompute aligned pose sets (CPU), then submit pose / depth eval, the volume arms and the VolE path for N = 48 and 96 (and the oracle arms).
# env: CODE.  Submits with sbatch from inside this job (CPU jobs only).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
python -u -m eval.mvsgeo_sfm --list $P/mvsgeo/lists/A_all.txt --out $S/mvsgeo/sfm_A --redo-variants
export CODE NSHARDS=6
for L in A_n48 A_n96; do
  MOD=eval.mvsgeo_eval ARGS="pose --list $P/mvsgeo/lists/$L.txt --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/eval_A --runs $S/mvsgeo/runs_A" sbatch --nice=300 --array=0-5 --job-name=mvsgeo_pose_$L --export=ALL $CODE/scripts/bouchet/mvsgeo_py.sbatch
  MOD=eval.mvsgeo_eval ARGS="depth --list $P/mvsgeo/lists/$L.txt --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/eval_A --max-frames 8" sbatch --nice=300 --array=0-5 --job-name=mvsgeo_depth_$L --export=ALL $CODE/scripts/bouchet/mvsgeo_py.sbatch
  for arm in sfm sfm_ls sfm_lsl sfm_icp mvs mvs_fill_lsl mvs_ivw_lsl; do
    MOD=eval.mvsgeo_run ARGS="--list $P/mvsgeo/lists/$L.txt --sfm $S/mvsgeo/sfm_A --out $S/mvsgeo/runs_A --arm $arm --cond gt" sbatch --nice=300 --array=0-5 --mem=48G --job-name=mvsgeo_run_${arm}_$L --export=ALL $CODE/scripts/bouchet/mvsgeo_py.sbatch
  done
done
echo "$(date -Is) mvsgeo_post submitted n48/n96 eval + arms" >> $P/mvsgeo/STATUS.md
