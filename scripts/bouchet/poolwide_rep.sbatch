#!/bin/bash
#SBATCH --job-name=poolwide_rep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=120G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: closed copies of the accepted open meshes (pymeshfix patch), index, CoACD, texture stats, CPU thumbnails. env CODE, SEL
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SEL=${SEL:?}; A=$S/poolwide/rep
module load miniconda; source activate $P/envs/sam3d
export PYTHONPATH=$S/poolwide/pylib:$CODE/pipeline
cd $CODE/pipeline
python -m eval.poolwide_patch --src-root $A/meshes --sel $SEL --dst-root $A/closed --report $A/patch_report.jsonl --workers 8
source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
python -m eval.poolwide_add33 prep --selection $SEL --out $A/selection_for_index.json
python $CODE/scripts/bouchet/mf3dplate_index.py --meshes $A/closed --xlsx $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --selection $A/selection_for_index.json --out $A/assets_raw.jsonl --up-axis Z --workers 4
python -m eval.poolwide_add33 post --index $A/assets_raw.jsonl --out $A/assets_add33.jsonl --tag v2_repaired --report $A/patch_report.jsonl
python -m synth.collision --assets $A/assets_add33.jsonl --cache $A/collision
python -m eval.poolwide_add33 collision --index $A/assets_add33.jsonl --cache $A/collision --out $A/collision_report_33.json
$P/blender/blender-4.2.1-linux-x64/blender -b --python $CODE/scripts/bouchet/mf3dplate_assets_render.py -- $A/assets_add33.jsonl $A/thumbs 384
python $CODE/scripts/bouchet/poolwide_sheet.py $A/assets_add33.jsonl $A/thumbs $A/sheet
echo DONE
