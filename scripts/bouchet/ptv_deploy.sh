#!/bin/bash
# Deploy a COMMITTED state of this repo for the full-plates stage 2 runs (eval.plates_threevol; development data, CPU only) to $S/fullplates/code_<sha8> (a fresh directory on scratch), as szp_deploy.sh does:
# `git archive` of the committed state (uncommitted edits cannot enter) plus the gitignored data tree copied from the volseg deploy.  Shipped: pipeline, scripts, the frozen A1 config, the scene lists of the three
# roots (validation, sealed-1 main, sealed-1 v3b_nom).  NOT shipped: anything of the second sealed set.  Afterwards the sha256 of the files the jobs run are compared between the committed and the deployed copy
# (any difference is an error), and the code the replay runs is compared with the code of the chains it replays (cluster `cmp`, information: the volume path files of the sealed chain's code dir and of the validation chain's;
# the collector job also runs `python -m eval.frozen_config verify results/confirm/sealed/SEAL.json` on the deployment, 810 files).  The two scene lists of the validation repeat roots (valrep2, valrep3) are shipped too, and the
# replay's code is compared with the code dir of the validation repeat chains ($S/valrep/pcode_cf1d6bec) as well.
#   bash scripts/bouchet/ptv_deploy.sh [COMMIT]      (run from the repo root on this machine; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/fullplates/code_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/valcap/val_plates_both.txt results/confirm/sealed/SEAL.json results/confirm/sealed/lists/main results/confirm/sealed/lists/v3b_nom results/valrep/val_plates_rep2_ok.txt results/valrep/val_plates_rep3_ok.txt | gzip -1 \
  | $SSH bouchet "mkdir -p $S/fullplates/logs $S/fullplates/tv && test ! -e $D && mkdir -p $D && tar -xz -C $D && echo $C > $D/COMMIT && mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $D"      # the two documents the seal hashes, as of the sealed commit (szp_deploy.sh does the same): `eval.frozen_config verify` runs in the collector job
for f in pipeline/eval/plates_threevol.py pipeline/eval/realsession_threevol.py pipeline/eval/frozen_run.py pipeline/eval/frozen_config.py pipeline/eval/szp_run.py pipeline/eval/corrfit_dual_run.py \
         pipeline/foodscan/volume.py pipeline/foodscan/run_meal.py pipeline/foodscan/main.py scripts/bouchet/ptv.sbatch results/valcap/val_plates_both.txt results/confirm/sealed/lists/main/T2.txt results/confirm/sealed/lists/v3b_nom/T2.txt \
         results/valrep/val_plates_rep2_ok.txt results/valrep/val_plates_rep3_ok.txt; do
  L=$(git show "$C:$f" | sha256sum | cut -d' ' -f1); R=$($SSH bouchet "sha256sum $D/$f" | cut -d' ' -f1)
  if [ "$L" != "$R" ]; then echo "SHA256 MISMATCH $f: committed $L deployed $R" >&2; exit 1; fi
  echo "sha256 identical $L $f"
done
$SSH bouchet "cd $D; for CH in $S/frozen/code_c07844f3 $S/valdev/code_15bda3e4 $S/valrep/pcode_cf1d6bec; do n=0; d=0; for f in \$(find pipeline/foodscan pipeline/eval/frozen_run.py pipeline/eval/frozen_config.py pipeline/eval/frozen_gpu.py pipeline/eval/sp2_filter.py pipeline/eval/corrfit_dual_run.py -name '*.py' | sort); do n=\$((n+1)); cmp -s \$f \$CH/\$f || { d=\$((d+1)); echo \"DIFFERS from the chain's code: \$f (\$CH)\"; }; done; echo \"code of the replay vs \$CH: \$n files compared, \$d differ\"; done; test -s $D/data/nutrition_local.csv && echo 'data tree present'"
echo $D
