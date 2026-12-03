#!/bin/bash
# splatfuse stage B CPU chain on the login node (sbatch only).  bash splat_b_chain.sh CODE LIST
#   S24 : volseg_run replay of dump_s24 -> heat field -> scoring (sp2 scorers, outputs $S/splat/b/res)
#   N13 / N3 : volseg_run --masks seg (P0 dump replay, labels replaced by the seg arm) -> fixlift -> names / segbench / volume scoring
set -euo pipefail
CODE=$1; LIST=$2
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; B=$S/splat/b
MAN=$P/heat/manifest.json; CLOUD=$S/heat/cloud; GT=$P/volseg/gtinfo.json; P0DUMP=$S/sp2/base
export CODE SHARDED=1
# S24
export MOD=eval.volseg_run ARGS="--list $LIST --out $B/out --rungs B --masks sam --dump $B/dump_s24 --tag S24"
J1=$(sbatch --parsable --job-name=splat_b_vol_S24 --array=0-7 --export=ALL $CODE/scripts/bouchet/splat_cpu.sbatch)
export MOD=eval.heat_field ARGS="--dump $B/dump_s24 --list $LIST --manifest $MAN --lift-root $B/out/S24/B/segbench --out $B/field/S24 --cache $CLOUD"
J2=$(sbatch --parsable --job-name=splat_b_field_S24 --array=0-7 --dependency=afterany:$J1 --export=ALL $CODE/scripts/bouchet/splat_cpu.sbatch)
# N13, N3 (seg arms): replay of the P0 dump with the seg labels
JS=""
for TAG in N13 N3; do
  SEG=$B/segs_$(echo $TAG | tr 'A-Z' 'a-z')
  export MOD=eval.volseg_run ARGS="--list $LIST --out $B/out --rungs B --masks seg --dump $P0DUMP --seg-dir $SEG --tag $TAG"
  JS="$JS:$(sbatch --parsable --job-name=splat_b_vol_$TAG --array=0-7 --export=ALL $CODE/scripts/bouchet/splat_cpu.sbatch)"
done
export CODE LIST TAG=S24
sbatch --parsable --job-name=splat_b_score --dependency=afterany:$J2$JS --export=ALL $CODE/scripts/bouchet/splat_b_score.sbatch
