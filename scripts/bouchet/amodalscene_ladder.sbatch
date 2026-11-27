#!/bin/bash
#SBATCH --job-name=amsc_lad
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%A_%a.out
# Input-oracle roots for the ceiling ablation: COND=G|N|GN (errbudget_synth_ladder, frozen snapshot) on the 30 v3 val scenes. NSHARDS=6
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2; SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/snap:$ROOT/snap/pipeline:$ROOT/snap/pipeline/eval/sam3d_test:$ROOT/snap/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=4
cd $ROOT/snap/pipeline
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}; L=""
for n in $(seq 240 269); do k=$((n-240)); if [ $((k % N)) -eq $T ]; then L="$L $P/data/synth/nvpilot_v3/val/scans/s000$n"; fi; done
python -u -m eval.errbudget_synth_ladder $L --out $SCR/ladder_${COND:?} --cond $COND
