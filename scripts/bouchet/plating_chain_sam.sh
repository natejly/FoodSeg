P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; C=$S/plating/code_a098b4f1
export CODE=$C ARMS='tidy natural heaped' SET=sam TAG=sam_
sb() { sbatch --parsable --job-name=plating_cpu --export=ALL "$@" $C/scripts/bouchet/plating_cpu.sbatch; }
G=$(STAGE=gtinfo sb); echo gtinfo $G
JV=""; for a in tidy natural heaped; do v=$(STAGE=volsam ARM=$a sb --array=0-3 --dependency=afterok:$G); JV="$JV:$v"; echo volsam $a $v; done
A1=$(STAGE=analyze PLATED=natural sb --dependency=afterany$JV); echo analyze natural $A1
A2=$(STAGE=analyze PLATED=heaped sb --dependency=afterany:$A1); echo analyze heaped $A2
