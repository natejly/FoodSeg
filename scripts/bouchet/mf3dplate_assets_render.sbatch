#!/bin/bash
#SBATCH --job-name=mf3dp_assetrender
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:25:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%j.out
# env CODE
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
OUT=$S/mf3dplate/assets_sheet
$P/blender/blender-4.2.1-linux-x64/blender -b --python ${CODE:?}/scripts/bouchet/mf3dplate_assets_render.py -- $P/mf3dplate/assets_mf3d.jsonl $OUT/thumbs 384
