#!/bin/bash
#SBATCH --job-name=volmodel_m4
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --array=0-24
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volmodel/logs/%x-%A_%a.out
# M4 point-network CV: task = (arch, mode, fold).  CPU only.  Export CODE (deployed tree), DATA (npz from eval.volmodel_m4 export), OUT, optional KEY (group_asset | group_food), SEED, EPOCHS.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
CFG=(pointnet:residual pn2h:residual dgcnn:residual dgcnn:direct pn2h:direct)
i=$SLURM_ARRAY_TASK_ID; c=${CFG[$((i / 5))]}; fold=$((i % 5)); arch=${c%%:*}; mode=${c##*:}
KEY=${KEY:-group_asset}; SEED=${SEED:-0}; EPOCHS=${EPOCHS:-30}
mkdir -p $OUT
cd $CODE/pipeline
PYTHONPATH=. python -m eval.volmodel_m4 run --data $DATA --arch $arch --mode $mode --fold $fold --seed $SEED --key $KEY --epochs $EPOCHS --threads 8 --out $OUT/${arch}_${mode}_${KEY}_s${SEED}_f${fold}.npz
