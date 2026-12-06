#!/bin/bash
# Re-run of the 56 lidar_v3b stock cells of the TEST batch of track MAIN/s3deasy after the repair of the cell lists (docs/S3D_EASY.md: the note of 2026-12-06 in section A, and section 7).
# It is the harness command of scripts/bouchet/s3e_test_submit.sh, unchanged (eval.s3deasy_stock --split TEST --allow-test results/voldial/frozen.json, stock knobs), restricted to the two tags
# EASY_T0_v3b_B_gt_stock and EASY_T0_v3b_B_sam_stock: ONE array 0-27 (task k = the cells k and k+28 of the filtered list = the chain-mask and the GT-mask cell of one scene), CPU only, partition day,
# --nice=500 (scripts/bouchet/s3e_cpu.sbatch).  Nothing else is run: the 56 ip cells, the views and the SAM 3D meshes are not touched.
#   bash scripts/bouchet/s3e_test_rerun_v3b.sh CODE_DIR      CODE_DIR = a tree deployed by scripts/bouchet/s3e_deploy_test.sh <sha of the repair commit or later>
# LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.  The harness skips a capture that has a DONE marker, so the wrong captures of stage 2b (the iphone scans labelled v3b) must have been moved
# aside first (mv to $S/s3deasy/test/stock_wrong_v3b_iphone_stage2b, nothing deleted): the script refuses to submit while captures/ or cells/ of a v3b tag still exists under $S/s3deasy/test/stock, and while the
# v3b lines of the code tree's cells file do not all point at mf3d/var/v3b_nom/stock.  Prints the job id.
set -euo pipefail
CODE=${1:?code dir}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
T=$S/s3deasy/test; IN=$CODE/results/s3deasy/test_inputs
STOCK="python -u -m eval.s3deasy_stock --split TEST --allow-test $CODE/results/voldial/frozen.json --cells $IN/cells_stock_T0_test.tsv --knobs $CODE/results/voldial/round1/inputs/knobs.json --out $T/stock"
CMD="$STOCK --only EASY_T0_v3b_B_gt_stock,EASY_T0_v3b_B_sam_stock --shard \$SLURM_ARRAY_TASK_ID/28"
$SSH bouchet "for t in EASY_T0_v3b_B_gt_stock EASY_T0_v3b_B_sam_stock; do for k in captures cells; do test ! -e $T/stock/\$k/\$t || { echo \"\$k/\$t still exists: move the wrong captures aside first\" >&2; exit 3; }; done; done; \
  test \"\$(grep -P '\tv3b\t' $IN/cells_stock_T0_test.tsv | grep -c '/mf3d/var/v3b_nom/stock/')\" = 56 || { echo 'cells file: the v3b lines do not all point at mf3d/var/v3b_nom/stock' >&2; exit 4; }"
# \$SLURM_ARRAY_TASK_ID stays literal here and is expanded by the job (the sbatch wrapper evals $CMD); variables are exported, then --export=ALL (comma lists truncate in --export=a=b,...)
$SSH bouchet "export CODE=$CODE; export CMD='$CMD'; sbatch --parsable --export=ALL --array=0-27 --job-name=s3e_tv3b --mem=16G $CODE/scripts/bouchet/s3e_cpu.sbatch"
