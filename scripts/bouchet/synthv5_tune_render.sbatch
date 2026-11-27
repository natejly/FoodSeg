#!/bin/bash
#SBATCH --job-name=v5tune
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# Re-render the RAW frames of settled smoke specs (no amodal pass, low spp: depth only) so iphone_v2 can be tuned by cheap re-finalize.
#   sbatch --partition=gpu_rtx6000 --gpus=1 --array=0-4 scripts/bouchet/synthv5_tune_render.sbatch      (task i -> s00500i)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/resume_synthv5/code
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5
SID=$(printf "s%06d" $((5000 + SLURM_ARRAY_TASK_ID)))
module load miniconda CUDA/12.8.0; source activate $P/envs/synth
export TMPDIR=/tmp/v5tune_${SLURM_JOB_ID}; mkdir -p $TMPDIR; trap 'rm -rf "$TMPDIR"' EXIT
cd $CODE/pipeline
mkdir -p $S/tune/raw; rm -rf $S/tune/raw/$SID
python -c "import sys;print(sys.executable)"
$(dirname $(python -c "import sys;print(sys.executable)"))/blenderproc run --custom-blender-path $P/blender/blender-4.2.1-linux-x64 \
  synth/render.py $S/test/specs/$SID/spec.json $S/tune/raw/$SID --spp 16
ls $S/tune/raw/$SID | head -3
