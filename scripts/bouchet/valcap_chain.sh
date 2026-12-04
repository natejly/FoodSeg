#!/bin/bash
# VAL capture: submit one chain of CPU stages (login node, bash only; docs/VAL_CAPTURE.md).  Idempotent: scenes that already have variants / QA are skipped.
#   [render array vcap_render (GPU, nice 200, NWORK tasks, THROTTLE at once)] -> vcap_var (CPU array of NSHARD) -> vcap_qa
#   intermediate (default):  -> vcap_lists
#   FINAL=1:                 -> vcap_e2c (what the low camera came close to) -> vcap_lists (embeds it) -> vcap_e2o (E2-only list) -> vcap_join (metadata join) -> vcap_fin (consistency checks, writes lists/FINAL_OK)
# env: CODE (default: this script's code dir), NWORK (12), THROTTLE (12), NSHARD (8), NORENDER=1 (skip the GPU array), FINAL=1
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}
NWORK=${NWORK:-12}; THROTTLE=${THROTTLE:-12}; NSHARD=${NSHARD:-8}
export CODE OUT=$S/valcap ARM=T2 ARMS=T2 SHARDS=$NSHARD
mkdir -p $OUT/logs
DEP=""
if [ "${NORENDER:-0}" != 1 ]; then
  J1=$(sbatch --parsable --export=ALL --nice=200 --array=0-$((NWORK-1))%$THROTTLE $CODE/scripts/bouchet/valcap_render.sbatch)
  DEP="--dependency=afterany:$J1"; echo "render array $J1"
fi
sub() { local name=$1 dep=$2; shift 2; STAGE=$name sbatch --parsable --export=ALL ${dep:+--dependency=afterany:$dep} "$@" $CODE/scripts/bouchet/valcap_cpu.sbatch; }
export STAGE=variants
J2=$(sbatch --parsable --export=ALL $DEP --array=0-$((NSHARD-1)) --job-name=vcap_var $CODE/scripts/bouchet/valcap_cpu.sbatch); echo "variants array $J2"
export STAGE=qa
J3=$(sbatch --parsable --export=ALL --dependency=afterany:$J2 --job-name=vcap_qa --cpus-per-task=4 $CODE/scripts/bouchet/valcap_cpu.sbatch); echo "qa $J3"
if [ "${FINAL:-0}" = 1 ]; then
  rm -f $OUT/lists/FINAL_OK $OUT/lists/FINAL_FAILED.json
  J4=$(sub e2cause $J3 --job-name=vcap_e2c); echo "e2cause $J4"
  J5=$(sub lists $J4 --job-name=vcap_lists); echo "lists $J5"
  J6=$(sub e2only $J5 --job-name=vcap_e2o); echo "e2only $J6"
  J7=$(sub joincheck $J6 --job-name=vcap_join); echo "joincheck $J7"
  J8=$(sub finalize $J7 --job-name=vcap_fin); echo "finalize $J8 (last job of the final chain: wait for it)"
else
  J4=$(sub lists $J3 --job-name=vcap_lists); echo "lists $J4 (last job of the chain: wait for it)"
fi
