#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=lowring_sam
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study secondary (docs/LOW_RING.md section 0.8): SAM 3 "single food item" dump of the arm scans (same invocation as segb_stage.sbatch STAGE=dump, GEN=single).  ONE GPU array, work stealing over the lists.
#   env: CODE, ARMS ("T2 T5 ..."), LISTS (dir with <arm>_sam.txt: lines  segbench<TAB><scan dir>; the set name stays "segbench" like the stock DEV dumps / gtinfo keys), OUT (dump root: files land in $OUT/<arm>/segbench/<scene>.npz)
#   T0 is NOT dumped: the stock DEV dumps (identical scans) are symlinked into $OUT/T0/segbench.
#   submit: sbatch -p gpu_rtx6000,gpu_h100 --nice=300 --array=0-1%2 --export=ALL scripts/bouchet/lowring_sam_dump.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:?}; LISTS=${LISTS:?}; OUT=${OUT:?}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
S0=$(date +%s)
for ARM in $ARMS; do
  python -u -m eval.sam3_lora.dump --arm stock --generic single --out $OUT/$ARM --list $LISTS/${ARM}_sam.txt --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min 200
done
echo "$(date -Is) lowring_sam job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-0} arms [$ARMS]: $(find $OUT -name '*.npz' | wc -l) npz total, wall $(( $(date +%s) - S0 ))s" >> $S/lowring/STATUS.md
