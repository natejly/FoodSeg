#!/bin/bash
# Rebuild the dishfit tables from the cluster run JSONs (CPU, local venv, numpy only):  bash scripts/bouchet/dishfit_report.sh [BOOT] [TAGS...]
# Needs ssh access to bouchet as in CLAUDE.md and PYTHONPATH=pipeline python with numpy/scipy.  Output: $W/rep/<name>/report.md
set -euo pipefail
BOOT=${1:-2000}; W=${W:-/tmp/dishfit}; PY=${PY:-/tmp/foodseg-venv/bin/python}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
mkdir -p $W/cl
rsync -a -e "$SSH" --exclude work --exclude '*.lift.npz' --exclude dump bouchet:$S/dishfit/out/ $W/cl/
for f in gtinfo.json lists/all.txt lists/c1.txt; do scp -q -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet:$P/volseg/$f $W/$(basename $f); done
cd pipeline
sc() { out=$1; scenes=$2; ref=$3; title=$4; shift 4; args=(); for a in "$@"; do args+=(--arm "$a"); done
  PYTHONPATH=. $PY -m eval.volseg_score --runs $W/cl --gtinfo $W/gtinfo.json --scenes $W/$scenes --ref $ref --out $W/rep/$out --boot $BOOT --title "$title" "${args[@]}" > /dev/null; }
# D1 ceiling: true dish vs stock, three sensing rungs (GT masks, 40 DEV scenes)
sc D1_ceiling_B all.txt stock_B "D1 true-dish ceiling, rung B (shipped sensing), GT masks, 40 DEV scenes" stock_B=gt_stock:B:raw oracle_B=gt_oracle:B:raw oracle_s_B=gt_oracle_s:B:raw stockc_B=gt_stockc:B:raw
sc D1_ceiling_NP all.txt stock_NP "D1 true-dish ceiling, rung NP (GT poses + clean depth)" stock_NP=gt_stock:NP:raw oracle_NP=gt_oracle:NP:raw oracle_s_NP=gt_oracle_s:NP:raw stockc_NP=gt_stockc:NP:raw
sc D1_ceiling_P all.txt stock_P "D1 true-dish ceiling, rung P (GT poses, noisy depth)" stock_P=gt_stock:P:raw oracle_P=gt_oracle:P:raw oracle_s_P=gt_oracle_s:P:raw
echo reports in $W/rep
