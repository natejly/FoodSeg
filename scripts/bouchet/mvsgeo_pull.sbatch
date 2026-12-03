#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
# Pull the COLMAP and OpenMVS container images (public Docker Hub) into $S/mvsgeo/containers as SIF files.
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
D=$S/mvsgeo/containers
mkdir -p $D $S/mvsgeo/apptainer_cache
export APPTAINER_CACHEDIR=$S/mvsgeo/apptainer_cache APPTAINER_TMPDIR=$S/mvsgeo/apptainer_cache
cd $D
[ -f colmap.sif ] || apptainer pull colmap.sif docker://colmap/colmap:latest
[ -f openmvs.sif ] || apptainer pull openmvs.sif docker://openmvs/openmvs-ubuntu:latest
ls -la $D
echo "$(date -Is) mvsgeo_pull job ${SLURM_JOB_ID:-} done" >> $P/mvsgeo/STATUS.md
