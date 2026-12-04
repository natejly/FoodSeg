#!/bin/bash
# splatfuse: copy the SMALL result files (json / md / jpg sheets) from the cluster scratch to results/splat of the worktree.  bash scripts/bouchet/splat_collect.sh [what: A B C D tune all]
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
D=results/splat; mkdir -p $D/tune $D/A $D/B $D/C $D/D
W=${1:-all}
cp_json() { rsync -a -e "$SSH" --include='*/' --include='*.json' --exclude='*' "bouchet:$1/" "$2/"; }
if [ "$W" = tune ] || [ "$W" = all ]; then cp_json $S/splat/tune $D/tune; fi
if [ "$W" = A ] || [ "$W" = all ]; then for t in a1 a2 a3 a1_real; do mkdir -p $D/A/$t; rsync -a -e "$SSH" --include='*.json' --include='*.sheet.jpg' --exclude='*' "bouchet:$S/splat/A/$t/" "$D/A/$t/"; done; fi
if [ "$W" = B ] || [ "$W" = all ]; then rsync -a -e "$SSH" --include='*.json' --include='*.md' --include='*.txt' --include='*/' --include='*.jpg' --exclude='*.npz' --exclude='*.npy' --exclude='renders/' "bouchet:$S/splat/b/res/" "$D/B/res/" ; rsync -a -e "$SSH" --include='*.json' --include='s901000.novel.jpg' --include='s901002.novel.jpg' --include='s901007.novel.jpg' --include='s902004.novel.jpg' --exclude='*' "bouchet:$S/splat/b/sheet/" "$D/B/sheet/"; fi   # only the 4 pilot sheets are committed (the 40 sheets are 5.5 MB)
if [ "$W" = C ] || [ "$W" = all ]; then rsync -a -e "$SSH" --include='*.json' --include='*.md' --include='*.jpg' --exclude='*' "bouchet:$S/splat/c/score/" "$D/C/"; fi
if [ "$W" = D ] || [ "$W" = all ]; then rsync -a -e "$SSH" --include='*.json' --include='*.md' --exclude='*' "bouchet:$S/splat/d/" "$D/D/"; fi
du -sh $D
