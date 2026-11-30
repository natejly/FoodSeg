#!/bin/bash
#SBATCH --job-name=s3dpl
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dplated/logs/%x-%A_%a.out
# SAM 3D on the plated dev scenes (results/sam3d_plated/PREREG.md). Env: CODE (dir under resume_s3dplated with COMMIT), STAGE (prep|gpu|fit), MASKS (gt|sam), NSHARDS, [LIST, NVIEWS, LIMIT]
#   prep: run_meal B + SAM 3D input views (CPU)      gpu: SAM 3D pm on every view without output (use --partition=gpu_h100 --gpus=1 --cpus-per-task=8 --mem=48G --time=...)
#   fit:  extent fit + clip per view (CPU)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dplated; REPO=$ROOT/${CODE:?}
OUT=$ROOT/out; T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}; LIST=${LIST:-$ROOT/dev.txt}
case ${STAGE:?} in
prep)
  module load miniconda; source activate $P/envs/thesis
  cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
  python -u -m eval.sam3d_plated_prep --list $LIST --out $OUT --masks ${MASKS:?} --nviews ${NVIEWS:-3} ${LIMIT:+--limit $LIMIT} --shard $T --nshards $N \
    ${DUMP:+--dump $DUMP} ;;
fit)
  module load miniconda; source activate $P/envs/thesis
  cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
  python -u -m eval.sam3d_plated_fit --root $OUT --masks ${MASKS:?} --shard $T --nshards $N ;;
gpu)
  PY=$P/envs/sam3d/bin/python
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$REPO/pipeline/eval/sam3d_test
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  cd $P/src/sam-3d-objects
  $PY $REPO/pipeline/eval/sam3d_test/run_sam3d.py $OUT/${MASKS:?}/${VIEWS:-views} $OUT/${MASKS}/sam3d_out --modes pm --shard $T --nshards $N ;;
esac
