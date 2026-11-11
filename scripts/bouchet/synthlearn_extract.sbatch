#!/bin/bash
#SBATCH --job-name=slx
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
# Feature extraction (full-stack harness + synth_learn.features), restartable job array over scene shards.
#   sbatch --array=0-14 --export=ALL,SPLIT=train,SD=v3/train,NSHARDS=15 scripts/bouchet/synthlearn_extract.sbatch
#   SD = path under data/synth/ of the split's directory (holds scans/). Output $P/resume_synthlearn/feats/$SPLIT/.  Then merge:
#   (smoke: --export=ALL,SPLIT=smoke_val,SD=v3/val,ONLY="s000240 s000241")
#   python -m eval.synthlearn_extract --merge $P/resume_synthlearn/feats/$SPLIT
# Code = frozen harness snapshot REPO (resume_synthstack code, fecafac1) + synth_learn/ + eval/synthlearn_extract.py overlaid.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=${REPO:-$P/resume_synthlearn/repo_fs}; R=$P/resume_synthlearn
SPLIT=${SPLIT:?}; case "${SD:?}" in v3/*) D=$P/data/synth/nvpilot_v3/${SD#v3/};; *) D=$P/data/synth/$SD;; esac
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
mkdir -p $R/feats/$SPLIT $R/work/${SPLIT}_$T $R/logs
python -u -m eval.synthlearn_extract --split $SPLIT --scenes $D/scans --out $R/feats/$SPLIT --work $R/work/${SPLIT}_$T --ckpt $P/data/amodal_v3/run3b/model.pt --shard $T --nshards $N ${ONLY:+--only $ONLY}
