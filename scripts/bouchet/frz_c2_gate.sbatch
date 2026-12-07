#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --signal=B:USR1@300
#SBATCH --job-name=fz2_gate
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen2/logs/%x-%j.out
# CONFIRM-2 GATE JOB (pre-registration 8.3, planner's decision A of 2026-12-07).  The launcher submits it HELD, the first job of every root waits for it (afterany) and the launcher releases it after the LAST submission
# (LAUNCH.json is written before).  When it runs it makes ONE comparison for all roots: the weights and the environment of this node against the record hashed in SEAL2.json
#     python -m eval.c2_seal env-check SEAL2.json    (re-hash of the weight files that ENV_RECORD.json names, pip freeze, Python version; python on a compute node; about 28 GB are read)
# PASS (exit 0): nothing is cancelled and the dependents start.  ANYTHING ELSE (a difference, a missing or unusable record, a seal without a record, python failing, a signal or the time-out warning, any error of this script)
# cancels the WHOLE launch before any root has started: every job that waits behind this one, directly or through others (found from the scheduler's dependency field, so a job that the launcher never listed is
# found too, e.g. a replay array), and every job of LAUNCH.json, except this job and the marker job (which then writes RUN_DONE with every job cancelled).  The cancellation is checked in the queue; a job that will not
# go is held.  Records in BASE: GATE_CHECK.json (outcome, exit code, reason, cancelled and uncancelled ids; written in every case), GATE_ENV_CHECK.json (what env-check compared: files, bytes, seconds, packages, Python, the
# differences), GATE_CANCELLED (only when the launch was cancelled; the launcher's RELAUNCH=1 asks for it).
# Exit codes: 0 pass; 5 a difference or an unusable record (launch cancelled); 6 the check could not be completed (launch cancelled); 7 the cancellation could not be verified (the jobs that remained are held).
#   env: CODE BASE SEAL (the launcher sets them)    test hooks: C2_GATE_NO_CONDA=1 (no module / activate)  C2_GATE_PYTHON  C2_GATE_MODULE_DIR (the directory that holds the package eval)  C2_FREEZE_CMD  C2_GATE_SLEEP
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?CODE}; SEAL=${SEAL:?SEAL}; BASE=${BASE:?BASE}
ME=${SLURM_JOB_ID:-0}; NAME=${SLURM_JOB_NAME:-fz2_gate}; PFX=${NAME%_gate}; U=${USER:-$(id -un)}
STARTED=$(date -Is); PASS=0; RC=-1; CH=""; ALL=""; UNC=""; REASON="the gate job ended before its check finished"

