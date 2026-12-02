#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/mview/logs/%x-%j.out
# CPU run of the mask-graph consensus lifter (eval.segmethods.mview_lift).  env: CODE, DUMP, LIST, MANIFEST, OUT, VARIANT, KW (json)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; DUMP=${DUMP:?}; LIST=${LIST:?}; MANIFEST=${MANIFEST:?}; OUT=${OUT:?}; VARIANT=${VARIANT:?}; KW=${KW:-"{}"}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.segmethods.mview_lift --dump $DUMP --list $LIST --manifest $MANIFEST --out $OUT --variant $VARIANT --kw "$KW"
echo "$(date -Is) mview $VARIANT job ${SLURM_JOB_ID:-} done wall $(( $(date +%s) - S0 ))s" >> $P/segbench/methods/mview/STATUS.md
