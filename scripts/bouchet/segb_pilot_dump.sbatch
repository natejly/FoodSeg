#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=pilot_dump
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/pilot/logs/%x-%j.out
# Pilot SAM 3 dump (same invocation as segb_stage.sbatch STAGE=dump). env: CODE, GEN=food|single, LIST (tab list "segbench<TAB>scandir"), OUT (dump root).
# Submit with e.g.  sbatch --partition=gpu_devel --export=ALL,CODE=...,GEN=food,LIST=...,OUT=... segb_pilot_dump.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; GEN=${GEN:?}; LIST=${LIST:?}; OUT=${OUT:?}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
S0=$(date +%s)
python -u -m eval.sam3_lora.dump --arm stock --generic $GEN --out $OUT --list $LIST --deadline-min 100
echo "pilot dump $GEN: $(ls $OUT/segbench/*.npz 2>/dev/null | wc -l) npz, wall $(( $(date +%s) - S0 )) s (incl. model load)"
echo "$(date -Is) dump $GEN job ${SLURM_JOB_ID:-} done: $(ls $OUT/segbench/*.npz 2>/dev/null | wc -l) npz wall $(( $(date +%s) - S0 ))s" >> $P/segbench/pilot/PILOT_STATUS.md
