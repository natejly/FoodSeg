#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=03:00:00
#SBATCH --job-name=fz2_arms
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen2/logs/%x-%j.out
# Arm scorer of the second sealed plate test (CONFIRM2_PREREG 3.7, 8.2 items 3 and 5, 8.3, 8.4; pipeline/eval/c2_arms.py).
# LIMITS (DECISIONS_13 g): one CPU, 8 GB, 3 hours.  MEASURED at full size on development rows, single core: 12 min 53 s and 105 MB for two roots of 285 plates; 8 min 47 s and 97 MB for three roots of 92 plates.
#   The sealed run needs about half an hour and about 200 MB: the time limit is six times and the memory limit forty times that expected need.
# Submitted by the launcher once, with no argument: CODE=.. BASE=.. SEAL=.. sbatch --parsable --dependency=afterany:<ids> $CODE/scripts/bouchet/frz_c2_arms.sbatch
# It starts when every job it waits for has ENDED IN ANY STATE.  Order (DECISIONS_13 a; 8.4: a job that is no cell and ends otherwise than by an infrastructure failure is not re-run): (i) c2_once_take "$BASE/ARMS.ONCE" FIRST OF ALL, so that a job that refused
# cannot be started a second time; from then on every refusal leaves a record that names the check that refused (a REFUSED line in ARMS.ONCE and in arms/arms_job.txt); (ii) $BASE/arms; (iii) the inputs and the gate's record GATE_CHECK.json (PASS, and the seal's
# sha256; if that record is missing the script runs the kit's env-check itself and refuses on a difference); (iv) stage 1 for every
# root (eval.c2_arms layout, identity: it logs status and ids only); (v) c2_stage1_done with the verdict; (vi) only if EVERY root passed stage 1 outright: c2_stage2_take and stage 2 (eval.c2_arms
# score) in the same job; otherwise the job ends with exit 0 (COMPLETED) and prints the second command.  `run` of eval.c2_arms does the same in one process; this script calls its two halves
# (identity, score) so that the marker functions of the kit stand between them.
#   ARMS_STAGE=2 ARMS_RECORD=<written record> [ARMS_REPAIR_RECORD=<repair record json>]: set only by scripts/bouchet/frz_c2_arms_stage2.sh (the second and last command): skips (i), (ii), (iv) and (v), stage 1 again
#   into a new directory if a repair record is given, c2_stage2_take (one stage 2 only: the lock $BASE/ARMS.ONCE.STAGE2), then stage 2.  A job that died between its two markers (verdict all_pass, no STAGE2 line) gets its second command
#   under the re-run rule of 8.4 (frz_c2_arms_stage2.sh: the scheduler's record shows an infrastructure state, the written record quotes the COORDINATION.md entry; it appends a STAGE2_RERUN line, so that c2_stage2_released holds).
# ONE RE-RUN of a stage 2 that died of an infrastructure failure (8.4) happens only after the kit's release (frz_c2_stage2_release.sh: the scheduler's record of the dead job, no table in its log, no summary_arms.json; a partial
#   arms/stage2 is moved aside to arms/stage2.aborted_N, the lock renamed, a STAGE2_RERUN line written into ARMS.ONCE).  The second command then admits it (c2_stage2_released), this job takes the lock again and arms_job.txt quotes the STAGE2_RERUN line.
# HELD JOB (8.2 item 5): the launcher submits this job HELD and a person releases it (frz_c2_arms_release.sh).  The script needs only CODE, BASE, SEAL (and SLURM_JOB_ID), which sbatch captured at submission, and no terminal;
#   arms_job.txt (started=) and the first line of ARMS.ONCE (FIRST <date>) say when the job STARTED, that is after the release; arms_job.txt also quotes the first line of $BASE/ARMS.RELEASED, which the kit's release wrote
#   before it released the job (arms_release=; "none" when the file is not there: recorded, not refused).
# Output below $BASE/arms/: roots.json, stage1/ (identity records), stage2/ (summary_arms.json is the file whose existence means that stage 2 was scored), arms_job.txt (this script's own record).
# Exit codes: 0 stage 1 done and stage 2 done, or stage 1 done and not every root passed (stage 2 is left to the second command); 1 a command of the scorer refused or failed; 2 bad use;
# 3 the marker, the lock or an output directory refused; 4 an input is missing; 5 the gate's record is not PASS (or env-check found a difference).  Test hooks: C2_ARMS_NO_CONDA, C2_ARMS_PYTHON.
# A refusal after the marker was taken is a job that ended otherwise than by an infrastructure failure: it is not re-run, and the arithmetic arms are NOT TESTED if it was the job before stage 2 printed a table (8.4).
# RE-RUN OF A STAGE-1 JOB (8.4: a job that is no cell that dies of an INFRASTRUCTURE failure is re-run under the rule of a cell: the scheduler's record, logged before, at most 2 attempts): started by a person (never by the launcher) with the kit's names
#   ARMS_RERUN=1 ARMS_RERUN_JOB=<id of the dead job> ARMS_RERUN_LOG=<written record>; it is the one way past an existing ARMS.ONCE.  The function rerun_admit below says what it requires (the kit's c2_rerun_gate, the job that the marker names last, no
#   STAGE1_DONE line, no refusal of its own by that job, one lock ARMS.ONCE.RERUN<attempt>) and what it moves aside (arms/stage1, roots.json, the env-check copy, as <name>.aborted_<attempt>, logged, never deleted); stage 1 then starts afresh into a new arms/stage1.
set -uo pipefail
CODE=${CODE:?CODE is not set (the deployed code directory of the sealed commit)}
BASE=${BASE:?BASE is not set (the output base of the launch)}
SEAL=${SEAL:?SEAL is not set (the path of SEAL2.json)}
STAGE=${ARMS_STAGE:-1}
PY=${C2_ARMS_PYTHON:-python}
cd "$CODE" || { echo "REFUSED: cannot enter CODE=$CODE" >&2; exit 4; }
. "$CODE/scripts/bouchet/frz_c2_once.sh" || { echo "REFUSED: cannot source frz_c2_once.sh" >&2; exit 4; }
ONCE="$BASE/ARMS.ONCE"; ARMS="$BASE/arms"; TVB="$(dirname "$BASE")/tv"
PRIOR="$CODE/results/fullplates/thin/prior_table.csv"; FIRST="$CODE/results/confirm/main/summary.json"
HOLD_REL=results/frozen2/hold_families.txt
HOLD="$CODE/$HOLD_REL"
LISTS="$(dirname "$SEAL")/lists"; LIST_NAME=T2     # DECISIONS_10 item 3: the seal's scene list of each root is $LISTS/<root>/$LIST_NAME.txt (T2: the scans the arithmetic arms ran on; T0 would be the stock scans)
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
NOREP=""; GATE_NOTE=""; GATE_TMP=""; MARKED=""; OWN_ARMS=""; CHECK="start"

