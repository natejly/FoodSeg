#!/bin/bash
#SBATCH --job-name=sh_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synth/logs/%x-%A_%a.out
# SAM-stacked on v4 (G poses), own copy resume_synth. Stages (STAGE env var):
#   sbatch --array=0-4 --export=ALL,STAGE=views synth_hidden_sam.sbatch                      CPU: 6 even views per item of the v4 G root -> $R/views
#   sbatch --partition=gpu_devel --gpus=1 --array=0-3 --export=ALL,STAGE=gpu,NSHARDS=4 synth_hidden_sam.sbatch      GPU: SAM 3D pm -> $R/sam3d_out
#   sbatch --array=0-4 --export=ALL,STAGE=run synth_hidden_sam.sbatch                        CPU: eval.synth_hidden_stack_sam_v4 run
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RS=$P/resume_synth; REPO=$RS; R=$RS/sam3d_v4; GT=$P/resume_diag/synth/G_v4
export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
case ${STAGE:?} in
views)
  cd $REPO/pipeline; mkdir -p $R/views
  for s in $(ls $GT/scans | awk -v k=${SLURM_ARRAY_TASK_ID:-0} -v n=${NSH:-5} 'NR%n==k'); do
    $P/envs/thesis/bin/python -u eval/sam3d_real/build_views.py $GT/scans/$s $GT/scans/$s/result.json $R/views --n 6 --even --elev 15 85 --min-area 2500 --nbr-px 150 --key-by-id || echo "FAILED $s"
  done ;;
gpu)
  PY=$P/envs/sam3d/bin/python
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  cd $P/src/sam-3d-objects
  $PY $P/pipeline/eval/sam3d_test/run_sam3d.py $R/views $R/sam3d_out --modes pm --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ;;
run)
  cd $REPO/pipeline
  $P/envs/thesis/bin/python -u -m eval.synth_hidden_stack_sam_v4 run --shard ${SLURM_ARRAY_TASK_ID:-0} ${NSH:-5} ${SCENES:+--scenes ${SCENES//\"/}} ;;
esac
