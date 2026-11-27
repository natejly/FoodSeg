#!/bin/bash
#SBATCH --job-name=hullsyn
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_hull/logs/%x-%A_%a.out
# synth v4 (50 scenes), hull-excess estimators next to the derived shell (inert/harmless check). sbatch --array=0-4 --export=ALL,NSHARDS=5 ...
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_hull; ROOT=$REPO/out/synth_v4
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $ROOT
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
mapfile -t SC < <(python - <<PY
import glob, os
L=sorted(p for p in glob.glob("$P/data/synth/nvpilot_v4_test/test/scans/s*") if not p.endswith(".tmp") and os.path.exists(p+"/gt/points.npz") and os.path.exists(p+"/gt.json"))
for i,p in enumerate(L):
    if i%$N==$T: print(p)
PY
)
python -u -m eval.hull_synth "${SC[@]}" --out $ROOT
