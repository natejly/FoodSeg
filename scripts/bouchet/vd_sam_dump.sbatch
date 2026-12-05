#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=vd_sam
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/voldial/logs/%x-%A_%a.out
# Volume-dial, mask source SAM (docs/VOL_DIAL.md 0.2): the SAM 3 "single food item" dump of the scans of a list, the same invocation as scripts/bouchet/lowring_sam_dump.sbatch
# (eval.sam3_lora.dump --arm stock --generic single).  GPU: NOT SUBMITTED by stage A; whoever submits it logs the GPU plan in /home/nate/Thesis/COORDINATION.md first and runs a one-scan smoke test.
# The SAM cells of eval.voldial_run then replay the dump through run_meal (masks "sam": eval.volseg_run arm C1, rung B) with masks_src = $OUT and set = the sub-directory of the dump.
#   env: CODE (deployed tree), LIST (lines  <set><TAB><scan dir>; <set> = the `set` column of the SAM cells, e.g. EASY), OUT (dump root: files land in $OUT/<set>/<scene>.npz)
#   submit (ONE GPU array, work stealing over the list):  sbatch -p gpu_rtx6000,gpu_h100 --nice=300 --array=0-1%2 --export=ALL scripts/bouchet/vd_sam_dump.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; OUT=${OUT:?}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
S0=$(date +%s)
python -u -m eval.sam3_lora.dump --arm stock --generic single --out $OUT --list $LIST --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min 200
echo "$(date -Is) vd_sam job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-0} list=$(basename $LIST): $(find $OUT -name '*.npz' | wc -l) npz total, wall $(( $(date +%s) - S0 ))s" >> $S/voldial/STATUS.log
