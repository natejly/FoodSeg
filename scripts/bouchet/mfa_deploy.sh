#!/bin/bash
# Deploy a commit of this repo for the MF3D arms run (track MAIN/mf3d-arms, development assets, NOT a test result) to $S/mf3d/arms/code_<sha8> (fresh dir; scratch; NOT under $S/frozen), as vfz_deploy.sh / vrs_deploy.sh do:
# `git archive` of the committed state (uncommitted edits cannot enter), the gitignored data copied from the volseg deploy.  The two documents that SEAL.json hashes (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md) are taken
# from the SEALED commit c07844f3 (appendix A of the pre-registration was filled after the seal), so that `python -m eval.frozen_config verify` can check the whole sealed file list against this deployment.
# Also deployed (small tracked files, read by eval.mfa_prep and the verify job): results/voldial/easy_split_v2.tsv (the category-level DEV / TEST split), results/mf3d/easy_objects.tsv (object metadata), and
# results/confirm/sealed/SEAL.json (the sealed file hashes: READ by the verify job, never written; the verify job derives $V/sealed_files.json from it).
#   bash scripts/bouchet/mfa_deploy.sh [COMMIT]      (run from the repo root; prints the code dir; refuses an existing dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
D=$S/mf3d/arms/code_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/voldial/easy_split_v2.tsv results/mf3d/easy_objects.tsv results/confirm/sealed/SEAL.json | $SSH bouchet "mkdir -p $S/mf3d/arms/logs && test ! -e $D && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $D"
echo $D
