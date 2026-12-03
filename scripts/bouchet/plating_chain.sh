#!/bin/bash
# usage: chain.sh ARMS(quoted) PLATED   -- lists, gtinfo, qa+metrics, vol (array 4 per arm), analyze; prints job ids
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; C=$S/plating/code_a098b4f1
ARMS="$1"; PLATED=${2:-natural}
export CODE=$C ARMS PLATED
sb() { sbatch --parsable --export=ALL "$@" $C/scripts/bouchet/plating_cpu.sbatch; }
J1=$(STAGE=lists sb --job-name=plating_cpu); echo lists $J1
JQ=""; for a in $ARMS; do q=$(STAGE=qa ARM=$a sb --job-name=plating_cpu --dependency=afterany:$J1); m=$(STAGE=metrics ARM=$a sb --job-name=plating_cpu --dependency=afterany:$J1); JQ="$JQ:$q:$m"; echo qa/metrics $a $q $m; done
J2=$(STAGE=gtinfo sb --job-name=plating_cpu --dependency=afterany:$J1); echo gtinfo $J2
JV=""; for a in $ARMS; do v=$(STAGE=vol ARM=$a sb --job-name=plating_cpu --array=0-3 --dependency=afterok:$J2); JV="$JV:$v"; echo vol $a $v; done
J3=$(STAGE=analyze sb --job-name=plating_cpu --dependency=afterany${JV}${JQ}); echo analyze $J3
