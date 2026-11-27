#!/bin/bash
#SBATCH --job-name=mgate
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/demo_app_verify/logs/%x-%A_%a.out
# Geometry gate (results/main_path/README.md): foodscan.main oracle mode from the deployed tree $PROJ/demo_app.
# Env: SC (scan root), SET (out subdir), KEYS (comma list or empty), NSHARDS.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/demo_app/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$CODE
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.main_oracle_gate ${SC:?} $PROJ/demo_app_verify/main_out/${SET:?} "${K[@]}" ${POSES:+--poses $POSES} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
