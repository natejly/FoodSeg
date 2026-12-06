#!/bin/bash
# The GPU step of the A11 read-outs (docs/REAL_SESSION_PREREG.md A11, reading point 7; track MAIN/realsession A11): upload the SAM 3D views built on the Linux machine, deploy the committed tree (it carries the UNMODIFIED runner
# pipeline/eval/splat_s3d/run_sam3d.py) and submit the ONE GPU job (scripts/bouchet/rs_ss_gpu.sbatch, 2 CPU cores).  Everything else of A11 is CPU work and runs locally.  LOG THE GPU JOB IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/rs_ss_gpu_submit.sh --views DIR --tag TAG [--commit SHA] [--gpu-partition gpu_h100,gpu_h200] [--gpu-time HH:MM:SS]
#   DIR = OUT/views of the local `cell` stage (the files ss__<scan>__i<id>__f<frame>.npz); TAG = the output folder $S/realsession_a11/TAG on the cluster.  Prints the job id (also written to DIR/../GPU_JOB).
#   The upload skips files that are already there (tar --skip-old-files), so a second call resumes.  Wait: bash scripts/tools/cluster_wait.sh --jobs "$(cat DIR/../GPU_JOB)"; fetch: scripts/bouchet/rs_ss_gpu_fetch.sh.
set -euo pipefail
VIEWS=""; TAG=""; COMMIT=HEAD; GPUP="gpu_h100,gpu_h200"; GPUT="04:00:00"
while [ $# -gt 0 ]; do case $1 in
  --views) VIEWS=$2; shift 2;; --tag) TAG=$2; shift 2;; --commit) COMMIT=$2; shift 2;; --gpu-partition) GPUP=$2; shift 2;; --gpu-time) GPUT=$2; shift 2;; *) echo "unknown option $1" >&2; exit 64;; esac; done
[ -d "$VIEWS" ] && [ -n "$TAG" ] || { echo "usage: rs_ss_gpu_submit.sh --views DIR --tag TAG [...]" >&2; exit 64; }
NV=$(ls "$VIEWS"/*.npz 2>/dev/null | wc -l); [ "$NV" -ge 1 ] || { echo "no view files in $VIEWS" >&2; exit 2; }
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CODE=$(cd "$HERE/../.." && bash "$HERE/rs_ss_deploy.sh" "$COMMIT")
T=$S/realsession_a11/$TAG
$SSH bouchet "mkdir -p $T/views $T/sam3d_out"
tar -c -C "$VIEWS" . | $SSH bouchet "tar -x --skip-old-files -C $T/views"
echo "uploaded; $($SSH bouchet "ls $T/views | wc -l") view files on the cluster (local: $NV)"
JOB=$($SSH bouchet "export CODE=$CODE VIEWS=$T/views OUT=$T/sam3d_out ROOT=$T; sbatch --parsable --export=ALL -p $GPUP --nice=500 --time=$GPUT $CODE/scripts/bouchet/rs_ss_gpu.sbatch" | tr -d '[:space:]')
echo "$JOB" > "$(dirname "$VIEWS")/GPU_JOB"
$SSH bouchet "echo \"$(date -Is) a11 gpu job tag=$TAG code=$CODE job=$JOB views=$NV\" >> $S/realsession_a11/submissions.log"
echo "GPU job $JOB (views $NV, partition $GPUP, time limit $GPUT); marker $T/DONE_gpu; wait: bash scripts/tools/cluster_wait.sh --jobs $JOB"
