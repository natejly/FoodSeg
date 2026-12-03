#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/logs/%x-%j.out
# splatfuse stage C GPU job: (1) isolated-item renders from the production splats (gsplat env; eval.splat_c_iso: Idish / Iitem / Isam captured views + canonical view) into the views dir,
# (2) SAM 3D `pm` on every view of the views dir without an output (sam3d env, the unmodified old runner).   env: CODE, LIST, optional SPL, VIEWS, OUT, CONDS
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; SPL=${SPL:-$S/splat/prod}; VIEWS=${VIEWS:-$S/splat/c/views}; OUT=${OUT:-$S/splat/c/sam3d_out}; CONDS=${CONDS:-Idish,Iitem,Isam}
S0=$(date +%s)
(
  module load miniconda >/dev/null 2>&1; . $(conda info --base)/etc/profile.d/conda.sh; conda activate $S/gsr/envs/gs310
  export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$S/splat/pylibs TORCH_HOME=$S/splat/torch_home
  cd $CODE/pipeline; nvidia-smi -L | head -1
  python -u -m eval.splat_c_iso --list $LIST --splats $SPL --stock $S/splat/stock --views $VIEWS --refit-dir $S/splat/refit --sam-lift-root $S/sp2/out/P0/B/segbench --conds $CONDS
) || echo "phase 1 rc=$?"
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
mkdir -p $OUT
cd $P/src/sam-3d-objects
$PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $VIEWS $OUT --modes pm
echo "$(date -Is) splat C gpu job ${SLURM_JOB_ID:-} wall $(( $(date +%s) - S0 ))s list=$LIST n_out=$(ls $OUT/*__pm.npz 2>/dev/null | wc -l)" >> $S/splat/STATUS_jobs.log
