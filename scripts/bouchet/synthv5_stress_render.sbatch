#!/bin/bash
#SBATCH --job-name=v5strR
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# Single-item stress scans with the iphone_v2 sensor (eval.mf3d_to_scan --noise-profile iphone_v2; same objects, trajectories and RGB as the
# existing 2 mm scans). MODE=nv (105 NV-3D scans) | mf (the 125 watertight MF3D scans of resume_noise/keys/mf_125.txt). One shard per array task, NSHARDS = array size.
#   sbatch --array=0-7 --export=ALL,MODE=nv,NSHARDS=8 scripts/bouchet/synthv5_stress_render.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/resume_synthv5/code
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/stress
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$P/data/metafood3d/preview/pylib:$CODE:$CODE/pipeline
SH=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSHARDS:-1}
if [ "${MODE:?}" = nv ]; then
  python -u -m eval.mf3d_to_scan --nv3d-assets $P/data/synth/assets_nv.jsonl --out $SCR/nv_i2 --noise-profile iphone_v2 --shard $SH --nshards $NS
else
  python -u -m eval.mf3d_to_scan $P/data/metafood3d/3D_Mesh.tar.gz $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx --out $SCR/mf_i2 \
    --noise-profile iphone_v2 --keys $P/resume_noise/keys/mf_125.txt --shard $SH --nshards $NS
fi
