#!/bin/bash
# Submit the TEST batch of track MAIN/s3deasy (docs/S3D_EASY.md A3.w 3 and 4) through scripts/bouchet/s3e_cpu.sbatch (CPU, partition day, --nice=500) and scripts/bouchet/s3e_gpu_test.sbatch (ONE GPU job, --nice=500).
# Run from the repo root on this machine (it only uses the one allowed ssh form and `sbatch`; nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#
#   bash scripts/bouchet/s3e_test_submit.sh CODE_DIR [WHICH]
#     CODE_DIR  a tree deployed by scripts/bouchet/s3e_deploy_test.sh
#     WHICH     all (default) = the five jobs below | cpu = the first four, no GPU job | gpu = only the GPU job (no dependency: the views must exist)
#   1 GT    s3e_tgtv   array 0-3    the GT-mask views of the 28 TEST scenes ($T/views/gt__...)
#   2 REP   s3e_trep   array 0-27   the stock cell EASY_T0_ip_B_sam_stock of every scene (the replay of the chain's masks; captures $T/stock/captures/...)
#   3 OTH   s3e_tstk   array 0-27   the other 84 stock cells: EASY_T0_v3b_B_sam_stock, EASY_T0_{ip,v3b}_B_gt_stock (the captures the fits of the next stage need)
#   4 SAM   s3e_tsam   after REP     tools.s3deasy_test_items (the scored instance id per scene) then the chain-mask views ($T/views/sam__...)
#   5 GPU   s3e_trun   after GT and SAM (afterok): SAM 3D on the views, gpu_h100,gpu_h200, --nice=500, --time=02:30:00 ($T/sam3d_out; markers $T/DONE_s3e_test / FAILED_s3e_test)
# Prints one line `GT=.. REP=.. OTH=.. SAM=.. GPU=..`.  T = $S/s3deasy/test.  The harness runs in TEST mode (eval.s3deasy_stock --split TEST --allow-test results/voldial/frozen.json), stock-knob cells only.
set -euo pipefail
CODE=${1:?code dir}; WHICH=${2:-all}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
T=$S/s3deasy/test; IN=$CODE/results/s3deasy/test_inputs
STOCK="python -u -m eval.s3deasy_stock --split TEST --allow-test $CODE/results/voldial/frozen.json --cells $IN/cells_stock_T0_test.tsv --knobs $CODE/results/voldial/round1/inputs/knobs.json --out $T/stock"

submit() {   # submit NAME ARRAY CMD [DEPENDENCY]  -> job id; \$SLURM_ARRAY_TASK_ID stays literal here and is expanded by the job (the sbatch wrapper evals $CMD)
  local NAME=$1 ARR=$2 CMD=$3 DEP=${4:-} A="" D=""
  [ -n "$ARR" ] && A="--array=$ARR"
  [ -n "$DEP" ] && D="--dependency=$DEP"
  $SSH bouchet "export CODE=$CODE; export CMD='$CMD'; sbatch --parsable --export=ALL $A $D --job-name=$NAME --mem=16G $CODE/scripts/bouchet/s3e_cpu.sbatch"
}

GT=-; REP=-; OTH=-; SAM=-; GPU=-
if [ "$WHICH" != gpu ]; then
  GT=$(submit s3e_tgtv 0-3 "python -u -m eval.s3deasy_views gt --list $IN/gt_list_test.tsv --out $T/views --prefix gt --k 12 --shard \$SLURM_ARRAY_TASK_ID --nshards 4")
  REP=$(submit s3e_trep 0-27 "$STOCK --only EASY_T0_ip_B_sam_stock --shard \$SLURM_ARRAY_TASK_ID/28")
  OTH=$(submit s3e_tstk 0-27 "$STOCK --only EASY_T0_v3b_B_sam_stock,EASY_T0_ip_B_gt_stock,EASY_T0_v3b_B_gt_stock --shard \$SLURM_ARRAY_TASK_ID/28")
  SAM=$(submit s3e_tsam "" "python -u -m tools.s3deasy_test_items --scenes $IN/scenes_test.txt --cells-dir $T/stock/cells/EASY_T0_ip_B_sam_stock --scan-root $S/mf3d/gen/scans --out $T/sam_items_T0_test.csv --check $T/sam_items_check.json && python -u -m eval.s3deasy_views sam --items $T/sam_items_T0_test.csv --replay $T/stock/captures/EASY_T0_ip_B_sam_stock --out $T/views --k 12" "afterok:$REP")
fi
if [ "$WHICH" != cpu ]; then
  DEPARG=""
  [ "$WHICH" = all ] && DEPARG="--dependency=afterok:$GT:$SAM"
  GPU=$($SSH bouchet "export CODE=$CODE SCENES=$IN/scenes_test.txt ITEMS=$T/sam_items_T0_test.csv; sbatch --parsable --export=ALL -p gpu_h100,gpu_h200 --nice=500 --time=02:30:00 --job-name=s3e_trun $DEPARG $CODE/scripts/bouchet/s3e_gpu_test.sbatch")
fi
echo "GT=$GT REP=$REP OTH=$OTH SAM=$SAM GPU=$GPU"
