#!/bin/bash
#SBATCH --job-name=name3d_pllmcpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: CPU smoke test of the PointLLM re-implementation (2 instances, 1 prompt, bf16) before the GPU run.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=16
cd $CODE/pipeline
python -u -m eval.name3d_pointllm --b0 $S/name3d/b0 --n3d $S/name3d/bundle_dev --out $S/name3d/out/pllm_cpu_smoke --split dev --model $S/name3d/models/pointllm_7b_v12 --srcs gt --orient swapyz --prompts P2 --limit 1 --device cpu --dtype bf16 --max-new 12 2>&1 | grep -v "Loading weights\|it/s"
rc=$?; echo "$(date -Is) pointllm cpu smoke rc=$rc" | tee -a $S/name3d/STATUS.md
