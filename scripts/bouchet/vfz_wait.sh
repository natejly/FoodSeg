#!/bin/bash
# MAIN/valdev: LOCAL bounded wait (this machine, one ssh per check) for the vfz_ chain; run it as ONE background command.
#   bash scripts/bouchet/vfz_wait.sh [MAX_SECONDS=7000] [INTERVAL_SECONDS=300]
#   env: ACK (comma list of job names whose failure was already looked at, e.g. ACK=vfz_gpu_aT0)  WAIT_LOG
# One check = one ssh: file existence of $S/valdev/DONE, sacct states of the chain jobs (names and states only), pending frz_ / fm_ jobs of the other tracks with an ACCOUNT-LIMIT reason; nothing of the sealed run is read.
# Last line printed: `WAIT_RESULT code=N state=... | <status>`.  Exit code:
#   0  the chain finished ($S/valdev/DONE exists)      10 window over (call it again, immediately)
#   20 a job of the chain ended FAILED / TIMEOUT / CANCELLED / OUT_OF_MEMORY / NODE_FAIL (not in ACK): look at its log before anything else
#   30 ssh trouble (a failed check is repeated once after 60 s; the second failure ends the wait)
#   40 frz_ / fm_ jobs of the other tracks have been pending on an account limit for 3 checks in a row: lower THROTTLE (scontrol update ArrayTaskThrottle) or hold my jobs
MAX=${1:-7000}; IV=${2:-300}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
LOGF=${WAIT_LOG:-/home/nate/data/foodseg_main/valdev/wait.log}
SSH=(ssh -o BatchMode=yes -o ControlMaster=no -o "ControlPath=$HOME/.ssh/cm/%r@%h:%p" bouchet)
END=$(( $(date +%s) + MAX )); ssh_fail=0; lim=0; line=""
say() { echo "$(date '+%F %T %Z') $*" >> "$LOGF"; }
done_with() { say "WAIT_RESULT code=$1 state=$2 | $line"; echo "WAIT_RESULT code=$1 state=$2 | $line"; exit "$1"; }
REMOTE='V=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valdev; echo DONE=$([ -e $V/DONE ] && echo 1 || echo 0); sacct -n -P -X -j $(cat $V/ALL_JOBS) -o JobName,State 2>&1 | sed "s/ by [0-9]*//" | sort | uniq -c | sed "s/^ *//; s/ /|/" | sed "s/^/SACCT|/"; squeue -u $USER -h -o "%j|%r|%T" 2>/dev/null | grep -E "^(frz|fm)_" | grep "|PENDING" | grep -E "\|(Assoc|QOS|Grp|Max)" | wc -l | sed "s/^/LIMITPEND=/"'
say "wait started: max=${MAX}s interval=${IV}s ack='${ACK:-}'"
while :; do
  out=$(timeout 120 "${SSH[@]}" "$REMOTE" 2>&1); rc=$?
  if [ $rc -ne 0 ] || ! printf '%s\n' "$out" | grep -q '^DONE='; then
    ssh_fail=$((ssh_fail+1)); say "check failed rc=$rc ($ssh_fail): $(printf '%s' "$out" | head -c 200 | tr '\n' ' ')"
    if [ $ssh_fail -ge 2 ]; then line="ssh trouble: $(printf '%s' "$out" | head -c 160 | tr '\n' ' ')"; done_with 30 SSH_TROUBLE; fi
    sleep 60; continue
  fi
  ssh_fail=0
  dn=$(printf '%s\n' "$out" | sed -n 's/^DONE=//p'); lp=$(printf '%s\n' "$out" | sed -n 's/^LIMITPEND=//p')
  line="done=$dn limitpend=$lp $(printf '%s\n' "$out" | grep '^SACCT|' | sed 's/^SACCT|//' | awk -F'|' '{n=$2; sub(/^vfz_/,"",n); a=$3; if(a=="RUNNING")a="R"; else if(a=="PENDING")a="P"; else if(a=="COMPLETED")a="C"; else if(a=="FAILED")a="F"; else if(a=="CANCELLED")a="X"; else if(a=="TIMEOUT")a="T"; else if(a=="OUT_OF_MEMORY")a="M"; s[n]=s[n] $1 a; if(!(n in o)){o[n]=++k; nm[k]=n}} END{for(i=1;i<=k;i++){n=nm[i]; if(s[n] !~ /^[0-9]+P$/) printf "%s:%s ", n, s[n]; else p++} printf "| pending-stages:%d", p}')"
  say "$line"
  if [ "$dn" = 1 ]; then done_with 0 DONE; fi
  bad=$(printf '%s\n' "$out" | grep '^SACCT|' | grep -E '\|(FAILED|TIMEOUT|CANCELLED|OUT_OF_MEMORY|NODE_FAIL|BOOT_FAIL|DEADLINE)' | awk -F'|' '{print $2}' | sort -u | while read n; do case ",${ACK:-}," in *",$n,"*) ;; *) echo $n;; esac; done | tr '\n' ' ')
  if [ -n "$bad" ]; then line="$line BAD=$bad"; done_with 20 "FAILED_JOBS($bad)"; fi
  if [ "${lp:-0}" -gt 0 ]; then lim=$((lim+1)); else lim=0; fi
  [ $lim -ge 3 ] && done_with 40 ACCOUNT_LIMIT_PENDING
  [ "$(date +%s)" -ge "$END" ] && done_with 10 WINDOW_OVER
  rem=$(( END - $(date +%s) )); nap=$IV; [ "$rem" -lt "$nap" ] && nap=$(( rem > 0 ? rem : 1 ))
  sleep "$nap"
done
