#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sp2/logs/%x-%j_%a.out
# samprompt2 CPU job.  env: CODE, MOD, ARGS, SHARDED (1 = append --shard/--nshards from the array).  sbatch --array=0-7 --export=ALL
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MOD=${MOD:?}; ARGS=${ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && [ "${SHARDED:-1}" = 1 ]; then SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"; fi
S0=$(date +%s)
eval "python -u -m $MOD $ARGS $SH"
echo "$(date -Is) sp2 cpu $MOD job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/sp2/STATUS.md
