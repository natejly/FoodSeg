#!/bin/bash
#SBATCH --job-name=demo
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200   # vLLM Qwen3-VL-8B naming stage needs the big GPUs
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --mail-type=END,FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#
# Midterm demo: scan -> SAM 3 segmentation -> volume -> mass -> kcal/macros, plus figures and a table.
#   sbatch scripts/bouchet/demo.sbatch [scan ...]      (default: both real scans). Item names come from the VLM
#   (vLLM Qwen3-VL-8B, stage 1); FALLBACK_NAMES="kiwi,sweet potato" is used (loud WARNING, names_source=fallback) if that fails.
# Output: $SCR/demo/<scan>/{01_rgb_keyframe,02_segmentation,03_items_3d,04_nutrition_table}.png, nutrition.{md,json};
# pipeline outputs in $SCR/meal/<scan>. Rerun overwrites (idempotent). Pull with: rsync -a bouchet:$SCR/demo/ results/demo/ ; rsync -a --exclude raw bouchet:$SCR/meal/<scan>/ results/demo_meal/<scan>/  (for local report regen)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt
FALLBACK_NAMES=${FALLBACK_NAMES:-"kiwi,sweet potato"}
SCANS=("$@"); [ ${#SCANS[@]} -gt 0 ] || SCANS=(20261017_213105_scan 20261017_212836_scan)

# --- preflight (fail loudly, before loading anything) ---
FREE_G=$(df -BG --output=avail "$SCR" | tail -1 | tr -dc 0-9)
[ "$FREE_G" -ge 20 ] || { echo "FATAL: only ${FREE_G}G free on scratch (need 20G)"; exit 1; }
for f in data/demo_truth.json data/nutrition_local.csv results/real_alt/n5k/summary.json; do
  [ -s "$PROJ/$f" ] || { echo "FATAL: $PROJ/$f missing. From the Mac: rsync -aR data/demo_truth.json data/nutrition_local.csv results/real_alt/n5k/summary.json bouchet:$PROJ/"; exit 1; }
done
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1   # compute nodes have no internet
[ -d "$HF_HOME/hub/models--facebook--sam3" ] || { echo "FATAL: SAM 3 weights missing in $HF_HOME/hub (no internet on compute nodes); download on a login node"; exit 1; }
for s in "${SCANS[@]}"; do
  D=$SCR/scans/$s
  [ -f "$D/meta.json" ] || { echo "FATAL: $D/meta.json missing (scan not uploaded?)"; exit 1; }
  SAVED=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['savedFrames'])" "$D/meta.json")
  HAVE=$(ls "$D/rgb" 2>/dev/null | wc -l)
  [ "$SAVED" -eq "$HAVE" ] || { echo "FATAL: $s incomplete upload: $HAVE rgb frames, meta savedFrames=$SAVED"; exit 1; }
  echo "preflight ok: $s ($HAVE frames), ${FREE_G}G free"
done

T0=$SECONDS
# --- stage 1: VLM naming (vLLM in envs/vlm), then free the GPU for SAM 3 ---
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 PROJ PYTHONPATH=$PROJ/pipeline OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY
vllm_up=0; VPID=""
( source $PROJ/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.85 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
for i in $(seq 1 240); do
  curl -sf http://localhost:8000/health >/dev/null && { vllm_up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
[ $vllm_up = 1 ] || echo "WARNING: vLLM failed to start (see logs/vllm-$SLURM_JOB_ID.log); using fallback names '$FALLBACK_NAMES'"
for s in "${SCANS[@]}"; do
  O=$SCR/demo/$s; mkdir -p "$O"; rm -f "$O/names.json"
  if [ $vllm_up = 1 ]; then
    ( source $PROJ/envs/vlm/bin/activate; cd $PROJ/pipeline; python $PROJ/pipeline/eval/demo_names.py "$SCR/scans/$s" "$O/names.json" ) \
      || echo "WARNING: VLM naming failed for $s"
  fi
done
pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true; wait $VPID 2>/dev/null || true
for i in $(seq 1 24); do  # wait for GPU memory to drop
  [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -le 2048 ] && break; sleep 5
done

echo "TIMING stage1_vlm_naming_incl_vllm_startup_s=$((SECONDS-T0))"; T1=$SECONDS
# --- stage 2: SAM 3 run_meal + report (envs/thesis) ---
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=
for s in "${SCANS[@]}"; do
  M=$SCR/meal/$s; O=$SCR/demo/$s; mkdir -p "$M" "$O"
  # names must be non-empty and non-generic, else fall back loudly
  NM=$(python -c "
import json,sys
n=[x.strip() for x in json.load(open(sys.argv[1]))['names']]
G={'food','foods','meal','dish','plate','item','items','object','objects','fruit','vegetable','snack','ingredient','unknown',''}
print(','.join(n) if n and not any(x.lower() in G for x in n) else '')" "$O/names.json" 2>/dev/null || true)
  if [ -z "$NM" ]; then
    echo "WARNING: no VLM names for $s, FALLBACK to '$FALLBACK_NAMES'"; NM=$FALLBACK_NAMES
    echo "{\"names\": [], \"names_source\": \"fallback\", \"fallback\": \"$FALLBACK_NAMES\"}" > "$O/names.json"
  else
    python -c "import json,sys;p=sys.argv[1];d=json.load(open(p));d['names_source']='vlm';json.dump(d,open(p,'w'))" "$O/names.json"
  fi
  echo "names for $s: $NM"
  T2=$SECONDS
  python -u -m foodscan.run_meal $SCR/scans/$s --segment --names "$NM" --out $M/result.json 2>&1 | tee $M/run.log
  echo "TIMING $s run_meal_s=$((SECONDS-T2))"; T3=$SECONDS
  rm -rf $M/masks; rsync -a --exclude raw $SCR/scans/$s/masks $SCR/scans/$s/lift.npz $M/
  # SAM 3D column is picked up automatically if $PROJ/results/sam3d_real/<scan>/volumes.json exists
  python eval/demo_report.py $SCR/scans/$s $M $O --sam3d $PROJ/results/sam3d_real --truth $PROJ/data/demo_truth.json --n5k $PROJ/results/real_alt/n5k/summary.json --names-json $O/names.json
  echo "TIMING $s report_s=$((SECONDS-T3))"
done
echo "TIMING stage2_total_s=$((SECONDS-T1)) total_s=$SECONDS"
echo "DONE: $SCR/demo/   (timings: grep '^TIMING' in the job log)"
