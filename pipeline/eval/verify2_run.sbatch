#!/bin/bash
#SBATCH --job-name=v2run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/verify2/logs/%x-%A_%a.out
# Verifier-2 run of eval.mf3d_e2e_run from the clean export of 5429157b in $PROJ/verify2/code.
# Env: SC (scan root), SET (out subdir), CFG, FLAGS (word-split), KEYS (comma list or empty), NSHARDS.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/verify2; CODE=$ROOT/code/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/code:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
O=$ROOT/out/${SET:?}/${CFG:?}
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.mf3d_e2e_run ${SC:?} $O A --variants orbit --volume auto ${FLAGS:-} "${K[@]}" --view-root $ROOT/out/$SET/views_$CFG --shard $T --nshards $N
