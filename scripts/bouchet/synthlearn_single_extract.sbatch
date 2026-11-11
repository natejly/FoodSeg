#!/bin/bash
#SBATCH --job-name=slsx
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
# EXTRACT-ONLY features on single-item scans (no learned model, no scoring), frozen harness repo_fs + eval/synthlearn_single_extract.py overlaid.
#   sbatch --array=0-7 --export=ALL,SET=mf3d,NSHARDS=8 scripts/bouchet/synthlearn_single_extract.sbatch      # MF3D held-out 63  -> feats/single_mf3d
#   sbatch --array=0-7 --export=ALL,SET=nv,NSHARDS=8   scripts/bouchet/synthlearn_single_extract.sbatch      # NV-3D clean 99    -> feats/single_nv3d
#   smoke: --export=ALL,SET=mf3d,OUTNAME=smoke_single_mf3d,ONLY="Avocado__avocado_3 Bagel__bagel_1"
#   merge: sbatch --dependency=afterany:<array> --export=ALL,SET=mf3d,MERGE=1 scripts/bouchet/synthlearn_single_extract.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=${REPO:-$P/resume_synthlearn/repo_fs}; R=$P/resume_synthlearn
case ${SET:?} in
  mf3d) SC=$P/data/metafood3d/e2e_scans/orbit; KEYS="--keys $P/resume_carve/out/keys_mf3d_heldout.txt"; OUT=${OUTNAME:-single_mf3d};;
  nv)   SC=$P/data/nv3d_e2e/scans/orbit; KEYS=""; OUT=${OUTNAME:-single_nv3d};;
esac
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "${MERGE:-0}" = 1 ]; then python -u -m eval.synthlearn_single_extract --merge $R/feats/$OUT; exit 0; fi
mkdir -p $R/feats/$OUT $R/work/${OUT}_$T $R/logs
python -u -m eval.synthlearn_single_extract --kind $SET --scans $SC $KEYS --out $R/feats/$OUT --work $R/work/${OUT}_$T --ckpt $P/data/amodal_v3/run3b/model.pt --shard $T --nshards $N ${ONLY:+--only $ONLY}
