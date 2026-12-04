#!/bin/bash
# Submit the first waves of the posereal study as ONE dependency chain, one array at a time, and print the job ids (docs/POSE_REALISTIC.md section 7, amendments A1, A2, A3 item 15, A4 item 2):
#     par_pre (G1, inputs)  ->  par_dual (63 tasks: eval.corrfit_dual_run on the original T2 / T6s / T6 scans, gate G5)
#                           ->  par_gen (variants)  ->  par_smoke (gates G2 / G3 on 3 scenes)  ->  par_vol_t1 (tier 1, the labels)  ->  par_vol_t1b (the forced-carve twins, gate G4, the gate-sigma hook)
# Every wave is afterok of the one before it, except that par_gen is afterok of par_pre AND afterany of par_dual (A4 item 2): it starts when the dual job has ended, whatever its outcome, so that at most
# 16 tasks of this study run at once (the limit agreed with the other session) and a failed dual task never blocks the pose study (a G5 STOP is not a failure of a task either).
# Amendment A5: ORIG is the LINK FARM $S/par/orig/<arm>/{scans,specs}/<scene> that par_pre builds from the lowring lists (T0 = the stock scans of T0.txt, which are not under $S/lowring/arms; T2, T6s, T6 =
# the lowring arms); every job reads the original scans through it.  `--dual-job ID` leaves par_dual out of the chain (it was submitted on its own, from the first deploy) and makes par_gen wait for the end of
# that job (afterok par_pre AND afterany ID: one array at a time, A4 item 2); the job must exist and be named par_dual.
# Runs on THIS machine; every ssh call goes through the lock shared with scripts/tools/cluster_wait.sh (par_lib.sh, A1.9), one short call at a time.  No python runs on the login node.
# The variables are exported in the remote shell and passed with --export=ALL (comma lists break `sbatch --export=a=b,...`).  Each sbatch script reads its own defaults for everything not set here.
# A dependent job whose dependency can never be satisfied (a failed gate) is cancelled by Slurm (--kill-on-invalid-dep=yes) instead of waiting forever; cluster_wait.sh reports that as a failure.
#
#   bash scripts/bouchet/par_chain.sh [--dry-run] [--dual-job ID] CODE_DIR        CODE_DIR = what scripts/bouchet/par_deploy.sh printed ($S/par/code_<sha8>)
#
# --dry-run prints the sbatch commands (what the planner logs in COORDINATION.md BEFORE the submission) and one `[plan]` line per job (name, array, CPUs, memory, time limit, planned task-hours,
# dependency), and makes no ssh call.  Afterwards: ONE background wait for the whole chain, printed below.
# If a submission fails the jobs before it stay queued and, when the ssh call itself failed, the failed job may exist too: the script prints what it submitted and how to check (squeue through par_ssh)
# before anything is resubmitted.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
DRY=0; CODE=; DUAL_JOB=; DUAL_SET=0
while [ $# -gt 0 ]; do
  case $1 in
    --dry-run) DRY=1 ;;
    --dual-job) [ $# -ge 2 ] || { echo "par_chain: --dual-job needs a job id" >&2; exit 64; }; DUAL_JOB=$2; DUAL_SET=1; shift ;;
    --dual-job=*) DUAL_JOB=${1#--dual-job=}; DUAL_SET=1 ;;
    -*) echo "par_chain: unknown option $1" >&2; exit 64 ;;
    *) [ -z "$CODE" ] || { echo "par_chain: two code dirs given" >&2; exit 64; }; CODE=$1 ;;
  esac
  shift
