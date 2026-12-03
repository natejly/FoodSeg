#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j_%a.out
# SfM (COLMAP) + optional MVS over a scan list.  Default CPU partition; for MVS submit with --partition=gpu_rtx6000,gpu_h100 --gpus=1 --nice=300 (ONE GPU job at a time).
# env (export in the shell, --export=ALL): CODE (deployed tree with pipeline/), LIST, OUT, ARMS (default prior), MVSFROM (prior|gt|none, default none), MVSSIZE (default 960), NSHARDS (array size), MVSGEO_CPU=1 for CPU SIFT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; OUT=${OUT:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 PYTHONPATH=$CODE/pipeline
export MVSGEO_COLMAP="apptainer exec --nv --bind $S:$S $S/mvsgeo/containers/colmap.sif colmap"
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.mvsgeo_sfm --list $LIST --out $OUT --arms ${ARMS:-prior} --mvs-from ${MVSFROM:-none} --mvs-size ${MVSSIZE:-960} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
echo "$(date -Is) mvsgeo_sfm job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} arms=${ARMS:-prior} mvs=${MVSFROM:-none} wall $(( $(date +%s) - S0 ))s" >> $P/mvsgeo/STATUS.md