note() { if [ -d "$ARMS" ]; then echo "$(date -Is) $*" >> "$ARMS/arms_job.txt"; fi; return 0; }
fail() { echo "FAILED: $1" >&2; note "FAILED: $1"; exit "${2:-1}"; }
c2_refuse() {     # replaces the kit's (bash looks a function up when it is called, so the kit's own functions end here too): once the marker is taken a refusal leaves a record that names the check that refused (DECISIONS_13 a)
  local rc=${2:-3} msg=${1//$'\n'/ }
  if [ -n "$MARKED" ]; then
    if [ -s "$ONCE" ]; then echo "REFUSED $(date -Is) job=${SLURM_JOB_ID:-none} stage=$STAGE check=$CHECK exit=$rc: $msg" >> "$ONCE" 2>/dev/null || true; fi
    if [ -n "$OWN_ARMS" ]; then note "REFUSED (check $CHECK, exit $rc): $msg"; fi
  fi
  echo "REFUSED: $1" >&2; exit "$rc"
}
statuses() {      # the status of every root's identity record: root:STATUS,... (pass or fail and the root's name only)
  python3 - "$1" <<'PYEOF'
import glob, json, os, sys
print(",".join(f"{d['root']}:{d['record']['status'].replace(' ', '_')}" for d in (json.load(open(p)) for p in sorted(glob.glob(os.path.join(sys.argv[1], "identity_*.json"))))))
PYEOF
}
check_inputs() {
  CHECK=inputs
  for f in "$PRIOR" "$FIRST" "$HOLD" "$SEAL"; do [ -s "$f" ] || c2_refuse "an input is missing or empty: $f" 4; done
  [ -s "$BASE/main/score/summary.json" ] || c2_refuse "root main has no published scorer output ($BASE/main/score/summary.json): there is nothing to score" 4
  for r in main rep2 rep3 v3b_nom v3b_high; do
    [ -f "$BASE/$r/score/summary.json" ] || continue
    for f in rows_items.csv rows_scenes.csv; do [ -s "$BASE/$r/score/$f" ] || c2_refuse "root $r: $BASE/$r/score/$f is missing" 4; done
    if [ -s "$TVB/$r/rows.csv" ] && [ -s "$TVB/$r/manifest.json" ] && [ -s "$TVB/$r/tv.sha256" ]; then :; else NOREP="${NOREP:+$NOREP,}$r"; fi
  done
}
gate_check() {
  CHECK=gate_record    # the gate job's record, read by the kit's c2_gate_record: PASS (outcome PASS, the seal's sha256, no GATE_CANCELLED) | missing (the gate itself was lost: the kit's env-check is run here and a difference refuses) | FAIL (refuse)
  local f="$BASE/GATE_CHECK.json" want grc out rc
  want=$(sha256sum "$SEAL" | cut -d' ' -f1)
  out=$(c2_gate_record "$BASE" "$want" 2>&1); grc=$?
  case $grc in
    0) GATE_NOTE="PASS (the gate's record $f)";;
    10)
      CHECK=gate_env_check
      GATE_TMP=$(mktemp -d "${TMPDIR:-/tmp}/arms_env.XXXXXX") || c2_refuse "cannot make a scratch directory for env-check" 4
      "$PY" -u -m eval.c2_seal env-check "$SEAL" --workers 8 --out "$GATE_TMP/GATE_ENV_CHECK.json"; rc=$?
      [ $rc -eq 0 ] || c2_refuse "the gate's record $f is missing and env-check, run here instead, exited $rc: the weights or the environment differ, or the check could not be completed" 5
      GATE_NOTE="MISSING: the gate's record $f was not found; env-check was run by the arm scorer itself and passed";;
    *) c2_refuse "the gate's record $f is not PASS for $SEAL (c2_gate_record exit $grc): $(printf '%s' "$out" | tr '\n' ' ')" 5;;
  esac
}

