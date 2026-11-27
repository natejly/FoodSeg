#!/bin/bash
#SBATCH --job-name=slf
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# FINAL training pipeline (restartable: finished stages leave OUT/.done_<stage> and are skipped; resubmit the same command after a failure).
#   train pool = feats/train + feats/gen_train, validation = feats/val + feats/gen_val (train-pool validation set; NEVER a test dir).
#   stages: select (base x columns x loss grid + tuning, strict scene+asset CV on train only; picks best / best_clean (primary, amodal-free) / best_noclass (ablation))
#           -> tab (CIs, paired, breakdown, q10/q50/q90 + bag calibration, flag rule) -> lc (learning curve vs #scenes + power-law) -> nn (kNN ambiguity floor)
#           -> freeze (ONE model: model.pkl + model_noclass.pkl, FROZEN.json with sha256, frozen.ok).  No held-out set is read here.
#   sbatch scripts/bouchet/synthlearn_final.sbatch
#   optional CNN (GPU), after this job:  sbatch --partition=gpu_rtx6000 --gres=gpu:1 --export=ALL,STAGES=cnn,OUT=$P/resume_synthlearn/final_run,TRAIN="..",VAL=".." scripts/bouchet/synthlearn_train.sbatch
# Env overrides: TRAIN, VAL (space-separated feature dirs), OUT (default resume_synthlearn/final_run), WITH_VAL=1 to also fit the frozen model on val dirs.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn
TRAIN=${TRAIN:-"$R/feats/train $R/feats/gen_train"}; VAL=${VAL:-"$R/feats/val $R/feats/gen_val"}; OUT=${OUT:-$R/final_run}
case "$TRAIN $VAL" in *test*|*novel*|*v4*) echo "refusing: held-out dir in TRAIN/VAL"; exit 2;; esac
for d in $TRAIN $VAL; do [ -f $d/features.csv ] || { echo "missing $d/features.csv (extraction + merge not finished)"; exit 3; }; done
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
mkdir -p $OUT $R/logs
python -u -m eval.synthlearn_train pilot --train $TRAIN --val $VAL --out $OUT --stages select,tab,lc,nn
if [ -z "${NOFREEZE:-}" ] && [ ! -f $OUT/frozen/frozen.ok ]; then
  python -u -m eval.synthlearn_train freeze --train $TRAIN --val $VAL ${WITH_VAL:+--with-val} --selection $OUT/selection.json --out $OUT/frozen
fi
[ -f $OUT/frozen/FROZEN.json ] && head -40 $OUT/frozen/FROZEN.json || echo 'not frozen here (NOFREEZE)'
