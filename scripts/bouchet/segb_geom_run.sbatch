#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/geom/logs/%x-%j.out
# geom ablation: for each line "name<TAB>json-kw" of $CFGS run geom_refine on baseline runs $RUNS then score vs baseline.
# env: CODE RUNS SCENES MANIFEST OUT (root for <name>/ dirs) CFGS
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; RUNS=${RUNS:?}; SCENES=${SCENES:?}; MANIFEST=${MANIFEST:?}; OUT=${OUT:?}; CFGS=${CFGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT
one() {
  name="$1"; kw="$2"
  python -m eval.segmethods.geom_refine --runs $RUNS --manifest $MANIFEST --scenes $SCENES --out $OUT/$name/seg --kw "$kw" > $OUT/$name.log 2>&1
  python -m eval.segbench_score --pred $OUT/$name/seg --scenes $SCENES --manifest $MANIFEST --out $OUT/$name/score --gt-visible --baseline $RUNS >> $OUT/$name.log 2>&1
  if [ -n "${ALIGNED:-}" ]; then   # offset-free headline: shift into GT frame (per-scene shift from anatomy --align on the baseline), score in $OUT/<name>/aligned/score
    python -m eval.segmethods.geom_align --lift $RUNS --aligned $ALIGNED --seg $OUT/$name/seg --out $OUT/$name/aligned/seg >> $OUT/$name.log 2>&1
    python -m eval.segbench_score --pred $OUT/$name/aligned/seg --scenes $SCENES --manifest $MANIFEST --out $OUT/$name/aligned/score --gt-visible --baseline $ALIGNED >> $OUT/$name.log 2>&1
  fi
  echo "$(date -Is) $name done" >> $OUT/progress.txt
}
export -f one; export RUNS SCENES MANIFEST OUT ALIGNED
while IFS=$'\t' read -r name kw; do [ -n "$name" ] && printf '%s\0%s\0' "$name" "$kw"; done < $CFGS | xargs -0 -n 2 -P 4 bash -c 'one "$0" "$1"'
echo "$(date -Is) batch $CFGS done" >> $OUT/progress.txt
