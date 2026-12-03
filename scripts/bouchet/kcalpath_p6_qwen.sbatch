#!/bin/bash
#SBATCH --job-name=kp6qwen
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/kcalpath/logs/%x-%j.out
# kcalpath P6, free arm: Qwen3-VL via vLLM runs the SAME system prompt + ANSWER_SCHEMA as the Claude arm over all unique names.
# NOT SUBMITTED by the agent that wrote it. One GPU job at a time. Writes only under $P/kcalpath/ and $S/kcalpath/.
#
# README (step by step, run from the laptop; every ssh as: timeout 60 ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet ...)
#  1. Code deploy (from the worktree root; data/fndds and nutrition_local.csv are gitignored, so copy them next to the code):
#       H=$(git rev-parse --short HEAD); T=$(mktemp -d /tmp/kp6deploy.XXXX)
#       git archive HEAD pipeline | tar -x -C $T
#       mkdir -p $T/data && cp -r data/fndds data/density $T/data/ && cp data/nutrition_local.csv $T/data/
#       # use the SANITISED tables when you want the arms identical: /tmp/densagent_run/data (no MF3D sheet) instead of data/
#       ssh bouchet "mkdir -p $P/kcalpath/code_$H" && tar -C $T -c . | ssh bouchet "tar -x -C $P/kcalpath/code_$H"
#     (P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36). The job expects CODE=$P/kcalpath/code_$H with pipeline/ and data/ inside.
#  2. Names: one unique food name per line (optional TAB volume_ml, unused by name_only) -> $S/kcalpath/names.txt  (S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36).
#     Optional kcal/mL table built by the other agent: $S/kcalpath/kcal_per_ml.csv (columns food_code,description,kcal_per_100g,density_g_ml,kcal_per_ml,source,basis).
#  3. Submit (one GPU job at a time; check `squeue -u $USER` first):
#       ssh bouchet "cd $P/kcalpath && CODE=$P/kcalpath/code_$H TAG=p6_qwen MODEL=Qwen/Qwen3-VL-32B-Instruct-FP8 sbatch --export=ALL scripts/kcalpath_p6_qwen.sbatch"
#     (copy this file to $P/kcalpath/scripts/ first). MODEL alternatives on the cluster cache: Qwen/Qwen3-VL-8B-Instruct. MODE=auto|tools|twostep (default auto).
#  4. Watch: tail $P/kcalpath/logs/kp6qwen-<jobid>.out ; vllm log: $S/kcalpath/$TAG/vllm.log ; chosen mode: $S/kcalpath/$TAG/mode.txt.
#  5. Collect (read-only pull): $S/kcalpath/$TAG/p6_qwen.jsonl and $S/kcalpath/$TAG/cache/ -> /tmp/kcalpath/p6_qwen/ ; score with the same code as the Claude arm.
# Tool calling: the server is started with --enable-auto-tool-choice --tool-call-parser hermes (the usual parser for Qwen3 instruct models; not yet verified here).
# The driver probes it with one tiny request; if the server answers without a tool call the driver falls back to the 2-step harness-retrieval mode (see header of
# pipeline/tools/kcalpath_p6_qwen.py). Max context 16384 tokens because tool results are text.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?set CODE=$P/kcalpath/code_<hash>}; TAG=${TAG:-p6_qwen}; MODEL=${MODEL:-Qwen/Qwen3-VL-32B-Instruct-FP8}; MODE=${MODE:-auto}
OUT=$S/kcalpath/$TAG; mkdir -p $OUT $P/kcalpath/logs
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader
PORT=$((8300 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
( source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  vllm serve $MODEL --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.85 --limit-mm-per-prompt '{"image":1}' --max-num-seqs 16 \
       --enable-auto-tool-choice --tool-call-parser hermes ) > $OUT/vllm.log 2>&1 &
VPID=$!; trap 'pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null' EXIT
up=0; for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL vllm"; tail -30 $OUT/vllm.log; exit 1; }
echo "vllm up after $((i*5)) s model=$MODEL"
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline PYTHONDONTWRITEBYTECODE=1; cd $CODE/pipeline
KML=""; [ -f $S/kcalpath/kcal_per_ml.csv ] && KML="--kcalml $S/kcalpath/kcal_per_ml.csv"
python -u tools/kcalpath_p6_qwen.py --names $S/kcalpath/names.txt --out-dir $OUT --model $MODEL --data $CODE/data --mode $MODE $KML
echo "end $(date)"
