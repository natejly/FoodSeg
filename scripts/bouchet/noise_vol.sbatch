#!/bin/bash
#SBATCH --job-name=nzvol
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/logs/%x-%A_%a.out
# Full-pipeline volume run (mf3d_e2e_run mode A, oracle names, GT masks, --volume auto) on one scan root.  Own dir $PROJ/resume_noise.
#   SC = scan root   OUT = out/<OUT>   FLAGS = extra mf3d_e2e_run flags (word-split; empty = the no-flag default F)   RKW = pose-refine kwargs JSON (empty = built-in)
#   KEYSFILE = comma-list file (empty = all)   NSHARDS = array size   CODEDIR = code dir (default $ROOT/code)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_noise; CODEROOT=${CODEDIR:-$ROOT/code}; CODE=$CODEROOT/pipeline
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/resume_noise
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$CODEROOT:$CODE
O=$ROOT/out/${OUT:?}
R=(); [ -n "${RKW:-}" ] && R=(--pose-refine --pose-refine-kw "$RKW")
K=(); [ -n "${KEYSFILE:-}" ] && K=(--keys "$(cat $KEYSFILE)")
python -u -m eval.mf3d_e2e_run ${SC:?} $O A --variants orbit --volume auto ${FLAGS:-} "${R[@]}" "${K[@]}" --view-root $SCR/views/${OUT//\//_} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
