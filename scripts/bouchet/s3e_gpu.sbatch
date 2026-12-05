#!/bin/bash
#SBATCH --job-name=s3e_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=500
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=03:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3deasy/logs/%x-%j.out
# GPU job of track MAIN/s3deasy (docs/S3D_EASY.md 0.9.4; 6 CPUs per GPU: the limit of the gpu_h200 partition): SAM 3 Objects, `pm` pointmap mode, on every view of VIEWS without an output yet, with the UNMODIFIED runner pipeline/eval/splat_s3d/run_sam3d.py (env $P/envs/sam3d,
# the call of scripts/bouchet/splat_s3d_gpu.sbatch).  ONE GPU job of this track at a time; logged in COORDINATION.md before submission.
#   env: CODE (deployed tree)  VIEWS (directory of view npz)  OUT (output directory, shared by the smoke job and the full job: finished views are skipped)  NAME (marker name)
#        SCENES (optional comma list: run only the views of these scenes, through a directory of symbolic links = the smoke test)  CHECK (1: after the run, require a finite closed mesh for 95 % of the views, else exit 3)
#   sbatch --export=ALL --job-name=s3e_smoke|s3e_full [--time=..] [--dependency=afterok:<smoke>] $CODE/scripts/bouchet/s3e_gpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; VIEWS=${VIEWS:?}; OUT=${OUT:?}; NAME=${NAME:?}; SCENES=${SCENES:-}; CHECK=${CHECK:-0}
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
mkdir -p $OUT
RUNV=$VIEWS
if [ -n "$SCENES" ]; then
  RUNV=$S/s3deasy/smoke_views_$NAME; rm -rf $RUNV; mkdir -p $RUNV
  for sc in $(echo $SCENES | tr ',' ' '); do for f in $VIEWS/*__${sc}__*.npz; do [ -e "$f" ] && ln -s $f $RUNV/; done; done
fi
NV=$(ls $RUNV/*.npz 2>/dev/null | wc -l)
echo "views to run: $NV in $RUNV (existing outputs are skipped)"
if [ "$NV" -eq 0 ]; then echo "no views"; echo "$(date -Is) $NAME no views in $RUNV" >> $S/s3deasy/STATUS.log; touch $S/s3deasy/FAILED_$NAME; exit 4; fi
cd $P/src/sam-3d-objects
S0=$(date +%s)
$PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $RUNV $OUT --modes pm
RC=$?
NOUT=$(for f in $RUNV/*.npz; do b=$(basename $f .npz); ls $OUT/${b}__pm.npz 2>/dev/null; done | wc -l)
echo "$(date -Is) s3e gpu job $NAME ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s views=$NV meshes=$NOUT" >> $S/s3deasy/STATUS.log
if [ "$RC" -eq 0 ] && [ "$CHECK" = 1 ]; then
  $PY $CODE/pipeline/tools/s3deasy_meshcheck.py --views $RUNV --out $OUT --min-frac 0.95 --json $S/s3deasy/meshcheck_$NAME.json
  RC=$?
  [ "$RC" -ne 0 ] && RC=3
fi
if [ "$RC" -eq 0 ]; then echo "views=$NV meshes=$NOUT finished=$(date -Is)" > $S/s3deasy/DONE_$NAME; else echo "rc=$RC views=$NV meshes=$NOUT $(date -Is)" > $S/s3deasy/FAILED_$NAME; fi
exit $RC
