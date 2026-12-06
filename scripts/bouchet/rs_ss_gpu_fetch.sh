#!/bin/bash
# Fetch the output of the A11 GPU job: the SAM 3D meshes (`<view stem>__pm.npz`, 8 to 11 MB each) as one tar stream into OUT_DIR/sam3d_out (existing files are kept), the job summary and the accounting.
#   bash scripts/bouchet/rs_ss_gpu_fetch.sh OUT_DIR TAG [JOB_ID]
set -euo pipefail
OUT=${1:?local out dir}; TAG=${2:?tag}; JOB=${3:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
T=$S/realsession_a11/$TAG
mkdir -p "$OUT/sam3d_out"
$SSH bouchet "test -f $T/DONE_gpu" || { echo "the GPU job's DONE_gpu marker is not there ($T): nothing fetched" >&2; exit 2; }
$SSH bouchet "cd $T/sam3d_out && tar -c ." | tar -x --skip-old-files -C "$OUT/sam3d_out"
$SSH bouchet "cat $T/gpu_summary.json 2>/dev/null" > "$OUT/gpu_summary.json" || true
[ -n "$JOB" ] && $SSH bouchet "sacct -j $JOB --format=JobID%-14,JobName%-12,Partition%-12,AllocCPUS,Elapsed,CPUTime,MaxRSS,State,ExitCode -P" > "$OUT/sacct_gpu.psv" || true
echo "fetched $(ls "$OUT/sam3d_out"/*__pm.npz 2>/dev/null | wc -l) meshes into $OUT/sam3d_out"
