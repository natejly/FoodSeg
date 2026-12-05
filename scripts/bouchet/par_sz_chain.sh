#!/bin/bash
# Submit the size supplement of the posereal study (docs/POSE_REALISTIC.md amendments A6 and A7) as ONE dependency chain, one array at a time (at most 16 tasks of it at once), and print the job ids and the waits:
#     par_sz_pre -> par_sz_dev (afterok) -> par_sz_rf (afterok) -> par_sz_c0 -> par_sz_g -> par_sz_vrf -> par_sz_vg
#     pre-flight    rehearsal + gate G6     S285 v1 scenes under RF   C0, 16 scenes  S285 under G   V95 v1 scenes under RF   V95 under G (all 95 scenes)
# Every job is CPU only, 4 CPUs / 24 GB, partition day, --nice=2000, 2 BLAS threads (the header of par_sz.sbatch / par_sz_pre.sbatch), arrays with %16.  Everything is read-only except $S/par/sz.
# A7: RF runs on the recipe-v1 scenes only (142 of S285, 50 of V95), G on every scene (285 and 95), C0 on the 16 pinned scenes; the run lists are per set and condition (par_sz_pre writes them), and an array is sized for its
# full list (a stratum or scene that fails the pre-flight leaves empty tasks at the end, which succeed).
# Dependencies.  par_sz_dev is afterok par_sz_pre and par_sz_rf is afterok par_sz_dev: a failed pre-flight or a G6 STOP (the dev task exits 3) cancels everything after it (--kill-on-invalid-dep=yes).  The later arrays
# par_sz_c0, par_sz_g, par_sz_vrf and par_sz_vg are each afterany of the array before them, so that a failed task of one array does not cancel the next, AND afterok of par_sz_dev: without that second dependency they would
# start behind a CANCELLED par_sz_rf (afterany is satisfied by a cancelled job) and the rule "a G6 STOP cancels every later array" would not hold.  The stop rule of A7 item 6 (par_sz_rf above 20 task-hours: the later
# arrays are cancelled and the planner decides) is the BUDGET_JOB / BUDGET_H guard of par_sz.sbatch: the tasks of c0, g, vrf and vg end at once with exit 7.
# `--after ID` makes the FIRST job wait afterany for job ID (the planner's entry, so that nothing runs beside an earlier chain).
# Runs on THIS machine; every ssh call goes through the shared lock (par_lib.sh), one short call at a time.  No python runs on the login node.  The variables are exported in the remote shell and passed with --export=ALL
# (comma lists break `sbatch --export=a=b,...`).
#
#   bash scripts/bouchet/par_sz_chain.sh [--dry-run] [--after JOBID] CODE_DIR        CODE_DIR = what scripts/bouchet/par_deploy.sh printed ($S/par/code_<sha8>)
#
# --dry-run prints every sbatch command and one `[plan]` line per job (name, array, CPUs, memory, time limit, planned task-hours, nice, dependency) on stderr, the waits on stdout, and makes no ssh call.
# The plan (STATUS_SZ.md section 3 and A7 item 6: measured seconds per scan, local x 1.7 for the cluster): a task runs CHUNK scenes x 2 captures x its conditions, about 20 minutes (RF: 10 scans of 117 s; G: 20 scans of
# 55 s; dev: one plate, 4 scans, about 6 minutes; C0: 8 scans of about 150 s); --time is three times the planned task time (A3 item 13), taken at the heavier-plate case.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
DRY=0; CODE=; AFTER=; AFTER_SET=0
while [ $# -gt 0 ]; do
  case $1 in
    --dry-run) DRY=1 ;;
    --after) [ $# -ge 2 ] || { echo "par_sz_chain: --after needs a job id" >&2; exit 64; }; AFTER=$2; AFTER_SET=1; shift ;;
    --after=*) AFTER=${1#--after=}; AFTER_SET=1 ;;
    -*) echo "par_sz_chain: unknown option $1 (the recipe policy of stage SZ-1 is superseded by amendment A7: its rule is the default)" >&2; exit 64 ;;
    *) [ -z "$CODE" ] || { echo "par_sz_chain: two code dirs given" >&2; exit 64; }; CODE=$1 ;;
  esac
  shift
