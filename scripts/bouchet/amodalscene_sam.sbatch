#!/bin/bash
#SBATCH --job-name=amsc_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%A_%a.out
# Ladder B (SAM 3D shapes). DS=v3val|v3test|v4 NSHARDS=10 OUT=ceilA_v3val sbatch --array=0-9 scripts/bouchet/amodalscene_ceiling.sbatch
# Code: $ROOT/code/pipeline (my package, rsynced) over the frozen harness snapshot $ROOT/snap/pipeline (resume_synthlearn/repo_fs + sam3d_fuse).
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/code/pipeline:$ROOT/snap/pipeline:$ROOT/snap/pipeline/eval/sam3d_test:$ROOT/snap/pipeline/eval/sam3d_real/improve
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
cd $ROOT/code/pipeline
python -u eval/amodalscene_sam.py --ds ${DS:?} --out ~/scratch_cpsc4900/cpsc4900_njl36/amodal2/${OUT:?} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${XARGS:-}
