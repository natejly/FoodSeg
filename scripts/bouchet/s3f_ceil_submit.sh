#!/bin/bash
# Submit the CPU array of stage 1a of track MAIN/s3dfit (docs/S3D_FIT.md 0.12): eval.s3dfit_ceil_run as an array of CPU tasks through scripts/bouchet/s3f_cpu.sbatch (partition day, --nice=500, no GPU).
# Run from the repo root on this machine (only the one allowed ssh form and `sbatch`; nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#
#   bash scripts/bouchet/s3f_ceil_submit.sh CODE_DIR MODE NTASKS OUTNAME [SCENES] [DEPENDENCY]
#     MODE     ceil  = the oracle alignment of the SAM 3D meshes and the compositions per cell, the extent diagnostics at T0 (the 276 cells of the 46 DEV scenes; one task takes whole (scene, mask source) groups:
#                      92 groups)     -> $S/s3dfit/<OUTNAME>/{align,cells}/...   reads $S/s3deasy/{stock,views,sam3d_out} read-only
#              diag6 = the extent diagnostics of the T6 stock captures (184 cells) -> $S/s3dfit/<OUTNAME>/diag/...   reads $S/s3dfit/stock
#     SCENES   comma list of scenes (default: all 46 DEV scenes of the cells file)
#     DEPENDENCY  optional sbatch --dependency string (e.g. afterok:35948745)
# The per-mesh solid cache is $S/s3dfit/solidcache (shared by every task; keyed by the content of the mesh).  Prints the job id (one line).
set -euo pipefail
CODE=${1:?code dir}; MODE=${2:?ceil|diag6}; NT=${3:?array size}; OUT=${4:?output name}; SCENES=${5:-}; DEP=${6:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
case "$MODE" in
  ceil)  ARGS="ceil --cells $CODE/results/s3deasy/inputs/cells_stock_T0.tsv --stock $S/s3deasy/stock --views $S/s3deasy/views --sam3d $S/s3deasy/sam3d_out --out $S/s3dfit/$OUT --cache $S/s3dfit/solidcache" ;;
  diag6) ARGS="diag --cells $CODE/results/s3dfit/inputs/cells_stock_T6.tsv --stock $S/s3dfit/stock --out $S/s3dfit/$OUT" ;;
  *) echo "mode must be ceil or diag6" >&2; exit 2 ;;
esac
[ -n "$SCENES" ] && ARGS="$ARGS --scenes $SCENES"
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
# \$SLURM_ARRAY_TASK_ID / \$SLURM_ARRAY_TASK_COUNT stay literal here and are expanded by the job (the sbatch wrapper evals $CMD); variables are exported, then --export=ALL (comma lists truncate in --export=a=b,...)
$SSH bouchet "export CODE=$CODE; export CMD='python -u -m eval.s3dfit_ceil_run $ARGS --shard \$SLURM_ARRAY_TASK_ID/\$SLURM_ARRAY_TASK_COUNT'; sbatch --parsable --export=ALL --array=0-$((NT - 1)) --job-name=s3f_$MODE --mem=16G $DEPARG $CODE/scripts/bouchet/s3f_cpu.sbatch"
