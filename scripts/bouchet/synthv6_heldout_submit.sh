#!/bin/bash
# v6 held-out set driver (from synthv5_heldout_submit.sh). Generation only + leakage check; NO run_meal / SAM here (v6 is reserved, see results/seg_upgrade/V6.md).
#   gen [START] : submit 15 tasks x 10 scenes from START (default 7000 = scenes 0-149; 7150 = extension 150-299), SEED=6, same recipe as v5
#   sanity      : scene count, expected files, frame counts, gt.json parses (no renders opened, no masks dumped)
#   check       : list + inventory + disjointness vs train+val+dev (the 820 training scenes; dev is a subset of them), output -> $R/report/disjointness_heldout_v6.txt
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/seg_upgrade; V5R=$P/resume_synthv5
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv6; H=$S/heldout
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
mkdir -p $R/report
case "${1:-check}" in
gen) sbatch --parsable --partition=gpu_rtx6000 --gpus=1 --array=0-14 --export=ALL,SPLIT=test,START=${2:-7000},N=10,SEED=6 $(dirname $0)/synthv6_gen.sbatch;;
sanity)
  python - <<PY
import json,glob,os
ds=sorted(d for d in glob.glob("$H/scans/s*") if not d.endswith(".tmp") and os.path.exists(d+"/gt.json"))
print(len(ds),"scenes with gt.json")
for d in ds: json.load(open(d+"/gt.json"))
print(sorted(os.listdir(ds[0])))
PY
  ;;
check)
  for d in $H/scans/s*; do [ -e "$d/gt.json" ] && case "$d" in *.tmp) ;; *) printf 'v6h\t%s\n' "$d";; esac; done > $R/lists_heldout_v6.txt
  grep -E '^(gtrain|gval|v3train|v3val)[[:space:]]' $V5R/lists_all.txt > $R/lists_train820.txt
  wc -l $R/lists_heldout_v6.txt $R/lists_train820.txt
  cat $R/lists_train820.txt $R/lists_heldout_v6.txt > $R/lists_check_v6.txt
  cd $R/v6_code/pipeline; export PYTHONPATH=$PWD
  python -m eval.v5_split inventory $R/inv_heldout_v6.json $R/lists_check_v6.txt
  python -m eval.v5_split check $R/inv_heldout_v6.json --train gtrain,gval,v3train,v3val --held v6h --strict-generators --strict-templates | tee $R/report/disjointness_heldout_v6.txt
  ;;
esac
