#!/bin/bash
#SBATCH --job-name=rs_ss_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=500
#SBATCH --cpus-per-task=2
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realsession_a11/logs/%x-%j.out
# CPU cores: 2 (owner's rule of 2026-12-06 14:15 CST: a GPU step asks for no more cores than it needs; all CPU post-processing runs on the Linux machine).
# The ONE GPU job of the A11 read-outs (docs/REAL_SESSION_PREREG.md A11 reading point 7; track MAIN/realsession A11): SAM 3D Objects in `pm` pointmap mode on every view of $VIEWS with the UNMODIFIED runner
# pipeline/eval/splat_s3d/run_sam3d.py (env $P/envs/sam3d; the call of scripts/bouchet/s3e_gpu.sbatch), outputs `<view stem>__pm.npz` in $OUT.  The runner skips finished views, so a re-submission resumes.
#   env: CODE (deployed tree)  VIEWS (directory of view npz)  OUT (directory of the meshes)  ROOT (the tag folder: DONE / FAILED marker and gpu_summary.json are written there)
#   export CODE=... VIEWS=... OUT=... ROOT=...; sbatch --export=ALL -p gpu_h100,gpu_h200 --nice=500 --time=00:30:00 $CODE/scripts/bouchet/rs_ss_gpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; VIEWS=${VIEWS:?}; OUT=${OUT:?}; ROOT=${ROOT:?}
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
LOG=$S/realsession_a11/STATUS.log
mkdir -p $OUT
rm -f $ROOT/DONE_gpu $ROOT/FAILED_gpu
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
NV=$(ls $VIEWS/*.npz 2>/dev/null | wc -l)
echo "$(date -Is) rs_ss_gpu job ${SLURM_JOB_ID:-} started on $(hostname) gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1) views=$NV" >> $LOG
if [ "$NV" -eq 0 ]; then echo "no views in $VIEWS"; echo "no views $(date -Is)" > $ROOT/FAILED_gpu; exit 4; fi
S0=$(date +%s)
( cd $P/src/sam-3d-objects && $PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $VIEWS $OUT --modes pm )
RC=$?
NOUT=$(for f in $VIEWS/*.npz; do b=$(basename $f .npz); ls $OUT/${b}__pm.npz 2>/dev/null; done | wc -l)
WALL=$(( $(date +%s) - S0 ))
echo "{\"job\": \"${SLURM_JOB_ID:-}\", \"views\": $NV, \"meshes\": $NOUT, \"rc\": $RC, \"wall_s\": $WALL, \"gpu\": \"$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)\"}" > $ROOT/gpu_summary.json
echo "$(date -Is) rs_ss_gpu job ${SLURM_JOB_ID:-} rc=$RC wall ${WALL}s views=$NV meshes=$NOUT" >> $LOG
if [ "$RC" -eq 0 ]; then echo "views=$NV meshes=$NOUT finished=$(date -Is)" > $ROOT/DONE_gpu; else echo "rc=$RC views=$NV meshes=$NOUT $(date -Is)" > $ROOT/FAILED_gpu; fi
exit $RC
