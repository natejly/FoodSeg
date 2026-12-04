#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:30:00
#SBATCH --nice=2000
#SBATCH --job-name=par_dual
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal dual-estimator job (docs/POSE_REALISTIC.md amendment A2 item 3, gate G5): `eval.corrfit_dual_run` (UNCHANGED) on the ORIGINAL scans of T2, T6s and T6 ($ORIG/<arm>/scans/<scene>, read-only,
# 21 plates; $ORIG is the link farm of amendment A5, whose T2 / T6s / T6 entries are links to $S/lowring/arms/<arm>/scans/<scene>; the first run of this job, on its own, was submitted from the first deploy with
# ORIG=$S/lowring/arms, the same directories) with `--paths --poses pipeline --depth pipeline --masks gt`: per item the shipped volume (volume=auto), the forced-carve volume and the plane-closing volume.  One (arm, scene) pair per array task:
# task K -> arm ARMS[K / N], scene line K % N + 1 of SCENES (N = number of scenes); 3 arms x 21 scenes = 63 tasks (--array=0-62%16).  Output $OUT/dual/<arm>/dual_ppipeline_dpipeline_adopted/<scene>.json
# (T0 is the committed results/corrfit_dual/dual_dev_items.csv: not run).  Same account / partition / CPUs / memory / nice / 2 BLAS threads as par_vol.sbatch; no GPU.
# --time: planned task time (stored rung-B seconds of the shipped runs, 2 x on a scene the gate sends to plane closing: the second, volume=carve run keeps the refinement ON) at most 350 s (T6), x 1.25 margin,
# x 3 (section 7: a task that exceeds 3 times its plan is cancelled and logged), rounded up to 00:30:00; the whole job is about 3.2 task-hours (A2 item 8: 3.3, 4.2 with the margin).
# The task then grades gate G5 of ITS (arm, scene) against the published rung-B rows on the PUBLISHED ITEM SET (`eval.par_dual_agg gate --strict`: graded as G2, A1.7 and A3.1; A4 item 1: a job item the published
# rows do not list, T6s s902016 item 3, is listed in the gate record and left out of every table; a published item the job lacks, a missing or an errored result is a STOP), writes the grade to
# $OUT/gates/gates_dual_<arm>_<scene>.json and to its STATUS line (g5=PASS|PASS_ENV_DRIFT|STOP).  A G5 STOP is NOT a failed task (exit 0, A4 item 5): it is recorded, `cluster_wait.sh` would report the whole wait as
# failed for it, and par_gen starts when the dual job has ended whatever its outcome (A4 item 2: afterany); `eval.par_dual_agg agg` withholds the rows of an arm whose G5 stopped.
# `corrfit_dual_run` records a failure in the scene json and goes on: an errored or missing json, or a json without rows for the pair, is a failed task (exit 6; exit 7 if the gate itself crashed or printed no
# grade).  A finished json is kept by a resubmitted task (--retry-errors redoes errored ones).
#   env (export, then --export=ALL): CODE; optional ARMS (T2,T6s,T6), SCENES (default $S/lowring/lists/plates21.txt), ORIG (default $S/par/orig, the link farm built by par_pre), OUT (default $S/par)
#   submit: sbatch --array=0-62%16 --export=ALL scripts/bouchet/par_dual.sbatch      (scripts/bouchet/par_chain.sh submits it after par_pre, or with --dual-job leaves it out)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T2,T6s,T6}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; ORIG=${ORIG:-$S/par/orig}; OUT=${OUT:-$S/par}; K=${SLURM_ARRAY_TASK_ID:-0}
JID=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-}}
NSC=$(awk 'END { print NR }' "$SCENES"); [ "${NSC:-0}" -gt 0 ] || { echo "no scenes in $SCENES"; exit 2; }
case ",$ARMS," in *,T0,*) echo "T0 is not run by the dual job (its dual run is the committed results/corrfit_dual/dual_dev_items.csv): ARMS=$ARMS"; exit 2 ;; esac
IFS=, read -r -a ARML <<< "$ARMS"
AI=$((K / NSC)); SI=$((K % NSC))
[ "$AI" -lt "${#ARML[@]}" ] || { echo "task $K is beyond ${#ARML[@]} arms x $NSC scenes"; exit 2; }
ARM=${ARML[$AI]}
SID=$(awk -v k=$((SI + 1)) 'NR == k { print $1 }' "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $SI of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
SCAN=$ORIG/$ARM/scans/$SID
[ -f "$SCAN/gt.json" ] || { echo "MISSING scan of $ARM: $SCAN"; exit 5; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
DUAL=$OUT/dual; TAGD=dual_ppipeline_dpipeline_adopted
mkdir -p $OUT/lists $DUAL/$ARM $OUT/gates
LIST=$OUT/lists/dual_${ARM}.${SID}.txt
printf '%s\t%s\n' "$ARM" "$SCAN" > "$LIST"
rc=0; S0=$(date +%s)
python -u -m eval.corrfit_dual_run --paths --list "$LIST" --out "$DUAL/$ARM" --poses pipeline --depth pipeline --masks gt --retry-errors < /dev/null || rc=$?
F=$DUAL/$ARM/$TAGD/$SID.json
python -c 'import json, sys; sys.exit(0 if "error" not in json.load(open(sys.argv[1])) else 1)' "$F" < /dev/null 2>/dev/null || { echo "dual run of $ARM $SID failed or is missing"; rc=6; }
G5=none
if [ "$rc" = 0 ]; then
  G5OUT=$(python -u -m eval.par_dual_agg gate --dual-root "$DUAL" --arms "$ARM" --scenes "$SID" --published "$CODE/results/lowring/dev/items.csv" --strict --out "$OUT/gates/gates_dual_${ARM}_${SID}.json" < /dev/null); g5rc=$?
  echo "$G5OUT"
  G5=$(printf '%s\n' "$G5OUT" | awk '/^G5 / { print $2; exit }'); G5=${G5:-unknown}
  case "$g5rc" in
    0|3) [ "$G5" != unknown ] || rc=7 ;;                 # 3 = G5 STOP on the grade: recorded, not a failure of the task; a gate that printed no grade is a crash
    4) echo "no valid dual result for $ARM $SID"; rc=6 ;;  # the strict gate found no rows for the requested pair
    *) rc=7 ;;                                           # the gate itself crashed
  esac
fi
echo "$(date -Is) par_dual job ${SLURM_JOB_NAME:-}/${JID}_${K} arm $ARM scene $SID rc=$rc g5=$G5 wall $(( $(date +%s) - S0 ))s" >> $OUT/STATUS.md
exit $rc
