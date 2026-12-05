#!/bin/bash
#SBATCH --job-name=s3e_run
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=500
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3deasy/logs/%x-%j.out
# GPU job of track MAIN/s3deasy (docs/S3D_EASY.md 0.9.4; 6 CPUs per GPU: the limit of the gpu_h200 partition): SAM 3 Objects, `pm` pointmap mode, with the UNMODIFIED runner pipeline/eval/splat_s3d/run_sam3d.py (env
# $P/envs/sam3d; the call of scripts/bouchet/splat_s3d_gpu.sbatch).  ONE GPU job of this track at a time; logged in COORDINATION.md before submission.  Two stages in ONE allocation (one wait in the queue):
#   stage SMOKE (when SMOKE_SCENES is set): the views of those scenes -> $S/s3deasy/smoke_out, then the mesh check (a finite closed mesh for 95 % of the views, else exit 3 and NOTHING of the full run starts), then the
#                 extent-scaled volume check on the CPU (tools.s3deasy_smoke_volume in the thesis environment; its result is logged, a failure of this check does not stop the run);
#   stage FULL   (unless FULL=0): every view of VIEWS without an output yet -> $S/s3deasy/sam3d_out (the runner skips finished views, so a re-submission resumes).
#   env: CODE (deployed tree)  VIEWS (directory of view npz)  [SMOKE_SCENES comma list]  [FULL=1]
#   sbatch --export=ALL -p gpu_h100,gpu_h200 --nice=500 --time=04:00:00 $CODE/scripts/bouchet/s3e_gpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; VIEWS=${VIEWS:?}; SMOKE_SCENES=${SMOKE_SCENES:-}; FULL=${FULL:-1}
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
LOG=$S/s3deasy/STATUS.log
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "$(date -Is) s3e job ${SLURM_JOB_ID:-} started on $(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)" >> $LOG

stage() {   # stage NAME RUNV OUT CHECK
  local NAME=$1 RUNV=$2 OUT=$3 CHECK=$4 NV NOUT RC S0
  mkdir -p $OUT
  NV=$(ls $RUNV/*.npz 2>/dev/null | wc -l)
  echo "stage $NAME: $NV views in $RUNV -> $OUT (existing outputs are skipped)"
  if [ "$NV" -eq 0 ]; then echo "no views"; echo "$(date -Is) $NAME no views in $RUNV" >> $LOG; touch $S/s3deasy/FAILED_$NAME; return 4; fi
  S0=$(date +%s)
  ( cd $P/src/sam-3d-objects && $PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $RUNV $OUT --modes pm )
  RC=$?
  NOUT=$(for f in $RUNV/*.npz; do b=$(basename $f .npz); ls $OUT/${b}__pm.npz 2>/dev/null; done | wc -l)
  echo "$(date -Is) s3e gpu stage $NAME job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s views=$NV meshes=$NOUT" >> $LOG
  if [ "$RC" -eq 0 ] && [ "$CHECK" = 1 ]; then
    $PY $CODE/pipeline/tools/s3deasy_meshcheck.py --views $RUNV --out $OUT --min-frac 0.95 --json $S/s3deasy/meshcheck_$NAME.json
    RC=$?
    [ "$RC" -ne 0 ] && RC=3
  fi
  if [ "$RC" -eq 0 ]; then echo "views=$NV meshes=$NOUT finished=$(date -Is)" > $S/s3deasy/DONE_$NAME; else echo "rc=$RC views=$NV meshes=$NOUT $(date -Is)" > $S/s3deasy/FAILED_$NAME; fi
  return $RC
}

rm -f $S/s3deasy/DONE_s3e_smoke $S/s3deasy/FAILED_s3e_smoke $S/s3deasy/DONE_s3e_full $S/s3deasy/FAILED_s3e_full
if [ -n "$SMOKE_SCENES" ]; then
  RUNV=$S/s3deasy/smoke_views; rm -rf $RUNV; mkdir -p $RUNV
  for sc in $(echo $SMOKE_SCENES | tr ',' ' '); do for f in $VIEWS/*__${sc}__*.npz; do [ -e "$f" ] && ln -s $f $RUNV/; done; done
  stage s3e_smoke $RUNV $S/s3deasy/smoke_out 1 || { echo "SMOKE FAILED: the full run is not started"; exit 3; }
  ( module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline OMP_NUM_THREADS=1
    cd $CODE/pipeline && python -u -m tools.s3deasy_smoke_volume --views $VIEWS --sam3d $S/s3deasy/smoke_out --stock $S/s3deasy/stock --scenes $(echo $SMOKE_SCENES) --out $S/s3deasy/smoke_volume.json ) \
    && echo "smoke volume check ok" || echo "smoke volume check did not pass (not fatal; read $S/s3deasy/smoke_volume.json)"
  echo "$(date -Is) s3e smoke passed (job ${SLURM_JOB_ID:-}); the full run starts" >> $LOG
fi
if [ "$FULL" != 0 ]; then
  stage s3e_full $VIEWS $S/s3deasy/sam3d_out 0
  exit $?
fi
exit 0
