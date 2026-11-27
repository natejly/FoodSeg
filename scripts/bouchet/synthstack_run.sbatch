#!/bin/bash
#SBATCH --job-name=sstack
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthstack/logs/%x-%A_%a.out
# synth composition rows, own snapshot resume_synthstack (never sync.sh).
#   for ds in v3 v4; do for c in drift refine; do sbatch --array=0-9 --export=ALL,DS=$ds,COND=$c,NSHARDS=10 scripts/bouchet/synthstack_run.sbatch; done; done
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_synthstack; OUT=$REPO/out/${COND:?}_${DS:?}
CK=$P/data/amodal_v3/run3b/model.pt
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "$DS" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
KW='{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
if [ "$COND" = refine ]; then
  python -u -m eval.synthstack_run "${SC[@]}" --out $OUT --ckpt $CK --refine "$KW"
else
  python -u -m eval.synthstack_run "${SC[@]}" --out $OUT --ckpt $CK
fi
