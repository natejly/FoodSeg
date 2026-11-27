#!/bin/bash
#SBATCH --job-name=part_syn
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_partition/logs/%x-%A_%a.out
# Plated synth through the real run_meal: R2 = default (--partition columns) or R2n = --partition nearest, GT masks, oracle names, poses arkit (eval.final_synth_run).
#   DS = v3 | v4     SPLIT = valtest (v3 val+test, 50 scenes = the PLATED_RUNMEAL set: default) | val (30) | train (v3 train, 240: dev only) | (v4: its 50 test scenes)
#   RUNGS = R2 | R2n | R2,R2n     NSHARDS = array size     LIMIT = first N scenes of each shard (smoke test)     OUT = dir name under out/ (default synth_$DS)
# Out: out/$OUT/<rung>/<scene>.json (per-item rows: id, gt_id, volume_ml, volume_columns_ml, partition record).  Own code copy $PROJ/resume_partition/code (rsynced by
# partition_submit.sh; never sync.sh).  The columns and nearest jobs share the scene working dirs out/$OUT/scans, so partition_submit.sh chains them with aftercorr.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_partition; REPO=${CODE:-$ROOT/code}   # CODE = alternative code copy (dev iterations; the evaluation runs use $ROOT/code)
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${DS:?}" = v3 ]; then
  if [ "${SPLIT:-valtest}" = train ]; then DIRS="$P/data/synth/nvpilot_v3/train/scans"   # v3 train: more groups for the dev study of the pile rule (GT from gt.json)
  elif [ "${SPLIT:-valtest}" = valtest ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v3/val/scans"; fi
else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | { if [ -n "${SCLIST:-}" ]; then grep -F -f $SCLIST; else cat; fi; } | awk -v n=$N -v t=$T 'NR%n==t')
if [ -n "${LIMIT:-}" ]; then SC=("${SC[@]:0:$LIMIT}"); fi
python -u -m eval.final_synth_run "${SC[@]}" --out $ROOT/out/${OUT:-synth_$DS} --rungs ${RUNGS:?}
