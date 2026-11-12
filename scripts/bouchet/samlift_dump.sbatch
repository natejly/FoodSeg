#!/bin/bash
#SBATCH --job-name=sldump
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_samlift/logs/%x-%A_%a.out
# SAM 3 once per scene, all raw detections cached (eval.samlift_dump).  Work stealing over LIST; any number of tasks / partitions.
#   LIST=<file name under $RS/lists>  DEADLINE=<min before it stops claiming, default 150>  DUMP=<root, default scratch/samlift/dump>
#   sbatch --array=0-3 --export=ALL,LIST=v3dev.txt scripts/bouchet/samlift_dump.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RS=$P/resume_samlift; CODE=$RS/code_dump
DUMP=${DUMP:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/samlift/dump}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $CODE/pipeline
export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
mkdir -p $DUMP
python -u -m eval.samlift_dump --out $DUMP --list $RS/lists/${LIST:?} --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-150}
