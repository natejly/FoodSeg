#!/bin/bash
# Step 2 driver on the Bouchet login node, run AFTER the 150-scene generation (synthv5_gen.sbatch, set `v5h`) has finished.
#   1. scene list, inventory and the disjointness check vs the 820 training scenes (strict generators + templates), output saved to $R/report/disjointness_heldout.txt
#   2. run_meal on every scene, six configs (own result roots under $O):
#        default_gt / default_sam           defaults, GT masks / SAM 3 masks (oracle names as prompts)
#        adapt_gt / adapt_sam               --pose-refine-kw {"noise_adapt": true} (merged over run_meal's built-in kwargs, see runmeal_learned_run.py)
#        shrink_gt / shrink_sam             FOODSCAN_GRAVITY_GATE_MODE=shrink
#        rml_default_gt / rml_default_sam   defaults with the snapshot the frozen learned correction was trained on ($P/resume_rmlearn/code) -> synth_learn.apply is applicable there
#   usage: [ONLY=gt|sam] bash synthv5_heldout_submit.sh [check|run]      (DRY=1 echoes)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthv5; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5; H=$S/heldout; O=$S/heldout_runs
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
mkdir -p $R/report $O
case "${1:-check}" in
check)
  for d in $H/scans/s*; do [ -e "$d/gt.json" ] && case "$d" in *.tmp) ;; *) printf 'v5h\t%s\n' "$d";; esac; done > $R/lists_heldout.txt
  grep -E '^(gtrain|gval|v3train|v3val)[[:space:]]' $R/lists_all.txt > $R/lists_train820.txt
  wc -l $R/lists_heldout.txt $R/lists_train820.txt
  cat $R/lists_train820.txt $R/lists_heldout.txt | grep -E '^(gtrain|gval|v3train|v3val|v5h)[[:space:]]' > $R/lists_check.txt
  cd $R/code/pipeline; export PYTHONPATH=$PWD
  python -m eval.v5_split inventory $R/inv_heldout.json $R/lists_check.txt
  python -m eval.v5_split check $R/inv_heldout.json --train gtrain,gval,v3train,v3val --held v5h --strict-generators --strict-templates | tee $R/report/disjointness_heldout.txt
  ;;
run)
  sb() { if [ -n "${DRY:-}" ]; then echo "sbatch $*"; else sbatch --parsable "$@"; fi; }
  NEWKW='{"noise_adapt": true}'
  go() { # NAME COND [CODE] [PRKW] [GATE]
    [ -n "${ONLY:-}" ] && [ "$2" != "$ONLY" ] && return 0       # ONLY=gt|sam: submit one mask kind (results already present are skipped, so re-running after more scenes finish is safe)
    local part=day gp=(); [ $2 = sam ] && { part=gpu_rtx6000; gp=(--gpus=1); }
    echo $1 $(CODE=${3:-$R/code} OUT=$O/$1 COND=$2 LIST=$R/lists_heldout.txt PRKW="${4:-}" FOODSCAN_GRAVITY_GATE_MODE=${5:-hard} \
      sb --partition=$part ${gp[@]+"${gp[@]}"} --array=0-7 -J v5run_$1 --export=ALL $R/synthv5_run.sbatch)
  }
  go default_gt gt; go default_sam sam
  go adapt_gt gt "" "$NEWKW"; go shrink_gt gt "" "" shrink
  go adapt_sam sam "" "$NEWKW"; go shrink_sam sam "" "" shrink
  go rml_default_gt gt $P/resume_rmlearn/code; go rml_default_sam sam $P/resume_rmlearn/code
  ;;
esac
