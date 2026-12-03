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
CFG=(${CFGS:-pointnet:residual pn2h:residual dgcnn:residual dgcnn:direct pn2h:direct})   # CFGS overrides, e.g. CFGS="pointnet:direct pn2h:direct dgcnn:direct" with --array=0-14
i=$SLURM_ARRAY_TASK_ID; KEY=${KEY:-group_asset}; SEED=${SEED:-0}; EPOCHS=${EPOCHS:-30}
if [ -n "${FINAL_SEEDS:-}" ]; then   # final fits on the whole pool (fold -1) for the frozen OOD scoring: task = (config, seed), FINAL_SEEDS seeds per config
  c=${CFG[$((i / FINAL_SEEDS))]}; fold=-1; SEED=$((i % FINAL_SEEDS))
else
  c=${CFG[$((i / 5))]}; fold=$((i % 5))
fi
arch=${c%%:*}; mode=${c##*:}
mkdir -p $OUT
cd $CODE/pipeline
PYTHONPATH=. python -m eval.volmodel_m4 run --data $DATA --arch $arch --mode $mode --fold $fold --seed $SEED --key $KEY --epochs $EPOCHS --threads 8 --out $OUT/${arch}_${mode}_${KEY}_s${SEED}_f${fold}.npz
