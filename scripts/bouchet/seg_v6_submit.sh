#!/bin/bash
# v6 single confirmatory run (seg-upgrade Task 3). Runs on the laptop; talks to bouchet by ssh. Usage:  bash seg_v6_submit.sh deploy|marker|submit  (FREEZE commit = current git HEAD, must be the freeze commit)
# deploy : git archive of HEAD (pipeline, scripts) + COMMIT + v6 list to $W/code_<F8>, list compared with cmp
# marker : writes $W/FREEZE_v6_<F8>.json {"commit": F, "adapter_sha256": ..., "set": "v6h"}  (only after the freeze commit exists)
# submit : 3 GPU dumps -> 3 replay arrays (C0, C1, C3) -> 3 overlaps -> 2 compares (C1 vs C0, C3 vs C1); prints job ids. Submit ONCE.
set -euo pipefail
F=$(git rev-parse ${FREEZE:-HEAD}); F8=${F:0:8}; PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/seg_upgrade; CODE=$W/code_$F8; MK=$W/FREEZE_v6_$F8.json
AD=aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f
SSH="ssh -o BatchMode=yes -o ConnectTimeout=8 bouchet"
case "${1:?}" in
deploy)
  git archive $F pipeline scripts data/density | $SSH "set -e; test ! -e $CODE; mkdir -p $CODE $W/splits; tar -x -C $CODE; echo $F > $CODE/COMMIT"
  scp -o BatchMode=yes results/seg_upgrade/splits/v6.txt bouchet:$W/splits/v6.txt
  $SSH "sha256sum $W/splits/v6.txt"; shasum -a 256 results/seg_upgrade/splits/v6.txt;;
marker)
  $SSH "set -e; test ! -e $MK; echo '{\"commit\": \"$F\", \"adapter_sha256\": \"$AD\", \"set\": \"v6h\"}' > $MK; cat $MK";;
submit)
  $SSH "set -euo pipefail; cd $W; S=$CODE/scripts/bouchet/seg_upgrade_eval.sbatch
   E=ALL,CODE=$CODE,SET=v6,FREEZE_MARKER=$MK
   d(){ sbatch --parsable --export=\$E,STAGE=dump,GEN=\$1,ARM=\$2 \$S; }
   r(){ sbatch --parsable --dependency=afterok:\$2 --partition=day --gpus=0 --time=04:00:00 --array=0-15 --export=\$E,STAGE=run,ARMCFG=\$1 \$S; }
   o(){ sbatch --parsable --dependency=afterok:\$2 --partition=day --gpus=0 --time=04:00:00 --export=\$E,STAGE=ov,ARMCFG=\$1 \$S; }
   c(){ sbatch --parsable --dependency=afterok:\$3:\$4 --partition=day --gpus=0 --time=02:00:00 --export=\$E,STAGE=compare,REF=\$1,ARM=\$2 \$S; }
   D0=\$(d food stock); D1=\$(d single stock); D3=\$(d single lora)
   R0=\$(r C0 \$D0); R1=\$(r C1 \$D1); R3=\$(r C3 \$D3)
   O0=\$(o C0 \$R0); O1=\$(o C1 \$R1); O3=\$(o C3 \$R3)
   CA=\$(c C0 C1 \$O0 \$O1); CB=\$(c C1 C3 \$O1 \$O3)
   echo dumps \$D0 \$D1 \$D3 runs \$R0 \$R1 \$R3 ov \$O0 \$O1 \$O3 compare_A \$CA compare_B \$CB";;
resubmit)  # 2026-11-30 deviation (PREREG): dumps already COMPLETED and valid; rerun replay->ov->compare only, CPU. Run as: FREEZE=8ddfaac5 bash seg_v6_submit.sh resubmit
  $SSH "set -euo pipefail; cd $W; S=$CODE/scripts/bouchet/seg_upgrade_eval.sbatch
   E=ALL,CODE=$CODE,SET=v6,FREEZE_MARKER=$MK
   r(){ sbatch --parsable --partition=day --gpus=0 --time=04:00:00 --array=0-15 --export=\$E,STAGE=run,ARMCFG=\$1 \$S; }
   o(){ sbatch --parsable --dependency=afterok:\$2 --partition=day --gpus=0 --time=04:00:00 --export=\$E,STAGE=ov,ARMCFG=\$1 \$S; }
   c(){ sbatch --parsable --dependency=afterok:\$3:\$4 --partition=day --gpus=0 --time=02:00:00 --export=\$E,STAGE=compare,REF=\$1,ARM=\$2 \$S; }
   R0=\$(r C0); R1=\$(r C1); R3=\$(r C3)
   O0=\$(o C0 \$R0); O1=\$(o C1 \$R1); O3=\$(o C3 \$R3)
   CA=\$(c C0 C1 \$O0 \$O1); CB=\$(c C1 C3 \$O1 \$O3)
   echo runs \$R0 \$R1 \$R3 ov \$O0 \$O1 \$O3 compare_A \$CA compare_B \$CB";;
esac
