#!/bin/bash
# pull small result.json files of the ladder + GT decomposition into raw/
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/synth/raw
ssh -o BatchMode=yes bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_diag/synth; tar cf - $(ls -d G_v3 G_v4 N_v3 N_v4 GN_v3 GN_v4 D2_v3 D2_v4 | while read d; do ls $d/scans/*/result.json; done)' | tar xf - -C $W
ssh -o BatchMode=yes bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_diag/synth; tar cf - GT_v3 GT_v4' | tar xf - -C $W/GT
ls $W
