#!/bin/bash
#SBATCH --job-name=poolwide_plan
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: union collision cache + generator inputs (assets_<split>.jsonl, plan.json, queue.jsonl) for the pool-v2 split. env CODE, N_TOTAL (default 1000)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; V=$S/poolwide/v2; O=$S/poolwide/nightgen_v2
mkdir -p $S/poolwide/collision_v2 $O
for d in $S/nightgen/collision $S/poolwide/add33/collision $S/poolwide/add114/collision $S/poolwide/rep/collision $S/poolwide/rep_fix/collision; do cp -n $d/*.npz $S/poolwide/collision_v2/ 2>/dev/null || true; done
cp -f $S/poolwide/rep_fix/collision/*.npz $S/poolwide/collision_v2/        # re-patched meshes: the cache of the final closed file wins
ls $S/poolwide/collision_v2 | wc -l
module load miniconda; source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python -m eval.poolwide_split plan --pool $V/pool_v2_index.jsonl --split-v2 $V/SPLIT_v2.json --texstats $V/texture_stats_v2.json --rejects $V/asset_rejects_v2.json --out-dir $O --n-total ${N_TOTAL:-1000}
python - <<'PY'
import json, os
S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
rows = [json.loads(l) for l in open(S + "/poolwide/v2/pool_v2_index.jsonl")]
miss = [r["id"] for r in rows if not os.path.exists(f"{S}/poolwide/collision_v2/{r['id']}.v2.npz")]
print("rows", len(rows), "missing collision cache", len(miss), miss[:5])
PY
echo DONE
