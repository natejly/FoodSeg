#!/bin/bash
#SBATCH --job-name=slss
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# Stage 'single' scoring (eval.synthlearn_single_score).  Default = geometric baselines only (no model).
#   sbatch --export=ALL,FEATS=single_mf3d scripts/bouchet/synthlearn_single_score.sbatch
#   with a model (a held-out LOOK, only when the owner says so): --export=ALL,FEATS=single_mf3d,CKPT=$R/final/model.pkl,EXTRA="--confirm-look --gate-contact --flag-keep 0.7"
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; CODE=${CODE:-$R/code_single}
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline; export OMP_NUM_THREADS=2 PYTHONPATH=$CODE/pipeline
python -u -m eval.synthlearn_single_score --feats $R/feats/${FEATS:?} ${CKPT:+--ckpt $CKPT} ${EXTRA:-} --out $R/feats/${FEATS}/score${CKPT:+_model}.json
