#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=s3d_a
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/logs/%x-%j.out
# Track A (scene3d): stage ground = Qwen3-VL vLLM grounding of every oracle item; stage sam3vlm = box-prompted SAM 3 dump from those boxes;
# stage oracle = ORACLE-UPPER-BOUND box prompts from GT masks. env: CODE, LIST, MANIFEST, BASE (baseline food_stock dump root), W (work dir), STAGES (default all),
# MODEL (default Qwen/Qwen3-VL-8B-Instruct), GTAG (ground subdir tag, default 8b), TEXT (1: name + box prompt; 0 box only).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; MANIFEST=${MANIFEST:?}; BASE=${BASE:?}; W=${W:?}
STAGES=${STAGES:-ground,sam3vlm,oracle}; MODEL=${MODEL:-Qwen/Qwen3-VL-8B-Instruct}; GTAG=${GTAG:-8b}; TEXT=${TEXT:-1}
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
[ -f $CODE/pipeline/eval/segmethods/__init__.py ] || touch $CODE/pipeline/eval/segmethods/__init__.py
mkdir -p $W $P/segbench/methods/scene3d/logs; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
st() { echo "$(date -Is) [scene3d] $*" >> $P/segbench/methods/scene3d/STATUS.md; }
GROUND=$W/ground_$GTAG

if [[ ",$STAGES," == *,ground,* ]]; then
  export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
  PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  (
    source $P/envs/vlm/bin/activate
    export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
    exec vllm serve $MODEL --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.85 \
      --limit-mm-per-prompt '{"image":2}' --max-num-seqs 64 > $W/vllm-$SLURM_JOB_ID.log 2>&1
  ) &
  VPID=$!
  up=0
  for i in $(seq 1 360); do
    curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }
    kill -0 $VPID 2>/dev/null || break
    sleep 5
  done
  [ $up = 1 ] || { echo "FATAL vllm"; tail -30 $W/vllm-$SLURM_JOB_ID.log; st "job $SLURM_JOB_ID vllm failed"; exit 1; }
  echo "vllm up after $((i*5)) s"
  source $P/envs/vlm/bin/activate
  cd $CODE/pipeline
  python -u -m eval.segmethods.vlmprompt_ground --list $LIST --manifest $MANIFEST --out $GROUND --model $MODEL --workers 32
  python -u -m eval.segmethods.vlmprompt_eval --ground $GROUND --list $LIST --out $W/grounding_eval_$GTAG.json
  pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; sleep 20; pkill -f "vllm serve" 2>/dev/null; sleep 10
  deactivate 2>/dev/null || true
  st "job $SLURM_JOB_ID ground done $GTAG -> $GROUND (eval json $W/grounding_eval_$GTAG.json)"
fi

module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
cd $CODE/pipeline
if [[ ",$STAGES," == *,basedump,* ]]; then   # own copy of the baseline SAM 3 dump (generic prompt "food" = C0 config) when the shared one is not there yet
  export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
  python -u -m eval.sam3_lora.dump --arm stock --generic food --out $BASE --list $LIST --deadline-min 100
  st "job $SLURM_JOB_ID basedump done -> $BASE"
fi
if [[ ",$STAGES," == *,sam3vlm,* ]]; then
  python -u -m eval.segmethods.vlmprompt_sam3 --mode vlm --base-dump $BASE --list $LIST --ground $GROUND --text $TEXT --out $W/dump_vlm_${GTAG}_t$TEXT
  st "job $SLURM_JOB_ID sam3vlm done -> $W/dump_vlm_${GTAG}_t$TEXT"
fi
if [[ ",$STAGES," == *,oracle,* ]]; then
  python -u -m eval.segmethods.vlmprompt_sam3 --mode oracle --base-dump $BASE --list $LIST --text $TEXT --out $W/dump_oracle_t$TEXT
  st "job $SLURM_JOB_ID oracle-box dump done -> $W/dump_oracle_t$TEXT (ORACLE UPPER BOUND)"
fi
