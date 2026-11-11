#!/bin/bash
#SBATCH --job-name=sls
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# One-shot scoring of the HELD-OUT sets with the frozen model (final_run/frozen).  Each set is scored once: OUT/looks/<name>.done is a marker, a second run
# REFUSES (and logs the refusal) unless FORCE=1, which counts as a further look (look_number in looks.log; the first look is the headline).
# Refuses if frozen.ok is missing.  Only run when told to.
#   sbatch scripts/bouchet/synthlearn_score.sbatch                     # v4 test, v3 test, v4 novel
#   SETS="v4=$R/feats/test_v4" sbatch --export=ALL,SETS=... scripts/bouchet/synthlearn_score.sbatch     (SETS entries name=dir, space separated; quote the value)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn
FROZEN=${FROZEN:-$R/final_run/frozen}; OUT=${OUT:-$R/final_run/heldout}
SETS=${SETS:-"v4=$R/feats/test_v4 v3test=$R/feats/test_v3test v4novel=$R/feats/test_v4novel"}
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=4
mkdir -p $OUT
python -u -m eval.synthlearn_train score-final --frozen $FROZEN --sets $SETS --out $OUT ${FORCE:+--force}
