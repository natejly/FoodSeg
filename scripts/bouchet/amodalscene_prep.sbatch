#!/bin/bash
#SBATCH --job-name=amsc_prep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=05:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%A_%a.out
# Separator training rows. SCANS=<dir with scans/ and specs/> OUT=name NSHARDS=24 sbatch --array=0-23 scripts/bouchet/amodalscene_prep.sbatch
# Harness (frozen snapshot) + amodal_scene; output rows $SCR/$OUT/<scene>.npz, work dir deleted per scene (work under scratch).
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2; SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/snap:$ROOT/code/pipeline:$ROOT/snap/pipeline:$ROOT/snap/pipeline/eval/sam3d_test:$ROOT/snap/pipeline/eval/sam3d_real/improve
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
T=${SLURM_ARRAY_TASK_ID:-0}
cd $ROOT/code/pipeline
python -u eval/amodalscene_prep.py --scans ${SCANS:?}/scans --out $SCR/${OUT:?} --work $SCR/work/${OUT}_$T --ckpt $P/data/amodal_v3/run3b/model.pt --shard $T --nshards ${NSHARDS:-1} ${XARGS:-}
