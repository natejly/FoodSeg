#!/bin/bash
#SBATCH --job-name=amo_prep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Drifted-pose (exported poses) fuse+lift with the pinned repoB2 code, same call as b2work/run.sh prep, for the train / novel splits.
#   sbatch --array=0-7 --export=ALL,SPLIT=train,NSH=8 prep.sbatch            -> $P/data/amodal_v3/B2_train   (no carve: only fuse + lift + plane + registration)
#   sbatch --array=0-1 --export=ALL,SPLIT=novel,NSH=2,CARVE=1 prep.sbatch    -> $P/data/amodal_v3/B2_novel   (carve: B2 auto baseline)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/s3d_repoB2; ROOT=$P/data/amodal_v3/B2_$SPLIT
K=${SLURM_ARRAY_TASK_ID:-0}; mkdir -p $ROOT; i=0; A=()
for s in $(ls $P/data/synth/nvpilot_v3/$SPLIT/scans); do
  d=$P/data/synth/nvpilot_v3/$SPLIT/scans/$s
  if [ -f $d/gt/underside.npz ] && [ -f $d/gt/points.npz ] && [ -f $d/gt.json ]; then
    [ $((i%NSH)) = $K ] && [ ! -f $ROOT/scans/$s/result.json ] && A+=($d); i=$((i+1))
  fi
done
echo "${#A[@]} scenes"
cd $REPO/pipeline; export OMP_NUM_THREADS=8 PYTHONPATH=$REPO:$REPO/pipeline
for d in "${A[@]}"; do   # one scene per call: a failing scene must not stop the shard
  $P/envs/thesis/bin/python -u -m eval.sam3d_synth_prep $d --no-views ${CARVE:+--carve} --out $ROOT || echo "FAILED $d"
done
