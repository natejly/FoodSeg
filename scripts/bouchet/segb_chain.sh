#!/bin/bash
# Submit the whole segbench chain (static --dependency=afterany links) and exit.  usage: bash segb_chain.sh <deployed code dir> ["gap lo hi"]
# gen[60] -> qa0 -> (regen1[15] -> qa1) -> (regen2 -> qa2) -> (regen3 -> qa3) -> finalize -> dump[4, GPU] -> final.  Regen/qa rounds are no-ops when nothing fails.
set -euo pipefail
CODE=${1:?code dir}; GAP=${2:-0.1 0.4}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; SB=$P/segbench; SCR=$CODE/scripts/bouchet/segb_stage.sbatch
mkdir -p $SB/logs $SB/state
rm -f $SB/DONE $SB/FAILED
sub() {  # round name dep stage extra-sbatch-opts...
  local r=$1 name=$2 dep=$3 stage=$4; shift 4
  sbatch --parsable --job-name=$name ${dep:+--dependency=afterany:$dep} --export=ALL,STAGE=$stage,CODE=$CODE,GAP="$GAP",ROUND=$r "$@" $SCR
}
CPU="--partition=day --cpus-per-task=2 --mem=12G --time=01:00:00"
GPU="--partition=gpu_rtx6000 --gpus=1 --cpus-per-task=8 --mem=32G"
g0=$(sub 0 segb_gen "" gen $GPU --time=01:30:00 --array=0-59%30); all="gen:$g0"
prev=$(sub 0 segb_qa0 $g0 qa $CPU); all="$all qa0:$prev"
for r in 1 2 3; do
  g=$(sub $r segb_regen$r $prev regen $GPU --time=03:00:00 --array=0-14); all="$all regen$r:$g"
  prev=$(sub $r segb_qa$r $g qa $CPU); all="$all qa$r:$prev"
done
f=$(sub 4 segb_fin $prev finalize $CPU); all="$all finalize:$f"
d=$(sub 4 segb_dump $f dump $GPU --mem=48G --time=02:00:00 --array=0-3); all="$all dump:$d"
z=$(sub 4 segb_final $d final --partition=day --cpus-per-task=1 --mem=4G --time=00:10:00); all="$all final:$z"
echo "$(date -Is) [chain] code $CODE gap '$GAP' submitted: $all" | tee -a $SB/STATUS.md
