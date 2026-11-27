#!/bin/bash
#SBATCH --job-name=fl_mf
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/floor/logs/%x-%A_%a.out
# KEYS = $R/floor/mf3d_keys.txt
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_diag
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
python -u -m eval.errbudget_floor_render mf3d $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx $R/floor/mf3d_keys.txt $R/floor/render_mf3d --shard ${SLURM_ARRAY_TASK_ID} --nshards 8
