#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --job-name=fm_check
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/logs/%x-%j.out
# Family M plumbing check (eval.famm_run check): the automatic run and the M run of the same cell with the pose refinement switched OFF in both orders (support_local OFF, or ON with SL=1) on real DEV
# scans and the REAL pipeline code; they may differ only in the mask-evidence bookkeeping, so everything the masks-first order does besides the refinement is shown to be the automatic arm's own.
#   env: CODE  INPUTS (an automatic root: dump dumpb names8b a5 cache lists)  OUT (result dir)  SCENES (comma list)  ARMS (BASE,FROZEN1)  SL (0 | 1)  [TAG (default sl$SL): names the scratch dir and the result file, so that jobs can run side by side]  [PYTEST=1: run the unit tests first, in this environment]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; INPUTS=${INPUTS:?}; OUT=${OUT:?}; SCENES=${SCENES:?}; ARMS=${ARMS:-BASE,FROZEN1}; SL=${SL:-0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=$INPUTS/kcal_cache.json NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline; mkdir -p $OUT; rc=0
if [ "${PYTEST:-0}" = 1 ]; then python -m pytest tests/test_famm.py tests/test_frozen.py -q -p no:cacheprovider > $OUT/pytest.txt 2>&1 || rc=$?; tail -3 $OUT/pytest.txt; fi
TAG=${TAG:-sl$SL}; SCR=$S/famm/check_$TAG; rm -rf $SCR
python -u -m eval.famm_run check --inputs $INPUTS --scratch $SCR --scenes $SCENES --arms $ARMS $([ "$SL" = 1 ] && echo --support-local) --out $OUT/plumbing_$TAG.json || rc=$?
echo "$(date -Is) fm_check ${SLURM_JOB_ID:-} tag=$TAG SL=$SL rc=$rc scenes $SCENES arms $ARMS" >> $S/famm/STATUS.log
exit $rc
