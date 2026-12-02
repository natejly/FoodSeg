#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/geom/logs/%x-%j.out
# geom: C1 baseline replay of own dump. env: CODE DUMP RUNS LIST (VARIANT=C1). Workers work-steal via .claim.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; DUMP=${DUMP:?}; RUNS=${RUNS:?}; LIST=${LIST:?}
KW='{"seg_mode":"image","linker":"covote","merge":"none","partition":"columns"}'
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
python -u -m eval.samlift_run --dump $DUMP --out $RUNS --list $LIST --variant C1 --kw "$KW"
echo "$(date -Is) geom replay C1 done: $(ls $RUNS/C1/segbench/*.json 2>/dev/null | wc -l) json" >> $P/segbench/methods/geom/STATUS.md
