#!/bin/bash
#SBATCH --job-name=hulln5
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --array=0-3
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_hull/logs/%x-%A_%a.out
# Re-render the 63 held-out MF3D objects at sigma 5 mm correlated noise (same trajectories) into resume_hull/data/mf3d_n5
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_hull
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
python -u -m eval.hull_render_n5 $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx $R/data/mf3d_n5 $R/out/keys_mf3d_heldout.txt --shard ${SLURM_ARRAY_TASK_ID} --nshards 4
