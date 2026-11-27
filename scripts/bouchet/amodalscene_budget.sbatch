#!/bin/bash
#SBATCH --job-name=amsc_bud
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%A_%a.out
# Ceiling ablation. CFGS="base vox15 ..." NSHARDS=10 sbatch --array=0-9 [--dependency=afterok:ID] scripts/bouchet/amodalscene_budget.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2; SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/code/pipeline:$ROOT/snap/pipeline:$ROOT/snap/pipeline/eval/sam3d_test:$ROOT/snap/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
cd $ROOT/code/pipeline
python -u eval/amodalscene_budget.py --cfg ${CFGS:?} --out $SCR/budget --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
