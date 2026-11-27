#!/bin/bash
#SBATCH --job-name=s3df
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%A_%a.out
# SAM 3D x carve fusion on single-item orbit scans (eval/s3dfuse_run.py). Own snapshot $ROOT/code (never sync.sh). Restartable, sharded.
#   SET=mf3d|nv3d  KEYS=<keys file>  OUT=<dir name under $ROOT/out>  NSHARDS=N  sbatch --array=0-N-1 scripts/bouchet/s3dfuse_run.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse; CODE=$ROOT/code/pipeline
module load miniconda; source activate $P/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$P/data/metafood3d/preview/pylib:$ROOT/code:$CODE
case ${SET:?} in
  mf3d) SC=$P/data/metafood3d/e2e_scans/orbit; SAM=$P/data/sam3d_mf3d; GTM=$ROOT/gtmesh/mf3d; GTS=$P/data/sam3d_mf3d/gt;;
  nv3d) SC=$P/data/nv3d_e2e/scans/orbit; SAM=$P/data/nv3d_e2e/sam3d_orbit; GTM=$ROOT/gtmesh/nv3d; GTS=;;
esac
python -u -m eval.s3dfuse_run --scans $SC --sam-root $SAM --keys-file ${KEYS:?} --out $ROOT/out/${OUT:?} ${GTM:+--gtmesh $GTM} ${GTS:+--gtsurf $GTS} \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
