#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH -p gpu_devel,gpu_h100,gpu_rtx6000
#SBATCH --gpus=1 -c 4 --mem=48G -t 01:00:00
#SBATCH -J s3d_ps
#SBATCH -o /nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/logs/%x-%j.out
# scene3d B1: Point-SAM on lifted-label prompts. env: CODE RUNS LIST SCANROOT MANIFEST OUT [KW]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; RUNS=${RUNS:?}; LIST=${LIST:?}; SCANROOT=${SCANROOT:?}; MANIFEST=${MANIFEST:?}; OUT=${OUT:?}; KW=${KW:-"{}"}
module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/pointsam
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=4
cd $CODE/pipeline; mkdir -p $OUT
python -m eval.segmethods.scene3d_pointsam --runs $RUNS --scan-root $SCANROOT --list $LIST --manifest $MANIFEST --out $OUT --kw "$KW"
echo "$(date -Is) [scene3d] pointsam job $SLURM_JOB_ID done -> $OUT kw=$KW" >> $P/segbench/methods/scene3d/STATUS.md
