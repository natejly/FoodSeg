#!/bin/bash
# Submit one root of the full-plates stage 2 (eval.plates_threevol; CPU only) through scripts/bouchet/ptv.sbatch: an array of NSHARD tasks (one stride shard of the root's cells each), then ONE collector task
# that runs after the whole array has ended (--dependency=afterany: it also reports cells that failed or are missing).  Run from the repo root on this machine (only the allowed ssh form and `sbatch`; nothing
# runs on the login node but shell).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.  Prints one line: the two job ids.
#   bash scripts/bouchet/ptv_submit.sh CODE_DIR TAG [NSHARD] [DEPENDENCY]
#     TAG        smoke_val (the first 3 plates of the validation chain's list, 3 tasks)  |  val (95 plates)  |  s1_main (sealed-1 main, 285)  |  s1_v3b (sealed-1 v3b_nom, 285)
#                valrep2 | valrep3 (the chain roots of FROZEN1 on the validation repeat captures 2 and 3, 93 plates each, development data; roots $S/valrep/pipe/rep2 and rep3; scene lists results/valrep/val_plates_rep<R>_ok.txt)
#                smoke_valrep2 | smoke_valrep3 (the first 3 plates of that root's list, 3 tasks)
#     NSHARD     array size (default 3 / 32 / 60 / 60);  env MEM (12G), TL (05:00:00), CPUS (2) override the task size; env COLLECT_CODE=<deployed tree> runs the collector job (only) from that tree (default CODE_DIR); env EXTRA=--retry-errors redoes error cells (an infrastructure re-run, logged beforehand)
#     DEPENDENCY an sbatch --dependency string for the array, e.g. afterok:35960000
# Output below $S/fullplates/tv/<TAG> only; the chains' roots are only read.  Job ids are appended to $S/fullplates/JOBS.txt.
set -euo pipefail
CODE=${1:?code dir}; TAG=${2:?smoke_val|val|s1_main|s1_v3b|valrep2|valrep3|smoke_valrep2|smoke_valrep3}; NS=${3:-}; DEP=${4:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
MEM=${MEM:-12G}; TL=${TL:-05:00:00}; CPUS=${CPUS:-2}; TV=$S/fullplates/tv/$TAG; MAKE_LIST=""
case "$TAG" in
  smoke_val) ROOT=$S/valdev/main;            SCENES=$TV/scenes.txt;                                         VARIANT=iphone_v2; : "${NS:=3}"
             MAKE_LIST="head -3 $ROOT/lists/T2.txt | cut -f2 | xargs -n1 basename > $SCENES;" ;;
  val)       ROOT=$S/valdev/main;            SCENES=$CODE/results/valcap/val_plates_both.txt;               VARIANT=iphone_v2; : "${NS:=32}" ;;
  s1_main)   ROOT=$S/frozen/confirm/main;    SCENES=$CODE/results/confirm/sealed/lists/main/T2.txt;         VARIANT=iphone_v2; : "${NS:=60}" ;;
  s1_v3b)    ROOT=$S/frozen/confirm/v3b_nom; SCENES=$CODE/results/confirm/sealed/lists/v3b_nom/T2.txt;      VARIANT=v3b_nom;   : "${NS:=60}" ;;
  smoke_valrep2|smoke_valrep3)
             ROOT=$S/valrep/pipe/rep${TAG: -1}; SCENES=$TV/scenes.txt;                                  VARIANT=iphone_v2; : "${NS:=3}"
             MAKE_LIST="head -3 $ROOT/lists/T2.txt | cut -f2 | xargs -n1 basename > $SCENES;" ;;
  valrep2|valrep3)
             ROOT=$S/valrep/pipe/rep${TAG: -1}; SCENES=$CODE/results/valrep/val_plates_rep${TAG: -1}_ok.txt; VARIANT=iphone_v2; : "${NS:=32}" ;;
  *) echo "TAG must be smoke_val, val, s1_main, s1_v3b, valrep2, valrep3, smoke_valrep2 or smoke_valrep3" >&2; exit 2 ;;
esac
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
COLCODE=${COLLECT_CODE:-$CODE}      # env COLLECT_CODE: another deployed tree for the COLLECTOR job only (the array always runs from CODE_DIR; the scene list is CODE_DIR's, the run's)
REST="TAG=$TAG,ROOT=$ROOT,SCENES=$SCENES,VARIANT=$VARIANT,NSHARD=$NS,ARM=FROZEN1,CAP=T2,POSES=arkit"
COMMON="CODE=$CODE,$REST"; COMMON_COL="CODE=$COLCODE,$REST"
XRUN=""; [ -n "${EXTRA:-}" ] && XRUN=",EXTRA=$EXTRA"      # e.g. EXTRA=--retry-errors (no spaces, no commas); the array tasks only
$SSH bouchet "set -e; mkdir -p $S/fullplates/logs $TV; $MAKE_LIST test -s $SCENES; test -s $ROOT/lists/T2.txt; test -s $COLCODE/COMMIT
if [ -e $TV/CODE_COMMIT ] && [ \"\$(cat $TV/CODE_COMMIT)\" != \"\$(cat $CODE/COMMIT)\" ]; then echo \"$TV holds the code state \$(cat $TV/CODE_COMMIT), not \$(cat $CODE/COMMIT): use a fresh output root\" >&2; exit 3; fi
RUNJ=\$(sbatch --parsable --export=ALL,$COMMON$XRUN,KIND=run --array=0-$((NS - 1)) --job-name=ptv_run_$TAG --cpus-per-task=$CPUS --mem=$MEM --time=$TL $DEPARG $CODE/scripts/bouchet/ptv.sbatch)
COLJ=\$(sbatch --parsable --export=ALL,$COMMON_COL,KIND=collect,RUN_JOB=\$RUNJ --dependency=afterany:\$RUNJ --job-name=ptv_col_$TAG --cpus-per-task=1 --mem=4G --time=00:30:00 $COLCODE/scripts/bouchet/ptv.sbatch)
echo \"\$(date -Is) tag=$TAG code=\$(cat $CODE/COMMIT) nshard=$NS run=\$RUNJ collect=\$COLJ collector_code=\$(cat $COLCODE/COMMIT)\" >> $S/fullplates/JOBS.txt
echo \"tag $TAG: run array \$RUNJ (0-$((NS - 1))), collector \$COLJ\""
