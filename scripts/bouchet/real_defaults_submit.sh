#!/bin/bash
# Run on the cluster login node:  cd $PROJ/resume_default2 && bash scripts/real_defaults_submit.sh   (copies of the sbatch live in scripts/)
# Config name = <ref>_<variant>: ref r0 (refine off) / r1 (refine on); variant D (default) S HS ALL.
cd ~/project_cpsc4900/cpsc4900_njl36/resume_default2
RKW='{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
HELD=$(cat keys_mf3d_heldout.txt)
declare -A VF=([D]="" [S]="--support-local" [HS]="--halo-fix --support-local" [ALL]="--mask-evidence")
sub() {   # SET CFG F RKW KEYS NSHARDS
  SET=$1 CFG=$2 F="$3" RKW="$4" KEYS="$5" NSHARDS=$6 sbatch --parsable --array=0-$(($6-1)) -J rd2_$1_$2 --export=ALL scripts/real_defaults_run.sbatch
}
for v in D S HS ALL; do
  echo mf3d r0_$v $(sub mf3d r0_$v "${VF[$v]}" "" "" 4)
  echo mf3d r1_$v $(sub mf3d r1_$v "${VF[$v]}" "$RKW" "" 16)
  echo nvc r0_$v $(sub nvc r0_$v "${VF[$v]}" "" "" 2)
  echo nvc r1_$v $(sub nvc r1_$v "${VF[$v]}" "$RKW" "" 8)
  echo nvd r0_$v $(sub nvd r0_$v "${VF[$v]}" "" "" 2)
  echo nvd r1_$v $(sub nvd r1_$v "${VF[$v]}" "$RKW" "" 8)
  echo mf3dd r0_$v $(sub mf3dd r0_$v "${VF[$v]}" "" "$HELD" 1)
  echo mf3dd r1_$v $(sub mf3dd r1_$v "${VF[$v]}" "$RKW" "$HELD" 8)
  echo mf3dn5 r0_$v $(sub mf3dn5 r0_$v "${VF[$v]}" "" "" 2)
done
# mask-error sensitivity, MF3D held-out 63, refine off (mask px of the 480x360 stored GT masks)
for v in S ALL; do
  for p in d-3 d-2 d-1 d1 d2 d3 n1 n2; do
    case $p in d*) PJ="{\"dilate\":${p#d}}";; n*) PJ="{\"noise\":${p#n},\"seed\":1}";; esac
    echo mf3d p${p}_$v $(sub mf3d p${p}_$v "${VF[$v]} --mask-perturb $PJ" "" "$HELD" 1)
  done
done
