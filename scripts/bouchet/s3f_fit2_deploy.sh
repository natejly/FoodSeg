#!/bin/bash
# Deploy a COMMITTED state of this repo for the CPU jobs of RUN 2 of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md amendment A4, stage 2d) to $S/s3dfit/stage2/code_run2_<sha8> (a fresh directory on scratch, never run 1's
# code_<sha8>): `git archive` of `pipeline`, `scripts/bouchet`, `scripts/tools` and the committed result folders the jobs read (`results/s3dfit/{inputs,ceil,stage2}` with `shape_input.json`, the T0 cells file and
# `item_rows.csv` of the earlier track).  NOT deployed: `results/voldial` (the held-out events' rows), anything `results/s3deasy/test*`, `data/`, `docs/`: the DEV path reads none of them and the script checks that they are
# absent.  Then compares the sha256 of the files the jobs run (the fit library first, the shape-input module and file, the run-2 scripts) between the committed file and the deployed one; any difference is an error.  A copy of
# s3f_fit_deploy.sh with the run-2 directory name and the run-2 log folder.  Without the owner's master socket NO ssh call is made (exit code 3).
#   bash scripts/bouchet/s3f_fit2_deploy.sh [COMMIT]      (run from the repo root on this machine; prints the code dir as the last line; a commit can be deployed once)
set -euo pipefail
if [ "$(ls "$HOME/.ssh/cm" 2>/dev/null | wc -l)" -eq 0 ] || ! ssh -O check -o ControlPath="$HOME/.ssh/cm/%r@%h:%p" bouchet >/dev/null 2>&1; then
  echo "no ssh master socket (the owner has to log in): no ssh call was made" >&2; exit 3
fi
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/s3dfit/stage2/code_run2_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
FILES="pipeline/eval/s3dfit_fit.py pipeline/eval/s3deasy_fit.py pipeline/eval/splat_s3d/s3d_icp.py pipeline/eval/s3f_core.py pipeline/eval/s3f_fitrun.py pipeline/eval/s3f_shapein.py pipeline/eval/s3f_q6.py pipeline/eval/s3f_vsil.py
       pipeline/eval/s3f_rows.py pipeline/eval/s3f_gates2b.py pipeline/tools/s3f_smoke.py pipeline/tools/s3f_mutants.py scripts/bouchet/s3f_fit2.sbatch results/s3dfit/stage2/cells_dev_fit.tsv results/s3dfit/stage2/fit_specs.json
       results/s3dfit/stage2/candidates.json results/s3dfit/stage2/shape_input.json results/s3deasy/item_rows.csv"
for f in $FILES; do git cat-file -e "$C:$f" 2>/dev/null || { echo "not in commit $C: $f (nothing was deployed)" >&2; exit 1; }; done          # BEFORE anything is sent: a missing file would leave a half-deployed directory that cannot be deployed again
git archive "$C" pipeline scripts/bouchet scripts/tools results/s3dfit/inputs results/s3dfit/ceil results/s3dfit/stage2 results/s3deasy/inputs/cells_stock_T0.tsv results/s3deasy/item_rows.csv | gzip -1 \
  | $SSH bouchet "mkdir -p $S/s3dfit/stage2/logs_run2 && test ! -e $D && mkdir -p $D && tar -xz -C $D && echo $C > $D/COMMIT"
$SSH bouchet "test ! -e $D/results/voldial && test -z \"\$(ls -d $D/results/s3deasy/test* 2>/dev/null)\" && test ! -e $D/data && echo 'no held-out material in the deployed tree'"
for f in $FILES; do
  L=$(git show "$C:$f" | sha256sum | cut -d' ' -f1); R=$($SSH bouchet "sha256sum $D/$f" | cut -d' ' -f1)
  if [ "$L" != "$R" ]; then echo "SHA256 MISMATCH $f: committed $L deployed $R" >&2; exit 1; fi
  echo "sha256 identical $L $f"
done
echo "$D"
