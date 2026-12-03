#!/bin/bash
# Rebuild every table of docs/VOLUME_ORACLE_LABELS.md from the cluster run JSONs (CPU, local venv; scoring is numpy only).
#   bash scripts/bouchet/volseg_report.sh [BOOT]     (run from the repo root; needs ssh access to bouchet as in the segbench BRIEF, and PYTHONPATH=pipeline python with numpy)
set -euo pipefail
BOOT=${1:-2000}; W=${W:-/tmp/volseg}; PY=${PY:-/tmp/foodseg-venv/bin/python}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
mkdir -p $W/out
rsync -a -e "$SSH" --exclude work --exclude '*.lift.npz' --exclude segs bouchet:$S/volseg/out/ $W/out/
for f in gtinfo.json lists/all.txt lists/c1.txt; do scp -q -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet:$P/volseg/$f $W/$(basename $f); done
cd pipeline
sc() { out=$1; scenes=$2; ref=$3; title=$4; shift 4; args=(); for a in "$@"; do args+=(--arm "$a"); done
  PYTHONPATH=. $PY -m eval.volseg_score --runs $W/out --gtinfo $W/gtinfo.json --scenes $W/$scenes --ref $ref --out $W/rep/$out --boot $BOOT --title "$title" "${args[@]}" > /dev/null; }
# R1 ladder, SAM C1 masks, 25 scenes (12 pilot + 13 crowded DEV)
sc R1_ladder_sam c1.txt sam_B_raw "R1 ladder on SAM 3 C1 masks (25 DEV scenes)" \
  sam_B_raw=sam:B:raw sam_B_corr=sam:B:corr sam_P_raw=sam:P:raw sam_N_raw=sam:N:raw sam_NP_raw=sam:NP:raw sam_NP_corr=sam:NP:corr sam_P_corr=sam:P:corr sam_N_corr=sam:N:corr \
  gt_B_raw=gt:B:raw gt_P_raw=gt:P:raw gt_N_raw=gt:N:raw gt_NP_raw=gt:NP:raw gt_B_corr=gt:B:corr gt_NP_corr=gt:NP:corr \
  sam_B_raw_compPart=sam:B:raw:compPart sam_B_raw_compTot=sam:B:raw:compTot sam_B_raw_scenePart=sam:B:raw:scenePart sam_B_raw_sceneTot=sam:B:raw:sceneTot \
  gt_NP_raw_compPart=gt:NP:raw:compPart gt_NP_raw_compTot=gt:NP:raw:compTot gt_B_raw_compPart=gt:B:raw:compPart gt_B_raw_compTot=gt:B:raw:compTot
# R2 ladder, GT masks only, 40 scenes
sc R2_ladder_gt all.txt gt_B_raw "R2 ladder with GT masks (40 DEV scenes: 12 pilot + 28 crowded)" \
  gt_B_raw=gt:B:raw gt_B_corr=gt:B:corr gt_P_raw=gt:P:raw gt_N_raw=gt:N:raw gt_NP_raw=gt:NP:raw gt_P_corr=gt:P:corr gt_N_corr=gt:N:corr gt_NP_corr=gt:NP:corr \
  gt_B_raw_compPart=gt:B:raw:compPart gt_B_raw_compTot=gt:B:raw:compTot gt_NP_raw_compPart=gt:NP:raw:compPart gt_NP_raw_compTot=gt:NP:raw:compTot gt_B_raw_scenePart=gt:B:raw:scenePart
# R3 geometric refinement into volume (25 scenes)
sc R3_geom c1.txt sam_B_raw "R3 frozen geometric refinement (G0) and ablations into the volume stage" \
  sam_B_raw=sam:B:raw sam_B_corr=sam:B:corr seg_G0_raw=seg_G0:B:raw seg_G0_corr=seg_G0:B:corr seg_G1_concave_raw=seg_G1:B:raw seg_G2_completeonly_raw=seg_G2:B:raw \
  seg_G3_countonly_raw=seg_G3:B:raw seg_G4_nobound_raw=seg_G4:B:raw sam_NP_raw=sam:NP:raw seg_G0_NP_raw=seg_G0np:NP:raw gt_B_raw=gt:B:raw
