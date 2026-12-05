#!/bin/bash
#SBATCH --job-name=s3e_trun
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=500
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=02:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3deasy/logs/%x-%j.out
# GPU job of the SECOND TEST EVENT of track MAIN/s3deasy (docs/S3D_EASY.md A3 and the worker's reading A3.w 3): SAM 3 Objects, `pm` pointmap mode, with the UNMODIFIED runner pipeline/eval/splat_s3d/run_sam3d.py (env $P/envs/sam3d, seed 42,
# the call of scripts/bouchet/s3e_gpu.sbatch's full stage) on the views of the 28 TEST scenes (GT masks and the chain's masks, K = 12 frames per item, about 672 views at about 5.3 s).  MESHES ONLY: no truth is read.
# ONE GPU job of this track at a time; logged in COORDINATION.md before submission.  Outputs and markers live under $S/s3deasy/test so that nothing of the DEV job (DONE_s3e_full, sam3d_out) can be overwritten.
#   env: CODE (deployed tree)  SCENES (scenes_test.txt)  ITEMS (sam_items_T0_test.csv: the chain-mask items)  [VIEWS default $S/s3deasy/test/views]
#   sbatch --export=ALL -p gpu_h100,gpu_h200 --nice=500 --time=02:30:00 $CODE/scripts/bouchet/s3e_gpu_test.sbatch
# Before the GPU is used the views are checked: every TEST scene has at least 3 GT-mask views, every scene of ITEMS at least 3 chain-mask views, and no view belongs to a scene that is not on the TEST list (else exit 4, FAILED marker).
# A re-submission resumes (the runner skips finished views).  After the run a mesh check is written as a report ($S/s3deasy/test/meshcheck_s3e_test.json; it does not change the exit code).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; ITEMS=${ITEMS:?}
T=$S/s3deasy/test; VIEWS=${VIEWS:-$T/views}; OUT=$T/sam3d_out
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
LOG=$S/s3deasy/STATUS.log
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "$(date -Is) s3e TEST job ${SLURM_JOB_ID:-} started on $(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)" >> $LOG
mkdir -p $T $OUT
rm -f $T/DONE_s3e_test $T/FAILED_s3e_test

bad=0
for sc in $(cat $SCENES); do
  n=$(ls $VIEWS/gt__${sc}__*.npz 2>/dev/null | wc -l); [ "$n" -ge 3 ] || { echo "GT views missing: $sc ($n)"; bad=1; }
done
for sc in $(tail -n +2 $ITEMS | cut -d, -f1); do
  n=$(ls $VIEWS/sam__${sc}__*.npz 2>/dev/null | wc -l); [ "$n" -ge 3 ] || { echo "chain-mask views missing: $sc ($n)"; bad=1; }
done
foreign=$(ls $VIEWS | grep '\.npz$' | awk -F'__' '{print $2}' | sort -u | comm -23 - <(sort $SCENES) | tr '\n' ' ')
[ -z "$foreign" ] || { echo "views of scenes that are not on the TEST list: $foreign"; bad=1; }
NV=$(ls $VIEWS/*.npz 2>/dev/null | wc -l)
if [ "$bad" -ne 0 ] || [ "$NV" -eq 0 ]; then
  echo "view check failed (views=$NV): the GPU is not used"; echo "view check failed views=$NV $(date -Is)" > $T/FAILED_s3e_test
  echo "$(date -Is) s3e TEST job ${SLURM_JOB_ID:-} view check failed (views=$NV)" >> $LOG; exit 4
fi
echo "view check ok: $NV views ($(ls $VIEWS/gt__*.npz | wc -l) GT-mask, $(ls $VIEWS/sam__*.npz | wc -l) chain-mask)"

S0=$(date +%s)
( cd $P/src/sam-3d-objects && $PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $VIEWS $OUT --modes pm )
RC=$?
NOUT=$(for f in $VIEWS/*.npz; do b=$(basename $f .npz); ls $OUT/${b}__pm.npz 2>/dev/null; done | wc -l)
echo "$(date -Is) s3e TEST gpu job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s views=$NV meshes=$NOUT" >> $LOG
if [ "$RC" -eq 0 ]; then echo "views=$NV meshes=$NOUT finished=$(date -Is)" > $T/DONE_s3e_test; else echo "rc=$RC views=$NV meshes=$NOUT $(date -Is)" > $T/FAILED_s3e_test; fi
$PY $CODE/pipeline/tools/s3deasy_meshcheck.py --views $VIEWS --out $OUT --min-frac 0.95 --json $T/meshcheck_s3e_test.json || echo "mesh check: fewer than 95 % of the views have a finite closed mesh (report only; read $T/meshcheck_s3e_test.json)"
exit $RC
