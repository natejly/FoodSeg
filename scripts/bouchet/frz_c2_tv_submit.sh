#!/bin/bash
# The three-volume replay (eval.c2_threevol, SEALED MODE) of ONE root of the CONFIRM-2 command: an array of NSHARD tasks (one stride shard of the root's FROZEN1 / T2 cells each) after the root's last chain job,
# then ONE collector task after the whole array (afterany: it also reports cells that failed or are missing; it writes rows.csv, manifest.json and tv.sha256).  CPU only.  Runs on the cluster's LOGIN NODE
# (bash and sbatch only: nothing else runs here; python never), as scripts/bouchet/frz_all.sh does.  The name starts with frz_ so that the seal hashes it.
#   bash $CODE/scripts/bouchet/frz_c2_tv_submit.sh <CODE> <ROOT_DIR> <ROOT_NAME> <SEAL2.json> <AFTER_JOBID>
#     CODE        the deployed code dir of the sealed commit (COMMIT file, pipeline/eval/c2_threevol.py, scripts/bouchet/frz_c2_tv.sbatch)
#     ROOT_DIR    the chain's run root, <sealed output base>/<ROOT_NAME> (only read); its lists/T2.txt is the sealed list
#     ROOT_NAME   main | rep2 | rep3 | v3b_nom | v3b_high (the sensor variant of the rows follows from it: v3b_nom and v3b_high are their own, the rest iphone_v2)
#     SEAL2.json  the seal (verified by every job before it touches a scene; META.json is beside it)
#     AFTER_JOBID the job the array waits for (afterany): the root's last chain job; the word `none` for a root whose chain has ended (a rehearsal)
# stdout: ONE line, the collector's job id (the launcher uses it as a dependency); everything else goes to stderr.  DRYRUN=1 prints the two sbatch lines (stdout; the last line is a placeholder collector id) and creates nothing.
# Output below <TV_BASE>/<ROOT_NAME> only (TV_BASE = <dir of the sealed base>/tv unless env TV_BASE says otherwise): the chain's root is only read.  Logs: <dir of the sealed base>/logs (env TV_LOGS).
# ONE RUN PER ROOT: the marker <TV_BASE>/<ROOT_NAME>.ONCE (beside the output root, so that deleting the output root does not free the root) is taken first, then the output root is created here with `mkdir` (both atomic); if either exists
# the script refuses (exit 3) and submits nothing.  There is no force option.  To defeat the rule one has to delete BOTH <TV_BASE>/<ROOT_NAME> and <TV_BASE>/<ROOT_NAME>.ONCE (a deliberate act that the sealing record names).
# An INFRASTRUCTURE re-run (8.4) is the same call with env RERUN=1 RERUN_JOB=<job id of the failed run array> RERUN_LOG='<header of the COORDINATION.md entry that logged it before it started>': frz_c2_once.sh reads the scheduler's record
# of that job (sacct) and the re-run covers ONLY the array tasks that ended in NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or DEADLINE (a FAILED task or an error recorded in a cell is no ground), at most 2 attempts per task; there is no
# --retry-errors: a cell that completed (error cells included) is never replaced.  The collector then refuses to overwrite rows.csv / manifest.json / tv.sha256, so the operator moves the first attempt's three files aside (logged) before it
# runs.  Both logs are kept (the job id is in their names).
# env: NSHARD (array size, default 40: 200 cells, 5 per task)  MEM (12G)  TL (05:00:00)  CPUS (2)  TV_BASE  TV_LOGS  RERUN  DRYRUN
set -euo pipefail
CODE=${1:?CODE}; ROOT_DIR=${2:?ROOT_DIR}; NAME=${3:?ROOT_NAME}; SEAL=${4:?SEAL2.json}; AFTER=${5:?AFTER_JOBID (a job id, or none)}
ROOT_DIR=${ROOT_DIR%/}; CODE=${CODE%/}
NS=${NSHARD:-40}; MEM=${MEM:-12G}; TL=${TL:-05:00:00}; CPUS=${CPUS:-2}; DRYRUN=${DRYRUN:-0}; RERUN=${RERUN:-0}
die() { echo "REFUSED: $*" >&2; exit "${2:-2}"; }
. "$(dirname "$(readlink -f "$0")")/frz_c2_once.sh" 2>/dev/null || die "frz_c2_once.sh is missing beside this script" 2
case "$NAME" in
  main|rep2|rep3) VARIANT=iphone_v2 ;;
  v3b_nom)        VARIANT=v3b_nom ;;
  v3b_high)       VARIANT=v3b_high ;;
  *) die "ROOT_NAME must be main, rep2, rep3, v3b_nom or v3b_high (got '$NAME')" ;;
