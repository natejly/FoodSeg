#!/bin/bash
# Submit the CPU jobs of the TEST fits of track MAIN/s3deasy (docs/S3D_EASY.md A3.w, A4.w): the TEST copy of scripts/bouchet/s3e_fit_submit.sh, with the TEST paths ($S/s3deasy/test/...), through scripts/bouchet/s3e_cpu.sbatch
# (partition day, --nice=500, no GPU).  Run from the repo root on this machine (it only uses the one allowed ssh form and `sbatch`; nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#
#   bash scripts/bouchet/s3e_fit_test_submit.sh CODE_DIR WHICH [DEPENDENCY]
#     CODE_DIR  a minimal tree deployed by scripts/bouchet/s3e_deploy_fit.sh <commit> (pipeline, scripts, results/s3deasy: it holds neither results/voldial nor the first event's files)
#     WHICH     identity = ONE job s3e_tid: tools.s3e_test_identity extract (the pipeline's own item volumes of the 112 stock captures; no truth) -> $T/identity_extract.json
#               fit      = array 0-55 s3e_tfit: eval.s3deasy_fit_run --mode fit --split TEST --freeze CODE/results/s3deasy/frozen_s3d.json, one task per (scene, mask source) group (56 groups of 2 cells) -> $T/fits/<celltag>/<scene>.json
#     DEPENDENCY  optional sbatch --dependency string
# T = $S/s3deasy/test (views, stock captures, SAM 3D meshes of the TEST batch); the per-mesh volume cache of the TEST fits is $T/meshvol.  Prints the job id (one line).
set -euo pipefail
CODE=${1:?code dir}; WHICH=${2:?identity|fit}; DEP=${3:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
T=$S/s3deasy/test; IN=$CODE/results/s3deasy/test_inputs
DEPARG=""
[ -n "$DEP" ] && DEPARG="--dependency=$DEP"
case "$WHICH" in
  identity)
    CMD="python -u -m tools.s3e_test_identity extract --cells $IN/cells_stock_T0_test.tsv --stock $T/stock --views $T/views --out $T/identity_extract.json"
    $SSH bouchet "export CODE=$CODE; export CMD='$CMD'; sbatch --parsable --export=ALL --job-name=s3e_tid --mem=4G $DEPARG $CODE/scripts/bouchet/s3e_cpu.sbatch" ;;
  fit)
    ARGS="--mode fit --split TEST --freeze $CODE/results/s3deasy/frozen_s3d.json --cells $IN/cells_stock_T0_test.tsv --stock $T/stock --views $T/views --sam3d $T/sam3d_out --out $T/fits --by group --cache $T/meshvol"
    # \$SLURM_ARRAY_TASK_ID / \$SLURM_ARRAY_TASK_COUNT stay literal here and are expanded by the job (the sbatch wrapper evals $CMD); variables are exported, then --export=ALL (comma lists truncate in --export=a=b,...)
    $SSH bouchet "export CODE=$CODE; export CMD='python -u -m eval.s3deasy_fit_run $ARGS --shard \$SLURM_ARRAY_TASK_ID/\$SLURM_ARRAY_TASK_COUNT'; sbatch --parsable --export=ALL --array=0-55 --job-name=s3e_tfit --mem=16G $DEPARG $CODE/scripts/bouchet/s3e_cpu.sbatch" ;;
  *) echo "WHICH must be identity or fit" >&2; exit 2 ;;
esac