done
[[ $CODE =~ ^$S/par/code_[0-9a-f]{8}$ ]] || { echo "usage: par_sz_chain.sh [--dry-run] [--after JOBID] CODE_DIR   (CODE_DIR = $S/par/code_<sha8>, printed by par_deploy.sh)" >&2; exit 64; }
# an empty or non-numeric id is an error, never a silent start without the dependency
[ "$AFTER_SET" = 0 ] || [[ $AFTER =~ ^[0-9]+$ ]] || { echo "par_sz_chain: --after takes a numeric job id, got '$AFTER'" >&2; exit 64; }
OUT=$S/par/sz
WAIT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/scripts/tools/cluster_wait.sh
[ -f "$WAIT" ] || echo "par_sz_chain: warning: $WAIT not found (the other session's worktree): use scripts/tools/cluster_wait.sh of branch worktree-state-of-work-and-fixes" >&2
SUBMITTED=
trap 'echo "par_sz_chain: stopped. Submitted so far:${SUBMITTED:- none}. If an ssh call failed during a submission that job may exist too: check with  squeue -u \$USER -h -o \"%i %j %T\"  through par_ssh before resubmitting; cancel with scancel <ids> (through par_ssh)." >&2' ERR

# Sizes of the run lists and the chunks.  CHUNK scenes per array task; the arrays are sized for the full lists (S285: 285 scenes, 142 of them recipe v1; V95: 95 scenes, 50 of them recipe v1; the C0 subset: 16 scenes).
N_D21=21; N_C0=16; N_S285=285; N_S285_V1=142; N_V95=95; N_V95_V1=50
CH_D21=1; CH_RF=5; CH_C0=4; CH_G=10; CH_VRF=5; CH_VG=10        # G runs about twice as fast as RF (refinement refused early), so its tasks take twice the scenes
arr() { echo "0-$(( ($1 + $2 - 1) / $2 - 1 ))%16"; }       # arr N CHUNK -> 0-<last>%16

hdr() {   # hdr SCRIPT OPTION -> the value of `#SBATCH --OPTION=...` in the script's header (read from the scripts next to this one: plan and deploy the same revision)
  grep -m1 "^#SBATCH --$2=" "$HERE/$1" | sed 's/^[^=]*=//'
}