done
[[ $CODE =~ ^$S/par/code_[0-9a-f]{8}$ ]] || { echo "usage: par_chain.sh [--dry-run] [--dual-job ID] CODE_DIR   (CODE_DIR = $S/par/code_<sha8>, printed by par_deploy.sh)" >&2; exit 64; }
# an empty or non-numeric id is an error, never a silent fall back to submitting a second dual array
[ "$DUAL_SET" = 0 ] || [[ $DUAL_JOB =~ ^[0-9]+$ ]] || { echo "par_chain: --dual-job takes a numeric job id, got '$DUAL_JOB'" >&2; exit 64; }
OUT=$S/par; ORIG=$OUT/orig; VAR=$OUT/arms; SCENES=$S/lowring/lists/plates21.txt; ARMS=T0,T2,T6s,T6; NSC=21         # ORIG = the link farm of amendment A5 (built by par_pre)
DUAL_ARMS=T2,T6s,T6; IFS=, read -r -a DUAL_ARML <<< "$DUAL_ARMS"; NDUAL=$(( ${#DUAL_ARML[@]} * NSC ))
SMOKE_SCENES=$OUT/lists/smoke_scenes.txt
WAIT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/scripts/tools/cluster_wait.sh
[ -f "$WAIT" ] || echo "par_chain: warning: $WAIT not found (the other session's worktree): use scripts/tools/cluster_wait.sh of branch worktree-state-of-work-and-fixes" >&2
SUBMITTED=
trap 'echo "par_chain: stopped. Submitted so far:${SUBMITTED:- none}. If an ssh call failed during a submission that job may exist too: check with  squeue -u \$USER -h -o \"%i %j %T\"  through par_ssh before resubmitting; cancel with scancel <ids> (through par_ssh)." >&2' ERR

hdr() {   # hdr SCRIPT OPTION -> the value of `#SBATCH --OPTION=...` in the script's header (read from the scripts next to this one: plan and deploy the same revision)
  grep -m1 "^#SBATCH --$2=" "$HERE/$1" | sed 's/^[^=]*=//'
}

submit() {   # submit NAME DEPENDENCY ARRAY TIME TASK_HOURS SCRIPT [VAR=value ...]  -> prints the job id (DRY_<name> in a dry run); the [plan] line goes to stderr
             # DEPENDENCY: empty, or a Slurm dependency list (all of its items must be satisfied): afterok:ID or afterok:ID,afterany:ID
  local name=$1 dep=$2 arr=$3 tl=$4 th=$5 script=$6; shift 6
  local opts="--parsable --job-name=$name --time=$tl --export=ALL"
  [ -n "$dep" ] && opts="$opts --dependency=$dep --kill-on-invalid-dep=yes"
  [ -n "$arr" ] && opts="$opts --array=$arr"
  local envs="CODE=$CODE ORIG=$ORIG VAR=$VAR OUT=$OUT"
  case " $* " in *" ARMS="*) ;; *) envs="$envs ARMS=$ARMS" ;; esac          # the default arms only when the job does not set its own
  local cmd="export $envs $*; sbatch $opts $CODE/scripts/bouchet/$script"
  local depdesc="first"; [ -n "$dep" ] && { depdesc=${dep//:/ }; depdesc=${depdesc//,/, }; }       # afterok:1,afterany:2 -> "afterok 1, afterany 2"
  echo "[plan] $name | array ${arr:-none} | $(hdr "$script" cpus-per-task) CPU / $(hdr "$script" mem) | --time $tl | planned $th task-hours | nice $(hdr "$script" nice) | $depdesc" >&2
  if [ "$DRY" = 1 ]; then echo "[dry-run] ssh bouchet '$cmd'" >&2; echo "DRY_$name"; return 0; fi
  local jid
  jid=$(par_ssh "$cmd") || { echo "par_chain: the ssh call of the submission of $name failed" >&2; return 1; }
  jid=${jid%%;*}
  [[ $jid =~ ^[0-9]+$ ]] || { echo "par_chain: sbatch of $name returned '$jid'" >&2; return 1; }
  echo "$jid"
}

if [ "$DRY" = 0 ]; then
  N=$(par_ssh "test -s $CODE/COMMIT && test -f $CODE/scripts/bouchet/par_vol.sbatch && test -f $CODE/scripts/bouchet/par_dual.sbatch && wc -l < $SCENES") || N=missing
  [ "${N//[[:space:]]/}" = "$NSC" ] || { echo "par_chain: $SCENES has '${N//[[:space:]]/}' lines, expected $NSC (or the deploy at $CODE is missing)" >&2; exit 1; }
  if [ -n "$DUAL_JOB" ]; then          # the dual job was submitted on its own: it must exist and be a par_dual job of this account, else par_gen would not wait for it (an unknown id counts as ended)
    DJ=$(par_ssh "sacct -j $DUAL_JOB -X -n -P -o JobName,State | head -n 1") || DJ=
    case $DJ in
      par_dual\|*) echo "par_chain: the earlier dual job $DUAL_JOB is: $DJ (par_dual is left out of this chain; par_gen waits for its end)" >&2 ;;
      *) echo "par_chain: job $DUAL_JOB is not a par_dual job of this account (sacct says '$DJ'): nothing was submitted" >&2; exit 1 ;;
    esac
  else
    par_ssh "test -s $P/nightgen/manifest.jsonl && test -s $P/nightgen/SPLIT.json" || echo "par_chain: warning: $P/nightgen/manifest.jsonl or SPLIT.json is missing: eval.corrfit_dual_run reads them by default, every par_dual task would fail (the rest of the chain does not need them)" >&2
  fi
  par_ssh "mkdir -p $OUT/logs $OUT/lists $OUT/out $OUT/arms $OUT/dual && printf '%s\n' s902000 s902004 s902008 > $SMOKE_SCENES"
fi
LAST=$((NSC - 1)); LASTD=$((NDUAL - 1))
# --time = 3 x the planned time of a task, rounded up (the stop rule of section 7: a task that exceeds 3 times its plan is cancelled and logged); the plan: par_pre < 0.2 h, par_dual 3.2 h in all (A2 item 8:
# 3.3, 4.2 with the 25 % margin; at most 350 s per task), par_gen < 0.1 h in all, smoke 484 s per scene, tier 1 1282 s per scene, tier 1b 1188 s + the carve surcharge per scene (A2 item 8: 7.4 h in all, 9.3 with
# the margin), each with the 25 % margin of section 7
J_PRE=$(submit par_pre "" "" 00:40:00 "<0.2" par_pre.sbatch)
SUBMITTED=" par_pre=$J_PRE"
if [ -n "$DUAL_JOB" ]; then
  J_DUAL=$DUAL_JOB                                                                                                   # submitted earlier, on its own: not submitted again, only waited for (afterany)
  SUBMITTED="$SUBMITTED par_dual=$J_DUAL(earlier)"
else
  J_DUAL=$(submit par_dual "afterok:$J_PRE" "0-$LASTD%16" 00:30:00 "3.3 (4.2 with margin)" par_dual.sbatch ARMS=$DUAL_ARMS SCENES=$SCENES)
  SUBMITTED="$SUBMITTED par_dual=$J_DUAL"
fi
J_GEN=$(submit par_gen "afterok:$J_PRE,afterany:$J_DUAL" "0-$LAST%16" 00:10:00 "<0.1" par_gen.sbatch)           # A4 item 2: when the dual job has ended, whatever its outcome (and only if par_pre passed)
SUBMITTED="$SUBMITTED par_gen=$J_GEN"
J_SMOKE=$(submit par_smoke "afterok:$J_GEN" "0-2%16" 00:30:00 "0.40 (0.50 with margin)" par_vol.sbatch TIER=smoke SCENES=$SMOKE_SCENES ARMS=T0,T6)
SUBMITTED="$SUBMITTED par_smoke=$J_SMOKE"
J_T1=$(submit par_vol_t1 "afterok:$J_SMOKE" "0-$LAST%16" 01:20:00 "7.48 (9.35 with margin)" par_vol.sbatch TIER=1 SCENES=$SCENES)
SUBMITTED="$SUBMITTED par_vol_t1=$J_T1"
J_T1B=$(submit par_vol_t1b "afterok:$J_T1" "0-$LAST%16" 01:20:00 "7.4 (9.3 with margin)" par_vol.sbatch TIER=1b SCENES=$SCENES)
SUBMITTED="$SUBMITTED par_vol_t1b=$J_T1B"
echo "JOBS par_pre=$J_PRE par_dual=$J_DUAL par_gen=$J_GEN par_smoke=$J_SMOKE par_vol_t1=$J_T1 par_vol_t1b=$J_T1B"
if [ -n "$DUAL_JOB" ]; then
  echo "CHAIN, one array at a time: par_pre $J_PRE -> (par_dual $J_DUAL, submitted earlier on its own, not part of this chain) -> par_gen $J_GEN -> par_smoke $J_SMOKE -> par_vol_t1 $J_T1 -> par_vol_t1b $J_T1B   (par_gen: afterok $J_PRE and afterany $J_DUAL; each other wave afterok of the one before)"
else
  echo "CHAIN, one array at a time: par_pre $J_PRE -> par_dual $J_DUAL -> par_gen $J_GEN -> par_smoke $J_SMOKE -> par_vol_t1 $J_T1 -> par_vol_t1b $J_T1B   (each afterok of the wave before; par_gen: afterok $J_PRE and afterany $J_DUAL)"
fi
echo "  (code $CODE, scratch $OUT, link farm $ORIG, results $OUT/out/<arm>__<cond>/B/..., dual $OUT/dual/<arm>/)"
if [ -n "$DUAL_JOB" ]; then
  echo "ONE background wait for the whole chain (par_dual $J_DUAL is not part of it; par_gen starts after its end):"
  echo "  bash $WAIT --chain $J_PRE,$J_GEN,$J_SMOKE,$J_T1,$J_T1B --max-minutes 110      (exit 4 = time budget used up: run the same command again)"
  echo "The dual job alone:  bash $WAIT --jobs $J_DUAL --ignore-fail --max-minutes 60"
else
  echo "ONE background wait for the whole chain:"
  echo "  bash $WAIT --chain $J_PRE,$J_DUAL,$J_GEN,$J_SMOKE,$J_T1,$J_T1B --max-minutes 110      (exit 4 = time budget used up: run the same command again)"
  echo "If a par_dual task fails (any final state but COMPLETED; a G5 STOP is not a failure) that command ends with exit 2 at its first poll, on every run, although par_gen still starts (afterany): then wait for the dual alone and for the rest:"
  echo "  bash $WAIT --jobs $J_DUAL --ignore-fail --max-minutes 60"
  echo "  bash $WAIT --chain $J_GEN,$J_SMOKE,$J_T1,$J_T1B --max-minutes 110"
  echo "The dual table needs par_pre and par_dual only:  bash $WAIT --chain $J_PRE,$J_DUAL --max-minutes 110"
fi
echo "then copy $OUT/out, $OUT/dual, $OUT/pre/g1.json, $OUT/pre/farm.json, $OUT/gates to the local scratch copy and run  python -m eval.par_dual_agg agg --dual-root <copy of dual> --out results/par_posereal  and"
echo "  python -m eval.par_posereal_agg agg --runs <copy of out> --g1 <copy of pre/g1.json> --out results/par_posereal"
if [ "$DRY" = 0 ]; then
  par_ssh "echo \"\$(date -Is) CHAIN SUBMITTED par_pre=$J_PRE par_dual=$J_DUAL${DUAL_JOB:+(earlier, on its own; par_gen waits for its end)} par_gen=$J_GEN par_smoke=$J_SMOKE par_vol_t1=$J_T1 par_vol_t1b=$J_T1B code $CODE (par_chain.sh)\" >> $OUT/STATUS.md" || echo "par_chain: warning: the STATUS.md line could not be appended (the jobs are submitted)" >&2
fi
