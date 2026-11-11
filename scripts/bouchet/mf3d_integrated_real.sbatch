#!/bin/bash
#SBATCH --job-name=mf3d_intreal
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu,gpu_h100,gpu_h200,gpu_b200
#SBATCH --constraint=gpu:l40s|gpu:a40|gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Both real demo scans through the integrated pipeline: VLM names (vLLM) -> SAM 3 -> lift -> volume -> mass, --volume plane, then --volume auto on the same masks.
# Output $OUT/<scan>/{names.json,plane.json,auto.json,masks/}. Code = pipeline_integrated; scans are symlink-viewed (own masks/).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_integrated/pipeline
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt
OUT=${OUT:-$PROJ/results/metafood3d/e2e/runs/integrated_v1/real}; mkdir -p "$OUT"
SCANS=(20261017_213105_scan 20261017_212836_scan)
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY
( source $PROJ/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.85 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 240); do curl -sf http://localhost:8000/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM failed to start"; exit 1; }
for s in "${SCANS[@]}"; do mkdir -p $OUT/$s
  ( source $PROJ/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}; cd $CODE
    PYTHONPATH=$CODE python eval/demo_names.py $SCR/scans/$s $OUT/$s/names.json ) || echo "WARNING: VLM naming failed for $s"
done
pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true; wait $VPID 2>/dev/null || true
for i in $(seq 1 24); do [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -le 2048 ] && break; sleep 5; done
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
for s in "${SCANS[@]}"; do
  V=$SCR/views_integrated/$s; mkdir -p $V
  for n in rgb depth conf frames.jsonl meta.json; do ln -sfn "$(readlink -f $SCR/scans/$s/$n)" $V/$n; done
  rm -rf $V/masks $V/lift.npz
  NM=$(python -c "import json,sys;print(','.join(json.load(open(sys.argv[1]))['names']))" $OUT/$s/names.json)
  echo "names for $s: $NM"
  python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --segment --names "$NM" --volume plane --no-nutrition --out $OUT/$s/plane.json > $OUT/$s/plane.log 2>&1
  python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --names "$NM" --volume auto --no-nutrition --out $OUT/$s/auto.json > $OUT/$s/auto.log 2>&1
  rsync -a --exclude raw $V/masks/ $OUT/$s/masks/
done
