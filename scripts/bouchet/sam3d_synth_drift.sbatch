#!/bin/bash
#SBATCH --job-name=s3d_drift
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Pose-drift experiment (eval/sam3d_synth_drift.py), code from the pinned copy $REPO (default s3d_repoB1), roots $ROOT/<COND>.
#   [NSHARDS=4] sbatch --array=0-3 --export=ALL sam3d_synth_drift.sbatch build COND     fuse+lift+carve val+test scenes (shard = array index)
#   sbatch --export=ALL sam3d_synth_drift.sbatch eval COND                               eval rows (no SAM) -> $ROOT/COND/rows_{val,test}.json
#   sbatch --export=ALL sam3d_synth_drift.sbatch diag COND                               footprint-loss diag -> $ROOT/COND/diag.json
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
REPO=${REPO:-$P/s3d_repoB1}; ROOT=${ROOT:-$P/data/sam3d_synth_drift}
SYNTH=${SYNTH:-$P/data/synth/nvpilot}      # GT scene root (nvpilot_v3 for the v3 re-run)
STAGE=$1; COND=$2; shift 2
export SYNTH_GT=$SYNTH PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
cd $REPO/pipeline
case $STAGE in
build)
  mapfile -t SC < <($P/envs/thesis/bin/python - <<PY
import json
s=json.load(open("$P/data/sam3d_synth/split.json")); n=int("${NSHARDS:-1}"); k=int("${SLURM_ARRAY_TASK_ID:-0}")
for i,(sc,sp) in enumerate(sorted((a,b) for a,b in s.items() if b in ("val","test"))):
    if i%n==k: print("$SYNTH/%s/scans/%s"%(sp,sc))
PY
)
  [ -n "$ONLY" ] && SC=($(for s in $ONLY; do ls -d $SYNTH/*/scans/$s; done))
  $P/envs/thesis/bin/python -u -m eval.sam3d_synth_drift $COND "${SC[@]}" --out $ROOT ;;
eval)
  mkdir -p $ROOT/$COND; cp $P/data/sam3d_synth/split.json $ROOT/$COND/split.json
  for sp in val test; do $P/envs/thesis/bin/python -u -m eval.sam3d_synth_eval $sp --root $ROOT/$COND --no-sam --gt $SYNTH; done ;;
diag)
  $P/envs/thesis/bin/python -u -m eval.sam3d_synth_drift_diag $ROOT/$COND ;;
esac
