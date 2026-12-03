W=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating
mkdir -p $W/plan_m; : > $W/plan_m/pairs.tsv; : > $W/plan_m/heaped.txt
while IFS=$'\t' read -r sid rest; do
  miss=0
  for a in tidy natural; do [ -f $W/gen_$a/scans/$sid/gt.json ] || miss=1; done
  if grep -qx "$sid" $W/plan/heaped.txt && [ ! -f $W/gen_heaped/scans/$sid/gt.json ]; then miss=1; echo $sid >> $W/plan_m/heaped.txt; fi
  [ $miss = 1 ] && grep -P "^$sid\t" $W/plan/pairs.tsv >> $W/plan_m/pairs.tsv
done < $W/plan/pairs.tsv
ln -sf $W/plan/plan.json $W/plan_m/plan.json; ln -sf $W/plan/assets_all.jsonl $W/plan_m/assets_all.jsonl
cut -f1 $W/plan_m/pairs.tsv | tr '\n' ' '; wc -l < $W/plan_m/pairs.tsv
