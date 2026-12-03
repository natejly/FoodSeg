#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/surfbias/logs/%x-%A_%a.out
# eval.surfbias_run on one shard of a tdsim list (jitter x sensor mechanism test, docs/SURFACE_BIAS.md 0.9).  Submit with -J sb_jit_<name>; env: CODE (deployed tree incl. data/), ARGS (CLI string).
# Array job: shard = array task id.  STATUS line to $P/surfbias/STATUS.md.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARGS=${ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
# ONE thread: the bit-reproducibility condition of the budget (docs/SURFACE_BIAS.md section 8)
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ]; then SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"; fi
S0=$(date +%s)
eval "python -u -m eval.surfbias_run $ARGS $SH"
echo "$(date -Is) ${SLURM_JOB_NAME:-sb_jit} job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s :: $ARGS" >> $P/surfbias/STATUS.md
