#!/bin/bash
#SBATCH -J oa_ingest
#SBATCH -p day
#SBATCH -c 8
#SBATCH --mem=24G
#SBATCH -t 04:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/ingest_%j.log
# Stage 1 (default): measure + filter + CoACD. Stage 2 (STAGE=preview): CPU Blender previews + sheets + colour check,
# then re-run ingest with the colour verdicts (STAGE=final). CPU only. EXTRA = extra ingest args (visual rejects).
set -u
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE_DIR:-$S/openassets/code}
STAGE=${STAGE:-measure}
cd "$CODE/pipeline"
PY=$P/envs/synth/bin/python
BL=$P/blender/blender-4.2.1-linux-x64/blender
OA=$S/openassets
case $STAGE in
  measure)
    $PY -m eval.openassets_ingest --raw $OA/raw --out $OA/index --collision-cache $OA/collision ;;
  preview)
    $BL -b --python eval/openassets_preview_bpy.py -- $OA/index/assets_open.jsonl $OA/preview \
        $OA/raw/polyhaven_hdri/studio_small_03/studio_small_03_2k.hdr ${SPP:-24} ${KINDS:-asset,dish,hdri,table}
    $PY -m eval.openassets_preview --index $OA/index/assets_open.jsonl --out $OA/preview ;;
  final)
    $PY -m eval.openassets_ingest --raw $OA/raw --out $OA/index --collision-cache $OA/collision \
        --colour-json $OA/preview/colour_check.json --visual-rejects $OA/preview/visual_rejects.json ;;
esac
echo "- $(date -Is) ingest stage $STAGE job $SLURM_JOB_ID finished rc=$?" >> $OA/STATUS.md
