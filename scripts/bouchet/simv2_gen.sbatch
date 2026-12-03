#!/bin/bash
#SBATCH --job-name=simv2_gen
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/simv2/logs/%x-%j.out
# Render a list of planned mesh-only scenes sequentially with the nightgen recipe (hard preset, MPM 2.0 s, 24 views, 128 spp, iphone_v2, --keep-raw --no-amodal) under the
# synth.simv2 recipe given in RECIPE ("" = v1).  One small job at a time (own tests).
#   export LIST=file ROOT=dir RECIPE=v2 [VIEWS=24] [CODE=dir]; sbatch --export=ALL simv2_gen.sbatch
# LIST lines: "sid split layout seed" (split picks $P/nightgen/assets_<split>.jsonl, layout crowded|sparse); the plan for the sids is PLAN (default $P/simv2/plan_smoke.json).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$S/simv2/code}; VIEWS=${VIEWS:-24}; PLAN=${PLAN:-$P/simv2/plan_smoke.json}; RECIPE=${RECIPE:-}; GAP="0.1 0.4"
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
while read -r sid split layout seed; do
  [ -z "$sid" ] && continue
  id=${sid#s}
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm $GAP"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  export TMPDIR=/tmp/simv2_${SLURM_JOB_ID}_$sid; mkdir -p $TMPDIR
  echo "$(date -Is) gen $sid $split $layout seed $seed recipe '$RECIPE' views $VIEWS"
  timeout 40m python -m synth.batch --assets $P/nightgen/assets_$split.jsonl --root $ROOT \
    --n 1 --start $id --seed $seed --spp 128 --views $VIEWS --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $S/nightgen/collision --online-dir $P/data/datasets/online \
    --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $P/mf3dplate/asset_rejects.json \
    --mesh-plan $PLAN $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 ${RECIPE:+--recipe $RECIPE} > $ROOT/gen_$sid.log 2>&1
  echo "$(date -Is) $sid rc=$? gt=$([ -f $ROOT/scans/$sid/gt.json ] && echo yes || echo NO)"
  rm -rf $TMPDIR
done < $LIST
