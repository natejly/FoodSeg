#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/logs/%x-%j.out
# splatfuse GPU job, gsplat env (the gsrecon env: python 3.10, torch 2.4.1+cu124, gsplat 1.5.3 wheel, sm_90 -> H100 only).  env: CODE, CMD (a shell snippet run in $CODE/pipeline), optional TORCH_HOME dir.
# ONE GPU job at a time; logged in COORDINATION.md before every submission.  sbatch --job-name=splat_xxx --time=... --export=ALL
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1
. $(conda info --base)/etc/profile.d/conda.sh
conda activate $S/gsr/envs/gs310
export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$S/splat/pylibs TORCH_HOME=${TORCH_HOME:-$S/splat/torch_home}
cd $CODE/pipeline
nvidia-smi -L | head -1
S0=$(date +%s)
eval "${CMD:?}"
RC=$?
echo "$(date -Is) splat gpu job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=$CMD" >> $S/splat/STATUS_jobs.log
exit $RC
