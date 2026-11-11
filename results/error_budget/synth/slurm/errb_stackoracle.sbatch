#!/bin/bash
#SBATCH --job-name=errb_so
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# oracle hidden-volume repairs (eval.sam3d_synth_stack_oracle, unchanged) on a result root:
#   sbatch --array=0-4 --export=ALL,ROOT=<result root>,SYN=<synth root>,OUT=<dir>,NSH=5 errb_stackoracle.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_diag
export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
cd $REPO/pipeline
$P/envs/thesis/bin/python -u -m eval.${SOMOD:-sam3d_synth_stack_oracle} run ${ROOT:?} ${SYN:?} ${OUT:?} --shard ${SLURM_ARRAY_TASK_ID:-0} ${NSH:-5}
