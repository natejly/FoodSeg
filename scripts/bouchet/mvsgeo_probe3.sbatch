#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
apptainer exec $S/mvsgeo/containers/colmap.sif colmap sequential_matcher -h 2>&1 | grep -E "Sequential|FeatureMatching.use_gpu|guided"
O=$S/mvsgeo/containers/openmvs.sif
for c in DensifyPointCloud ReconstructMesh InterfaceCOLMAP; do echo "== $c"; apptainer exec $O $c --help 2>&1 | grep -E "^\s+-" | cut -c1-120; done
