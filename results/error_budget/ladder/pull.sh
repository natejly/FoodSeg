#!/bin/bash
# pull the small JSON results (runs, hulls, nf markers) from the cluster
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash/results/error_budget/ladder/raw
C=bouchet:project_cpsc4900/cpsc4900_njl36/resume_diag/ladder
mkdir -p $W
rsync -a --include='*/' --include='*.json' --exclude='*' $C/runs $C/hull $W/
echo pulled
