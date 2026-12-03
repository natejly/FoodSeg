#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=20G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volseg/logs/%x-%j_%a.out
# CPU volume ladder / arms (eval.volseg_run, eval.volseg_gtinfo, eval.volseg_score).  env: CODE (deployed tree + COMMIT), MOD (module, default eval.volseg_run), ARGS (CLI args string).
# Use as array: sbatch --array=0-7 ...; shard = array task id of array size.  Export the vars and use --export=ALL (commas in JSON break --export=a=b).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MOD=${MOD:-eval.volseg_run}; ARGS=${ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && [ "${SHARDED:-1}" = 1 ]; then SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"; fi
S0=$(date +%s)
eval "python -u -m $MOD $ARGS $SH"
echo "$(date -Is) volseg $MOD job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/volseg/STATUS.md
