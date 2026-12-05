#!/bin/bash
# Submit one batch of volume-dial cells (docs/VOL_DIAL.md).  RUN ON THE CLUSTER LOGIN NODE (it only submits Slurm jobs; no python):
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'NAME=r1 CELLS=<file> KNOBS=<file> bash <CODE>/scripts/bouchet/vd_submit.sh <CODE>'
#   env  NAME   batch name (output root $S/voldial/out/<NAME>, marker DONE_<NAME>)       CELLS  cells file (eval.voldial_common format)     KNOBS  knobs file
#        NTASK  work-stealing workers (default 20)   OPTS  extra eval.voldial_run cells options (--force-all, --allow-test FILE)   NICE (default 1000)
#        REAL   1: also run the four real cells for every knob set named in REALKNOBS (default "stock"), job vd_real, outputs $S/voldial/out/<NAME>/real
# Chain (every job name starts with vd_):  vd_run (array NTASK, work-stealing over CELLS)  ->  vd_done (afterany: writes the marker $OUT/DONE_<NAME> or INCOMPLETE_<NAME> with eval.voldial_collect --mark).
# Job ids are appended to $S/voldial/JOBS.txt.
set -euo pipefail
CODE=${1:?CODE}; NAME=${NAME:?NAME}; CELLS=${CELLS:?CELLS}; KNOBS=${KNOBS:?KNOBS}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
OUT=$S/voldial/out/$NAME; NTASK=${NTASK:-20}; NICE=${NICE:-1000}; OPTS=${OPTS:-}
mkdir -p $S/voldial/logs $OUT; touch $S/voldial/STATUS.log
SB=$CODE/scripts/bouchet
echo "cells: $(grep -vc '^#' $CELLS) in $CELLS"
export CODE CELLS KNOBS OUT OPTS
RUNJ=$( sbatch --parsable --export=ALL --array=0-$((NTASK-1)) --job-name=vd_run --nice=$NICE $SB/vd_cpu.sbatch )
DONEJ=$( export CMD="python -u -m eval.voldial_collect --root $OUT --lists $CELLS --mark $NAME"; sbatch --parsable --export=ALL --dependency=afterany:$RUNJ --job-name=vd_done --nice=500 $SB/vd_job.sbatch )
REALJ=""
if [ "${REAL:-0}" = 1 ]; then
  mkdir -p $OUT/real
  NK=$(echo "${REALKNOBS:-stock}" | wc -w)
  REALJ=$( export CMD='K=$(echo "'"${REALKNOBS:-stock}"'" | cut -d" " -f$((SLURM_ARRAY_TASK_ID/2+1))); SC=$(echo "20261017_212836_scan 20261017_213105_scan" | cut -d" " -f$((SLURM_ARRAY_TASK_ID%2+1))); python -u -m eval.voldial_run real --scan '$P'/geom_real/scans/$SC --masks-from '$P'/geom_real/masks --knobs '$KNOBS' --knob $K --out '$OUT'/real --work '$S'/voldial/work/real_${SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID}'
           sbatch --parsable --export=ALL --array=0-$((2*NK-1)) --job-name=vd_real --nice=500 $SB/vd_job.sbatch )
fi
echo "run $RUNJ (array 0-$((NTASK-1))), done marker job $DONEJ -> $OUT/DONE_$NAME, real $REALJ"
echo "$(date -Is) name=$NAME code=$(cat $CODE/COMMIT) run=$RUNJ done=$DONEJ real=$REALJ cells=$CELLS" >> $S/voldial/JOBS.txt
