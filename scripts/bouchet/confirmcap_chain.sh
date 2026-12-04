#!/bin/bash
# CONFIRM capture: submit the whole production chain (run on the login node, bash only; docs/CONFIRM_CAPTURE.md).  Idempotent: scenes that already have a T2 scan / variants / QA are skipped, so run it again whenever more
# plate CONFIRM scenes have been accepted:  ssh bouchet 'bash $S/confirmcap/code_<sha>/scripts/bouchet/confirmcap_chain.sh'
#   render array ccap_render (GPU, normal priority, NWORK tasks, THROTTLE running at once; every task loops over the claimable scenes, re-reading the manifest)
#   -> ccap_var (CPU array of NSHARD: lidar_v3b nominal + high variants of the T2 scans, links to the chain's stock variants)
#   -> ccap_qa (CPU: synth.qa_gate on the T2 scans + eval.confirmcap qa of both captures) -> ccap_lists (CPU: lists + summary JSON in $OUT/lists)
# env: CODE (default: this script's code dir), NWORK (12), THROTTLE (6: moderate while generation runs), NSHARD (8), NORENDER=1 (skip the GPU array: only variants / QA / lists of what exists)
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}
NWORK=${NWORK:-12}; THROTTLE=${THROTTLE:-6}; NSHARD=${NSHARD:-8}
export CODE OUT=$S/confirmcap SRC=manifest ARM=T2 ARMS=T2 SHARDS=$NSHARD
mkdir -p $OUT/logs
DEP=""
if [ "${NORENDER:-0}" != 1 ]; then
  J1=$(sbatch --parsable --export=ALL --array=0-$((NWORK-1))%$THROTTLE $CODE/scripts/bouchet/confirmcap_render.sbatch)
  DEP="--dependency=afterany:$J1"; echo "render array $J1"
fi
export STAGE=variants
J2=$(sbatch --parsable --export=ALL $DEP --array=0-$((NSHARD-1)) --job-name=ccap_var $CODE/scripts/bouchet/confirmcap_cpu.sbatch); echo "variants array $J2"
export STAGE=qa
J3=$(sbatch --parsable --export=ALL --dependency=afterany:$J2 --job-name=ccap_qa --cpus-per-task=4 $CODE/scripts/bouchet/confirmcap_cpu.sbatch); echo "qa $J3"
export STAGE=lists
J4=$(sbatch --parsable --export=ALL --dependency=afterany:$J3 --job-name=ccap_lists $CODE/scripts/bouchet/confirmcap_cpu.sbatch); echo "lists $J4 (last job of the chain: wait for it)"
