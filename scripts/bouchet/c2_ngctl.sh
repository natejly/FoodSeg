#!/bin/bash
# CONFIRM-2 clone of scripts/bouchet/ng2_ctl.sh (tools/seal2_clones.py: the original text with the path / prefix substitutions of RULES, nothing else; checked by tests/test_seal2_clones.py)
# Control of the nightgen2 chain, run on the Bouchet login node (bash only).  NG2_TAG=dry for a dry run.
#   bash ng2_ctl.sh init <code dir>            write $ND/config.env and copy the queue (dry: first 2 scenes of the queue, short wall)
#   bash ng2_ctl.sh start                      submit the ONE ng2_gen array (cap %6) and the finisher (only what is not queued yet)
#   bash ng2_ctl.sh status | stop | resume
#   bash ng2_ctl.sh targets <confirm> <val> <train>   set the accepted-PLATE-scene targets (config.env) and the sets_done file (a target of 0 = that set is not generated); then `start` to (re)start the chain
# PLATES ONLY (docs/POOL_WIDENING.md section 10): targets count accepted plate scenes.  Current setting after the owner's priority change: CONFIRM 200, val 0, train 0 (val / train are NOT started automatically).
set -uo pipefail
CMD=${1:?init|start|status|stop|resume}; shift || true
export NG2_TAG=${NG2_TAG:-}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
ND=$S/seal2/ng${NG2_TAG:+/$NG2_TAG}; PFX=c2${NG2_TAG:+_$NG2_TAG}
case $CMD in
init)
  CODE=${1:?code dir}; mkdir -p $ND/state
  if [ -n "$NG2_TAG" ]; then
    head -${DRY_N:-2} $S/seal2/plan/queue.jsonl > $ND/queue.jsonl
    EXTRA="NARRAY=2
CAP_RUN=2
WALL_MIN=45
TMAX_MIN=30
NEED_MIN=15
TARGET_CONFIRM=${DRY_N:-2}
TARGET_VAL=0
TARGET_TRAIN=0"
  else EXTRA="NARRAY=${NARRAY:-30}
CAP_RUN=6
TARGET_CONFIRM=${TARGET_CONFIRM:-270}
TARGET_VAL=${TARGET_VAL:-0}
TARGET_TRAIN=${TARGET_TRAIN:-0}"; fi
  cat > $ND/config.env <<C
CODE_DIR=$CODE
DEADLINE_EPOCH=$(date -d "${DL:-2026-12-10T09:00:00-05:00}" +%s)
CAP_GB=${CAP_GB:-350}
EST_GB=${EST_GB:-0.4}
GAP="0.1 0.4"
VARIANTS=v3b_nom
VARIANTS_HIGH=v3b_high
HIGH_SETS="confirm val"
$EXTRA
C
  cat $ND/config.env;;
start)
  source $ND/config.env; export NG2_TAG
  if [ -z "$(squeue -h -u $USER -n ${PFX}_gen -t PD,R,CF -o %i | head -1)" ]; then
    echo "gen array: $(sbatch --parsable --job-name=${PFX}_gen --array=0-$((NARRAY-1))%$CAP_RUN --export=ALL $CODE_DIR/scripts/bouchet/c2_gen.sbatch)"
  else echo "gen array already queued/running"; fi
  [ -z "$(squeue -h -u $USER -n ${PFX}_fin -t PD,R,CF -o %i | head -1)" ] && echo "fin: $(sbatch --parsable --job-name=${PFX}_fin --export=ALL $CODE_DIR/scripts/bouchet/c2_fin.sbatch)"
  echo "$(date -Is) [ctl] started" >> $ND/STATUS.md;;
status)
  tail -${N:-25} $ND/STATUS.md; echo; squeue -u $USER -n ${PFX}_gen,${PFX}_fin -o '%.12i %.12j %.12P %.8T %.10M %R'
  pc() { grep '"status": "accepted"' $ND/manifest.jsonl 2>/dev/null | grep '"dish": "plate"' | grep -c "\"set\": \"$1\""; }
  bc() { grep '"status": "accepted"' $ND/manifest.jsonl 2>/dev/null | grep '"dish": "bowl"' | grep -c "\"set\": \"$1\""; }
  source $ND/config.env 2>/dev/null
  echo "accepted PLATE scenes (what the targets count): confirm $(pc confirm)/${TARGET_CONFIRM:-?}  val $(pc val)/${TARGET_VAL:-?}  train $(pc train)/${TARGET_TRAIN:-?}   | accepted bowl scenes (not counted): confirm $(bc confirm)"
  echo "manifest lines: $(wc -l < $ND/manifest.jsonl 2>/dev/null)  claims: $(ls $ND/state/claims 2>/dev/null | wc -l)  ready: $(ls $ND/state/ready 2>/dev/null | wc -l)  dead: $(ls $ND/state/dead 2>/dev/null | wc -l)  retry todo: $(ls $ND/state/retry 2>/dev/null | wc -l)  sets done: $(cat $ND/sets_done 2>/dev/null | tr '\n' ' ')"
  [ -e $ND/STOP ] && echo "STOP file present";;
targets)
  [ $# -eq 3 ] || { echo "usage: targets <confirm> <val> <train>"; exit 2; }
  cp -p $ND/config.env $ND/config.env.bak_$(date +%s)
  sed -i -E "/^TARGET_(CONFIRM|VAL|TRAIN)=/d" $ND/config.env
  printf 'TARGET_CONFIRM=%s\nTARGET_VAL=%s\nTARGET_TRAIN=%s\n' "$1" "$2" "$3" >> $ND/config.env
  : > $ND/sets_done
  for pair in "confirm $1" "val $2" "train $3"; do set -- $pair; n=$(grep '"status": "accepted"' $ND/manifest.jsonl 2>/dev/null | grep '"dish": "plate"' | grep -c "\"set\": \"$1\""); [ "$n" -ge "$2" ] && echo $1 >> $ND/sets_done; done
  echo "targets set; sets_done now: $(cat $ND/sets_done | tr '\n' ' ')"; grep '^TARGET' $ND/config.env
  echo "$(date -Is) [ctl] targets set: $(grep '^TARGET' $ND/config.env | tr '\n' ' ')" >> $ND/STATUS.md;;
stop)   touch $ND/STOP; echo "$(date -Is) [ctl] STOP touched" >> $ND/STATUS.md; echo STOP written;;
resume) rm -f $ND/STOP; echo "$(date -Is) [ctl] STOP removed" >> $ND/STATUS.md; echo removed;;
*) echo bad command; exit 2;;
esac
