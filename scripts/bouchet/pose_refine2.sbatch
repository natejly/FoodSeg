#!/bin/bash
#SBATCH --job-name=pose_refine
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Pose error before/after pose_refine on drifted NV-3D (eval.pose_refine_nv3d). Own copy $ROOT=resume_pose2 (never sync.sh).
#   CFG=<name> KW='{"win":5}' [METHOD=feature] [KEYS=a,b] NSHARDS=n sbatch --array=0-(n-1) scripts/bouchet/pose_refine.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_pose2
module load miniconda; source activate $P/envs/thesis
cd $ROOT/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$ROOT/pipeline
python -u -m eval.pose_refine_nv3d ${SDD:-$P/data/nv3d_e2e/scans_dd} ${SD:-$P/data/nv3d_e2e/scans_d} $ROOT/out/pose ${CFG:?} "${KW:-{\}}" \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} --method ${METHOD:-refine} --keys "${KEYS:-}" --only "${ONLY:-}" ${MS:+--masks-sub $MS} ${CONS:+--consistency}
