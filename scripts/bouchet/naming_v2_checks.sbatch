#!/bin/bash
#SBATCH --job-name=nm_checks
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Regression checks of the new naming path: (1) Nutrition5k 150 plates, baseline code (pipeline_integrated) vs new (pipeline_naming);
# (2) both real demo scans through run_meal --vlm-names --segment --volume auto (tight crops from the 3D footprint + vote).
#   MODEL=Qwen/Qwen3-VL-8B-Instruct TAG=q8 sbatch --export=ALL scripts/bouchet/naming_v2_checks.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; NEW=$PROJ/pipeline_naming/pipeline; OLD=$PROJ/pipeline_integrated/pipeline
MODEL=${MODEL:-Qwen/Qwen3-VL-8B-Instruct}; TAG=${TAG:-q8}
OUT=$PROJ/results/metafood3d/e2e/runs/naming_v2/checks/$TAG; mkdir -p $OUT
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt; SCANS=(20261017_213105_scan 20261017_212836_scan)
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY NAMING_MODEL=$MODEL PROJ
( source $PROJ/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve $MODEL --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.55 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do curl -sf http://localhost:8000/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM failed to start"; exit 1; }
( source $PROJ/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  for w in old:$OLD new:$NEW; do cd ${w#*:}; PYTHONPATH=${w#*:} python -u -m eval.mf3d_robust_n5k_check $OUT/n5k_${w%%:*}.json 150 > $OUT/n5k_${w%%:*}.log 2>&1 || echo "n5k ${w%%:*} failed"; done )
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $NEW; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$NEW:$PROJ/pipeline_naming/vsite   # vsite: openai (+deps) from the vlm env, nothing else
for s in "${SCANS[@]}"; do
  V=$SCR/views_naming/$s; mkdir -p $V $OUT/$s
  for n in rgb depth conf frames.jsonl meta.json; do ln -sfn "$(readlink -f $SCR/scans/$s/$n)" $V/$n; done
  rm -rf $V/masks $V/lift.npz
  python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --segment --vlm-names --volume auto --no-nutrition --out $OUT/$s/auto.json > $OUT/$s/auto.log 2>&1 || echo "real $s failed"
  rsync -a --exclude raw $V/masks/ $OUT/$s/masks/
done