rerun_admit() {      # the ONE way past an existing marker: the re-run of a stage-1 job that died of an INFRASTRUCTURE failure (8.4: a job that is no cell is re-run under the rule of a cell: on the scheduler's record, logged before, at most 2 attempts)
  # The kit's names (frz_c2_once.sh): ARMS_RERUN=1 ARMS_RERUN_JOB=<id of the job that died> ARMS_RERUN_LOG=<the written record: its first line is the header of the COORDINATION.md entry that logged the re-run; that header itself is accepted too, as the kit's RERUN_LOG>.
  # Admitted only if (check names in the REFUSED lines): the marker exists (rerun_marker: a re-run never takes it); ARMS_RERUN_JOB is the job that the marker names last (the first run's, or the last re-run's RERUN_START line) and that job did not end by a refusal of its
  # own (no REFUSED line of it); stage 1 was not finished (rerun_stage1_done: no STAGE1_DONE line); the kit's c2_rerun_gate holds (rerun_gate: a dated record, the scheduler's record of that job shows NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or DEADLINE, fewer than 2 re-runs
  # so far); arms/ holds only what a stage 1 leaves and names the dead job (rerun_arms_directory); one lock per attempt (rerun_lock: of two starts only one).  The dead attempt's stage1/ (the partial identity records), roots.json and the env-check copy are MOVED ASIDE as
  # <name>.aborted_<attempt> (logged in ARMS.ONCE and arms_job.txt, never deleted, never taken over) and stage 1 starts afresh into a new arms/stage1.  ARMS.ONCE gets the kit's RERUN line and this job's RERUN_START line (the job that the next re-run must name).
  local cur e names="" an attempt dead=${ARMS_RERUN_JOB:-} src=${ARMS_RERUN_LOG:-} rlog
  CHECK=rerun_variables
  [ "${ARMS_RERUN:-}" = 1 ] || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB or ARMS_RERUN_LOG is set but ARMS_RERUN is not 1 (it is '${ARMS_RERUN:-}'): a re-run is ARMS_RERUN=1 ARMS_RERUN_JOB=<id of the dead job> ARMS_RERUN_LOG=<the written record>" 2
  [ -n "$dead" ] && [ -n "$src" ] || c2_refuse "a re-run needs ARMS_RERUN_JOB (the id of the job that died) and ARMS_RERUN_LOG (the written record whose first line is the header of the COORDINATION.md entry that logged the re-run)" 2
  CHECK=rerun_marker
  [ -s "$ONCE" ] || c2_refuse "there is no marker $ONCE: the arm scorer was never started, so there is nothing to re-run (a re-run never takes the marker)" 3
  MARKED=1                                                                                                  # from here on a refusal is recorded in the marker
  cur=$(awk '$1 == "FIRST" || $1 == "RERUN_START" { j = ""; for (i = 2; i <= NF; i++) if ($i ~ /^job=/) j = substr($i, 5) } END { print j }' "$ONCE")
  [ "$cur" = "$dead" ] || c2_refuse "job $dead is not the job that the marker names (the job of the first run, or of the last re-run: ${cur:-none}): only that job can be re-run" 3
  if awk -v j="$dead" '$1 == "REFUSED" && $3 == "job=" j { f = 1 } END { exit !f }' "$ONCE"; then c2_refuse "job $dead ended by a refusal of its own (a REFUSED line of $ONCE names it): a job that is no cell and ends otherwise than by an infrastructure failure is not re-run (8.4)" 3; fi
  CHECK=rerun_stage1_done
  ! grep -q '^STAGE1_DONE ' "$ONCE" || c2_refuse "stage 1 was finished ($ONCE has a STAGE1_DONE line): there is no stage 1 to re-run (a stage 2 that died is the second command's, after the kit's release)" 3
  CHECK=rerun_gate
  if [ -f "$src" ]; then rlog=$(head -n 1 "$src" | cut -c1-400); else rlog=$src; fi                          # the first line of the written record (or the header itself)
  c2_rerun_gate "$ONCE" "$dead" "$rlog"                                                                      # the kit's: a dated record, the scheduler's record (sacct) in an infrastructure state, at most 2 attempts; sets TASKS and RECORD
  CHECK=rerun_arms_directory
  attempt=$(( $(grep -c '^RERUN ' "$ONCE") + 1 ))
  if [ -e "$ARMS" ] || [ -L "$ARMS" ]; then
    [ -d "$ARMS" ] && [ ! -L "$ARMS" ] || c2_refuse "$ARMS is not a directory" 3
    while IFS= read -r e; do
      case "$e" in
        arms_job.txt|stage1.aborted_*|roots.json.aborted_*|GATE_ENV_CHECK_BY_ARMS.json.aborted_*) ;;
        stage1|roots.json|GATE_ENV_CHECK_BY_ARMS.json) names="${names:+$names }$e";;
        *) c2_refuse "$ARMS holds $e, which the output of a stage 1 that died does not contain: nothing is taken over and nothing is moved" 3;;
      esac
    done < <(find "$ARMS" -mindepth 1 -maxdepth 1 -printf '%f\n' | LC_ALL=C sort)
    if [ -e "$ARMS/arms_job.txt" ] || [ -n "$names" ]; then
      grep -qx "job=$dead" "$ARMS/arms_job.txt" 2>/dev/null || c2_refuse "$ARMS/arms_job.txt does not name job $dead as the job of a stage 1 that wrote here: it is not the output of the dead job" 3
    fi
    for e in $names; do [ ! -e "$ARMS/$e.aborted_$attempt" ] || c2_refuse "$ARMS/$e.aborted_$attempt exists: nothing is overwritten" 3; done
  fi
  CHECK=rerun_lock
  ( set -o noclobber; echo "$(date -Is) job=${SLURM_JOB_ID:-none} replaces=$dead" > "$ONCE.RERUN$attempt" ) 2>/dev/null || c2_refuse "the re-run lock $ONCE.RERUN$attempt exists: attempt $attempt was started before, and of two starts only one is allowed" 3
  c2_rerun_note "$ONCE" "$dead" "$rlog"                                                                      # the kit's RERUN line: what the kit counts (at most 2)
  an=${names// /,}
  echo "RERUN_START $(date -Is) job=${SLURM_JOB_ID:-none} attempt=$attempt replaces=$dead aside=${an:-none}" >> "$ONCE"      # the job of THIS attempt: the next re-run must name it (the marker names it last)
  if [ -d "$ARMS" ]; then
    for e in $names; do mv -- "$ARMS/$e" "$ARMS/$e.aborted_$attempt" || c2_refuse "cannot move $ARMS/$e aside" 3; done
  else
    mkdir -p -- "$ARMS" || c2_refuse "cannot create $ARMS" 3
  fi
  OWN_ARMS=1
  { echo "job=${SLURM_JOB_ID:-none}"; echo "started=$(date -Is)"; echo "stage=1"; echo "rerun=attempt $attempt after the infrastructure failure of job $dead (8.4); the scheduler's record: $RECORD; the written record: $rlog"; echo "moved_aside=${an:-none}"; echo "moved_aside_as=<name>.aborted_$attempt (nothing is deleted; the new stage 1 writes into a new $ARMS/stage1)"; } >> "$ARMS/arms_job.txt"
}

