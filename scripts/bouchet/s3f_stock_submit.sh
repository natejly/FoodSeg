#!/bin/bash
# Submit the T6 stock captures of track MAIN/s3dfit (docs/S3D_FIT.md 0.12 (e)): `eval.s3deasy_stock` (unchanged, --split DEV) on the 184 cells of results/s3dfit/inputs/cells_stock_T6.tsv (the 46 DEV scenes x {ip, v3b} x
# {B, NP}, GT masks, stock knobs, capture T6 = 64 frames of complete coverage) as an array of CPU tasks through scripts/bouchet/s3f_cpu.sbatch (partition day, --nice=500, no GPU), outputs under $S/s3dfit/stock.
# Run from the repo root (only the one allowed ssh form and `sbatch`; nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/s3f_stock_submit.sh CODE_DIR [NTASKS] [DEPENDENCY]        prints the job id
set -euo pipefail
CODE=${1:?code dir}; NT=${2:-46}; DEP=${3:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
$SSH bouchet "export CODE=$CODE; export CMD='python -u -m eval.s3deasy_stock --split DEV --cells $CODE/results/s3dfit/inputs/cells_stock_T6.tsv --knobs $CODE/results/voldial/round1/inputs/knobs.json --out $S/s3dfit/stock --shard \$SLURM_ARRAY_TASK_ID/\$SLURM_ARRAY_TASK_COUNT'; sbatch --parsable --export=ALL --array=0-$((NT - 1)) --job-name=s3f_stk --mem=16G $DEPARG $CODE/scripts/bouchet/s3f_cpu.sbatch"