esc() { printf '%s' "$1" | tr '\n\t' '  ' | sed 's/\\/\\\\/g; s/"/\\"/g'; }
# every job of the user that waits (dependency field of squeue) for the seed or for a job already found, repeated until nothing is added; the jobs named $2 are not listed (they are never cancelled here)
dependents_of() {
  squeue -h -u "$U" -o '%i|%j|%T|%E' 2>/dev/null | awk -F'|' -v seed="$1" -v keep="$2" '
    { split($1, a, "_"); id[NR] = a[1]; nm[NR] = $2; dep[NR] = $4 }
    END { found[seed] = 1; changed = 1
          while (changed) { changed = 0
            for (i = 1; i <= NR; i++) { if (id[i] in found) continue
              n = split(dep[i], t, /[^0-9]+/)
              for (j = 1; j <= n; j++) if (t[j] != "" && (t[j] in found)) { found[id[i]] = 1; changed = 1; break } } }
          for (i = 1; i <= NR; i++) if ((id[i] in found) && id[i] != seed && nm[i] != keep) print id[i] }'
}
still_queued() {
  squeue -h -u "$U" -o '%i|%T' 2>/dev/null | awk -F'|' -v s=" $ALL " '{ split($1, a, "_"); if (index(s, " " a[1] " ") && $2 !~ /^(CANCELLED|COMPLETING|COMPLETED|FAILED|TIMEOUT)/) print a[1] }' | sort -u | tr '\n' ' '
}
write_record() {      # OUTCOME EXITCODE
  { printf '{\n "outcome": "%s",\n "rc": %s,\n "gate_job": "%s",\n "host": "%s",\n "started": "%s",\n "ended": "%s",\n' "$1" "$2" "$ME" "$(hostname 2>/dev/null)" "$STARTED" "$(date -Is)"
    printf ' "seal": "%s",\n "seal_sha256": "%s",\n "env_check_record": "%s",\n "reason": "%s",\n "cancelled": "%s",\n "uncancelled": "%s"\n}\n' "$(esc "$SEAL")" "$(sha256sum "$SEAL" 2>/dev/null | cut -d' ' -f1)" "$(esc "$BASE/GATE_ENV_CHECK.json")" "$(esc "$REASON")" "$(echo $ALL)" "$(echo $UNC)"
  } > "$BASE/GATE_CHECK.json" 2>/dev/null
}
cancel_launch() {
  local ids marker closure left i
  ids=$(sed -n 's/.*"all_jobs": "\([^"]*\)".*/\1/p' "$BASE/LAUNCH.json" 2>/dev/null | head -n 1)
  marker=$(sed -n 's/.*"marker": "\([0-9]*\)".*/\1/p' "$BASE/LAUNCH.json" 2>/dev/null | head -n 1)
  closure=$(dependents_of "$ME" "${PFX}_done" | tr '\n' ' ')
  ALL=$(echo "$ids $closure" | tr ' ' '\n' | grep -E '^[0-9]+$' | grep -vx "$ME" | grep -vx "${marker:-0}" | sort -u | tr '\n' ' ')
  if [ -n "${ALL// /}" ]; then scancel $ALL 2>/dev/null; fi
  for i in 1 2 3; do
    left=$(still_queued); [ -n "${left// /}" ] || break
    scancel $left 2>/dev/null; sleep "${C2_GATE_SLEEP:-5}"
  done
  UNC=$(still_queued)
  if [ -n "${UNC// /}" ]; then scontrol hold $UNC 2>/dev/null; fi
}
finish() {
  local rc=$1 final
  trap - EXIT TERM INT HUP USR1
  [ -z "$CH" ] || kill "$CH" 2>/dev/null
  [ "$RC" != -1 ] || RC=$rc
  if [ "$PASS" = 1 ]; then
    REASON="the weights and the environment match the record hashed in SEAL2.json"
    write_record PASS 0
    echo "GATE CHECK PASS: $REASON (record $BASE/GATE_CHECK.json); nothing is cancelled and the roots start"
    exit 0
  fi
  case $RC in
    5) final=5; REASON="the weights or the environment differ from the sealed record, or the record is missing or unusable (env-check exit 5)";;
    *) final=6; REASON="the check could not be completed (exit $RC): a signal, the time-out warning or an error of the check or of this script";;
  esac
  cancel_launch
  if [ -n "${UNC// /}" ]; then final=7; REASON="$REASON; AND these jobs could not be cancelled and were held: $(echo $UNC)"; fi
  write_record FAIL "$final"
  ( set -o noclobber; echo "$(date -Is) gate job $ME cancelled the launch: $REASON" > "$BASE/GATE_CANCELLED" ) 2>/dev/null || true
  echo "GATE CHECK FAIL (exit $final): $REASON"
  echo "cancelled: ${ALL:-none}"
  echo "the launch is cancelled before any root started: nothing ran on a scan; the cause is in $BASE/GATE_CHECK.json and $BASE/GATE_ENV_CHECK.json; the launcher may be issued once more (RELAUNCH=1, logged) after the cause outside the sealed files is removed"
  exit "$final"
}
trap 'finish $?' EXIT
trap 'exit 143' TERM INT HUP USR1

if [ -z "${C2_GATE_NO_CONDA:-}" ]; then module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; fi
export PYTHONPATH=$CODE:${C2_GATE_MODULE_DIR:-$CODE/pipeline}
cd "$CODE" || exit 1
PY=${C2_GATE_PYTHON:-python}
FZ=(); [ -z "${C2_FREEZE_CMD:-}" ] || FZ=(--freeze-cmd "$C2_FREEZE_CMD")
echo "$(date -Is) gate job $ME: the weights and the environment against the record of $SEAL ($("$PY" -V 2>&1))"
"$PY" -u -m eval.c2_seal env-check "$SEAL" --workers 8 --out "$BASE/GATE_ENV_CHECK.json" --require-env thesis --require-env vlm ${FZ[@]+"${FZ[@]}"} &
CH=$!
wait "$CH"; RC=$?; CH=""
if [ "$RC" = 0 ]; then PASS=1; fi
exit "$RC"
