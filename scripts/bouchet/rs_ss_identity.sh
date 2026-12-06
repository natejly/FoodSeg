#!/bin/bash
# NOTE (2026-12-06, after the owner's rule of 14:15 CST: no CPU-only job on the cluster when the work can run on the Linux machine): the CPU stages of A11 run LOCALLY (nice, at most 4 workers); only the GPU step stays on the cluster
# (rs_ss_gpu_submit.sh / rs_ss_gpu_fetch.sh).  This script is kept as written because the registered reading of A11 (point 12) names a cluster chain; it is not the session-day path.
# Rehearsal (i) of A11 (docs/REAL_SESSION_PREREG.md): the replay of the midterm's stored inputs through the A11 code on the cluster, ONE CPU job (no GPU): the arms S_ext, S_fuse, F_old, F, S_mid_old, S_mid on the four item-scans
# from the midterm's views and SAM 3D outputs, and H5, H6, E5, E6 from the F7 job of tools.voldial_real_f7 (reused).  Output $S/realsession_a11/identity/identity.json.  LOG THE JOB IN COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/rs_ss_identity.sh [COMMIT]      -> prints the job id; fetch: ssh ... 'cat $S/realsession_a11/identity/identity.json' > results/realsession/a11_rehearsal/identity_cluster.json
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CODE=$(cd "$HERE/../.." && bash "$HERE/rs_ss_deploy.sh" "${1:-HEAD}")
$SSH bouchet "mkdir -p $S/realsession_a11/identity && export CODE=$CODE; export CMD='python -u -m eval.realsession_silsam_run identity --out $S/realsession_a11/identity/identity.json --work $S/realsession_a11/work/identity'; sbatch --parsable --export=ALL --job-name=rs_ss_ident --mem=32G $CODE/scripts/bouchet/rs_ss_cpu.sbatch" | tr -d '[:space:]'
echo
