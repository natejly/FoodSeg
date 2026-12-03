#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=6
#SBATCH --gpus=1
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/heat/logs/%x-%j.out
# SAM 3 dump ("single food item", stock weights, the C1 dump of the adopted baseline) of the accepted nightgen scenes.  Resumable and work-stealing: scenes with a dump are skipped.
# env: CODE (deployed tree + COMMIT), LIST (tab list, e.g. $P/heat/ng/lists/todo_dump.txt), DEADLINE (min before it stops claiming, default 210).
# submit (ONE job at a time; never gpu_h200): sbatch --partition=gpu_rtx6000,gpu_h100 --export=ALL heat_ng_dump.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; OUT=$S/heat/ng/dump
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
mkdir -p $OUT
S0=$(date +%s)
python -u -m eval.sam3_lora.dump --arm stock --generic single --out $OUT --list $LIST --deadline-min ${DEADLINE:-210}
echo "$(date -Is) heat ng dump job ${SLURM_JOB_ID:-}: $(ls $OUT/ngen/*.npz 2>/dev/null | wc -l) npz total, wall $(( $(date +%s) - S0 ))s" >> $P/heat/STATUS.md
