#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH --job-name=gsr_gs_job
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/gsr/logs/%x-%j_%a.out
# gsrecon 2DGS arm: like gsr_job.sbatch but in the gsplat env ($S/gsr/envs/gs310: python 3.10, torch 2.4.1+cu124, prebuilt gsplat 1.5.3 wheel, sm_90 only -> H100 partition) and a hard 30 min cap.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1
. $(conda info --base)/etc/profile.d/conda.sh
conda activate $S/gsr/envs/gs310
export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
nvidia-smi -L | head -1
S0=$(date +%s)
eval "${CMD:?}"
RC=$?
echo "$(date -Is) gsr_gs_job job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=$CMD" >> $P/gsr/STATUS.md
exit $RC
