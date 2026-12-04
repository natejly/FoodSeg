#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100,gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=60G
#SBATCH --time=01:00:00
#SBATCH --job-name=rmask_dump
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realmask/logs/%x-%A.out
# MAIN/realmask: SAM 3 dump of the two real scans, every prompt its own phrase (eval.rmask_gpu).  env: CODE  ROOT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/thesis
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $CODE/pipeline; S0=$(date +%s)
python -u -m eval.rmask_gpu dump --scans $P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan --out $ROOT/dump2
rc=$?
echo "$(date -Is) rmask_dump ${SLURM_JOB_ID:-} rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT" >> $ROOT/STATUS.md
exit $rc
