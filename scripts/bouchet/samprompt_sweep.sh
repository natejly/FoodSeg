#!/bin/bash
# Submit one CPU 2D-score job per replay-level variant (no new SAM calls): bash samprompt_sweep.sh [DUMP] [LIST] [OUTDIR] [TAG]   (run on the login node)
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_samprompt; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
DUMP=${1:-$S/samlift/dump}; LIST=${2:-$R/lists/dev40.txt}; O=${3:-$S/samprompt/s2d}; TAG=${4:-}
mkdir -p $O
declare -A V=(
  [base]='{}'  [food_only]='{"names":"none"}'  [names_only]='{"food_thresh":2.0}'
  [food.5]='{"food_thresh":0.5}'  [food.2]='{"food_thresh":0.2}'  [name.4]='{"name_thresh":0.4}'  [food.5_name.4]='{"food_thresh":0.5,"name_thresh":0.4}'
  [mnc.3]='{"multi_name_cover":0.3}'  [aux_off]='{"aux":"off"}'
)
for k in "${!V[@]}"; do
  sbatch -J sp2d_$k --export=ALL,MOD=eval.samprompt_score,ARGS="--dump $DUMP --list $LIST --out $O/${TAG}${k}.json --kw '${V[$k]}'" $R/code/scripts/bouchet/samprompt_cpu.sbatch
done
