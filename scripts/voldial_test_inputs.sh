#!/bin/bash
# voldial_test_inputs.sh: the lists of the TEST scenes and of the five restored DEV scenes of EASY-single, for the one TEST event of amendment A7 (docs/VOL_DIAL.md A7; frozen choice results/voldial/frozen.json,
# committed BEFORE this script was run).  Runs LOCALLY (it only reads the cluster through short ssh calls; no python on the login node; no scp).  Run from the repo root.
#
#   bash scripts/voldial_test_inputs.sh OUTDIR        writes  OUTDIR/{tst,dvn,idk}_sids.txt  OUTDIR/lists/<name>.txt (the six lists of the scenes of all three groups)  OUTDIR/sam_lists/<capture>_sam.txt (tst + dvn scenes only)
#   groups:  tst = the 28 TEST scenes (the TEST rows of results/voldial/easy_split_v2.tsv);  dvn = the five DEV scenes restored by the re-draw (s998044 s998050 s998053 s998054 s998064; A7 item 7);
#            idk = three DEV scenes of rounds 1 to 2b for the identity check of the restricted F7 spec against the committed round-2b rows (no TEST scene, no SAM dump of its own)
# The lists are the final lists $S/mf3d/lists/all/{T0,T2,T6,v3b_nom_T0,v3b_nom_T2,v3b_nom_T6}.txt (they exist when lists/FINAL_OK does), filtered ON THE CLUSTER to the scene ids of the groups.
# NEVER prints or reads anything but ids, counts and paths: no output row of any scene is read.
set -euo pipefail
OUT=${1:?OUTDIR}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
SPLIT=results/voldial/easy_split_v2.tsv
IDK_SIDS="s998000 s998021 s998040"      # fixed here, before anything of them was re-run: an early apple (the identity gate's scene), and two others that are part of the 46 DEV scenes
mkdir -p "$OUT/lists" "$OUT/sam_lists"
test -s results/voldial/frozen.json || { echo "results/voldial/frozen.json missing: the freeze comes first"; exit 6; }
git log --oneline -1 -- results/voldial/frozen.json | grep -q . || { echo "results/voldial/frozen.json is not committed"; exit 6; }
awk -F'\t' 'NR>1 && $4=="TEST"{print $3}' $SPLIT | sort > "$OUT/tst_sids.txt"
printf '%s\n' s998044 s998050 s998053 s998054 s998064 | sort > "$OUT/dvn_sids.txt"
printf '%s\n' $IDK_SIDS | sort > "$OUT/idk_sids.txt"
# consistency with the split file
test "$(wc -l < "$OUT/tst_sids.txt")" -eq 28
for s in $(cat "$OUT/dvn_sids.txt" "$OUT/idk_sids.txt"); do awk -F'\t' -v s=$s 'NR>1 && $3==s && $4=="DEV"{f=1} END{exit !f}' $SPLIT || { echo "$s is not a DEV scene of $SPLIT"; exit 7; }; done
cat "$OUT/tst_sids.txt" "$OUT/dvn_sids.txt" "$OUT/idk_sids.txt" | sort > "$OUT/all_sids.txt"
test "$(sort -u "$OUT/all_sids.txt" | wc -l)" -eq "$(wc -l < "$OUT/all_sids.txt")"      # no scene in two groups
REGEX="^($(paste -sd'|' "$OUT/all_sids.txt"))\$"
$SSH bouchet "test -e $S/mf3d/lists/FINAL_OK" || { echo "lists/FINAL_OK does not exist on the cluster"; exit 3; }
for n in T0 T2 T6 v3b_nom_T0 v3b_nom_T2 v3b_nom_T6; do
  $SSH bouchet "awk -F'\t' '\$1 ~ /$REGEX/' $S/mf3d/lists/all/$n.txt | sort" > "$OUT/lists/$n.txt"
  cmp -s <(cut -f1 "$OUT/lists/$n.txt" | sort) "$OUT/all_sids.txt" || { echo "the scene set of list $n differs from the scenes of the groups"; exit 5; }
done
# the SAM-dump lists: iphone_v2 scans of the tst + dvn scenes only (the idk scenes already have a dump)
cat "$OUT/tst_sids.txt" "$OUT/dvn_sids.txt" | sort > "$OUT/dump_sids.txt"
for c in T0 T2 T6; do grep -F -w -f "$OUT/dump_sids.txt" "$OUT/lists/$c.txt" | awk -F'\t' '{print "EASY\t"$2}' > "$OUT/sam_lists/${c}_sam.txt"; test "$(wc -l < "$OUT/sam_lists/${c}_sam.txt")" -eq 33; done
echo "scenes: tst $(wc -l < "$OUT/tst_sids.txt"), dvn $(wc -l < "$OUT/dvn_sids.txt"), idk $(wc -l < "$OUT/idk_sids.txt"); sam_lists: $(wc -l < "$OUT/sam_lists/T0_sam.txt") scans per capture"