case "$STAGE" in 1|2) ;; *) c2_refuse "ARMS_STAGE must be 1 or 2, not $STAGE" 2;; esac
if [ "$STAGE" = 1 ] && [ -n "${ARMS_RERUN:-}${ARMS_RERUN_JOB:-}${ARMS_RERUN_LOG:-}" ]; then
  rerun_admit                                                                                            # a re-run of a stage-1 job that died of an infrastructure failure: the only way past an existing marker (see the function)
elif [ "$STAGE" = 1 ]; then
  CHECK=marker
  c2_once_take "$ONCE" "FIRST $(date -Is) job=${SLURM_JOB_ID:-none} code=$CODE" "the arm scorer"          # FIRST OF ALL (DECISIONS_13 a): from here on a refusal is recorded (c2_refuse above) and the job is not run again (8.4)
  MARKED=1
  CHECK=arms_directory
  [ ! -e "$ARMS" ] || c2_refuse "$ARMS exists: it is the output of an earlier launch" 3
  mkdir "$ARMS" || c2_refuse "cannot create $ARMS (it must not exist)" 3
  OWN_ARMS=1
  { echo "job=${SLURM_JOB_ID:-none}"; echo "started=$(date -Is)"; echo "stage=1"; echo "marker=taken before the inputs and the gate's record were checked (DECISIONS_13 a, 8.4)"; } > "$ARMS/arms_job.txt"
