#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --job-name=bayes_job
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/bayes/logs/%x-%j_%a.out
# bayesfuse CPU job: `python -m $MOD $ARGS [--shard i --nshards n]` (shard = array task id of the array; omit SHARD=0 to run unsharded).
# env: CODE (deployed tree with COMMIT, on scratch), MOD (eval.bayes_capture | eval.bayes_run | eval.bayes_select ...), ARGS (CLI string).  Array job: shard = array task id.
# Deploy:  S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; mkdir -p $S/bayes/code_<sha> $S/bayes/logs; git archive <sha> pipeline | tar -x -C $S/bayes/code_<sha>; echo <sha> > $S/bayes/code_<sha>/COMMIT
# Run:     export CODE=$S/bayes/code_<sha> MOD=eval.bayes_capture ARGS='--list ... --out $S/bayes/out --rungs B,P,NP --tag bay'; sbatch --array=0-11 --export=ALL scripts/bouchet/bayes_job.sbatch
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MOD=${MOD:?}; ARGS=${ARGS:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && [ -z "${NOSHARD:-}" ]; then SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"; fi
S0=$(date +%s)
eval "python -u -m $MOD $ARGS $SH"
RC=$?
echo "$(date -Is) $SLURM_JOB_NAME ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s :: $MOD $ARGS" >> $S/bayes/STATUS.md
