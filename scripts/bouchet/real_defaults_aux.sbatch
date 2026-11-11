#!/bin/bash
#SBATCH --job-name=rd2aux
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_default2/logs/%x-%A_%a.out
# Analytic S18 (sigma 2 and 5c) and synth v4 through run_meal; own copy resume_default2.   WHAT = analytic | synth
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_default2; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID}; N=8
if [ "${WHAT:?}" = analytic ]; then
  for s in 2 5c; do python -u -m eval.real_defaults_analytic $ROOT/out/analytic_$s --sets S18 --sigma $s --shard $T --nshards $N; done
else
  mapfile -t SC < <(python - <<PY
import glob, os
L=sorted(p for p in glob.glob("$PROJ/data/synth/nvpilot_v4_test/test/scans/s*") if not p.endswith(".tmp") and os.path.exists(p+"/gt/masks/instances.json") and os.path.exists(p+"/gt.json"))
for i,p in enumerate(L):
    if i%$N==$T: print(p)
PY
)
  python -u -m eval.real_defaults_synth "${SC[@]}" --out $ROOT/out/synth_v4
fi
