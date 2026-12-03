#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
O=$S/mvsgeo/containers/openmvs.sif
apptainer exec $O sh -c 'cat /etc/os-release | head -2; which DensifyPointCloud InterfaceCOLMAP ReconstructMesh RefineMesh; ls /usr/local/bin/OpenMVS 2>/dev/null | head -20; DensifyPointCloud --help 2>&1 | head -5; ldd $(which DensifyPointCloud) | grep -i -E "cuda|cudart" | head -3; DensifyPointCloud --help 2>&1 | grep -i -E "cuda|max-resolution|mask|filter" | head'
