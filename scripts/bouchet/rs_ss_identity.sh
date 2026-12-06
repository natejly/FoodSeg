#!/bin/bash
# NOTE (2026-12-06, planner's note of 16:33 CST; it replaces the note of this header written after the rule of 14:15 CST, which the owner removed at about 16:29 and 16:32 CST): this CPU chain on the cluster IS the session's path again,
# as points 12 and 14 of the registered reading of A11 say; running the CPU stages of A11 locally (nice, at most 4 workers) is only a TESTED FALLBACK (planner's notes of 15:03 and 16:33 CST in docs/REAL_SESSION_PREREG.md), used only if a dated note says so before the scans are processed.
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
