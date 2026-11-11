#!/bin/bash
#SBATCH --job-name=plated
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_plated/logs/%x-%A_%a.out
# Plated synth (v3 val+test / v4 test) through run_meal variants.  Env: CODE (code_base|code_attr|code_final) DS (v3|v4) NSHARDS MOD (module, attribution or final-synth runner)
#   OUT (dir under resume_plated/out)  XARGS (extra args for the module, e.g. "--variants B,A" or "--rungs R2")  LIMIT (first N scenes of the shard)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_plated; REPO=$ROOT/${CODE:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${DS:?}" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
if [ -n "${LIMIT:-}" ]; then SC=("${SC[@]:0:$LIMIT}"); fi
python -u -m ${MOD:?} "${SC[@]}" --out $ROOT/out/${OUT:?} --ckpt $P/data/amodal_v3/run3b/model.pt ${XARGS:-}