else
  MARKED=1; OWN_ARMS=1                                                                                   # stage 2: the marker is the one that stage 1 took
  CHECK=rerun_stage
  [ -z "${ARMS_RERUN:-}${ARMS_RERUN_JOB:-}${ARMS_RERUN_LOG:-}" ] || c2_refuse "ARMS_RERUN, ARMS_RERUN_JOB and ARMS_RERUN_LOG belong to a re-run of stage 1; a stage 2 that died is released by the kit (frz_c2_stage2_release.sh) and started by the second command" 2
fi
if [ -z "${C2_ARMS_NO_CONDA:-}" ]; then module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; fi
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline
check_inputs
gate_check
if [ "$STAGE" = 1 ]; then
  if [ -d "$LISTS" ]; then HAVE_LISTS=1; LISTNOTE="$LISTS ($LIST_NAME.txt of each root)"; else HAVE_LISTS=""; LISTNOTE="none: no directory $LISTS, so the scored scenes are not checked against the seal's lists and the truth columns of the joined rows stay empty"; fi
  RELNOTE="none: $BASE/ARMS.RELEASED is not there (the job was not released by frz_c2_arms_release.sh)"
  if [ -s "$BASE/ARMS.RELEASED" ]; then RELNOTE=$(head -n 1 "$BASE/ARMS.RELEASED" | cut -c1-400); fi     # the kit's release wrote it before it released the held job (8.2 item 5): recorded, not required
  { echo "gate_record=$GATE_NOTE"; echo "roots_without_replay=${NOREP:-none}"; echo "scene_lists=$LISTNOTE"; echo "arms_release=$RELNOTE"; } >> "$ARMS/arms_job.txt"
  if [ -n "$GATE_TMP" ]; then cp "$GATE_TMP/GATE_ENV_CHECK.json" "$ARMS/GATE_ENV_CHECK_BY_ARMS.json"; fi
  "$PY" -u -m eval.c2_arms layout --base "$BASE" --tv-base "$TVB" --out "$ARMS/roots.json" ${NOREP:+--no-replay "$NOREP"} ${HAVE_LISTS:+--lists-dir "$LISTS" --list-name "$LIST_NAME"} || fail "layout of the roots file failed" 1
  "$PY" -u -m eval.c2_arms identity --roots "$ARMS/roots.json" --out "$ARMS/stage1" --seal "$SEAL"
  rc=$?
  case $rc in 0) V=all_pass;; 2) V=not_all_pass;; *) fail "identity (stage 1) exited $rc: it refused or failed" 1;; esac
  ST=$(statuses "$ARMS/stage1")
  if [ "$V" = all_pass ] && [ -z "$ST" ] && [ -s "$ARMS/stage1/NO_REPLAY.json" ]; then V=no_replay; ST="none (no root has a replay: the arithmetic arms are NOT TESTED)"; fi     # DECISIONS_10 item 6: a clean record and exit 0; stage 2 follows in this job and writes the NOT TESTED summary
  CHECK=stage1_done
  c2_stage1_done "$ONCE" "verdict=$V roots=$ST"
  note "stage 1 done: verdict=$V roots=$ST"
  if [ "$V" != all_pass ] && [ "$V" != no_replay ]; then
    echo "stage 1 ended: not every root passed outright ($ST); no arm was computed and nothing of any arm is printed."
    echo "Stage 2 is the second and last command, issued by a person after the optional repair of 3.7 was made or declined in writing:"
    echo "  CODE=$CODE BASE=$BASE SEAL=$SEAL bash $CODE/scripts/bouchet/frz_c2_arms_stage2.sh <path of the written record> [<repair record json>]"
    exit 0
  fi
  CHECK=stage2_lock
  c2_stage2_take "$ONCE" "same job ${SLURM_JOB_ID:-none} $(date -Is)" "the arm scorer"
  IDDIR="$ARMS/stage1"; REPAIR=""