esac
[ "$(basename "$ROOT_DIR")" = "$NAME" ] || die "ROOT_DIR $ROOT_DIR is not <sealed base>/$NAME"
[[ "$NS" =~ ^[1-9][0-9]*$ ]] || die "NSHARD must be a positive integer (got '$NS')"
[[ "$AFTER" =~ ^[0-9]+$ || "$AFTER" = none ]] || die "AFTER_JOBID must be a job id or none (got '$AFTER')"
[ -s "$CODE/COMMIT" ] || die "$CODE/COMMIT missing or empty: not a deployed code dir"
[ -s "$CODE/pipeline/eval/c2_threevol.py" ] && [ -s "$CODE/scripts/bouchet/frz_c2_tv.sbatch" ] || die "$CODE does not hold eval/c2_threevol.py and scripts/bouchet/frz_c2_tv.sbatch"
[ -s "$ROOT_DIR/lists/T2.txt" ] || die "$ROOT_DIR/lists/T2.txt missing or empty: the chain root of $NAME does not exist (yet)"
[ -s "$SEAL" ] || die "the seal $SEAL does not exist: there is no run without a seal"
BASE=$(dirname "$ROOT_DIR")
TV_BASE=${TV_BASE:-$(dirname "$BASE")/tv}; TV_LOGS=${TV_LOGS:-$(dirname "$BASE")/logs}
TV=$TV_BASE/$NAME; ONCE=$TV_BASE/$NAME.ONCE
COMMIT=$(cat "$CODE/COMMIT")
XRUN=""; ARRAY="0-$((NS - 1))"
if [ "$RERUN" = 1 ]; then
  [ -d "$TV" ] || die "RERUN=1 but $TV does not exist: nothing to re-run" 3
  c2_rerun_gate "$ONCE" "${RERUN_JOB:-}" "${RERUN_LOG:-}"           # sets TASKS and RECORD, or refuses (exit 3): scheduler evidence, a logged decision, at most 2 attempts per task
  ARRAY=$TASKS
else
  [ ! -e "$TV" ] || die "$TV exists: one run per root (a second launch is refused; an infrastructure re-run is RERUN=1 with RERUN_JOB and RERUN_LOG, logged beforehand)" 3
  c2_once_check "$ONCE" "a replay of the root $NAME"
fi
DEPARG=""; [ "$AFTER" != none ] && DEPARG="--dependency=afterany:$AFTER"
COMMON="CODE=$CODE,ROOT_DIR=$ROOT_DIR,ROOT_NAME=$NAME,SEAL=$SEAL,TV_BASE=$TV_BASE,VARIANT=$VARIANT,NSHARD=$NS"
RUN_LINE="sbatch --parsable --export=ALL,$COMMON$XRUN,KIND=run --array=$ARRAY --job-name=frz_c2_tv_run_$NAME --cpus-per-task=$CPUS --mem=$MEM --time=$TL --output=$TV_LOGS/%x-%A_%a.out $DEPARG $CODE/scripts/bouchet/frz_c2_tv.sbatch"
if [ "$DRYRUN" = 1 ]; then
  echo "$RUN_LINE"
  echo "sbatch --parsable --export=ALL,$COMMON,KIND=collect,RUN_JOB=DRYRUN_RUN_$NAME --dependency=afterany:DRYRUN_RUN_$NAME --job-name=frz_c2_tv_col_$NAME --cpus-per-task=1 --mem=4G --time=00:30:00 --output=$TV_LOGS/%x-%A_%a.out $CODE/scripts/bouchet/frz_c2_tv.sbatch"
  echo "DRYRUN_COL_$NAME"
  exit 0
fi
mkdir -p "$TV_BASE" "$TV_LOGS"
if [ "$RERUN" = 1 ]; then
  c2_rerun_note "$ONCE" "$RERUN_JOB" "$RERUN_LOG"
  echo "RERUN $(date -Is) code=$COMMIT job=$RERUN_JOB tasks=$TASKS nshard=$NS after=$AFTER record=${RECORD// /_} log=$RERUN_LOG (no --retry-errors; the collector refuses to overwrite: move the first attempt's rows.csv, manifest.json and tv.sha256 aside, logged)" >> "$TV/SUBMITTED"
else
  c2_once_take "$ONCE" "FIRST $(date -Is) code=$COMMIT seal=$(basename "$SEAL") nshard=$NS after=$AFTER variant=$VARIANT" "a replay of the root $NAME"
  mkdir "$TV" || die "$TV exists: one run per root" 3                     # atomic: of two launches only one gets here
  echo "SUBMITTED $(date -Is) code=$COMMIT seal=$(basename "$SEAL") nshard=$NS after=$AFTER variant=$VARIANT" > "$TV/SUBMITTED"
fi
RUNJ=$($RUN_LINE) || { echo "FATAL: the array was not submitted" >&2; exit 1; }
COLJ=$(sbatch --parsable --export=ALL,$COMMON,KIND=collect,RUN_JOB=$RUNJ --dependency=afterany:$RUNJ --job-name=frz_c2_tv_col_$NAME --cpus-per-task=1 --mem=4G --time=00:30:00 --output=$TV_LOGS/%x-%A_%a.out $CODE/scripts/bouchet/frz_c2_tv.sbatch) \
  || { echo "FATAL: the collector was not submitted: cancelling the array $RUNJ that this call submitted" >&2; scancel "$RUNJ" >&2 || true; exit 1; }
echo "$(date -Is) root=$NAME code=$COMMIT seal=$(basename "$SEAL") nshard=$NS after=$AFTER rerun=$RERUN run=$RUNJ collect=$COLJ" >> "$TV_LOGS/tv_jobs.txt"
echo "root $NAME: run array $RUNJ (0-$((NS - 1))), collector $COLJ" >&2
echo "$COLJ"
