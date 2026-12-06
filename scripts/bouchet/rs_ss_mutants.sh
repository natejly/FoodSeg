#!/bin/bash
# NOTE (2026-12-06, after the owner's rule of 14:15 CST: no CPU-only job on the cluster when the work can run on the Linux machine): the CPU stages of A11 run LOCALLY (nice, at most 4 workers); only the GPU step stays on the cluster
# (rs_ss_gpu_submit.sh / rs_ss_gpu_fetch.sh).  This script is kept as written because the registered reading of A11 (point 12) names a cluster chain; it is not the session-day path.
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
