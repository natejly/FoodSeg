#!/bin/bash
# frz_c2_stage2_release.sh: the lock's side of the ONE re-run of stage 2 of the arm scorer after an INFRASTRUCTURE failure (pre-registration 8.4: the scheduler's record, a log that quotes the COORDINATION.md entry, at most 2 attempts).
# RUN ON THE CLUSTER (login node: bash, awk, sed, grep, sacct), by a person, ONLY after the decision is logged in COORDINATION.md, BEFORE stage 2 is started again:
#   CODE=.. BASE=.. STAGE2_RERUN_JOB=<job id in which stage 2 died> STAGE2_RERUN_LOG='<header of the COORDINATION.md entry>' STAGE2_LOG=<the Slurm log of that job> bash $CODE/scripts/bouchet/frz_c2_stage2_release.sh
# It runs c2_stage2_release (frz_c2_once.sh), which checks EVERYTHING and refuses (exit 3, nothing changed) unless: stage 2 was taken and its lock exists; fewer than 2 re-runs were made; the log quotes the entry (it begins with its date);
# the scheduler's record shows that job in NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or DEADLINE while stage 2 was being taken; the job's log shows no table of results; $BASE/arms/stage2 does not exist or holds no summary_arms.json.
# What it does: moves a partial $BASE/arms/stage2 aside (arms/stage2.aborted_N), renames the lock to ARMS.ONCE.STAGE2.released_N (nothing is deleted) and appends a STAGE2_RERUN line to ARMS.ONCE.  The one stage 2 that follows
# is started as before (the arm scorer's job, or its second command), and it takes the lock again with c2_stage2_take.  It starts nothing itself and it takes no environment variable of the launcher.
set -uo pipefail
CODE=${CODE:?CODE is not set (the deployed code dir)}
BASE=${BASE:?BASE is not set (the output base of the launch)}
. "$CODE/scripts/bouchet/frz_c2_once.sh" || { echo "REFUSED: cannot source frz_c2_once.sh" >&2; exit 4; }
c2_stage2_release "$BASE/ARMS.ONCE" "${STAGE2_RERUN_JOB:-}" "${STAGE2_RERUN_LOG:-}" "${STAGE2_LOG:-}"
echo "stage 2 may be started once more: the lock is released as $BASE/ARMS.ONCE.STAGE2.released_$(grep -c '^STAGE2_RERUN ' "$BASE/ARMS.ONCE"); the marker $BASE/ARMS.ONCE holds the line: $(tail -n 1 "$BASE/ARMS.ONCE" | cut -c1-300)"
