#!/bin/bash
#SBATCH --job-name=errb_synth
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# MODE = G | N | GN (oracle ladder, eval.errbudget_synth_ladder) | GT (GT-only decomposition, eval.errbudget_synth_gt)
# DS = v3 (val+test of nvpilot_v3, 50 scenes) | v4 (nvpilot_v4_test/test, 50 scenes); shard = array index of NSHARDS
#   for m in G N GN; do for d in v3 v4; do sbatch --array=0-4 --export=ALL,MODE=$m,DS=$d,NSHARDS=5 errb_synth.sbatch; done; done
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_diag; DS=${DS:?}; MODE=${MODE:?}
ROOT=$P/resume_diag/synth/${MODE}_${DS}
[ "$MODE" = GNFINE ] && ROOT=$P/resume_diag/synth/GN_${DS}   # forced-carve fine/coarse fields added to the existing GN root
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
if [ "$MODE" = GT ]; then
  python -u -m eval.errbudget_synth_gt "${SC[@]}" --out $ROOT
elif [ "$MODE" = RM0 ] || [ "$MODE" = RM1 ]; then
  python -u -m eval.errbudget_synth_runmeal "${SC[@]}" --out $ROOT --mode $MODE
elif [ "$MODE" = GNFINE ]; then
  python -u -m eval.errbudget_synth_ladder "${SC[@]}" --out $ROOT --cond GN --fine-only
else
  python -u -m eval.errbudget_synth_ladder "${SC[@]}" --out $ROOT --cond $MODE $([ "$MODE" = GN ] && echo --fine)
fi
