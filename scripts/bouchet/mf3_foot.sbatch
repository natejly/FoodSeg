#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=mf3_foot
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%j.out
# EASY-single pre-flight (docs/MF3D_SINGLE.md 0.3): mesh and collision files exist for every selected object; the plate rule on the REAL mesh footprint of the open-licence objects.  CPU only, minutes.  env: CODE, ROOT ($S/mf3d)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:-$S/mf3d}
case "$ROOT" in $S/mf3d|$S/mf3d/*) ;; *) echo "REFUSED: ROOT must be under $S/mf3d"; exit 2;; esac
module load miniconda >/dev/null 2>&1; source activate $P/envs/synth
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
echo "code $(cat $CODE/COMMIT) $(date -Is)"
python -m tools.mf3_foot --assets $ROOT/plan/assets_easy.jsonl --collision $ROOT/collision --out $ROOT/plan/preflight.json
exit $?
