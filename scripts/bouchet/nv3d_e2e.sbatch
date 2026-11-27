#!/bin/bash
#SBATCH --job-name=nv3d_e2e
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# NutritionVerse-3D end-to-end benchmark (own code copy $CODE, data $ROOT). Stages (arg 1), one shard per array task, NSHARDS=array size:
#   render   NV-3D meshes -> fake ARKit scans $ROOT/scans/{orbit,top1}          (mf3d_to_scan --nv3d-assets)
#   render_d same with depth sigma 2.8 mm (synth.lidar) -> $ROOT/scans_d, then drift views (eval.nv3d_drift) are made by stage `drift`
#   drift    (single task) $ROOT/scans_d -> $ROOT/scans_dd/orbit (perturb_poses, translation RMS 4-21 mm)
#   A        oracle names + GT masks run_meal: NAME=<run> SC=<scans root> VARIANTS=orbit,top1 EXTRA="--volume auto --shell-mm 0 [--pose-correct]"
#            -> $ROOT/runs/<NAME>/A/<variant>/<key>.json and symlink views $ROOT/views/<NAME>
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$P/pipeline_nv3d_eval}; ROOT=${ROOT:-$P/data/nv3d_e2e}
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE/pipeline
SH=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSHARDS:-1}; AS=$P/data/synth/assets_nv.jsonl
case $1 in
render)   python -u -m eval.mf3d_to_scan --nv3d-assets $AS --out $ROOT/scans --shard $SH --nshards $NS ;;
render_d) python -u -m eval.mf3d_to_scan --nv3d-assets $AS --out $ROOT/scans_d --depth-noise 0.0028 --shard $SH --nshards $NS ;;
drift)    python -u -m eval.nv3d_drift $ROOT/scans_d $ROOT/scans_dd ;;
A)        python -u -m eval.mf3d_e2e_run ${SC:-$ROOT/scans} $ROOT/runs/$NAME A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --view-root $ROOT/views/$NAME --shard $SH --nshards $NS \
            --variants ${VARIANTS:-orbit,top1} $EXTRA ;;
esac
