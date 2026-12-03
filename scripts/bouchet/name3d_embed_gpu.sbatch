#!/bin/bash
#SBATCH --job-name=name3d_embed
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d arms C and D1 (docs/NAME_3D.md): image-text retrieval over instance views (SigLIP 2 via transformers, MobileCLIP2 via an isolated open_clip) then Uni3D point-cloud retrieval.
#   env: CODE  SPLIT  OUT  [STEPS="embed uni3d"]  [QSET unused]  [B0 N3D]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; : "${SPLIT:?}"; : "${OUT:?}"
B0=${B0:-$S/name3d/b0}; N3D=${N3D:-$S/name3d/bundle_dev}; M=$S/name3d/models; OC=$S/name3d/envs/oc_site; STEPS=${STEPS:-embed uni3d}
mkdir -p $OUT
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} PYTHONPATH=$CODE/pipeline:$OC
cd $CODE/pipeline
if [[ " $STEPS " == *" embed "* ]]; then
  python -u -m eval.name3d_embed --b0 $B0 --n3d $N3D --out $OUT --split $SPLIT --emb siglip2_so400m=$M/siglip2_so400m --emb siglip2_b16=$M/siglip2_b16
  rc=$?; echo "$(date -Is) name3d_embed siglip2 $SPLIT rc=$rc" | tee -a $S/name3d/STATUS.md
  python -u -m eval.name3d_embed --b0 $B0 --n3d $N3D --out $OUT --split $SPLIT --openclip mobileclip2_s0=$M/mobileclip2_s0
  rc=$?; echo "$(date -Is) name3d_embed mobileclip2 $SPLIT rc=$rc" | tee -a $S/name3d/STATUS.md
fi
if [[ " $STEPS " == *" uni3d "* ]]; then
  python -u -m eval.name3d_uni3d --b0 $B0 --n3d $N3D --out $OUT --split $SPLIT --uni3d $M/uni3d --clip $M/eva02e_clip --templates $S/name3d/repos/uni3d_src/data/templates.json --sizes ti,s,b,l --variants uni3d-b-no-lvis:b
  rc=$?; echo "$(date -Is) name3d_uni3d $SPLIT rc=$rc" | tee -a $S/name3d/STATUS.md
fi
echo "NAME3D_EMBED_DONE $(date -Is)" | tee -a $S/name3d/STATUS.md
