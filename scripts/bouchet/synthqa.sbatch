#!/bin/bash
#SBATCH --job-name=synthqa
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --array=0-9
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/synthqa/logs/%x-%A_%a.out
# QA gate first run (CPU). env CODE (deployed code dir), RUN (run tag, e.g. r1).
# array 0 = MF3D pilot (12 scenes, asset index), 1-4 = v7 held-out (slices of 120), 5-9 = pool150 (slices).
# Lists: P/synthqa/lists/{pilot,v7h,pool150}.txt (one scene dir per line). Writes S/synthqa/$RUN/<set>/*.json.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; RUN=${RUN:?}
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=1
cd $CODE/pipeline
T=$SLURM_ARRAY_TASK_ID
if [ $T -eq 0 ]; then SET=pilot; SL=0/1; EXTRA="--assets $P/mf3dplate/assets_mf3d.jsonl";
elif [ $T -le 4 ]; then SET=v7h; SL=$((T-1))/4; EXTRA="";
else SET=pool150; SL=$((T-5))/5; EXTRA=""; fi
OUT=$S/synthqa/$RUN/$SET; mkdir -p $OUT
python -m synth.qa_gate --list $P/synthqa/lists/$SET.txt --out $OUT --slice $SL --sheet $EXTRA
