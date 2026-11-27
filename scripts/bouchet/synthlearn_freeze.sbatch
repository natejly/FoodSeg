#!/bin/bash
#SBATCH --job-name=slfz
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# CHAIN STAGE 3b: CNN decision (rule in synth_learn.final.cnn_decision, logged to final_run/decision.json) then FREEZE ONE model (frozen/model.pkl + model_noclass.pkl,
# FROZEN.json with sha256, frozen.ok).  Train-pool data only.  Refuses a TRAIN/VAL containing held-out names.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=${FR:-$R/final_run}
TRAIN=${TRAIN:-"$R/feats/train $R/feats/gen_train"}; VAL=${VAL:-"$R/feats/val $R/feats/gen_val"}
case "$TRAIN $VAL" in *test*|*novel*|*v4*|*single*) echo "refusing: held-out dir in TRAIN/VAL"; exit 2;; esac
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=8
python -m eval.synthlearn_train decide --run $FR
[ -f $FR/frozen/frozen.ok ] && { echo "already frozen"; exit 0; }
python -u -m eval.synthlearn_train freeze --train $TRAIN --val $VAL --selection $FR/selection.json --out $FR/frozen
head -30 $FR/frozen/FROZEN.json
