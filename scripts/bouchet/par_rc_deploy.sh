#!/bin/bash
# Deploy stage 2a of track PAR/recon (docs/RECON_ANATOMY.md) to $S/par/rc, in three short calls through the shared lock (par_lib.sh):
#   1. MAIN's `pipeline` at commit 505ec6de (a `git archive` made locally in $SCR, never committed) -> $S/par/rc/main_505ec6de  (once; left alone when it exists)
#   2. the T0 cells file of MAIN (the file `git show` of the same commit exported locally in $SCR) -> $S/par/rc/inputs/cells_stock_T0.tsv
#   3. this module and its sbatch, as committed in COMMIT (default HEAD), flat -> $S/par/rc/code_<sha8>   (a flat directory: it is sys.path[0] of the script, so nothing else of this repository can shadow a library)
#   bash scripts/bouchet/par_rc_deploy.sh [COMMIT]      prints the code dir, the MAIN dir and the cells file
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
cd "$HERE/../.."
C=$(git rev-parse --short=8 "${1:-HEAD}")
R=$S/par/rc; D=$R/code_$C; M=$R/main_505ec6de
SCR=/home/nate/data/foodseg_par/recon/r2a
test -s $SCR/main_505ec6de.tar && test -s $SCR/cells_stock_T0.tsv
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git show "$C:pipeline/eval/par_rc_anatomy.py" > "$TMP/par_rc_anatomy.py"
git show "$C:scripts/bouchet/par_rc_anat.sbatch" > "$TMP/par_rc_anat.sbatch"
tar -cf "$TMP/code.tar" -C "$TMP" par_rc_anatomy.py par_rc_anat.sbatch
NPY=$(tar -tf $SCR/main_505ec6de.tar | grep -c '^pipeline/.*\.py$' || true)
echo "local: code $C, MAIN archive with $NPY python files under pipeline/"
# 1. MAIN's tree (pipeline only), once
par_ssh_stdin "mkdir -p $R/logs $R/inputs $R/out && if test -e $M/COMMIT; then echo 'main tree exists: left alone'; else mkdir -p $M && tar -x -C $M pipeline && echo 505ec6de7e247c18739272a5e4af80783d57dbc4 > $M/COMMIT && echo 'main tree extracted'; fi" 300 < $SCR/main_505ec6de.tar
# 2. the cells file
par_ssh_stdin "cat > $R/inputs/cells_stock_T0.tsv && test -s $R/inputs/cells_stock_T0.tsv" 60 < $SCR/cells_stock_T0.tsv
# 3. this code, flat, one directory per commit
par_ssh_stdin "test ! -e $D && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && test -s $D/par_rc_anatomy.py && test -s $D/par_rc_anat.sbatch" 60 < "$TMP/code.tar"
# checks: counts and checksums (nothing of this runs python)
par_ssh "echo remote main py files: \$(find $M/pipeline -name '*.py' | wc -l); wc -l $R/inputs/cells_stock_T0.tsv; sha256sum $D/par_rc_anatomy.py $D/par_rc_anat.sbatch $R/inputs/cells_stock_T0.tsv; cat $D/COMMIT" 60
sha256sum "$TMP/par_rc_anatomy.py" "$TMP/par_rc_anat.sbatch" $SCR/cells_stock_T0.tsv
echo "$D"; echo "$M"; echo "$R/inputs/cells_stock_T0.tsv"
