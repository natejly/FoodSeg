#!/bin/bash
#SBATCH --job-name=sstack_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthstack/logs/%x-%A_%a.out
# real run_meal + SAM 3 masks on synth scenes.  sbatch --array=0-4 --export=ALL,DS=v4,NSHARDS=5 scripts/bouchet/synthstack_sam.sbatch   (LIMIT=1 for a smoke test)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_synthstack; OUT=$REPO/out/sam_${DS:?}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache
cd $REPO/pipeline; export OMP_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mkdir -p $OUT
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
if [ "$DS" = v3 ]; then DIRS="$P/data/synth/nvpilot_v3/val/scans $P/data/synth/nvpilot_v3/test/scans"; else DIRS="$P/data/synth/nvpilot_v4_test/test/scans"; fi
mapfile -t SC < <(for d in $DIRS; do ls -d $d/s* ; done | grep -v '\.tmp$' | awk -v n=$N -v t=$T 'NR%n==t')
if [ -n "${LIMIT:-}" ]; then SC=("${SC[@]:0:$LIMIT}"); fi
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
python -u -m eval.synthstack_sam "${SC[@]}" --out $OUT
