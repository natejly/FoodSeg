#!/bin/bash
# Deploy a COMMITTED state of this repo for the synthetic-sweep tasks of track MAIN/s3dfit (docs/S3D_FIT_METHODS.md 3.8) to $S/s3dfit/synth_cl/code_<sha8> (a fresh directory on scratch): `pipeline`, `scripts/bouchet` and the
# two task lists.  Then compares the sha256 of the files the sweep runs (the fit library first) between the committed file and the deployed one; any difference is an error.
#   bash scripts/bouchet/s3f_syn_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/s3dfit/synth_cl/code_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts/bouchet results/s3dfit/synth/cluster_tasks_A.tsv results/s3dfit/synth/cluster_tasks_B.tsv | gzip -1 \
  | $SSH bouchet "mkdir -p $S/s3dfit/synth_cl/logs && test ! -e $D && mkdir -p $D && tar -xz -C $D && echo $C > $D/COMMIT"
for f in pipeline/eval/s3dfit_fit.py pipeline/eval/s3dfit_synth.py pipeline/eval/s3deasy_fit.py pipeline/eval/splat_s3d/s3d_icp.py scripts/bouchet/s3f_syn.sbatch results/s3dfit/synth/cluster_tasks_A.tsv results/s3dfit/synth/cluster_tasks_B.tsv; do
  L=$(git show "$C:$f" | sha256sum | cut -d' ' -f1); R=$($SSH bouchet "sha256sum $D/$f" | cut -d' ' -f1)
  if [ "$L" != "$R" ]; then echo "SHA256 MISMATCH $f: committed $L deployed $R" >&2; exit 1; fi
  echo "sha256 identical $L $f"
done
echo "$D"