submit() {   # submit NAME DEPENDENCY ARRAY TIME TASK_HOURS SCRIPT [VAR=value ...]  -> prints the job id (DRY_<name> in a dry run); the [plan] line goes to stderr
             # DEPENDENCY: empty, or a Slurm dependency list (all items must be satisfied): afterany:ID or afterok:ID,afterany:ID
  local name=$1 dep=$2 arr=$3 tl=$4 th=$5 script=$6; shift 6
  local opts="--parsable --job-name=$name --time=$tl --export=ALL"
  [ -n "$dep" ] && opts="$opts --dependency=$dep --kill-on-invalid-dep=yes"
  [ -n "$arr" ] && opts="$opts --array=$arr"
  local cmd="export CODE=$CODE OUT=$OUT $*; sbatch $opts $CODE/scripts/bouchet/$script"
  local depdesc="first"; [ -n "$dep" ] && { depdesc=${dep//:/ }; depdesc=${depdesc//,/, }; }       # afterok:1,afterany:2 -> "afterok 1, afterany 2"
  echo "[plan] $name | array ${arr:-none} | $(hdr "$script" cpus-per-task) CPU / $(hdr "$script" mem) | --time $tl | planned $th task-hours | nice $(hdr "$script" nice) | $depdesc" >&2
  if [ "$DRY" = 1 ]; then echo "[dry-run] ssh bouchet '$cmd'" >&2; echo "DRY_$name"; return 0; fi
  local jid
  jid=$(par_ssh "$cmd") || { echo "par_sz_chain: the ssh call of the submission of $name failed" >&2; return 1; }
  jid=${jid%%;*}
  [[ $jid =~ ^[0-9]+$ ]] || { echo "par_sz_chain: sbatch of $name returned '$jid'" >&2; return 1; }
  echo "$jid"
}

if [ "$DRY" = 0 ]; then
  N=$(par_ssh "test -s $CODE/COMMIT && test -f $CODE/scripts/bouchet/par_sz.sbatch && test -f $CODE/scripts/bouchet/par_sz_pre.sbatch && test -f $CODE/pipeline/eval/par_size.py && test -f $CODE/pipeline/eval/par_size_agg.py && test -s $CODE/pipeline/eval/par_size_g6_ref.csv && test -s $S/lowring/lists/plates21.txt && test -s $P/volseg/lists/all.txt && test -d $S/par/orig/T0/scans && test -d $S/par/orig/T2/scans && echo deployed") || N=missing
  [ "${N//[[:space:]]/}" = deployed ] || { echo "par_sz_chain: the deploy at $CODE does not hold the par_size files, or the lowring list / DEV-40 list / D21 link farm ($S/par/orig) that the rehearsal reads is missing (deploy a commit that has the files: scripts/bouchet/par_deploy.sh)" >&2; exit 1; }
  if [ -n "$AFTER" ]; then              # the job to wait for must exist (an unknown id would be rejected by sbatch or counted as ended)
    DJ=$(par_ssh "sacct -j $AFTER -X -n -P -o JobName,State | head -n 1") || DJ=
    [ -n "$DJ" ] || { echo "par_sz_chain: job $AFTER is unknown to sacct: nothing was submitted" >&2; exit 1; }
    echo "par_sz_chain: the first job waits afterany for job $AFTER: $DJ" >&2
  fi
  par_ssh "mkdir -p $OUT/logs $OUT/lists $OUT/out $OUT/gates $OUT/work $OUT/pre" || { echo "par_sz_chain: could not create $OUT" >&2; exit 1; }
fi
# --time = 3 x the planned task time (A3 item 13), taken at the heavier-plate case (nightgen2 plates hold 4.2 items against 3.1 on D21: the plan x 1.3, about 26 minutes) and rounded up: 01:20:00 for the five big arrays,
# 00:30:00 for the dev tasks (4 scans, about 6 minutes), 01:00:00 for pre; planned task-hours: A7 item 6 (from the seconds measured in the rehearsal)
J_PRE=$(submit par_sz_pre "${AFTER:+afterany:$AFTER}" "" 01:00:00 "0.3 (760 scans of G1)" par_sz_pre.sbatch)
SUBMITTED=" par_sz_pre=$J_PRE"
J_DEV=$(submit par_sz_dev "afterok:$J_PRE" "$(arr $N_D21 $CH_D21)" 00:30:00 "2 (D21: 84 scans)" par_sz.sbatch SET=D21 CONDS=RF,G CAPS=T0,T2 CHUNK=$CH_D21 GATE=g6)
SUBMITTED="$SUBMITTED par_sz_dev=$J_DEV"
J_RF=$(submit par_sz_rf "afterok:$J_DEV" "$(arr $N_S285_V1 $CH_RF)" 01:20:00 "9 (S285, the 142 recipe-v1 scenes under RF: 284 scans)" par_sz.sbatch SET=S285 CONDS=RF CAPS=T0,T2 CHUNK=$CH_RF)
SUBMITTED="$SUBMITTED par_sz_rf=$J_RF"
BUD="BUDGET_JOB=par_sz_rf BUDGET_H=20"
J_C0=$(submit par_sz_c0 "afterany:$J_RF,afterok:$J_DEV" "$(arr $N_C0 $CH_C0)" 01:20:00 "1.4 (the 16 pinned scenes of S285: 32 scans)" par_sz.sbatch SET=S285 CONDS=C0 CAPS=T0,T2 CHUNK=$CH_C0 LIST=$OUT/lists/S285.C0.run.txt $BUD)
SUBMITTED="$SUBMITTED par_sz_c0=$J_C0"
J_G=$(submit par_sz_g "afterany:$J_C0,afterok:$J_DEV" "$(arr $N_S285 $CH_G)" 01:20:00 "9 (S285, all 285 scenes under G: 570 scans)" par_sz.sbatch SET=S285 CONDS=G CAPS=T0,T2 CHUNK=$CH_G $BUD)
SUBMITTED="$SUBMITTED par_sz_g=$J_G"
J_VRF=$(submit par_sz_vrf "afterany:$J_G,afterok:$J_DEV" "$(arr $N_V95_V1 $CH_VRF)" 01:20:00 "3.5 (V95, the 50 recipe-v1 scenes under RF: 100 scans)" par_sz.sbatch SET=V95 CONDS=RF CAPS=T0,T2 CHUNK=$CH_VRF $BUD)
SUBMITTED="$SUBMITTED par_sz_vrf=$J_VRF"
J_VG=$(submit par_sz_vg "afterany:$J_VRF,afterok:$J_DEV" "$(arr $N_V95 $CH_VG)" 01:20:00 "3 (V95, all 95 scenes under G: 190 scans)" par_sz.sbatch SET=V95 CONDS=G CAPS=T0,T2 CHUNK=$CH_VG $BUD)
SUBMITTED="$SUBMITTED par_sz_vg=$J_VG"
echo "JOBS par_sz_pre=$J_PRE par_sz_dev=$J_DEV par_sz_rf=$J_RF par_sz_c0=$J_C0 par_sz_g=$J_G par_sz_vrf=$J_VRF par_sz_vg=$J_VG"
echo "CHAIN, one array at a time: par_sz_pre $J_PRE${AFTER:+ (afterany $AFTER)} -> par_sz_dev $J_DEV (afterok pre) -> par_sz_rf $J_RF (afterok dev) -> par_sz_c0 $J_C0 -> par_sz_g $J_G -> par_sz_vrf $J_VRF -> par_sz_vg $J_VG   (c0, g, vrf, vg: afterany the array before AND afterok $J_DEV)"
echo "  (code $CODE, scratch $OUT, link farm $OUT/orig, run lists $OUT/lists, results $OUT/out/<set>/<capture>__<cond>/<scene>.json + side/, G1 record $OUT/pre/g1_sz.json + scenes_sz.tsv, G6 records $OUT/gates, status $OUT/STATUS.md)"
echo "ONE background wait for the FIRST DELIVERY (pre-flight, rehearsal with G6, S285 recipe-v1 scenes under RF):"
echo "  bash $WAIT --chain $J_PRE,$J_DEV,$J_RF --max-minutes 115      (exit 4 = time budget used up: run the same command again)"
echo "If a par_sz_rf task fails (any final state but COMPLETED) that command ends with exit 2 although c0 / g / vrf / vg still start (afterany): then wait for the array alone:  bash $WAIT --jobs $J_RF --ignore-fail --max-minutes 115"
echo "ONE background wait for the REST (C0 subset, S285 under G, V95 recipe-v1 scenes under RF, V95 under G):"
echo "  bash $WAIT --chain $J_C0,$J_G,$J_VRF,$J_VG --max-minutes 115      (a failed task ends it with exit 2: then  bash $WAIT --jobs $J_C0,$J_G,$J_VRF,$J_VG --ignore-fail --max-minutes 115)"
echo "then copy $OUT/out, $OUT/pre, $OUT/lists, $OUT/gates, $OUT/STATUS.md to the local scratch copy and run  python -m eval.par_size_agg agg --root <copy of out> --pre <copy of pre> --d21-scenes <copy of lists/D21.run.txt> --sealed-rows <MAIN rows_items.csv at 8e9187b6> [--szp-rows <MAIN/sizepolicy items csv>] --out results/par_posereal/size"
if [ "$DRY" = 0 ]; then
  par_ssh "echo \"\$(date -Is) CHAIN SUBMITTED par_sz_pre=$J_PRE${AFTER:+(afterany $AFTER)} par_sz_dev=$J_DEV par_sz_rf=$J_RF par_sz_c0=$J_C0 par_sz_g=$J_G par_sz_vrf=$J_VRF par_sz_vg=$J_VG code $CODE (par_sz_chain.sh)\" >> $OUT/STATUS.md" || echo "par_sz_chain: warning: the STATUS.md line could not be appended (the jobs are submitted)" >&2
fi
