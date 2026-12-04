#!/bin/bash
#SBATCH --job-name=ng2_valstart
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=11:00:00
#SBATCH --requeue
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# Unattended start of the nightgen2 VALIDATION plate scenes (target 100 accepted, train stays 0) once the sealed CONFIRM low-ring renders are done.
# CPU only, 1 core.  Does nothing but: wait -> (targets + start of ng2_ctl.sh) -> log.  Docs: docs/POOL_WIDENING.md section 10.
#   submit:   sbatch --export=ALL scripts/bouchet/ng2_valstart.sbatch        (VS_DRY=1 VS_TRIGGER_NOW=1 bash ng2_valstart.sbatch: log the decisions, change nothing, own log / state)
#   trigger:  $S/confirmcap/ctl/DONE exists (written by ccap_ctl when the T2 renders / QA / lists are done)  OR  cluster time >= 2026-12-04 08:35 EST (07:35 CST).
#   then:     (1) wait until NO ng2_gen / ng2_fin job is queued or running (the CONFIRM chain has ended by itself; a stale finisher link would
#                 re-write sets_done with its OLD targets and its final step runs `scancel -n ng2_gen`, which would kill a restarted array),
#             (2) refuse when $ND/STOP exists, (3) park retry todo files of sets other than val (next_sid takes retries before the queue and does not look
#                 at sets_done: a left-over CONFIRM retry would add a CONFIRM scene after the freeze),
#             (4) bash ng2_ctl.sh targets <min(300, accepted CONFIRM plate scenes)> 100 0   (CONFIRM is closed, never re-opened; train 0 = not generated),
#             (5) bash ng2_ctl.sh start   (submits one ng2_gen array + one ng2_fin only when none is queued; it is the documented resume command with train 0).
#   idempotent: state dir $S/poolwide/ng2_valstart.state (lock dir + `done` marker); a second instance waits for / sees the first and does nothing.
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; ND=${VS_ND:-$S/nightgen2}; CTL=${VS_CTL:-$S/confirmcap/ctl}      # the VS_* variables (VS_ND VS_CTL VS_CC VS_GEN_NAME VS_FIN_NAME VS_CTL_JOB VS_LOG VS_MK VS_DRY VS_TRIGGER_NOW) exist only for the sandbox test
CC=${VS_CC:-$S/poolwide/code_pw8/scripts/bouchet/ng2_ctl.sh}; GEN_NAME=${VS_GEN_NAME:-ng2_gen}; FIN_NAME=${VS_FIN_NAME:-ng2_fin}
DRY=${VS_DRY:-0}; CTL_JOB=${VS_CTL_JOB:-ccap_ctl}
if [ "$DRY" = 1 ]; then LOG=${VS_LOG:-$S/poolwide/ng2_valstart_dry.log}; MK=${VS_MK:-$S/poolwide/ng2_valstart_dry.state}; else LOG=${VS_LOG:-$S/poolwide/ng2_valstart.log}; MK=${VS_MK:-$S/poolwide/ng2_valstart.state}; fi
MYJOB=${SLURM_JOB_ID:-$$}
for v in $(compgen -e | grep -E '^(SLURM_|SBATCH_)'); do unset "$v"; done      # the jobs submitted from this job must not inherit its allocation variables (ng2_ctl.sh uses sbatch --export=ALL)
export USER=${USER:-$(id -un)}
est() { TZ=America/New_York date "$@"; }; cst() { TZ=America/Chicago date "$@"; }
log() { printf '%s EST / %s CST [valstart j%s] %s\n' "$(est '+%F %T')" "$(cst '+%T')" "$MYJOB" "$*" >> $LOG; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; else "$@"; fi; }
mkdir -p $MK $S/poolwide/logs
T_TRIG=$(date -d '2026-12-04 08:35 -0500' +%s)
T_END=$(( $(date +%s) + 11*3600 - 900 ))          # leave before the 11 h limit
cleanup() { [ "${HAVE_LOCK:-0}" = 1 ] && [ ! -e $MK/done ] && rm -rf $MK/lock; }
trap cleanup EXIT; trap 'exit 143' TERM

