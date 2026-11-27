#!/bin/bash
#SBATCH --job-name=sllx
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
# CHAIN STAGE 4b: features of the low-elevation re-renders (scratch synthlearn/low/train/scans) -> feats/low_train (shard array 0-5, restartable: skips scenes with a CSV).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; REPO=$R/repo_fs; D=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn/low/train/scans
[ -d $D ] || { echo "no low scans yet"; exit 0; }
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; mkdir -p $R/feats/low_train $R/work/low_$T
python -u -m eval.synthlearn_extract --split low_train --scenes $D --out $R/feats/low_train --work $R/work/low_$T --ckpt $P/data/amodal_v3/run3b/model.pt --shard $T --nshards 6
