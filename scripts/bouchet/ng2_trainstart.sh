#!/bin/bash
# Safe start of the nightgen2 TRAIN plate scenes (docs/TRAIN_DEV.md section 2; model: ng2_valstart.sbatch).  Run on the Bouchet login node (bash / awk only, no python), by hand:
#   ssh ... 'bash -s -- --order $S/traincap/inputs/train_queue_order.txt --target 150 --throttle-first 1' < scripts/bouchet/ng2_trainstart.sh
#   --order FILE        the 340 train scene ids in the claim order chosen by tools.traindev_select (results/traindev/train_queue_order.txt); the train lines of the live queue are rewritten in that order
#                       (only the ORDER of the lines changes; every line is kept byte for byte; not done when a train scene has been claimed already, or with --no-reorder)
#   --target T          accepted train PLATE scenes wanted (TARGET_TRAIN)
#   --throttle-first K  submit the generation array with throttle K instead of CAP_RUN (the pilot: K = 1; raise it later with `scontrol update JobId=<array> ArrayTaskThrottle=<CAP_RUN>`); config.env is not touched
#   --no-reorder        skip the queue rewrite (restart of an already started train run)
#   --high-sets V       set HIGH_SETS="V" in config.env (the sets whose accepted plate scenes also get the v3b_high variant from the finisher, and whose accepted lists the finisher's backfill_high walks at the start of every link).
#                       Use `none`: the finisher link would otherwise try to BUILD the missing v3b_high variant of a CONFIRM scene (written into $ND/var/v3b_high/<scene>: a write into the sealed tree), and the train
#                       scenes get their stock v3b_high from the capture chain (tcap_var) instead.
#   --dry               log what would be done, change nothing
# What it guarantees (each is checked, any failure aborts BEFORE anything is changed unless noted):
#   1. the CONFIRM / val chain has ended by itself: no ng2_gen / ng2_fin job queued or running (a live finisher would re-write sets_done with its old targets); squeue must answer;  no STOP file;
#   2. CONFIRM and val stay CLOSED: TARGET_CONFIRM / TARGET_VAL are kept (CONFIRM is clamped down to its accepted plate count when that is lower, exactly as ng2_valstart.sbatch did) and both
#      accepted counts must already reach them, else the script refuses (it would otherwise let them grow);  after `ng2_ctl.sh targets` the sets_done file must hold confirm and val and not train;
#   3. no other set's retries are served: state/retry/*.todo of every set other than train is moved to state/retry_parked/ (next_sid serves retries before the queue and ignores sets_done);
#   4. the queue rewrite is a pure permutation of the train lines (sorted line multiset identical before / after, non-train lines untouched and first), done with an atomic mv, backups in $ND/inputs/pre_traindev/;
#   5. ng2_ctl.sh start is used as is (or its two sbatch commands with the array throttle changed when --throttle-first is given); an ng2_gen and an ng2_fin job must exist afterwards.
# The generation chain's own code (CODE_DIR of config.env, ng2_worker / ng2_fin / ng2_lib) is run unchanged; this file is new.
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
ND=${TS_ND:-$S/nightgen2}; CC=${TS_CTL:-$S/poolwide/code_pw8/scripts/bouchet/ng2_ctl.sh}; PSTATUS=${TS_PSTATUS:-$P/poolwide/STATUS.md}
LOG=${TS_LOG:-$S/traincap/logs/trainstart.log}
ORDER=""; TARGET=""; THROTTLE_FIRST=""; REORDER=1; DRY=0; HIGH_SETS_NEW=""
while [ $# -gt 0 ]; do
  case "$1" in
    --order) ORDER=$2; shift 2;; --target) TARGET=$2; shift 2;; --throttle-first) THROTTLE_FIRST=$2; shift 2;;
    --no-reorder) REORDER=0; shift;; --dry) DRY=1; shift;; --high-sets) HIGH_SETS_NEW=$2; shift 2;; *) echo "unknown argument $1"; exit 2;;
  esac
done
[ -n "$TARGET" ] || { echo "usage: --target T [--order FILE] [--throttle-first K] [--no-reorder] [--high-sets V] [--dry]"; exit 2; }
case "$TARGET" in ''|*[!0-9]*) echo "bad --target"; exit 2;; esac
[ "$TARGET" -ge 1 ] || { echo "--target must be >= 1"; exit 2; }
[ "$REORDER" = 0 ] || [ -n "$ORDER" ] || { echo "--order FILE is needed unless --no-reorder"; exit 2; }
export USER=${USER:-$(id -un)}
mkdir -p "$(dirname "$LOG")"
est() { TZ=America/New_York date "$@"; }; cst() { TZ=America/Chicago date "$@"; }
log() { printf '%s EST / %s CST [trainstart] %s\n' "$(est '+%F %T')" "$(cst '+%T')" "$*" | tee -a "$LOG"; }
die() { log "ABORT: $*"; exit 1; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; return 0; else "$@"; fi; }
PLAN=$ND/plan; Q=$PLAN/queue.jsonl; ST=$ND/state; MF=$ND/manifest.jsonl
[ -f "$ND/config.env" ] && [ -f "$Q" ] && [ -f "$MF" ] || die "config.env / queue / manifest missing in $ND"
log "start (dry=$DRY) target $TARGET order '${ORDER:-none}' reorder $REORDER throttle-first '${THROTTLE_FIRST:-none}'"

