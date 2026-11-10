#!/bin/bash
#SBATCH --job-name=amo_feat
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=2:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Height-map crops -> $P/data/amodal_v3/feat_<name>.npz.   sbatch --export=ALL,KIND=synth,NAME=train,ROOT=<prep root>,SPLITDIR=<nvpilot_v3/train> feat.sbatch
#                                                         sbatch --export=ALL,KIND=mf3d feat.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; A=$P/data/amodal_v3
module load miniconda; source activate $P/envs/thesis
export OMP_NUM_THREADS=4
if [ $KIND = mf3d ]; then
  export PYTHONPATH=$P/amodal_code/mf3d_repo/pipeline:$P/amodal_code
  python -u -m amodal.features mf3d $A/mf3d/views $A/mf3d/raw $A/feat_mf3d.npz
else
  export PYTHONPATH=$P/s3d_repoB2:$P/s3d_repoB2/pipeline:$P/amodal_code
  python -u -m amodal.features synth $ROOT $SPLITDIR $A/feat_$NAME.npz
fi