else
  CHECK=stage2_inputs
  RECORD=${ARMS_RECORD:-}
  [ -s "$RECORD" ] || c2_refuse "stage 2 needs the written record of the decision on the optional repair (ARMS_RECORD is not a non-empty file)" 2
  [ -s "$ARMS/roots.json" ] || c2_refuse "no output of stage 1 ($ARMS/roots.json)" 3
  [ ! -e "$ARMS/stage2" ] || c2_refuse "the output of stage 2 ($ARMS/stage2) exists" 3
  note "job ${SLURM_JOB_ID:-none} started (stage 2 by a person's second command)"
  RERUN=""; if c2_stage2_released "$ONCE"; then RERUN=$(grep '^STAGE2_RERUN ' "$ONCE" | tail -n 1); fi     # the kit's release was made: this is the ONE re-run after an infrastructure failure (8.4)
  IDDIR="$ARMS/stage1"; REPAIR=""
  if [ -n "${ARMS_REPAIR_RECORD:-}" ]; then
    [ -s "$ARMS_REPAIR_RECORD" ] || c2_refuse "the repair record $ARMS_REPAIR_RECORD is not a non-empty file" 2
    IDDIR="$ARMS/stage1_after_repair_${SLURM_JOB_ID:-$$}"; REPAIR="$ARMS_REPAIR_RECORD"
    "$PY" -u -m eval.c2_arms identity --roots "$ARMS/roots.json" --out "$IDDIR" --seal "$SEAL" --repair-record "$REPAIR"
    rc=$?
    { [ $rc -eq 0 ] || [ $rc -eq 2 ]; } || fail "identity after the repair exited $rc: it refused or failed" 1
    note "stage 1 again after the repair: exit $rc, roots=$(statuses "$IDDIR")"
  fi
  CHECK=stage2_lock
  c2_stage2_take "$ONCE" "by a person: ${USER:-unknown} $(date -Is) record $RECORD" "the arm scorer"
  [ -z "$RERUN" ] || note "stage 2 RE-RUN after an infrastructure failure (8.4); the release as ARMS.ONCE holds it (the kit's frz_c2_stage2_release.sh, or the second command's own admission of a job that died between its two markers): $RERUN"
fi
note "stage 2 starts (identity records: $IDDIR)"
"$PY" -u -m eval.c2_arms score --roots "$ARMS/roots.json" --identity "$IDDIR" --out "$ARMS/stage2" --prior "$PRIOR" --first-test "$FIRST" --hold-list "$HOLD" --seal "$SEAL" ${REPAIR:+--repair-record "$REPAIR"} ${GATE_TMP:+--deviation "the gate's record was missing: the arm scorer's job made the weights and environment check itself and it passed (8.3)"}
rc=$?
[ $rc -eq 0 ] || fail "score (stage 2) exited $rc" 1
[ -s "$ARMS/stage2/summary_arms.json" ] || fail "stage 2 wrote no summary_arms.json" 1
note "stage 2 done"
exit 0
