#!/bin/bash
# rsync only my new files to the shared cluster copy (never --delete)
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash
R=bouchet:project_cpsc4900/cpsc4900_njl36/resume_diag
rsync -a $W/pipeline/eval/errbudget_synth_*.py $R/pipeline/eval/
rsync -a $W/results/error_budget/synth/slurm/*.sbatch $R/
