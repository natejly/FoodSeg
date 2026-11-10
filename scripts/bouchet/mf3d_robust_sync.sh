#!/bin/bash
# Copy ONLY .py files of foodscan/ eval/ tests/ (no --delete) into a separate cluster copy; never touches pipeline/.
set -e
D=cpsc4900_njl36/pipeline_mf3d_robust
ssh -o BatchMode=yes bouchet "mkdir -p ~/project_cpsc4900/$D"
rsync -az --include='*/' --include='*.py' --exclude='*' pipeline/foodscan pipeline/eval pipeline/tests pipeline/seg3d pipeline/synth pipeline/tools bouchet:project_cpsc4900/$D/
