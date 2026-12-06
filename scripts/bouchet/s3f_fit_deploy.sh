#!/bin/bash
# Deploy a COMMITTED state of this repo for the CPU jobs of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md A3.1: the fits and the environment gate run on the cluster) to $S/s3dfit/stage2/code_<sha8> (a fresh
# directory on scratch): `git archive` of `pipeline`, `scripts/bouchet`, `scripts/tools` and the committed result folders the jobs read (`results/s3dfit/{inputs,ceil,stage2}`, the T0 cells file and `item_rows.csv` of the earlier track).
# NOT deployed: `results/voldial` (the held-out events' rows), anything `results/s3deasy/test*`, `data/`, `docs/`: the DEV path reads none of them and the script checks that they are absent.  Then compares the sha256 of the files
# the jobs run (the fit library first) between the committed file and the deployed one; any difference is an error.
#   bash scripts/bouchet/s3f_fit_deploy.sh [COMMIT]      (run from the repo root on this machine; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/s3dfit/stage2/code_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts/bouchet scripts/tools results/s3dfit/inputs results/s3dfit/ceil results/s3dfit/stage2 results/s3deasy/inputs/cells_stock_T0.tsv results/s3deasy/item_rows.csv | gzip -1 \
  | $SSH bouchet "mkdir -p $S/s3dfit/stage2/logs && test ! -e $D && mkdir -p $D && tar -xz -C $D && echo $C > $D/COMMIT"
$SSH bouchet "test ! -e $D/results/voldial && test -z \"\$(ls -d $D/results/s3deasy/test* 2>/dev/null)\" && test ! -e $D/data && echo 'no held-out material in the deployed tree'"
for f in pipeline/eval/s3dfit_fit.py pipeline/eval/s3deasy_fit.py pipeline/eval/splat_s3d/s3d_icp.py pipeline/eval/s3f_core.py pipeline/eval/s3f_fitrun.py pipeline/eval/s3f_q6.py pipeline/eval/s3f_vsil.py pipeline/eval/s3f_rows.py \
         pipeline/tools/s3f_smoke.py pipeline/tools/s3f_mutants.py scripts/bouchet/s3f_fit.sbatch results/s3dfit/stage2/cells_dev_fit.tsv results/s3deasy/item_rows.csv; do
  L=$(git show "$C:$f" | sha256sum | cut -d' ' -f1); R=$($SSH bouchet "sha256sum $D/$f" | cut -d' ' -f1)
  if [ "$L" != "$R" ]; then echo "SHA256 MISMATCH $f: committed $L deployed $R" >&2; exit 1; fi
  echo "sha256 identical $L $f"
done
echo "$D"
