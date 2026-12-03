#!/bin/bash
#SBATCH --job-name=kcalgoal_score
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/kcalgoal/logs/%x-%j.out
# Overlap files (strict item pick) for every arm, then eval.kcal_e2e_plated.   export CODE; optional ROOT, LIST, OUT; sbatch --export=ALL this
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
ROOT=${ROOT:-$S/kcalgoal/e2e}; LIST=${LIST:-$P/kcalgoal/list.txt}; OUT=${OUT:-$P/kcalgoal/score}
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline; export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
for A in vlm gtnames gtmasks; do
  python -u -m eval.samlift_freed overlap --runs $ROOT/runs --variant $A --list $LIST --out $ROOT/ov/$A
done
python -u -m eval.kcal_e2e_plated --root $ROOT --list $LIST --out $OUT
