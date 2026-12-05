#!/bin/bash
# CONFIRM-2 capture: submit one chain of CPU stages (login node, bash only; docs/CONFIRM2_CAPTURE.md; model: traincap_chain.sh).  Idempotent: captures that already have variants / QA are skipped.
#   [render array c2_render (GPU, nice 200, NWORK tasks, THROTTLE at once)] -> c2_var (CPU array of NSHARD) -> c2_qa
#   intermediate (default):  -> c2_lists
#   FINAL=1:                 -> c2_lists -> c2_e2o (E2-only lists) -> c2_rdy (frozen runner layout check) -> c2_join (metadata join, three captures) -> c2_final (consistency checks, writes lists/FINAL_OK)
# env: CODE (default: this script's code dir), NWORK (12), THROTTLE (12), NSHARD (8), NORENDER=1 (skip the GPU array; the controller uses it), FINAL=1, OUT ($S/seal2)
set -euo pipefail
S=${C2_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}
NWORK=${NWORK:-12}; THROTTLE=${THROTTLE:-12}; NSHARD=${NSHARD:-8}
export CODE OUT=${OUT:-$S/seal2} SHARDS=$NSHARD
case "$OUT" in $S/seal2|$S/seal2/*) ;; *) echo "REFUSED: OUT must be under $S/seal2"; exit 2;; esac
mkdir -p $OUT/logs
DEP=""
if [ "${NORENDER:-0}" != 1 ]; then
  J1=$(sbatch --parsable --export=ALL --nice=200 --array=0-$((NWORK-1))%$THROTTLE $CODE/scripts/bouchet/c2_render.sbatch)
  DEP="--dependency=afterany:$J1"; echo "render array $J1"
fi
sub() { local name=$1 dep=$2; shift 2; STAGE=$name sbatch --parsable --export=ALL ${dep:+--dependency=afterany:$dep} "$@" $CODE/scripts/bouchet/c2_cpu.sbatch; }
export STAGE=variants
J2=$(sbatch --parsable --export=ALL $DEP --array=0-$((NSHARD-1)) --job-name=c2_var $CODE/scripts/bouchet/c2_cpu.sbatch); echo "variants array $J2"
export STAGE=qa
J3=$(sbatch --parsable --export=ALL --dependency=afterany:$J2 --job-name=c2_qa --cpus-per-task=4 $CODE/scripts/bouchet/c2_cpu.sbatch); echo "qa $J3"
if [ "${FINAL:-0}" = 1 ]; then
  rm -f $OUT/lists/FINAL_OK $OUT/lists/FINAL_FAILED.json
  J4=$(sub lists $J3 --job-name=c2_lists); echo "lists $J4"
  J5=$(sub e2only $J4 --job-name=c2_e2o); echo "e2only $J5"
  J6=$(sub readiness $J5 --job-name=c2_rdy); echo "readiness $J6"
  J7=$(sub joincheck $J6 --job-name=c2_join); echo "joincheck $J7"
  J8=$(sub finalize $J7 --job-name=c2_final); echo "finalize $J8 (last job of the final chain: wait for it)"
else
  J4=$(sub lists $J3 --job-name=c2_lists); echo "lists $J4 (last job of the chain: wait for it)"
fi
