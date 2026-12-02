#!/bin/bash
#SBATCH --job-name=segb_qa
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/logs/%x-%j.out
# QA gate (+ manifest with contact graph) on the scenes of a scans dir. env: CODE, ROOT (dir with scans/), QA (out dir), [MANIFEST=out json, ATT=attempts json]
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; QA=${QA:?}
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=1
cd $CODE/pipeline
mkdir -p $QA
python -m synth.qa_gate $ROOT/scans --out $QA --assets $P/mf3dplate/assets_mf3d.jsonl --sheet ${SHEETALL:-}
if [ -n "${MANIFEST:-}" ]; then
  python $CODE/scripts/bouchet/segb_manifest.py --plan $CODE/scripts/bouchet/segbench/plan.json --scenes $ROOT/scans --qa $QA --out $MANIFEST ${ATT:+--attempts $ATT}
fi
