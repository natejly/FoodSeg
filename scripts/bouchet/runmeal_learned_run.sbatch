#!/bin/bash
#SBATCH --job-name=rlrun
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_rmlearn/logs/%x-%A_%a.out
# Real run_meal on synthetic plated scenes with GT match (eval.runmeal_learned_run).  Work stealing, any number of tasks / partitions on the same LIST.
#   COND=gt|sam   LIST=<list file name under $RL/lists>   DEADLINE=<minutes before it stops claiming scenes, default 215 (gt) / 160 (sam)>   LIMIT=<smoke test>   OUT=<root, default scratch/rmlearn/runs>
#   sbatch --export=ALL,COND=gt,LIST=train.txt --array=0-31 scripts/bouchet/runmeal_learned_run.sbatch
#   sbatch --partition=gpu_rtx6000 --gpus=1 --cpus-per-task=8 --mem=48G --time=03:00:00 --export=ALL,COND=sam,LIST=train.txt --array=0-15 scripts/bouchet/runmeal_learned_run.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RL=$P/resume_rmlearn; CODE=$RL/code
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/rmlearn/runs}
module load miniconda; source activate $P/envs/thesis
if [ "${COND:?}" = sam ]; then module load CUDA/12.8.0; export HF_HOME=$P/checkpoints/hf_cache; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; DL=${DEADLINE:-160}; else DL=${DEADLINE:-215}; fi
cd $CODE/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
python -u -m eval.runmeal_learned_run --cond $COND --out $OUT --list $RL/lists/${LIST:?} --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min $DL ${LIMIT:+--limit $LIMIT}
