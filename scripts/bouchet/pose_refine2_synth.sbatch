#!/bin/bash
#SBATCH --job-name=prf_synth
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Synth v4 fresh scenes (50 scenes, 175 items), shipped pipeline with pose_refine OFF / ON, own copy resume_pose2 (never sync.sh).
#   COND=off|on [KW='{"win":9}'] NSHARDS=10 sbatch --array=0-9 scripts/bouchet/pose_refine_synth.sbatch   -> $ROOT/out/synth_$COND/scans/<scene>/result.json
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_pose2; OUT=$REPO/out/synth_${COND:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
mapfile -t SC < <(ls -d $P/data/synth/nvpilot_v4_test/test/scans/s* | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
if [[ "$COND" == on* ]]; then
  python -u -m eval.posecorr_split_run "${SC[@]}" --out $OUT --pose-refine "${KW:-{\}}"
else
  python -u -m eval.posecorr_split_run "${SC[@]}" --out $OUT
fi
