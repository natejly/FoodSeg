#!/bin/bash
# Own cluster code copy for the labelling fix: pipeline_mf3d_labels = a copy of pipeline_mf3d_robust (the robust_v1 code, so only the
# labelling change differs) + labels.py/segment.py + eval/tests .py files + the run_meal hunk. Never touches pipeline/ or sync.sh.
set -e
D=cpsc4900_njl36/pipeline_mf3d_labels
ssh -o BatchMode=yes bouchet "cd ~/project_cpsc4900/cpsc4900_njl36; [ -d pipeline_mf3d_labels ] || cp -a pipeline_mf3d_robust pipeline_mf3d_labels"
rsync -az pipeline/foodscan/labels.py pipeline/foodscan/segment.py bouchet:project_cpsc4900/$D/foodscan/
rsync -az --include='*/' --include='mf3d_labels_*.py' --include='test_*.py' --exclude='*' pipeline/eval pipeline/tests bouchet:project_cpsc4900/$D/
rsync -az scripts/bouchet/mf3d_labels_patch_run_meal.py bouchet:project_cpsc4900/$D/
ssh -o BatchMode=yes bouchet "cd ~/project_cpsc4900/$D && cp ../pipeline_mf3d_robust/foodscan/run_meal.py foodscan/run_meal.py && python3 mf3d_labels_patch_run_meal.py foodscan/run_meal.py && grep -c merge_contiguous foodscan/run_meal.py"
