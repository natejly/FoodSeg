#!/bin/bash
# push my new files to the cluster scratch copy (no --delete)
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash
C=bouchet:project_cpsc4900/cpsc4900_njl36/resume_diag
rsync -a $W/pipeline/eval/errbudget_ladder.py $W/pipeline/eval/errbudget_ladder_diag.py $C/pipeline/eval/
rsync -a $W/results/error_budget/ladder/ladder.sbatch $W/results/error_budget/ladder/diag.sbatch $W/results/error_budget/ladder/bsam.sbatch $C/
echo synced
