#!/bin/bash
#SBATCH --job-name=spcpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_samprompt/logs/%x-%A_%a.out
# Generic CPU step of the SAM prompting study (2D scoring, critic training, run_meal replay):  MOD=<eval module>  ARGS="<its arguments>"
#   sbatch --export=ALL,MOD=eval.samprompt_score,ARGS="--dump $D --list $R/lists/dev40.txt --out $O/base.json" scripts/bouchet/samprompt_cpu.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_samprompt; CODE=$R/code
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve:$R/pylib
eval "python -u -m ${MOD:?} ${ARGS:-}"
