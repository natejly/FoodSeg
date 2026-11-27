#!/bin/bash
# ONE-SHOT v4 look for --partition nearest and --merge instance (PLATED_RUNMEAL.md section 11).  v4 is NOT pristine held-out; nothing may be tuned on it.
# Runs on the login node from $PROJ/resume_v4/code (code copy of the frozen worktree, rsynced by hand).  Guard: $ROOT/v4_submitted (a second submission is refused).
#   CONFIRM_V4=yes bash $ROOT/code/scripts/bouchet/v4_single_look.sh      DRY=1 prints the sbatch lines
# Jobs: gt (GT masks; rungs R2,R2n,R2m, 25 shards) + sam (SAM 3 masks; R2sam,R2msam, 25 shards), then one dependent report job (afterany) that writes the tables and removes scans dirs.
# R2mn (both flags) is NOT run: it needs a new entry in final_synth_run.RUNGS (code change, code is frozen).
PROJ=${PROJ:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; ROOT=$PROJ/resume_v4
set -euo pipefail
[ "${CONFIRM_V4:-}" = yes ] || { echo "refusing: v4 is a looked-at set; set CONFIRM_V4=yes to submit it once"; exit 1; }
[ -e $ROOT/v4_submitted ] && [ -z "${DRY:-}" ] && { echo "v4 already submitted ($(cat $ROOT/v4_submitted))"; exit 1; }
S=$ROOT/code/scripts/bouchet
sb() { if [ -n "${DRY:-}" ]; then echo "sbatch $*" >&2; echo DRY; else sbatch --parsable "$@"; fi; }
g=$(sb -J v4_gt --array=0-24 --export=ALL,KIND=gt $S/v4_synth.sbatch)
s=$(sb -J v4_sam --array=0-24 --export=ALL,KIND=sam $S/v4_synth.sbatch)
r=$(sb -J v4_report --dependency=afterany:$g:$s $S/v4_report.sbatch)
[ -n "${DRY:-}" ] || echo "$(date -u +%FT%TZ) gt $g sam $s report $r" | tee -a $ROOT/jobs.txt > $ROOT/v4_submitted
