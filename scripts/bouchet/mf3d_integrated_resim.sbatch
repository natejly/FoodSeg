#!/bin/bash
#SBATCH --job-name=mf3d_intR
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# CPU re-score of the naming fix (segment.name_generic SAM-support rule + relative_names) from saved masks, on pipeline_integrated.
# MODE=mf3d: eval.mf3d_labels_resim on all 598 B scans (masks with name_px from e2e_scans_labels where present, else the robust_v1 masks).
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20,MODE=mf3d,OUT=<runs/integrated_v1/labels_resim/raw> scripts/bouchet/mf3d_integrated_resim.sbatch [--no-rename]
# MODE=real: eval.real_rename_replay on both real demo scans (plane + auto) from the labels_v1/real masks.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_integrated/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
R=$PROJ/results/metafood3d/e2e/runs
if [ "${MODE:-mf3d}" = mf3d ]; then
  python -u -m eval.mf3d_labels_resim $PROJ/data/metafood3d/e2e_scans $R/robust_v1/raw ${OUT:?} $PROJ/data/metafood3d/e2e_scans_integrated_resim \
    --masks-alt $PROJ/data/metafood3d/e2e_scans_labels --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
else
  SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt; O=${OUT:?}; mkdir -p $O
  for s in 20261017_212836_scan 20261017_213105_scan; do for vol in plane auto; do
    python -u -m eval.real_rename_replay $SCR/scans/$s $R/labels_v1/real/$s/masks $O/${s}_$vol.json --prompts "sweet potato,kiwi" --volume $vol \
      --view $SCR/views_integrated_replay/${s}_$vol > $O/${s}_$vol.log 2>&1 || tail -5 $O/${s}_$vol.log
  done; done
fi
