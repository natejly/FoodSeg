#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/mview/logs/%x-%j.out
# Score runs (aligned = headline via eval.segbench_anatomy --align --write-aligned, and unaligned), paired vs a baseline run dir.
# env: CODE, SCENES, MANIFEST, DUMP (baseline dump root for anatomy, .../food_stock/segbench), SCORE (output root), BASE (baseline run dir),
#      ARMS "name=rundir name=rundir ..."   (the baseline itself is scored as arm 'base')
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; MANIFEST=${MANIFEST:?}; DUMP=${DUMP:?}; SCORE=${SCORE:?}; BASE=${BASE:?}; ARMS=${ARMS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline OMP_NUM_THREADS=4
cd $CODE/pipeline
mkdir -p $SCORE
align() {   # name rundir
  [ -d $SCORE/aligned/$1 ] && [ "$(ls $SCORE/aligned/$1/*.seg.npz 2>/dev/null | wc -l)" -ge "$(wc -l < $SCENES)" ] && return
  mkdir -p $SCORE/aligned/$1
  python -m eval.segmethods.mview_align --pred $2 --scenes $SCENES --manifest $MANIFEST --out $SCORE/aligned/$1 > $SCORE/anat_$1.log 2>&1
}
align base $BASE
for a in $ARMS; do
  n=${a%%=*}; r=${a#*=}
  align $n $r
  python -m eval.segbench_score --pred $SCORE/aligned/$n --baseline $SCORE/aligned/base --scenes $SCENES --manifest $MANIFEST --out $SCORE/${n}_aligned --gt-visible > $SCORE/${n}_aligned.log 2>&1
  python -m eval.segbench_score --pred $r --baseline $BASE --scenes $SCENES --manifest $MANIFEST --out $SCORE/${n}_raw --gt-visible > $SCORE/${n}_raw.log 2>&1
done
python -m eval.segbench_score --pred $SCORE/aligned/base --scenes $SCENES --manifest $MANIFEST --out $SCORE/base_aligned --gt-visible > $SCORE/base_aligned.log 2>&1
python -m eval.segbench_score --pred $BASE --scenes $SCENES --manifest $MANIFEST --out $SCORE/base_raw --gt-visible > $SCORE/base_raw.log 2>&1
echo "$(date -Is) mview score job ${SLURM_JOB_ID:-} done: arms $ARMS -> $SCORE" >> $P/segbench/methods/mview/STATUS.md
