#!/bin/bash
#SBATCH --job-name=slrun
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_samlift/logs/%x-%A_%a.out
# run_meal from the cached SAM 3 dump, CPU only (eval.samlift_run).  Work stealing over LIST.
#   LIST=<file under $RS/lists>  VARIANT=<name>  KW=<json, optional>  DEADLINE=<min, default 215>  LIMIT=<smoke>  DUMP / OUT / CODE=<overrides>
#   sbatch --array=0-15 --export=ALL,LIST=v3dev.txt,VARIANT=default scripts/bouchet/samlift_run.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RS=$P/resume_samlift; CODE=${CODE:-$RS/code_dump}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/samlift; DUMP=${DUMP:-$S/dump}; OUT=${OUT:-$S/runs}
KW=${KW:-"{}"}
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
python -u -m eval.samlift_run --dump $DUMP --out $OUT --list $RS/lists/${LIST:?} --variant ${VARIANT:?} --kw "$KW" --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-215} ${LIMIT:+--limit $LIMIT}
