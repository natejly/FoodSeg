#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/mview/logs/%x-%j.out
# GPU run of run_meal with SAM 3 video tracking (eval.segmethods.mview_video).  env: CODE, LIST, OUT, VARIANT, KW (json)
# submit: sbatch --partition=gpu_devel,gpu_rtx6000,gpu_h100 --export=ALL ...
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; OUT=${OUT:?}; VARIANT=${VARIANT:?}; KW=${KW:-"{}"}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) OMP_NUM_THREADS=2
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
S0=$(date +%s)
python -u -m eval.segmethods.mview_video --list $LIST --out $OUT --variant $VARIANT --kw "$KW" --work /tmp/mview_video_$SLURM_JOB_ID
echo "$(date -Is) mview video $VARIANT job ${SLURM_JOB_ID:-} done wall $(( $(date +%s) - S0 ))s" >> $P/segbench/methods/mview/STATUS.md
