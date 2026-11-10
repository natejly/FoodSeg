#!/bin/bash
#SBATCH --job-name=stack_oracle
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=6:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# iteration 2: ROOT_G=<train G root> OUT=<dir> CONFIGS=<grid.json> sbatch --array=0-5 --export=ALL ...
# sbatch --array=0-5 --export=ALL scripts/bouchet/sam3d_synth_stack_oracle.sbatch   (NSH shards = 6; ONLY="s000240" for a smoke test)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/s3d_repoB1; OUT=${OUT:-$P/data/sam3d_synth_v3_drift/stack_oracle}
export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
cd $REPO/pipeline
$P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_oracle run ${ROOT_G:-$P/data/sam3d_synth_v3_drift/G} $P/data/synth/nvpilot_v3 $OUT ${CONFIGS:+--configs $CONFIGS} --shard ${SLURM_ARRAY_TASK_ID:-0} ${NSH:-6}
