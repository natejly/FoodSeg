#!/bin/bash
#SBATCH --job-name=ladder
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=10:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_ladder/logs/%x-%A_%a.out
# Plated error-attribution ladder on run_meal (results/plated_volume/LADDER.md). Env: CODE (dir under resume_ladder, has COMMIT), RUNGS (comma list), MASKS (gt|sam), DUMP (sam only),
# NSHARDS, OUT (dir under resume_ladder/out), LIMIT (optional), MOD (default eval.plated_ladder_run; eval.plated_ladder_gt with OUTFILE for the GT strata)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_ladder; REPO=$ROOT/${CODE:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
LIST=$ROOT/dev.txt
mkdir -p $ROOT/out/${OUT:?}
if [ "${MOD:-eval.plated_ladder_run}" = eval.plated_ladder_gt ]; then
  python -u -m eval.plated_ladder_gt --list $LIST --out $ROOT/out/${OUT:?}/gt_$T.json --shard $T --nshards $N
else
  python -u -m eval.plated_ladder_run --list $LIST --out $ROOT/out/${OUT:?} --rungs ${RUNGS:?} --masks ${MASKS:-gt} ${DUMP:+--dump $DUMP} --shard $T --nshards $N ${LIMIT:+--limit $LIMIT}
fi
