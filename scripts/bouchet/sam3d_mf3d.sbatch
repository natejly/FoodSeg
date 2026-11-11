#!/bin/bash
#SBATCH --job-name=s3d_mf3d
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=4:00:00
#SBATCH --mail-type=FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# SAM 3D volume on MF3D oracle-mask (A) orbit scans. Own code copy $CODE (default $PROJ/pipeline_sam3d_mf3d), data in $ROOT.
#   KEYS=file sbatch --array=0-7 --export=ALL,KEYS=..,NSHARDS=8 sam3d_mf3d.sbatch prep              CPU: views (build_views, 8 per object)
#   KEYS=file sbatch --partition=gpu_h100,gpu_h200 --gpus=1 --exclude=a1127u05n01 --mem=48G --time=4:00:00 --array=0-3%4 --export=ALL,NSHARDS=4 sam3d_mf3d.sbatch gpu
#   KEYS=file sbatch --array=0-7 --export=ALL,KEYS=..,NSHARDS=8 sam3d_mf3d.sbatch eval              CPU: rows/<key>.json
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$P/pipeline_sam3d_mf3d}; ROOT=${ROOT:-$P/data/sam3d_mf3d}
D=${D:-$P/data/metafood3d}; VAR=${VAR:-orbit}; SCANS=${SCANS:-$D/e2e_scans}; LIFT=${LIFT:-$D/e2e_scans_integrated/Aauto}   # NV-3D: D/SCANS/LIFT/AUTO/ROOT/CODE/GT overridden (scripts/bouchet/nv3d_e2e.sh)
#   # orbit | top1 (top1: ROOT=.../sam3d_mf3d_top1 VIEWS=1 ELEV=90, eval with NOFUSION=1)
A=${AUTO:-$P/results/metafood3d/e2e/runs/sam3d_mf3d_v1/auto_shell/raw/A/$VAR}   # current auto = working-tree foodscan with CARVE_SHELL_MM (stage autoshell)
STAGE=$1; SH=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSHARDS:-1}
case $STAGE in
prep)
  cd $CODE/pipeline; PYTHONPATH=$CODE/pipeline $P/envs/thesis/bin/python -u -m eval.mf3d_sam3d_prep --scans $SCANS/$VAR \
    --lift $LIFT/$VAR --out $ROOT --keys-file $KEYS --views ${VIEWS:-8} --elev-max ${ELEV:-85} --shard $SH --nshards $NS ;;
gpu)
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$CODE/pipeline/eval/sam3d_test
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  cd $P/src/sam-3d-objects
  $P/envs/sam3d/bin/python $CODE/pipeline/eval/sam3d_test/run_sam3d.py $ROOT/views $ROOT/sam3d_out --modes pm --shard $SH --nshards $NS ;;
autoshell)   # re-run run_meal --volume auto A with the working-tree foodscan (CODE=$P/pipeline_auto_shell, rsynced without --delete)
  CODE=${CODE_AUTO:-$P/pipeline_auto_shell}; module load miniconda; source activate $P/envs/thesis
  cd $CODE/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE/pipeline
  python -u -m eval.mf3d_e2e_run $D/e2e_scans $P/results/metafood3d/e2e/runs/sam3d_mf3d_v1/auto_shell/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $D/e2e_scans_integrated/Aauto_shell --shard $SH --nshards $NS --variants ${VARIANTS:-orbit,top1} ;;
gt)           # GT mesh surface + hidden points (streams the 11 GB tar once; needs open3d + openpyxl: thesis env)
  cd $CODE/pipeline; PYTHONPATH=$CODE/pipeline:$D/preview/pylib $P/envs/thesis/bin/python -u -m eval.mf3d_sam3d_gt $D/3D_Mesh.tar.gz $D/complete_dataset_nutrition_v2.xlsx $KEYS $D/e2e_scans/orbit $ROOT/gt ;;
eval)
  cd $CODE/pipeline; S3D_SCANS=$ROOT/scans PYTHONPATH=$CODE/pipeline $P/envs/thesis/bin/python -u -m eval.mf3d_sam3d_eval --root $ROOT \
    --keys-file $KEYS --auto $A --out $ROOT/rows${TAG:-} ${FUSION:+--fusion} --gt ${GT:-$P/data/sam3d_mf3d/gt} --shard $SH --nshards $NS ;;
esac
