#!/bin/bash
# Label-free statistics and contact sheets of the re-finalize variants (CPU, run through simv2_cpu.sbatch:  export CMD="bash simv2_post.sh <step>").  See docs/SIM_V2.md.
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; O=$S/simv2; N=$S/nightgen/gen/scans
case $1 in
stats_v1)    # v1 baseline: nightgen val / held-out scans (LiDAR iphone_v2 scans, 24 views)
  python -m eval.simv2_stats $N/s9200{00..11} $N/s9300{00..11} --out $O/stats_v1.json;;
stats_var)   # re-finalized variants of s930000-5
  for v in lidar_v1 lidar_rot05 lidar_conf lidar_col lidar_v2post; do python -m eval.simv2_stats $O/var/$v/s93000{0..5} --out $O/stats_var_$v.json > /dev/null; done;;
stats_gen)   # a generation root: stats_gen <root> <out>
  python -m eval.simv2_stats $2/scans/s9* --out $3;;
sheet)       # before (original) / after (variant) colour sheets, 12 items
  printf 's930000\ns930001\ns930002\ns930003\ns930004\ns930005\n' > $O/refin_list.txt
  python -m eval.simv2_sheet --before $N --after $O/var/lidar_col --scenes $O/refin_list.txt --out $O/sheet_col_posthoc.png --n-items 12 --per-scene 2;;
consist)     # multi-view consistency (eval.posefix_consist): R = real scans, D = synthetic with exported poses
  python -m eval.posefix_consist run $P/geom_real/scans/* --cond R --out $O/consist/R --nsub 24
  for v in orig lidar_rot05 lidar_v2post; do
    if [ $v = orig ]; then D="$N/s9300{00..05}"; else D="$O/var/$v/s9300{00..05}"; fi
    python -m eval.posefix_consist run $(eval echo $D) --cond D --out $O/consist/D_$v --nsub 24
  done
  for v in orig lidar_rot05 lidar_v2post; do python -m eval.posefix_consist agg --real $O/consist/R --synth $O/consist/D_$v --out $O/consist/agg_$v.md; done;;
qa_v2)       # the chain's QA gate on the 6 smoke scenes of recipe v2
  python -m synth.qa_gate $O/gen_v2/scans/s94* --out $O/qa_v2 --assets $P/mf3dplate/assets_mf3d.jsonl;;
stats_v2)
  python -m eval.simv2_stats $O/gen_v2/scans/s94* --out $O/stats_v2.json;;
consist_v2)
  python -m eval.posefix_consist run $O/gen_v2/scans/s94* --cond D --out $O/consist/D_v2 --nsub 24
  python -m eval.posefix_consist agg --real $O/consist/R --synth $O/consist/D_v2 --out $O/consist/agg_v2.md;;
esac
