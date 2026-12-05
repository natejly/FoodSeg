#!/bin/bash
# Submit the CPU fit array of track MAIN/s3deasy (docs/S3D_EASY.md 0.10): eval.s3deasy_fit_run as an array of CPU tasks through scripts/bouchet/s3e_cpu.sbatch (partition day, --nice=500, no GPU).
# Run from the repo root on this machine (it only uses the one allowed ssh form and `sbatch`; nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#
#   bash scripts/bouchet/s3e_fit_submit.sh CODE_DIR MODE NTASKS OUTNAME [SAM3D_DIR] [SCENES] [BY] [DEPENDENCY]
#     CODE_DIR    a deployed minimal tree (bash scripts/bouchet/s3e_deploy_fit.sh [COMMIT] prints it), e.g. /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3deasy/fit_xxxxxxxx
#     MODE        fit  = S_raw, S_ext, S_fuse, f, S_mid, S_hid per cell  ->  $S/s3deasy/<OUTNAME>/<celltag>/<scene>.json     (needs SAM3D_DIR with the meshes <view stem>__pm.npz)
#                 oext = the oracle O_ext (amendment A2)                  ->  $S/s3deasy/<OUTNAME>/<celltag>/<scene>.json     (no meshes)
#     NTASKS      array size (the cells of one (scene, mask source) go to one task: 92 groups for the 46 DEV scenes, so 92 tasks, one group each, about 15 to 20 minutes: a cell takes 2 to 3.3 minutes and at most 3.9 GB in the dry run)
#     OUTNAME     directory under $S/s3deasy for the outputs (fits, oext, fits_dry, ...); the per-mesh volume cache is $S/s3deasy/meshvol (shared by every task and mode; keyed by the content of the mesh)
#     SAM3D_DIR   fit mode: the directory of the SAM 3D meshes (default $S/s3deasy/sam3d_out; the stage-1 smoke meshes are $S/s3deasy/smoke_out)
#     SCENES      comma list of scenes (default: all 46 DEV scenes of results/s3deasy/inputs/gt_list.tsv)
#     BY          group (default) or cell
#     DEPENDENCY  optional sbatch --dependency string (e.g. afterok:35823293)
# Inputs read: $S/s3deasy/{views,stock} and the cells file results/s3deasy/inputs/cells_stock_T0.tsv of the deployed tree.  Prints the job id (one line).
set -euo pipefail
CODE=${1:?code dir}; MODE=${2:?fit|oext}; NT=${3:?array size}; OUT=${4:?output name}; SAM3D=${5:-}; SCENES=${6:-}; BY=${7:-group}; DEP=${8:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
[ "$MODE" = fit ] && SAM3D=${SAM3D:-$S/s3deasy/sam3d_out}
ARGS="--mode $MODE --cells $CODE/results/s3deasy/inputs/cells_stock_T0.tsv --stock $S/s3deasy/stock --views $S/s3deasy/views --out $S/s3deasy/$OUT --by $BY"
[ "$MODE" = fit ] && ARGS="$ARGS --sam3d $SAM3D --cache $S/s3deasy/meshvol"
[ -n "$SCENES" ] && ARGS="$ARGS --scenes $SCENES"
DEPARG=""
[ -n "$DEP" ] && DEPARG="--dependency=$DEP"
# \$SLURM_ARRAY_TASK_ID / \$SLURM_ARRAY_TASK_COUNT stay literal here and are expanded by the job (the sbatch wrapper evals $CMD); variables are exported, then --export=ALL (comma lists truncate in --export=a=b,...)
$SSH bouchet "export CODE=$CODE; export CMD='python -u -m eval.s3deasy_fit_run $ARGS --shard \$SLURM_ARRAY_TASK_ID/\$SLURM_ARRAY_TASK_COUNT'; sbatch --parsable --export=ALL --array=0-$((NT - 1)) --job-name=s3e_$MODE --mem=16G $DEPARG $CODE/scripts/bouchet/s3e_cpu.sbatch"
