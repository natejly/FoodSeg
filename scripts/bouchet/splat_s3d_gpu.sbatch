#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/logs/%x-%j.out
# splatfuse stage C GPU job: SAM 3 Objects (`pm` pointmap mode) on every view of VIEWS without an output yet, EXACTLY as the plated study (the vendored, unmodified run_sam3d.py; env $P/envs/sam3d).
# env: CODE, VIEWS, OUT.  ONE GPU job at a time; logged in COORDINATION.md before submission.   sbatch --job-name=splat_s3d_xxx --time=... --export=ALL
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; VIEWS=${VIEWS:?}; OUT=${OUT:?}
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:${LD_LIBRARY_PATH:-}
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $P/src/sam-3d-objects
S0=$(date +%s)
$PY $CODE/pipeline/eval/splat_s3d/run_sam3d.py $VIEWS $OUT --modes pm
RC=$?
echo "$(date -Is) splat s3d gpu job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s views=$VIEWS n_out=$(ls $OUT/*__pm.npz 2>/dev/null | wc -l)" >> $S/splat/STATUS_jobs.log
exit $RC
