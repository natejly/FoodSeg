#!/bin/bash
#SBATCH --job-name=poolwide_repair
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=90G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide repair study. env CODE=<code dir>, STAGE=controls|rejects, optional N (controls), METHODS
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}
module load miniconda; source activate $P/envs/sam3d
export PYTHONPATH=$S/poolwide/pylib:$CODE/pipeline
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd $CODE/pipeline
python -c "import numpy, scipy, skimage, trimesh, pymeshfix, pytetwild, fast_simplification; print('imports ok', numpy.__version__, scipy.__version__)"
python -c "import numba; print('numba', numba.__version__)" || echo "no numba"
R=$S/poolwide/repair
if [ "$STAGE" = controls ]; then
  python -m eval.poolwide_repair_run controls --work $R/work --census $R/census.jsonl --out $R/controls.jsonl --n ${N:-48} --workers 16 ${METHODS:+--methods $METHODS}
else
  python -m eval.poolwide_repair_run rejects --work $R/work --census $R/census.jsonl --out $R/rejects.jsonl --workers 16 ${METHODS:+--methods $METHODS}
fi
