#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=vd_sam
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/voldial/logs/%x-%A_%a.out
# Volume-dial, mask source SAM (docs/VOL_DIAL.md 0.2): the SAM 3 "single food item" dump of the scans of the lists, one dump root PER CAPTURE, the same invocation as scripts/bouchet/lowring_sam_dump.sbatch
# (eval.sam3_lora.dump --arm stock --generic single).  A dump file is keyed by the scene id only ($OUT/<capture>/<set>/<scene>.npz) and the captures of a scene have different frames, hence the root per capture; the two sensors of a
# capture share the RGB frames (the lidar_v3b scan links the base scan's RGB), so the lists hold the iphone_v2 scans only.
# GPU job: whoever submits it logs the GPU plan in /home/nate/Thesis/COORDINATION.md first and smoke-tests one or two scenes (a list of two lines per capture, --array=0-0).
# The SAM cells of eval.voldial_run then replay the dump through run_meal (masks "sam": eval.volseg_run arm C1, rung B): plan groups r1_sam_<capture>, masks_src = $OUT/<capture>, set = EASY (eval.voldial_cells default-plan --sam-dump $OUT).
#   env: CODE (deployed tree), CAPTURES (e.g. "T0 T2 T6"), LISTS (directory with <capture>_sam.txt: lines  EASY<TAB><scan dir>), OUT (dump root; files land in $OUT/<capture>/EASY/<scene>.npz)
#   submit (ONE small GPU array, work stealing over the lists, resumable: a finished file is skipped):  sbatch -p gpu_rtx6000,gpu_h100 --nice=300 --array=0-1%2 --export=ALL scripts/bouchet/vd_sam_dump.sbatch
#   One GPU type per dump is the safe choice (SAM 3 output can differ across GPU types): pass -p gpu_h100 (or -p gpu_rtx6000) alone when a whole dump must come from one type.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CAPTURES=${CAPTURES:?}; LISTS=${LISTS:?}; OUT=${OUT:?}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
S0=$(date +%s)
BUDGET_MIN=${BUDGET_MIN:-205}        # a scene is started only while the job has used less than this many minutes (limit 240; one scene of 64 frames takes a few minutes)
for CAP in $CAPTURES; do
  LEFT=$(( BUDGET_MIN - ($(date +%s) - S0) / 60 ))
  if [ $LEFT -le 0 ]; then echo "budget used before $CAP"; break; fi
  python -u -m eval.sam3_lora.dump --arm stock --generic single --out $OUT/$CAP --list $LISTS/${CAP}_sam.txt --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min $LEFT
done
echo "$(date -Is) vd_sam job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-0} captures [$CAPTURES] lists=$LISTS: $(find $OUT -name '*.npz' | wc -l) npz total, wall $(( $(date +%s) - S0 ))s" >> $S/voldial/STATUS.log
