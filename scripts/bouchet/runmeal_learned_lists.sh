#!/bin/bash
# Write the scene lists (<set>\t<scene dir>) under $RL/lists.  Run on the cluster:  bash runmeal_learned_lists.sh [train|eval|fresh]
#   train.txt : v3 train + v3 val (nvpilot_v3) and the generated pool main/{train,val} (seed 2, 2000-2599)
#   eval.txt  : v4 test + v4 novel (nvpilot_v4_test)         fresh.txt : fresh set (seed 3, 3000+) test + novel, only scenes with a finished gt.json
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RL=$P/resume_rmlearn; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p $RL/lists
lst() { for d in $2/s*; do [ -e "$d/gt.json" ] && case "$d" in *.tmp) ;; *) printf '%s\t%s\n' "$1" "$d";; esac; done; }
case "${1:-train}" in
  train) { lst v3train $P/data/synth/nvpilot_v3/train/scans; lst v3val $P/data/synth/nvpilot_v3/val/scans; lst gtrain $S/synthlearn/main/train/scans; lst gval $S/synthlearn/main/val/scans; } > $RL/lists/train.txt; wc -l $RL/lists/train.txt;;
  eval)  { lst v4test $P/data/synth/nvpilot_v4_test/test/scans; lst v4novel $P/data/synth/nvpilot_v4_test/novel/scans; } > $RL/lists/eval.txt; wc -l $RL/lists/eval.txt;;
  fresh) { lst fresh_test $S/rmlearn/fresh/test/scans; lst fresh_novel $S/rmlearn/fresh/novel/scans; } > $RL/lists/fresh.txt; wc -l $RL/lists/fresh.txt;;
esac
