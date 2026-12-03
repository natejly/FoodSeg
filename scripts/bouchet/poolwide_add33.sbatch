#!/bin/bash
#SBATCH --job-name=poolwide_add
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: index + CoACD + texture stats + CPU Blender thumbnails of the 33 extra meshes. env CODE=<code dir>
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; A=$S/poolwide/${TAG:-add33}
module load miniconda; source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python -m eval.poolwide_add33 prep --selection ${SEL:-$S/poolwide/selection_33.json} --out $A/selection_for_index.json
python $CODE/scripts/bouchet/mf3dplate_index.py --meshes $A/meshes --xlsx $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --selection $A/selection_for_index.json --out $A/assets_add33_raw.jsonl --up-axis Z --workers 4
python -m eval.poolwide_add33 post --index $A/assets_add33_raw.jsonl --out $A/assets_add33.jsonl
python -m synth.collision --assets $A/assets_add33.jsonl --cache $A/collision
python -m eval.poolwide_add33 collision --index $A/assets_add33.jsonl --cache $A/collision --out $A/collision_report_33.json
python $CODE/scripts/bouchet/mf3dplate_assets_sheet.py $A/assets_add33.jsonl $A/thumbs $A/sheet_pre || true
$P/blender/blender-4.2.1-linux-x64/blender -b --python $CODE/scripts/bouchet/mf3dplate_assets_render.py -- $A/assets_add33.jsonl $A/thumbs 384
python $CODE/scripts/bouchet/mf3dplate_assets_sheet.py $A/assets_add33.jsonl $A/thumbs $A/sheet
echo DONE
