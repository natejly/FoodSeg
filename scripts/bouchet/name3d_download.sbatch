#!/bin/bash
#SBATCH --job-name=name3d_dl
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d model downloads (docs/NAME_3D.md section 3): one directory per model under $S/name3d/models, hashes verified, nothing executed.  CPU only.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; M=$S/name3d/models
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline HF_HOME=$S/name3d/hf_home
dl() { (cd $CODE/pipeline && python -m eval.name3d_download --repo "$1" --out "$M/$2" "${@:3}"); rc=$?; echo "$(date -Is) dl $1 rc=$rc" | tee -a $S/name3d/STATUS.md; }
dl Qwen/Qwen3-VL-4B-Instruct qwen3vl_4b
dl Qwen/Qwen3-VL-2B-Instruct qwen3vl_2b
dl Qwen/Qwen3.5-2B qwen35_2b
dl openbmb/MiniCPM-V-4_6 minicpmv46
dl google/siglip2-so400m-patch14-384 siglip2_so400m
dl google/siglip2-base-patch16-384 siglip2_b16
dl timm/MobileCLIP2-S0-OpenCLIP mobileclip2_s0 --allow "open_clip_model.safetensors" "open_clip_config.json" "*.txt" "*.json"
dl timm/eva02_enormous_patch14_plus_clip_224.laion2b_s9b_b144k eva02e_clip --allow "open_clip_model.safetensors" "open_clip_config.json" "*.txt" "*.json"
dl BAAI/Uni3D uni3d --allow "modelzoo/uni3d-ti/model.pt" "modelzoo/uni3d-s/model.pt" "modelzoo/uni3d-b/model.pt" "modelzoo/uni3d-b-no-lvis/model.pt" "modelzoo/uni3d-l/model.pt" "README.md"
echo "NAME3D_DL_DONE $(date -Is)" | tee -a $S/name3d/STATUS.md
