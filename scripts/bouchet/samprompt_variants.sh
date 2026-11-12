#!/bin/bash
# Submit SAM prompting variant dumps (eval.samprompt_dump) as 1 h jobs on any fast GPU partition (the 3 h rtx6000 queue waits hours).
#   bash samprompt_variants.sh LIST name1 'dump args 1'  name2 'dump args 2' ...      (login node; LIST under resume_samprompt/lists)
#   dumps land in $S/samprompt/dump_<name>; base = samlift dump of the default prompting.
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_samprompt; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
LIST=$1; shift; ARR=${ARR:-0-0}
while [ $# -gt 1 ]; do
  n=$1; a=$2; shift 2
  sbatch -J spd_$n -p gpu,gpu_h100,gpu_h200,gpu_b200 -t 1:00:00 --array=$ARR \
    --export=ALL,MOD=eval.samprompt_dump,ARGS="--base $S/samlift/dump --out $S/samprompt/dump_$n --list $R/lists/$LIST --deadline-min 48 --seed \${SLURM_ARRAY_TASK_ID:-0} $a" \
    $R/code/scripts/bouchet/samprompt_gpu.sbatch
done
