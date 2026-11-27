#!/bin/bash
# Tables of the one-shot final evaluation -> $RN/final_tables.md (run by noise_tables.sbatch after all final jobs; plain bash, no interactive use).
# default = the current default (base code, or the recorded HEAD outputs for the verifier sets), new = noise_adapt, bound = GT-pose F at the same noise.
. ~/project_cpsc4900/cpsc4900_njl36/resume_noise/sets.sh
module load miniconda >/dev/null 2>&1; source activate $PROJ/envs/thesis
cd $RN/code_x/pipeline; export PYTHONPATH=.
O=$RN/out/final; RF=$PROJ/resume_final/out; V2=$PROJ/verify2/out; V2D=$PROJ/verify2/data
H=$PROJ/resume_default/keys_mf3d_heldout.txt
R() { python -m eval.noise_report "$@"; }
tab() { # TITLE TRUTHROOT DEFAULTDIR NEWDIR BOUNDDIR [extra args]
  t=$1; tr=$2; d=$3; n=$4; b=$5; shift 5
  echo; echo "#### $t"; R vol --truth $tr default=$d new=$n bound=$b --base default --bound bound "$@"
}
{
echo "# noise_adapt one-shot held-out evaluation"; date
echo "default and new run from the same snapshot (HEAD b4a2be51 export; new differs only in pose_refine.py). bound = GT-pose F at the same noise."
# ---- fresh seeds (drift salt 7001, noise salt 8001)
for c in "d nvc:$RF/nvc/F:$RF/mf3d/F" "d15 nvc:$RF/nvc/F:$RF/mf3d/F" "n5 x" "n5d x"; do :; done
declare -A BNV=( [d]=$RF/nvc/F [d15]=$RF/nvc/F [n5]=$O/nv_f_n5/base [n5d]=$O/nv_f_n5/base )
declare -A BMF=( [d]=$RF/mf3d/F [d15]=$RF/mf3d/F [n5]=$O/mf_f_n5/base [n5d]=$O/mf_f_n5/base )
for c in d d15 n5 n5d; do
  tab "FRESH NV-3D $c, test half 41" $NVC $O/nv_f_$c/base $O/nv_f_$c/new ${BNV[$c]} --subset test
  tab "FRESH NV-3D $c, all 99" $NVC $O/nv_f_$c/base $O/nv_f_$c/new ${BNV[$c]}
  tab "FRESH MF3D $c, held-out 63" $MFC $O/mf_f_$c/base $O/mf_f_$c/new ${BMF[$c]} --keys $H
  tab "FRESH MF3D $c, all 125" $MFC $O/mf_f_$c/base $O/mf_f_$c/new ${BMF[$c]}
done
# ---- clean 2 mm sets (no drift): new vs recorded default, bound = same
tab "CLEAN NV-3D, test half 41" $NVC $RF/nvc/F $O/nvc/new $RF/nvc/F --subset test
tab "CLEAN NV-3D, all 99" $NVC $RF/nvc/F $O/nvc/new $RF/nvc/F
tab "CLEAN MF3D, held-out 63" $MFC $RF/mf3d/F $O/mf3d/new $RF/mf3d/F --keys $H
tab "CLEAN MF3D, all 125" $MFC $RF/mf3d/F $O/mf3d/new $RF/mf3d/F --keys $RN/keys/mf_125.txt
# ---- verifier realisations (secondary)
tab "VERIFIER NV drift (scans_dd), test half 41" $NVC $RF/nvd/F $O/nvd/new $RF/nvc/F --subset test
tab "VERIFIER NV drift (scans_dd), all 99" $NVC $RF/nvd/F $O/nvd/new $RF/nvc/F
tab "VERIFIER MF drift (mf3d_dd), held-out 63" $MFC $RF/mf3dd/F $O/mf3dd/new $RF/mf3d/F --keys $H
for s in nv_s1 nv_s1x15 nv_n5_dd; do b=$RF/nvc/F; [ $s = nv_n5_dd ] && b=$V2/nv_n5/F
  tab "VERIFIER NV $s, test half 41" $NVC $V2/$s/F $O/$s/new $b --subset test
  tab "VERIFIER NV $s, all 99" $NVC $V2/$s/F $O/$s/new $b; done
tab "VERIFIER NV nv_n5 (5 mm, no drift), all 99" $NVC $V2/nv_n5/F $O/nv_n5/new $V2/nv_n5/F
for s in mf_s1 mf_s1x15; do tab "VERIFIER MF $s, held-out 63" $MFC $V2/$s/F $O/$s/new $RF/mf3d/F --keys $H; done
tab "VERIFIER MF mfn5_dd (5 mm + drift), held-out 63" $MFC $V2/mfn5_dd/F $O/mfn5_dd/new $RF/mf3dn5/F --keys $H
tab "VERIFIER MF mf3dn5 (5 mm, no drift), held-out 63" $MFC $RF/mf3dn5/F $O/mf3dn5/new $RF/mf3dn5/F --keys $H
echo; echo "## pose error before -> after (fresh drifted sets; vertical, horizontal, rotation, breathing)"
for s in nv_f_d nv_f_d15 nv_f_n5d mf_f_d mf_f_d15 mf_f_n5d; do R pose $RN/out/final_pose/$s/base $RN/out/final_pose/$s/new; done
echo; echo "## acceptance / sigma_hat / rho / refine seconds (pose instrument)"
for s in nv_f_d nv_f_d15 nv_f_n5d mf_f_d mf_f_d15 mf_f_n5d; do R gains $RN/out/final_pose/$s/base $RN/out/final_pose/$s/new | tail -n +3; done
} > $RN/final_tables.md 2>&1
echo done >> $RN/final_tables.md
