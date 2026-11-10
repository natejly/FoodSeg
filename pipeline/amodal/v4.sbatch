#!/bin/bash
#SBATCH --job-name=amo_v4
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Held-out v4 pipeline for SPLIT in test|novel (repoB2 drifted-pose prep + carve, oracle/p10 rows, features). No GPU.
#   sbatch --array=0-3 --export=ALL,SPLIT=test,STAGE=prep,NSH=4 v4.sbatch     -> $A/B2_test   
#   sbatch --array=0-3 --export=ALL,SPLIT=test,STAGE=oracle,NSH=4 v4.sbatch    -> $A/so_B2_test
#   sbatch --export=ALL,SPLIT=test,STAGE=feat v4.sbatch                         -> $A/feat_v4_test.npz
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/s3d_repoB2; A=$P/data/amodal_v4; SY=$P/data/synth/nvpilot_v4_test
ROOT=$A/B2_$SPLIT; OR=$A/so_B2_$SPLIT; K=${SLURM_ARRAY_TASK_ID:-0}; mkdir -p $ROOT $OR
FAKE=$A/synth_${SPLIT}_as_test; mkdir -p $FAKE; [ -e $FAKE/test ] || ln -s $SY/$SPLIT $FAKE/test      # oracle script wants <root>/test/scans
if [ $STAGE = prep ]; then
  i=0; L=()
  for s in $(ls $SY/$SPLIT/scans); do d=$SY/$SPLIT/scans/$s
    if [ -f $d/gt/underside.npz ] && [ -f $d/gt/points.npz ] && [ -f $d/gt.json ]; then
      [ $((i%NSH)) = $K ] && [ ! -f $ROOT/scans/$s/result.json ] && L+=($d); i=$((i+1)); fi; done
  echo "${#L[@]} scenes"; cd $REPO/pipeline; export OMP_NUM_THREADS=8 PYTHONPATH=$REPO:$REPO/pipeline
  for d in "${L[@]}"; do $P/envs/thesis/bin/python -u -m eval.sam3d_synth_prep $d --no-views --carve --out $ROOT || echo "FAILED $d"; done
elif [ $STAGE = oracle ]; then      # after ALL prep shards finished (the oracle shards over the scenes present in $ROOT)
  cd $REPO/pipeline; export OMP_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
  $P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_oracle run $ROOT $FAKE $OR --shard $K $NSH
else
  module load miniconda; source activate $P/envs/thesis; export PYTHONPATH=$REPO:$REPO/pipeline:$P/amodal_code
  python -u -m amodal.features synth $ROOT $SY/$SPLIT $A/feat_v4_$SPLIT.npz
fi
