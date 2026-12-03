#!/bin/bash
# samprompt2: CPU chain for one arm, run on the login node (sbatch only).  bash sp2_chain.sh CODE TAG DUMP LIST SET(A|B) [REF]
#   replay (volseg_run, 8-shard array) -> heat field (8-shard array) -> scoring job.   Prints the final job id.
set -euo pipefail
CODE=$1; TAG=$2; DUMP=$3; LIST=$4; SET=${5:-A}; REF=${6:-P0}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
if [ "$SET" = A ]; then MAN=$P/heat/manifest.json; CLOUD=$S/heat/cloud; elif [ "$SET" = T ]; then MAN=$P/heat/manifest.json; CLOUD=$S/heat/cloud_test; else MAN=$P/heat/ng/lists/manifest.json; CLOUD=$S/heat/ng/cloud; fi
export CODE SHARDED=1
export MOD=eval.volseg_run ARGS="--list $LIST --out $S/sp2/out --rungs B --masks sam --dump $DUMP --tag $TAG"
J1=$(sbatch --parsable --job-name=sp2_vol_$TAG --array=0-7 --export=ALL $CODE/scripts/bouchet/sp2_cpu.sbatch)
export MOD=eval.heat_field ARGS="--dump $DUMP --list $LIST --manifest $MAN --lift-root $S/sp2/out/$TAG/B/segbench --out $S/sp2/field/$TAG --cache $CLOUD"
J2=$(sbatch --parsable --job-name=sp2_field_$TAG --array=0-7 --dependency=afterany:$J1 --export=ALL $CODE/scripts/bouchet/sp2_cpu.sbatch)
export TAG DUMP LIST SET REF
sbatch --parsable --job-name=sp2_score_$TAG --dependency=afterany:$J2 --export=ALL $CODE/scripts/bouchet/sp2_score.sbatch
