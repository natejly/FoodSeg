#!/bin/bash
#SBATCH --job-name=amsc_py
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%A_%a.out
# Generic runner: SCRIPT=eval/amodalscene_pairs.py ARGS="--ds v3val --out DIR --nshards 5" sbatch --array=0-4 ... (shard appended from the array index)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/code/pipeline:$ROOT/snap/pipeline:$ROOT/snap/pipeline/eval/sam3d_test:$ROOT/snap/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=2
cd $ROOT/code/pipeline
python -u ${SCRIPT:?} ${ARGS:?} --shard ${SLURM_ARRAY_TASK_ID:-0}
