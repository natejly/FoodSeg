#!/bin/bash
#SBATCH --job-name=posecorr
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Pose-correction benchmark on its own code copy $PROJ/pipeline_posecorr (never sync.sh). CFG = base | corr (MF3D A orbit, watertight non-bowl keys) | synth.
#   NSHARDS=10 sbatch --array=0-9 --export=ALL,NSHARDS=10,CFG=corr scripts/bouchet/posecorr.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/pipeline_posecorr; CODE=$ROOT/pipeline; O=$ROOT/out
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
SCANS=$PROJ/data/metafood3d/e2e_scans
case ${CFG:?} in
  base) python -u -m eval.mf3d_e2e_run $SCANS $O/base A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto --keys "$(cat $O/keys.txt)" --view-root $O/views_base --shard $T --nshards $N;;
  corr) python -u -m eval.mf3d_e2e_run $SCANS $O/corr A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto --pose-correct --keys "$(cat $O/keys.txt)" --view-root $O/views_corr --shard $T --nshards $N;;
  synth) S=($(ls -d $PROJ/data/synth/nvpilot_v3/{val,test}/scans/s*)); MY=(); for i in "${!S[@]}"; do [ $((i % N)) = $T ] && MY+=("${S[$i]}"); done
         python -u -m eval.posecorr_synth $O/synth_rows_$T.json "${MY[@]}" --work $O/synth_work_$T;;
esac
