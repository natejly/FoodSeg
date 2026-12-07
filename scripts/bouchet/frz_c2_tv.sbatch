#!/bin/bash
#SBATCH --job-name=frz_c2_tv
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=05:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen2/logs/%x-%A_%a.out
# The three-volume replay of the CONFIRM-2 command in SEALED MODE (eval.c2_threevol, which verifies the seal first): the three volumes of every kept item of the frozen chain's own cells of one root.  CPU only, no GPU.
# One array task = one stride shard of the cells of the root (KIND=run); one single task collects the rows, the manifest and tv.sha256 (KIND=collect) and then checks the record it wrote (verify-rows).  Single-threaded
# BLAS, the bit-reproducibility condition of the chain.  The chain's root is only READ; every output is below <TV_BASE>/<ROOT_NAME>; the logs hold status, wall time and counts only, no volume.  Submitted by
# scripts/bouchet/frz_c2_tv_submit.sh (which sets the output and job names; this file is the same job script as ptv.sbatch for the development roots, with the sealed entry point).
#   env (set by frz_c2_tv_submit.sh, --export=ALL): CODE (the deployed tree of the sealed commit)  KIND (run | collect)  ROOT_DIR  ROOT_NAME  SEAL (SEAL2.json)  TV_BASE  VARIANT  NSHARD (KIND=run)
#       [RUN_JOB (the run array's job id, KIND=collect)]  [EXTRA (KIND=run: appended to the command, --retry-errors for an INFRASTRUCTURE re-run logged beforehand)]
# Exit code: that of the python command (collect: 0 = a clean pass, or every failure is of the registered kind of amendment A1 and nothing else is wrong (decision A1; the manifest's sealed_mode.exit says which and why not);
# 6 = anything else, the files are written first; 2 = refused; 7 = outputs exist); 9 = the record written by the collector does not verify.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; KIND=${KIND:?}; ROOT_DIR=${ROOT_DIR:?}; ROOT_NAME=${ROOT_NAME:?}; SEAL=${SEAL:?}; TV_BASE=${TV_BASE:?}; VARIANT=${VARIANT:?}
NSHARD=${NSHARD:-1}; IDX=${SLURM_ARRAY_TASK_ID:-0}; RUN_JOB=${RUN_JOB:-}; EXTRA=${EXTRA:-}
test -s "$CODE/COMMIT" || { echo "FATAL: $CODE/COMMIT missing or empty: the code state of a sealed run must be recorded"; exit 2; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline PTV_COMMIT=$(cat "$CODE/COMMIT")
BASE=$(dirname "$ROOT_DIR"); TV=$TV_BASE/$ROOT_NAME; LOGS=$(dirname "$BASE")/logs
mkdir -p "$LOGS"
cd "$CODE/pipeline" || exit 2
ARGS="--seal $SEAL --root $ROOT_DIR --name $ROOT_NAME --base $BASE --tv-base $TV_BASE --variant $VARIANT"
case "$KIND" in
  run)     CMD="python -u -m eval.c2_threevol run $ARGS --shard $IDX --nshards $NSHARD $EXTRA" ;;
  collect) CMD="python -u -m eval.c2_threevol collect $ARGS --job-ids run=$RUN_JOB,collect=${SLURM_JOB_ID:-}" ;;
  *) echo "unknown KIND $KIND"; exit 2 ;;
esac
echo "$(date -Is) c2tv start kind $KIND root $ROOT_NAME task $IDX/$NSHARD host $(hostname) job ${SLURM_JOB_ID:-}_${IDX} code $(cat "$CODE/COMMIT") python $(python -c 'import sys, numpy; print(sys.version.split()[0], "numpy", numpy.__version__)') mem ${SLURM_MEM_PER_NODE:-?}M cpus ${SLURM_CPUS_PER_TASK:-?}"
echo "cmd: $CMD"
S0=$(date +%s)
eval "$CMD"
RC=$?
if [ "$KIND" = collect ] && { [ $RC -eq 0 ] || [ $RC -eq 6 ]; }; then        # the record the collector wrote must verify at once (hashes recomputed from the files on disk)
  python -u -m eval.c2_threevol verify-rows --tv-root "$TV" || RC=9
fi
echo "$(date -Is) c2tv end kind $KIND root $ROOT_NAME task $IDX/$NSHARD job ${SLURM_JOB_ID:-}_${IDX} rc=$RC wall $(( $(date +%s) - S0 ))s" | tee -a "$LOGS/tv_status.log"
exit $RC
