#!/bin/bash
#SBATCH --job-name=v5run
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# foodscan.run_meal (defaults, no flags) on v5 scenes: COND=gt (ground-truth masks) or sam (SAM 3 masks, oracle names as prompts; GPU).
#   OUT = result root (one per config), PRKW = pose-refine kwargs JSON, FOODSCAN_GRAVITY_GATE_MODE=shrink via --export; array tasks steal work.
#   sbatch --partition=gpu_rtx6000 --gpus=1 --export=ALL,COND=sam,LIST=<list file> scripts/bouchet/synthv5_run.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=${CODE:-$P/resume_synthv5/code}
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/runs}
module load miniconda; source activate $P/envs/thesis
if [ "${COND:?}" = sam ]; then module load CUDA/12.8.0; export HF_HOME=$P/checkpoints/hf_cache; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; fi
cd $CODE/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
A=(); [ -n "${PRKW:-}" ] && A=(--pose-refine-kw "$PRKW")      # e.g. PRKW='{"noise_adapt": true}' (merged over run_meal's built-in kwargs)
echo "cond $COND out $OUT prkw ${PRKW:-} gate ${FOODSCAN_GRAVITY_GATE_MODE:-hard} host $(hostname)"
python -u -m eval.runmeal_learned_run --cond $COND --out $OUT --list ${LIST:?} --seed ${SHUF:-0} --deadline-min 105 ${A[@]+"${A[@]}"}
