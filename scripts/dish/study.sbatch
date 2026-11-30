#!/bin/bash
#SBATCH --job-name=dishst
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_dishsub/logs/%x-%A_%a.out
# eval.dish_study over a key list, sharded as an array.  Env: CODE (dir under resume_dishsub), KEYS (file of scene ids), SET (train|val|test; nvpilot_v3 split dir or v4:test), OUT (dir under resume_dishsub/out), ARMS, NSHARDS
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_dishsub; REPO=$ROOT/${CODE:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  train|val|test|novel) BASE=$P/data/synth/nvpilot_v3/$SET/scans;;
  v4test|v4novel) BASE=$P/data/synth/nvpilot_v4_test/${SET#v4}/scans;;
esac
mapfile -t SC < <(grep -v '^$' ${KEYS:?} | awk -v n=$N -v t=$T 'NR%n==t' | sed "s#^#$BASE/#")
python -u -m eval.dish_study "${SC[@]}" --out $ROOT/out/${OUT:?} --arms $(echo ${ARMS:-default+gtdish} | tr + ,)
