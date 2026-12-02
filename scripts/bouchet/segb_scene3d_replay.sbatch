#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/logs/%x-%j.out
# scene3d: CPU replay of a (box-prompted) SAM dump through the unchanged baseline lift. env: CODE, DUMP, RUNS, LIST, VARIANT, KW (json).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; DUMP=${DUMP:?}; RUNS=${RUNS:?}; LIST=${LIST:?}; VARIANT=${VARIANT:?}; KW=${KW:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.samlift_run --dump $DUMP --out $RUNS --list $LIST --variant $VARIANT --kw "$KW"
echo "$(date -Is) [scene3d] replay $VARIANT job ${SLURM_JOB_ID:-} done: $(ls $RUNS/$VARIANT/segbench/*.json 2>/dev/null | wc -l) json, wall $(( $(date +%s) - S0 ))s" >> $P/segbench/methods/scene3d/STATUS.md
