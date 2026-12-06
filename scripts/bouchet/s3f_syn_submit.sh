#!/bin/bash
# Submit one array of the synthetic sweep of track MAIN/s3dfit (docs/S3D_FIT_METHODS.md 3.8): one task per line of $CODE/results/s3dfit/synth/cluster_tasks_<BLOCK>.tsv, one core each, through scripts/bouchet/s3f_syn.sbatch.
# Run from the repo root on this machine (only the allowed ssh form and `sbatch`).  Prints the job id (one line).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/s3f_syn_submit.sh CODE_DIR BLOCK [INDEXES=0-69] [MEM=4G] [TIME=08:00:00] [NICE=0]
#     INDEXES  the array indexes (0-69 = every scene of the block; a resubmission of one task: its index)
set -euo pipefail
CODE=${1:?code dir}; BLOCK=${2:?A|B}; IDX=${3:-0-69}; MEM=${4:-4G}; TL=${5:-08:00:00}; NICE=${6:-0}
case "$BLOCK" in A|B) ;; *) echo "block must be A or B" >&2; exit 2 ;; esac
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
$SSH bouchet "export CODE=$CODE BLOCK=$BLOCK TASKS=$CODE/results/s3dfit/synth/cluster_tasks_$BLOCK.tsv; sbatch --parsable --export=ALL --array=$IDX --job-name=s3f_syn_$BLOCK --mem=$MEM --time=$TL --nice=$NICE $CODE/scripts/bouchet/s3f_syn.sbatch"
