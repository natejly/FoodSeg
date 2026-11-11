#!/bin/bash
#SBATCH --job-name=sllc
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# CHAIN STAGE 4c: merge feats/low_train, then the low-elevation comparison (train-pool only; synth_learn.lowcmp) -> final_run/lowcmp/lowcmp.json.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=${FR:-$R/final_run}; REPO=$R/repo_fs
module load miniconda; source activate $P/envs/thesis
(cd $REPO/pipeline; PYTHONPATH=$REPO:$REPO/pipeline python -m eval.synthlearn_extract --merge $R/feats/low_train)
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=8
python -u -m eval.synthlearn_train lowcmp --std $R/feats/train $R/feats/gen_train --low $R/feats/low_train --selection $FR/selection.json --out $FR/lowcmp
