#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --job-name=rs_cpu
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/logs/%x-%A_%a.out
# Real-session CPU stages (track MAIN/realready; never a GPU).  One array task = one stride of the scan list: task K takes units K, K + NSH, ... of the concatenation of the shard lists
# lists/<cap>.txt (stages that accept several caps) or, for `run` and `m`, which take one capture tag per call, the same units through a per-cap shard offset (so that the work is spread evenly over
# the tasks whatever the shard sizes are).  Calls the frozen runner (eval.frozen_run) and family M (eval.famm_run) exactly as scripts/bouchet/frz_cpu.sbatch and fm_cpu.sbatch do (sealed / family-M
# files, not edited); differences: job name rs_*, nice 2000, status line to $ROOT/STATUS.log.
# A capture tag holds scans of ONE mode: G00, G01, ... guided scans (arms FROZEN1 = frozen pipeline, CAP = shipped pipeline), F00, F01, ... free scans (arms SEG, BASE).  For real scans an arm only
# labels (pipeline, capture): the two arms of a pipeline run the same chain.  Both pipelines are run on every scan, so that amendment A3 can name either as primary after the sealed result.
#   STAGE prep      shipped-namer crops (CPU part of the 8B namer stage)
#         mid       pass A (lift-a: the instance set) and the A5 bundle (frozen pipeline only)
#         run       both pipelines in the AUTOMATIC stage order (poses refined before SAM 3 masks exist), keeping the masks each run used
#         mprep     (one task) the masks-first root: lists, A1 cache, kcal cache copied from the automatic root
#         m         both pipelines in the MASKS-FIRST order (family M: the saved masks given before the refinement; frozen: A1 re-run, same names)
#         tv        the three-volume readout (amendment A3 point 6; eval.realsession_threevol): the FROZEN pipeline only (FROZEN1 on G*, SEG on F* tags), both orders, each cell's volume stage re-run once
#                   with the forced space carving and the plane-closing capture on the cell's own inputs; reads ROOT and M_ROOT, writes only TV_ROOT; never changes a result of the chain
#         collect   (one task) small result files, stage status, stage times and accounting of the chain into $SESSION/fetch for one-stream copying; writes $SESSION/fetch/DONE
#   env: CODE ROOT STAGE CAPS NSH  [M_ROOT]  [TV_ROOT]  [RETRY_ERRORS=1: infrastructure re-run of error cells only, logged beforehand]  [ARMS_G (default FROZEN1,CAP)]  [ARMS_F (default SEG,BASE)]
#        [TV_ARMS_G (default FROZEN1)]  [TV_ARMS_F (default SEG)]  [JOBS (collect: job ids of the chain)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; STAGE=${STAGE:?}; CAPS=${CAPS:?}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}; ARMS_G=${ARMS_G:-FROZEN1,CAP}; ARMS_F=${ARMS_F:-SEG,BASE}
M_ROOT=${M_ROOT:-${ROOT}_m}; TV_ROOT=${TV_ROOT:-${ROOT}_tv}; TV_ARMS_G=${TV_ARMS_G:-FROZEN1}; TV_ARMS_F=${TV_ARMS_F:-SEG}; SESSION=$(dirname "$ROOT")
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline
RETRY=""; [ "${RETRY_ERRORS:-0}" = 1 ] && RETRY="--retry-errors"
rc=0; S0=$(date +%s)
arms_for() { case $1 in G*) echo "$ARMS_G";; F*) echo "$ARMS_F";; *) echo "FROZEN1";; esac; }
tv_arms_for() { case $1 in G*) echo "$TV_ARMS_G";; F*) echo "$TV_ARMS_F";; *) echo "FROZEN1";; esac; }
percap() {   # percap run|m|tv: once per capture tag, with the arms of that tag's mode and the shard that picks every NSH-th unit of the concatenated lists
  local kind=$1 off=0 cap n s arms
  for cap in ${CAPS//,/ }; do
    n=$(grep -c . $ROOT/lists/$cap.txt)
    s=$(( ((K - off) % NSH + NSH) % NSH ))
    arms=$(arms_for $cap)
    if [ "$kind" = run ]; then
      python -u -m eval.frozen_run run --root $ROOT --arms $arms --cap $cap --poses arkit --shard $s --nshards $NSH $RETRY || rc=$?
    elif [ "$kind" = tv ]; then
      python -u -m eval.realsession_threevol run --root $ROOT --m-root $M_ROOT --tv-root $TV_ROOT --arms $(tv_arms_for $cap) --cap $cap --poses arkit --shard $s --nshards $NSH $RETRY || rc=$?
    else
      python -u -m eval.famm_run run --auto-root $ROOT --root $M_ROOT --arms $arms --cap $cap --poses arkit --shard $s --nshards $NSH $RETRY || rc=$?
    fi
    off=$((off + n))
  done
}
case $STAGE in
  prep)  python -u -m eval.frozen_run prep --root $ROOT --caps $CAPS --poses arkit --shard $K --nshards $NSH || rc=$?;;
  mid)   python -u -m eval.frozen_run lift-a --root $ROOT --caps $CAPS --poses arkit --shard $K --nshards $NSH || rc=$?
         python -u -m eval.frozen_run bundle --root $ROOT --caps $CAPS --shard $K --nshards $NSH || rc=$?;;
  run)   percap run;;
  mprep) set -e
         mkdir -p $M_ROOT
         cp -rn $ROOT/lists $M_ROOT/
         [ -d $ROOT/cache ] && cp -rn $ROOT/cache $M_ROOT/
         [ -f $ROOT/kcal_cache.json ] && cp -n $ROOT/kcal_cache.json $M_ROOT/kcal_cache.json
         echo "masks-first root prepared: $M_ROOT"; set +e;;
  m)     export KCAL_FALLBACK_CACHE=$M_ROOT/kcal_cache.json
         percap m;;
  tv)    percap tv;;
  collect)
         python -u -m eval.realsession_remote collect --root $ROOT --m-root $M_ROOT --tv-root $TV_ROOT --out $SESSION/fetch --logs $S/realready/logs --jobs "${JOBS:-}" --caps $CAPS || rc=$?;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
echo "$(date -Is) rs_cpu ${SLURM_JOB_ID:-}_${K} STAGE=$STAGE rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT caps $CAPS" >> $ROOT/STATUS.log
exit $rc
