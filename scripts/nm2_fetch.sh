#!/bin/bash
# MAIN/namer2: copy what the arms need from the three T2 run trees of the FROZEN1 runs (read-only on the cluster) to the local data root:
#   crops (the five visibility-chosen 896 px views of every pass-A instance), the bundle meta.json of every scene, the A5 lists / names / retrieval files, the T2 scene list.
# Nothing here is ground truth.  Size: about 0.5 GB.  Run from anywhere; uses the one ssh form of CLAUDE.md (tar over ssh, no scp).
#   bash scripts/nm2_fetch.sh [val dev sealed]
set -euo pipefail
NM2=${NM2:-/home/nate/data/foodseg_main/namer2}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
declare -A ROOT=( [val]=$S/valdev/main [dev]=$S/frozen/dev [sealed]=$S/frozen/confirm/main [train]=${ROOT_TRAIN:-} )      # ROOT_TRAIN=<train frozen run root on the cluster> for the train set (stage 2)
SETS=${*:-val dev sealed}
for s in $SETS; do
  R=${ROOT[$s]:-}; [ -n "$R" ] || { echo "no root for set $s (train needs ROOT_TRAIN)" >&2; exit 64; }; D=$NM2/data/$s
  mkdir -p "$D/crops" "$D/a5"
  $SSH "cd $R/bundle/T2/sam && find . \\( -name '*_dim.jpg' -o -name meta.json \\) -print0 | tar cf - --null -T -" | tar xf - -C "$D/crops"
  for f in lists names retrieval; do $SSH "cat $R/a5/T2/$f.json" > "$D/a5/$f.json"; done
  $SSH "cat $R/lists/T2.txt" > "$D/T2_list.txt"
  echo "$(date -Is) fetched $s: $(find "$D/crops" -name '*_dim.jpg' | wc -l) crops from $R" | tee -a "$NM2/fetch.log"
done
