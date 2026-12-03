#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
# Probe: tool versions and CLI options inside the COLMAP image, Foodkit file facts.
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
C=$S/mvsgeo/containers/colmap.sif
apptainer exec $C colmap help 2>&1 | head -12
for c in feature_extractor exhaustive_matcher mapper point_triangulator bundle_adjuster model_aligner image_undistorter patch_match_stereo stereo_fusion model_analyzer; do
  echo "=== $c"; apptainer exec $C colmap $c -h 2>&1 | grep -E "^\s+--" | head -90 | cut -c1-110
done > $S/mvsgeo/colmap_options.txt
apptainer exec $C colmap feature_extractor -h 2>&1 | grep -i -E "gpu|camera|mask" | head
ls $S/realval/foodkit/extracted/FoodKit_dataset/apple | head
apptainer exec $C identify -version 2>&1 | head -1
D=$S/realval/foodkit/extracted/FoodKit_dataset
apptainer exec $C python3 - <<PY
import glob, os
from PIL import Image
for s in sorted(os.listdir("$D")):
    fs = sorted(glob.glob(f"$D/{s}/images/*"))
    print(s, len(fs), Image.open(fs[0]).size)
PY
