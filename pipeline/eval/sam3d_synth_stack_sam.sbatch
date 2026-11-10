#!/bin/bash
#SBATCH --job-name=stack_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# SAM 3D on the TRAIN scenes of the G-pose root (val/test already have outputs in data/sam3d_synth_v3). Stages ($R = data/sam3d_synth_v3_stack_train):
#   sbatch --array=0-5 --export=ALL sam3d_synth_stack_sam.sbatch views     CPU: 6 even views per item -> $R/views (G poses, GT masks)
#   sbatch --partition=gpu_h100 --gpus=1 --array=0-3 --export=ALL,NSHARDS=4 sam3d_synth_stack_sam.sbatch gpu   -> $R/sam3d_out
#   sbatch --export=ALL,SPLIT=train|val|test sam3d_synth_stack_sam.sbatch run   eval -> $OUT (see sam3d_synth_stack_sam.py)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=${REPO:-$P/s3d_repoB2}; R=$P/data/sam3d_synth_v3_stack_train
GT=$P/data/sam3d_synth_v3_drift_train/G
export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
STAGE=$1
case $STAGE in
views)
  cd $REPO/pipeline; mkdir -p $R/views
  for s in $(ls $GT/scans | awk -v k=${SLURM_ARRAY_TASK_ID:-0} -v n=${NSH:-6} 'NR%n==k'); do
    $P/envs/thesis/bin/python -u eval/sam3d_real/build_views.py $GT/scans/$s $GT/scans/$s/result.json $R/views --n 6 --even --elev 15 85 --min-area 2500 --nbr-px 150 --key-by-id
  done ;;
gpu)
  PY=$P/envs/sam3d/bin/python
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
  cd $P/src/sam-3d-objects
  $PY $P/pipeline/eval/sam3d_test/run_sam3d.py $R/views $R/sam3d_out --modes pm --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ;;
run)
  cd $REPO/pipeline
  $P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_sam run $SPLIT --shard ${SLURM_ARRAY_TASK_ID:-0} ${NSH:-6} ${ONLY:+--scenes $ONLY} ;;
mf3d)
  cd $REPO/pipeline; $P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_sam mf3d ;;
report)
  cd $REPO/pipeline; $P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_sam report $P/data/sam3d_synth_v3_stack_sam_B2/stack_oracle_section.md ;;
esac
