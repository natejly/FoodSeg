#!/bin/bash
# Control of the overnight generation chain, run on the Bouchet login node (bash only).  NG_TAG=dry for the dry run.
#   bash nightgen_ctl.sh init <code dir> [deadline "2026-12-03T09:00:00-05:00"]   write $ND/config.env (dry: 2 slots, 2-scene queue, short wall)
#   bash nightgen_ctl.sh start                                                      submit one worker link per slot + the finisher
#   bash nightgen_ctl.sh status                                                     STATUS.md tail, queue, counts, manifest lines
#   bash nightgen_ctl.sh stop|resume                                                touch / remove $ND/STOP (resume: then `start` re-seeds any missing chain)
set -uo pipefail
CMD=${1:?init|start|status|stop|resume}; shift || true
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
NG_TAG=${NG_TAG:-}; ND=$P/nightgen${NG_TAG:+/$NG_TAG}; SD=$S/nightgen${NG_TAG:+/$NG_TAG}; PFX=nightgen${NG_TAG:+_$NG_TAG}
case $CMD in
init)
  CODE=${1:?code dir}; DL=${2:-2026-12-03T09:00:00-05:00}
  mkdir -p $ND $SD/state
  if [ -n "$NG_TAG" ]; then
    Q0=$P/nightgen/queue.jsonl   # dry run: the first crowded scene with 5+ items (hardest placement) and the first sparse one
    { grep '"layout": "crowded"' $Q0 | grep -m1 -E '"n_items": [5-8]\}' || grep -m1 '"layout": "crowded"' $Q0; grep -m1 '"layout": "sparse"' $Q0; } > $ND/queue.jsonl
    EXTRA="NSLOTS=2
WALL_MIN=45
TMAX_MIN=30
NEED_MIN=15"
  else EXTRA="NSLOTS=6"; fi
  cat > $ND/config.env <<C
CODE_DIR=$CODE
DEADLINE_EPOCH=$(date -d "$DL" +%s)
CAP_SCENES=${CAP_SCENES:-1000}
CAP_GB=${CAP_GB:-500}
EST_GB=${EST_GB:-0.5}
GAP="0.1 0.4"
$EXTRA
C
  cat $ND/config.env;;
start)
  source $ND/config.env; export NG_TAG
  for k in $(seq 0 $((NSLOTS-1))); do
    if [ -z "$(squeue -h -u $USER -n ${PFX}_w$k -t PD,R,CF -o %i)" ]; then
      export SLOT=$k; echo "slot $k: $(sbatch --parsable --job-name=${PFX}_w$k --export=ALL $CODE_DIR/scripts/bouchet/nightgen_worker.sbatch)"
    else echo "slot $k already queued/running"; fi
  done
  [ -z "$(squeue -h -u $USER -n ${PFX}_fin -t PD,R,CF -o %i)" ] && echo "fin: $(sbatch --parsable --job-name=${PFX}_fin --export=ALL $CODE_DIR/scripts/bouchet/nightgen_fin.sbatch)"
  echo "$(date -Is) [ctl] started by ctl start" >> $ND/STATUS.md;;
status)
  tail -${N:-25} $ND/STATUS.md; echo; squeue -u $USER -n $(for k in 0 1 2 3 4 5; do printf "%s_w%s," $PFX $k; done)${PFX}_fin -o '%.10i %.14j %.12P %.8T %.10M %R'
  echo; echo "manifest lines: $(wc -l < $ND/manifest.jsonl 2>/dev/null)  claims: $(ls $SD/state/claims 2>/dev/null | wc -l)  ready: $(ls $SD/state/ready 2>/dev/null | wc -l)  dead: $(ls $SD/state/dead 2>/dev/null | wc -l)  retry todo: $(ls $SD/state/retry 2>/dev/null | wc -l)"
  [ -e $ND/STOP ] && echo "STOP file present";;
stop)   touch $ND/STOP; echo "$(date -Is) [ctl] STOP touched" >> $ND/STATUS.md; echo STOP written;;
resume) rm -f $ND/STOP; echo "$(date -Is) [ctl] STOP removed" >> $ND/STATUS.md; echo removed;;
*) echo bad command; exit 2;;
esac
