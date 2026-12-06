#!/bin/bash
# NOTE (2026-12-06, planner's note of 16:33 CST; it replaces the note of this header written after the rule of 14:15 CST, which the owner removed at about 16:29 and 16:32 CST): this CPU chain on the cluster IS the session's path again,
# as points 12 and 14 of the registered reading of A11 say; running the CPU stages of A11 locally (nice, at most 4 workers) is only a TESTED FALLBACK (planner's notes of 15:03 and 16:33 CST in docs/REAL_SESSION_PREREG.md), used only if a dated note says so before the scans are processed.
# The deliberate-defect run of the A11 code (pipeline/tools/realsession_a11_check.py mutants) as a small CPU array on the cluster (no GPU), because this machine is busy: NSH tasks, each a shard of the mutant list, 2 CPUs.
# Output $S/realsession_a11/mutants/p<K>/{mutation_check.csv,MUTATION_CHECK.md}; merge locally with `python -m tools.realsession_a11_check mutants --merge DIR... --out results/realsession/a11_rehearsal`.
# LOG THE JOB IN COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/rs_ss_mutants.sh [COMMIT] [NSH=6]      -> prints the job id
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CODE=$(cd "$HERE/../.." && bash "$HERE/rs_ss_deploy.sh" "${1:-HEAD}")
NSH=${2:-6}
$SSH bouchet "mkdir -p $S/realsession_a11/mutants && export CODE=$CODE; export CMD='python -u -m tools.realsession_a11_check mutants --shard \$SLURM_ARRAY_TASK_ID --nshards $NSH --jobs 1 --out $S/realsession_a11/mutants/p\$SLURM_ARRAY_TASK_ID'; sbatch --parsable --export=ALL --job-name=rs_ss_mut --mem=12G --array=0-$((NSH-1)) $CODE/scripts/bouchet/rs_ss_cpu.sbatch" | tr -d '[:space:]'
echo
