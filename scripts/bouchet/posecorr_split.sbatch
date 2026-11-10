#!/bin/bash
#SBATCH --job-name=pcsplit
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# pose_correct OFF vs ON on the private copy $P/s3d_repoC (never sync.sh). COND = off | on, DS = v3 (val+test) | v4 (nvpilot_v4_test/test), shard = array index.
#   for c in off on; do sbatch --array=0-4 --export=ALL,COND=$c,DS=v3,NSHARDS=5 scripts/bouchet/posecorr_split.sbatch; done
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/s3d_repoC; DS=${DS:?}; ROOT=$P/data/sam3d_synth_${DS}_C2_${COND:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $ROOT
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
mapfile -t SC < <(python - <<PY
import json, glob, os
if "$DS" == "v3":
    s=json.load(open("$P/data/sam3d_synth_v3_B2/split.json")); d="$P/data/synth/nvpilot_v3"
    L=[d+"/%s/scans/%s"%(sp,sc) for sc,sp in sorted(s.items()) if sp in ("val","test")]
else:
    L=sorted(p for p in glob.glob("$P/data/synth/nvpilot_v4_test/test/scans/s*") if not p.endswith(".tmp") and os.path.exists(p+"/gt/points.npz") and os.path.exists(p+"/gt.json"))
for i,p in enumerate(L):
    if i%$N==$T: print(p)
PY
)
python -u -m eval.posecorr_split_run "${SC[@]}" --out $ROOT $([ "$COND" = on ] && echo --pose-correct)
