#!/bin/bash
# Submit the tier-1 chain of the posereal study as ONE afterok dependency chain and print the job ids (docs/POSE_REALISTIC.md section 7, amendment A1):
#     par_pre (G1, inputs)  ->  par_gen (variants, array)  ->  par_smoke (gates G2 / G3 on 3 scenes, array)  ->  par_vol_t1 (tier 1, the labels, array)
# Runs on THIS machine; every ssh call goes through the lock shared with scripts/tools/cluster_wait.sh (par_lib.sh, A1.9), one short call at a time.  No python runs on the login node.
# The variables are exported in the remote shell and passed with --export=ALL (comma lists break `sbatch --export=a=b,...`).  Each sbatch script reads its own defaults for everything not set here.
# A dependent job whose dependency can never be satisfied (a failed gate) is cancelled by Slurm (--kill-on-invalid-dep=yes) instead of waiting forever; cluster_wait.sh reports that as a failure.
#
#   bash scripts/bouchet/par_chain.sh [--dry-run] CODE_DIR        CODE_DIR = what scripts/bouchet/par_deploy.sh printed ($S/par/code_<sha8>)
#
# --dry-run prints the sbatch commands (what the planner logs in COORDINATION.md BEFORE the submission) and makes no ssh call.  Afterwards: ONE background wait for the whole chain, printed below.
# If a submission fails the jobs before it stay queued and, when the ssh call itself failed, the failed job may exist too: the script prints what it submitted and how to check (squeue through par_ssh)
# before anything is resubmitted.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
DRY=0; CODE=
for a in "$@"; do
  case $a in
    --dry-run) DRY=1 ;;
    -*) echo "par_chain: unknown option $a" >&2; exit 64 ;;
    *) [ -z "$CODE" ] || { echo "par_chain: two code dirs given" >&2; exit 64; }; CODE=$a ;;
  esac
done
[[ $CODE =~ ^$S/par/code_[0-9a-f]{8}$ ]] || { echo "usage: par_chain.sh [--dry-run] CODE_DIR   (CODE_DIR = $S/par/code_<sha8>, printed by par_deploy.sh)" >&2; exit 64; }
ORIG=$S/lowring/arms; OUT=$S/par; VAR=$OUT/arms; SCENES=$S/lowring/lists/plates21.txt; ARMS=T0,T2,T6s,T6; NSC=21
SMOKE_SCENES=$OUT/lists/smoke_scenes.txt
WAIT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/scripts/tools/cluster_wait.sh
[ -f "$WAIT" ] || echo "par_chain: warning: $WAIT not found (the other session's worktree): use scripts/tools/cluster_wait.sh of branch worktree-state-of-work-and-fixes" >&2
SUBMITTED=
trap 'echo "par_chain: stopped. Submitted so far:${SUBMITTED:- none}. If an ssh call failed during a submission that job may exist too: check with  squeue -u \$USER -h -o \"%i %j %T\"  through par_ssh before resubmitting; cancel with scancel <ids> (through par_ssh)." >&2' ERR

submit() {   # submit NAME DEPENDENCY ARRAY TIME SCRIPT [VAR=value ...]  -> prints the job id (DRY_<name> in a dry run)
  local name=$1 dep=$2 arr=$3 tl=$4 script=$5; shift 5
  local opts="--parsable --job-name=$name --time=$tl --export=ALL"
  [ -n "$dep" ] && opts="$opts --dependency=afterok:$dep --kill-on-invalid-dep=yes"
  [ -n "$arr" ] && opts="$opts --array=$arr"
  local cmd="export CODE=$CODE ORIG=$ORIG VAR=$VAR OUT=$OUT ARMS=$ARMS $*; sbatch $opts $CODE/scripts/bouchet/$script"
  if [ "$DRY" = 1 ]; then echo "[dry-run] ssh bouchet '$cmd'" >&2; echo "DRY_$name"; return 0; fi
  local jid
  jid=$(par_ssh "$cmd") || { echo "par_chain: the ssh call of the submission of $name failed" >&2; return 1; }
  jid=${jid%%;*}
  [[ $jid =~ ^[0-9]+$ ]] || { echo "par_chain: sbatch of $name returned '$jid'" >&2; return 1; }
  echo "$jid"
}

if [ "$DRY" = 0 ]; then
  N=$(par_ssh "test -s $CODE/COMMIT && test -f $CODE/scripts/bouchet/par_vol.sbatch && wc -l < $SCENES") || N=missing
  [ "${N//[[:space:]]/}" = "$NSC" ] || { echo "par_chain: $SCENES has '${N//[[:space:]]/}' lines, expected $NSC (or the deploy at $CODE is missing)" >&2; exit 1; }
  par_ssh "mkdir -p $OUT/logs $OUT/lists $OUT/out $OUT/arms && printf '%s\n' s902000 s902004 s902008 > $SMOKE_SCENES"
fi
LAST=$((NSC - 1))
# --time = 3 x the planned time of a task, rounded up (the stop rule of section 7: a task that exceeds 3 times its plan is cancelled and logged); the plan: par_pre < 0.2 h, par_gen < 0.1 h in all,
# smoke 484 s per scene, tier 1 1282 s per scene, each with the 25 % margin of section 7
J_PRE=$(submit par_pre "" "" 00:40:00 par_pre.sbatch)
SUBMITTED=" par_pre=$J_PRE"
J_GEN=$(submit par_gen "$J_PRE" "0-$LAST%16" 00:10:00 par_gen.sbatch)
SUBMITTED="$SUBMITTED par_gen=$J_GEN"
J_SMOKE=$(submit par_smoke "$J_GEN" "0-2%16" 00:30:00 par_vol.sbatch TIER=smoke SCENES=$SMOKE_SCENES ARMS=T0,T6)
SUBMITTED="$SUBMITTED par_smoke=$J_SMOKE"
J_T1=$(submit par_vol_t1 "$J_SMOKE" "0-$LAST%16" 01:20:00 par_vol.sbatch TIER=1 SCENES=$SCENES)
SUBMITTED="$SUBMITTED par_vol_t1=$J_T1"
echo "JOBS par_pre=$J_PRE par_gen=$J_GEN par_smoke=$J_SMOKE par_vol_t1=$J_T1"
echo "CHAIN afterok: $J_PRE -> $J_GEN -> $J_SMOKE -> $J_T1   (code $CODE, scratch $OUT, results $OUT/out/<arm>__<cond>/B/...)"
echo "ONE background wait for the whole chain:"
echo "  bash $WAIT --chain $J_PRE,$J_GEN,$J_SMOKE,$J_T1 --max-minutes 110      (exit 4 = time budget used up: run the same command again)"
echo "then copy $OUT/out, $OUT/pre/g1.json, $OUT/gates to the local scratch copy and run  python -m eval.par_posereal_agg agg --runs <copy of out> --g1 <copy of pre/g1.json> --out results/par_posereal"
if [ "$DRY" = 0 ]; then
  par_ssh "echo \"\$(date -Is) CHAIN SUBMITTED par_pre=$J_PRE par_gen=$J_GEN par_smoke=$J_SMOKE par_vol_t1=$J_T1 code $CODE (par_chain.sh)\" >> $OUT/STATUS.md" || echo "par_chain: warning: the STATUS.md line could not be appended (the jobs are submitted)" >&2
fi
