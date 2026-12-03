#!/bin/bash
# TEST run of the FROZEN heatmap configuration (docs/HEATMAP_CONSENSUS.md; frozen config written to $P/heat/STATUS.md before this was run).  Submits only.
#   CODE=$P/heat/code_<sha8> bash heat_test.sh
# Steps (slurm dependencies): gtinfo (GT strata, scoring only) | baseline H0 = volseg_run --masks sam rung B on the single_stock dump (none exists for TEST) |
#   heat_field on the baseline lift | H3 solve + volume (frozen kw) | G0 (frozen geom_refine) + volume.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; T=$S/heat/test; L=$P/heat/lists
mkdir -p $T $L
for s in $(cat $P/segbench/scenes.txt); do n=${s#s}; if [ $((n % 4)) -ge 2 ]; then echo -e "segbench\t$S/segbench/scans/$s"; fi; done > $L/test_single.txt
cut -f2 $L/test_single.txt | xargs -n1 basename > $L/test_scenes.txt
wc -l $L/test_single.txt
DUMP=$P/segbench/dump/single_stock
export CODE
sub() { sbatch --parsable --export=ALL "$@" $CODE/scripts/bouchet/heat_run.sbatch; }
export SHARDED=0 MOD=eval.volseg_gtinfo ARGS="--list $L/test_single.txt --out $P/heat/test_gtinfo.json"
JG=$(sub --job-name=heat_t_gti)
export SHARDED=1 MOD=eval.volseg_run ARGS="--list $L/test_single.txt --out $T/out --rungs B --masks sam --dump $DUMP --tag sam"
JB=$(sub --array=0-7 --job-name=heat_t_h0)
export MOD=eval.heat_field ARGS="--dump $DUMP --list $L/test_single.txt --manifest $P/heat/manifest.json --lift-root $T/out/sam/B/segbench --out $T/field --cache $S/heat/cloud_test --validate --gtlab"
JF=$(sub --array=0-7 --dependency=afterok:$JB --job-name=heat_t_field)
export MOD=eval.heat_h3 ARGS="--heat $T/field --lift-root $T/out/sam/B/segbench --out $T/segs --variant H3_l05 --scenes $L/test_single.txt --kw '{\"rescale\":true,\"beta\":3.0,\"lam\":0.5,\"min_share\":0.15,\"count\":true}'"
J3=$(sub --array=0-7 --dependency=afterok:$JF --job-name=heat_t_h3s)
export MOD=eval.volseg_run ARGS="--list $L/test_single.txt --out $T/out --rungs B --masks seg --dump $DUMP --seg-dir $T/segs/H3_l05 --tag H3_l05"
J3V=$(sub --array=0-7 --dependency=afterok:$J3 --job-name=heat_t_h3v)
export SHARDED=0 MOD=eval.segmethods.geom_refine ARGS="--runs $T/out/sam/B/segbench --manifest $P/heat/manifest.json --scenes $L/test_scenes.txt --out $T/segs/G0 --kw '{\"stages\":[\"count\",\"complete\",\"boundary\"],\"split\":\"watershed\",\"count_mode\":\"total\",\"complete\":{\"radius_mm\":6,\"above_mm\":3}}'"
JG0=$(sub --dependency=afterok:$JB --job-name=heat_t_g0)
export SHARDED=1 MOD=eval.volseg_run ARGS="--list $L/test_single.txt --out $T/out --rungs B --masks seg --dump $DUMP --seg-dir $T/segs/G0 --tag seg_G0"
JG0V=$(sub --array=0-7 --dependency=afterok:$JG0 --job-name=heat_t_g0v)
echo "$(date -Is) TEST chain submitted: gtinfo $JG, H0 $JB, field $JF, H3 solve $J3 volume $J3V, G0 $JG0 volume $JG0V; out $T" >> $P/heat/STATUS.md
echo $JG $JB $JF $J3 $J3V $JG0 $JG0V