log "start (DRY=$DRY): trigger = $CTL/DONE exists OR time >= $(est -d @$T_TRIG '+%F %T') EST ($(cst -d @$T_TRIG '+%F %T') CST); own wall limit $(est -d @$T_END '+%T') EST"
[ -e $MK/done ] && { log "already done ($(cat $MK/done)): nothing to do"; exit 0; }

# ---- 1. wait for the trigger
LASTHB=0
while :; do
  now=$(date +%s)
  if [ "${VS_TRIGGER_NOW:-0}" = 1 ]; then reason="VS_TRIGGER_NOW (test)"; break; fi
  if [ -e $CTL/DONE ]; then reason="confirmcap DONE file present: $(head -c 240 $CTL/DONE | tr '\n' ' ')"; break; fi
  if [ $now -ge $T_TRIG ]; then reason="time reached 2026-12-04 08:35 EST"; break; fi
  if [ $now -ge $T_END ]; then log "own wall time over before the trigger: NOTHING done"; exit 0; fi
  if [ $((now - LASTHB)) -ge 3600 ]; then LASTHB=$now; log "waiting (no DONE file, before the time trigger)"; fi
  [ -e $MK/done ] && { log "another instance finished: nothing to do"; exit 0; }
  sleep 60
done
log "TRIGGER: $reason"

# ---- 2. the controller of the confirmcap chain (if DONE was the reason) leaves by itself within minutes: give it up to 10 min
for i in $(seq 20); do
  n=$(squeue -h -u $USER -n $CTL_JOB -t PD,R,CF -o %i 2>/dev/null | wc -l)
  [ "$n" -eq 0 ] && break
  [ "$DRY" = 1 ] && { log "DRY: ccap_ctl still alive ($n)"; break; }
  sleep 30
done

# ---- 3. one instance only (mkdir lock, owner = slurm job id; a lock whose owner job is gone and without `done` is stale)
HAVE_LOCK=0; LT=$(date +%s)
while :; do
  [ -e $MK/done ] && { log "another instance finished ($(cat $MK/done)): nothing to do"; exit 0; }
  if mkdir $MK/lock 2>/dev/null; then echo "$MYJOB $(date +%s)" > $MK/lock/owner; HAVE_LOCK=1; break; fi
  holder=$(awk '{print $1}' $MK/lock/owner 2>/dev/null); stale=0
  if [ "$holder" = "$MYJOB" ]; then stale=1                                      # our own job id: this is a requeued run, the lock is left over from its previous run
  elif [ -n "$holder" ]; then live=$(squeue -h -u $USER -o %i 2>/dev/null) && ! echo "$live" | grep -qx "$holder" && stale=1; fi
  if [ $stale -eq 1 ]; then log "stale lock of job $holder (gone, no done marker): taking over"; rm -rf $MK/lock; continue; fi
  [ $(( $(date +%s) - LT )) -gt 1500 ] && { log "lock held by job ${holder:-?} for 25 min: giving up, nothing done"; exit 0; }
  log "lock held by job ${holder:-?}: waiting"; sleep 60
done
log "lock taken"

# ---- 4. the CONFIRM chain must have ended by itself (no ng2_gen / ng2_fin job queued or running)
LASTW=0
while :; do
  o=$(squeue -h -u $USER -n $GEN_NAME,$FIN_NAME -t PD,R,CF -o '%i' 2>/dev/null); rc=$?
  if [ $rc -eq 0 ] && [ -z "$o" ]; then log "no ng2_gen / ng2_fin job queued or running: the chain has ended"; break; fi
  if [ "$DRY" = 1 ]; then log "DRY: chain still alive ($(echo "$o" | wc -l) jobs, squeue rc $rc); a real run would wait here until it ends"; break; fi
  if [ $(date +%s) -ge $T_END ]; then log "CONFIRM chain still alive at the own wall limit ($(echo "$o" | wc -l) jobs): NOTHING changed"; exit 0; fi
  if [ $(( $(date +%s) - LASTW )) -ge 1800 ]; then LASTW=$(date +%s); log "waiting for the CONFIRM chain to end (squeue rc $rc, $(echo "$o" | wc -l) jobs)"; fi
  sleep 60
