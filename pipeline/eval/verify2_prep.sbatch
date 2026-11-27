#!/bin/bash
#SBATCH --job-name=v2prep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/verify2/logs/%x-%j.out
# Builds the new scan sets (symlink views, own frames.jsonl / depth) under $PROJ/verify2/data; never writes to the source scans.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/verify2; D=$ROOT/data
module load miniconda; source activate $PROJ/envs/thesis
cd $ROOT/code/pipeline; export PYTHONPATH=$ROOT/code/pipeline OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
HELD=$(cat $PROJ/resume_default/keys_mf3d_heldout.txt)
NV=$PROJ/data/nv3d_e2e/scans; MF=$PROJ/data/metafood3d/e2e_scans; N5=$PROJ/resume_hull/data/mf3d_n5
# fresh independent draw (salt 1) and 1.5x magnitude (salt 1 and salt 0 = the original realisation scaled)
python -u -m eval.verify2_drift $NV $D/nv_s1 --salt 1 --scale 1.0
python -u -m eval.verify2_drift $NV $D/nv_s1x15 --salt 1 --scale 1.5
python -u -m eval.verify2_drift $MF $D/mf_s1 --salt 1 --scale 1.0 --keys "$HELD"
python -u -m eval.verify2_drift $MF $D/mf_s1x15 --salt 1 --scale 1.5 --keys "$HELD"
# drift + 5 mm correlated noise: MF3D held-out n5 render + original drift (salt 0); NV-3D with added correlated noise (clean-noise) and then original drift
python -u -m eval.verify2_drift $N5 $D/mfn5_dd --salt 0 --scale 1.0
python -u -m eval.verify2_noise $NV $D/nv_n5 --sigma-mm 5 --existing-mm 2
python -u -m eval.verify2_drift $D/nv_n5 $D/nv_n5_dd --salt 0 --scale 1.0
echo prep done
