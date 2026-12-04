#!/bin/bash
# VAL repeat captures: submit one chain of CPU stages (login node, bash only; docs/VAL_REPEAT.md).  Idempotent: the QA records and lists are rebuilt from what exists.
#   [render array vrep_render (GPU, nice 200, NWORK tasks, THROTTLE at once)] -> vrep_gate (synth.qa_gate, CPU array of NSHARD) -> vrep_qa -> vrep_lists -> vrep_e2c (what a failing repeat came close to) -> vrep_fin (consistency checks, writes lists/FINAL_OK)
# env: CODE (default: this script's code dir), NWORK (12), THROTTLE (12), NSHARD (8), NORENDER=1 (skip the GPU array; the controller uses it), OUT ($S/valrep)
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}
NWORK=${NWORK:-12}; THROTTLE=${THROTTLE:-12}; NSHARD=${NSHARD:-8}
export CODE OUT=${OUT:-$S/valrep} SHARDS=$NSHARD
case "$OUT" in $S/valrep*) ;; *) echo "REFUSED: OUT must be under $S/valrep"; exit 2;; esac
mkdir -p $OUT/logs
DEP=""
if [ "${NORENDER:-0}" != 1 ]; then
  J1=$(sbatch --parsable --export=ALL --nice=200 --array=0-$((NWORK-1))%$THROTTLE $CODE/scripts/bouchet/vrep_render.sbatch)
  DEP="--dependency=afterany:$J1"; echo "render array $J1"
fi
rm -f $OUT/lists/FINAL_OK $OUT/lists/FINAL_FAILED.json
export STAGE=qagate
J2=$(sbatch --parsable --export=ALL $DEP --array=0-$((NSHARD-1)) --job-name=vrep_gate $CODE/scripts/bouchet/vrep_cpu.sbatch); echo "qagate array $J2"
J3=$(STAGE=qa QA_WORKERS=8 sbatch --parsable --export=ALL --dependency=afterany:$J2 --job-name=vrep_qa --cpus-per-task=8 $CODE/scripts/bouchet/vrep_cpu.sbatch); echo "qa $J3"
J4=$(STAGE=lists sbatch --parsable --export=ALL --dependency=afterany:$J3 --job-name=vrep_lists $CODE/scripts/bouchet/vrep_cpu.sbatch); echo "lists $J4"
J4b=$(STAGE=e2cause sbatch --parsable --export=ALL --dependency=afterany:$J4 --job-name=vrep_e2c $CODE/scripts/bouchet/vrep_cpu.sbatch); echo "e2cause $J4b"
J5=$(STAGE=finalize sbatch --parsable --export=ALL --dependency=afterany:$J4b --job-name=vrep_fin $CODE/scripts/bouchet/vrep_cpu.sbatch); echo "finalize $J5 (last job of the chain: wait for it)"
