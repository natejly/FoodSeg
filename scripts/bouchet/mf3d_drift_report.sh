#!/bin/bash
# usage: mf3d_drift_report.sh OUT.md TAG [TAG...]   (scores raw/<TAG>/{none,real,heavy}/{auto,carve} on the cluster)
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/results/metafood3d/e2e/runs/drift_v1
out=$1; shift
args=""; for t in "$@"; do for c in none real heavy; do for v in auto carve; do [ -d $R/raw/$t/$c/$v ] && args="$args $t:$c:$v=$R/raw/$t/$c/$v"; done; done; done
module load miniconda; source activate $P/envs/thesis; cd $P/pipeline_drift/pipeline; export PYTHONPATH=$PWD
python -m eval.mf3d_drift_report $P/data/metafood3d/e2e_scans_drift/none/orbit $R/split.json $args --out $R/$out --csv $R/${out%.md}.csv
