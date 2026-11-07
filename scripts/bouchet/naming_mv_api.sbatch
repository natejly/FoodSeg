#!/bin/bash
#SBATCH --job-name=naming_mv
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#
# Multi-view naming (overhead + K side frames), atomic prompt, n5k, API models. Keys read from private files, never logged.
#   sbatch scripts/bouchet/naming_mv_api.sbatch gemini gemini-3-flash-preview
#   sbatch scripts/bouchet/naming_mv_api.sbatch responses gpt-6.1-sol
# Smoke: sbatch --time=0:30:00 --export=ALL,N=3,OUT=$HOME/scratch_cpsc4900/cpsc4900_njl36/mv_smoke scripts/bouchet/naming_mv_api.sbatch <backend> <model>
set -euo pipefail
BACKEND=${1:?gemini|responses}; MODEL=${2:?model}
N=${N:-0}; K=${K:-4}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
OUT=${OUT:-$PROJ/results/naming/multiview}
source $PROJ/envs/vlm/bin/activate
export HF_HOME=$PROJ/checkpoints/hf_cache PYTHONPATH=$PROJ/pipeline PROJ
if [ "$BACKEND" = gemini ]; then export GEMINI_API_KEY=$(cat ~/.config/foodseg/gemini_key)
else unset OPENAI_BASE_URL; export OPENAI_API_KEY=$(cat ~/.config/foodseg/openai_key); fi
cd $PROJ/pipeline
python -m eval.naming_bench gen --backend $BACKEND --dataset n5k --prompt atomic --model "$MODEL" --views $K --n $N --out "$OUT" --workers 6
python -m eval.naming_bench score --dataset n5k --prompt atomic --model "$MODEL" --out "$OUT"
# apples-to-apples: existing single-view run restricted to the same dishes
python -m eval.naming_bench score --dataset n5k --prompt atomic --model "$MODEL" --out $PROJ/results/naming \
  --restrict "$OUT/$(basename $MODEL)/atomic/n5k/preds.jsonl" || echo "restricted single-view score failed (smoke dirs lack baseline?)"
