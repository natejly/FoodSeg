#!/bin/bash
#SBATCH --job-name=ng2_vtest
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2/logs/%x-%j.out
# test of the finisher's v3b_nom step and manifest row on a poolwide smoke scene. env CODE
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
G=$S/poolwide/smoke/gen; V=$S/nightgen2/test_var; mkdir -p $V; echo s930000 > $V/scenes.txt
time python -m eval.lidarsim_make --gen $G --scenes $V/scenes.txt --out $V/var --variants v3b_nom
ls $V/var/v3b_nom/s930000 | head; du -sh $V/var/v3b_nom/s930000
echo DONE
