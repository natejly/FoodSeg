#!/bin/bash
# frz_c2_arms_release.sh: the ONE command that releases the arm scorer's job, which the launcher submitted HELD (version 7 of the text, 8.2 items 2 and 5).
# RUN ON THE CLUSTER (login node: bash, awk, sed, sacct, squeue, scontrol), by a person, ONLY after every re-run and re-submission that 8.3 and 8.4 allow has been made or declined in writing in COORDINATION.md:
#   CODE=.. BASE=.. ARMS_RELEASE_LOG=<a file whose first line is the date and header of that COORDINATION.md entry> bash $CODE/scripts/bouchet/frz_c2_arms_release.sh
# The log may also hold lines `declined <job>` / `declined <job>_<task>` (an infrastructure failure that is not re-run), `rerun <job>[_<task>] <new job>` (a re-run made by hand) and `jobs <id> <id> ..` (jobs made after the launch, which are examined too).
# It runs c2_arms_release (frz_c2_once.sh), which prints every cell and job of the launch that ended in NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or DEADLINE without a logged re-run, and refuses (exit 3, nothing changed) while one exists that the log
# does not name as declined, while a job that the arm scorer's job waits for has not ended, and unless the job is still held; it releases the job exactly once and writes BASE/ARMS.RELEASED, which the marker job copies into RUN_DONE.
set -uo pipefail
CODE=${CODE:?CODE is not set (the deployed code dir)}
BASE=${BASE:?BASE is not set (the output base of the launch)}
. "$CODE/scripts/bouchet/frz_c2_once.sh" || { echo "REFUSED: cannot source frz_c2_once.sh" >&2; exit 4; }
c2_arms_release "$BASE" "${ARMS_RELEASE_LOG:-}"
echo "the arm scorer's job is released; the marker job will record it in $BASE/RUN_DONE (arms_release=, arms_release_log=)"