sc R3b_geom_NP c1.txt sam_NP_raw "R3b frozen geometric refinement with oracle sensing (noise-free depth + GT poses; geom recomputed on that cloud)" \
  sam_NP_raw=sam:NP:raw seg_G0_NP_raw=seg_G0np:NP:raw seg_G0_NP_corr=seg_G0np:NP:corr sam_NP_corr=sam:NP:corr gt_NP_raw=gt:NP:raw
# R4 cheap arms (25 scenes, SAM) and joint carve on GT masks (40 scenes)
sc R4_arms_sam c1.txt sam_B_raw "R4 arms on SAM C1 masks: merge by name, joint carve of touching groups" \
  sam_B_raw=sam:B:raw sam_B_corr=sam:B:corr mname_raw=sam_mname:B:raw mname_corr=sam_mname:B:corr joint3_raw=joint3_sam:B:raw:joint=sam joint3_corr=joint3_sam:B:corr:joint=sam \
  joint6_raw=joint6_sam:B:raw:joint=sam joint6_corr=joint6_sam:B:corr:joint=sam sam_NP_raw=sam:NP:raw mname_NP_raw=sam_mname:NP:raw joint3_NP_raw=joint3_sam:NP:raw:joint=sam joint6_NP_raw=joint6_sam:NP:raw:joint=sam
sc R4_joint_gt all.txt gt_B_raw "R4 joint carve with GT masks (40 scenes)" \
  gt_B_raw=gt:B:raw gt_B_corr=gt:B:corr joint3_raw=joint3_gt:B:raw:joint=gt joint3_corr=joint3_gt:B:corr:joint=gt joint6_raw=joint6_gt:B:raw:joint=gt joint6_corr=joint6_gt:B:corr:joint=gt \
  gt_NP_raw=gt:NP:raw joint3_NP_raw=joint3_gt:NP:raw:joint=gt joint6_NP_raw=joint6_gt:NP:raw:joint=gt
# R5 sensitivity: "food" prompt dump (C0 = merge name, the earlier default), 40 scenes
sc R5_food_prompt all.txt food_none_raw "R5 'food'-prompt SAM dump, 40 DEV scenes: merge none vs merge name" \
  food_none_raw=food_none:B:raw food_none_corr=food_none:B:corr food_C0_raw=food_C0:B:raw food_C0_corr=food_C0:B:corr food_C0_NP_raw=food_C0:NP:raw gt_B_raw=gt:B:raw
# R6 non-oracle sensor arms: pose refinement off (D1), noise_adapt pose refinement (D2); GT masks 40 scenes, SAM 25 scenes
sc R6_sensor_gt all.txt gt_B_raw "R6 pose-refinement arms, GT masks (40 DEV scenes)" \
  gt_B_raw=gt:B:raw gt_B_corr=gt:B:corr gt_noref_raw=gt_noref:B:raw gt_noref_corr=gt_noref:B:corr gt_nadapt_raw=gt_nadapt:B:raw gt_nadapt_corr=gt_nadapt:B:corr gt_P_raw=gt:P:raw
sc R6_sensor_sam c1.txt sam_B_raw "R6 pose-refinement arms, SAM C1 masks (25 DEV scenes)" \
  sam_B_raw=sam:B:raw sam_B_corr=sam:B:corr sam_noref_raw=sam_noref:B:raw sam_noref_corr=sam_noref:B:corr sam_nadapt_raw=sam_nadapt:B:raw sam_nadapt_corr=sam_nadapt:B:corr sam_P_raw=sam:P:raw
echo reports in $W/rep
