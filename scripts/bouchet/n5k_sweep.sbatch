#!/bin/bash
#SBATCH --job-name=n5k
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_b200,gpu_h100,gpu_rtx6000,gpu_h200
#SBATCH --gpus=1
#SBATCH --exclude=a1127u05n01
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --array=1-12
#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user=nate.ly@yale.edu
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
#
# --exclude: a1127u05n01 has a foreign 74 GB process on its GPU (2026-10-17).
# Job array over a config file: task N runs the Nth non-comment line, "<name> <eval.n5k_train flags>".
#   sbatch scripts/bouchet/n5k_sweep.sbatch                       # CONFIG defaults to n5k_phase1.txt
#   sbatch --array=3,4 scripts/bouchet/n5k_sweep.sbatch           # rerun some lines
#   sbatch --export=ALL,CONFIG=scripts/bouchet/other.txt --array=1-4 scripts/bouchet/n5k_sweep.sbatch
#   sbatch -t 3:00:00 --export=ALL,PHASE=phase1b,CONFIG=... --array=1-12 ...   # PHASE names the output dir
#   a "--cache <dir>" in a config line overrides the default cache (and is the one staged to /tmp).
#   PHASE=phase2 also copies best.pt (final weights; EMA if used) back to the project.
# Keep --array in step with the line count (12 in n5k_phase1.txt). --no-test is always appended:
# these runs are validation-only. Output: <S>/n5k_runs/phase1/<name>/, copied to <P>/results/n5k/phase1/<name>/.
# -t 2h: smoke est. 15-35 min per run on B200/H100 (slowest: XL, ViT-L); margin for RTX6000.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SCR=$HOME/scratch_cpsc4900/cpsc4900_njl36
CONFIG=${CONFIG:-$PROJ/scripts/bouchet/n5k_phase1.txt}
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export HF_HOME=$PROJ/checkpoints/hf_cache HF_TOKEN_PATH=~/.cache/huggingface/token PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2

line=$(grep -v '^\s*#' "$CONFIG" | grep -v '^\s*$' | sed -n "${SLURM_ARRAY_TASK_ID}p")
[ -n "$line" ] || { echo "no line $SLURM_ARRAY_TASK_ID in $CONFIG"; exit 1; }
name=${line%% *}; rest=${line#* }
PHASE=${PHASE:-phase1}
OUT=$SCR/n5k_runs/$PHASE/$name
DEST=$PROJ/results/n5k/$PHASE/$name
mkdir -p "$OUT" "$DEST"
copy_back() {
    cp -f "$OUT"/summary.json "$OUT"/val_predictions.csv "$OUT"/train.log "$DEST"/ 2>/dev/null || true
    [ "$PHASE" = phase2 ] && cp -f "$OUT"/best.pt "$DEST"/ || true
}
trap copy_back EXIT

# stage the cache on node-local disk (3.8 GB); fall back to NFS if that fails
CACHE=$PROJ/data/cache/n5k_448_sam3b
if [[ "$rest" =~ --cache[[:space:]]+([^[:space:]]+) ]]; then
    CACHE=${BASH_REMATCH[1]}; rest=${rest/"--cache ${CACHE}"/}
fi
LOCAL=/tmp/n5k_cache_$SLURM_JOB_ID
t0=$(date +%s)
if cp -r "$CACHE" "$LOCAL"; then CACHE=$LOCAL; trap 'rm -rf "$LOCAL"; copy_back' EXIT; fi
echo "cache staged in $(( $(date +%s) - t0 ))s -> $CACHE"

used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -n1)
if [ "$used" -gt 2000 ]; then echo "ABORT: assigned GPU already has ${used} MiB in use on $(hostname) (foreign process?)"; exit 3; fi
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "task $SLURM_ARRAY_TASK_ID $name: $rest"
python -m eval.n5k_train $PROJ/datasets/Nutrition5k --cache $CACHE \
    --channels rgbd_thick $rest --no-test --out "$OUT" 2>&1 | tee "$OUT/train.log"
