#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/scene3d/logs/%x-%j.out
# scene3d B1: score seg.npz variants (SEGDIR/<variant>/<scene>.seg.npz) aligned (headline) + unaligned,
# paired vs baseline C0 (BASEVAR runs dir) and vs the Vbox lift (VBOXDIR runs dir, the input).
# env: CODE SEGDIR VARIANTS SCENES MANIFEST BASEVAR VBOXDIR OUT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SEGDIR=${SEGDIR:?}; VARIANTS=${VARIANTS:?}; SCENES=${SCENES:?}; MANIFEST=${MANIFEST:?}; BASEVAR=${BASEVAR:?}; VBOXDIR=${VBOXDIR:?}; OUT=${OUT:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline; mkdir -p $OUT
al() {  # $1 runs dir  $2 tag
  [ -d $OUT/aligned_$2 ] && [ -n "$(ls $OUT/aligned_$2 2>/dev/null)" ] && [ -z "${REDO:-}" ] && return
  mkdir -p $OUT/aligned_$2
  python -m eval.segbench_anatomy --runs $1 --scenes $SCENES --manifest $MANIFEST --out $OUT/anat_$2 --align --write-aligned $OUT/aligned_$2 --no-evidence > $OUT/anat_$2.log 2>&1
}
sc() {  # $1 pred  $2 tag  $3 baseline or ""
  B=""; [ -n "$3" ] && B="--baseline $3"
  python -m eval.segbench_score --pred $1 --scenes $SCENES --manifest $MANIFEST --out $OUT/score_$2 --gt-visible $B > $OUT/score_$2.log 2>&1
}
al $BASEVAR base; al $VBOXDIR Vbox
for v in $VARIANTS; do rm -rf $OUT/aligned_$v; al $SEGDIR/$v $v; done
sc $OUT/aligned_base aligned_base ""; sc $OUT/aligned_Vbox aligned_Vbox $OUT/aligned_base
sc $BASEVAR unaligned_base ""; sc $VBOXDIR unaligned_Vbox $BASEVAR
for v in $VARIANTS; do
  sc $OUT/aligned_$v aligned_$v $OUT/aligned_base
  sc $OUT/aligned_$v aligned_vsVbox_$v $OUT/aligned_Vbox
  sc $SEGDIR/$v unaligned_$v $BASEVAR
  sc $SEGDIR/$v unaligned_vsVbox_$v $VBOXDIR
done
echo "$(date -Is) [scene3d] pointsam scored $VARIANTS -> $OUT" >> $P/segbench/methods/scene3d/STATUS.md
