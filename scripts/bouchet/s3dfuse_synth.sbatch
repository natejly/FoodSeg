#!/bin/bash
#SBATCH --job-name=s3dsyn
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%A_%a.out
# SAM 3D x carve fusion on v3 val+test / v4 (eval/s3dfuse_synth.py). Own snapshot $ROOT/code; foodscan from the frozen resume_synthstack tree.
# Restartable (per-item JSON), sharded over scenes.
#   DS=v3|v4  NSHARDS=25  OUT=synth  sbatch --array=0-24 scripts/bouchet/s3dfuse_synth.sbatch     (extra args: XARGS="--scenes s000240 --no-sam")
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse
module load miniconda; source activate $P/envs/thesis
cd $ROOT/code/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -u eval/s3dfuse_synth.py --ds ${DS:?} --out $ROOT/out/${OUT:-synth} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${XARGS:-}