# ---- 1. the chain has ended; no STOP
o=$(squeue -h -u "$USER" -n ng2_gen,ng2_fin -t PD,R,CF -o '%i' 2>/dev/null); rc=$?
[ $rc -eq 0 ] || die "squeue failed (rc $rc): an empty answer would mean nothing"
[ -z "$o" ] || die "an ng2_gen / ng2_fin job is queued or running ($(echo "$o" | tr '\n' ' ')): the chain has not ended"
[ ! -e "$ND/STOP" ] || die "STOP file present in $ND"

# ---- 2. CONFIRM and val are closed
nacc() { grep '"status": "accepted"' "$MF" 2>/dev/null | grep '"dish": "plate"' | grep -c "\"set\": \"$1\""; }
cfg() { sed -n "s/^$1=//p" "$ND/config.env" | tail -1; }
CT=$(cfg TARGET_CONFIRM); VT=$(cfg TARGET_VAL); NC=$(nacc confirm); NV=$(nacc val); NT=$(nacc train)
[ -n "$CT" ] && [ -n "$VT" ] || die "TARGET_CONFIRM / TARGET_VAL not found in config.env"
TC=$CT; [ "$NC" -lt "$CT" ] && { TC=$NC; log "WARNING: only $NC accepted CONFIRM plate scenes: CONFIRM target clamped from $CT to $NC so that it is closed, not re-opened"; }
[ "$NC" -ge "$TC" ] || die "CONFIRM would not be closed (accepted $NC < target $TC)"
[ "$NV" -ge "$VT" ] || die "val would not be closed (accepted $NV < target $VT): refusing to let it generate"
log "accepted plate scenes: confirm $NC (target $TC), val $NV (target $VT), train $NT; sets_done now: $(tr '\n' ' ' < "$ND/sets_done" 2>/dev/null)"
nontrain_hash() { grep -v '"set": "train"' "$MF" | sha256sum | cut -c1-16; }
H0=$(nontrain_hash); log "sha256[:16] of the non-train manifest rows before: $H0"

# ---- 3. park the retries of other sets
for f in "$ST"/retry/*.todo; do
  [ -e "$f" ] || continue
  sid=$(basename "$f" .todo); sset=$(grep -h "\"sid\": \"$sid\"" "$Q" | grep -o '"set": "[a-z]*"' | head -1 | cut -d'"' -f4)
  if [ "$sset" != train ]; then run mkdir -p "$ST/retry_parked"; run mv "$f" "$ST/retry_parked/"; log "parked left-over retry of $sid (set ${sset:-?}): it must not run"; fi
done
[ "$DRY" = 1 ] || [ -z "$(ls "$ST/retry" 2>/dev/null | grep -v '^s99[45]' | head -1)" ] || die "non-train retry files left in $ST/retry"

# ---- 4. the queue: train lines in the chosen order (a pure permutation)
if [ "$REORDER" = 1 ]; then
  [ -s "$ORDER" ] || die "order file $ORDER missing or empty"
  ntq=$(grep -c '"set": "train"' "$Q"); nord=$(grep -c . "$ORDER"); ndup=$(sort "$ORDER" | uniq -d | wc -l)
  [ "$ntq" -eq "$nord" ] && [ "$ndup" -eq 0 ] || die "order file has $nord ids ($ndup duplicated), the queue has $ntq train lines"
  nclaimed=$(ls "$ST/claims" 2>/dev/null | grep -c '^s99[45]')
  if [ "$nclaimed" -gt 0 ]; then log "$nclaimed train scene(s) already claimed: the queue is NOT rewritten (use --no-reorder for a restart)"
  else
    mkdir -p "$ND/inputs/pre_traindev"; B=$ND/inputs/pre_traindev; cp -p "$Q" "$B/queue_$(date +%s).jsonl"
    grep -v '"set": "train"' "$Q" > "$Q.td_new"
    grep '"set": "train"' "$Q" | awk 'NR==FNR{ord[++n]=$1; next} {match($0,/"sid": "s[0-9]+"/); L[substr($0,RSTART+8,RLENGTH-9)]=$0} END{for(i=1;i<=n;i++){if(!(ord[i] in L)){print "MISSING " ord[i] > "/dev/stderr"; bad=1} else print L[ord[i]]} exit bad}' "$ORDER" - >> "$Q.td_new" || { rm -f "$Q.td_new"; die "an id of the order file is not a train line of the queue"; }
    [ "$(wc -l < "$Q.td_new")" -eq "$(wc -l < "$Q")" ] && [ "$(sort "$Q" | sha256sum)" = "$(sort "$Q.td_new" | sha256sum)" ] || { rm -f "$Q.td_new"; die "the rewritten queue is not a permutation of the live queue"; }
    [ "$(grep -v '"set": "train"' "$Q" | sha256sum)" = "$(grep -v '"set": "train"' "$Q.td_new" | sha256sum)" ] || { rm -f "$Q.td_new"; die "non-train lines changed"; }
    if [ "$DRY" = 1 ]; then log "DRY: queue rewrite verified as a permutation ($(wc -l < "$Q.td_new") lines); first train lines would be: $(grep '"set": "train"' "$Q.td_new" | head -3 | grep -o 's99[0-9]*' | tr '\n' ' ')"; rm -f "$Q.td_new"
    else
      mv "$Q.td_new" "$Q"
      log "queue rewritten: $ntq train lines in the chosen order (backup $B); first train lines now: $(grep '"set": "train"' "$Q" | head -3 | grep -o '"sid": "s99[0-9]*"' | grep -o 's99[0-9]*' | tr '\n' ' ')"
    fi
  fi
fi

# ---- 5. targets (CONFIRM clamped, val unchanged, train T)
if [ "$DRY" = 1 ]; then log "DRY would run: bash $CC targets $TC $VT $TARGET ; then start"; exit 0; fi
log "running: ng2_ctl.sh targets $TC $VT $TARGET"
bash "$CC" targets "$TC" "$VT" "$TARGET" >> "$LOG" 2>&1
ok=1
grep -qx "TARGET_CONFIRM=$TC" "$ND/config.env" && grep -qx "TARGET_VAL=$VT" "$ND/config.env" && grep -qx "TARGET_TRAIN=$TARGET" "$ND/config.env" || ok=0
grep -qx confirm "$ND/sets_done" && grep -qx val "$ND/sets_done" || ok=0
grep -qx train "$ND/sets_done" && [ "$NT" -lt "$TARGET" ] && ok=0
[ $ok -eq 1 ] || die "VERIFY FAILED after targets (config.env: $(grep '^TARGET' "$ND/config.env" | tr '\n' ' '); sets_done: $(tr '\n' ' ' < "$ND/sets_done")): NOT started"
log "targets verified: $(grep '^TARGET' "$ND/config.env" | tr '\n' ' ') sets_done: $(tr '\n' ' ' < "$ND/sets_done")"
if [ -n "$HIGH_SETS_NEW" ]; then
  if grep -q '^HIGH_SETS=' "$ND/config.env"; then sed -i -E "s/^HIGH_SETS=.*/HIGH_SETS=\"$HIGH_SETS_NEW\"/" "$ND/config.env"; else echo "HIGH_SETS=\"$HIGH_SETS_NEW\"" >> "$ND/config.env"; fi
  grep -qx "HIGH_SETS=\"$HIGH_SETS_NEW\"" "$ND/config.env" || die "HIGH_SETS edit failed (config.env: $(grep '^HIGH_SETS' "$ND/config.env" | tr '\n' ' ')): NOT started"
  log "config.env: $(grep '^HIGH_SETS' "$ND/config.env")"
