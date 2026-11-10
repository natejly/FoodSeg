#!/bin/bash
#SBATCH --job-name=driftf
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Feature drift correction study (own repo copy $P/fc/repo). Usage:
#   [POSE_ONLY=1] [TAG=x] [NSH=6] sbatch --array=0-5 scripts/bouchet/drift_feature.sbatch COND SET    SET = train | vt | smoke
# shards: scene i with i % NSH == array id. Rows: $P/fc/out/<TAG>/rows_<set>_<cond>_<id>.json
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; PY=$P/envs/thesis/bin/python; COND=$1; SET=$2; TAG=${TAG:-main}; K=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSH:-6}
cd $P/fc/repo/pipeline; export PYTHONPATH=$P/fc/repo:$P/fc/repo/pipeline OMP_NUM_THREADS=4
case $SET in
 train) LS=$(ls $P/data/sam3d_synth_v3_gatetr/scans); R=$P/data/synth/nvpilot_v3/train/scans;;
 vt) LS=$(ls $P/data/sam3d_synth_v3_B1/scans); R=;;
 smoke) LS=$(ls $P/data/sam3d_synth_v3_gatetr/scans | head -4); R=$P/data/synth/nvpilot_v3/train/scans; NS=1;;
esac
ARGS=(); i=0
for s in $LS; do
  if [ $((i % NS)) = $K ]; then
    if [ -n "$R" ]; then ARGS+=($R/$s); else for sp in val test; do [ -d $P/data/synth/nvpilot_v3/$sp/scans/$s ] && ARGS+=($P/data/synth/nvpilot_v3/$sp/scans/$s); done; fi
  fi; i=$((i+1))
done
mkdir -p $P/fc/out/$TAG; PO=""; [ -n "$POSE_ONLY" ] && PO="--pose-only"
$PY -u -m eval.drift_feature_synth "$COND" "${ARGS[@]}" --out $P/fc/out/$TAG --rows $P/fc/out/$TAG/rows_${SET}_$(echo $COND | tr ':,=' '___')_$K.json $PO
