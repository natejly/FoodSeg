#!/bin/bash
# MAIN/realsession A10 check: run PAR's session read-out tool from the CLEAN COPY of its tool commit (git archive of aa1dc2fe),
# never from PAR's worktree.  PYTHONPATH = the copy and its pipeline folder (as point 7 of the proposal says).
#   run_tool.sh <cwd-for-relative-out> <tool args...>      e.g.  run_tool.sh /scratch/dir readout --three-volumes ... --out OUT
# The first argument is the working directory (relative --out paths are resolved against it).
CP=/home/nate/data/foodseg_main/par_rerun/k8_aa1dc2fe
WORK="$1"; shift
mkdir -p "$WORK" && cd "$WORK" || exit 1
export PYTHONPATH=$CP:$CP/pipeline
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export TMPDIR=${TMPDIR_A10:-/home/nate/data/foodseg_main/par_rerun/a10_tmp}
mkdir -p "$TMPDIR"
exec nice -n 10 /home/nate/venvs/foodseg-cls/bin/python -u -m eval.par_kcal_session "$@"