fi

# ---- 6. start
startit() {
  if [ -z "$THROTTLE_FIRST" ]; then bash "$CC" start >> "$LOG" 2>&1; return; fi
  ( source "$ND/config.env"; export NG2_TAG=
    J=$(sbatch --parsable --job-name=ng2_gen --array=0-$((NARRAY-1))%$THROTTLE_FIRST --export=ALL "$CODE_DIR/scripts/bouchet/ng2_worker.sbatch" 2>&1); echo "gen array (throttle $THROTTLE_FIRST, config CAP_RUN $CAP_RUN): $J" >> "$LOG"
    [ -z "$(squeue -h -u "$USER" -n ng2_fin -t PD,R,CF -o %i | head -1)" ] && echo "fin: $(sbatch --parsable --job-name=ng2_fin --export=ALL "$CODE_DIR/scripts/bouchet/ng2_fin.sbatch" 2>&1)" >> "$LOG"
    echo "$(date -Is) [ctl] started (train run, array throttle $THROTTLE_FIRST)" >> "$ND/STATUS.md" )
}
for try in 1 2; do
  log "starting the chain (try $try)"; startit; sleep ${TS_SLEEP:-45}
  g=$(squeue -h -u "$USER" -n ng2_gen -t PD,R,CF -o %i 2>/dev/null | wc -l); f=$(squeue -h -u "$USER" -n ng2_fin -t PD,R,CF -o %i 2>/dev/null | wc -l)
  log "after start: ng2_gen jobs $g, ng2_fin jobs $f"
  [ "$g" -gt 0 ] && [ "$f" -gt 0 ] && break
done
echo "$(date -Is) ng2 [ctl] TRAIN run started by ng2_trainstart.sh: targets $(grep '^TARGET' "$ND/config.env" | tr '\n' ' ')${THROTTLE_FIRST:+, array throttle $THROTTLE_FIRST}; CONFIRM / val closed (accepted $NC / $NV), non-train retries parked" | tee -a "$PSTATUS" >> "$ND/STATUS.md"
[ "$g" -gt 0 ] && [ "$f" -gt 0 ] || die "no ng2_gen / ng2_fin job after start: see $LOG"
log "DONE: train generation started; non-train manifest hash before $H0 (compare later: grep -v '\"set\": \"train\"' manifest.jsonl | sha256sum | cut -c1-16)"
