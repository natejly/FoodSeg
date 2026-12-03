#!/bin/bash
#SBATCH --job-name=plating_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating/logs/%x-%j.out
# SAM 3 dump ("single food item", stock weights = the C1 dump of the adopted baseline) of both arms of the matched set: ONE GPU job, resumable (scenes with a dump are skipped).
# Lists `<arm>\t<scan dir>` from plating_cpu.sbatch STAGE=lists; dumps land in $S/plating/sam_dump/<arm>/<scene>.npz.  env: CODE, SET (all|qa, default all).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; W=$S/plating; SET=${SET:-all}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
for a in ${ARMS:-tidy natural}; do cat $W/lists/${a}_$SET.txt; done > $W/lists/both_$SET.txt
S0=$(date +%s)
python -u -m eval.sam3_lora.dump --arm stock --generic single --out $W/sam_dump --list $W/lists/both_$SET.txt --deadline-min 220
echo "$(date -Is) plating_sam job ${SLURM_JOB_ID:-}: $(ls $W/sam_dump/*/*.npz 2>/dev/null | wc -l) npz, wall $(( $(date +%s) - S0 ))s" >> $P/plating/STATUS.md
