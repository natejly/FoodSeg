#!/bin/bash
# Submit one covgap batch.  RUN ON THE CLUSTER LOGIN NODE (it only submits Slurm jobs; no python):
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'NAME=cvg_gate CELLS=<file> bash <CVG>/scripts/bouchet/cvg_submit.sh <CVG>'
#   env  NAME   batch name (output root $S/covgap/out/<NAME>, marker DONE_<NAME>)   CELLS  the cells file of the batch (work-stealing array over it; the prep job builds exactly the subset directories its cells point at)
#        NTASK  array workers (default 12)   NICE (default 1000)   RUN  run tree (default $S/voldial/code_387daffa, the UNMODIFIED tree of round 2b)   KNOBS (default $RUN/results/voldial/round1/inputs/knobs.json)
# Chain (every job name starts with cvg_):  cvg_prep (subset scan directories from the committed manifest, CPU)  ->  cvg_run (array, afterok prep; python -m eval.voldial_run cells of $RUN)
#   ->  cvg_done (afterany; eval.voldial_collect --mark writes $OUT/DONE_<NAME> or INCOMPLETE_<NAME>).  Job ids are appended to $S/covgap/JOBS.txt.
set -euo pipefail
CVG=${1:?CVG tree}; NAME=${NAME:?}; CELLS=${CELLS:?}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
RUN=${RUN:-$S/voldial/code_387daffa}; KNOBS=${KNOBS:-$RUN/results/voldial/round1/inputs/knobs.json}; NTASK=${NTASK:-12}; NICE=${NICE:-1000}
OUT=$S/covgap/out/$NAME; MANIFEST=$CVG/results/covgap/sim/inputs/subsets.tsv
mkdir -p $S/covgap/logs $OUT; touch $S/covgap/STATUS.log
echo "cells: $(grep -vc '^#' $CELLS) in $CELLS"
export RUN CELLS KNOBS OUT
PREPJ=$( export TREE=$CVG CMD="python -u -m eval.covgap_sim_prep --manifest $MANIFEST --cells $CELLS --sub-root $S/covgap/sub"; sbatch --parsable --export=ALL --job-name=cvg_prep --nice=$NICE --time=01:00:00 $CVG/scripts/bouchet/cvg_job.sbatch )
RUNJ=$( sbatch --parsable --export=ALL --array=0-$((NTASK-1)) --job-name=cvg_run --nice=$NICE --dependency=afterok:$PREPJ --kill-on-invalid-dep=yes $CVG/scripts/bouchet/cvg_cpu.sbatch )
DONEJ=$( export TREE=$RUN CMD="python -u -m eval.voldial_collect --root $OUT --lists $CELLS --mark $NAME"; sbatch --parsable --export=ALL --dependency=afterany:$RUNJ --job-name=cvg_done --nice=500 $CVG/scripts/bouchet/cvg_job.sbatch )
echo "prep $PREPJ, run $RUNJ (array 0-$((NTASK-1))), done marker job $DONEJ -> $OUT/DONE_$NAME"
echo "$(date -Is) name=$NAME cvg=$(cat $CVG/COMMIT) run_tree=$(cat $RUN/COMMIT) prep=$PREPJ run=$RUNJ done=$DONEJ cells=$CELLS" >> $S/covgap/JOBS.txt
