#!/bin/bash
#SBATCH --job-name=fin_syn
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_final/logs/%x-%A_%a.out
# Synth v3 (val+test, 142 items) / v4 (50 scenes) through the real run_meal: rungs R0 R1 R1b R2 R3 with GT masks, or R2sam (SAM=1: existing SAM 3 masks, CPU only).
#   DS = v3 | v4    NSHARDS = array size    SAM = 1 for the SAM-mask row    RUNGS = override (default all)    LIMIT = first N scenes of the shard (smoke test)
# Out: out/synth_$DS/<rung>/<scene>.json (eval.final_synth_run).  R3 = frozen amodal U-Net on CPU (as synthstack_run.sbatch on the day partition).
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_final; REPO=$ROOT/code
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${DS:?}" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
if [ -n "${LIMIT:-}" ]; then SC=("${SC[@]:0:$LIMIT}"); fi
X=(--ckpt $P/data/amodal_v3/run3b/model.pt)
if [ "${SAM:-0}" = 1 ]; then X+=(--sam-masks $P/resume_synthstack/out/sam_$DS/scans); else X+=(--rungs ${RUNGS:-R0,R1,R1b,R2,R3}); fi
python -u -m eval.final_synth_run "${SC[@]}" --out $ROOT/out/synth_$DS "${X[@]}"
