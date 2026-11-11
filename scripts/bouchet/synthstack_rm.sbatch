#!/bin/bash
#SBATCH --job-name=sstack_rm
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthstack/logs/%x-%A_%a.out
# Harness-gap runs, own snapshot.  MODE=RM0 (real run_meal, GT masks, table support) | GAP (eval.synthstack_gap variants, GT masks) | GAPSAM (variants with SAM 3 masks, needs sam_$DS)
#   sbatch --array=0-9 --export=ALL,MODE=GAP,DS=v4,NSHARDS=10 scripts/bouchet/synthstack_rm.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_synthstack
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${DS:?}" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
case ${MODE:?} in
  RM0)    python -u -m eval.errbudget_synth_runmeal "${SC[@]}" --out $REPO/out/rm0_$DS --mode RM0;;
  GAP)    python -u -m eval.synthstack_gap "${SC[@]}" --out $REPO/out/gap_$DS ${VARIANTS:+--variants $VARIANTS};;
  GAPSAM) python -u -m eval.synthstack_gap "${SC[@]}" --out $REPO/out/sam_$DS --masks-sub masks_sam --variants ${VARIANTS:-V0_harness,C4_runmeal_emu};;
esac
