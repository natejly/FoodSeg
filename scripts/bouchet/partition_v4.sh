#!/bin/bash
# Held-out v4 run for --partition (50 scenes: columns array, then nearest chained with aftercorr).  EXPLICIT, ONE SHOT, separate from partition_submit.sh.
# v4 has already been looked at several times (SYNTH_STACK.md section 4, PLATED_RUNMEAL.md: one-shot final run, ~39 % median APE per item) and shares assets with v3 test, so it is
# not pristine held-out; run it only after the v3 dev result is analysed and the code in $ROOT/code is frozen (this script never rsyncs).  Nothing may be tuned on it.
#     CONFIRM_V4=yes bash scripts/bouchet/partition_v4.sh        (from the laptop; or on the login node)    DRY=1 prints the sbatch lines
PROJ=${PROJ:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; ROOT=${ROOT:-$PROJ/resume_partition}
set -euo pipefail
[ "${CONFIRM_V4:-}" = yes ] || { echo "refusing: v4 is a looked-at set; set CONFIRM_V4=yes to submit it once"; exit 1; }
if ! command -v sbatch >/dev/null && [ -z "${DRY:-}" ]; then exec ssh -o BatchMode=yes bouchet "CONFIRM_V4=yes bash $ROOT/code/scripts/bouchet/partition_v4.sh"; fi
S=$ROOT/code/scripts/bouchet
[ -n "${DRY:-}" ] && ROOT=${ROOT_DRY:-/tmp/part_dry}
mkdir -p $ROOT/logs $ROOT/out
[ -e $ROOT/v4_submitted ] && [ -z "${DRY:-}" ] && { echo "v4 already submitted ($(cat $ROOT/v4_submitted)); delete $ROOT/v4_submitted only if the first submission failed before running"; exit 1; }
sb() { if [ -n "${DRY:-}" ]; then echo "sbatch $*" >&2; echo DRY; else sbatch --parsable "$@"; fi; }
a=$(DS=v4 RUNGS=R2 NSHARDS=10 sb -J part_v4_col --array=0-9 --export=ALL $S/partition_synth.sbatch)
b=$(DS=v4 RUNGS=R2n NSHARDS=10 sb -J part_v4_near --array=0-9 --dependency=aftercorr:$a --export=ALL $S/partition_synth.sbatch)
[ -n "${DRY:-}" ] || echo "$(date -u +%FT%TZ) columns $a nearest $b" | tee -a $ROOT/jobs.txt > $ROOT/v4_submitted
echo "report: python -m eval.partition_report synth $ROOT/out/synth_v4 v4 > $ROOT/out/report_v4.md"
