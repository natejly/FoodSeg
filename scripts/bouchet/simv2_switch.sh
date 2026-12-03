#!/bin/bash
# Switch the running overnight chain to the code dir that understands recipe-v2 scenes (docs/NIGHTGEN.md, docs/SIM_V2.md), or revert.  Bash only (login node).
#   bash simv2_switch.sh switch <new code dir> <plan_merged.json> <queue_v2.jsonl>
#   bash simv2_switch.sh revert                 # v1 only: queue_v2.jsonl moved aside, config CODE_DIR restored; new-body links keep running v1 scenes
#   bash simv2_switch.sh status
# switch: (1) plan.json <- merged plan (v1 entries untouched, v2 scenes added; backup plan_v1.json), (2) queue_v2.jsonl installed, (3) config.env: CODE_DIR = new dir, V1T_BASE = number of v1 train
# claims so far (the 1:1 interleave counts v1 train scenes claimed from now on), (4) every PENDING worker successor (they were queued by the old code and carry the old worker body) is
# cancelled and re-submitted with the new body and the same dependency: the running link finishes its loop untouched (it only ever sees queue.jsonl), the next link of each slot is the new one.
# The running finisher link is NOT touched here (its pending successor already sources config.env, so it picks up the new code at the link boundary).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
ND=$P/nightgen; SD=$S/nightgen
log() { echo "$(date -Is) [simv2-switch] $*" | tee -a $ND/STATUS.md >> $P/simv2/STATUS.md; }
case ${1:?switch|revert|status} in
switch)
  NEW=${2:?new code dir}; PLAN=${3:?merged plan}; Q2=${4:?queue_v2}
  [ -f $NEW/COMMIT ] && [ -f $NEW/scripts/bouchet/nightgen_worker.sbatch ] || { echo "bad code dir"; exit 1; }
  [ -f $ND/plan_v1.json ] || cp -p $ND/plan.json $ND/plan_v1.json
  cp $PLAN $ND/plan.json.new && mv $ND/plan.json.new $ND/plan.json; log "plan.json <- merged plan ($(grep -o '"s9[567][0-9]*"' $ND/plan.json | wc -l) v2 scene keys; v1 plan kept as plan_v1.json)"
  cp $Q2 $ND/queue_v2.jsonl.new && mv $ND/queue_v2.jsonl.new $ND/queue_v2.jsonl; log "queue_v2.jsonl installed ($(wc -l < $ND/queue_v2.jsonl) scenes)"
  cp -p $ND/config.env $ND/config.env.v1 2>/dev/null
  T1=$(ls $SD/state/claims | grep -c '^s91[0-9]*\.a0$')
  grep -v -E '^(CODE_DIR|V1T_BASE|V2_FIRST|V2_RATIO)=' $ND/config.env > $ND/config.env.new
  printf 'CODE_DIR=%s\nV1T_BASE=%s\nV2_FIRST=60\nV2_RATIO=1\n' "$NEW" "$T1" >> $ND/config.env.new && mv $ND/config.env.new $ND/config.env
  log "config.env: CODE_DIR=$NEW V1T_BASE=$T1 V2_FIRST=60 V2_RATIO=1"
  export NG_TAG=
  for k in 0 1 2 3 4 5; do
    read -r PJ DEP <<< "$(squeue -h -u $USER -n nightgen_w$k -t PD -o '%i %E' | head -1)"
    RUN=$(echo "$DEP" | sed -nE 's/.*afterany:([0-9]+).*/\1/p')
    if [ -z "$PJ" ] || [ -z "$RUN" ]; then log "slot $k: no pending successor with an afterany dependency found (pj='$PJ' dep='$DEP'); left alone (the finisher watchdog resubmits a lost slot with the new body)"; continue; fi
    export SLOT=$k
    NEXT=$(sbatch --parsable --job-name=nightgen_w$k --dependency=afterany:$RUN --begin=now+30 --export=ALL $NEW/scripts/bouchet/nightgen_worker.sbatch 2>&1)
    scancel $PJ; log "slot $k: successor $PJ (old body) cancelled, $NEXT (new body, afterany:$RUN) submitted"
  done;;
revert)
  [ -f $ND/queue_v2.jsonl ] && mv $ND/queue_v2.jsonl $ND/queue_v2.jsonl.reverted
  [ -f $ND/config.env.v1 ] && cp -p $ND/config.env.v1 $ND/config.env
  log "REVERT: queue_v2.jsonl moved aside (v2 scenes no longer claimed), config.env restored from config.env.v1 (CODE_DIR of the v1 chain); links already running the new body keep to v1 scenes until they end";;
status)
  grep -E '^(CODE_DIR|V1T_BASE|V2_FIRST)' $ND/config.env; ls -la $ND/queue_v2.jsonl 2>&1 | tail -1
  echo "claims: v1 train $(ls $SD/state/claims | grep -c '^s91[0-9]*\.a0$')  v1 val/test $(ls $SD/state/claims | grep -c '^s9[23][0-9]*\.a0$')  v2 $(ls $SD/state/claims | grep -c '^s9[567][0-9]*\.a0$')"
  squeue -u $USER -n nightgen_w0,nightgen_w1,nightgen_w2,nightgen_w3,nightgen_w4,nightgen_w5,nightgen_fin -o '%.10i %.14j %.8T %.10M %E';;
esac
