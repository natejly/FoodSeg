#!/bin/bash
# Push the learned-estimator code (synth_learn/, eval/synthlearn_train.py, sbatch) to the cluster; run from the repo root.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
rsync -aR --exclude __pycache__ pipeline/synth_learn pipeline/eval/synthlearn_train.py pipeline/eval/synthlearn_single_score.py pipeline/eval/__init__.py bouchet:$P/resume_synthlearn/code_model/
rsync -a scripts/bouchet/synthlearn_train.sbatch scripts/bouchet/synthlearn_final.sbatch scripts/bouchet/synthlearn_score.sbatch scripts/bouchet/synthlearn_chain_*.sbatch scripts/bouchet/synthlearn_chain_submit.sh scripts/bouchet/synthlearn_freeze.sbatch scripts/bouchet/synthlearn_low_*.sbatch scripts/bouchet/synthlearn_score_all.sbatch scripts/bouchet/synthlearn_report.sbatch bouchet:$P/resume_synthlearn/code_model/
