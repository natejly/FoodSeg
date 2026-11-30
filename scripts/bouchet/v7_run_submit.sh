#!/bin/bash
# v7h single confirmatory run of the frozen plated stack. Runs on the laptop, talks to bouchet by ssh. Usage: bash v7_run_submit.sh deploy|marker|submit
# Code = EXACT training tree 8764833e (git archive pipeline scripts data, COMMIT file; fingerprint of foodscan/ must equal the checkpoint's), + the frozen checkpoint, + the v7 files taken from the CURRENT checkout
# (scripts/bouchet/v7_run.sbatch, pipeline/eval/v7_score.py: neither is in foodscan/, so the fingerprint is unchanged). No --force, FINGERPRINT_SKIP untouched.
set -euo pipefail
C=8764833e1e98b2718d97a3fa31e0ad71715723c1; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/v7/code_8764833e; MK=$P/v7/FREEZE_v7h.json
CK=3c4b7ecd96396b9d09ac527d1ca7c2b3107bf2a5d823d584d32235fc171e25f4
SSH="ssh -o BatchMode=yes -o ConnectTimeout=8 bouchet"
case "${1:?}" in
deploy)
  git archive $C pipeline scripts data | $SSH "set -e; test ! -e $CODE; mkdir -p $CODE; tar -x -C $CODE; echo $C > $CODE/COMMIT"
  scp -o BatchMode=yes results/plated_volume/frozen/stack_sam.pkl bouchet:$CODE/stack_sam.pkl
  scp -o BatchMode=yes scripts/bouchet/v7_run.sbatch bouchet:$CODE/scripts/bouchet/v7_run.sbatch
  scp -o BatchMode=yes pipeline/eval/v7_score.py bouchet:$CODE/pipeline/eval/v7_score.py
  $SSH "sha256sum $CODE/stack_sam.pkl; ls $CODE/data/density | head -3; cat $CODE/COMMIT";;
marker)
  $SSH "set -e; test ! -e $MK; echo '{\"commit\": \"$C\", \"adapter_sha256\": \"$CK\", \"set\": \"v7h\"}' > $MK; cat $MK";;
submit)  # dumps (2 GPU jobs, 30 min cap each = 1.0 GPU-h hard cap) -> replay arrays -> score. Submit ONCE.
  $SSH "set -euo pipefail; mkdir -p $P/v7/logs; S=$CODE/scripts/bouchet/v7_run.sbatch; E=ALL,CODE=$CODE,MARKER=$MK
   DF=\$(sbatch --parsable --partition=gpu_rtx6000 --gpus=1 --cpus-per-task=8 --mem=48G --time=00:30:00 --export=\$E,STAGE=dump,GEN=food \$S)
   DS=\$(sbatch --parsable --partition=gpu_rtx6000 --gpus=1 --cpus-per-task=8 --mem=48G --time=00:30:00 --export=\$E,STAGE=dump,GEN=single \$S)
   R0=\$(sbatch --parsable --dependency=afterok:\$DF --array=0-15 --export=\$E,STAGE=run,ARM=A0 \$S)
   R1=\$(sbatch --parsable --dependency=afterok:\$DS --array=0-15 --export=\$E,STAGE=run,ARM=A1 \$S)
   SC=\$(sbatch --parsable --dependency=afterok:\$R0:\$R1 --time=02:00:00 --export=\$E,STAGE=score \$S)
   echo dump_food \$DF dump_single \$DS run_A0 \$R0 run_A1 \$R1 score \$SC";;
esac
