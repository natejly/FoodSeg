#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/logs/%x-%j.out
# splatfuse stage B scoring (CPU): arms S24 (own dump + field), N13 and N3 (seg arms) vs the sp2 baseline P0, the sp2 scorers unchanged.  env: CODE, LIST
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; B=$S/splat/b
CODE=${CODE:?}; LIST=${LIST:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
MAN=$P/heat/manifest.json; GT=$P/volseg/gtinfo.json; TRUTH="--truth $P/kcalgoal/truth.json"; R=$B/res; mkdir -p $R
cut -f2 $LIST | xargs -n1 basename > $R/ids.txt
P0=$S/sp2/out/P0/B/segbench
if [ -z "${ONLY_VOL:-}" ]; then
# ---- S24
python -u -m eval.sp2_metrics2d score --dump $B/dump_s24 --list $LIST --out $R/S24.m2d.json > $R/S24.m2d.txt 2>&1
python -u -m eval.sp2_names eval --field $B/field/S24 --runs $B/out/S24/B/segbench --list $LIST --gtinfo $GT --manifest $MAN --frozen $P/sp2/frozen.json $TRUTH --out $R/S24.names.json > $R/S24.names.txt 2>&1
python -u -m eval.segbench_score --pred $B/out/S24/B/segbench --scenes $R/ids.txt --manifest $MAN --out $R/S24.segb --gt-visible --align translation --align-ref $P0 --baseline $P0 > $R/S24.segb.txt 2>&1
# ---- seg arms
for TAG in N13 N3; do
  tag=$(echo $TAG | tr 'A-Z' 'a-z'); SEG=$B/segs_$tag
  python -u -m eval.splat_b_fixlift --runs $B/out/$TAG/B/segbench --segs $SEG --dst $B/fixed/$TAG --list $LIST
  python -u -m eval.sp2_names eval --field $S/sp2/field/P0 --runs $B/fixed/$TAG --list $LIST --gtinfo $GT --manifest $MAN --frozen $P/sp2/frozen.json $TRUTH --out $R/$TAG.names.json > $R/$TAG.names.txt 2>&1
  python -u -m eval.segbench_score --pred $SEG --scenes $R/ids.txt --manifest $MAN --out $R/$TAG.segb --gt-visible --align translation --align-ref $P0 --baseline $P0 > $R/$TAG.segb.txt 2>&1
done
# (ONLY_VOL=1 skips every step except the volume scoring: used for the one resubmission after job 35642041, whose volseg_score calls all failed with 'the following arguments are required: --ref')
# ---- baseline P0 on the same scenes (stored sp2 results re-read; scores recomputed here on the same list so the pairing is exact)
python -u -m eval.sp2_metrics2d score --dump $S/sp2/base --list $LIST --out $R/P0.m2d.json > $R/P0.m2d.txt 2>&1
python -u -m eval.sp2_names eval --field $S/sp2/field/P0 --runs $P0 --list $LIST --gtinfo $GT --manifest $MAN --frozen $P/sp2/frozen.json $TRUTH --out $R/P0.names.json > $R/P0.names.txt 2>&1
python -u -m eval.segbench_score --pred $P0 --scenes $R/ids.txt --manifest $MAN --out $R/P0.segb --gt-visible --align translation --align-ref $P0 > $R/P0.segb.txt 2>&1
fi
# ---- volume through the unchanged stage.  volseg_score needs --ref and ONE runs root (<root>/<tag>/B/segbench): symlinks to the baseline (sp2) and the three stage B run trees.
VR=$B/vol_runs; mkdir -p $VR; ln -sfn $S/sp2/out/P0 $VR/P0; for T in S24 N13 N3; do ln -sfn $B/out/$T $VR/$T; done
python -u -m eval.volseg_score --runs $VR --gtinfo $GT --scenes $LIST --arm "P0=P0:B:raw" --ref P0 --out $R/P0.vol.md > $R/P0.vol.txt 2>&1
for TAG in S24 N13 N3; do
  python -u -m eval.volseg_score --runs $VR --gtinfo $GT --scenes $LIST --arm "P0=P0:B:raw" --arm "$TAG=$TAG:B:raw" --ref P0 --out $R/$TAG.vol.md > $R/$TAG.vol.txt 2>&1
done
python -u -m eval.volseg_score --runs $VR --gtinfo $GT --scenes $LIST --arm "P0=P0:B:raw" --arm "S24=S24:B:raw" --arm "N13=N13:B:raw" --arm "N3=N3:B:raw" --ref P0 --out $R/ALL.vol.md > $R/ALL.vol.txt 2>&1
echo "$(date -Is) splat B score done" >> $S/splat/STATUS_jobs.log
