#!/bin/bash
#SBATCH --job-name=ptv_run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=05:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/fullplates/logs/%x-%A_%a.out
# Full-plates stage 2 (eval.plates_threevol): the three volumes of every kept item of the chain's own cells.  CPU only, no GPU.  One array task = one stride shard of the cells of a root (KIND=run);
# one single task collects the rows and the manifest (KIND=collect).  Single-threaded BLAS, the bit-reproducibility condition of the chain.  The chain's root is only READ; every output is below
# $S/fullplates/tv/<TAG> (cells, work folders, rows.csv, manifest.json); the logs hold status, wall time and counts only, no volume.
#   env (set by ptv_submit.sh, --export=ALL): CODE (a tree deployed by ptv_deploy.sh)  KIND (run | collect)  TAG (smoke_val | val | s1_main | s1_v3b)  ROOT (the chain's run root)  SCENES (scene list file)
#       NSHARD (array size, KIND=run)  VARIANT (sensor variant, KIND=collect)  [ARM FROZEN1] [CAP T2] [POSES arkit] [RUN_JOB (the run array's job id, KIND=collect)]
#       [EXTRA (KIND=run: appended to the command, e.g. --retry-errors for an INFRASTRUCTURE re-run that was logged beforehand)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; KIND=${KIND:?}; TAG=${TAG:?}; ROOT=${ROOT:?}; SCENES=${SCENES:?}
ARM=${ARM:-FROZEN1}; CAP=${CAP:-T2}; POSES=${POSES:-arkit}; NSHARD=${NSHARD:-1}; VARIANT=${VARIANT:-}; IDX=${SLURM_ARRAY_TASK_ID:-0}; RUN_JOB=${RUN_JOB:-}; EXTRA=${EXTRA:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline PTV_COMMIT=$(cat $CODE/COMMIT)
TV=$S/fullplates/tv/$TAG
mkdir -p $TV $S/fullplates/logs
cd $CODE/pipeline || exit 2
case "$KIND" in
  run)     CMD="python -u -m eval.plates_threevol run --root $ROOT --arm $ARM --cap $CAP --tv-root $TV --scenes $SCENES --poses $POSES --shard $IDX --nshards $NSHARD $EXTRA" ;;
  collect) python -u -m eval.frozen_config verify $CODE/results/confirm/sealed/SEAL.json > $TV/seal_verify.txt 2>&1      # the code that replays is the sealed chain's code (information; its last line goes into the manifest)
           CMD="python -u -m eval.plates_threevol collect --root $ROOT --arm $ARM --cap $CAP --tv-root $TV --scenes $SCENES --tag $TAG --variant $VARIANT --rows $TV/rows.csv --manifest $TV/manifest.json --job-ids run=$RUN_JOB,collect=${SLURM_JOB_ID:-} --seal-verify $TV/seal_verify.txt" ;;
  *) echo "unknown KIND $KIND"; exit 2 ;;
esac
echo "$(date -Is) ptv start kind $KIND tag $TAG task $IDX/$NSHARD host $(hostname) job ${SLURM_JOB_ID:-}_${IDX} code $(cat $CODE/COMMIT) python $(python -c 'import sys, numpy; print(sys.version.split()[0], "numpy", numpy.__version__)') mem ${SLURM_MEM_PER_NODE:-?}M cpus ${SLURM_CPUS_PER_TASK:-?}"
echo "cmd: $CMD"
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) ptv end kind $KIND tag $TAG task $IDX/$NSHARD job ${SLURM_JOB_ID:-}_${IDX} rc=$RC wall $(( $(date +%s) - S0 ))s" | tee -a $S/fullplates/STATUS.log
exit $RC
