#!/bin/bash
#SBATCH --job-name=dishdec
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_dish/logs/%x-%A_%a.out
# Per-item support-surface decomposition (eval/dish_decomp.py) on synth plated v3 (val+test, 50 scenes) or v4.
#   sbatch --array=0-9 --export=ALL,CODE=code_head,OUT=head_v3,NSHARDS=10 $PROJ/resume_dish/sbatch/dish_decomp.sbatch
# Env: CODE (dir under resume_dish holding pipeline/ and data/)  OUT (name under resume_dish/out; json per scene+variant in OUT/<variant>/<scene>.json)
#      NSHARDS (= array size)  DS (v3 default | v4)  VARIANTS (default R2,GTSURF,GTFLAT,TABLE,RING)  LIMIT (first N scenes of the shard)
# Re-running skips finished (scene, variant) files.  Never run on v4 / held-out sets to TUNE anything.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_dish; REPO=$ROOT/${CODE:?}
mkdir -p $ROOT/logs
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${DS:-v3}" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
if [ -n "${LIMIT:-}" ]; then SC=("${SC[@]:0:$LIMIT}"); fi
python -u -m eval.dish_decomp "${SC[@]}" --out $ROOT/out/${OUT:?} --variants ${VARIANTS:-R2,GTSURF,GTFLAT,TABLE,RING}
