#!/bin/bash
#SBATCH --job-name=slt
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# Learned-volume pilot / retrain.  CPU stages (day) and the CNN stage (GPU: pass  --partition=gpu_rtx6000 --gres=gpu:1  on the sbatch command line).
#   sbatch --export=ALL,STAGES=select+tab+lc+nn scripts/bouchet/synthlearn_train.sbatch     (stages joined with +, sbatch --export splits on commas)
#   sbatch --partition=gpu_rtx6000 --gres=gpu:1 --export=ALL,STAGES=cnn,OUT=$P/resume_synthlearn/pilot scripts/bouchet/synthlearn_train.sbatch
# Env: TRAIN="dirA dirB .." (feature dirs, default feats/train + any feats/gen_*), VAL (default feats/val), OUT (default resume_synthlearn/pilot), STAGES, REPS, EPOCHS.
# The cnn stage reads OUT/selection.json written by the select stage.  Code: resume_synthlearn/code_model (scripts/bouchet/synthlearn_sync.sh pushes it).
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn
TRAIN=${TRAIN:-"$R/feats/train $(ls -d $R/feats/gen_* 2>/dev/null | tr '\n' ' ')"}
VAL=${VAL:-$R/feats/val}; OUT=${OUT:-$R/pilot}; STAGES=${STAGES:-select,tab,lc,nn}
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
mkdir -p $OUT $R/logs
python -u -m eval.synthlearn_train pilot --train $TRAIN --val $VAL --out $OUT --stages ${STAGES//+/,} --reps ${REPS:-5} --epochs ${EPOCHS:-60}
