#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/logs/%x-%j.out
# scene3d: score variants (aligned = headline, unaligned = secondary), paired vs a baseline variant.
# env: CODE (needs eval.segbench_anatomy), RUNS (dir with <variant>/segbench/*.lift.npz), BASEVAR (baseline runs dir with <scene>.lift.npz), VARIANTS (space-separated),
#      SCENES, MANIFEST, OUT, TAG
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; RUNS=${RUNS:?}; BASEVAR=${BASEVAR:?}; VARIANTS=${VARIANTS:?}; SCENES=${SCENES:?}; MANIFEST=${MANIFEST:?}; OUT=${OUT:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline; mkdir -p $OUT
al() {  # $1 = runs dir, $2 = tag
  mkdir -p $OUT/aligned_$2
  python -m eval.segbench_anatomy --runs $1 --scenes $SCENES --manifest $MANIFEST --out $OUT/anat_$2 --align --write-aligned $OUT/aligned_$2 --no-evidence > $OUT/anat_$2.log 2>&1
}
al $BASEVAR base
for v in $VARIANTS; do al $RUNS/$v/segbench $v; done
for T in aligned unaligned; do
  for v in base $VARIANTS; do
    if [ $T = aligned ]; then PRED=$OUT/aligned_$v; else [ $v = base ] && PRED=$BASEVAR || PRED=$RUNS/$v/segbench; fi
    if [ $T = aligned ] && [ $v != base ]; then B="--baseline $OUT/aligned_base"; elif [ $T = unaligned ] && [ $v != base ]; then B="--baseline $BASEVAR"; else B=""; fi
    python -m eval.segbench_score --pred $PRED --scenes $SCENES --manifest $MANIFEST --out $OUT/score_${T}_$v --gt-visible $B > $OUT/score_${T}_$v.log 2>&1
  done
done
echo "$(date -Is) [scene3d] scored $VARIANTS -> $OUT" >> $P/segbench/methods/scene3d/STATUS.md
