#!/bin/bash
#SBATCH --job-name=fl_defA
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --array=0-5
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/floor/logs/%x-%A_%a.out
# default shipped config (run_meal defaults; --volume auto) A orbit on ALL 299 MF3D scans (own view root; scans read-only)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_diag; O=$R/floor/defA
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$R:$R/pipeline
python -u -m eval.mf3d_e2e_run $PROJ/data/metafood3d/e2e_scans $O A --variants orbit --volume auto --view-root $O/views --shard ${SLURM_ARRAY_TASK_ID} --nshards 6
