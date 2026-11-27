#!/bin/bash
#SBATCH --job-name=eb_real_simdiag
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/real/simdiag-%j.out
# Depth-map fidelity on rendered MF3D orbit scans (every 6th of the 125 gate scans): e2e (headline sim, 2 mm), adaptive s2 and ipad (artefact condition).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
export OMP_NUM_THREADS=4 PYTHONPATH=$PROJ/resume_diag/pipeline
cd $PROJ/resume_diag/real
for pair in "e2e:$PROJ/data/metafood3d/e2e_scans/orbit" "s2:$PROJ/data/metafood3d/adaptive_scans/s2/orbit" "ipad:$PROJ/data/metafood3d/adaptive_scans/ipad/orbit"; do
  tag=${pair%%:*}; root=${pair#*:}
  DIRS=""; for k in $(cat sim_keys.txt); do [ -f "$root/$k/frames.jsonl" ] && DIRS="$DIRS $root/$k"; done
  python errbudget_real_depthdiag.py $DIRS --out simdiag_$tag.json
done
