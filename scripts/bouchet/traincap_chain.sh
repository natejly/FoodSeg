#!/bin/bash
# TRAIN capture: submit one chain of CPU stages (login node, bash only; docs/TRAIN_DEV.md section 3; model: valcap_chain.sh).  Idempotent: scenes that already have variants / QA are skipped.
#   [render array tcap_render (GPU, nice 200, NWORK tasks, THROTTLE at once)] -> tcap_var (CPU array of NSHARD) -> tcap_qa
#   intermediate (default):  -> tcap_lists
#   FINAL=1:                 -> tcap_e2c (what the low camera came close to) -> tcap_e2r (the table objects) -> tcap_lists (embeds e2c) -> tcap_e2o (E2-only list) -> tcap_join (metadata join) -> tcap_fin (consistency checks, writes lists/FINAL_OK)
# env: CODE (default: this script's code dir), NWORK (12), THROTTLE (12), NSHARD (8), NORENDER=1 (skip the GPU array; the controller uses it), FINAL=1, OUT ($S/traincap), DELETE_T2_RAW (0)
set -euo pipefail
S=${TC_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}
NWORK=${NWORK:-12}; THROTTLE=${THROTTLE:-12}; NSHARD=${NSHARD:-8}
export CODE OUT=${OUT:-$S/traincap} ARM=T2 ARMS=T2 SHARDS=$NSHARD
case "$OUT" in $S/traincap*) ;; *) echo "REFUSED: OUT must be under $S/traincap"; exit 2;; esac
mkdir -p $OUT/logs
DEP=""
if [ "${NORENDER:-0}" != 1 ]; then
  J1=$(sbatch --parsable --export=ALL --nice=200 --array=0-$((NWORK-1))%$THROTTLE $CODE/scripts/bouchet/traincap_render.sbatch)
  DEP="--dependency=afterany:$J1"; echo "render array $J1"
fi
sub() { local name=$1 dep=$2; shift 2; STAGE=$name sbatch --parsable --export=ALL ${dep:+--dependency=afterany:$dep} "$@" $CODE/scripts/bouchet/traincap_cpu.sbatch; }
export STAGE=variants
J2=$(sbatch --parsable --export=ALL $DEP --array=0-$((NSHARD-1)) --job-name=tcap_var $CODE/scripts/bouchet/traincap_cpu.sbatch); echo "variants array $J2"
export STAGE=qa
J3=$(sbatch --parsable --export=ALL --dependency=afterany:$J2 --job-name=tcap_qa --cpus-per-task=4 $CODE/scripts/bouchet/traincap_cpu.sbatch); echo "qa $J3"
if [ "${FINAL:-0}" = 1 ]; then
  rm -f $OUT/lists/FINAL_OK $OUT/lists/FINAL_FAILED.json
  J4=$(sub e2cause $J3 --job-name=tcap_e2c); echo "e2cause $J4"
  J4b=$(sub e2report $J4 --job-name=tcap_e2r); echo "e2report $J4b"
  J5=$(sub lists $J4b --job-name=tcap_lists); echo "lists $J5"
  J6=$(sub e2only $J5 --job-name=tcap_e2o); echo "e2only $J6"
  J7=$(sub joincheck $J6 --job-name=tcap_join); echo "joincheck $J7"
  J8=$(sub finalize $J7 --job-name=tcap_fin); echo "finalize $J8 (last job of the final chain: wait for it)"
else
  J4=$(sub lists $J3 --job-name=tcap_lists); echo "lists $J4 (last job of the chain: wait for it)"
fi
