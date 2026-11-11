#!/bin/bash
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/synth/raw
mkdir -p $W/SO
ssh -o BatchMode=yes bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_diag/synth; tar cf - SO_D_v3 SO_D_v4 SO_GN_v3 SO_GN_v4 SO_GNF_v3 SO_GNF_v4' | tar xf - -C $W/SO
ssh -o BatchMode=yes bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_diag/synth; tar cf - $(ls -d RM*_v* 2>/dev/null | while read d; do ls $d/scans/*/result.json; done)' | tar xf - -C $W
ls $W/SO/*| head -3; ls $W | tr '\n' ' '