done

# ---- 5. checks
if [ -e $ND/STOP ]; then log "STOP file present in $ND: val generation NOT started, nothing changed"; exit 0; fi
nacc() { grep '"status": "accepted"' $ND/manifest.jsonl 2>/dev/null | grep '"dish": "plate"' | grep -c "\"set\": \"$1\""; }
NC=$(nacc confirm); NV=$(nacc val); NT=$(nacc train)
TC=300; [ "$NC" -lt 300 ] && { TC=$NC; log "WARNING: only $NC accepted CONFIRM plate scenes: CONFIRM target set to $TC so that it is closed, not re-opened"; }
log "accepted plate scenes now: confirm $NC val $NV train $NT; retry todo: $(ls $ND/state/retry 2>/dev/null | tr '\n' ' ')"
for f in $ND/state/retry/*.todo; do
  [ -e "$f" ] || continue
  sid=$(basename $f .todo); sset=$(grep -h "\"sid\": \"$sid\"" $ND/plan/queue.jsonl 2>/dev/null | grep -o '"set": "[a-z]*"' | head -1 | cut -d'"' -f4)
  if [ "$sset" != val ]; then run mkdir -p $ND/state/retry_parked; run mv $f $ND/state/retry_parked/; log "parked left-over retry of $sid (set ${sset:-?}): it must not run after the CONFIRM freeze / with train 0"; fi
done

# ---- 6. targets + start
if [ "$DRY" = 1 ]; then log "DRY would run: bash $CC targets $TC 100 0 ; bash $CC start"; exit 0; fi
log "running: ng2_ctl.sh targets $TC 100 0"
bash $CC targets $TC 100 0 >> $LOG 2>&1
ok=1
grep -qx "TARGET_CONFIRM=$TC" $ND/config.env && grep -qx 'TARGET_VAL=100' $ND/config.env && grep -qx 'TARGET_TRAIN=0' $ND/config.env || ok=0
grep -qx confirm $ND/sets_done && grep -qx train $ND/sets_done || ok=0
[ "$NV" -lt 100 ] && grep -qx val $ND/sets_done && ok=0
if [ $ok -ne 1 ]; then log "VERIFY FAILED after targets (config.env / sets_done not as expected: $(grep '^TARGET' $ND/config.env | tr '\n' ' ') sets_done: $(tr '\n' ' ' < $ND/sets_done)): NOT started"; exit 1; fi
log "targets verified: $(grep '^TARGET' $ND/config.env | tr '\n' ' ') sets_done: $(tr '\n' ' ' < $ND/sets_done)"
for try in 1 2; do
  log "running: ng2_ctl.sh start (try $try)"
  bash $CC start >> $LOG 2>&1
  sleep 45
  g=$(squeue -h -u $USER -n $GEN_NAME -t PD,R,CF -o %i 2>/dev/null | wc -l); f=$(squeue -h -u $USER -n $FIN_NAME -t PD,R,CF -o %i 2>/dev/null | wc -l)
  log "after start: ng2_gen jobs $g, ng2_fin jobs $f"
  [ "$g" -gt 0 ] && [ "$f" -gt 0 ] && break
done
{ N=8 bash $CC status 2>&1 | cut -c1-260; } >> $LOG
if [ "$g" -gt 0 ] && [ "$f" -gt 0 ]; then echo "$(est '+%F %T') EST job $MYJOB: val generation started (val 100, train 0, confirm $TC)" > $MK/done; log "DONE: val generation started"
else log "FAILED: no ng2_gen / ng2_fin job after start: see the lines above; nothing else done"; exit 1; fi
