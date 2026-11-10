#!/bin/bash
#SBATCH --job-name=s3d_synth
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=4:00:00
#SBATCH --mail-type=FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# SAM 3D on the synthetic pilot scenes (NutritionVerse-3D, data/synth/nvpilot). Stages, all write to $ROOT (default data/sam3d_synth):
#   sbatch sam3d_synth.sbatch prep <scene_dir>...      CPU: GT-mask adapter + run_meal envelope + SAM 3D input views (eval/sam3d_synth_prep.py)
#   sbatch --partition=gpu_h100 --exclude=a1127u05n01 --gpus=1 [--array=0-3 --export=ALL,NSHARDS=4] sam3d_synth.sbatch gpu
#                                                      GPU: SAM 3D pm mode on every view without output (shards of the sorted view list)
#   [REPO=.. ROOT=.. SAM_ROOT=.. NOSAM=1] sbatch --export=ALL sam3d_synth.sbatch eval <split> [scene...]  CPU: compare with GT -> $ROOT/rows_<split>.json (+ figure data)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
ROOT=${ROOT:-$P/data/sam3d_synth}
REPO=${REPO:-$P}      # code tree for prep/eval: $P, or a variant copy (s3d_repoA = git HEAD, s3d_repoB = HEAD + pinned fuse.py/volume.py)
STAGE=$1; shift
case $STAGE in
prep)
  cd $REPO/pipeline; PYTHONPATH=$REPO:$REPO/pipeline $P/envs/thesis/bin/python -u -m eval.sam3d_synth_prep "$@" --out $ROOT ;;
gpu)
  PY=$P/envs/sam3d/bin/python
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  cd $P/src/sam-3d-objects
  $PY $P/pipeline/eval/sam3d_test/run_sam3d.py $ROOT/views $ROOT/sam3d_out --modes pm --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ;;
eval)
  cd $REPO/pipeline; PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve $P/envs/thesis/bin/python -u -m eval.sam3d_synth_eval "$@" --root $ROOT ${SYNTH:+--gt $SYNTH} ${SAM_ROOT:+--sam-root $SAM_ROOT} ${NOSAM:+--no-sam} ;;
esac
