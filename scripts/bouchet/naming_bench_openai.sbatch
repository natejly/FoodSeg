#!/bin/bash
#SBATCH --job-name=naming_oai
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#
# OpenAI models via naming.py's Responses-API backend (no GPU). Key read from a private file, never logged.
#   sbatch scripts/bouchet/naming_bench_openai.sbatch gpt-6-luna      # reasoning effort none
#   sbatch scripts/bouchet/naming_bench_openai.sbatch gpt-6.1-sol     # effort low
# Smoke: sbatch --time=1:00:00 --export=ALL,N=10,OUT=<scratch dir> scripts/bouchet/naming_bench_openai.sbatch <model>
set -euo pipefail
MODEL=${1:?model id}
N=${N:-0}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
OUT=${OUT:-$PROJ/results/naming}
source $PROJ/envs/vlm/bin/activate
export HF_HOME=$PROJ/checkpoints/hf_cache PYTHONPATH=$PROJ/pipeline PROJ
unset OPENAI_BASE_URL
export OPENAI_API_KEY=$(cat ~/.config/foodseg/openai_key)
cd $PROJ/pipeline
for ds in n5k foodseg; do for pr in base atomic; do
  python -m eval.naming_bench gen --backend responses --dataset $ds --prompt $pr --model "$MODEL" --n $N --out "$OUT" --workers 6
done; done
for ds in n5k foodseg; do for pr in base atomic; do
  python -m eval.naming_bench score --dataset $ds --prompt $pr --model "$MODEL" --out "$OUT"
done; done
