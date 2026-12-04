#!/bin/bash
# Swap the live nightgen2 plan to the PLATE-ONLY plan without stopping any running task (docs/POOL_WIDENING.md section 10).  Run on the Bouchet login node (bash + awk only).
#   [SRC=<queue to take the kept lines from>] [KEEP_UNCLAIMED_SETS="val train"] bash ng2_plateonly_swap.sh <dir with plan.json and queue_new.jsonl made by eval.poolwide_ng2_plate plan>
#   First swap: SRC defaults to the pre-swap backup of the original queue.  A later re-plan (e.g. CONFIRM target raised): SRC=live (the live queue, so started scenes of the earlier plate-only plan keep their lines) and
#   KEEP_UNCLAIMED_SETS lists the sets whose unclaimed lines stay as they are (the planner was run with --sets for the others only).
# Workers re-read $PLAN/queue.jsonl at every claim and $PLAN/plan.json at every scene start, so replacing both files atomically (mv) is enough:
#   queue.jsonl = every line of a CLAIMED scene of the old queue (finished / rendering / failed scenes keep their lookup lines) + the new plate lines (unclaimed old lines, bowl or plate, are dropped)
#   plan.json   = every old scene unchanged + the new plate scenes (written by the planner)
# Afterwards any scene that a worker claimed during the swap and whose line did not make it is restored from the pre-swap copy.  Backups: $ND/inputs/pre_plateonly/.
set -u
NEW=${1:?dir with plan.json + queue_new.jsonl}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; ND=${ND:-$S/nightgen2}; PLAN=$ND/plan; Q=$PLAN/queue.jsonl
STATUSF=${STATUSF:-$P/poolwide/STATUS.md}
[ -f $NEW/plan.json ] && [ -f $NEW/queue_new.jsonl ] || { echo "missing $NEW/plan.json or queue_new.jsonl"; exit 2; }
mkdir -p $ND/inputs/pre_plateonly
B=$ND/inputs/pre_plateonly
[ -f $B/queue.jsonl ] || cp -p $Q $B/queue.jsonl
[ -f $B/plan.json ] || cp -p $PLAN/plan.json $B/plan.json
cp -p $Q $B/queue_at_swap_$(date +%s).jsonl
SNAP=$B/queue_snapshot_$$.jsonl; cp -p $Q $SNAP
[ "${SRC:-}" = live ] && SRC=$SNAP
SRC=${SRC:-$B/queue.jsonl}; KEEP=${KEEP_UNCLAIMED_SETS:-}
# no new sid may exist in the old queue or old plan (ids are the old ones + 200)
dup=$(awk 'NR==FNR{match($0,/"sid": "s[0-9]+"/); old[substr($0,RSTART+8,RLENGTH-9)]=1; next} {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); if(s in old) k++} END{print k+0}' $SRC $NEW/queue_new.jsonl)
[ "$dup" -eq 0 ] || { echo "ABORT: $dup new queue lines collide with old queue ids"; exit 3; }
claimed=$(ls $ND/state/claims)
awk -v claimed="$claimed" -v keep=" $KEEP " 'BEGIN{n=split(claimed,a,"\n"); for(i=1;i<=n;i++) c[a[i]]=1} {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); match($0,/"set": "[a-z]+"/); t=substr($0,RSTART+8,RLENGTH-9); if(((s ".a0") in c) || index(keep, " " t " ")>0) print}' $SRC > $Q.swap_new
nkeep=$(wc -l < $Q.swap_new); cat $NEW/queue_new.jsonl >> $Q.swap_new
echo "kept $nkeep lines of claimed scenes + $(wc -l < $NEW/queue_new.jsonl) new plate lines = $(wc -l < $Q.swap_new)"
cp $NEW/plan.json $PLAN/plan.json.swap_new
mv $PLAN/plan.json.swap_new $PLAN/plan.json          # plan first: a new sid claimed right after the queue swap must already be in the plan
mv $Q.swap_new $Q
restore() { for c in $(ls $ND/state/claims); do sid=${c%.a*}; grep -q "\"sid\": \"$sid\"" $Q || { grep -h "\"sid\": \"$sid\"" $SRC >> $Q; echo "restored queue line of $sid (claimed during the swap)"; }; done; }
restore; sleep 20; restore
echo "$(date -Is) ng2 [ctl] plates-only plan swapped in: queue $(wc -l < $Q) lines ($nkeep kept lines: started scenes${KEEP:+ and the unclaimed lines of [$KEEP]}; new plate scenes otherwise), plan.json replaced (old + new scenes); backups $B" | tee -a $STATUSF >> $ND/STATUS.md
