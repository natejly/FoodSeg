#!/bin/bash
# ONE-SHOT final evaluation of the noise-robust pose refinement (NOT YET RUN).  Run on the Bouchet login node AFTER `bash /tmp/rn_sync.sh`-style sync of the frozen
# pose_refine.py to $PROJ/resume_noise/code_x (code = frozen HEAD baseline).  Do not tune anything after looking at these outputs.
#   cd $PROJ/resume_noise && bash code/scripts/bouchet/noise_final_submit.sh        (DRY=1 echoes the sbatch lines)
# Fresh sets (seeds: drift salt 7001, noise salt 8001; made by noise_prep_final.sbatch, job 33007571) on scratch: nv_f_d nv_f_d15 nv_f_n5 nv_f_n5d (105 NV scans)
# and mf_f_* (125 watertight MF3D scans).  Verifier realisations (secondary): verify2/data/{nv_s1,nv_s1x15,nv_n5,nv_n5_dd,mf_s1,mf_s1x15,mfn5_dd}, scans_dd, mf3d_dd.
# new = code_x with noise_adapt true (sil_pow default 2); base = code, no flags (the current default, run on the same fresh sets).
. ~/project_cpsc4900/cpsc4900_njl36/resume_noise/sets.sh
cd $RN
NEWKW='{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object","noise_adapt":true}'
run() { # SETROOT OUT CODE RKW KEYSFILE NSHARDS
  if [ -n "$DRY" ]; then echo "sbatch SC=$1 OUT=$2 CODEDIR=$3 RKW=$4 KEYS=$5"; return; fi
  echo $2 $(CODEDIR=$3 SC=$1 OUT=$2 FLAGS="" RKW="$4" KEYSFILE="$5" NSHARDS=$6 sbatch --parsable -J nzf_${2//\//_} --array=0-$(($6-1)) --export=ALL $RN/code/scripts/bouchet/noise_vol.sbatch) | tee -a jobs.txt; }
V2=$PROJ/verify2/data
for s in nv_f_d nv_f_d15 nv_f_n5 nv_f_n5d; do run $SCR/$s final/$s/base $RN/code "" "" 8; run $SCR/$s final/$s/new $RN/code_x "$NEWKW" "" 8; done
for s in mf_f_d mf_f_d15 mf_f_n5 mf_f_n5d; do run $SCR/$s final/$s/base $RN/code "" $RN/keys/mf_125.txt 8; run $SCR/$s final/$s/new $RN/code_x "$NEWKW" $RN/keys/mf_125.txt 8; done
# verifier realisations + clean sets: new only (the baseline outputs exist: resume_final/out/<set>/F and verify2/out/<set>/F, bit-identical to HEAD)
run $PROJ/data/nv3d_e2e/scans final/nvc/new $RN/code_x "$NEWKW" "" 8
run $PROJ/data/metafood3d/e2e_scans final/mf3d/new $RN/code_x "$NEWKW" $RN/keys/mf_125.txt 8
run $PROJ/data/nv3d_e2e/scans_dd final/nvd/new $RN/code_x "$NEWKW" "" 8
run $PROJ/resume_pose2/data/mf3d_dd final/mf3dd/new $RN/code_x "$NEWKW" $PROJ/resume_default/keys_mf3d_heldout.txt 8
for s in nv_s1 nv_s1x15 nv_n5 nv_n5_dd; do run $V2/$s final/$s/new $RN/code_x "$NEWKW" "" 8; done
for s in mf_s1 mf_s1x15 mfn5_dd; do run $V2/$s final/$s/new $RN/code_x "$NEWKW" "" 8; done
run $PROJ/resume_hull/data/mf3d_n5 final/mf3dn5/new $RN/code_x "$NEWKW" "" 8
# pose-error instrument on the fresh drifted sets, base and new (GT = undrifted source root)
poseq() { # SET GT KEYS CODE CFG KW
  [ -n "$DRY" ] && { echo "pose $1 $5"; return; }
  CODEDIR=$4 SC=$SCR/$1 GT=$2 OUT=final_pose/$1 CFG=$5 KW="$6" KEYSFILE="$3" NSHARDS=8 sbatch --parsable -J nzfp_$1_$5 --array=0-7 --export=ALL $RN/code/scripts/bouchet/noise_pose.sbatch; }
for s in nv_f_d nv_f_d15 nv_f_n5d; do poseq $s $NVC "" $RN/code base "{}"; poseq $s $NVC "" $RN/code_x new '{"noise_adapt":true}'; done
for s in mf_f_d mf_f_d15 mf_f_n5d; do poseq $s $MFC $RN/keys/mf_125.txt $RN/code base "{}"; poseq $s $MFC $RN/keys/mf_125.txt $RN/code_x new '{"noise_adapt":true}'; done
