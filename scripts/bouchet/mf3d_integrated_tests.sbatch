#!/bin/bash
#SBATCH --job-name=mf3d_itest
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# all of pipeline/tests (CPU) on the separate code copy
set -uo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=${CODE:-$PROJ/pipeline_integrated/pipeline}
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export PYTHONPATH=$CODE OMP_NUM_THREADS=4
python -m pytest ${TESTS:-tests} -q -p no:cacheprovider 2>&1 | tail -60
