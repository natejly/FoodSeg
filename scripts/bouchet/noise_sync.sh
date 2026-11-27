#!/bin/bash
# sync my own files from the worktree to $PROJ/resume_noise: tools -> code and code_x; solver + test -> code_x only (code = frozen HEAD baseline)
W=/Users/natejly/Desktop/Thesis/.claude/worktrees/resume-precrash
R=bouchet:project_cpsc4900/cpsc4900_njl36/resume_noise
rsync -a $W/pipeline/ev?l/noise_*.py $R/inc/ || exit 1
rsync -a $W/pipeline/foodscan/pose_refine.py $R/code_x/pipeline/foodscan/ || exit 1
rsync -a $W/pipeline/tests/test_pose_refine.py $R/code_x/pipeline/tests/ || exit 1
rsync -a $W/scripts/bouchet/noise_*.sbatch $R/code/scripts/bouchet/ || exit 1
rsync -a $W/scripts/bouchet/noise_*.sbatch $R/code_x/scripts/bouchet/ || exit 1
ssh -o BatchMode=yes bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_noise; cp inc/*.py code/pipeline/ev?l/; cp inc/*.py code_x/pipeline/ev?l/'
echo synced
