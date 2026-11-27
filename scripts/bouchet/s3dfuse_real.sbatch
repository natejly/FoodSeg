#!/bin/bash
#SBATCH --job-name=s3dreal
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%j.out
# SAM 3D x carve fusion on the 2 real scans (4 item-scans). SAM=sam3d_real_more30 | sam3d_real_more | sam3d_real ; OUT=<name>. Own snapshot, never sync.sh.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse; CODE=$ROOT/code/pipeline
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt; REF=$P/results/metafood3d/e2e/runs/integrated_v1/real
module load miniconda; source activate $P/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$P/data/metafood3d/preview/pylib:$ROOT/code:$CODE
V=$ROOT/real_views; mkdir -p $V
for s in 20261017_213105_scan 20261017_212836_scan; do
  mkdir -p $V/$s; for n in rgb depth conf frames.jsonl meta.json smooth_depth; do [ -e $S/scans/$s/$n ] && ln -sfn "$(readlink -f $S/scans/$s/$n)" $V/$s/$n; done
  rm -rf $V/$s/masks $V/$s/lift.npz; cp -r $REF/$s/masks $V/$s/masks
done
python -u -m eval.s3dfuse_real --views $V --sam-root $P/data/${SAM:-sam3d_real_more30} --out $ROOT/out/${OUT:-real_more30} --max-views ${MAXV:-16}
