#!/bin/bash
#SBATCH --job-name=slrm
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# eval.synthlearn_run_meal (run_meal + opt-in learned volume) on one scan with the frozen harness repo_fs.
#   sbatch --export=ALL,SCAN=$P/data/metafood3d/e2e_scans/orbit/Avocado__avocado_3,CKPT=$R/final/model.pkl,EXTRA="--gate-contact --flag-keep 0.7" scripts/bouchet/synthlearn_run_meal.sbatch
#   DUMMY=1 -> CKPT is first (re)written as a tiny model fitted on random toy rows (CLI smoke only: no real data, never score it).
# Masks: SCAN/masks, or MASKS=dir (e.g. SCAN/gt/masks for the e2e scans).  Output $R/run_meal/<scan>.json
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=${REPO:-$P/resume_synthlearn/repo_fs}; R=$P/resume_synthlearn
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $R/run_meal
if [ "${DUMMY:-0}" = 1 ]; then
  python - <<PY
import sys; sys.path.insert(0, "$R/code_single/pipeline")
from synth_learn.tests.test_learned_volume import toy, QS
from synth_learn.model import Spec, fit_bundle, save_bundle
save_bundle(fit_bundle(Spec(base="v_r2_ml", depth=2, n_iter=20, loss="absolute_error"), toy(), quantiles=QS), "${CKPT:?}")
PY
fi
python -u -m eval.synthlearn_run_meal ${SCAN:?} --learned-volume ${CKPT:?} ${MASKS:+--masks-dir $MASKS} --amodal-ckpt $P/data/amodal_v3/run3b/model.pt --work $R/work/run_meal_$$ --out $R/run_meal/$(basename $SCAN).json ${EXTRA:-}
