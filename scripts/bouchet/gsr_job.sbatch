#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --job-name=gsr_job
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/gsr/logs/%x-%j_%a.out
# gsrecon: run one command with the thesis env (torch + open3d) from a deployed code dir.  env (export, then sbatch --export=ALL):
#   CODE  deployed tree (contains pipeline/)     CMD  the command run from $CODE/pipeline (e.g. "python -u -m eval.gsr_run eval --list ... --out ...")
#   optional: SHARDED=1 with --array: appends "--shard $SLURM_ARRAY_TASK_ID --nshards $NSHARDS"
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
[ -f $CODE/COMMIT ] && export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
cd $CODE/pipeline
nvidia-smi -L | head -1
S0=$(date +%s)
C="${CMD:?}"
[ "${SHARDED:-0}" = 1 ] && C="$C --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}"
eval "$C"
RC=$?
echo "$(date -Is) gsr_job job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=$CMD" >> $P/gsr/STATUS.md
exit $RC
