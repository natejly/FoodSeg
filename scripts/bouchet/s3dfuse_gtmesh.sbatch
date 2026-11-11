#!/bin/bash
#SBATCH -A cpsc4900
#SBATCH -p day
#SBATCH -c 2
#SBATCH --mem=16G
#SBATCH -t 12:00:00
#SBATCH --array=0-1
#SBATCH -o /home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/gtmesh_%A_%a.out
# task 0 = mf3d (streams the tar once), task 1 = nv3d. Restartable (skips existing npz).
# After both: python -m eval.s3dfuse_gtmesh index $R/gtmesh
module load miniconda; source activate /home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/envs/thesis
P=/home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36
R=$P/resume_s3dfuse
export PYTHONPATH=$R/code/pipeline:$P/data/metafood3d/preview/pylib
cd $R/code/pipeline
if [ "${SLURM_ARRAY_TASK_ID:-0}" = 0 ]; then
  python -m eval.s3dfuse_gtmesh mf3d $R/gtmesh --tar $P/data/metafood3d/3D_Mesh.tar.gz --xlsx $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx --keys $P/data/sam3d_mf3d/keys_all.txt --gtdir $P/data/sam3d_mf3d/scans
else
  python -m eval.s3dfuse_gtmesh nv3d $R/gtmesh --assets $P/data/synth/assets_nv.jsonl --scans $P/data/nv3d_e2e/scans/orbit
fi
