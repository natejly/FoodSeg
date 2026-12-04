#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --job-name=rs_scale
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/logs/%x-%j.out
# Scale test of one CPU cell on a pseudo-scan of K x the frames of a real scan (eval.realsession_scaletest; CPU only; same environment as rs_cpu.sbatch: one thread, 2 CPUs, 32 GB).
#   env: CODE SRC_ROOT (a rehearsal root holding dump/<TAG>/<scan>.npz and names8b/<TAG>/<scan>.json; for ARM=FROZEN1 also dumpb/<TAG>/<scan>.npz and a5/<TAG>/names.json)  SRC_SCAN (the scan directory)  TAG (the capture tag of those files)  K  [ARM (CAP | FROZEN1)]
# Result line appended to $S/realready/scaletest/RESULT.log.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SRC_ROOT=${SRC_ROOT:?}; SRC_SCAN=${SRC_SCAN:?}; TAG=${TAG:?}; K=${K:?}; ARM=${ARM:-CAP}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline
OUT=$S/realready/scaletest/x${K}_$SLURM_JOB_ID; export KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
mkdir -p $OUT; cd $CODE/pipeline
SCAN=$(basename $SRC_SCAN)
EXTRA=""; [ "$ARM" = FROZEN1 ] && EXTRA="--dumpb $SRC_ROOT/dumpb/$TAG/$SCAN.npz --a5 $SRC_ROOT/a5/$TAG/names.json"
python -u -m eval.realsession_scaletest build --scan $SRC_SCAN --dump $SRC_ROOT/dump/$TAG/$SCAN.npz --names $SRC_ROOT/names8b/$TAG/$SCAN.json --out $OUT --k $K --cap RS $EXTRA || exit 1
res=$(python -u -m eval.realsession_scaletest run --root $OUT --arm $ARM --cap RS | tail -1)
echo "$(date -Is) job $SLURM_JOB_ID k=$K arm=$ARM src=$SCAN $res" >> $S/realready/scaletest/RESULT.log
echo "$res"
