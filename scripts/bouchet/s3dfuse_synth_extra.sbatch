#!/bin/bash
#SBATCH --job-name=s3dxtra
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%A_%a.out
# SAM 3D for the synth items that have none (v4 12 items, v3 3 items), written ONLY under $ROOT/sam3d_extra_<ds>/{views,sam3d_out}.
#   STAGE=views DS=v3|v4 sbatch scripts/bouchet/s3dfuse_synth_extra.sbatch                                   CPU: relaxed views (min-area 800, nbr-px 5000), target items only
#   STAGE=gpu DS=v3|v4 sbatch --partition=gpu_devel --gpus=1 --time=01:00:00 scripts/bouchet/s3dfuse_synth_extra.sbatch   GPU: SAM 3D pm (envs/sam3d, run_sam3d.py)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse; CODE=$ROOT/code/pipeline
case ${DS:?} in
  v4) T="s001008:5 s001020:1 s001020:2 s001020:3 s001023:7 s001024:3 s001027:1 s001028:4 s001028:6 s001028:8 s001028:10 s001028:11"; NV=6;;
  v3) T="s000250:3 s000287:1 s000287:2"; NV=12;;
esac
R=$ROOT/sam3d_extra_$DS; SC=$P/resume_synthstack/out/refine_$DS/scans
case ${STAGE:?} in
views)
  module load miniconda; source activate $P/envs/thesis
  cd $CODE; export OMP_NUM_THREADS=2 PYTHONPATH=$ROOT/code:$CODE:$CODE/eval/sam3d_test:$CODE/eval/sam3d_real/improve
  mkdir -p $R/views $R/tmp
  for s in $(echo $T | tr ' ' '\n' | cut -d: -f1 | sort -u); do
    python -u eval/sam3d_real/build_views.py $SC/$s $SC/$s/result.json $R/tmp/$s --n $NV --even --elev 15 85 --min-area 800 --nbr-px 5000 --key-by-id || echo "FAILED $s"
  done
  for tok in $T; do
    s=${tok%%:*}; i=${tok##*:}
    ls $R/tmp/$s/${s}__i${i}__f*.npz 2>/dev/null | head -n $NV | while read f; do cp $f $R/views/; done || true
    echo "$tok views: $(ls $R/views/${s}__i${i}__f*.npz 2>/dev/null | wc -l)"
  done ;;
gpu)
  PY=$P/envs/sam3d/bin/python
  export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
  export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  cd $P/src/sam-3d-objects
  $PY $P/pipeline/eval/sam3d_test/run_sam3d.py $R/views $R/sam3d_out --modes pm --shard 0 --nshards 1 ;;
esac
