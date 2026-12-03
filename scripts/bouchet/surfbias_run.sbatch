#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --job-name=surfbias_run
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/surfbias/logs/%x-%j_%a.out
# eval.surfbias_run on one shard of a scene list.  env: CODE (deployed tree incl. COMMIT, on scratch), ARGS (CLI string).  Array job: shard = array task id.
# Deploy:  mkdir -p $S/surfbias/logs; git archive HEAD pipeline | tar -x -C $S/surfbias/code_<sha>; git rev-parse HEAD > $S/surfbias/code_<sha>/COMMIT
# Run:     export CODE=$S/surfbias/code_<sha> ARGS='--list $P/volseg/lists/all.txt --out $S/surfbias/out --rungs B,P,NP --tag stock --caps'; sbatch --array=0-9 --export=ALL scripts/bouchet/surfbias_run.sbatch
# Status lines go to $P/surfbias/STATUS.md (the project file quota is nearly full: STATUS only; everything else on scratch).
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
echo "$(date -Is) surfbias_run job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s :: $ARGS" >> $P/surfbias/STATUS.md
