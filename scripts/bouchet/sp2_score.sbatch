#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sp2/logs/%x-%j.out
# samprompt2 scoring of ONE arm (CPU).  env: CODE TAG DUMP LIST SET(A|B) [REF=P0]
# needs $S/sp2/out/$TAG/B/segbench (volseg_run) and $S/sp2/field/$TAG (heat_field).  Writes $S/sp2/res/$TAG.{m2d.json,names.json,segb/,vol.md}
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; TAG=${TAG:?}; DUMP=${DUMP:?}; LIST=${LIST:?}; SET=${SET:-A}; REF=${REF:-P0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
if [ "$SET" = A ]; then GT=$P/volseg/gtinfo.json; MAN=$P/heat/manifest.json; TRUTH="--truth $P/kcalgoal/truth.json"; elif [ "$SET" = T ]; then GT=$P/heat/test_gtinfo.json; MAN=$P/heat/manifest.json; TRUTH="--truth $P/kcalgoal/truth.json"; else GT=$S/heat/ng/gtinfo.json; MAN=$P/heat/ng/lists/manifest.json; TRUTH=""; fi
R=$S/sp2/res; mkdir -p $R
python -u -m eval.sp2_metrics2d score --dump $DUMP --list $LIST --out $R/$TAG.m2d.json > $R/$TAG.m2d.txt 2>&1
python -u -m eval.sp2_names eval --field $S/sp2/field/$TAG --runs $S/sp2/out/$TAG/B/segbench --list $LIST --gtinfo $GT --manifest $MAN --frozen $P/sp2/frozen.json $TRUTH --out $R/$TAG.names.json > $R/$TAG.names.txt 2>&1
cut -f2 $LIST | xargs -n1 basename > $R/$TAG.ids.txt
python -u -m eval.segbench_score --pred $S/sp2/out/$TAG/B/segbench --scenes $R/$TAG.ids.txt --manifest $MAN --out $R/$TAG.segb --gt-visible --align translation --align-ref $S/sp2/out/$REF/B/segbench --baseline $S/sp2/out/$REF/B/segbench > $R/$TAG.segb.txt 2>&1
python -u -m eval.volseg_score --runs $S/sp2/out --gtinfo $GT --scenes $LIST --arm "$REF=$REF:B:raw" --arm "$TAG=$TAG:B:raw" --ref $REF --out $R/$TAG.vol.md > $R/$TAG.vol.txt 2>&1
echo "$(date -Is) sp2 score $TAG done" >> $P/sp2/STATUS.md
