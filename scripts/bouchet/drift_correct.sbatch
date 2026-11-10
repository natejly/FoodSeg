#!/bin/bash
#SBATCH --job-name=driftc
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Plane drift-correction study (own repo copy $P/pc/repo). Usage:
#   sbatch --array=0-5 scripts/bouchet/drift_correct.sbatch COND SET     SET = train (59 scenes of sam3d_synth_v3_gatetr) | vt (50 val+test scenes of v3_B1) | smoke (1 train scene)
# shards: scenes i with i % 6 == array id. Rows: $P/pc/out/<tag>/rows_<set>_<id>.json, scan dirs under $P/pc/out/<tag>/<cond>/
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; PY=$P/envs/thesis/bin/python; COND=$1; SET=$2; TAG=${TAG:-main}; K=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSH:-6}
cd $P/pc/repo/pipeline; export PYTHONPATH=$P/pc/repo:$P/pc/repo/pipeline OMP_NUM_THREADS=4
case $SET in
 train) LS=$(ls $P/data/sam3d_synth_v3_gatetr/scans); R=$P/data/synth/nvpilot_v3/train/scans;;
 vt) LS=$(ls $P/data/sam3d_synth_v3_B1/scans); R=;;
 smoke) LS=$(ls $P/data/sam3d_synth_v3_gatetr/scans | head -2); R=$P/data/synth/nvpilot_v3/train/scans; NS=1;;
esac
ARGS=(); i=0
for s in $LS; do
  if [ $((i % NS)) = $K ]; then
    if [ -n "$R" ]; then ARGS+=($R/$s); else for sp in val test; do [ -d $P/data/synth/nvpilot_v3/$sp/scans/$s ] && ARGS+=($P/data/synth/nvpilot_v3/$sp/scans/$s); done; fi
  fi; i=$((i+1))
done
mkdir -p $P/pc/out/$TAG
$PY -u -m eval.drift_correct_synth "$COND" "${ARGS[@]}" --out $P/pc/out/$TAG --rows $P/pc/out/$TAG/rows_${SET}_$(echo $COND | tr ':,=' '___')_$K.json
