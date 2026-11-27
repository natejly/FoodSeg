#!/bin/bash
#SBATCH --job-name=main
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200   # vLLM Qwen3-VL-8B (naming) and SAM 3 share one GPU
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#
# Main path on one scan: scan -> VLM naming -> SAM 3 -> volume -> mass -> kcal.  Deploy first: scripts/bouchet/deploy_demo_app.sh
#   sbatch $PROJ/demo_app/scripts/bouchet/main.sbatch SCAN_DIR OUT_DIR
# Writes OUT_DIR/result.json and OUT_DIR/overlay.png, prints "MAIN_DONE status=<status>". foodscan.main does the naming in-process
# against the vLLM server started here, so vLLM stays up for the whole run; its GPU share is capped at 0.45 so SAM 3 fits beside it.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
D=${1:?usage: sbatch main.sbatch SCAN_DIR OUT_DIR}; O=${2:?usage: sbatch main.sbatch SCAN_DIR OUT_DIR}
mkdir -p "$O"

# --- preflight (fail loudly, before loading anything) ---
FREE_G=$(df -BG --output=avail "$O" | tail -1 | tr -dc 0-9)
[ "$FREE_G" -ge 20 ] || { echo "FATAL: only ${FREE_G}G free at $O (need 20G)"; exit 1; }
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1   # compute nodes have no internet
[ -d "$HF_HOME/hub/models--facebook--sam3" ] || { echo "FATAL: SAM 3 weights missing in $HF_HOME/hub (no internet on compute nodes); download on a login node"; exit 1; }
[ -d "$HF_HOME/hub/models--Qwen--Qwen3-VL-8B-Instruct" ] || { echo "FATAL: Qwen3-VL-8B weights missing in $HF_HOME/hub"; exit 1; }
[ -f "$D/meta.json" ] || { echo "FATAL: $D/meta.json missing (scan not uploaded?)"; exit 1; }
SAVED=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['savedFrames'])" "$D/meta.json")
HAVE=$(ls "$D/rgb" 2>/dev/null | wc -l)
[ "$SAVED" -eq "$HAVE" ] || { echo "FATAL: incomplete upload: $HAVE rgb frames, meta savedFrames=$SAVED"; exit 1; }
echo "preflight ok: $D ($HAVE frames), ${FREE_G}G free"

T0=$SECONDS
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 PROJ OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY
vllm_up=0
( source $PROJ/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.45 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
for i in $(seq 1 240); do
  curl -sf http://localhost:8000/health >/dev/null && { vllm_up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
[ $vllm_up = 1 ] || echo "WARNING: vLLM failed to start (see logs/vllm-$SLURM_JOB_ID.log); foodscan.main will report naming_failed"
echo "TIMING vllm_startup_s=$((SECONDS-T0))"

module load miniconda CUDA/12.8.0
source activate $PROJ/envs/thesis
cd $PROJ/demo_app/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/demo_app/pipeline
set +e
python -u -m foodscan.main "$D" --out "$O"
set -e
STATUS=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['status'])" "$O/result.json" 2>/dev/null || echo no_result)
echo "TIMING total_s=$((SECONDS-T0))"
echo "MAIN_DONE status=$STATUS"
