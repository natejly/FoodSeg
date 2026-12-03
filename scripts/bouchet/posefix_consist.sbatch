#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/posefix/logs/%x-%j_%a.out
# eval.posefix_consist run.  env (export, then --export=ALL): CODE (tree with pipeline/ + posefix_consist.py), COND, OUT, NSUB, LIST (c1-style list) or SCANS (dirs), NSH (shards = array size)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.posefix_consist run ${SCANS:-} ${LIST:+--list $LIST} --cond $COND --out $OUT --nsub ${NSUB:-24} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSH:-1}
echo "$(date -Is) posefix_consist ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} cond=$COND rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/posefix/STATUS.md
