#!/bin/bash
#SBATCH --job-name=amo_mf3d
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# MF3D orbit, mode A (oracle names, GT masks, --volume auto), baseline pipeline untouched (own copy of pipeline_integrated), read-only on the scans.
# Writes fused cloud + lift to $O/views/orbit/<key>/lift.npz and the pipeline result to $O/raw/A/orbit/<key>.json.
#   sbatch --array=0-5 --export=ALL,NSH=6 mf3d_run.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/amodal_code/mf3d_repo/pipeline; O=$P/data/amodal_v3/mf3d
SC=$P/data/metafood3d/e2e_scans
module load miniconda; source activate $P/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE
python -u -m eval.mf3d_e2e_run $SC $O/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $O/views --variants orbit --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSH:-1}
