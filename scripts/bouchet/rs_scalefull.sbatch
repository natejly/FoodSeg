#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --job-name=rs_scalefull
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/logs/%x-%j.out
# Scale test of the WHOLE CPU chain of a scan (prep, pass A, bundle, both pipelines in the automatic order, both in the masks-first order) on a pseudo-scan of K x the frames of a real scan
# (eval.realsession_scaletest build; CPU only; the SAM 3 dump, the pass-B dump and the A5 names of the source scan are repeated; one thread, as rs_cpu.sbatch).  Wall seconds and peak RSS per stage.
#   env: CODE SRC_ROOT (a rehearsal root with dump/dumpb/names8b/a5 of the scan)  SRC_SCAN  TAG  K
# One line per stage appended to $S/realready/scaletest/FULL.log.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SRC_ROOT=${SRC_ROOT:?}; SRC_SCAN=${SRC_SCAN:?}; TAG=${TAG:?}; K=${K:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline
OUT=$S/realready/scaletest/full_x${K}_$SLURM_JOB_ID; OUTM=${OUT}_m; export KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
mkdir -p $OUT; cd $CODE/pipeline
SCAN=$(basename $SRC_SCAN)
python -u -m eval.realsession_scaletest build --scan $SRC_SCAN --dump $SRC_ROOT/dump/$TAG/$SCAN.npz --names $SRC_ROOT/names8b/$TAG/$SCAN.json --out $OUT --k $K --cap RS \
  --dumpb $SRC_ROOT/dumpb/$TAG/$SCAN.npz --a5 $SRC_ROOT/a5/$TAG/names.json || exit 1
T() { local label=$1; shift; local r; r=$(python -u -m eval.realsession_scaletest time -- "$@" | tail -1); echo "$(date -Is) job $SLURM_JOB_ID k=$K stage=$label $r" >> $S/realready/scaletest/FULL.log; echo "$label $r"; }
T prep      eval.frozen_run prep --root $OUT --caps RS --poses arkit
T lift-a    eval.frozen_run lift-a --root $OUT --caps RS --poses arkit
T bundle    eval.frozen_run bundle --root $OUT --caps RS
T run_auto  eval.frozen_run run --root $OUT --arms FROZEN1,CAP --cap RS --poses arkit
mkdir -p $OUTM; cp -rn $OUT/lists $OUTM/; [ -d $OUT/cache ] && cp -rn $OUT/cache $OUTM/; export KCAL_FALLBACK_CACHE=$OUTM/kcal_cache.json
T run_m     eval.famm_run run --auto-root $OUT --root $OUTM --arms FROZEN1,CAP --cap RS --poses arkit
