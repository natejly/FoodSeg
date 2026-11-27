#!/bin/bash
#SBATCH --job-name=slgx
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
# Incremental extraction of GEN scenes (finished = non-.tmp scans/<sid>/gt.json; leakage-clean only). Restartable, skips scenes with a CSV.
# Each array task claims up to MAXN todo scenes (atomic mkdir $FEATS/gen_<fold>/.claim/<sid>), so any number of overlapping arrays/sweepers is safe.
#   sbatch --array=0-9 $R/scripts/synthlearn_gen_extract.sbatch      (needs $R/scripts/synthlearn_gen_todo.py = pipeline/synth_learn/gen_todo.py)
# Merge:  python -m eval.synthlearn_extract --merge $R/feats/gen_train   (and gen_val; run from repo_fs/pipeline with the extract PYTHONPATH)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_synthlearn/repo_fs; R=$P/resume_synthlearn
M=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn/main; MAXN=${MAXN:-15}
module load miniconda; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
T=${SLURM_ARRAY_TASK_ID:-0}; J=${SLURM_ARRAY_JOB_ID:-0}; mkdir -p $R/logs
CLAIMED=""; trap 'for c in $CLAIMED; do rmdir $R/feats/${c%%:*}/.claim/${c##*:} 2>/dev/null; done' EXIT
for FOLD in train val; do
  O=$R/feats/gen_$FOLD; mkdir -p $O/.claim
  find $O/.claim -mindepth 1 -maxdepth 1 -mmin +200 -exec rmdir {} \; 2>/dev/null   # stale claims of dead tasks
  mine=""; n=0
  for s in $(cd $R/pipeline_snapshot && PYTHONPATH=$R/pipeline_snapshot python3 $R/scripts/synthlearn_gen_todo.py $M $R/feats $FOLD); do
    [ $n -ge $MAXN ] && break
    if mkdir $O/.claim/$s 2>/dev/null; then mine="$mine $s"; n=$((n+1)); CLAIMED="$CLAIMED gen_$FOLD:$s"; fi
  done
  [ -z "$mine" ] && { echo "$FOLD: nothing to do"; continue; }
  echo "$FOLD: $mine"
  cd $REPO/pipeline; export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
  python -u -m eval.synthlearn_extract --split gen_$FOLD --scenes $M/$FOLD/scans --out $O --work $R/work/gen_${FOLD}_${J}_$T \
     --ckpt $P/data/amodal_v3/run3b/model.pt --only $mine
  rm -rf $R/work/gen_${FOLD}_${J}_$T
done
