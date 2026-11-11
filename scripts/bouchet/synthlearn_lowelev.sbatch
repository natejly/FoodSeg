#!/bin/bash
#SBATCH --job-name=sllow
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
#
# Low-elevation re-render (synth_learn/lowelev.py) of the finished scenes of main-set TRAIN blocks.
# Array task k handles block BLOCKS[k] (default blocks 0 1 2 5 6 8 = 60 scenes, all train fold); it renders the
# scenes of that block that have a scans/<sid>/gt.json and exits if the block is not finished yet (.done marker
# missing: resubmit that index later). Output: scratch synthlearn/low/<fold>/scans/<sid>, separate from main.
#   sbatch --partition=gpu --gpus=1 --array=0-5 --begin=now+80minutes scripts/synthlearn_lowelev.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SL=$PROJ/resume_synthlearn
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn
BLOCKS=(${BLOCKS:-0 1 2 5 6 8}); B=${BLOCKS[$SLURM_ARRAY_TASK_ID]}; FOLD=${FOLD:-train}
[ -e "$SCR/main/.done/$B" ] || { echo "block $B not done, exit"; exit 0; }
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $SL/pipeline_snapshot
LIST=/tmp/sllow_${SLURM_JOB_ID}_${B}.txt
for i in $(seq $((2000 + B * 10)) $((2009 + B * 10))); do
  s=$(printf s%06d $i); [ -e "$SCR/main/$FOLD/scans/$s/gt.json" ] && echo $s; done > $LIST
export TMPDIR=/tmp/sllow_${SLURM_ARRAY_JOB_ID}_${B}
mkdir -p "$TMPDIR" "$SCR/low/$FOLD"
trap 'rm -rf "$TMPDIR" $LIST' EXIT
python -m synth_learn.lowelev --src $SCR/main/$FOLD --out $SCR/low/$FOLD --sids @$LIST \
  --blender $PROJ/blender/blender-4.2.1-linux-x64
