#!/bin/bash
#SBATCH --job-name=autogate
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=2:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Auto-carve gate study. Private code copy $W/repo (= s3d_repoB1 + eval/auto_gate_whatif.py), outputs under $W and data/sam3d_synth_v3_gatetr.
#   sbatch --array=0-5 auto_gate.sbatch prep      CPU: arkit-pose prep (--carve) of 10 v3 TRAIN scenes per array task (every 3rd scene, 60 total)
#   sbatch auto_gate.sbatch whatif ROOT OUT [SPLIT_GT]   CPU: gate components + forced-carve what-ifs per item (eval/auto_gate_whatif.py)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$P/autogate; PY=$P/envs/thesis/bin/python
cd $W/repo/pipeline; export PYTHONPATH=$W/repo:$W/repo/pipeline
case $1 in
prep)
  SC=($(ls $P/data/synth/nvpilot_v3/train/scans | awk 'NR%3==1' | head -60)); K=${SLURM_ARRAY_TASK_ID:-0}
  ARGS=(); for s in "${SC[@]:$((K*10)):10}"; do ARGS+=($P/data/synth/nvpilot_v3/train/scans/$s); done
  $PY -u -m eval.sam3d_synth_prep "${ARGS[@]}" --out $P/data/sam3d_synth_v3_gatetr --carve --no-views ;;
whatif)
  $PY -u -m eval.auto_gate_whatif "$2" --gt "$3" --out "$4" ;;
esac
