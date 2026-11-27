#!/bin/bash
# Tables of the iphone_v2 stress test -> $R/STRESS_IPHONE_tables.md. Plain bash on the login node / a day job; no interactive use.
#   rows: clean (iphone_v2 noise, true poses) and drifted (verify2_drift, salt 9001), NV-3D test half 41 / all 99, MF3D held-out 63 / all 125;
#   columns: default | noise_adapt | shrink (FOODSCAN_GRAVITY_GATE_MODE=shrink, default pose refine). Paired bootstrap over scans vs default (eval.noise_report).
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthv5; NVC=$P/data/nv3d_e2e/scans; MFC=$P/data/metafood3d/e2e_scans
H=$P/resume_default/keys_mf3d_heldout.txt; K125=$P/resume_noise/keys/mf_125.txt
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
cd $R/code/pipeline; export PYTHONPATH=.
O=$R/stress_out
tab() { # TITLE TRUTH SET [extra args]
  t=$1; tr=$2; s=$3; shift 3
  echo; echo "#### $t"; python -m eval.noise_report vol --truth $tr default=$O/$s/default adapt=$O/$s/adapt shrink=$O/$s/shrink --base default "$@"
}
{
echo "# iphone_v2 stress test"; date; echo "snapshot: $(sed -n 1,2p $R/code/SNAPSHOT.txt | tr '\n' ' ')"
for s in nv_i2 nv_i2d; do tab "NV-3D $s, test half 41" $NVC $s --subset test; tab "NV-3D $s, all 99" $NVC $s; done
for s in mf_i2 mf_i2d; do tab "MF3D $s, held-out 63" $MFC $s --keys $H; tab "MF3D $s, all 125" $MFC $s --keys $K125; done
} > $R/STRESS_IPHONE_tables.md 2>&1
echo done >> $R/STRESS_IPHONE_tables.md
