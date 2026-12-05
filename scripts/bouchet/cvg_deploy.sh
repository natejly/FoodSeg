#!/bin/bash
# Deploy the COMMITTED covgap code (track MAIN/covgap, docs/COV_GAP.md; development data, nothing sealed is touched) to $S/covgap/code_<sha8>: only the subset builder, the committed inputs and the cvg_ scripts
# (git archive of the committed state: uncommitted edits cannot enter).  The RUN PATH of the cells is NOT this tree: it is the deployed tree $S/voldial/code_387daffa of round 2b, used unmodified.
#   bash scripts/bouchet/cvg_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline/eval/__init__.py pipeline/eval/covgap_subset.py pipeline/eval/covgap_sim_prep.py scripts/bouchet/cvg_deploy.sh scripts/bouchet/cvg_submit.sh scripts/bouchet/cvg_cpu.sbatch scripts/bouchet/cvg_job.sbatch results/covgap/sim/inputs \
  | $SSH bouchet "mkdir -p $S/covgap/logs $S/covgap/out $S/covgap/work && test ! -e $S/covgap/code_$C && mkdir -p $S/covgap/code_$C && tar -x -C $S/covgap/code_$C && echo $C > $S/covgap/code_$C/COMMIT"
echo $S/covgap/code_$C
