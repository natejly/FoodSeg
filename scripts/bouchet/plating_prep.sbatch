#!/bin/bash
#SBATCH --job-name=plating_prep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating/logs/%x-%j.out
# One-off preparation (CPU): (1) pybullet into $S/plating/pylibs from the wheel in $S/plating/wheels (no internet needed; falls back to pip if the node has it), (2) the matched plan
# (eval.plating_plan from the nightgen plan), (3) the stable-pose cache and the decimated-mesh cache of every val / held-out asset (eval.plating_prep).  env: CODE.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/synth
mkdir -p $S/plating/pylibs $S/plating/plan $S/plating/cache/poses $S/plating/cache/meshes
python -c "import pybullet" 2>/dev/null || PYTHONPATH=$S/plating/pylibs python -c "import pybullet" 2>/dev/null || \
  pip install --no-index --find-links $S/plating/wheels --target $S/plating/pylibs pybullet || pip install --target $S/plating/pylibs pybullet
export PYTHONPATH=$S/plating/pylibs:$CODE:$CODE/pipeline:${PYTHONPATH:-}
cd $CODE/pipeline
python -u -c "
import pybullet, trimesh, scipy
print('pybullet', pybullet.getAPIVersion(), 'trimesh', trimesh.__version__, 'scipy', scipy.__version__)
for m in ('rtree', 'fast_simplification', 'coacd'):
    try: __import__(m); print(m, 'ok', flush=True)
    except Exception as e: print(m, 'MISSING', e)
"
[ -f $S/plating/plan/plan.json ] || python -u -m eval.plating_plan --plan $P/nightgen/plan.json --split-json $P/nightgen/SPLIT.json --assets-dir $P/nightgen --out-dir $S/plating/plan --n-val ${N_VAL:-28} --n-test ${N_TEST:-28}
python -u -m eval.plating_prep --assets $S/plating/plan/assets_all.jsonl --collision-cache $S/nightgen/collision --pose-cache $S/plating/cache/poses --mesh-cache $S/plating/cache/meshes
echo "$(date -Is) plating_prep done code=$(cat $CODE/COMMIT 2>/dev/null | cut -c1-8)" >> $P/plating/STATUS.md
