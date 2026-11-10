#!/bin/bash
#SBATCH --job-name=amo_orc
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# eval.sam3d_synth_stack_oracle (unchanged, repoB2 copy) on the DRIFTED-pose roots: gives base / stacked-oracle / p10-hull rows per item.
#   sbatch --array=0-4 --export=ALL,SET=valtest oracle_b2.sbatch      (ROOT=sam3d_synth_v3_B2 -> so_B2)
#   sbatch --array=0-1 --export=ALL,SET=novel,NSH=2 oracle_b2.sbatch   (novel scenes exposed as a fake 'test' split dir; -> so_B2_novel)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/s3d_repoB2; A=$P/data/amodal_v3
if [ $SET = novel ]; then ROOT=$A/B2_novel; SY=$A/synth_novel_as_test; OUT=$A/so_B2_novel; mkdir -p $SY/test; [ -e $SY/test/scans ] || ln -s $P/data/synth/nvpilot_v3/novel/scans $SY/test/scans
else ROOT=$P/data/sam3d_synth_v3_B2; SY=$P/data/synth/nvpilot_v3; OUT=$A/so_B2; fi
cd $REPO/pipeline; export OMP_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline
$P/envs/thesis/bin/python -u -m eval.sam3d_synth_stack_oracle run $ROOT $SY $OUT --shard ${SLURM_ARRAY_TASK_ID:-0} ${NSH:-5}
