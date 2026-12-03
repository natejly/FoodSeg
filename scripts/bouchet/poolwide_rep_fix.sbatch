#!/bin/bash
#SBATCH --job-name=poolwide_repfix
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: second patch pass for the closed copies that still had boundary edges, then index / CoACD / thumbnails of those only (tag rep_fix). env CODE
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; A=$S/poolwide/rep; F=$S/poolwide/rep_fix; mkdir -p $F
module load miniconda; source activate $P/envs/sam3d
export PYTHONPATH=$S/poolwide/pylib:$CODE/pipeline
cd $CODE/pipeline
python -m eval.poolwide_patch --src-root $A/meshes --sel x --dst-root $A/closed --fix-failed $A/patch_report.jsonl --report $F/patch_report_fixed.jsonl
python - <<'PY'
import json
rows = [json.loads(l) for l in open("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/rep_fix/patch_report_fixed.jsonl")]
sel = {r["category"] + "__" + r["inst"] for r in map(json.loads, open("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/rep/patch_report.jsonl")) if not r.get("closed")}
full = json.load(open("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/selection_rep.json"))["extra"]
json.dump({"extra": [c for c in full if c["key"] in sel]}, open("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/rep_fix/selection.json", "w"))
print(len(sel), "re-patched;", sum(bool(r.get("closed")) for r in rows if r["category"] + "__" + r["inst"] in sel), "closed now")
PY
source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
python -m eval.poolwide_add33 prep --selection $F/selection.json --out $F/selection_for_index.json
python $CODE/scripts/bouchet/mf3dplate_index.py --meshes $A/closed --xlsx $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --selection $F/selection_for_index.json --out $F/assets_raw.jsonl --up-axis Z --workers 4
python -m eval.poolwide_add33 post --index $F/assets_raw.jsonl --out $F/assets_add33.jsonl --tag v2_repaired --report $F/patch_report_fixed.jsonl
python -m synth.collision --assets $F/assets_add33.jsonl --cache $F/collision
python -m eval.poolwide_add33 collision --index $F/assets_add33.jsonl --cache $F/collision --out $F/collision_report_33.json
$P/blender/blender-4.2.1-linux-x64/blender -b --python $CODE/scripts/bouchet/mf3dplate_assets_render.py -- $F/assets_add33.jsonl $F/thumbs 384
python $CODE/scripts/bouchet/poolwide_sheet.py $F/assets_add33.jsonl $F/thumbs $F/sheet
echo DONE
