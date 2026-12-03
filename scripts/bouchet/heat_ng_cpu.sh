#!/bin/bash
# Nightgen heat chain, CPU part (submit only; resumable: every stage skips finished scenes; rerun after the dump / nightgen manifest has grown).
#   CODE=$P/heat/code_<sha8> bash heat_ng_cpu.sh
# J0 lists (eval.heat_ng lists: accepted scenes with a SAM 3 dump and no heat.json -> $P/heat/ng/lists/todo_field.txt, manifest.json) ->
# J1 baseline lift + volume (volseg_run --masks sam rung B on the dump = H0) -> J2 heat field (eval.heat_field --validate --gtlab).
# Outputs: $S/heat/ng/{out,field,cloud}.  GPU part: heat_ng_dump.sbatch.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; N=$S/heat/ng; L=$P/heat/ng/lists
mkdir -p $N $L
export CODE
sub() { sbatch --parsable --export=ALL "$@" $CODE/scripts/bouchet/heat_run.sbatch; }
export SHARDED=0 MOD=eval.heat_ng ARGS="lists --manifest $P/nightgen/manifest.jsonl --scans $S/nightgen/gen/scans --out $L --dump-root $N/dump --field-root $N/field"
J0=$(sub ${DEP:+--dependency=afterany:$DEP} --job-name=heat_ng_lists --cpus-per-task=1 --mem=4G --time=00:10:00)
export SHARDED=1 MOD=eval.volseg_run ARGS="--list $L/todo_field.txt --out $N/out --rungs B --masks sam --dump $N/dump --tag sam"
J1=$(sub --array=0-$((${NSH:-8}-1)) --dependency=afterok:$J0 --job-name=heat_ng_lift)
export MOD=eval.heat_field ARGS="--dump $N/dump --list $L/todo_field.txt --manifest $L/manifest.json --lift-root $N/out/sam/B/ngen --out $N/field --cache $N/cloud --validate --gtlab"
J2=$(sub --array=0-$((${NSH:-8}-1)) --dependency=afterok:$J1 --job-name=heat_ng_field)
export SHARDED=0 MOD=eval.volseg_gtinfo ARGS="--list $L/all.txt --out $N/gtinfo.json"
J3=$(sub --dependency=afterok:$J0 --job-name=heat_ng_gti)
# H6 sample pickles per split (eval.heat_h6_data build; scenes without a field are skipped with a FAIL line)
J4=""
for SPL in val test train; do
  export SHARDED=0 MOD=eval.heat_h6_data ARGS="build --field $N/field --runs $N/out/sam/B/ngen --gtinfo $N/gtinfo.json --manifest $L/manifest.json --list $L/$SPL.txt --out $N/h6/$SPL.pkl --frozen $P/heat/ng/frozen.json"
  J4="$J4 $(sub --dependency=afterok:$J2:$J3 --job-name=heat_ng_h6_$SPL --mem=16G)"
done
echo "$(date -Is) heat ng CPU chain submitted: lists $J0, lift $J1, field $J2, gtinfo $J3, h6 samples $J4 (code $CODE)" >> $P/heat/STATUS.md
echo $J0 $J1 $J2 $J3 $J4
